"""教材内容版本在受理时创建，可记录解析过程与失败结果。"""

from alembic import op

revision = "0050_tree_generation"
down_revision = "0049_activity_guides"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("""
        ALTER TABLE product.material_edition DROP CONSTRAINT material_edition_status_check,
            ADD CONSTRAINT material_edition_status_check CHECK (
                status IN ('draft','published','discarded') OR
                (kind='tree' AND status IN ('processing','failed'))
            )
    """)


def downgrade() -> None:
    raise RuntimeError("Preserve the recorded generation history with a forward migration.")
