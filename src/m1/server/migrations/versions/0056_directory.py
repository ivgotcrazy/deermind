"""领域按身份管理，旧事件及其固定记录保留供历史回读。"""

from alembic import op

revision = "0056_directory"
down_revision = "0055_teaching_knowledge"
branch_labels = None
depends_on = None


def upgrade() -> None:
    """迁移已有领域并从首个建课事件回填创建时间。"""
    op.execute("""
        CREATE TABLE domain.directory (
            object_id uuid PRIMARY KEY REFERENCES domain.object_identity(object_id),
            content jsonb NOT NULL,
            created_at timestamptz NOT NULL,
            is_deleted boolean NOT NULL,
            source_event_id uuid NOT NULL REFERENCES runtime.events(event_id)
        );
        GRANT SELECT,INSERT,UPDATE ON domain.directory TO deermind_app;
        INSERT INTO domain.directory
        SELECT i.object_id,v.content,first_record.created_at,v.is_deleted,v.source_event_id
        FROM domain.object_identity i JOIN domain.object_version v
            ON (i.object_id,i.head_version)=(v.object_id,v.version)
        JOIN domain.object_version first_record ON first_record.object_id=i.object_id
            AND first_record.version=1 WHERE i.kind='domain';
        ALTER TABLE domain.object_identity ALTER COLUMN head_version DROP NOT NULL;
        UPDATE domain.object_identity SET head_version=NULL WHERE kind='domain';
        ALTER TABLE domain.object_identity ADD CONSTRAINT directory_has_no_version
            CHECK ((kind='domain')=(head_version IS NULL));
        UPDATE runtime.file_uploads SET domain_ref=domain_ref-'version'
            WHERE domain_ref->>'kind'='domain' AND domain_ref ? 'version';
        ALTER TABLE product.course ADD COLUMN remark text NOT NULL DEFAULT '',
            ADD COLUMN created_at timestamptz;
        UPDATE product.course c SET created_at=(
            SELECT min(e.recorded_at) FROM runtime.events e WHERE e.scope_kind='course'
            AND e.scope_id=c.course_id AND e.event_type='CourseDefinitionSaved'
        );
        ALTER TABLE product.course ALTER COLUMN created_at SET NOT NULL,
            ALTER COLUMN created_at SET DEFAULT clock_timestamp();
    """)


def downgrade() -> None:
    raise RuntimeError("Use a forward migration")
