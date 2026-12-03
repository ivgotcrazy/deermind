"""为课程题库增加目录、固定题目修订和逐单元的任务关联。"""

from alembic import op

revision = "0052_course_item_bank"
down_revision = "0051_model_generation"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("""
        ALTER TABLE domain.object_identity DROP CONSTRAINT object_identity_kind_check;
        ALTER TABLE domain.object_identity ADD CHECK
            (kind IN ('domain','task','solution','kc','task_instance','bank_item'));
        CREATE TABLE domain.bank_entry (
            item_id uuid PRIMARY KEY REFERENCES domain.object_identity,
            course_id uuid NOT NULL REFERENCES product.course,
            revision bigint NOT NULL CHECK (revision>0),
            status text NOT NULL CHECK (status IN ('draft','approved','retired')),
            selected_version bigint,
            generated_from uuid,
            source_event_id uuid NOT NULL REFERENCES runtime.events(event_id),
            CHECK ((status='approved')=(selected_version IS NOT NULL)),
            UNIQUE(course_id,item_id),
            UNIQUE(course_id,generated_from),
            FOREIGN KEY(item_id,selected_version)
                REFERENCES domain.object_version(object_id,version)
        );
        CREATE INDEX bank_entry_course ON domain.bank_entry(course_id,status,item_id);
        CREATE TABLE domain.item_task_link (
            course_id uuid NOT NULL,
            item_id uuid NOT NULL,
            item_version bigint NOT NULL,
            unit_key text NOT NULL CHECK(length(trim(unit_key))>0),
            task_id uuid NOT NULL,
            task_version bigint NOT NULL,
            can_assess boolean NOT NULL,
            active boolean NOT NULL,
            source_event_id uuid NOT NULL REFERENCES runtime.events(event_id),
            PRIMARY KEY(item_id,item_version,unit_key,task_id,task_version),
            FOREIGN KEY(course_id,item_id) REFERENCES domain.bank_entry(course_id,item_id),
            FOREIGN KEY(item_id,item_version) REFERENCES domain.object_version(object_id,version),
            FOREIGN KEY(task_id,task_version) REFERENCES domain.object_version(object_id,version)
        );
        CREATE INDEX item_task_supply ON domain.item_task_link
            (course_id,task_id,task_version,can_assess) WHERE active;
        GRANT SELECT,INSERT ON domain.bank_entry,domain.item_task_link TO deermind_app;
        GRANT UPDATE(revision,status,selected_version,source_event_id)
            ON domain.bank_entry TO deermind_app;
        GRANT UPDATE(can_assess,active,source_event_id) ON domain.item_task_link TO deermind_app;
    """)


def downgrade() -> None:
    raise RuntimeError("Use a forward migration to preserve historical question versions")
