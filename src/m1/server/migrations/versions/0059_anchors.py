"""按领域草稿保存建题进度和每次复核，发布时固定题版及参照修订。"""

from alembic import op

revision = "0059_anchors"
down_revision = "0058_course_retrieval"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("""
        CREATE TABLE product.anchor_batch (
            edition_id uuid PRIMARY KEY REFERENCES
            product.material_edition(edition_id) ON DELETE CASCADE,
            generation bigint NOT NULL DEFAULT 0,
            state text NOT NULL DEFAULT 'idle',
            results jsonb NOT NULL DEFAULT '[]', failure text NOT NULL DEFAULT '',
            execution_id uuid, started timestamptz, ended timestamptz,
            task_key text, role text, seq int NOT NULL DEFAULT 0,
            repair text NOT NULL DEFAULT '', target_revision int
        );
        CREATE TABLE product.anchor_history (
            id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
            edition_id uuid NOT NULL, generation bigint NOT NULL, operation text NOT NULL,
            actor uuid NOT NULL, execution_id uuid, candidate uuid UNIQUE,
            details jsonb NOT NULL, recorded_at timestamptz NOT NULL DEFAULT now()
        );
        CREATE INDEX anchor_events ON product.anchor_history(edition_id,id);
        CREATE TABLE domain.anchor_reference (
            edition_id uuid NOT NULL, task_key text NOT NULL, role text NOT NULL,
            revision int NOT NULL, task_id uuid NOT NULL, task_version int NOT NULL,
            item_id uuid NOT NULL REFERENCES domain.bank_entry(item_id),
            item_version int NOT NULL, proof jsonb NOT NULL,
            request_id uuid NOT NULL, recorded_at timestamptz NOT NULL DEFAULT now(),
            PRIMARY KEY(edition_id,task_key,role,revision),
            FOREIGN KEY(item_id,item_version) REFERENCES domain.object_version(object_id,version),
            FOREIGN KEY(task_id,task_version) REFERENCES domain.object_version(object_id,version)
        );
        GRANT SELECT,INSERT,UPDATE ON product.anchor_batch TO deermind_app;
        GRANT SELECT,INSERT ON product.anchor_history,domain.anchor_reference TO deermind_app;
        GRANT USAGE ON SEQUENCE product.anchor_history_id_seq TO deermind_app;
    """)


def downgrade() -> None:
    op.execute("DROP TABLE domain.anchor_reference,product.anchor_history,product.anchor_batch")
