"""受理学生请求，按空间内的执行归属处理重试、停止与回执。"""

from collections.abc import Awaitable, Callable
from datetime import UTC, datetime
from functools import partial
from hashlib import sha256
from uuid import UUID, uuid4, uuid5

from deermind.abstractions.ai.contracts import ExecutionConfig
from deermind.abstractions.encoding import canonical_json
from deermind.abstractions.event_reading import EventPartRef
from deermind.abstractions.events import Ref
from deermind.abstractions.executions import Authorization, Execution
from deermind.foundation.ai import store as ai_store
from deermind.foundation.system.events.attachments import FactAttachments
from deermind.foundation.system.executions import commands, store
from deermind.foundation.system.executions.contracts import Caller, Entry, Registry
from deermind.foundation.system.public.errors import RequestError
from deermind.foundation.system.public.receipts import ReceiptQuery, ReceiptView
from deermind.product.public.authentication import AccountView
from deermind.product.public.courses import SpaceGoalView
from deermind.spaces.interaction import conversation_facts as facts
from deermind.spaces.interaction import (
    daily,
    detection_mistakes,
    detection_page,
    detection_reports,
    greetings,
    history,
)
from deermind.spaces.interaction.answer_feedback import (
    save_submission,
)
from deermind.spaces.interaction.answer_images import prepare_images
from deermind.spaces.interaction.chat_lifecycle import finish_detection
from deermind.spaces.interaction.conversation import (
    SCOPE,
    Conversation,
    draft,
    event_access,
    lock_position,
    next_position,
    receive_message,
    ref,
    store_position,
)
from deermind.spaces.interaction.public import (
    CONTROL_ACTIVITY,
    HANDLE_INPUT,
    PREPARE_DETECTION,
    SUBMIT_ANSWER,
    AbilityReference,
    ActivityControlReceipt,
    ActivityControlResult,
    AnswerCommand,
    AnswerReceipt,
    DailyCommand,
    DailyReceipt,
    LearningInputAcceptance,
    LearningInputCommand,
    LearningTurnResult,
    PageReference,
    PrepareDetectionCommand,
    RetryLearningWork,
    StopReply,
    StudentInput,
    TextPart,
)
from deermind.spaces.interaction.turn_result import (
    Reply,
    finalize_turn,
    reply_step,
    save_result,
    set_active_input,
)
from pydantic import JsonValue
from sqlalchemy import text
from sqlalchemy.exc import NoResultFound
from sqlalchemy.ext.asyncio import AsyncConnection

WORKFLOW = "interaction.handle_input"
type ReadGoal = Callable[[AccountView, UUID], Awaitable[SpaceGoalView]]
type CheckPage = Callable[[UUID, UUID, PageReference], Awaitable[None]]
type SpaceAdoption = Callable[[AsyncConnection, UUID, bool], Awaitable[UUID]]


def _caller(principal: UUID, scope: UUID, action: str) -> Caller:
    return Caller(
        Ref(owner="product", type="account", id=str(principal)),
        "interaction",
        frozenset({(SCOPE, scope)}),
        frozenset({action}),
    )


