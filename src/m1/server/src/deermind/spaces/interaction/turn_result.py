"""在持有空间的事务内保存学生本轮结果并释放输入占用。"""

from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Literal
from uuid import UUID, uuid4

from deermind.abstractions.events import Ref
from deermind.abstractions.executions import Execution, RunInput, State
from deermind.foundation.system.executions import commands, store
from deermind.foundation.system.executions.contracts import Registry
from deermind.spaces.interaction import conversation_facts as facts
from deermind.spaces.interaction import (
    history,
    memory_facts,
    provision_facts,
    teaching_opportunities,
)
from deermind.spaces.interaction.conversation import (
    Conversation,
    assign_message,
    draft,
    message_event,
    next_position,
    ref,
    return_after_reply,
    store_position,
)
from deermind.spaces.interaction.detection_help import provided_help_event
from deermind.spaces.interaction.memory_steps import remember_from_reply
from deermind.spaces.interaction.public import (
    DetectionPlanPart,
    LearningTurnResult,
    TextPart,
)
from deermind.spaces.interaction.teaching_questions import (
    TeachingCard,
    presented_card,
)
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncConnection

type TurnOutcome = Literal["completed", "needs_input", "blocked", "failed", "cancelled"]


@dataclass(frozen=True)
class Reply:
    """普通回复可携带已准备的题卡或题单，以及本条消息的活动归属。"""

    text: str
    content: TeachingCard | DetectionPlanPart | None = None
    message_activity: UUID | None = None
    memory: memory_facts.Remember | None = None


@dataclass(frozen=True)
class TeachingReply:
    """教学回复附带待核验的记忆建议，正式记忆在同一轮保存时决定。"""

    text: str
    memory: memory_facts.Remember | None
    pages: tuple[str, ...] = ()


async def complete_turn(
    conversation: Conversation,
    db: AsyncConnection,
    registry: Registry,
    run: RunInput,
    work: Execution,
    outcome: TurnOutcome,
    reply: Reply | TeachingReply,
) -> None:
    """调用方提交事务时，正式结果、回执和空间占用的释放一起生效。"""
    result = await save_result(conversation, db, work, outcome, reply)
    await commands.complete(db, registry, run, result)
    await set_active_input(db, work.scope_id, None)


async def save_result(
    service: Conversation,
    db: AsyncConnection,
    work: Execution,
    outcome: TurnOutcome,
    reply: Reply | TeachingReply | None,
    error: Ref | None = None,
) -> Ref:
    scope, input_id = work.scope_id, UUID(work.input_ref.id)
    content = reply.content if isinstance(reply, Reply) else None
    card = content if isinstance(content, TeachingCard) else None
    plan = content if isinstance(content, DetectionPlanPart) else None
    grant = await store.authorization(db, work.execution_id)
    principal = UUID(grant.initiator_ref.id)
    request_id = await db.scalar(
        text("SELECT request_id FROM interaction.inputs WHERE input_id=:id"), {"id": input_id}
    )
    sequence, epoch = await next_position(db, scope)
    current = await history.current(db, scope)
    leaf = current.current_activity
    current_leaf = leaf.activity_ref.activity_id if leaf else None
    activity = (reply.message_activity if isinstance(reply, Reply) else None) or current_leaf
    messages: list[UUID] = []
    if reply is not None:
        message = facts.MessageFact(
            message_id=uuid4(),
            scope_id=scope,
            message_seq=sequence,
            role="assistant",
            parts=[
                TextPart(
                    part_id="text",
                    type="text",
                    text=reply.text,
                    textbook_pages=list(reply.pages) if isinstance(reply, TeachingReply) else [],
                ),
                *([card.part] if card else []),
                *([plan] if plan else []),
            ],
            source_input_ref=input_id,
            source_trigger_ref=None,
            committed_at=datetime.now(UTC),
        )
        commands_to_save = [message_event(message, activity, request_id)]
        saved_activity = (
            await history.activity_at(db, scope, activity) if activity is not None else None
        )
        if isinstance(reply, TeachingReply) and saved_activity is not None:
            opportunity = await teaching_opportunities.opened(
                db, scope, saved_activity.identity.activity_id
            )
            if opportunity is None:
                # 活动尚无进行中机会，先登记开启事件。
                opened = teaching_opportunities.started(
                    scope, saved_activity, input_id, message.committed_at
                )
                commands_to_save.append(
                    draft(
                        scope,
                        provision_facts.STARTED,
                        opened.opportunity_ref,
                        opened,
                        request_id,
                    )
                )
            provided = await provided_help_event(db, work, message, request_id)
            if provided:
                # 本轮产生了求助记录，追加求助事件。
                commands_to_save.append(provided)
        if reply.memory is not None and saved_activity is not None:
            update = await remember_from_reply(db, work, message, saved_activity, reply.memory)
            if update:
                # 记忆条目有更新，追加记忆修订事件。
                commands_to_save.append(
                    draft(scope, memory_facts.SAVED, update.memory_ref, update, request_id)
                )
            if reply.memory.scope == "space":
                # 模型不能替存储层确认跨活动约定已经生效。
                receipt = (
                    ("我已取消这条约定。" if reply.memory.resolves else "已记下这条约定。")
                    if update
                    else "这次没有更改已保存的约定。"
                )
                body = (
                    reply.text + "\n\n" + receipt if isinstance(reply, TeachingReply) else receipt
                )
                message = message.model_copy(
                    update={
                        "parts": [
                            TextPart(
                                part_id="text",
                                type="text",
                                text=body,
                                textbook_pages=list(reply.pages)
                                if isinstance(reply, TeachingReply)
                                else [],
                            ),
                            *message.parts[1:],
                        ]
                    }
                )
                commands_to_save[0] = message_event(message, activity, request_id)
        if card is not None and leaf is not None and activity is not None:
            assert saved_activity is not None
            if card.part.purpose == "practice":
                # 练习题提交后，尝试关闭对应教学机会。
                closure = await teaching_opportunities.closed(
                    db, scope, saved_activity, input_id, commands_to_save[0], "completed"
                )
                if closure:
                    commands_to_save.append(closure)
            commands_to_save.append(
                presented_card(scope, card, leaf, saved_activity, message, request_id)
            )
        if activity is not None:
            commands_to_save.append(assign_message(message, activity, request_id))
        messages.append(message.message_id)
        next_leaf = current_leaf
        if leaf is not None and leaf.run_state == "completed":
            # 叶活动已完成，回复后沿返回点回到父活动。
            next_leaf, sequence, notice_id, returning = await return_after_reply(
                db, scope, leaf, sequence, input_id, request_id
            )
            commands_to_save.extend(returning)
            messages.append(notice_id)
        await service.append(
            db,
            scope,
            principal,
            UUID(work.acceptance_key),
            commands_to_save,
            source_events=frozenset({card.supply_event_id}) if card else frozenset(),
        )
        if leaf and leaf.run_state == "completed" and saved_activity is not None:
            # 活动完成后再次尝试闭环教学机会（含返回父活动的情形）。
            closure = await teaching_opportunities.closed(
                db, scope, saved_activity, input_id, commands_to_save[0], "completed"
            )
            if closure:
                await service.append(db, scope, principal, UUID(work.acceptance_key), [closure])
        await store_position(db, scope, next_leaf, sequence, epoch)
    result = _result(input_id, await reply_step(db, work), outcome, messages, error)
    result_ref = ref("input_result", result.result_id)
    current = await history.current(db, scope)
    snapshot = current.model_copy(
        update={
            "active_input_id": None,
            "allowed_actions": (
                []
                if not current.current_activity or current.current_activity.type == "detection"
                else ["finish"]
                if current.current_activity.type == "free_chat"
                else ["pause", "finish"]
            ),
        }
    )
    await service.append(
        db,
        scope,
        principal,
        UUID(work.acceptance_key),
        [
            draft(
                scope,
                facts.COMPLETED,
                result_ref,
                facts.InputCompleted(
                    records=[facts.record(facts.RESULT, result.result_id, result)],
                    input_ref=work.input_ref,
                    result_ref=result_ref,
                    turn_result=LearningTurnResult(
                        input_id=input_id,
                        message_refs=messages,
                        current=snapshot,
                        outcome=outcome,
                    ),
                ),
                request_id,
            )
        ],
    )
    return result_ref


