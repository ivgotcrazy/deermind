"""个人上传确认与课程归属审核，保留原始确认顺序。"""

from alembic import op

revision = "0070_uploads"
down_revision = "0069_mistakes"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("""
        ALTER TABLE domain.bank_entry ADD COLUMN strict_key text;
        GRANT UPDATE(strict_key) ON domain.bank_entry TO deermind_app;
        CREATE INDEX bank_strict_keys ON domain.bank_entry(course_id, strict_key);
        ALTER TABLE interaction.mistake_sources
            ADD COLUMN changes_display boolean NOT NULL DEFAULT false,
            ADD COLUMN seen_key text,
            ADD CONSTRAINT upload_seen CHECK ((source_kind='upload')=(seen_key IS NOT NULL));
        CREATE INDEX upload_seen_key ON interaction.mistake_sources(scope_id,seen_key)
            WHERE source_kind='upload';
        CREATE TABLE product.mistake_receipts (
            scope_id uuid NOT NULL,
            request_id uuid NOT NULL,
            digest text NOT NULL,
            response jsonb,
            PRIMARY KEY (scope_id, request_id)
        );
        CREATE TABLE product.mistake_reviews (
            review_id uuid PRIMARY KEY,
            course_id uuid NOT NULL,
            scope_id uuid NOT NULL,
            adoption_id uuid NOT NULL,
            origin_seq bigint NOT NULL CHECK (origin_seq > 0),
            created_at timestamptz NOT NULL DEFAULT clock_timestamp(),
            status text NOT NULL DEFAULT 'pending'
                CHECK (status IN ('pending','approved','rejected','withdrawn','expired')),
            title text NOT NULL,
            question jsonb,
            basis text NOT NULL,
            reason text NOT NULL DEFAULT '',
            request_id uuid,
            decision_digest text,
            item_id uuid,
            entry_id uuid,
            display_changed boolean NOT NULL DEFAULT false,
            CHECK ((status='pending')=(question IS NOT NULL)),
            CHECK ((status='pending')=(request_id IS NULL))
        );
        CREATE INDEX mistake_reviews_for_course
            ON product.mistake_reviews(course_id,created_at DESC,review_id);
        CREATE INDEX mistake_reviews_for_scope
            ON product.mistake_reviews(scope_id,created_at DESC,review_id);
        GRANT SELECT, INSERT ON product.mistake_receipts, product.mistake_reviews TO deermind_app;
        GRANT UPDATE(response) ON product.mistake_receipts TO deermind_app;
        GRANT UPDATE(status,reason,question,request_id,decision_digest,item_id,
                     entry_id,display_changed)
            ON product.mistake_reviews TO deermind_app;
    """)


def downgrade() -> None:
    raise RuntimeError("Destructive downgrade is not supported")
