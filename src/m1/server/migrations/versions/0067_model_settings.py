"""系统级模型分配。凭据正文不入库，变更记录只追加。"""

from alembic import op

revision = "0067_model_settings"
down_revision = "0066_unmeasured_items"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("""
        CREATE TABLE ai.model_settings (
            singleton boolean PRIMARY KEY DEFAULT true CHECK(singleton),
            revision integer NOT NULL CHECK (revision > 0),
            settings jsonb NOT NULL,
            routes jsonb NOT NULL
        );
        CREATE TABLE ai.model_changes (
            revision integer PRIMARY KEY,
            request_id uuid UNIQUE NOT NULL,
            actor uuid NOT NULL,
            created_at timestamptz NOT NULL DEFAULT clock_timestamp(),
            summary text NOT NULL,
            details text NOT NULL,
            previous jsonb,
            routes jsonb NOT NULL
        );
        CREATE TABLE ai.model_probes (
            token uuid PRIMARY KEY,
            actor uuid NOT NULL,
            fingerprint text NOT NULL,
            expires timestamptz NOT NULL
        );
        GRANT SELECT, INSERT, DELETE ON ai.model_probes TO deermind_app;
        GRANT SELECT, INSERT, UPDATE ON ai.model_settings TO deermind_app;
        GRANT SELECT, INSERT ON ai.model_changes TO deermind_app;
    """)


def downgrade() -> None:
    raise RuntimeError("Destructive downgrade is not supported")
