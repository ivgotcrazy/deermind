"""检测准备绑定来源，确认后才分配检测活动和页面。"""

from alembic import op

revision = "0064_detection_session"
down_revision = "0063_answer_images"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("""
        CREATE TABLE interaction.detection_preparations (
            input_id uuid PRIMARY KEY REFERENCES interaction.inputs(input_id),
            selection jsonb NOT NULL,
            fixed_keys jsonb NOT NULL CHECK (jsonb_typeof(fixed_keys)='array')
        );
        GRANT SELECT, INSERT ON interaction.detection_preparations TO deermind_app;
        ALTER TABLE interaction.detection_plans ADD COLUMN source_input_ref uuid NOT NULL
            UNIQUE REFERENCES interaction.inputs(input_id);
        ALTER TABLE interaction.plan_revisions ADD COLUMN source_revision bigint NOT NULL
            CHECK (source_revision>0);
        ALTER TABLE interaction.plan_progress ADD COLUMN detection_id uuid UNIQUE
            REFERENCES interaction.activities(activity_id);
        GRANT UPDATE(detection_id) ON interaction.plan_progress TO deermind_app;
        CREATE TABLE interaction.detection_pages(
            scope_id uuid PRIMARY KEY,
            detection_id uuid NOT NULL UNIQUE,
            principal_id uuid NOT NULL,
            generation bigint NOT NULL CHECK(generation>0),
            token_digest text NOT NULL,
            FOREIGN KEY(scope_id,detection_id)
                REFERENCES interaction.activities(scope_id,activity_id)
        );
        GRANT SELECT,INSERT,UPDATE,DELETE ON interaction.detection_pages TO deermind_app;
    """)


def downgrade() -> None:
    raise RuntimeError("Destructive downgrade is not supported")
