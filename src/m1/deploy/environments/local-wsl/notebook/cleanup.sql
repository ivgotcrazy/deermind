-- 仅限第 0 阶段隔离副本。先停止副本的 API、Worker 与索引消费，核对全部新基准。
-- 旧 Temporal 命名空间只属于回退点。新执行必须已完成且不再重放旧载荷。
-- psql -X -v manifest=<清单摘要> -f cleanup.sql 预演；核对后显式加 -v dry_run=false。
-- 此脚本只登记待清文件。数据库提交并复核后，才允许在隔离文件副本移除这些文件。
\set ON_ERROR_STOP on
\if :{?dry_run}
\else
  \set dry_run true
\endif
-- 只接受完整的 false 作为提交指令，避免 psql 把无效的布尔值误当成提交。
SELECT lower(:'dry_run') <> 'false' AS dry_run \gset

BEGIN ISOLATION LEVEL SERIALIZABLE;
SET LOCAL lock_timeout = '5s';
SET LOCAL statement_timeout = '120s';
SET LOCAL search_path = pg_catalog, pg_temp;

DO $guard$
BEGIN
    IF current_database() <> 'deermind_nb_01' THEN
        RAISE EXCEPTION '仅允许在错题本重建副本 deermind_nb_01 执行';
    END IF;
END;
$guard$;

LOCK TABLE notebook_rebuild.run IN EXCLUSIVE MODE;
CREATE TEMP TABLE signed_run ON COMMIT DROP AS
SELECT batch_id FROM notebook_rebuild.run
WHERE phase = 'verified' AND manifest = :'manifest' AND manifest ~ '^[0-9a-f]{64}$';

DO $guard$
BEGIN
    IF (SELECT count(*) FROM signed_run) <> 1 OR (SELECT count(*) FROM notebook_rebuild.run) <> 1 THEN
        RAISE EXCEPTION '重建批次、核验状态或清单摘要不符，禁止清理';
    END IF;
    IF EXISTS (SELECT FROM runtime.executions WHERE state NOT IN ('completed','cancelled','failed'))
       OR EXISTS (SELECT FROM product.anchor_batch WHERE state <> 'finished') THEN
        RAISE EXCEPTION '仍有未收束的执行或基准批次';
    END IF;
    IF NOT EXISTS (SELECT FROM notebook_rebuild.old_items)
       OR NOT EXISTS (SELECT FROM notebook_rebuild.old_references)
       OR NOT EXISTS (SELECT FROM notebook_rebuild.old_spaces)
       OR EXISTS (
           SELECT FROM notebook_rebuild.old_spaces o FULL JOIN product.learning_space s
           USING (space_id, student_id, textbook_id, target_id)
           WHERE o.space_id IS NULL OR s.space_id IS NULL
       ) OR EXISTS (
           SELECT FROM runtime.events e WHERE scope_kind = 'learning_space'
           AND NOT EXISTS (SELECT FROM notebook_rebuild.old_spaces s WHERE s.space_id = e.scope_id)
       ) OR EXISTS (
           SELECT FROM notebook_rebuild.old_items o LEFT JOIN domain.bank_entry b USING (item_id)
           WHERE b.item_id IS NULL
       ) THEN
        RAISE EXCEPTION '旧题或空间开通清单不完整，禁止清理';
    END IF;
END;
$guard$;

-- 同时比较通过和排除的类型。校验原判定、依据及新题绑定，不能用题数相等代替。
CREATE TEMP TABLE old_roles ON COMMIT DROP AS
SELECT edition_id, r->>'task' AS task_key, r->>'role' AS role, r AS body
FROM notebook_rebuild.old_batch CROSS JOIN LATERAL jsonb_array_elements(results) r;
ALTER TABLE old_roles ADD PRIMARY KEY (edition_id, task_key, role);
CREATE TEMP TABLE new_roles ON COMMIT DROP AS
SELECT edition_id, r->>'task' AS task_key, r->>'role' AS role, r AS body
FROM product.anchor_batch CROSS JOIN LATERAL jsonb_array_elements(results) r;
ALTER TABLE new_roles ADD PRIMARY KEY (edition_id, task_key, role);

