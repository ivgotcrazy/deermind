"""按学生原输入追加练习要求，实际数量从已出示的用题事实计算。"""

from alembic import op

revision = "0068_practice_requests"
down_revision = "0067_model_settings"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("""
        CREATE TABLE interaction.practice_requests (
            input_id uuid PRIMARY KEY REFERENCES interaction.inputs(input_id),
            scope_id uuid NOT NULL,
            activity_id uuid,
            revision bigint GENERATED ALWAYS AS IDENTITY UNIQUE,
            requirements jsonb NOT NULL CHECK (jsonb_typeof(requirements)='array'),
            FOREIGN KEY (scope_id, activity_id)
                REFERENCES interaction.activities(scope_id, activity_id)
        );
        CREATE INDEX practice_request_scope
            ON interaction.practice_requests(scope_id, revision DESC);
        GRANT SELECT, INSERT ON interaction.practice_requests TO deermind_app;
    """)


def downgrade() -> None:
    raise RuntimeError("Destructive downgrade is not supported")
