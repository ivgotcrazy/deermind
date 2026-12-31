"""按空间查询活动和正式消息，分页期间固定消息上界。"""

from dataclasses import dataclass
from datetime import date, datetime
from hashlib import sha256
from typing import TypedDict
from uuid import UUID
from zoneinfo import ZoneInfo

from deermind.abstractions.encoding import canonical_json
from deermind.abstractions.events import Ref
from deermind.foundation.system.public.errors import RequestError
from deermind.spaces.interaction import detection_reports
from deermind.spaces.interaction.conversation_facts import ActivityFact, RevisionFact
from deermind.spaces.interaction.public import (
    ActivityPage,
    ActivityRef,
    ActivitySearchPage,
    ActivityType,
    ActivityView,
    AnswerPart,
    CurrentConversation,
    DetectionPlanRef,
    DetectionRoundView,
    LearningRecord,
    MessagePage,
    MessageView,
    RecordFilter,
    RecordStatus,
    RetryableWork,
    RunState,
    StudentQuestionPart,
    SubmittedAnswerView,
    UnitResult,
)
from sqlalchemy import text
from sqlalchemy.engine import RowMapping
from sqlalchemy.ext.asyncio import AsyncConnection

_ACTIVITY = """
    SELECT to_jsonb(a)-'source_event_id' AS identity,
           to_jsonb(r)-'source_event_id' AS position,
           EXISTS (SELECT 1 FROM interaction.activities c
                   WHERE c.scope_id=a.scope_id AND c.parent_id=a.activity_id) AS has_children
    FROM interaction.activities a
    JOIN interaction.activity_heads h USING(activity_id)
    JOIN interaction.activity_revisions r USING(activity_id,revision)
"""


@dataclass(frozen=True)
class ActivityState:
    """当前活动身份和修订，均来自同一查询。"""

    identity: ActivityFact
    position: RevisionFact
    has_children: bool

    def view(self) -> ActivityView:
        """返回目录与标题栏需要显示的字段。"""
        activity, revision = self.identity, self.position
        return ActivityView(
            activity_ref=ActivityRef(activity_id=activity.activity_id, revision=revision.revision),
            type=activity.type,
            name=activity.name,
            started_at=activity.started_at,
            parent_id=activity.parent_id,
            root_id=activity.root_id,
            node_id=revision.node_id,
            lesson=revision.lesson,
            run_state=revision.run_state,
            first_message_ref=activity.first_message_ref,
            has_children=self.has_children,
        )


def _state(row: RowMapping) -> ActivityState:
    return ActivityState(
        ActivityFact.model_validate_json(canonical_json(row["identity"])),
        RevisionFact.model_validate_json(canonical_json(row["position"])),
        bool(row["has_children"]),
    )


async def activity_at(db: AsyncConnection, scope: UUID, activity: UUID) -> ActivityState:
    """只读取指定空间中的活动。"""
    row = (
        (
            await db.execute(
                text(_ACTIVITY + " WHERE a.scope_id=:scope AND a.activity_id=:id"),
                {"scope": scope, "id": activity},
            )
        )
        .mappings()
        .one_or_none()
    )
    if row is None:
        raise RequestError(404, "not_found", "找不到这个活动。")
    return _state(row)


async def lineage(db: AsyncConnection, scope: UUID, leaf: UUID) -> list[ActivityState]:
    """读取从根到叶的路径，一次查询取得所有当前修订。"""
    found = await db.execute(
        text(
            """
            WITH RECURSIVE paths AS (
                SELECT activity_id,parent_id,0 AS depth FROM interaction.activities
                WHERE scope_id=:scope AND activity_id=:leaf
                UNION ALL
                SELECT a.activity_id,a.parent_id,p.depth+1 FROM interaction.activities a
                JOIN paths p ON p.parent_id=a.activity_id WHERE a.scope_id=:scope
            )
            """
            + _ACTIVITY
            + " JOIN paths p ON p.activity_id=a.activity_id ORDER BY p.depth DESC"
        ),
        {"scope": scope, "leaf": leaf},
    )
    return [_state(row) for row in found.mappings()]