CREATE TEMP TABLE replacements ON COMMIT DROP AS
SELECT a.* FROM domain.anchor_reference a
WHERE NOT EXISTS (SELECT FROM notebook_rebuild.old_items i WHERE i.item_id = a.item_id);
ALTER TABLE replacements ADD PRIMARY KEY (edition_id, task_key, role);
DO $guard$
BEGIN
    IF EXISTS (
        SELECT FROM old_roles o FULL JOIN new_roles n USING (edition_id, task_key, role)
        WHERE o.body IS NULL OR n.body IS NULL
           OR o.body->>'status' IS DISTINCT FROM n.body->>'status'
           OR n.body->>'status' NOT IN ('accepted','excluded')
           OR o.body->'initial' IS DISTINCT FROM n.body->'initial'
           OR o.body->'counter' IS DISTINCT FROM n.body->'counter'
           OR (n.body->>'status' = 'excluded' AND
               (o.body->>'reason' IS DISTINCT FROM n.body->>'reason' OR n.body->>'item_id' IS NOT NULL))
    ) OR EXISTS (
        SELECT FROM new_roles GROUP BY edition_id, task_key
        HAVING count(*) <> 4 OR count(*) FILTER (WHERE role IN ('A','B','C')) <> 3
           OR count(*) FILTER (WHERE role = 'independent' AND body->>'status' = 'accepted') <> 1
    ) THEN
        RAISE EXCEPTION '迁移适用性、排除依据或独立题状态已偏离盘点结果';
    END IF;
    IF EXISTS (
        SELECT FROM notebook_rebuild.old_references o FULL JOIN replacements n
          USING (edition_id, task_key, role)
        WHERE n.item_id IS NULL OR o.item_id IS NULL OR n.revision <> o.revision + 1
           OR (n.task_id, n.task_version) IS DISTINCT FROM (o.task_id, o.task_version)
           OR NOT EXISTS (SELECT FROM notebook_rebuild.old_items i WHERE i.item_id = o.item_id)
    ) OR EXISTS (
        SELECT FROM (SELECT * FROM new_roles WHERE body->>'status' = 'accepted') n
        FULL JOIN replacements r USING (edition_id, task_key, role)
        LEFT JOIN domain.bank_entry b ON b.item_id = r.item_id
        LEFT JOIN domain.object_version v ON (v.object_id,v.version) = (r.item_id,r.item_version)
        WHERE n.body IS NULL OR r.item_id IS NULL OR b.status IS DISTINCT FROM 'approved'
           OR b.selected_version IS DISTINCT FROM r.item_version OR v.is_deleted IS DISTINCT FROM false
           OR n.body->>'item_id' IS DISTINCT FROM r.item_id::text
           OR n.body->>'item_version' IS DISTINCT FROM r.item_version::text
           OR n.body->>'ref_revision' IS DISTINCT FROM r.revision::text
           OR r.proof->>'status' IS DISTINCT FROM 'accepted'
           OR r.proof->>'blind' IS NULL OR r.proof->>'audit' IS NULL
           OR r.proof->'card' IS DISTINCT FROM n.body->'card'
    ) OR EXISTS (
        SELECT FROM domain.bank_entry b
        WHERE NOT EXISTS (SELECT FROM notebook_rebuild.old_items i WHERE i.item_id = b.item_id)
          AND NOT EXISTS (SELECT FROM replacements r WHERE r.item_id = b.item_id)
    ) THEN
        RAISE EXCEPTION '基准替换不完整、题版未核验或存在未登记的新题';
    END IF;
END;
$guard$;

-- 后续集合只使用本批盘点时已存在的工作。保留教材助手、模型配置及新题核验工作。
CREATE TEMP TABLE retired_runs ON COMMIT DROP AS
SELECT e.execution_id FROM runtime.executions e
JOIN notebook_rebuild.old_executions USING (execution_id)
WHERE e.scope_id IN (SELECT space_id FROM notebook_rebuild.old_spaces)
   OR e.entry_ref IN ('domain.supply_task','product.build_anchors')
   OR (e.entry_ref = 'product.parse_textbook_item'
       AND e.input_ref->>'id' IN (SELECT item_id::text FROM notebook_rebuild.old_items));
CREATE TEMP TABLE retired_calls ON COMMIT DROP AS
SELECT call_id FROM ai.ai_calls JOIN retired_runs USING (execution_id);
CREATE TEMP TABLE retired_artifacts ON COMMIT DROP AS
SELECT a.artifact_id FROM domain.artifact a JOIN runtime.events e ON e.event_id = a.source_event_id
JOIN notebook_rebuild.old_spaces s ON s.space_id = e.scope_id WHERE e.scope_kind = 'learning_space';
CREATE TABLE notebook_rebuild.retired_staged AS
SELECT image_id, staged_key, byte_count, sha256 FROM interaction.answer_images
WHERE scope_id IN (SELECT space_id FROM notebook_rebuild.old_spaces) AND staged_key IS NOT NULL;

