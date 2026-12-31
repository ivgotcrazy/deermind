"""检测错题的个人来源与整题移出边界。"""

from alembic import op

revision = "0069_mistakes"
down_revision = "0068_practice_requests"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("""
        ALTER TABLE domain.bank_entry ADD COLUMN face_locked boolean NOT NULL DEFAULT false;
        GRANT UPDATE(face_locked) ON domain.bank_entry TO deermind_app;

        CREATE TABLE interaction.mistake_sources (
            scope_id uuid NOT NULL,
            source_kind text NOT NULL CHECK (source_kind IN ('detection','upload')),
            source_id uuid NOT NULL,
            item_id uuid NOT NULL,
            version integer NOT NULL CHECK (version > 0),
            strict_key text NOT NULL,
            origin_seq bigint NOT NULL CHECK (origin_seq > 0),
            admission_order bigint GENERATED ALWAYS AS IDENTITY UNIQUE,
            admitted_at timestamptz NOT NULL DEFAULT clock_timestamp(),
            PRIMARY KEY (scope_id, source_kind, source_id)
        );
        CREATE INDEX mistake_source_sequence
            ON interaction.mistake_sources(scope_id, strict_key, origin_seq);
        CREATE TABLE interaction.mistake_removals (
            scope_id uuid NOT NULL,
            request_id uuid NOT NULL,
            entry_id uuid NOT NULL,
            revision text NOT NULL,
            strict_key text NOT NULL,
            removed_seq bigint NOT NULL CHECK (removed_seq > 0),
            source_event_id uuid NOT NULL UNIQUE,
            PRIMARY KEY (scope_id, request_id)
        );
        CREATE INDEX mistake_removal_boundary
            ON interaction.mistake_removals(scope_id, strict_key, removed_seq DESC);
        GRANT SELECT, INSERT ON interaction.mistake_sources,
            interaction.mistake_removals TO deermind_app;
    """)


def downgrade() -> None:
    raise RuntimeError("Destructive downgrade is not supported")
