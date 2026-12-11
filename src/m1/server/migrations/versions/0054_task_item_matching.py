"""保留作答单元的逐要求依据和可恢复的全课程配题工作。"""

from alembic import op

revision = "0054_task_item_matching"
down_revision = "0053_task_aspect_evidence"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("""
        ALTER TABLE domain.item_task_link
          ADD COLUMN requirement_ids jsonb NOT NULL DEFAULT '[]',
          ADD COLUMN rationale text NOT NULL DEFAULT '',
          ADD COLUMN origin text NOT NULL DEFAULT 'manual' CHECK(origin IN ('manual','automatic'));
        GRANT UPDATE(requirement_ids,rationale,origin) ON domain.item_task_link TO deermind_app;
        CREATE TABLE product.item_match_job (
            job_id uuid PRIMARY KEY,
            course_id uuid NOT NULL,
            model_id uuid NOT NULL REFERENCES product.material_edition,
            item_id uuid NOT NULL,
            item_version bigint NOT NULL,
            task_digest text NOT NULL,
            existing_links jsonb NOT NULL,
            state text NOT NULL CHECK(state IN ('pending','running','completed','failed')),
            error text NOT NULL DEFAULT '',
            updated_at timestamptz NOT NULL DEFAULT clock_timestamp(),
            UNIQUE(model_id,item_id,item_version,task_digest),
            FOREIGN KEY(course_id,item_id) REFERENCES domain.bank_entry(course_id,item_id),
            FOREIGN KEY(item_id,item_version) REFERENCES domain.object_version(object_id,version)
        );
        CREATE INDEX match_job_by_model ON product.item_match_job(model_id,state);
        GRANT SELECT,INSERT,UPDATE ON product.item_match_job TO deermind_app;
    """)


def downgrade() -> None:
    raise RuntimeError("Use a forward migration to preserve item coverage evidence")