-- 先列出登记文件，明确归属后才筛选其文件事件。共享原件与教材证据不在这个集合中。
CREATE TEMP TABLE file_candidates ON COMMIT DROP AS
SELECT f.file_id, f.storage_key, f.byte_size, f.sha256 FROM runtime.file_objects f
WHERE (f.category = 'sdk_payload' AND f.file_id IN (SELECT file_id FROM notebook_rebuild.old_sdk))
   OR (f.category = 'fact' AND jsonb_array_length(f.source_refs) = 1 AND
       (f.source_refs->0->>'type', f.source_refs->0->>'id') IN (
            SELECT 'execution', execution_id::text FROM retired_runs
            UNION ALL SELECT 'bank_item', item_id::text FROM notebook_rebuild.old_items
            UNION ALL SELECT 'supply_input', artifact_id::text FROM retired_artifacts
            UNION ALL SELECT 'answer_image', image_id::text FROM interaction.answer_images
            WHERE scope_id IN (SELECT space_id FROM notebook_rebuild.old_spaces)
       ));

CREATE TEMP TABLE retired_events ON COMMIT DROP AS
SELECT event_id, scope_kind, scope_id FROM runtime.events e
WHERE (e.scope_kind = 'learning_space' AND e.scope_id IN (SELECT space_id FROM notebook_rebuild.old_spaces))
   OR (e.event_type = 'CourseItemBankChanged'
       AND e.owner_ref->>'id' IN (SELECT item_id::text FROM notebook_rebuild.old_items))
   OR e.source_execution_ref IN (SELECT execution_id FROM retired_runs);
ALTER TABLE retired_events ADD PRIMARY KEY (event_id);

-- 仍有保留事件直接引用的文件独立列出，不交给物理删除。SDK 的外部引用由隔离命名空间约束。
CREATE TABLE notebook_rebuild.held_files AS
WITH referenced AS (
    SELECT DISTINCT m[1]::uuid AS file_id
    FROM runtime.events e
    CROSS JOIN LATERAL regexp_matches(e.payload::text,
        '[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}', 'g') AS m
    WHERE e.scope_kind NOT IN ('file','event_delivery')
      AND NOT EXISTS (SELECT FROM retired_events t WHERE t.event_id=e.event_id)
)
SELECT f.file_id, f.storage_key FROM file_candidates f JOIN referenced USING (file_id);
CREATE TABLE notebook_rebuild.retired_files AS
SELECT file_id, storage_key, byte_size, sha256 FROM file_candidates
WHERE file_id NOT IN (SELECT file_id FROM notebook_rebuild.held_files);
ALTER TABLE notebook_rebuild.retired_files ADD PRIMARY KEY (file_id);

INSERT INTO retired_events
SELECT event_id, scope_kind, scope_id FROM runtime.events
WHERE scope_kind = 'file' AND scope_id IN (SELECT file_id FROM notebook_rebuild.retired_files);
CREATE TEMP TABLE retired_handoffs ON COMMIT DROP AS
SELECT handoff_id FROM runtime.handoffs
WHERE (source_ref->>'type', source_ref->>'id') IN (
    SELECT 'event', event_id::text FROM retired_events
    UNION ALL SELECT 'execution', execution_id::text FROM retired_runs
    UNION ALL SELECT 'wait', wait_id::text FROM runtime.waits JOIN retired_runs USING (execution_id)
);
INSERT INTO retired_events
SELECT event_id, scope_kind, scope_id FROM runtime.events
WHERE scope_kind = 'event_delivery' AND scope_id IN (SELECT handoff_id FROM retired_handoffs);

-- 新基准的投递可能正在等待隔离环境的消费端开启，不能影响本次旧消息的清理。
DO $guard$
BEGIN
    IF EXISTS (
        SELECT FROM runtime.handoffs JOIN retired_handoffs USING (handoff_id)
        WHERE state NOT IN ('delivered','exhausted')
    ) THEN
        RAISE EXCEPTION '仍有待消费或正在处理的旧消息';
    END IF;
END;
$guard$;

SELECT (SELECT count(*) FROM notebook_rebuild.old_items) AS old_items,
       (SELECT count(*) FROM domain.object_version v JOIN notebook_rebuild.old_items i
         ON i.item_id = v.object_id) AS old_versions,
       (SELECT count(*) FROM notebook_rebuild.old_spaces) AS old_spaces,
       (SELECT count(*) FROM replacements) AS new_anchors,
       (SELECT count(*) FROM retired_runs) AS old_runs,
       (SELECT count(*) FROM retired_events) AS old_events,
       (SELECT count(*) FROM notebook_rebuild.retired_files) AS retired_files,
       (SELECT count(*) FROM notebook_rebuild.held_files) AS held_files;