async def retryable_work(
    db: AsyncConnection, scope: UUID, principal: str, adoption: str
) -> RetryableWork | None:
    """只读定位仍有重试资格的失败输入，供页面回读和命令持锁复核共用。"""
    row = (
        (
            await db.execute(
                text("""
                SELECT i.request_id, e.execution_id AS execution_ref,
                    CASE WHEN i.kind='answer' THEN 'interaction.submit_answer'
                         ELSE e.entry_ref END AS action
                FROM interaction.space_runtime p
                JOIN interaction.inputs i ON i.scope_id=p.scope_id AND i.turn_epoch=p.turn_epoch
                JOIN runtime.executions e ON e.scope_id=i.scope_id
                    AND e.input_ref->>'id'=i.input_id::text
                JOIN runtime.execution_authorizations a USING (execution_id)
                WHERE p.scope_id=:scope AND p.active_input_id IS NULL AND e.state='failed'
                    AND e.scope_kind='learning_space' AND e.owner='interaction'
                    AND e.entry_ref IN ('interaction.handle_input','interaction.prepare_detection',
                                        'interaction.submit_answer')
                    AND NOT EXISTS (SELECT 1 FROM interaction.submissions s
                        WHERE s.source_input_ref=i.input_id AND (s.round_id IS NOT NULL
                            OR s.answer->>'grading_version'='2'))
                    AND a.initiator_ref->>'id'=:principal AND a.basis_refs->0->>'id'=:adoption
                    AND a.allowed_actions @> '["retry"]'::jsonb
            """),
                {"scope": scope, "principal": principal, "adoption": adoption},
            )
        )
        .mappings()
        .one_or_none()
    )
    return RetryableWork.model_validate(dict(row)) if row is not None else None


async def current(db: AsyncConnection, scope: UUID) -> CurrentConversation:
    """读取当前叶和消息顺序。没有活动时返回空路径。"""
    row = (
        await db.execute(
            text(
                "SELECT current_leaf_ref,active_input_id,last_message_seq "
                "FROM interaction.space_runtime WHERE scope_id=:scope"
            ),
            {"scope": scope},
        )
    ).one_or_none()
    leaf = row.current_leaf_ref if row else None
    path = [state.view() for state in await lineage(db, scope, leaf)] if leaf else []
    active = row.active_input_id if row else None
    round_view = await current_round(db, leaf) if leaf and path[-1].type == "detection" else None
    prepared = (
        await db.scalar(
            text("""
        SELECT h.plan_id FROM interaction.detection_plans h
        JOIN interaction.plan_progress p USING(plan_id)
        JOIN interaction.plan_revisions v ON (p.plan_id,p.plan_revision)=(v.plan_id,v.revision)
        WHERE h.scope_id=:scope AND h.activity_id=:activity AND p.status='prepared'
          AND v.source_revision=:revision AND NOT EXISTS(
            SELECT 1 FROM interaction.messages m WHERE m.scope_id=h.scope_id
            AND m.message_seq=(SELECT last_message_seq FROM interaction.space_runtime
                WHERE scope_id=h.scope_id)
            AND m.source_input_ref IS DISTINCT FROM h.source_input_ref
            AND m.source_input_ref IS DISTINCT FROM (SELECT active_input_id
                FROM interaction.space_runtime
                WHERE scope_id=h.scope_id)
          ) ORDER BY h.created_at DESC LIMIT 1
        """),
            {"scope": scope, "activity": leaf, "revision": path[-1].activity_ref.revision},
        )
        if path and path[-1].type != "detection"
        else None
    )
    return CurrentConversation(
        prepared_plan=DetectionPlanRef(plan_id=prepared, revision=1) if prepared else None,
        current_activity=path[-1] if path else None,
        path=path,
        active_input_id=active,
        allowed_actions=(
            []
            if not path or active or path[-1].type == "detection"
            else ["finish"]
            if path[-1].type == "free_chat"
            else ["pause", "finish"]
        ),
        latest_message_seq=row.last_message_seq if row else 0,
        current_round=round_view,
    )


class LifecycleContext(TypedDict):
    """为动作识别提供当前活动、返回位置和可恢复清单，正式提交时仍须复核。"""

    enabled: bool
    current: str
    path: list[str]
    return_on_finish: str | None
    awaiting_feedback: bool
    can_continue: bool
    paused: list[dict[str, str]]


async def lifecycle_context(
    db: AsyncConnection, scope: UUID, current: CurrentConversation
) -> LifecycleContext:
    """只列本空间可恢复的叶活动，供本轮识别；提交时再查一次。"""
    paused = await db.execute(
        text(
            "SELECT a.activity_id,a.name FROM interaction.activities a "
            "JOIN interaction.activity_heads h USING(activity_id) "
            "JOIN interaction.activity_revisions r USING(activity_id,revision) "
            "WHERE a.scope_id=:scope AND a.guide_ref IS NOT NULL "
            "AND r.run_state='paused' AND NOT EXISTS ("
            "SELECT 1 FROM interaction.activities c "
            "JOIN interaction.activity_heads ch USING(activity_id) "
            "JOIN interaction.activity_revisions cr USING(activity_id,revision) "
            "WHERE c.parent_id=a.activity_id AND cr.run_state='paused') "
            "ORDER BY r.created_at DESC,a.activity_id LIMIT 20"
        ),
        {"scope": scope},
    )
    leaf = current.current_activity
    state = await activity_at(db, scope, leaf.activity_ref.activity_id) if leaf else None
    return {
        "enabled": bool(state and state.identity.guide_ref),
        "current": leaf.type if leaf else "free_chat",
        "path": [item.name for item in current.path],
        "return_on_finish": current.path[-2].name if len(current.path) >= 2 else None,
        "awaiting_feedback": bool(state and state.position.reason == "awaiting_feedback"),
        "can_continue": bool(current.current_round and current.current_round.can_continue),
        "paused": [{"id": str(row.activity_id), "name": row.name} for row in paused],
    }


