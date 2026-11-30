"""编排已受理的学生输入，在本轮事务中保存结果。"""

from uuid import NAMESPACE_URL, UUID, uuid5

from deermind.abstractions.ai.contracts import ExecutionConfig
from deermind.abstractions.encoding import canonical_json
from deermind.abstractions.executions import Execution, RunInput
from deermind.foundation.system.events.attachments import FactAttachments
from deermind.foundation.system.executions import store
from deermind.foundation.system.public.errors import RequestError
from deermind.spaces.interaction import conversation_facts as facts
from deermind.spaces.interaction import (
    history,
)
from deermind.spaces.interaction.answer_feedback import read_answer_context, save_answer_feedback
from deermind.spaces.interaction.blueprints import entry_node
from deermind.spaces.interaction.chat_lifecycle import apply_signal, ask_after_detection
from deermind.spaces.interaction.conversation import (
    Conversation,
)
from deermind.spaces.interaction.learning_materials import CourseIndex, ReadCourse
from deermind.spaces.interaction.public import (
    ConfigView,
)
from deermind.spaces.interaction.reply_candidate import ReplyCandidate
from deermind.spaces.interaction.rounds import DetectionRounds
from deermind.spaces.interaction.student_context import (
    ActivityConfig,
    ReadChapter,
    ReadMastery,
    ReadQuestion,
    StudentContext,
)
from deermind.spaces.interaction.teaching_questions import (
    TeachingCard,
)
from deermind.spaces.interaction.teaching_turn import apply_teaching_turn
from deermind.spaces.interaction.turn_requests import SpaceAdoption, TurnRequests
from deermind.spaces.interaction.turn_result import Reply, TeachingReply, TurnOutcome, complete_turn
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncConnection


