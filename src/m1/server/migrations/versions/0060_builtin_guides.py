"""活动指引由程序内置，课程采用快照固定正文。只在本轮全新业务库执行。"""

from alembic import op

revision = "0060_builtin_guides"
down_revision = "0059_anchors"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("""
        ALTER TABLE interaction.activities DROP CONSTRAINT activities_guide_ref_fkey;
        ALTER TABLE interaction.context_bundles DROP CONSTRAINT context_bundles_guide_ref_fkey;
        ALTER TABLE product.learning_target_version DROP COLUMN activity_guides;
        DROP TABLE product.activity_guide;
        """)


def downgrade() -> None:
    raise RuntimeError("Use a forward migration")
