"""按学习空间和自然日保留复测暂缓，不修改评价依据。"""

from alembic import op

revision = "0073_retest_deferral"
down_revision = "0072_proofs"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("""
        CREATE TABLE product.retest_deferral (
            space_id uuid NOT NULL REFERENCES product.learning_space(space_id),
            day date NOT NULL,
            reminder_id uuid NOT NULL,
            source_event_id uuid NOT NULL UNIQUE,
            PRIMARY KEY (space_id,day)
        );
        GRANT SELECT, INSERT ON product.retest_deferral TO deermind_app;
    """)


def downgrade() -> None:
    raise RuntimeError("Destructive downgrade is not supported")
