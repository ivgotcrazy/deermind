"""同一领域模型仅能生成一套派生判据。"""

from alembic import op

revision = "0057_derived_claims"
down_revision = "0056_directory"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("ALTER TABLE evaluation.assessment_model ADD COLUMN derivation_version integer")
    op.execute(
        "CREATE UNIQUE INDEX one_derived_model ON "
        "evaluation.assessment_model(extraction_id) WHERE derivation_version IS NOT NULL"
    )


def downgrade() -> None:
    op.execute("DROP INDEX evaluation.one_derived_model")
    op.execute("ALTER TABLE evaluation.assessment_model DROP COLUMN derivation_version")
