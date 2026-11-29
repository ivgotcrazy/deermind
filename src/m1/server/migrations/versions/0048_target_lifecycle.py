"""Allow partial learning targets and preserve their versioned course selection."""

from alembic import op

revision = "0048_target_lifecycle"
down_revision = "0047_course_catalog"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("""
        ALTER TABLE product.learning_target ALTER COLUMN textbook_id DROP NOT NULL,
            ADD COLUMN deleted boolean NOT NULL DEFAULT false;
        ALTER TABLE product.learning_target_version
            DROP CONSTRAINT learning_target_version_title_check,
            ADD CHECK (length(title) <= 160),
            ADD COLUMN textbook_id uuid REFERENCES product.textbook,
            ADD COLUMN domain_id uuid;
        UPDATE product.learning_target_version v SET textbook_id=h.textbook_id,
            domain_id=t.domain_id FROM product.learning_target h
            JOIN product.textbook t USING(textbook_id) WHERE v.target_id=h.target_id;
        GRANT UPDATE (textbook_id, deleted) ON product.learning_target TO deermind_app;
    """)


def downgrade() -> None:
    raise RuntimeError("Use a forward migration")
