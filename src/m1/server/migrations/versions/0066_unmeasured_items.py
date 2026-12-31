"""固定题单中无法出示的题项单独记为系统未测。"""

from alembic import op

revision = "0066_unmeasured_items"
down_revision = "0065_detection_confirmation"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("""
        ALTER TABLE interaction.plan_progress
            ADD COLUMN system_unmeasured_items jsonb NOT NULL DEFAULT '[]'
                CHECK (jsonb_typeof(system_unmeasured_items)='array');
        GRANT UPDATE(system_unmeasured_items) ON interaction.plan_progress TO deermind_app;
    """)


def downgrade() -> None:
    raise RuntimeError("Destructive downgrade is not supported")
