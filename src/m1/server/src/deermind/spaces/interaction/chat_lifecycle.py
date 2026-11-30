"""根据本轮聊天提议推进活动树。所有变更与本轮回复一起提交。"""

from datetime import UTC, datetime
from uuid import UUID

from deermind.abstractions.events import EventDraft
from deermind.abstractions.executions import Execution
from deermind.foundation.system.executions import store
from deermind.foundation.system.public.errors import RequestError
from deermind.spaces.interaction import history, round_facts, teaching_opportunities
from deermind.spaces.interaction.conversation import (
    Conversation,
    activity_change,
    control_changes,
    draft,
    lock_position,
    revise,
)
from deermind.spaces.interaction.public import (
    ActivityCommand,
    DetectionPlanRef,
    OpenDetectionRound,
    RunState,
)
from deermind.spaces.interaction.reply_candidate import ActivitySignal
from deermind.spaces.interaction.rounds import DetectionRounds
from deermind.spaces.interaction.turn_result import Reply
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncConnection


async def ask_after_detection(
    service: Conversation, db: AsyncConnection, work: Execution, wording: str, request_id: str
) -> str:
    """最后一轮已关闭时，为使用教学指引的活动登记等待反馈的修订。"""
    current = await history.current(db, work.scope_id)
    leaf, opened = current.current_activity, current.current_round
    if not leaf or not opened or opened.state != "closed" or opened.can_continue:
        return wording
    state = await history.activity_at(db, work.scope_id, leaf.activity_ref.activity_id)
    if state.identity.guide_ref is None or state.position.reason == "awaiting_feedback":
        return wording
    grant = await store.authorization(db, work.execution_id)
    change = revise(
        state.position,
        "active",
        leaf.node_id,
        "awaiting_feedback",
        datetime.now(UTC),
        input_id=UUID(work.input_ref.id),
    )
    await service.append(
        db,
        work.scope_id,
        UUID(grant.initiator_ref.id),
        UUID(work.acceptance_key),
        [activity_change(state.identity, change, request_id)],
    )
    return wording + "\n\n这次检测的题已经做完了。还有想问的地方吗？"