-- 清单已核对覆盖本副本全部旧空间。仅清空纯空间投影，无 CASCADE，保留配置、课程采纳方案和目标。
TRUNCATE TABLE
    interaction.activities, interaction.activity_heads, interaction.activity_revisions,
    interaction.answer_feedback, interaction.answer_images, interaction.context_bundles,
    interaction.decision_records, interaction.detection_confirmations, interaction.detection_pages,
    interaction.detection_plans, interaction.detection_preparations, interaction.detection_rounds,
    interaction.help_facts, interaction.input_results, interaction.inputs, interaction.memory_heads,
    interaction.memory_revisions, interaction.message_assignments, interaction.messages,
    interaction.opportunity_closures, interaction.plan_progress, interaction.plan_revisions,
    interaction.practice_requests, interaction.presentations, interaction.round_revisions,
    interaction.space_memory_heads, interaction.space_memory_revisions, interaction.space_runtime,
    interaction.submissions, interaction.task_uses, interaction.teaching_opportunities,
    evaluation.goal_calculation_input, evaluation.goal_current, evaluation.goal_evaluation,
    evaluation.evaluation_input, evaluation.interpretation, evaluation.evaluation_progress,
    evaluation.evidence, evaluation.belief_current, evaluation.belief_revision,
    evaluation.mastery_head, evaluation.mastery_snapshot,
    product.learning_space, product.space_adoption;
DELETE FROM product.command_receipt p
WHERE p.action = 'product.open_learning_space'
   OR (p.action LIKE 'interaction.%' AND p.scope_id IN (
       SELECT space_id::text FROM notebook_rebuild.old_spaces))
   OR (p.action = 'product.build_anchors' AND p.request_id IN (
       SELECT h.details->>'request_id' FROM product.anchor_history h
       JOIN notebook_rebuild.old_anchor_history USING (id)));
DELETE FROM product.anchor_history WHERE id IN (SELECT id FROM notebook_rebuild.old_anchor_history);
DELETE FROM domain.command_receipt
WHERE action = 'domain.manage_course_item' AND EXISTS (
    SELECT FROM notebook_rebuild.old_items i
    WHERE strpos(result_ref::text, i.item_id::text) > 0
       OR strpos(normalized_input::text, i.item_id::text) > 0
);
DELETE FROM domain.supply_batch WHERE scope_id IN (SELECT space_id FROM notebook_rebuild.old_spaces);
DELETE FROM domain.artifact WHERE artifact_id IN (SELECT artifact_id FROM retired_artifacts);

-- 新基准保留正式引用和完整 proof。先撤旧引用，再移除旧题目录和版本双向关联。
DELETE FROM product.item_match_job WHERE item_id IN (SELECT item_id FROM notebook_rebuild.old_items);
DELETE FROM domain.item_task_link WHERE item_id IN (SELECT item_id FROM notebook_rebuild.old_items);
DELETE FROM domain.anchor_reference WHERE item_id IN (SELECT item_id FROM notebook_rebuild.old_items);
DELETE FROM domain.bank_entry WHERE item_id IN (SELECT item_id FROM notebook_rebuild.old_items);
DELETE FROM domain.object_reference WHERE owner_id IN (SELECT item_id FROM notebook_rebuild.old_items);
DELETE FROM domain.object_version WHERE object_id IN (SELECT item_id FROM notebook_rebuild.old_items);
DELETE FROM domain.object_identity WHERE object_id IN (SELECT item_id FROM notebook_rebuild.old_items);
DELETE FROM runtime.retrieval_entries WHERE object_kind = 'item'
AND source_key IN (SELECT item_id::text FROM notebook_rebuild.old_items);
DELETE FROM runtime.retrieval_updates WHERE event_id IN (SELECT event_id FROM retired_events);

