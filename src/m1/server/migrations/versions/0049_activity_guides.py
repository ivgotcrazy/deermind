"""Freeze the activity source when opening a new learning space."""

from alembic import op

revision = "0049_activity_guides"
down_revision = "0048_target_lifecycle"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute(
        "ALTER TABLE product.space_adoption ADD COLUMN use_activity_guides "
        "boolean NOT NULL DEFAULT false"
    )
    for table in ("activities", "context_bundles"):
        op.execute(f"""
            ALTER TABLE interaction.{table}
                ALTER COLUMN config_ref DROP NOT NULL,
                ADD COLUMN guide_ref uuid REFERENCES product.activity_guide(id),
                ADD CHECK (num_nonnulls(config_ref, guide_ref) = 1)
        """)


def downgrade() -> None:
    raise RuntimeError("Use a forward migration")
