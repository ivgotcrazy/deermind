"""为教材教学建议增加独立的同版知识引用索引，保留原有关系语义。"""

from alembic import op

revision = "0055_teaching_knowledge"
down_revision = "0054_task_item_matching"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("""
        ALTER TABLE domain.object_reference DROP CONSTRAINT object_reference_relation_kind_check,
        ADD CHECK (relation_kind IN (
            'task_method','task_prerequisite','prerequisite_method_scope','solution_kc',
            'instance_task','reference_solution','task_knowledge','method_prerequisite',
            'task_related_knowledge'
        ))
    """)


def downgrade() -> None:
    raise RuntimeError("Use a forward migration for published definitions")
