"""教学进度属于活动修订，暂停、恢复时随修订一起复制。"""

from alembic import op

revision = "0061_lesson_progress"
down_revision = "0060_builtin_guides"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("""
        ALTER TABLE interaction.activity_revisions
        ADD COLUMN lesson jsonb CHECK (lesson IS NULL OR jsonb_typeof(lesson)='object')
    """)


def downgrade() -> None:
    raise RuntimeError("Use a forward migration")
