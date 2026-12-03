"""允许新版整体任务按空间、Claim 修订、方面保存掌握和唯一作答证据。"""

from alembic import op

revision = "0053_task_aspect_evidence"
down_revision = "0052_course_item_bank"
branch_labels = None
depends_on = None


def upgrade() -> None:
    # 旧版本保留方法键和全部历史行，新版的两个方法字段均为空。
    op.execute("""
        ALTER TABLE evaluation.belief_current DROP CONSTRAINT belief_current_pkey;
        ALTER TABLE evaluation.belief_current ALTER COLUMN method_id DROP NOT NULL,
            ALTER COLUMN method_version DROP NOT NULL,
            ADD CHECK ((method_id IS NULL) = (method_version IS NULL)),
            ADD UNIQUE NULLS NOT DISTINCT
            (scope_id, claim_id, claim_revision, method_id, method_version, aspect_code);
        ALTER TABLE evaluation.evidence ALTER COLUMN method_id DROP NOT NULL,
            ALTER COLUMN method_version DROP NOT NULL,
            ADD CHECK ((method_id IS NULL) = (method_version IS NULL));
        CREATE UNIQUE INDEX evaluation_task_evidence_source ON evaluation.evidence
            (scope_id, source_kind, source_id, claim_id, claim_revision, aspect_code)
            WHERE method_id IS NULL;
        ALTER TABLE evaluation.belief_revision ALTER COLUMN method_id DROP NOT NULL,
            ALTER COLUMN method_version DROP NOT NULL,
            ADD CHECK ((method_id IS NULL) = (method_version IS NULL));
        CREATE INDEX evaluation_task_belief_history ON evaluation.belief_revision
            (scope_id, claim_id, claim_revision, aspect_code, created_at) WHERE method_id IS NULL;
    """)


def downgrade() -> None:
    raise RuntimeError("Destructive downgrade is not supported; use a reviewed forward migration")
