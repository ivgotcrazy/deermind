"""按学习空间和原话条目保存跨活动记忆。"""

from alembic import op

revision = "0062_space_memory"
down_revision = "0061_lesson_progress"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("""
    CREATE TABLE interaction.space_memory_revisions (
        scope_id uuid NOT NULL,
        memory_id uuid NOT NULL,
        revision bigint NOT NULL CHECK (revision>0),
        activity_id uuid NOT NULL REFERENCES interaction.activities(activity_id),
        kind text NOT NULL CHECK(kind='space'),
        basis_message_seq bigint NOT NULL CHECK(basis_message_seq>0),
        content jsonb NOT NULL CHECK(content->>'state' IN ('open','resolved')),
        source_ref jsonb NOT NULL,
        previous_ref jsonb,
        created_at timestamptz NOT NULL,
        source_event_id uuid NOT NULL UNIQUE,
        PRIMARY KEY (scope_id,memory_id,revision)
    );
    CREATE TABLE interaction.space_memory_heads (
        scope_id uuid NOT NULL,
        memory_id uuid NOT NULL,
        revision bigint NOT NULL,
        PRIMARY KEY (scope_id,memory_id),
        FOREIGN KEY (scope_id,memory_id,revision) REFERENCES
            interaction.space_memory_revisions(scope_id,memory_id,revision)
    );
    CREATE INDEX space_memory_basis
        ON interaction.space_memory_revisions(scope_id,basis_message_seq);
    GRANT SELECT, INSERT ON interaction.space_memory_revisions TO deermind_app;
    GRANT SELECT, INSERT, UPDATE ON interaction.space_memory_heads TO deermind_app;
    """)


def downgrade() -> None:
    raise RuntimeError("Use a forward migration")
