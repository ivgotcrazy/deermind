"""学生原题识别暂存区。确认入本与归属审核使用独立记录。"""

from alembic import op

revision = "0071_recognition"
down_revision = "0070_uploads"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("""
        CREATE TABLE product.recognition_batches (
            batch_id uuid PRIMARY KEY,
            scope_id uuid NOT NULL,
            account_id uuid NOT NULL,
            course_id uuid NOT NULL,
            adoption_id uuid NOT NULL,
            request_id uuid NOT NULL,
            expires_at timestamptz NOT NULL DEFAULT clock_timestamp() + interval '24 hours',
            close_request uuid,
            UNIQUE (scope_id, request_id)
        );
        CREATE INDEX recognition_expiry ON product.recognition_batches(expires_at)
            WHERE close_request IS NULL;
        CREATE TABLE product.recognition_images (
            batch_id uuid NOT NULL REFERENCES product.recognition_batches,
            image_id uuid PRIMARY KEY,
            request_id uuid NOT NULL,
            media text NOT NULL CHECK (media IN ('image/jpeg','image/png')),
            size integer NOT NULL CHECK (size BETWEEN 1 AND 8388608),
            digest text NOT NULL,
            staged_key uuid,
            created_at timestamptz NOT NULL DEFAULT clock_timestamp(),
            UNIQUE (batch_id,request_id)
        );
        CREATE TABLE product.recognition_jobs (
            work_id uuid PRIMARY KEY,
            batch_id uuid NOT NULL REFERENCES product.recognition_batches,
            request_id uuid NOT NULL,
            image_id uuid NOT NULL REFERENCES product.recognition_images,
            command jsonb NOT NULL,
            state text NOT NULL DEFAULT 'running' CHECK (state IN ('running','completed','failed')),
            issues jsonb NOT NULL DEFAULT '[]',
            created_at timestamptz NOT NULL DEFAULT clock_timestamp(),
            UNIQUE (batch_id,request_id)
        );
        CREATE TABLE product.recognition_candidates (
            candidate_id uuid PRIMARY KEY,
            batch_id uuid NOT NULL REFERENCES product.recognition_batches,
            work_id uuid NOT NULL REFERENCES product.recognition_jobs,
            content jsonb NOT NULL,
            draft jsonb NOT NULL,
            created_at timestamptz NOT NULL DEFAULT clock_timestamp()
        );
        CREATE INDEX recognition_positions
            ON product.recognition_candidates(batch_id,created_at,candidate_id);
        GRANT SELECT, INSERT, UPDATE ON product.recognition_batches TO deermind_app;
        GRANT SELECT, INSERT, UPDATE, DELETE ON product.recognition_images,
            product.recognition_jobs, product.recognition_candidates TO deermind_app;
    """)


def downgrade() -> None:
    raise RuntimeError("Destructive downgrade is not supported")