class TurnRequests:
    """受理输入并控制当前占用学习空间的执行。"""

    def __init__(
        self,
        conversation: Conversation,
        current_adoption: SpaceAdoption,
        attachments: FactAttachments,
        queue: str,
        config: ExecutionConfig | None,
        check_page: CheckPage | None = None,
        read_goal: ReadGoal | None = None,
        challenge_services: tuple[daily.Goal, daily.Stock] | None = None,
    ) -> None:
        self.read_goal = read_goal
        self.challenge_services = challenge_services
        self.check_page = check_page
        self.conversation = conversation
        self.engine = conversation.engine
        self.current_adoption = current_adoption
        self.attachments = attachments
        self.config = config
        self.registry = Registry(
            [
                Entry(
                    "interaction",
                    entry,
                    "ai_operation",
                    Ref(owner="interaction", type="operation", id=entry, version=1),
                    WORKFLOW,
                    queue,
                    self._lock,
                    self._check,
                    partial(finalize_turn, conversation),
                )
                for entry in (HANDLE_INPUT, PREPARE_DETECTION, SUBMIT_ANSWER)
            ]
            + [greetings.entry(WORKFLOW, queue)]
        )

    async def _lock(self, db: AsyncConnection, kind: str, scope: UUID) -> None:
        if kind != SCOPE:
            # 执行锁定只接受学习空间作用域。
            raise PermissionError("Expected learning space")
        await self.current_adoption(db, scope, True)
        await lock_position(db, scope)

    async def check_space(self, account: AccountView, scope: UUID) -> None:
        """按当前账号核对学习空间访问范围。"""
        async with self.engine.connect() as db:
            await self.conversation.authorize(db, account, scope, False)

    async def _check(
        self, db: AsyncConnection, work: Execution, authorization: Authorization, action: str
    ) -> None:
        if action in {"read", "cancel"}:
            # 读取与取消不校验输入持有权。
            return
        scope, input_id = work.scope_id, UUID(work.input_ref.id)
        basis = await self.current_adoption(db, scope, False)
        if work.entry_ref == SUBMIT_ANSWER:
            # 检测的输入在受理时就关闭。后台判题只持有原提交，不占用或推进当前活动。
            detached = await db.scalar(
                text("""
                    SELECT 1 FROM interaction.submissions s
                    JOIN interaction.detection_rounds r ON r.round_id=s.round_id
                    JOIN interaction.round_revisions rr ON rr.round_id=s.round_id
                    WHERE s.scope_id=:scope AND s.source_input_ref=:input
                        AND s.activity_id=r.activity_id AND s.task_use_ref=r.task_use_ref
                        AND rr.state='closed' AND rr.submission_ref=s.submission_id
                """),
                {"scope": scope, "input": input_id},
            )
            if detached:
                if str(basis) != authorization.basis_refs[0].id:
                    raise PermissionError("Detection feedback adoption changed")
                return
        if action == "retry":
            candidate = await history.retryable_work(
                db, scope, authorization.initiator_ref.id, str(basis)
            )
            if candidate is None or candidate.execution_ref != work.execution_id:
                raise RequestError(409, "revision_conflict", "当前交流已变化，无法重试原请求。")
            await set_active_input(db, scope, input_id)
            return
        found = await db.scalar(
            text(
                "SELECT i.input_id FROM interaction.inputs i "
                "JOIN interaction.space_runtime p ON p.scope_id=i.scope_id "
                "WHERE i.scope_id=:scope AND i.input_id=:id AND p.active_input_id=i.input_id "
                "AND p.turn_epoch=i.turn_epoch"
            ),
            {"scope": scope, "id": input_id},
        )
        if found != input_id or str(basis) != authorization.basis_refs[0].id:
            # 输入已不持有空间，或采用依据与授权不符。
            raise PermissionError("Input no longer owns the space or adopted basis")

    async def _read_part(
        self, scope: UUID, event: UUID, request: UUID, event_type: str, path: str
    ) -> str:
        payload = await self.conversation.reader.read_facts(
            SCOPE,
            scope,
            event,
            refs=[EventPartRef(event_id=event, record_id=None, path=path)],
            expected_event_type=event_type,
            correlation_id=request,
        )
        items = payload["items"]
        assert isinstance(items, list) and isinstance(items[0], dict)
        return canonical_json(items[0]["content"])

    async def accept(
        self, account: AccountView, scope: UUID, command: LearningInputCommand
    ) -> LearningInputAcceptance:
        """将聊天输入连同本轮执行一起受理，相同请求沿用原回执。"""
        return await self._accept(account, scope, command)

    async def _accept(
        self,
        account: AccountView,
        scope: UUID,
        command: LearningInputCommand | AnswerCommand | PrepareDetectionCommand,
    ) -> LearningInputAcceptance:
        """加锁前准备材料，在持锁后复核采用版本与本轮执行归属。"""
        entry = HANDLE_INPUT
        if isinstance(command, AnswerCommand):
            # 作答提交：动作记为提交答案，正文取自学生作答。
            entry = action = SUBMIT_ANSWER
            kind = "answer"
            content = StudentInput(text=command.answer.text, attachment_refs=[], explicit_refs=[])
            identity_input = command
        elif isinstance(command, PrepareDetectionCommand):
            # 保留学生确认过的原文，范围由采用快照校验。
            entry = PREPARE_DETECTION
            action, kind = entry, "activity_control"
            content = StudentInput(
                text=command.message or "按当前学习目标准备检测。",
                attachment_refs=[],
                explicit_refs=[],
            )
            identity_input = command
        else:
            # 普通聊天消息。
            action, kind = entry, "message"
            content = command.student_input()
            identity_input = command
        normalized: dict[str, JsonValue] = {
            "digest": sha256(
                canonical_json(identity_input.model_dump(mode="json")).encode()
            ).hexdigest()
        }
        principal = account.account_id
        service = self.conversation
        async with self.engine.connect() as db:
            adoption = await service.authorize(db, account, scope, False)
            saved = await service.receipts.find_completed_request(
                db, principal, action, scope, command.request_id, normalized
            )
            if saved is None:
                await detection_page.check(db, scope, principal)
            photos = (
                await prepare_images(service, db, principal, scope, command)
                if saved is None and isinstance(command, AnswerCommand)
                else []
            )
            before = await history.current(db, scope)
            epoch = (
                await db.scalar(
                    text("SELECT turn_epoch FROM interaction.space_runtime WHERE scope_id=:scope"),
                    {"scope": scope},
                )
                or 0
            )
        if saved is not None:
            # 同请求已有完成记录，按幂等重放回执。
            assert saved.result_ref is not None
            return await self._read_acceptance(scope, UUID(saved.result_ref.id), saved.request_ref)
        if (
            isinstance(command, AnswerCommand)
            and command.round_ref
            and before.current_round
            and before.current_round.round_ref.id == command.round_ref.id
            and before.current_round.state == "closed"
        ):
            # 目标检测轮已闭环，不能再作答。
            raise RequestError(409, "round_closed", "当前检测轮已经结束。")
        basis_refs = [adoption.adoption_ref]
        if isinstance(command, PrepareDetectionCommand):
            if (
                command.target_basis_id
                and adoption.target_basis_ref.id != str(command.target_basis_id)
            ) or (
                command.expected_path_revision is not None
                and command.expected_path_revision != before.latest_message_seq
            ):
                raise RequestError(
                    409, "revision_conflict", "学习目标或学习位置已变化，请重新选择。"
                )
            snapshot = adoption.snapshot
            chapters = set(command.chapter_ids)
            selected = set(command.goal_item_ids)
            if command.goal_item_id:
                selected.add(command.goal_item_id)
            if chapters:
                if chapters - {c.chapter_id for c in snapshot.chapters}:
                    raise RequestError(422, "invalid_scope", "所选章节不在当前学习目标内。")
                selected = {
                    g.item_id for g in snapshot.items if chapters.intersection(g.chapter_refs)
                }
                if not selected:
                    raise RequestError(422, "invalid_scope", "所选章节没有可检测的能力。")
            if selected:
                targets = [g for g in snapshot.items if g.item_id in selected]
                if len(targets) != len(selected) or any(
                    g.item_id in selected for g in snapshot.evaluation_gaps
                ):
                    raise RequestError(422, "invalid_scope", "所选能力不可用，请重新选择。")
                for goal in targets:
                    if (
                        not goal.task_ref
                        or not goal.aspects
                        or (
                            command.aspect_code
                            and not any(
                                a.aspect_ref.aspect_code == command.aspect_code
                                for a in goal.aspects
                            )
                        )
                    ):
                        raise RequestError(422, "invalid_scope", "这项能力或评价方面暂不可检测。")
                    basis_refs.append(
                        Ref(
                            owner="product",
                            type="retest_goal_item"
                            if command.purpose == "retest"
                            else "test_goal_item",
                            id=str(goal.item_id),
                            path=command.aspect_code,
                        )
                    )
                    if command.goal_item_id:
                        content = content.model_copy(
                            update={
                                "reference": AbilityReference(
                                    kind="ability",
                                    task_ref=goal.task_ref,
                                    item_id=goal.item_id,
                                    aspect=command.aspect_code,
                                ),
                                "intent": "retest" if command.purpose == "retest" else "detect",
                            }
                        )
                if command.purpose == "retest":
                    goal_view = await self.read_goal(account, scope) if self.read_goal else None
                    if not goal_view or not any(
                        r.goal_item_id == command.goal_item_id
                        and r.aspect_code == command.aspect_code
                        and str(r.request_id) == command.request_id
                        for r in goal_view.due_retests
                    ):
                        raise RequestError(
                            409, "retest_changed", "复测提醒已变化，请重新查看掌握情况。"
                        )
        if before.active_input_id is not None:
            # 空间尚有进行中输入，拒绝并发。
            raise RequestError(409, "interaction_busy", "正在处理上一条，草稿已保留。")
        if content.attachment_refs:
            # 本轮聊天不接收附件。
            raise RequestError(400, "invalid_reference", "当前聊天只接收文字和教材引用。")
        selected_ref = content.reference
        if isinstance(selected_ref, AbilityReference):
            item = next(
                (
                    i
                    for i in adoption.snapshot.items
                    if i.item_id == selected_ref.item_id and i.task_ref == selected_ref.task_ref
                ),
                None,
            )
            if not item or (
                selected_ref.aspect
                and not any(a.aspect_ref.aspect_code == selected_ref.aspect for a in item.aspects)
            ):
                raise RequestError(
                    422, "invalid_reference", "这项能力或评价方面不在当前学习目标内。"
                )
        elif isinstance(selected_ref, PageReference):
            if not self.check_page:
                raise RequestError(409, "invalid_reference", "暂时无法读取教材原页。")
            await self.check_page(scope, UUID(adoption.adoption_ref.id), selected_ref)
        references = content.materials
        if len(references) == 1 and detection_reports.is_report(references[0]):
            # 仅允许回顾同空间同采用版本的整场完成记录，不把结果消息当成教材节点。
            if before.current_activity and before.current_activity.type == "detection":
                raise RequestError(409, "detection_active", "检测结束后才能查看评价。")
            async with self.engine.connect() as db:
                await detection_reports.check_reference(
                    db, scope, UUID(adoption.adoption_ref.id), references[0]
                )
            references = []
        if references:
            # 显式引用必须落在当前采用快照的章节/内容范围内。
            available = [
                Ref(
                    owner="product", type="chapter", id=str(item.chapter_id), revision=item.revision
                )
                for item in adoption.snapshot.chapters
            ]
            available.extend(
                content
                for chapter in adoption.snapshot.chapters
                for content in chapter.content_refs
            )
            if len(references) > 1 or references[0] not in available:
                # 一次只允许一条引用，且必须在可用清单内。
                raise RequestError(404, "not_found", "引用的教材内容不在当前采用范围内。")
        config = self.config
        if config is None:
            # 缺模型配置，无法启动执行。
            raise RequestError(503, "configuration_unavailable", "学习助手尚未配置模型。")
        response = LearningInputAcceptance(
            request_ref=uuid4(), execution_ref=uuid4(), input_id=uuid4()
        )
        identity = ref("input", response.input_id)
        now = datetime.now(UTC)
        original = facts.InputFact(
            input_id=response.input_id,
            scope_id=scope,
            request_id=command.request_id,
            kind=kind,
            input=content.model_dump(mode="json"),
            turn_epoch=epoch + 1,
            accepted_at=now,
        )
        accepted = draft(
            scope,
            facts.ACCEPTED,
            identity,
            facts.InputAccepted(
                records=[facts.record(facts.INPUT, original.input_id, original)],
                input_ref=identity,
                adoption_ref=adoption.adoption_ref,
                acceptance=response,
            ),
            command.request_id,
        )
        sequence = before.latest_message_seq + 1
        user_message = facts.MessageFact(
            message_id=uuid4(),
            scope_id=scope,
            message_seq=sequence,
            role="student",
            parts=[
                TextPart(
                    part_id="text",
                    type="text",
                    text=content.text or "",
                    textbook_node_id=references[0].id if references else None,
                )
            ],
            source_input_ref=response.input_id,
            source_trigger_ref=None,
            committed_at=now,
        )
        owner = (
            before.current_activity.activity_ref.activity_id if before.current_activity else None
        )
        events = [accepted]
        if not isinstance(command, AnswerCommand):
            async with self.engine.connect() as db:
                owner, messages = await receive_message(
                    db,
                    adoption,
                    before,
                    user_message,
                    command.request_id,
                    command if isinstance(command, LearningInputCommand) else None,
                )
                events.extend(messages)
        prepared = await self.attachments.prepare(
            service.events, event_access(scope, principal), tuple(events)
        )
        async with self.engine.begin() as db:
            receipt = await service.receipts.claim_request(
                db,
                principal_id=str(principal),
                action=action,
                scope_id=str(scope),
                request_id=command.request_id,
                normalized_input=normalized,
                reserved_ref=response.request_ref,
            )
            if receipt.result_ref:
                # 认领时发现已有完成回执，直接重放。
                replay = UUID(receipt.result_ref.id), receipt.request_ref
            else:
                protected = (
                    await detection_mistakes.protect_submission(service, db, scope, command)
                    if isinstance(command, AnswerCommand)
                    else None
                )
                updated = await service.authorize(db, account, scope, True)
                if mistake := content.selected_mistake:
                    from deermind.spaces.interaction.notebook import Notebook

                    notebook = Notebook(service)
                    course = await notebook.access(db, account, scope)
                    selected = await notebook.selected(
                        db, scope, course, mistake.entry_id, mistake.revision
                    )
                    if mistake.focus_unit_key and not any(
                        q.key == mistake.focus_unit_key for q in selected.card.questions
                    ):
                        raise RequestError(422, "unknown_question", "找不到指定的小问。")
                await lock_position(db, scope)
                latest = await history.current(db, scope)
                if (
                    latest.current_activity
                    and isinstance(command, AnswerCommand)
                    and not command.round_ref
                ):
                    await history.check_open(db, scope, latest.current_activity.root_id)
                if latest.current_activity and latest.current_activity.type == "detection":
                    if not isinstance(command, AnswerCommand) or not command.round_ref:
                        raise RequestError(
                            409, "detection_active", "请先提交本题、跳过或中断检测。"
                        )
                    await detection_page.check(
                        db, scope, principal, latest.current_activity.activity_ref.activity_id
                    )
                if latest.active_input_id is not None:
                    # 加锁后仍有进行中输入，视为并发冲突。
                    raise RequestError(409, "interaction_busy", "正在处理上一条，草稿已保留。")
                if (
                    await next_position(db, scope) != (sequence, epoch)
                    or latest.path != before.path
                    or updated.adoption_ref != adoption.adoption_ref
                ):
                    # 消息序号/轮次或采用依据在准备期间发生变化，乐观锁冲突。
                    raise RequestError(409, "revision_conflict", "学习空间已更新，请再发送一次。")
                await service.append(db, scope, principal, response.request_ref, prepared)
                if isinstance(command, AnswerCommand):
                    # 作答输入额外落提交事实。
                    await save_submission(
                        service, db, scope, principal, response, command, latest, photos, protected
                    )
                await store_position(
                    db,
                    scope,
                    owner,
                    sequence - 1 if isinstance(command, AnswerCommand) else sequence,
                    epoch + 1,
                )
                if latest.prepared_plan and isinstance(command, LearningInputCommand):
                    await detection_page.pending(db, scope, response.input_id)
                await set_active_input(db, scope, response.input_id)
                work = await store.accept(
                    db,
                    self.registry,
                    _caller(principal, scope, "accept"),
                    entry_name=entry,
                    scope_kind=SCOPE,
                    scope_id=scope,
                    acceptance_key=str(response.request_ref),
                    input_ref=identity,
                    seconds=300,
                    basis_refs=basis_refs,
                    ai_config_ref=response.execution_ref,
                )
                await ai_store.pin(db, work, config)
                if isinstance(command, AnswerCommand) and command.round_ref:
                    notice = await finish_detection(
                        service, db, work, "作答已保存。", command.request_id
                    )
                    await save_result(service, db, work, "completed", Reply(notice))
                    await set_active_input(db, scope, None)
                await service.receipts.complete_request(
                    db, receipt, ref("event", accepted.event_id)
                )
                replay = None
        return response if replay is None else await self._read_acceptance(scope, *replay)

    async def daily_challenge(
        self, account: AccountView, scope: UUID, command: DailyCommand
    ) -> DailyReceipt:
        if not self.challenge_services:
            raise RequestError(409, "unavailable", "每日挑战暂时不可用。")
        return await daily.arrange(
            self.conversation, account, scope, command, *self.challenge_services
        )

    async def prepare_detection(
        self,
        account: AccountView,
        scope: UUID,
        command: PrepareDetectionCommand,
    ) -> LearningInputAcceptance:
        """将准备检测作为本轮输入受理，题单准备与正式开轮分开。"""
        return await self._accept(account, scope, command)

    async def submit_answer(
        self, account: AccountView, scope: UUID, command: AnswerCommand
    ) -> AnswerReceipt:
        """保存作答提交并返回其原事件和反馈执行身份。"""
        accepted = await self._accept(account, scope, command)
        return AnswerReceipt(
            request_ref=accepted.request_ref,
            submission_ref=ref("submission", command.submission_id),
            event_ref=uuid5(accepted.input_id, "answer-submitted"),
            round_state="closed" if command.round_ref else None,
            feedback_runtime_ref=accepted.execution_ref,
        )

    async def _read_acceptance(
        self, scope: UUID, event: UUID, request: UUID
    ) -> LearningInputAcceptance:
        return LearningInputAcceptance.model_validate_json(
            await self._read_part(scope, event, request, facts.ACCEPTED, "/acceptance")
        )

    async def receipt(
        self, principal: UUID, _session: UUID, query: ReceiptQuery
    ) -> ReceiptView[LearningTurnResult]:
        """核对空间访问权限，按原请求回读交流执行和已保存的业务结果。"""
        async with self.engine.connect() as db:
            saved = await self.conversation.receipts.find_completed_request(
                db, principal, query.action, query.resource_id, query.request_id
            )
        if saved is None or saved.result_ref is None:
            # 无完成回执，按未找到返回。
            return ReceiptView[LearningTurnResult](receipt_state="not_found")
        accepted = await self._read_acceptance(
            query.resource_id, UUID(saved.result_ref.id), saved.request_ref
        )
        async with self.engine.connect() as db:
            state = await store.load(db, accepted.execution_ref)
            finished = await db.scalar(
                text(
                    "SELECT source_event_id FROM interaction.input_results "
                    # 检测输入已在受理当时完成。只重试判题时复用首次业务结果。
                    "WHERE input_id=:id AND (step_key=:step OR "
                    "(step_key='reply' AND outcome='completed')) "
                    "ORDER BY (step_key=:step) DESC LIMIT 1"
                ),
                {"id": accepted.input_id, "step": await reply_step(db, state)},
            )
        turn = (
            LearningTurnResult.model_validate_json(
                await self._read_part(
                    query.resource_id, finished, saved.request_ref, facts.COMPLETED, "/turn_result"
                )
            )
            if finished is not None
            else None  # 尚无完成结果事件，回执停留在已接受状态
        )
        return ReceiptView[LearningTurnResult](
            receipt_state="completed" if turn else "accepted",
            receipt_ref=accepted.request_ref,
            execution_ref=accepted.execution_ref,
            execution_state=state.state,
            business_state=turn.outcome if turn else None,
            result=turn,
        )

    async def retry(
        self, account: AccountView, scope: UUID, command: RetryLearningWork
    ) -> LearningInputAcceptance:
        """仅在原发起人、执行入口及空间状态仍允许时重试。"""
        async with self.engine.begin() as db:
            await self.conversation.authorize(db, account, scope, True)
            try:
                current = await store.load(db, command.execution_ref)
            except NoResultFound as error:
                # 执行记录不存在。
                raise RequestError(404, "not_found", "找不到这次交流。") from error
            if current.scope_id != scope or current.entry_ref not in {
                HANDLE_INPUT,
                PREPARE_DETECTION,
                SUBMIT_ANSWER,
            }:
                # 不属于本空间或非可重试入口。
                raise RequestError(404, "not_found", "找不到这次交流。")
            authorization = await store.authorization(db, current.execution_id)
            if authorization.initiator_ref.id != str(account.account_id):
                # 非发起人无权重试。
                raise RequestError(404, "not_found", "找不到这次交流。")
            try:
                saved = await commands.retry(
                    db,
                    self.registry,
                    _caller(account.account_id, scope, "retry"),
                    current.execution_id,
                    request_id=command.request_id,
                    seconds=300,
                )
            except ValueError as error:
                # 执行状态不允许重试。
                raise RequestError(409, "blocked", "这次交流当前不能重试。") from error
            return LearningInputAcceptance(
                request_ref=UUID(saved.acceptance_key),
                execution_ref=saved.execution_id,
                input_id=UUID(saved.input_ref.id),
            )

    async def stop(
        self, account: AccountView, scope: UUID, command: StopReply
    ) -> ActivityControlReceipt:
        """由目标输入追溯到原执行，在同一事务中取消并保存控制收据。"""
        service = self.conversation
        async with self.engine.connect() as db:
            await service.authorize(db, account, scope, False)
            original = (
                await db.execute(
                    text(
                        "SELECT request_id,kind FROM interaction.inputs "
                        "WHERE scope_id=:scope AND input_id=:input "
                        "AND kind IN ('message','answer','activity_control')"
                    ),
                    {"scope": scope, "input": command.target_input_id},
                )
            ).one_or_none()
            if original is None:
                # 目标输入不存在或类型不可停止。
                raise RequestError(404, "not_found", "找不到这次交流。")
            original_receipt = await service.receipts.find_completed_request(
                db,
                account.account_id,
                {"answer": SUBMIT_ANSWER, "activity_control": PREPARE_DETECTION}.get(
                    original.kind, HANDLE_INPUT
                ),
                scope,
                original.request_id,
            )
        if original_receipt is None or original_receipt.result_ref is None:
            # 原请求未落完成回执，无法定位待停止执行。
            raise RequestError(404, "not_found", "找不到这次交流。")
        accepted = await self._read_acceptance(
            scope, UUID(original_receipt.result_ref.id), original_receipt.request_ref
        )
        async with self.engine.begin() as db:
            receipt = await service.receipts.claim_request(
                db,
                principal_id=str(account.account_id),
                action=CONTROL_ACTIVITY,
                scope_id=str(scope),
                request_id=command.request_id,
                normalized_input=command.model_dump(mode="json", exclude={"request_id"}),
            )
            if receipt.result_ref is None:
                # 取消请求首次认领，加锁后取消原执行。
                adoption = await service.authorize(db, account, scope, True)
                await lock_position(db, scope)
                stopped = await commands.cancel(
                    db,
                    self.registry,
                    _caller(account.account_id, scope, "cancel"),
                    accepted.execution_ref,
                    request_id=command.request_id,
                )
                current = await history.current(db, scope)
                outcome = ActivityControlResult(
                    current=current,
                    outcome="stopped" if stopped.state == "cancelled" else "already_committed",
                    committed_refs=[stopped.result_ref]
                    if stopped.result_ref
                    else [],  # 已落回执则带回引用
                )
                now = datetime.now(UTC)
                _, epoch = await next_position(db, scope)
                identity = ref("input", uuid4())
                original = facts.InputFact(
                    input_id=UUID(identity.id),
                    scope_id=scope,
                    request_id=command.request_id,
                    kind="stop",
                    input=command.model_dump(mode="json"),
                    turn_epoch=epoch,
                    accepted_at=now,
                )
                accepted_event = draft(
                    scope,
                    facts.ACCEPTED,
                    identity,
                    facts.InputAccepted(
                        records=[facts.record(facts.INPUT, original.input_id, original)],
                        input_ref=identity,
                        adoption_ref=adoption.adoption_ref,
                    ),
                    command.request_id,
                )
                return await service.save_control_result(
                    db,
                    scope,
                    account.account_id,
                    receipt,
                    original.input_id,
                    command.request_id,
                    outcome,
                    [],
                    [],
                    prior_events=[accepted_event],
                )
        # 取消请求已有回执，按既有结果重放。
        return await service.replay_control(scope, receipt)