DELETE FROM runtime.delivery_failures WHERE handoff_id IN (SELECT handoff_id FROM retired_handoffs);
DELETE FROM runtime.handoff_attempts WHERE handoff_id IN (SELECT handoff_id FROM retired_handoffs);
DELETE FROM runtime.handoffs WHERE handoff_id IN (SELECT handoff_id FROM retired_handoffs);
DELETE FROM runtime.subscription_receipts WHERE event_id IN (SELECT event_id FROM retired_events);
DELETE FROM runtime.projection_receipts WHERE event_id IN (SELECT event_id FROM retired_events);
DELETE FROM runtime.wait_handling WHERE wait_id IN (
    SELECT wait_id FROM runtime.waits JOIN retired_runs USING (execution_id)
);
DELETE FROM runtime.waits WHERE execution_id IN (SELECT execution_id FROM retired_runs);
DELETE FROM runtime.published_results WHERE execution_id IN (SELECT execution_id FROM retired_runs);
DELETE FROM runtime.result_attempts WHERE trigger_event_id IN (SELECT event_id FROM retired_events);
DELETE FROM runtime.expected_results WHERE execution_id IN (SELECT execution_id FROM retired_runs);

-- 双向非延迟外键必须在同一 SQL 语句末同时满足，不能先改单边状态或停用约束。
DELETE FROM ai.tool_actions WHERE call_id IN (SELECT call_id FROM retired_calls);
DELETE FROM ai.model_requests WHERE call_id IN (SELECT call_id FROM retired_calls);
DELETE FROM ai.ai_call_attempts WHERE call_id IN (SELECT call_id FROM retired_calls);
WITH cleared AS (
    DELETE FROM ai.ai_candidates WHERE call_id IN (SELECT call_id FROM retired_calls)
)
DELETE FROM ai.ai_calls WHERE call_id IN (SELECT call_id FROM retired_calls);
DELETE FROM ai.execution_usage WHERE execution_id IN (SELECT execution_id FROM retired_runs);
DELETE FROM ai.execution_configs WHERE execution_id IN (SELECT execution_id FROM retired_runs);
DELETE FROM runtime.step_results WHERE execution_id IN (SELECT execution_id FROM retired_runs);
DELETE FROM runtime.execution_authorizations WHERE execution_id IN (SELECT execution_id FROM retired_runs);
WITH cleared AS (
    DELETE FROM runtime.execution_attempts WHERE execution_id IN (SELECT execution_id FROM retired_runs)
)
DELETE FROM runtime.executions WHERE execution_id IN (SELECT execution_id FROM retired_runs);
DELETE FROM runtime.file_objects WHERE file_id IN (SELECT file_id FROM notebook_rebuild.retired_files);
DELETE FROM runtime.events WHERE event_id IN (SELECT event_id FROM retired_events);
-- 保留仍有事件的课程序列，不重写或重排历史正文。
DELETE FROM runtime.scope_event_heads h
WHERE (h.scope_kind, h.scope_id) IN (SELECT scope_kind, scope_id FROM retired_events)
  AND NOT EXISTS (SELECT FROM runtime.events e
                  WHERE (e.scope_kind, e.scope_id) = (h.scope_kind, h.scope_id));
SET CONSTRAINTS ALL IMMEDIATE;

DO $check$
BEGIN
    IF EXISTS (SELECT FROM domain.object_identity i JOIN notebook_rebuild.old_items o
               ON o.item_id = i.object_id)
       OR EXISTS (SELECT FROM product.learning_space)
       OR EXISTS (SELECT FROM product.space_adoption)
       OR EXISTS (SELECT FROM domain.supply_batch)
       OR EXISTS (SELECT FROM runtime.events WHERE scope_kind = 'learning_space')
       OR EXISTS (SELECT FROM runtime.executions JOIN retired_runs USING (execution_id))
       OR EXISTS (SELECT FROM product.anchor_batch JOIN retired_runs USING (execution_id))
       OR EXISTS (SELECT FROM product.anchor_history JOIN retired_runs USING (execution_id))
       OR EXISTS (SELECT * FROM domain.anchor_reference EXCEPT SELECT * FROM replacements)
       OR EXISTS (SELECT * FROM replacements EXCEPT SELECT * FROM domain.anchor_reference) THEN
        RAISE EXCEPTION '清理后存在旧空间、旧题、执行残留或新基准引用发生变化';
    END IF;
    UPDATE notebook_rebuild.run SET phase='cleaned' WHERE batch_id IN (SELECT batch_id FROM signed_run)
        AND phase='verified';
    IF NOT FOUND THEN
        RAISE EXCEPTION '签署批次状态已变化';
    END IF;
END;
$check$;

\if :dry_run
    ROLLBACK;
    \echo '预演成功，全部数据库操作已回滚。'
\else
    COMMIT;
    \echo '清理事务已提交，请在副本逐项回读后核对待清文件。'
\endif
