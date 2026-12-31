"""按实际参与日、原题和能力版本增量汇总学生成长。"""

from alembic import op

revision = "0074_learning_growth"
down_revision = "0073_retest_deferral"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("""
        CREATE TABLE interaction.daily_challenge (
            scope_id uuid NOT NULL, day date NOT NULL, challenge_ref uuid NOT NULL,
            checked_at timestamptz NOT NULL, adoption_ref uuid NOT NULL,
            source_kind text, content_key text, topic text, fixed jsonb,
            activity_id uuid, invalid boolean NOT NULL, source_event_id uuid NOT NULL,
            PRIMARY KEY(scope_id,day), UNIQUE(challenge_ref), UNIQUE(activity_id)
        );
        GRANT SELECT,INSERT,UPDATE ON interaction.daily_challenge TO deermind_app;

        CREATE TABLE product.participation (
            space_id uuid NOT NULL, day date NOT NULL, root_id uuid NOT NULL,
            last_at timestamptz NOT NULL, credited_at timestamptz,
            PRIMARY KEY(space_id, day, root_id)
        );
        CREATE INDEX participation_roots ON product.participation(space_id, root_id, last_at);
        CREATE TABLE product.first_success (
            space_id uuid NOT NULL, category text NOT NULL, object_key text NOT NULL,
            first_at timestamptz NOT NULL, source_event_id uuid NOT NULL,
            PRIMARY KEY(space_id,category,object_key)
        );
        CREATE TABLE product.badge_notice (
            space_id uuid NOT NULL, badge text NOT NULL, request_ref uuid NOT NULL,
            shown_at timestamptz NOT NULL, PRIMARY KEY(space_id,badge)
        );
        GRANT SELECT,INSERT,UPDATE ON product.participation,product.first_success TO deermind_app;
        GRANT SELECT,INSERT ON product.badge_notice TO deermind_app;

        CREATE TABLE interaction.greeting (
            space_id uuid PRIMARY KEY, batch uuid NOT NULL DEFAULT gen_random_uuid(),
            fact_id uuid NOT NULL, kind text NOT NULL,
            happened_at timestamptz NOT NULL, priority int NOT NULL,
            claimed boolean NOT NULL DEFAULT false, message text, written_at timestamptz,
            written_batch uuid,
            last_day date
        );
        CREATE INDEX greeting_todo ON interaction.greeting(happened_at) WHERE NOT claimed;
        GRANT SELECT,INSERT,UPDATE ON interaction.greeting TO deermind_app;

        CREATE VIEW product.growth_messages AS
        SELECT a.scope_id, a.root_id, m.committed_at AS stamp, m.message_id, i.input_id,
            CASE WHEN m.role='assistant' AND i.kind='message' AND EXISTS (
                SELECT 1 FROM interaction.decision_records d WHERE d.input_ref=i.input_id
                AND d.scope_id=a.scope_id AND d.accepted_action->>'action'='reply'
                AND d.proposal->>'intent'='explanation' AND d.validation->>'passed'='true'
            ) THEN m.committed_at END AS credit
        FROM interaction.message_assignments x
        JOIN interaction.activities a USING(activity_id)
        JOIN interaction.messages m ON m.message_id=x.message_id AND m.scope_id=a.scope_id
        JOIN interaction.inputs i ON i.input_id=m.source_input_ref AND i.scope_id=a.scope_id
        WHERE m.role IN ('student','assistant') AND i.kind!='answer';

        CREATE VIEW product.growth_answers AS
        SELECT s.scope_id, a.root_id, s.accepted_at AS stamp,s.submission_id,
            CASE WHEN EXISTS (
                SELECT 1 FROM jsonb_array_elements(s.answer->'parts') p
                WHERE jsonb_array_length(p->'image_ids')>0 OR EXISTS (
                    SELECT 1 FROM jsonb_array_elements(p->'responses') r
                    WHERE r->'value' NOT IN ('null'::jsonb,'""'::jsonb,'[]'::jsonb)
                      AND btrim(r->>'value')<>''
                )
            ) THEN s.accepted_at END AS credit
        FROM interaction.submissions s
        JOIN interaction.activities a USING(scope_id,activity_id);

        CREATE VIEW product.growth_successes AS
        SELECT s.scope_id, 'redo' AS category, ms.strict_key AS object_key,
               f.created_at AS first_at, f.source_event_id
        FROM interaction.answer_feedback f
        JOIN interaction.submissions s USING(submission_id)
        JOIN interaction.task_uses u ON u.task_use_id=s.task_use_ref AND u.scope_id=s.scope_id
        JOIN interaction.messages m ON m.message_id=u.provided_message_ref
        JOIN interaction.inputs i ON i.input_id=m.source_input_ref AND i.scope_id=s.scope_id
        JOIN interaction.mistake_sources ms ON ms.scope_id=s.scope_id
            AND ms.item_id=(u.instance_ref->>'id')::uuid
               AND ms.version=(u.instance_ref->>'version')::int
        WHERE u.purpose='practice' AND f.verdict='correct' AND u.instance_ref->>'type'='bank_item'
          AND coalesce(i.input->>'intent',i.input#>>'{mistake,action}')='redo'
        UNION ALL
        SELECT g.scope_id, 'ability',
               (it#>>'{task_ref,object_id}')||'/'||(it#>>'{task_ref,version}'),
               g.created_at, g.source_event_id
        FROM evaluation.goal_evaluation g
        JOIN product.target_basis b ON b.basis_id=g.target_basis_ref
        CROSS JOIN LATERAL jsonb_array_elements(g.result->'items') r
        CROSS JOIN LATERAL jsonb_array_elements(b.normalized_basis->'items') it
        WHERE g.current_state_applied AND r->>'attainment'='met'
          AND r->>'item_id'=it->>'item_id' AND it#>>'{task_ref,object_id}' IS NOT NULL;

        CREATE FUNCTION product.record_participation(msg uuid, decision_input uuid, answer_id uuid)
        RETURNS void LANGUAGE sql AS $$
            INSERT INTO product.participation
            SELECT scope_id,(stamp AT TIME ZONE 'Asia/Shanghai')::date,root_id,
               max(stamp),min(credit)
            FROM (
                SELECT scope_id,root_id,stamp,credit FROM product.growth_messages
                WHERE (answer_id IS NULL AND msg IS NULL AND decision_input IS NULL)
                   OR message_id=msg OR input_id=decision_input
                UNION ALL
                SELECT scope_id,root_id,stamp,credit FROM product.growth_answers
                WHERE (answer_id IS NULL AND msg IS NULL AND decision_input IS NULL)
                   OR submission_id=answer_id
            ) signals GROUP BY 1,2,3
            ON CONFLICT (space_id,day,root_id) DO UPDATE SET
                last_at=greatest(participation.last_at,excluded.last_at),
                credited_at=least(participation.credited_at,excluded.credited_at)
        $$;
        CREATE FUNCTION product.record_success(source_id uuid)
        RETURNS void LANGUAGE sql AS $$
            INSERT INTO product.first_success
            SELECT DISTINCT ON (scope_id,category,object_key) *
            FROM product.growth_successes WHERE source_id IS NULL OR source_event_id=source_id
            ORDER BY scope_id,category,object_key,first_at,source_event_id
            ON CONFLICT (space_id,category,object_key) DO UPDATE SET
                first_at=excluded.first_at,source_event_id=excluded.source_event_id
            WHERE excluded.first_at<first_success.first_at
        $$;
        GRANT SELECT ON product.growth_messages, product.growth_answers,
            product.growth_successes TO deermind_app;
        SELECT product.record_participation(NULL,NULL,NULL);
        SELECT product.record_success(NULL);
        CREATE VIEW product.challenge_summary AS
        SELECT c.scope_id,c.day,c.challenge_ref,c.topic,c.activity_id,c.checked_at,
            CASE WHEN c.invalid THEN 'invalid'
                 WHEN c.fixed IS NULL THEN 'empty'
                 WHEN c.activity_id IS NULL THEN 'ready'
                 WHEN EXISTS(SELECT 1 FROM interaction.submissions s
                       WHERE s.scope_id=c.scope_id AND s.activity_id=c.activity_id)
                 THEN 'done' ELSE 'doing' END AS status
        FROM interaction.daily_challenge c;
        GRANT SELECT ON product.challenge_summary TO deermind_app;
        CREATE VIEW product.growth_milestones AS
        WITH achievements AS (
            SELECT space_id,'days' AS category,min(credited_at) AS stamp
            FROM product.participation WHERE credited_at IS NOT NULL GROUP BY space_id,day
            UNION ALL SELECT space_id,category,first_at FROM product.first_success
        )
        SELECT space_id,category,stamp,row_number() OVER (
            PARTITION BY space_id,category ORDER BY stamp
        ) AS position FROM achievements;
        GRANT SELECT ON product.growth_milestones TO deermind_app;
        INSERT INTO product.badge_notice
        SELECT space_id, category||'-'||position, gen_random_uuid(),now()
        FROM product.growth_milestones
        WHERE (category='days' AND position IN (1,5,10,30))
           OR (category!='days' AND position IN (1,3,5,10));

        -- 在历史回填后登记。多个投影共享一条待消费记录，不从首页或回放调用模型。
        CREATE FUNCTION product.queue_greeting() RETURNS trigger LANGUAGE plpgsql AS $$
        DECLARE
            sid uuid;
            fact uuid;
            stamp timestamptz;
            category text;
            rank integer;
            credit_day date;
        BEGIN
            IF TG_TABLE_NAME='first_success' THEN
                sid:=NEW.space_id; fact:=NEW.source_event_id; stamp:=NEW.first_at;
                category:=NEW.category; rank:=1;
            ELSIF TG_TABLE_NAME='participation' THEN
                sid:=NEW.space_id; fact:=NEW.root_id; stamp:=NEW.credited_at;
                credit_day:=NEW.day;
                IF stamp IS NULL OR (TG_OP='UPDATE' AND OLD.credited_at IS NOT NULL) THEN
                    RETURN NULL;
                END IF;
                IF (SELECT count(DISTINCT day) FROM product.participation
                    WHERE space_id=sid AND credited_at IS NOT NULL) IN (1,5,10,30) THEN
                    category:='badge'; rank:=2;
                ELSE
                    category:='day'; rank:=3;
                END IF;
            ELSE
                SELECT scope_id INTO sid FROM interaction.submissions s
                WHERE s.submission_id=NEW.submission_id;
                IF sid IS NULL THEN RETURN NULL; END IF;
                stamp:=NEW.created_at; fact:=NEW.source_event_id;
                category:='difficulty'; rank:=4;
            END IF;
            INSERT INTO interaction.greeting AS g
                (space_id,fact_id,kind,happened_at,priority,last_day)
            VALUES(sid,fact,category,stamp,rank,credit_day)
            ON CONFLICT(space_id) DO UPDATE SET batch=excluded.batch,
                fact_id=excluded.fact_id,kind=excluded.kind,
                priority=excluded.priority,happened_at=excluded.happened_at,claimed=false,
                last_day=coalesce(excluded.last_day,g.last_day)
            WHERE (g.fact_id,g.happened_at) IS DISTINCT FROM (excluded.fact_id,excluded.happened_at)
              AND (excluded.last_day IS NULL OR g.last_day IS DISTINCT FROM excluded.last_day)
              AND ((g.claimed AND excluded.happened_at>g.happened_at)
                   OR (NOT g.claimed AND (excluded.priority<g.priority OR
                     (excluded.priority=g.priority AND excluded.happened_at>=g.happened_at))));
            RETURN NULL;
        END $$;
        CREATE TRIGGER growth_success_notice AFTER INSERT ON product.first_success
            FOR EACH ROW EXECUTE FUNCTION product.queue_greeting();
        CREATE TRIGGER growth_participation_notice AFTER INSERT OR UPDATE ON product.participation
            FOR EACH ROW EXECUTE FUNCTION product.queue_greeting();
        CREATE TRIGGER growth_difficulty_notice AFTER INSERT ON interaction.answer_feedback
            FOR EACH ROW WHEN (NEW.verdict='incorrect') EXECUTE FUNCTION product.queue_greeting();
    """)


def downgrade() -> None:
    raise RuntimeError("Destructive downgrade is not supported")
