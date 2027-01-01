"""保留重做准备的受阻提示。拒绝记录不含可用答案。"""

from alembic import op

revision = "0078_proof_reason"
down_revision = "0077_program_grade"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("""
        ALTER TABLE domain.item_proof ADD COLUMN blocked_reason text
        CHECK (blocked_reason IS NULL OR (state='rejected' AND btrim(blocked_reason)<>''))
    """)


def downgrade() -> None:
    raise RuntimeError("Destructive downgrade is not supported")
