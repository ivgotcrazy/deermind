"""文字确认开测前只暂存页面凭据的摘要。"""

from alembic import op

revision = "0065_detection_confirmation"
down_revision = "0064_detection_session"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("""
        CREATE TABLE interaction.detection_confirmations(
            scope_id uuid PRIMARY KEY,
            input_id uuid NOT NULL UNIQUE REFERENCES interaction.inputs(input_id),
            token_digest text NOT NULL
        );
        GRANT SELECT,INSERT,DELETE ON interaction.detection_confirmations TO deermind_app;
    """)


def downgrade() -> None:
    raise RuntimeError("Destructive downgrade is not supported")