class StudentTurns:
    """空间内只接受一个交流输入，完成和停止竞争同一提交资格。"""

    def __init__(
        self,
        conversation: Conversation,
        current_adoption: SpaceAdoption,
        attachments: FactAttachments,
        queue: str,
        config: ExecutionConfig | None,
        activity_config: ActivityConfig,
        read_chapter: ReadChapter,
        read_mastery: ReadMastery | None = None,
        course_index: CourseIndex | None = None,
        read_course: ReadCourse | None = None,
        read_question: ReadQuestion | None = None,
    ) -> None:
        self.conversation = conversation
        self.engine = conversation.engine
        self.requests = TurnRequests(conversation, current_adoption, attachments, queue, config)
        self.current_adoption = current_adoption
        self.activity_config = activity_config
        self.read_course = read_course
        self.rounds = (
            DetectionRounds(conversation, activity_config, read_question) if read_question else None
        )
        self.registry = self.requests.registry
        self.context_builder = StudentContext(
            conversation, self.registry, activity_config, read_chapter, read_mastery, course_index
        )

    async def finish(
        self,
        run: RunInput,
        candidate: ReplyCandidate,
        candidate_id: UUID,
        card: TeachingCard | None = None,
        *,
        post_close: bool = False,
    ) -> None:
        """按当前活动、作答状态和已核对的回复候选决定本轮正式消息与收尾。"""
        config = None
        parent_config = None
        bundle = None
        async with self.engine.connect() as db:
            original = await store.load(db, run.execution_id)
            grant = await store.authorization(db, run.execution_id)
            current = await history.current(db, original.scope_id)
            leaf = current.current_activity
            requested = candidate.teaching
            # “换个例子”可能用讲解口吻回答，继续同一活动时仍按当前类型复核。
            if (
                requested
                and requested.placement == "continue"
                and leaf
                and leaf.type in {"question_answer", "explanation"}
                and candidate.intent in {"question_answer", "explanation"}
                and leaf.type != candidate.intent
            ):
                active_state = await history.activity_at(
                    db, original.scope_id, leaf.activity_ref.activity_id
                )
                if active_state.identity.guide_ref:
                    candidate = candidate.model_copy(update={"intent": leaf.type})
            if requested and candidate.intent in {"explanation", "question_answer"}:
                # 继续当前活动用 current 位置，否则按入口位置生成上下文包标识。
                position = (
                    "current"
                    if leaf and leaf.type == candidate.intent and requested.placement == "continue"
                    else "entry"
                )
                context_id = uuid5(
                    NAMESPACE_URL, f"{run.execution_id}:{candidate.intent}:{position}"
                )
                raw = await db.scalar(
                    text(
                        "SELECT to_jsonb(c)-'source_event_id' FROM interaction.context_bundles c "
                        "WHERE bundle_id=:id AND run_ref=:run"
                    ),
                    {"id": context_id, "run": run.execution_id},
                )
                if raw is not None:
                    # 命中已准备的上下文包，解码为事实对象。
                    bundle = facts.ContextFact.model_validate_json(canonical_json(raw))
            parent = (
                await history.activity_at(db, original.scope_id, leaf.activity_ref.activity_id)
                if leaf and (leaf.type in {"explanation", "question_answer"} or post_close)
                else None
            )
        teaching_intent = ("explanation", "question_answer")
        # 有上下文包时按包内目的取配置；父活动挂子活动时另取父配置。
        if bundle is not None:
            config, _course = await self.activity_config(
                original.scope_id, bundle.adoption_ref, bundle.purpose, bundle.settings_id
            )
            if parent and bundle.activity_revision_ref is None:
                # 上下文未挂活动修订时，需要父蓝图配置校验子活动落点。
                parent_config, _course = await self.activity_config(
                    original.scope_id,
                    parent.identity.adoption_ref,
                    parent.identity.type,
                    parent.identity.settings_id,
                )
        elif candidate.intent == "free_chat" and leaf is None:
            # 无活动时的自由交谈，按当前采用取自由交谈配置。
            config, _course = await self.activity_config(
                original.scope_id, UUID(grant.basis_refs[0].id), "free_chat", None
            )
        async with self.engine.begin() as db:
            saved = await store.lock_owned(db, self.registry, run.execution_id)
            if saved.state == "completed":
                # 执行已完成，避免重复收尾。
                return
            work = await store.active(db, self.registry, run, "finish")
            practice = await read_answer_context(db, UUID(work.input_ref.id))
            position = await history.current(db, work.scope_id)
            if practice is not None:
                if candidate.intent == "feedback" and candidate.verdict is not None:
                    # 带评价结论的反馈请求，落作答反馈并完成本轮。
                    await save_answer_feedback(
                        self.conversation, db, work, candidate, candidate_id, practice
                    )
                    outcome, reply = "completed", candidate.wording
                else:
                    # 有作答上下文但未带有效评价结论，阻断反馈。
                    outcome, reply = "blocked", "作答已保存，暂时无法给出本题反馈。"
                if practice.round_id:
                    reply = await ask_after_detection(
                        self.conversation, db, work, reply, practice.request_id
                    )
            elif candidate.intent == "activity_control":
                try:
                    async with db.begin_nested():
                        response = await apply_signal(
                            self.conversation, db, work, candidate.activity_signal, self.rounds
                        )
                    outcome = "completed"
                except RequestError as error:
                    outcome, response = "needs_input", Reply(error.message)
                await complete_turn(
                    self.conversation, db, self.registry, run, work, outcome, response
                )
                return
            elif (
                candidate.intent == "free_chat"
                and position.current_round
                and position.current_round.state == "closed"
            ):
                # 轮次已关闭，可回应一般交流；检测活动仍等待学生确认结束。
                outcome, reply = "completed", candidate.wording
            elif position.current_round and (
                not post_close
                or position.current_round.state != "closed"
                or requested is None
                or requested.placement != "child"
                or candidate.intent not in teaching_intent
            ):
                # 检测轮进行中，除已闭环的子活动落点外，先等待提交本题。
                outcome, reply = (
                    "needs_input",
                    (
                        candidate.wording
                        if position.current_round.state == "closed"
                        else (
                            "题面在上方题卡里，可以重新查看。"
                            "你可以提交作答，也可以直接提出需要的帮助。"
                        )
                    ),
                )
            elif candidate.question and card is None:
                # 要求出题但尚无可用题卡，阻断并提示继续当前内容。
                outcome, reply = "blocked", "暂时没有准备好符合要求的题，可以继续当前内容。"
            elif candidate.intent in teaching_intent:
                outcome, reply = await apply_teaching_turn(
                    self.conversation,
                    db,
                    work,
                    candidate,
                    config,
                    parent_config,
                    bundle,
                    candidate_id,
                )
            else:
                # 非教学类意图，走通用解释/自由交谈分支。
                outcome, reply = await self._interpret(db, work, candidate, config)
            if card and outcome == "completed":
                # 按题卡用途切换首屏话术：练习先做，例题先讲。
                reply = (
                    "可以先试着完成这道练习。"
                    if card.part.purpose == "practice"
                    else "我们看这道例题。"
                )
            teaching_reply = (
                outcome == "completed"
                and practice is None
                and candidate.intent in teaching_intent
                and candidate.question is None
                and card is None
            )
            # 教学回复携带记忆提议；普通回复附带已完成题卡。
            content = (
                TeachingReply(reply, candidate.memory)
                if teaching_reply
                else Reply(reply, card if outcome == "completed" else None)
            )
            await complete_turn(self.conversation, db, self.registry, run, work, outcome, content)

    async def acknowledge_answer(self, run: RunInput) -> None:
        """对已受理的检测作答保存回执消息，重复完成时直接返回。"""
        async with self.engine.begin() as db:
            existing = await store.lock_owned(db, self.registry, run.execution_id)
            if existing.state == "completed":
                # 已完成的作答确认不重复处理。
                return
            work = await store.active(db, self.registry, run, "finish")
            answer = await read_answer_context(db, UUID(work.input_ref.id))
            if answer is None or answer.round_id is None:
                # 确认作答必须挂在已受理的检测轮次答案上。
                raise ValueError("An accepted detection answer is required")
            await complete_turn(
                self.conversation,
                db,
                self.registry,
                run,
                work,
                "completed",
                Reply("作答已保存，可以继续下一题。"),
            )

    async def _interpret(
        self,
        db: AsyncConnection,
        work: Execution,
        candidate: ReplyCandidate,
        config: ConfigView | None,
    ) -> tuple[TurnOutcome, str]:
        if candidate.intent == "clarify":
            # 澄清意图转为等待补充输入。
            return "needs_input", candidate.wording
        if candidate.intent != "free_chat":
            # 只有自由交谈能从这里创建活动。
            return "blocked", "这个请求需要讲解、答疑或检测。当前还无法开展该活动。"
        current = await history.current(db, work.scope_id)
        if current.current_activity is not None:
            # 已有活动在进行，直接回复完成本轮。
            return "completed", candidate.wording
        if config is None or config.gaps:
            # 课程无自由交谈配置或存在缺口，阻断。
            return "blocked", "这门课程暂未配置自由交谈，请联系管理员。"
        entry = entry_node(config.definition.blueprint)
        start = next(node for node in config.definition.blueprint.nodes if node.node_id == "start")
        if entry is None or "reply" not in entry.allowed_actions:
            # 入口节点不可自动通过或未授权 reply，阻断并返回兜底话术。
            return "blocked", start.fallback.explanation
        trigger = await db.scalar(
            text("SELECT source_event_id FROM interaction.inputs WHERE input_id=:id"),
            {"id": UUID(work.input_ref.id)},
        )
        if not isinstance(trigger, UUID):
            # 开启活动必须能回溯到触发输入的原始事件。
            raise RuntimeError("Student input is missing its source event")
        grant = await store.authorization(db, work.execution_id)
        await self.conversation.begin(
            db,
            work.scope_id,
            UUID(grant.initiator_ref.id),
            grant.basis_refs[0],
            config.config_ref,
            config.definition,
            "free_chat",
            candidate.topic,
            trigger,
            parent_id=None,
            input_id=UUID(work.input_ref.id),
            initial_node=entry.node_id,
            request_ref=UUID(work.acceptance_key),
        )
        return "completed", candidate.wording