async def current_round(db: AsyncConnection, activity_id: UUID) -> DetectionRoundView | None:
    """回读活动的最近检测轮与题单进度，用剩余项判断能否继续。"""
    row = (
        await db.execute(
            text(
                "SELECT r.round_id,r.task_use_ref,r.plan_id,r.plan_revision,rr.revision,rr.state, "
                "jsonb_array_length(v.items) AS total,"
                "jsonb_array_length(p.system_unmeasured_items)+"
                "(SELECT count(*) "
                "FROM interaction.detection_rounds used "
                "WHERE (used.plan_id,used.plan_revision)=(r.plan_id,r.plan_revision)) AS ordinal, "
                "(p.status='confirmed' AND jsonb_array_length(v.items)>"
                "jsonb_array_length(p.system_unmeasured_items)+(SELECT count(*) "
                "FROM interaction.detection_rounds used WHERE (used.plan_id,used.plan_revision)="
                "(r.plan_id,r.plan_revision))) AS remaining "
                "FROM interaction.detection_rounds r "
                "JOIN interaction.round_revisions rr USING(round_id) "
                "JOIN interaction.plan_revisions v "
                "ON (v.plan_id,v.revision)=(r.plan_id,r.plan_revision) "
                "JOIN interaction.plan_progress p "
                "ON (p.plan_id,p.plan_revision)=(r.plan_id,r.plan_revision) "
                "WHERE r.activity_id=:activity ORDER BY r.opened_at DESC, rr.revision DESC LIMIT 1"
            ),
            {"activity": activity_id},
        )
    ).one_or_none()
    if row is None:
        return None
    return DetectionRoundView(
        round_ref=Ref(
            owner="interaction", type="round", id=str(row.round_id), revision=row.revision
        ),
        task_use_ref=Ref(owner="interaction", type="task_use", id=str(row.task_use_ref)),
        plan_ref=DetectionPlanRef(plan_id=row.plan_id, revision=row.plan_revision),
        state=row.state,
        ordinal=row.ordinal,
        total=row.total,
        # 轮次已关闭且题单仍有剩余项时，才允许续做。
        can_continue=row.state == "closed" and row.remaining,
    )


def _cursor(token: str, cursor: str | None) -> str | None:
    if cursor is None:
        return None
    prefix, separator, value = cursor.partition(".")
    # 游标摘要须与当前查询维度匹配，且三段完整，否则判无效。
    if prefix != token or not separator or not value:
        raise RequestError(400, "invalid_cursor", "这个游标不属于当前查询。")
    return value


def _token(*values: str) -> str:
    return sha256(canonical_json(list(values)).encode()).hexdigest()


async def _with_topics(
    db: AsyncConnection, scope: UUID, items: list[ActivityView]
) -> list[ActivityView]:
    """检测目录优先显示第一道正式题的标题，历史页无需下载聊天。"""
    ids = [item.activity_ref.activity_id for item in items if item.type == "detection"]
    if not ids:
        return items
    titles = await db.execute(
        text("""
        SELECT DISTINCT ON (s.activity_id) s.activity_id, p.part->>'title'
        FROM interaction.message_assignments s JOIN interaction.messages m USING(message_id)
        CROSS JOIN LATERAL jsonb_array_elements(m.parts) WITH ORDINALITY AS p(part, ordinal)
        WHERE m.scope_id=:scope AND s.activity_id=ANY(CAST(:ids AS uuid[]))
          AND p.part->>'type'='question' AND p.part->>'purpose'='detection'
        ORDER BY s.activity_id,m.message_seq,p.ordinal
    """),
        {"scope": scope, "ids": ids},
    )
    topics = dict(titles.tuples().all())
    return [
        item.model_copy(update={"topic": topics.get(item.activity_ref.activity_id)})
        for item in items
    ]


