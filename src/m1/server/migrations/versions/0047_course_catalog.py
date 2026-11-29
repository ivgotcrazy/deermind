"""Course ownership and activity choices frozen with each learning target."""

from alembic import op

revision = "0047_course_catalog"
down_revision = "0046_method_dependencies"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("""
        CREATE TABLE product.course (
            course_id uuid PRIMARY KEY, domain_id uuid NOT NULL,
            name text NOT NULL CHECK (length(trim(name)) > 0),
            deleted boolean NOT NULL,
            source_event_id uuid NOT NULL REFERENCES runtime.events(event_id)
        );
        CREATE UNIQUE INDEX active_course_name ON product.course(domain_id, name) WHERE NOT deleted;
        ALTER TABLE product.textbook ADD COLUMN course_id uuid NOT NULL REFERENCES product.course;
        CREATE INDEX textbook_course ON product.textbook(course_id);
        CREATE TABLE product.activity_guide (
            id uuid PRIMARY KEY, family uuid NOT NULL, activity text NOT NULL,
            name text NOT NULL, version integer NOT NULL CHECK (version > 0),
            status text NOT NULL CHECK (status IN ('draft','published','retired','deleted')),
            body text NOT NULL, source_event_id uuid NOT NULL REFERENCES runtime.events(event_id),
            UNIQUE (family, version)
        );
        GRANT SELECT,INSERT,UPDATE ON product.course,product.activity_guide TO deermind_app;
        ALTER TABLE product.learning_target_version ADD COLUMN activity_guides jsonb NOT NULL;
    """)


def downgrade() -> None:
    raise RuntimeError("Use a forward migration")