async def apply_signal(
    service: Conversation,
    db: AsyncConnection,
    work: Execution,
    signal: ActivitySignal | None,
    rounds: DetectionRounds | None,
) -> Reply:
    """将有学生原话支持的活动动作转为修订、轮次事实和空间当前活动的更新。"""
    scope, identity = work.scope_id, UUID(work.input_ref.id)
    # 候选生成期间空间可能已切换输入。先锁活动位置，再核对原话和占用身份。
    await lock_position(db, scope)
    current = await history.current(db, scope)
    source = (
        await db.execute(
            text(
                "SELECT input->>'text' AS words,request_id FROM interaction.inputs "
                "WHERE scope_id=:scope AND input_id=:id"
            ),
            {"scope": scope, "id": identity},
        )
    ).one()
    if (
        not signal
        or signal.quote not in (source.words or "")
        or current.active_input_id != identity
    ):
        raise RequestError(409, "clarify", "你想继续、暂停，还是结束当前活动？")

    owner = await store.authorization(db, work.execution_id)
    principal, request = UUID(owner.initiator_ref.id), UUID(work.acceptance_key)
    leaf = current.current_activity
    action = signal.action
    if (
        leaf
        and not (
            await history.activity_at(db, scope, leaf.activity_ref.activity_id)
        ).identity.guide_ref
    ):
        raise RequestError(409, "clarify", "这个空间沿用创建时的活动设置。")
    if action == "open_round":
        if not rounds or not leaf or leaf.type != "detection":
            raise RequestError(409, "clarify", "要先准备一份检测题单吗？")
        plan = (
            await db.execute(
                text(
                    "SELECT p.plan_id,p.plan_revision FROM interaction.detection_plans h "
                    "JOIN interaction.plan_progress p USING(plan_id) WHERE h.scope_id=:scope "
                    "AND h.activity_id=:activity AND p.status IN ('prepared','confirmed') "
                    "ORDER BY h.created_at DESC,p.plan_revision DESC LIMIT 1"
                ),
                {"scope": scope, "activity": leaf.activity_ref.activity_id},
            )
        ).one_or_none()
        if not plan:
            raise RequestError(409, "clarify", "这次检测没有可继续的题目了。")
        command = OpenDetectionRound(
            request_id=source.request_id,
            action="continue_detection" if current.current_round else "start_detection",
            activity_ref=leaf.activity_ref,
            expected_activity_revision=leaf.activity_ref.revision,
            plan_ref=DetectionPlanRef(plan_id=plan.plan_id, revision=plan.plan_revision),
        )
        await rounds.open_selected(
            db, scope, principal, request, owner.basis_refs[0], command, current, identity
        )
        return Reply("可以开始作答了。")

    path = await history.lineage(db, scope, leaf.activity_ref.activity_id) if leaf else []
    subject = leaf.activity_ref.activity_id if leaf else None
    if action == "resume":
        options = await history.lifecycle_context(db, scope, current)
        if not any(item["id"] == signal.resume_id for item in options["paused"]):
            raise RequestError(409, "clarify", "你想接着哪个之前的活动？")
        target = await history.lineage(db, scope, UUID(str(signal.resume_id)))
        previous: list[tuple[history.ActivityState, RunState, str]] = [
            (
                s,
                "completed" if s.identity.type == "free_chat" else "paused",
                "end" if s.identity.type == "free_chat" else s.position.node_id,
            )
            for s in path
        ]
        command = ActivityCommand(
            request_id=source.request_id,
            action="resume",
            activity_ref=target[-1].view().activity_ref,
            expected_activity_revision=target[-1].position.revision,
        )
        restored, next_leaf, wording = await control_changes(db, command, target, None)
        changes: list[tuple[history.ActivityState, RunState, str]] = [*previous, *restored]
        subject = next_leaf
    else:
        if not leaf or not path or (leaf.type == "free_chat" and action in {"confirmed", "pause"}):
            raise RequestError(409, "clarify", "现在可以自由交谈。你想聊什么？")
        if action == "confirmed" and path[-1].position.reason != "awaiting_feedback":
            raise RequestError(409, "clarify", "你是想结束这项活动，还是接着往下学？")
        command = ActivityCommand(
            request_id=source.request_id,
            action="pause" if action == "pause" else "finish",
            activity_ref=leaf.activity_ref,
            expected_activity_revision=leaf.activity_ref.revision,
        )
        changes, next_leaf, wording = await control_changes(db, command, path, subject)
        if action == "finish_tree":
            changes = [(s, "completed", "end") for s in reversed(path)]
            next_leaf, wording = None, "这次学习先到这里。"
        if next_leaf is None and action != "pause":
            wording += " 接下来可以自由交谈。"

    now = datetime.now(UTC)
    events: list[EventDraft] = []
    for state, status, node in changes:
        reason = action
        opened = (
            await history.current_round(db, state.identity.activity_id)
            if state.identity.type == "detection"
            else None
        )
        round_change = None
        if opened and (
            (status == "paused" and opened.state == "open")
            or (status == "active" and opened.state == "paused")
        ):
            pausing = status == "paused"
            assert opened.round_ref.revision is not None
            round_change = round_facts.RoundRevision(
                round_id=UUID(opened.round_ref.id),
                revision=opened.round_ref.revision + 1,
                state="paused" if pausing else "open",
                reason="pause" if pausing else "resume",
                source_input_ref=identity,
                source_trigger_ref=None,
                submission_ref=None,
                created_at=now,
            )
        # 结束检测活动时连同在途轮次或剩余题单一起收束，避免留下可继续的旧检测。
        if status == "completed" and state.identity.type == "detection":
            if opened and opened.state in {"open", "paused"}:
                closed, _ = await round_facts.close_payload(
                    db, opened, identity, "finished", None, now
                )
                events.append(
                    draft(scope, round_facts.CLOSED, closed.revision_ref, closed, source.request_id)
                )
            else:
                cancellation = await round_facts.cancel_remaining(
                    db, state.identity, work.input_ref
                )
                if cancellation:
                    events.append(
                        draft(
                            scope,
                            round_facts.CANCELLED_PLAN,
                            cancellation.plan_ref,
                            cancellation,
                            source.request_id,
                        )
                    )
        if status == "active":
            previous_reason = await db.scalar(
                text(
                    "SELECT reason FROM interaction.activity_revisions "
                    "WHERE activity_id=:id AND run_state='active' ORDER BY revision DESC LIMIT 1"
                ),
                {"id": state.identity.activity_id},
            )
            if previous_reason == "awaiting_feedback":
                reason = "awaiting_feedback"
            if opened and opened.state == "closed" and not opened.can_continue:
                reason = "awaiting_feedback"
                wording += " 这次检测还有想问的地方吗？"
        revision = revise(state.position, status, node, reason, now, input_id=identity)
        event = activity_change(
            state.identity, revision, source.request_id, round_change=round_change
        )
        events.append(event)
        if status == "completed":
            closure = await teaching_opportunities.closed(
                db,
                scope,
                state,
                identity,
                event,
                "completed" if action == "confirmed" else "interrupted",
            )
            if closure:
                events.append(closure)
    await service.append(db, scope, principal, request, events)
    await db.execute(
        text("UPDATE interaction.space_runtime SET current_leaf_ref=:leaf WHERE scope_id=:scope"),
        {"leaf": next_leaf, "scope": scope},
    )
    return Reply(wording, message_activity=subject)
