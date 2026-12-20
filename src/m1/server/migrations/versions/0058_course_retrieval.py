"""课程派生索引和按来源合并的后台更新安排。扩展由数据库初始化身份启用。"""

from alembic import op

revision = "0058_course_retrieval"
down_revision = "0057_derived_claims"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("""
        CREATE TABLE runtime.retrieval_entries (
            entry_id uuid PRIMARY KEY,
            scope_kind text NOT NULL CHECK (scope_kind='course'),
            scope_id uuid NOT NULL,
            object_kind text NOT NULL CHECK (object_kind IN ('material','kc','task','item')),
            source_key text NOT NULL, version_key text NOT NULL, part_key text NOT NULL,
            source_revision bigint NOT NULL CHECK (source_revision>0),
            source_refs jsonb NOT NULL, occurred_at timestamptz NOT NULL DEFAULT now(),
            usage text NOT NULL, search_text text NOT NULL, expressions text[] NOT NULL,
            context jsonb NOT NULL, content_hash text NOT NULL, model_key text,
            embedding public.vector(512),
            status text NOT NULL CHECK (status IN
              ('pending','processing','ready','text_only','failed')),
            next_attempt_at timestamptz, attempts integer NOT NULL DEFAULT 0 CHECK (attempts>=0),
            error_kind text, lease_id uuid, lease_until timestamptz,
            UNIQUE(scope_kind,scope_id,object_kind,source_key,version_key,part_key),
            CHECK ((status='ready')=(embedding IS NOT NULL)),
            CHECK ((status='pending')=(next_attempt_at IS NOT NULL)),
            CHECK ((status='text_only')=(model_key IS NULL)),
            CHECK ((status='processing')=(lease_id IS NOT NULL)),
            CHECK ((status='processing')=(lease_until IS NOT NULL))
        );
        CREATE INDEX retrieval_course
            ON runtime.retrieval_entries(scope_id,version_key,object_kind,usage);
        CREATE INDEX retrieval_pending ON runtime.retrieval_entries(next_attempt_at,entry_id)
            WHERE status='pending';
        CREATE INDEX retrieval_leases ON runtime.retrieval_entries(lease_until,entry_id)
            WHERE status='processing';
        CREATE TABLE runtime.retrieval_updates (
            owner text NOT NULL CHECK (owner IN ('textbook','bank')),
            scope_id uuid NOT NULL, event_id uuid NOT NULL,
            attempts integer NOT NULL DEFAULT 0, next_attempt_at timestamptz DEFAULT now(),
            error_kind text, PRIMARY KEY(owner,scope_id)
        );
        GRANT SELECT,INSERT,UPDATE,DELETE ON runtime.retrieval_entries,
            runtime.retrieval_updates TO deermind_app;
    """)


def downgrade() -> None:
    op.execute("DROP TABLE runtime.retrieval_updates, runtime.retrieval_entries")
