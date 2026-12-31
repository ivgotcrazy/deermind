"""约束程序评价与模型解释各自的来源。"""

from alembic import op

revision = "0077_program_grade"
down_revision = "0076_retirement_grant"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("""
        ALTER TABLE evaluation.interpretation ADD CONSTRAINT interpretation_source CHECK (
            COALESCE(
                (ai_call_ref IS NOT NULL AND contract_ref->>'type'='ai_schema'
                    AND contract_ref->>'id'<>'submission_grade_v2'
                    AND ai_call_ref->>'type'='candidate'
                    AND jsonb_typeof(ai_call_ref->'id')='string')
                OR (ai_call_ref IS NULL AND contract_ref->>'type'='rule'
                    AND jsonb_typeof(candidate#>'{grade_ref,id}')='string'
                    AND (contract_ref->>'id'='M1-GRADE-02'
                        OR (contract_ref->>'id'='submission_grade_v2'
                            AND jsonb_typeof(candidate#>'{feedback_event_ref,id}')='string'
                            AND jsonb_typeof(candidate->'submission_id')='string'
                            AND jsonb_typeof(candidate->'units')='array'
                            AND candidate->'units'<>'[]'::jsonb))),
                false))
    """)


def downgrade() -> None:
    op.execute("ALTER TABLE evaluation.interpretation DROP CONSTRAINT interpretation_source")
