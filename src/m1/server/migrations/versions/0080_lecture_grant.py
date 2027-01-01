"""允许题库投影在教材复核后标记仅供讲解的原题。"""

from alembic import op

revision = "0080_lecture_grant"
down_revision = "0079_lecture_only"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("GRANT UPDATE (lecture_only) ON domain.bank_entry TO deermind_app")


def downgrade() -> None:
    op.execute("REVOKE UPDATE (lecture_only) ON domain.bank_entry FROM deermind_app")
