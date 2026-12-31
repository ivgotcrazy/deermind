"""允许题库投影在变更状态时同步写入停用原因。"""

from alembic import op

revision = "0076_retirement_grant"
down_revision = "0075_assessment_quality"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("GRANT UPDATE (retirement_reason) ON domain.bank_entry TO deermind_app")


def downgrade() -> None:
    op.execute("REVOKE UPDATE (retirement_reason) ON domain.bank_entry FROM deermind_app")