async def check_open(db: AsyncConnection, scope: UUID, activity: UUID) -> None:
    closed = await db.scalar(
        text("""
        SELECT EXISTS(SELECT 1 FROM interaction.daily_challenge c
        WHERE c.scope_id=:scope AND c.activity_id=:activity
          AND (c.day!=:day OR c.invalid OR EXISTS(
            SELECT 1 FROM interaction.submissions s WHERE s.activity_id=c.activity_id)))
    """),
        {
            "scope": scope,
            "activity": activity,
            "day": datetime.now(ZoneInfo("Asia/Shanghai")).date(),
        },
    )
    if closed:
        raise RequestError(409, "challenge_closed", "这次挑战已经结束，可以回看记录。")


async def _records(
    db: AsyncConnection,
    scope: UUID,
    token: str,
    anchor: str | None,
    limit: int,
    keyword: str,
    day: date | None,
    kind: str,
    status: RecordStatus | None,
) -> ActivitySearchPage:
    """先按根活动筛选和分页，命中子活动也只显示一条记录。"""
    previous = None
    try:
        if anchor:
            previous = UUID(anchor)
    except ValueError as exc:
        raise RequestError(400, "invalid_cursor", "学习记录游标无效。") from exc
    query = f"""
        WITH roots AS (
          SELECT a.activity_id AS id, coalesce(p.last_at,a.started_at) AS last_at,
            CASE WHEN d.activity_id IS NOT NULL THEN 'challenge'
                 WHEN a.type='detection' THEN 'detection'
                 WHEN a.type='free_chat' THEN 'chat' ELSE 'teaching' END AS kind,
            CASE WHEN d.activity_id IS NOT NULL AND EXISTS
                   (SELECT FROM interaction.submissions s WHERE s.activity_id=a.activity_id)
                   THEN 'done'
                 WHEN d.invalid OR d.day<:today THEN 'expired'
                 WHEN r.run_state IN ('active','waiting_child') THEN 'active'
                 WHEN r.run_state='paused' THEN 'paused'
                 WHEN r.run_state='blocked' THEN 'pending'
                 WHEN a.type='detection' THEN
                   CASE WHEN r.run_state='completed' THEN 'done' ELSE 'interrupted' END
                 ELSE 'ended' END AS status
          FROM interaction.activities a
          JOIN interaction.activity_heads h USING(activity_id)
          JOIN interaction.activity_revisions r USING(activity_id,revision)
          LEFT JOIN interaction.daily_challenge d
            ON d.scope_id=a.scope_id AND d.activity_id=a.activity_id
          LEFT JOIN LATERAL (
            SELECT max(last_at) AS last_at FROM product.participation
            WHERE space_id=a.scope_id AND root_id=a.activity_id AND
              (CAST(:day AS date) IS NULL OR day=:day)
          ) p ON true
          WHERE a.scope_id=:scope AND a.parent_id IS NULL
            AND (CAST(:day AS date) IS NULL OR p.last_at IS NOT NULL)
            AND (:keyword='' OR EXISTS (
              SELECT FROM interaction.activities child
              LEFT JOIN interaction.message_assignments s ON s.activity_id=child.activity_id
              LEFT JOIN interaction.messages m ON m.message_id=s.message_id AND m.scope_id=:scope
              LEFT JOIN LATERAL jsonb_array_elements(m.parts) AS part ON true
              WHERE child.scope_id=:scope AND child.root_id=a.activity_id
                AND (strpos(lower(child.name),lower(:keyword))>0
                  OR strpos(lower(part->>'text'),lower(:keyword))>0
                  OR strpos(lower(part->>'title'),lower(:keyword))>0)))
        ), filtered AS (
          SELECT * FROM roots
          WHERE (:kind='all' OR kind=:kind) AND (CAST(:status AS text) IS NULL OR status=:status)
        ), hits AS (
          SELECT *, (SELECT count(*) FROM filtered) AS total FROM filtered
          WHERE (CAST(:anchor AS uuid) IS NULL OR
              (last_at,id)<(SELECT last_at,id FROM roots WHERE id=:anchor))
          ORDER BY last_at DESC,id DESC LIMIT :take
        )
        SELECT root.*, hits.*, leaf.identity AS leaf_identity, leaf.position AS leaf_position,
               leaf.has_children AS leaf_children
        FROM hits
        JOIN LATERAL ({_ACTIVITY} WHERE a.activity_id=hits.id) root ON true
        LEFT JOIN LATERAL (
          {_ACTIVITY} WHERE a.scope_id=:scope AND a.root_id=hits.id
            AND hits.status IN ('paused','active') AND r.run_state IN ('active','paused')
            AND a.type!='detection' AND NOT EXISTS (
              SELECT FROM interaction.activities c
              JOIN interaction.activity_heads ch USING(activity_id)
              JOIN interaction.activity_revisions cr USING(activity_id,revision)
              WHERE c.parent_id=a.activity_id AND cr.run_state='paused')
          ORDER BY a.started_at DESC, a.activity_id DESC LIMIT 1
        ) leaf ON true
        ORDER BY hits.last_at DESC,hits.id DESC
    """
    result = await db.execute(
        text(query),
        {
            "scope": scope,
            "day": day,
            "kind": kind,
            "status": status,
            "keyword": keyword,
            "anchor": previous,
            "today": datetime.now(ZoneInfo("Asia/Shanghai")).date(),
            "take": limit + 1,
        },
    )
    rows = result.mappings().all()
    records = [
        LearningRecord(
            root_id=row["id"],
            kind=row["kind"],
            status=row["status"],
            last_at=row["last_at"],
            resume=ActivityState(
                ActivityFact.model_validate_json(canonical_json(row["leaf_identity"])),
                RevisionFact.model_validate_json(canonical_json(row["leaf_position"])),
                bool(row["leaf_children"]),
            ).view()
            if row["leaf_identity"]
            else None,
        )
        for row in rows[:limit]
    ]
    return ActivitySearchPage(
        items=await _with_topics(db, scope, [_state(row).view() for row in rows[:limit]]),
        match_ids=[rec.root_id for rec in records],
        continuable_ids=[rec.root_id for rec in records if rec.resume],
        records=records,
        record_count=rows[0]["total"] if rows else 0,
        next_cursor=f"{token}.{records[-1].root_id}" if len(rows) > limit else None,
    )


