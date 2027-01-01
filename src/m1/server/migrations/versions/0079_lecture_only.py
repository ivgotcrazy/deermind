"""自动收录的仅供讲解来源保留身份，不进入题库。"""

from alembic import op

revision = "0079_lecture_only"
down_revision = "0078_proof_reason"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("""
        ALTER TABLE domain.bank_entry ADD COLUMN lecture_only boolean NOT NULL DEFAULT false
        CHECK (NOT lecture_only OR (status='retired' AND selected_version IS NULL AND revision=2))
    """)


def downgrade() -> None:
    raise RuntimeError("Destructive downgrade is not supported")