async def finalize_turn(
    conversation: Conversation,
    db: AsyncConnection,
    work: Execution,
    state: State,
    cause: Ref | None,
) -> None:
    """异常或取消时登记终态，只在仍属该执行时释放当前输入。"""
    if state == "completed":
        # 已正常收尾，无需二次终态处理。
        return
    if work.entry_ref == "interaction.submit_answer":
        from deermind.spaces.interaction.answer_feedback import (
            read_answer_context,
            save_answer_feedback,
        )

        original = await read_answer_context(db, UUID(work.input_ref.id))
        if (
            original
            and original.answer.get("grading_version") == 2
            and not await db.scalar(
                text("SELECT 1 FROM interaction.answer_feedback WHERE submission_id=:id"),
                {"id": original.submission_id},
            )
        ):
            await save_answer_feedback(
                conversation, db, work, None, None, original, None, failed=state
            )
    active = await history.current(db, work.scope_id)
    if active.active_input_id != UUID(work.input_ref.id):
        # 当前活动输入已不是本次执行，避免覆盖他人状态。
        return
    if state == "cancelled":
        # 取消记为 cancelled 结果，其余异常记为 failed 并附原因引用。
        await save_result(conversation, db, work, "cancelled", None)
    else:
        await save_result(conversation, db, work, "failed", None, cause)
    await set_active_input(db, work.scope_id, None)


async def reply_step(db: AsyncConnection, work: Execution) -> str:
    """首次回复沿用 reply 步骤键，重试将尝试号纳入键以区分结果。"""
    if work.active_attempt_id is None:
        return "reply"
    attempt = await store.attempt(db, work.active_attempt_id)
    return "reply" if attempt.attempt_no == 1 else f"reply:{attempt.attempt_no}"


async def set_active_input(db: AsyncConnection, scope: UUID, identity: UUID | None) -> None:
    """在当前事务中更新空间的输入占用，供受理或释放时使用。"""
    await db.execute(
        text("UPDATE interaction.space_runtime SET active_input_id=:id WHERE scope_id=:scope"),
        {"scope": scope, "id": identity},
    )


def _result(
    input_id: UUID, step: str, outcome: TurnOutcome, messages: list[UUID], error: Ref | None
) -> facts.InputResultFact:
    return facts.InputResultFact(
        result_id=uuid4(),
        input_id=input_id,
        step_key=step,
        outcome=outcome,
        message_refs=[ref("message", message) for message in messages],
        activity_revision_refs=[],
        error_ref=error,
        created_at=datetime.now(UTC),
    )
