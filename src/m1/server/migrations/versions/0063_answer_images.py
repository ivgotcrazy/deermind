"""按学生、出示及小问登记暂存照片。"""

from alembic import op

revision = "0063_answer_images"
down_revision = "0062_space_memory"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("""
    CREATE TABLE interaction.answer_images (
        image_id uuid PRIMARY KEY, request_id text NOT NULL,account_id uuid NOT NULL,
        scope_id uuid NOT NULL,task_use_ref uuid NOT NULL
            REFERENCES interaction.task_uses(task_use_id),
        unit_key text NOT NULL,
        media_type text NOT NULL CHECK(media_type IN ('image/jpeg','image/png')),
        byte_count bigint NOT NULL CHECK(byte_count BETWEEN 1 AND 33554432),
        sha256 text NOT NULL CHECK(sha256 ~ '^[a-f0-9]{64}$'),
        staged_key uuid UNIQUE,expires_at timestamptz,
        status text NOT NULL CHECK(status IN ('pending','ready','bound','expired')),
        submission_id uuid REFERENCES interaction.submissions(submission_id)
            DEFERRABLE INITIALLY DEFERRED,
        file_ref uuid REFERENCES runtime.file_objects(file_id),
        UNIQUE(scope_id,request_id),
        CHECK((status='bound')=(submission_id IS NOT NULL)),
        CHECK((status='bound')=(file_ref IS NOT NULL)),
        CHECK((status IN ('ready','bound'))=(staged_key IS NOT NULL)),
        CHECK((status IN ('pending','ready'))=(expires_at IS NOT NULL))
    );
    CREATE INDEX answer_images_use ON interaction.answer_images(task_use_ref,image_id);
    CREATE INDEX answer_images_expiry ON interaction.answer_images(expires_at)
        WHERE expires_at IS NOT NULL;
    CREATE INDEX answer_images_bound ON interaction.answer_images(submission_id)
        WHERE submission_id IS NOT NULL;
    GRANT SELECT,INSERT,UPDATE ON interaction.answer_images TO deermind_app;
    """)


def downgrade() -> None:
    raise RuntimeError("Use a forward migration")
