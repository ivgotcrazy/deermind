"""在已确认的题单上顺序打开正式检测轮。"""

from dataclasses import dataclass
from datetime import UTC, datetime
from uuid import UUID, uuid4

from deermind.abstractions.encoding import canonical_json
from deermind.abstractions.events import EventDraft, Ref
from deermind.foundation.system.public.errors import RequestError
from deermind.product.public.authentication import AccountView
from deermind.spaces.domain.public import PresentedQuestion
from deermind.spaces.interaction import conversation_facts as facts
from deermind.spaces.interaction import (
    detection_page,
    detection_plans,
    history,
    round_facts,
    task_facts,
)
from deermind.spaces.interaction.blueprints import entry_node
from deermind.spaces.interaction.conversation import (
    Conversation,
    activity_change,
    assign_message,
    draft,
    lock_position,
    message_event,
    next_position,
    notice_events,
    ref,
    return_after_reply,
    revise,
    store_position,
)
from deermind.spaces.interaction.public import (
    CONTROL_ACTIVITY,
    ActivityControlReceipt,
    ActivityControlResult,
    ActivityView,
    CurrentConversation,
    OpenDetectionRound,
    QuestionPart,
)
from deermind.spaces.interaction.student_context import ActivityConfig, ReadQuestion
from sqlalchemy import text
from sqlalchemy.engine import Row
from sqlalchemy.ext.asyncio import AsyncConnection


@dataclass(frozen=True)
class OpenedRound:
    """将待提交的开轮事件与学生输入、呈现消息和新轮次的身份一起交给调用方。"""

    events: list[EventDraft]
    input_id: UUID
    message_id: UUID
    subject_ref: Ref
    activity_ref: Ref