async def search(
    db: AsyncConnection,
    account: UUID,
    scope: UUID,
    kind: ActivityType | None,
    state: RunState | None,
    since: datetime | None,
    cursor: str | None,
    limit: int,
    keyword: str = "",
    learning_only: bool = False,
    continuable: bool = False,
    day: date | None = None,
    record_type: RecordFilter | None = None,
    record_status: RecordStatus | None = None,
) -> ActivitySearchPage:
    """先对整个空间的匹配项分页，再在同一句查询中补齐各自的祖先。"""
    token = _token(
        str(account),
        str(scope),
        "activity_search",
        str(kind),
        str(state),
        str(since),
        keyword,
        str(learning_only),
        str(continuable),
        str(day),
        str(record_type),
        str(record_status),
    )
    anchor = _cursor(token, cursor)
    if record_type or record_status:
        if kind or state or since or learning_only or continuable:
            raise RequestError(400, "invalid_filter", "请使用学习记录的类型和状态筛选。")
        return await _records(
            db, scope, token, anchor, limit, keyword, day, record_type or "all", record_status
        )
    conditions = ["a.scope_id=:scope"]
    values: dict[str, object] = {"scope": scope, "limit": limit, "take": limit + 1}
    if learning_only:
        conditions.append("a.type!='free_chat'")
    can_continue = """r.run_state IN ('active','paused') AND a.type!='detection'
        AND NOT EXISTS (SELECT 1 FROM interaction.activities c
          JOIN interaction.activity_heads ch USING(activity_id)
          JOIN interaction.activity_revisions cr USING(activity_id,revision)
          WHERE c.parent_id=a.activity_id AND cr.run_state='paused')"""
    can_continue += """
        AND NOT EXISTS(SELECT FROM interaction.daily_challenge dc
          WHERE dc.activity_id=a.root_id AND (dc.day!=:today OR dc.invalid OR EXISTS(
               SELECT FROM interaction.submissions ds WHERE ds.activity_id=dc.activity_id)))"""
    values["today"] = datetime.now(ZoneInfo("Asia/Shanghai")).date()
    if continuable:
        conditions.append(can_continue)
    if keyword:
        conditions.append("""(strpos(lower(a.name),lower(:keyword))>0 OR EXISTS (
            SELECT 1 FROM interaction.message_assignments s
            JOIN interaction.messages m USING(message_id)
            CROSS JOIN LATERAL jsonb_array_elements(m.parts) AS p(part)
            WHERE s.activity_id=a.activity_id AND m.scope_id=:scope AND
            (strpos(lower(p.part->>'text'),lower(:keyword))>0
             OR strpos(lower(p.part->>'title'),lower(:keyword))>0)))""")
        values["keyword"] = keyword
    if kind:
        conditions.append("a.type=:kind")
        values["kind"] = kind
    if state == "active":
        conditions.append("r.run_state IN ('active','waiting_child')")
    elif state:
        conditions.append("r.run_state=:state")
        values["state"] = state
    if day:
        conditions.append("""a.parent_id IS NULL AND EXISTS (
            SELECT 1 FROM product.participation p
            WHERE p.space_id=a.scope_id AND p.root_id=a.activity_id AND p.day=:day)""")
        values["day"] = day
    if since:
        conditions.append("a.started_at>=:since")
        values["since"] = since
    ordering = "a.started_at"
    if continuable or day:
        ordering = """coalesce((SELECT max(p.last_at) FROM product.participation p
            WHERE p.space_id=a.scope_id AND p.root_id=a.root_id
            AND (CAST(:filter_day AS date) IS NULL OR p.day=:filter_day)),a.started_at)"""
        values["filter_day"] = day
    if anchor:
        try:
            previous = await activity_at(db, scope, UUID(anchor))
        except (ValueError, RequestError) as error:
            raise RequestError(400, "invalid_cursor", "找不到游标对应的活动。") from error
        conditions.append(f"({ordering},a.activity_id)<(:anchor_time,:anchor_id)")
        last = await db.scalar(
            text(f"SELECT {ordering} FROM interaction.activities a WHERE a.activity_id=:id"),
            {**values, "id": previous.identity.activity_id},
        )
        values.update(anchor_time=last, anchor_id=previous.identity.activity_id)
    where = " AND ".join(conditions)
    query = f"""
        WITH RECURSIVE candidates AS (
            SELECT a.activity_id,a.parent_id,{ordering} AS started_at,
                   ({can_continue}) AS continuable
            FROM interaction.activities a
            JOIN interaction.activity_heads h USING(activity_id)
            JOIN interaction.activity_revisions r USING(activity_id,revision)
            WHERE {where} ORDER BY started_at DESC,a.activity_id DESC LIMIT :take
        ), hits AS (
            SELECT * FROM candidates ORDER BY started_at DESC,activity_id DESC LIMIT :limit
        ), paths(activity_id,parent_id) AS (
            SELECT activity_id,parent_id FROM hits
            UNION
            SELECT a.activity_id,a.parent_id FROM interaction.activities a
            JOIN paths p ON p.parent_id=a.activity_id WHERE a.scope_id=:scope
        ), page AS (
            {_ACTIVITY} JOIN paths p ON p.activity_id=a.activity_id WHERE a.scope_id=:scope
        )
        SELECT page.*, h.activity_id AS matched_id,h.continuable,
            (SELECT count(*) FROM candidates)>:limit AS more
        FROM page LEFT JOIN hits h ON h.activity_id=(identity->>'activity_id')::uuid
        ORDER BY h.started_at DESC NULLS LAST,h.activity_id DESC
    """
    rows = (await db.execute(text(query), values)).mappings().all()
    matched = [row["matched_id"] for row in rows if row["matched_id"] is not None]
    return ActivitySearchPage(
        items=await _with_topics(db, scope, [_state(row).view() for row in rows]),
        match_ids=matched,
        continuable_ids=[row["matched_id"] for row in rows if row["continuable"]],
        next_cursor=f"{token}.{matched[-1]}" if rows and rows[0]["more"] else None,
    )


