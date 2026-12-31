"""同一固定题版共享判据求解与复核，个人收录和课程供选保持独立。"""

from alembic import op

revision = "0072_proofs"
down_revision = "0071_recognition"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("""
        CREATE TABLE domain.item_proof (
            proof_ref uuid PRIMARY KEY,
            course_id uuid NOT NULL,
            item_id uuid NOT NULL,
            version bigint NOT NULL,
            strict_key text NOT NULL,
            requests uuid[] NOT NULL,
            state text NOT NULL CHECK (state IN ('running','verified','rejected')),
            solve_candidate uuid,
            review_candidate uuid,
            answers jsonb,
            verified_at timestamptz,
            FOREIGN KEY (course_id,item_id) REFERENCES domain.bank_entry(course_id,item_id),
            FOREIGN KEY (item_id,version) REFERENCES domain.object_version(object_id,version),
            CHECK ((state='verified')=(answers IS NOT NULL)),
            CHECK ((state='verified')=(verified_at IS NOT NULL)),
            CHECK (state<>'verified' OR
                   (solve_candidate IS NOT NULL AND review_candidate IS NOT NULL))
        );
        CREATE UNIQUE INDEX item_proof_live ON domain.item_proof(item_id,version,strict_key)
            WHERE state IN ('running','verified');
        GRANT SELECT, INSERT, UPDATE ON domain.item_proof TO deermind_app;
    """)


def downgrade() -> None:
    raise RuntimeError("Destructive downgrade is not supported")