class DetectionRounds:
    """将已确认题单中的下一道题绑定到正式检测轮，并保存使用记录。"""

    def __init__(
        self,
        conversation: Conversation,
        activity_config: ActivityConfig,
        read_question: ReadQuestion,
    ) -> None:
        self.conversation = conversation
        self.activity_config = activity_config
        self.read_question = read_question

    async def open(
        self,
        account: AccountView,
        scope: UUID,
        command: OpenDetectionRound,
    ) -> ActivityControlReceipt:
        """按学生确认的活动与题单版本开轮，题目使用、轮次进度和收据共同保存。"""
        service = self.conversation
        principal = account.account_id
        async with service.engine.begin() as db:
            await service.authorize(db, account, scope, False)
            receipt = await service.receipts.claim_request(
                db,
                principal_id=str(principal),
                action=CONTROL_ACTIVITY,
                scope_id=str(scope),
                request_id=command.request_id,
                normalized_input=command.model_dump(mode="json", exclude={"request_id"}),
            )
            if receipt.result_ref:
                # 请求已受理过，按回执重放既有结果。
                return await service.replay_control(scope, receipt)
            adoption = await service.authorize(db, account, scope, True)
            await lock_position(db, scope)
            current = await history.current(db, scope)
            if current.active_input_id:
                # 空间尚有进行中输入，拒绝并发开轮。
                raise RequestError(409, "interaction_busy", "正在处理上一条，请稍候。")
            opened = await self.open_selected(
                db, scope, principal, receipt.request_ref, adoption.adoption_ref, command, current
            )
            result = ActivityControlResult(
                current=await history.current(db, scope),
                outcome="changed",
                committed_refs=[
                    opened.subject_ref,
                    opened.activity_ref,
                    ref("message", opened.message_id),
                ],
            )
            return await service.save_control_result(
                db,
                scope,
                principal,
                receipt,
                opened.input_id,
                command.request_id,
                result,
                [ref("message", opened.message_id)],
                [opened.activity_ref],
            )

    async def open_selected(
        self,
        db: AsyncConnection,
        scope: UUID,
        principal: UUID,
        request: UUID,
        adoption: Ref,
        command: OpenDetectionRound,
        current: CurrentConversation,
        accepted_input: UUID | None = None,
    ) -> OpenedRound:
        """聊天确认和题单按钮共用开轮事务；聊天沿用已受理的输入。"""
        leaf = current.current_activity
        starting = command.action == "start_detection"
        # 叶活动必须是活跃的检测活动，且引用与预期修订一致。
        if (
            leaf is None
            or (leaf.type == "detection") == starting
            or (starting and current.prepared_plan != command.plan_ref)
            or leaf.run_state != "active"
            or leaf.activity_ref != command.activity_ref
            or leaf.activity_ref.revision != command.expected_activity_revision
        ):
            raise RequestError(409, "revision_conflict", "当前检测活动已变化。")
        state = await history.activity_at(db, scope, leaf.activity_ref.activity_id)
        config, _course = await self.activity_config(
            scope,
            state.identity.adoption_ref,
            "detection",
            None if starting else state.identity.settings_id,
        )
        if not config or config.gaps:
            raise RequestError(409, "blocked", "检测配置不可用。")
        first = entry_node(config.definition.blueprint)
        if not first or not any(
            node.node_id == (first.node_id if starting else leaf.node_id)
            and command.action in node.allowed_actions
            for node in config.definition.blueprint.nodes
        ):
            raise RequestError(409, "blocked", "当前不能开始这一轮。")
        if not starting:
            await detection_page.check(db, scope, principal, leaf.activity_ref.activity_id)
        plan = await self._plan(db, scope, leaf.activity_ref.activity_id, command)
        if plan.adoption_ref != UUID(adoption.id):
            # 题单对应的采用已变更，题单失效。
            raise RequestError(409, "stale_plan", "学习目标已更新，请重新准备题单。")
        if command.action == "start_detection":
            # 首轮开题单须处于 prepared，且当前无进行中轮次。
            if plan.status != "prepared" or current.current_round is not None:
                raise RequestError(409, "stale_plan", "该题单已确认。")
        elif (
            plan.status != "confirmed"
            or current.current_round is None
            or not current.current_round.can_continue
        ):
            # 续做要求题单已确认、存在已闭环且仍有剩余项的轮次。
            raise RequestError(409, "blocked", "请先结束当前检测轮。")
        used = set(
            (
                await db.scalars(
                    text(
                        "SELECT item_id FROM interaction.detection_rounds "
                        "WHERE plan_id=:id AND plan_revision=:version"
                    ),
                    {"id": command.plan_ref.plan_id, "version": command.plan_ref.revision},
                )
            ).all()
        )
        used.update(plan.system_unmeasured_items)
        items = [
            detection_plans.PlanItem.model_validate_json(canonical_json(item))
            for item in plan.items
        ]
        selected = next((item for item in items if item.item_id not in used), None)
        if selected is None:
            # 题单项均已使用，题单完成。
            raise RequestError(409, "stale_plan", "题单已完成。")
        task = await self.read_question(db, selected.supplied.task_instance_ref)
        exposed = await db.scalar(
            text(
                "SELECT 1 FROM interaction.task_uses WHERE scope_id=:scope "
                "AND instance_ref->>'id'=:id LIMIT 1"
            ),
            {"scope": scope, "id": selected.supplied.task_instance_ref.id},
        )
        if task and task.card and not exposed:
            from deermind.spaces.interaction.uploads import seen_at_open

            exposed = await seen_at_open(db, scope, task.card)
        if task is None or task.task_ref != selected.requirement.task_ref or exposed:
            if starting:
                raise RequestError(409, "stale_plan", "首题已使用或不可用，请重新准备题单。")
            return await self._unavailable(
                db,
                scope,
                principal,
                request,
                adoption,
                command,
                leaf,
                state,
                plan.confirmed_by_input,
                [*plan.system_unmeasured_items, selected.item_id],
                len(used) + 1,
                len(items),
                bool(exposed),
            )
        if starting:
            started = await self.conversation.begin(
                db,
                scope,
                principal,
                adoption,
                config.config_ref,
                config.definition,
                "detection",
                "检测",
                plan.source_event_id,
                parent_id=leaf.activity_ref.activity_id,
                input_id=accepted_input,
                initial_node=first.node_id,
                request_ref=request,
            )
            await detection_page.start(db, scope, principal, started.activity_id, accepted_input)
            state = await history.activity_at(db, scope, started.activity_id)
            command = command.model_copy(
                update={"activity_ref": started, "expected_activity_revision": started.revision}
            )
        sequence, epoch = await next_position(db, scope)
        opened = self._drafts(
            scope,
            command,
            state,
            selected,
            task,
            adoption,
            plan.confirmed_by_input,
            sequence,
            epoch + (accepted_input is None),
            accepted_input,
            unmeasured=plan.system_unmeasured_items,
        )
        await self.conversation.append(db, scope, principal, request, opened.events)
        await store_position(
            db, scope, state.identity.activity_id, sequence, epoch + (accepted_input is None)
        )
        return opened

    @staticmethod
    def _acceptance(
        scope: UUID,
        adoption: Ref,
        command: OpenDetectionRound,
        input_id: UUID,
        epoch: int,
        now: datetime,
    ) -> EventDraft:
        input_ref = ref("input", input_id)
        input_row = facts.InputFact(
            input_id=input_id,
            scope_id=scope,
            request_id=command.request_id,
            kind="activity_control",
            input=command.model_dump(mode="json"),
            turn_epoch=epoch,
            accepted_at=now,
        )
        accepted = draft(
            scope,
            facts.ACCEPTED,
            input_ref,
            facts.InputAccepted(
                input_ref=input_ref,
                adoption_ref=adoption,
                records=[facts.record(facts.INPUT, input_id, input_row)],
            ),
            command.request_id,
        )
        return accepted

    async def _unavailable(
        self,
        db: AsyncConnection,
        scope: UUID,
        principal: UUID,
        request: UUID,
        adoption: Ref,
        command: OpenDetectionRound,
        leaf: ActivityView,
        state: history.ActivityState,
        confirmed: UUID,
        omitted: list[str],
        ordinal: int,
        total: int,
        exposed: bool,
    ) -> OpenedRound:
        """只在检测中跳过无法出示的固定项，禁止生成作答或评价。"""
        done = ordinal == total
        plan = command.plan_ref
        activity = state.identity.activity_id
        now = datetime.now(UTC)
        input_id, message_id = uuid4(), uuid4()
        seq, epoch = await next_position(db, scope)
        epoch += 1
        accepted = self._acceptance(scope, adoption, command, input_id, epoch, now)
        progress = detection_plans.PlanProgress(
            plan_id=plan.plan_id,
            plan_revision=plan.revision,
            confirmed_by_input=confirmed,
            detection_id=activity,
            status="finished" if done else "confirmed",
            cancelled_items=[],
            system_unmeasured_items=omitted,
            current_round_ref=None,
        )
        plan_ref = ref("detection_plan", plan.plan_id, plan.revision)
        unavailable = round_facts.Unmeasured(
            plan_ref=plan_ref,
            item_id=omitted[-1],
            reason="already_seen" if exposed else "unavailable",
            source_input_ref=ref("input", input_id),
            records=[
                facts.record(detection_plans.PROGRESS, f"{plan.plan_id}:{plan.revision}", progress)
            ],
        )
        change = revise(
            state.position,
            "completed" if done else "active",
            "end" if done else state.position.node_id,
            command.action,
            now,
            input_id=input_id,
        )
        wording = (
            await round_facts.overview(db, activity)
            if done
            else f"第 {ordinal} 题无法出示，记为系统未测，不计入评价。请继续下一题。"
        )
        events = [
            accepted,
            activity_change(state.identity, change, command.request_id),
            draft(scope, round_facts.UNMEASURED, plan_ref, unavailable, command.request_id),
            *notice_events(
                scope,
                activity,
                message_id,
                seq,
                wording,
                now,
                input_id=input_id,
                request=command.request_id,
            ),
        ]
        next_leaf: UUID | None = activity
        if done:
            next_leaf, seq, _, back = await return_after_reply(
                db, scope, leaf, seq, input_id, command.request_id
            )
            events.extend(back)
            await detection_page.release(db, scope, activity)
        await self.conversation.append(db, scope, principal, request, events)
        await store_position(db, scope, next_leaf, seq, epoch)
        return OpenedRound(
            events, input_id, message_id, plan_ref, ref("activity", activity, change.revision)
        )

    @staticmethod
    async def _plan(
        db: AsyncConnection,
        scope: UUID,
        activity: UUID,
        command: OpenDetectionRound,
    ) -> Row[tuple[UUID, list[object], str, UUID | None, UUID, list[str]]]:
        fixed = command.plan_ref
        row = (
            await db.execute(
                text(
                    "SELECT v.adoption_ref,v.items,p.status,p.confirmed_by_input,h.source_event_id,"
                    "p.system_unmeasured_items "
                    "FROM interaction.detection_plans h "
                    "JOIN interaction.plan_revisions v USING(plan_id) "
                    "JOIN interaction.plan_progress p "
                    "ON (p.plan_id,p.plan_revision)=(v.plan_id,v.revision) "
                    "WHERE h.scope_id=:scope AND COALESCE(p.detection_id,h.activity_id)=:activity "
                    "AND v.plan_id=:id "
                    "AND v.revision=:revision AND NOT EXISTS ("
                    "SELECT 1 FROM interaction.plan_revisions newer "
                    "WHERE newer.plan_id=v.plan_id AND newer.revision>v.revision) FOR UPDATE OF p"
                ),
                {
                    "scope": scope,
                    "activity": activity,
                    "id": fixed.plan_id,
                    "revision": fixed.revision,
                },
            )
        ).one_or_none()
        if row is None:
            # 指定题单版本不存在或已被更新版本取代。
            raise RequestError(409, "stale_plan", "找不到当前题单版本，请重新准备。")
        return row

    @staticmethod
    def _drafts(
        scope: UUID,
        command: OpenDetectionRound,
        active: history.ActivityState,
        selected: detection_plans.PlanItem,
        task: PresentedQuestion,
        adoption: Ref,
        confirmed: UUID | None,
        seq: int,
        epoch: int,
        accepted_input: UUID | None = None,
        unmeasured: list[str] | None = None,
    ) -> OpenedRound:
        now = datetime.now(UTC)
        input_id = accepted_input or uuid4()
        message_id, round_id, use_id = uuid4(), uuid4(), uuid4()
        activity = command.activity_ref.activity_id
        input_ref, task_ref, round_ref = (
            ref("input", input_id),
            ref("task_use", use_id),
            ref("round", round_id, 1),
        )
        change = revise(
            active.position,
            "active",
            active.position.node_id,
            command.action,
            now,
            input_id=input_id,
        )
        change = change.model_copy(update={"related_round_ref": round_ref})
        activity_ref = ref("activity", activity, change.revision)
        plan = command.plan_ref
        plan_ref = ref("detection_plan", plan.plan_id, plan.revision)
        accepted = DetectionRounds._acceptance(scope, adoption, command, input_id, epoch, now)
        message = facts.MessageFact(
            message_id=message_id,
            scope_id=scope,
            message_seq=seq,
            role="assistant",
            parts=[
                QuestionPart(
                    part_id="question",
                    type="question",
                    title=task.title,
                    purpose="detection",
                    task_use_ref=task_ref,
                    statement=task.statement,
                    card=task.card,
                )
            ],
            source_input_ref=input_id,
            source_trigger_ref=None,
            committed_at=now,
        )
        use = task_facts.TaskUseFact(
            task_use_id=use_id,
            scope_id=scope,
            activity_id=activity,
            round_id=round_id,
            plan_item_ref=plan_ref.model_copy(update={"path": "/items/" + selected.item_id}),
            instance_ref=selected.supplied.task_instance_ref,
            statement=task.statement.model_dump(mode="json"),
            adoption_ref=UUID(adoption.id),
            purpose="detection",
            method_conditions={
                **({"question_card": task.card.model_dump(mode="json")} if task.card else {}),
                **selected.requirement.model_dump(mode="json"),
                **task_facts.assessment_conditions(
                    task.task_ref,
                    selected.supplied,
                    task.answer_basis.model_dump(mode="json") if task.answer_basis else None,
                    task,
                ),
            },
            prepared_at=now,
            provided_message_ref=message_id,
        )
        case = round_facts.Round(
            round_id=round_id,
            activity_id=activity,
            plan_id=plan.plan_id,
            plan_revision=plan.revision,
            item_id=selected.item_id,
            task_use_ref=use_id,
            opened_at=now,
        )
        state = round_facts.RoundRevision(
            round_id=round_id,
            revision=1,
            state="open",
            reason=command.action,
            source_input_ref=input_id,
            source_trigger_ref=None,
            submission_ref=None,
            created_at=now,
        )
        next_step = detection_plans.PlanProgress(
            plan_id=plan.plan_id,
            plan_revision=plan.revision,
            confirmed_by_input=confirmed or input_id,
            detection_id=activity,
            status="confirmed",
            cancelled_items=[],
            current_round_ref=round_id,
            system_unmeasured_items=unmeasured or [],
        )
        task_created = draft(
            scope,
            task_facts.PRESENTED,
            task_ref,
            task_facts.TaskUseCreated(
                task_use_ref=task_ref,
                activity_ref=activity_ref,
                plan_ref=plan_ref,
                round_ref=round_ref,
                adoption_ref=adoption,
                records=[facts.record(task_facts.TASK_USE, use_id, use)],
            ),
            command.request_id,
        )
        started = draft(
            scope,
            round_facts.STARTED,
            round_ref,
            round_facts.RoundStarted(
                round_ref=round_ref,
                activity_ref=activity_ref,
                plan_ref=plan,
                task_use_ref=task_ref,
                source_input_ref=input_ref,
                records=[
                    facts.record(round_facts.ROUND, round_id, case),
                    facts.record(round_facts.REVISION, f"{round_id}:1", state),
                    facts.record(
                        detection_plans.PROGRESS, f"{plan.plan_id}:{plan.revision}", next_step
                    ),
                ],
            ),
            command.request_id,
        )
        shown = [
            message_event(message, activity, command.request_id),
            assign_message(message, activity, command.request_id),
        ]
        activity_event = activity_change(active.identity, change, command.request_id)
        return OpenedRound(
            [
                *([] if accepted_input else [accepted]),
                activity_event,
                *shown,
                task_created,
                started,
            ],
            input_id,
            message_id,
            round_ref,
            activity_ref,
        )