async def directory(
    db: AsyncConnection,
    account: UUID,
    scope: UUID,
    parent: UUID | None,
    cursor: str | None,
    limit: int,
) -> ActivityPage:
    """顶层从新到旧，展开直接子活动时从早到晚。"""
    if parent is not None:
        # 展开子活动前，先校验父活动属于当前空间。
        await activity_at(db, scope, parent)
    token = _token(str(account), str(scope), "activity_tree", str(parent))
    position = _cursor(token, cursor)
    operator, direction = (">", "ASC") if parent else ("<", "DESC")
    values: dict[str, object] = {"scope": scope, "parent": parent, "limit": limit + 1}
    clause = " WHERE a.scope_id=:scope AND a.parent_id IS NOT DISTINCT FROM CAST(:parent AS uuid)"
    if position is not None:
        try:
            anchor = await activity_at(db, scope, UUID(position))
            # 游标锚点不在当前父级下，视为越界。
            if anchor.identity.parent_id != parent:
                raise ValueError("Cursor outside parent")
        except (RequestError, ValueError) as error:
            # 锚点缺失或越界，统一转换为无效游标错误。
            raise RequestError(400, "invalid_cursor", "找不到游标对应的活动。") from error
        values.update(time=anchor.identity.started_at, id=anchor.identity.activity_id)
        clause += f" AND (a.started_at,a.activity_id) {operator} (:time,:id)"
    rows = (
        (
            await db.execute(
                text(
                    _ACTIVITY + clause + f" ORDER BY a.started_at {direction},a.activity_id "
                    f"{direction} LIMIT :limit"
                ),
                values,
            )
        )
        .mappings()
        .all()
    )
    items = [_state(row).view() for row in rows[:limit]]
    next_cursor = f"{token}.{items[-1].activity_ref.activity_id}" if len(rows) > limit else None
    return ActivityPage(items=await _with_topics(db, scope, items), next_cursor=next_cursor)


