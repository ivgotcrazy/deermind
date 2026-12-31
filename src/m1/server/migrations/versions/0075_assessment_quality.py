"""题库停用原因及新版判题唯一终态。"""

from alembic import op

revision = "0075_assessment_quality"
down_revision = "0074_learning_growth"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("""
        ALTER TABLE domain.bank_entry ADD COLUMN retirement_reason text
            CHECK (retirement_reason IS NULL OR
                   (retirement_reason IN ('ordinary','item_error') AND status='retired'));
    """)
    op.execute("""
        CREATE TABLE evaluation.answer_completion(
            submission_id uuid PRIMARY KEY,scope_id uuid NOT NULL,
            input_id uuid UNIQUE NOT NULL REFERENCES evaluation.evaluation_input(input_id),
            event_id uuid UNIQUE NOT NULL REFERENCES runtime.events(event_id),
            outcome text NOT NULL CHECK(outcome IN ('invalid','updated','unchanged','failed')))
    """)
    op.execute("GRANT SELECT,INSERT ON evaluation.answer_completion TO deermind_app")
    op.execute("ALTER TABLE evaluation.interpretation ALTER COLUMN ai_call_ref DROP NOT NULL")
    op.execute("""
        CREATE UNIQUE INDEX one_final_grade ON interaction.answer_feedback(submission_id)
            WHERE feedback->'grading'->>'version'='2';
    """)


def downgrade() -> None:
    raise RuntimeError("Destructive downgrade is not supported")
