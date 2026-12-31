"""正式检测只从已出示、已交卷的原提交提取个人来源，不另行判题。"""

from dataclasses import dataclass
from uuid import UUID

from deermind.abstractions.events import Ref
from deermind.foundation.system.public.errors import RequestError
from deermind.spaces.interaction.conversation import Conversation
from deermind.spaces.interaction.history import detection_busy as detection_busy
from deermind.spaces.interaction.public import AnswerCommand
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncConnection


@dataclass(frozen=True)
class ProtectedUse:
    """固定空间加锁前读取的出示身份，写入前必须以原提交复查。"""

    scope: UUID
    adoption: UUID
    use_id: UUID
    fixed: Ref
    course: UUID


async def protect_submission(
    conversation: Conversation, db: AsyncConnection, scope: UUID, command: AnswerCommand
) -> ProtectedUse | None:
    """只在正式检测受理新作答时核对停用，已受理的回执与反馈仍沿用原题。"""
    if not command.round_ref:
        return None
    try:
        use = UUID(command.task_use_ref.id)
    except ValueError:
        return None
    protected = await protect_use(conversation, db, scope, use)
    if protected:
        await conversation.bank.require_answerable(db, protected.course, protected.fixed)
    return protected


async def protect_feedback(
    conversation: Conversation, db: AsyncConnection, execution: UUID
) -> ProtectedUse | None:
    """按服务端保存的执行输入定位原提交。迟到时当前活动可能早已不同。"""
    row = (
        await db.execute(
            text("""
                SELECT s.scope_id, s.task_use_ref
                FROM runtime.executions e
                JOIN interaction.submissions s ON s.scope_id=e.scope_id
                   AND s.source_input_ref=CAST(e.input_ref->>'id' AS uuid)
                WHERE e.execution_id=:execution AND e.state<>'completed'
                  AND e.entry_ref='interaction.submit_answer' AND s.round_id IS NOT NULL
            """),
            {"execution": execution},
        )
    ).one_or_none()
    if not row:
        return None
    return await protect_use(conversation, db, row.scope_id, row.task_use_ref)


async def protect_use(
    conversation: Conversation, db: AsyncConnection, scope: UUID, use: UUID
) -> ProtectedUse | None:
    row = (
        await db.execute(
            text("""
                SELECT adoption_ref, instance_ref FROM interaction.task_uses
                WHERE task_use_id=:use AND scope_id=:scope AND purpose='detection'
                  AND round_id IS NOT NULL AND instance_ref->>'owner'='domain'
                  AND instance_ref->>'type' IN ('bank_item','generated_item')
            """),
            {"scope": scope, "use": use},
        )
    ).one_or_none()
    if not row:
        return None
    fixed = Ref.model_validate(row.instance_ref)
    adopted = await conversation.fixed_adoption(db, scope, row.adoption_ref)
    course = adopted.snapshot.course_id
    if course is None or not fixed.version:
        return None
    await conversation.bank.protect_course(db, course)
    return ProtectedUse(scope, row.adoption_ref, use, fixed, course)


# 交卷会结束本轮，但不一定结束整场。收录可以在交卷后发生，跳转必须等整场结束。
_SUBMITTED = """
    FROM interaction.submissions s
    JOIN interaction.task_uses u ON (u.task_use_id,u.scope_id,u.activity_id,u.round_id,
         u.adoption_ref)=(s.task_use_ref,s.scope_id,s.activity_id,s.round_id,s.adoption_ref)
    JOIN interaction.activities a ON (a.scope_id,a.activity_id,a.adoption_ref)=
         (s.scope_id,s.activity_id,s.adoption_ref) AND a.type='detection'
    JOIN interaction.detection_rounds r ON (r.round_id,r.activity_id,r.task_use_ref)=
         (s.round_id,s.activity_id,s.task_use_ref)
    JOIN interaction.round_revisions rr ON rr.round_id=r.round_id
         AND rr.state='closed' AND rr.reason='submitted'
         AND rr.submission_ref=s.submission_id AND rr.source_input_ref=s.source_input_ref
    JOIN interaction.messages m ON m.message_id=u.provided_message_ref AND m.scope_id=s.scope_id
    JOIN interaction.message_assignments ma ON ma.message_id=m.message_id
         AND ma.activity_id=s.activity_id
    JOIN runtime.events e ON e.event_id=s.source_event_id AND e.scope_id=s.scope_id
    WHERE s.scope_id=:scope AND s.submission_id=:submission AND u.purpose='detection'
      AND u.instance_ref->>'owner'='domain'
      AND u.instance_ref->>'type' IN ('bank_item','generated_item')
      AND EXISTS (
          SELECT 1 FROM jsonb_array_elements(m.parts) p
          WHERE p->>'type'='question' AND p->>'purpose'='detection'
            AND p->'task_use_ref'->>'owner'='interaction'
            AND p->'task_use_ref'->>'type'='task_use'
            AND p->'task_use_ref'->>'id'=s.task_use_ref::text
            AND p->'card'=u.method_conditions->'question_card'
      )
"""


async def submission_sequence(
    db: AsyncConnection, scope: UUID, submission_id: UUID, protected: ProtectedUse | None
) -> int | None:
    """空间锁内重读原提交，不能用反馈的事件顺序覆盖移出边界。"""
    row = (
        await db.execute(
            text(
                "SELECT e.scope_event_seq, s.adoption_ref, s.task_use_ref, u.instance_ref "
                + _SUBMITTED
            ),
            {"scope": scope, "submission": submission_id},
        )
    ).one_or_none()
    if not row:
        return None
    if (
        protected is None
        or protected.scope != scope
        or protected.adoption != row.adoption_ref
        or protected.use_id != row.task_use_ref
        or protected.fixed != Ref.model_validate(row.instance_ref)
    ):
        raise RequestError(409, "revision_conflict", "出示题版已变化，请重试原请求。")
    return row.scope_event_seq


async def detection_link(
    db: AsyncConnection, scope: UUID, submission_id: UUID
) -> tuple[UUID, UUID] | None:
    """只提供本人原检测终态的活动与出题消息，沿用历史回看的消息锚点。"""
    row = (
        await db.execute(
            text(
                "SELECT s.activity_id, m.message_id "
                + _SUBMITTED
                + """
                 AND EXISTS (
                    SELECT 1 FROM interaction.activity_heads h
                    JOIN interaction.activity_revisions v USING(activity_id,revision)
                    WHERE h.activity_id=s.activity_id AND v.run_state IN ('completed','cancelled')
                 )
                """
            ),
            {"scope": scope, "submission": submission_id},
        )
    ).one_or_none()
    return (row.activity_id, row.message_id) if row else None