async def detection_busy(
    db: AsyncConnection, scope: UUID, position: CurrentConversation | None = None
) -> bool:
    """从受理检测准备、待确认题单至检测结束，其他窗口同样不能读取个人错题。"""
    state = position or await current(db, scope)
    leaf = state.current_activity
    if state.prepared_plan or (leaf and leaf.type == "detection"):
        return True
    if not state.active_input_id:
        return False
    return bool(
        await db.scalar(
            text("""
                SELECT 1 FROM interaction.inputs i
                WHERE i.scope_id=:scope AND i.input_id=:input AND (
                    i.kind='activity_control' OR EXISTS (
                        SELECT 1 FROM interaction.detection_preparations d
                        WHERE d.input_id=i.input_id
                    )
                )
            """),
            {"scope": scope, "input": state.active_input_id},
        )
    )


async def attach_submitted_answers(
    db: AsyncConnection,
    scope: UUID,
    items: list[MessageView],
    *,
    position: CurrentConversation | None = None,
) -> None:
    """按已出示的消息与用题身份批量补读本页作答，跳过没有题卡的消息页。"""
    cards = {
        (item.message_id, part.task_use_ref.id): part
        for item in items
        for part in item.parts
        if isinstance(part, StudentQuestionPart) and part.purpose in {"practice", "detection"}
    }
    hidden = bool(position and await detection_busy(db, scope, position))
    if position and not hidden:
        await detection_reports.attach(db, scope, items)
    if not cards:
        return
    answers = await db.execute(
        text("""
            SELECT u.provided_message_ref, u.task_use_id, s.answer->>'text',
                   s.answer->'parts', s.accepted_at,
                   CASE WHEN s.answer->>'grading_version'='2' THEN
                     CASE WHEN c.outcome='invalid' THEN 'invalid'
                          WHEN f.grade_state='failed' THEN 'failed'
                          WHEN f.grade_state IS NULL
                            OR (s.round_id IS NOT NULL AND c.outcome IS NULL)
                          THEN 'pending' ELSE 'ready' END END,
                   CASE WHEN u.purpose='practice' OR (
                       r.run_state IN ('completed','cancelled') AND NOT EXISTS (
                           SELECT 1 FROM interaction.space_runtime p
                           JOIN interaction.activities a ON a.activity_id=p.current_leaf_ref
                           WHERE p.scope_id=u.scope_id AND a.type='detection'
                       )
                   ) THEN CASE WHEN s.answer->>'grading_version'='2' THEN f.results
                     ELSE COALESCE(f.results, s.answer->'program_results') END END,
                   f.results IS NULL AND EXISTS (
                       SELECT 1 FROM runtime.executions e
                       WHERE e.scope_id=u.scope_id AND e.entry_ref='interaction.submit_answer'
                         AND e.input_ref->>'id'=s.source_input_ref::text
                         AND e.state IN ('failed','cancelled')
                   )
            FROM interaction.task_uses u
            JOIN interaction.submissions s ON s.scope_id=u.scope_id
                AND s.task_use_ref=u.task_use_id AND s.activity_id=u.activity_id
                AND s.round_id IS NOT DISTINCT FROM u.round_id
            JOIN interaction.activity_heads h ON h.activity_id=u.activity_id
            JOIN interaction.activity_revisions r
                ON (r.activity_id,r.revision)=(h.activity_id,h.revision)
            LEFT JOIN LATERAL (
                SELECT feedback->'unit_results' AS results,
                       feedback#>>'{grading,state}' AS grade_state FROM interaction.answer_feedback
                WHERE submission_id=s.submission_id
                ORDER BY created_at DESC,feedback_id DESC LIMIT 1
            ) f ON true
            LEFT JOIN evaluation.answer_completion c
              ON c.submission_id=s.submission_id AND c.scope_id=s.scope_id
            WHERE u.scope_id=:scope AND u.provided_message_ref=ANY(CAST(:messages AS uuid[]))
            ORDER BY s.accepted_at, s.submission_id
        """),
        {"scope": scope, "messages": list({message for message, _ in cards})},
    )
    for message_id, use_id, answer, parts, submitted_at, grading_state, results, failed in answers:
        card = cards.get((message_id, str(use_id)))
        if card is None or not isinstance(answer, str):
            continue
        if hidden and card.purpose == "detection":
            grading_state = None
            results = None
        if grading_state and grading_state != "ready":
            results = None
        saved = [AnswerPart.model_validate_json(canonical_json(p)) for p in parts]
        units = [UnitResult.model_validate(r) for r in results] if results else []
        if failed and results is not None:
            # 反馈失败只影响待判问。检测保密期 results 为 NULL，仍不展示任何结论。
            known = {u.unit_key: u for u in units}
            units = [
                known.get(part.unit_key)
                or UnitResult(
                    unit_key=part.unit_key,
                    status="unknown",
                    missing_keys=part.missing,
                    incorrect_keys=[],
                    reason="反馈未能完成，你的作答已保存。",
                )
                for part in saved
            ]
        card.submitted_answers.append(
            SubmittedAnswerView(
                text=answer,
                parts=saved,
                submitted_at=submitted_at,
                unit_results=units,
                grading_state=grading_state,
            )
        )


async def messages(
    db: AsyncConnection,
    account: UUID,
    scope: UUID,
    activity: UUID | None,
    anchor: UUID | None,
    after: int,
    cursor: str | None,
    limit: int,
) -> MessagePage:
    """顺序补读空间消息，或按同一顺序回看指定活动及其全部后代。"""
    if activity is not None:
        # 指定活动时先校验其属于当前空间。
        await activity_at(db, scope, activity)
    stream = "activity_subtree" if activity is not None else "messages"
    token = _token(str(account), str(scope), stream, str(activity), str(anchor))
    position = _cursor(token, cursor)
    upper = (await current(db, scope)).latest_message_seq
    if position is not None:
        pair = position.split(",")
        # 游标须为“序号,上界”两位纯数字。
        if len(pair) != 2 or any(not entry.isascii() or not entry.isdigit() for entry in pair):
            raise RequestError(400, "invalid_cursor", "消息续页位置不正确。")
        after, fixed_upper = map(int, pair)
        if not 0 <= after <= fixed_upper <= upper:
            raise RequestError(400, "invalid_cursor", "消息续页范围不正确。")
        # 续页沿用首屏上界，避免回看期间的新消息混入本次结果。
        upper = fixed_upper
    elif anchor is not None:
        anchor_seq = await db.scalar(
            text(
                "SELECT message_seq FROM interaction.messages "
                "WHERE scope_id=:scope AND message_id=:id"
            ),
            {"scope": scope, "id": anchor},
        )
        if not isinstance(anchor_seq, int):
            raise RequestError(404, "not_found", "找不到这条聊天记录。")
        # 给锚点前的对话预留部分首屏，方便读者理解这条消息的上下文。
        after = max(0, anchor_seq - max(1, limit // 3))
    if after > upper:
        raise RequestError(400, "invalid_request", "消息起点超过当前记录范围。")
    # 活动目录的展开状态与回看范围无关；普通聊天仍直接扫描空间消息序号。
    subtree = (
        """
        WITH RECURSIVE branch(activity_id) AS (
            SELECT activity_id FROM interaction.activities
            WHERE scope_id=:scope AND activity_id=:activity
            UNION ALL
            SELECT child.activity_id FROM interaction.activities child
            JOIN branch ON child.parent_id=branch.activity_id WHERE child.scope_id=:scope
        )
    """
        if activity is not None
        else ""
    )
    in_branch = "AND a.activity_id IN (SELECT activity_id FROM branch) " if subtree else ""
    rows = (
        await db.scalars(
            text(
                subtree + "SELECT (to_jsonb(m)-'source_event_id'-'scope_id'-'source_input_ref'"
                "-'source_trigger_ref') || jsonb_build_object("
                "'reference',CASE WHEN m.role='student' THEN i.input->'reference' END,"
                "'activity_ref',"
                "CASE WHEN a.activity_id IS NULL THEN NULL ELSE "
                "jsonb_build_object('activity_id',a.activity_id,'revision',h.revision) END) "
                "FROM interaction.messages m "
                "LEFT JOIN interaction.inputs i ON i.input_id=m.source_input_ref "
                "AND i.scope_id=m.scope_id "
                "LEFT JOIN interaction.message_assignments a USING(message_id) "
                "LEFT JOIN interaction.activity_heads h USING(activity_id) "
                "WHERE m.scope_id=:scope AND m.message_seq>:after AND m.message_seq<=:upper "
                + in_branch
                + "ORDER BY m.message_seq LIMIT :limit"
            ),
            {
                "scope": scope,
                "after": after,
                "upper": upper,
                "activity": activity,
                "limit": limit + 1,
            },
        )
    ).all()
    items = [MessageView.model_validate_json(canonical_json(row)) for row in rows[:limit]]
    last = items[-1].message_seq if items else after
    return MessagePage(
        items=items,
        next_cursor=f"{token}.{last},{upper}" if len(rows) > limit else None,
        last_seq=last,
        upper_seq=upper,
    )
