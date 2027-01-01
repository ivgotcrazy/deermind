"""生成学习助手的上下文，并记录本次执行实际使用的教学材料。"""

import re
from collections.abc import Awaitable, Callable, Mapping
from datetime import UTC, datetime
from uuid import NAMESPACE_URL, UUID, uuid5

from deermind.abstractions.encoding import canonical_json
from deermind.abstractions.events import Ref
from deermind.abstractions.executions import Execution, RunInput
from deermind.foundation.ai import store as ai_store
from deermind.foundation.system.executions import store
from deermind.foundation.system.executions.contracts import Registry
from deermind.product.public.courses import CourseSnapshot
from deermind.spaces.domain.public import PresentedQuestion
from deermind.spaces.interaction import conversation_facts as facts
from deermind.spaces.interaction import detection_reports, history, memory_facts
from deermind.spaces.interaction.answer_feedback import AnswerContext, read_answer_context
from deermind.spaces.interaction.blueprints import effective_binding, entry_node
from deermind.spaces.interaction.conversation import Conversation, draft, ref
from deermind.spaces.interaction.learning_materials import (
    TOOL_REFS,
    CourseIndex,
    ReadableMaterial,
    activity_index,
)
from deermind.spaces.interaction.mistake_matching import teaching_hints
from deermind.spaces.interaction.practice_requests import next_request
from deermind.spaces.interaction.public import (
    AbilityReference,
    ActivityType,
    ActivityView,
    ConfigView,
    PageReference,
    StudentInput,
)
from deermind.spaces.interaction.teaching_questions import teaching_options
from pydantic import JsonValue
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncConnection

type ActivityConfig = Callable[
    [UUID, UUID, ActivityType, UUID | None], Awaitable[tuple[ConfigView | None, CourseSnapshot]]
]
type ReadQuestion = Callable[[AsyncConnection, Ref], Awaitable[PresentedQuestion | None]]
type ReadPageImage = Callable[[UUID, UUID, PageReference], Awaitable[str]]
type ReadChapter = Callable[[UUID, UUID, Ref], Awaitable[list[dict[str, JsonValue]]]]
type ReadMastery = Callable[[UUID, UUID, Ref | None], Awaitable[dict[str, JsonValue]]]


def planning_topic(activity: ActivityView | None, message: str, *, has_history: bool) -> str | None:
    """仅新对话或明确调整时查错题。调整计划沿用教学目的，换主题只取新主题。"""
    if activity is None or (activity.type == "free_chat" and not has_history):
        return message
    change = re.search(r"(?:调整|换|改|重新).{0,4}(计划|安排|主题)", message)
    if not change:
        return None
    if change[1] == "主题":
        return message[change.end() :].strip(" ：:，,。") or None
    return activity.lesson.purpose if activity.lesson else activity.topic


def feedback_context(submission: AnswerContext, detection_guide: Mapping[str, str]) -> str:
    """按原始判题快照构造学生反馈上下文。"""
    # 用本次任务快照判题。纯客观问由服务端核对，不准备模型材料。
    requirements = submission.conditions
    if not submission.answer.get("review_keys"):
        return canonical_json({"mode": "program_feedback"})
    return (
        canonical_json(
            {
                "mode": "answer_feedback",
                "question": {
                    "card": requirements.get("question_card"),
                    "unit_bases": requirements.get("unit_bases"),
                    "answer_key": requirements.get("answer_key"),
                },
                "review_targets": submission.answer.get("review_targets", []),
                "review_keys": submission.answer["review_keys"],
                "activity_guides": detection_guide if submission.round_id else {},
            }
        )
        + "\n本轮输入（JSON）\n"
        + canonical_json(
            {
                key: value
                for key, value in submission.answer.items()
                if key not in {"review_keys", "review_targets"}
            }
        )
    )


class StudentContext:
    """选择获准材料，并为当前执行固定教学上下文。"""

    def __init__(
        self,
        conversation: Conversation,
        registry: Registry,
        activity_config: ActivityConfig,
        read_chapter: ReadChapter,
        read_mastery: ReadMastery | None,
        course_index: CourseIndex | None,
        read_page_image: ReadPageImage | None = None,
    ) -> None:
        self.conversation = conversation
        self.engine = conversation.engine
        self.registry = registry
        self.activity_config = activity_config
        self.read_page_image = read_page_image
        self.read_chapter = read_chapter
        self.read_mastery = read_mastery
        self.course_index = course_index

    async def build(
        self,
        run: RunInput,
        question: ReadQuestion | None = None,
        *,
        post_close: bool = False,
        mastery_ref: Ref | None = None,
    ) -> str:
        """只从固定输入与当前活动取材。"""
        async with self.engine.begin() as db:
            work = await store.active(db, self.registry, run, "step")
            grant = await store.authorization(db, work.execution_id)
            adoption_id = UUID(grant.basis_refs[0].id)
        _, adopted_course = await self.activity_config(
            work.scope_id, adoption_id, "free_chat", None
        )
        activity_guides = {guide.activity: guide.body for guide in adopted_course.activity_guides}
        detection_guide = {k: v for k, v in activity_guides.items() if k == "detection"}
        async with self.engine.begin() as db:
            submission = await read_answer_context(db, UUID(work.input_ref.id))
            if submission is not None:
                return feedback_context(submission, detection_guide)
            raw = await db.scalar(
                text("SELECT input FROM interaction.inputs WHERE input_id=:id"),
                {"id": UUID(work.input_ref.id)},
            )
            current = await history.current(db, work.scope_id)
            lifecycle = await history.lifecycle_context(db, work.scope_id, current)
            assessment = current.current_round
            if post_close and (assessment is None or assessment.state != "closed"):
                # 检测后求助要求轮次已闭环。
                raise RuntimeError("Post-round help requires a closed round")
            if assessment and not post_close:
                detection: dict[str, object] = {
                    "mode": "detection_message",
                    "lifecycle": lifecycle,
                    "round_state": assessment.state,
                    "activity_guides": detection_guide,
                }
                if (
                    assessment.state == "open"
                    and self.course_index
                    and (await self._reads_enabled(db, work))
                ):
                    # 开轮且允许取材时，附当前题面。
                    detection["question"] = await db.scalar(
                        text(
                            "SELECT statement FROM interaction.task_uses "
                            "WHERE scope_id=:scope AND task_use_id=:id"
                        ),
                        {"scope": work.scope_id, "id": UUID(assessment.task_use_ref.id)},
                    )
                return canonical_json(detection) + "\n本轮输入（JSON）\n" + canonical_json(raw)
            fixed_question = None
            requested_question = None
            hints: list[dict[str, str]] = []
            selected_input = StudentInput.model_validate_json(canonical_json(raw))
            if (action := selected_input.selected_mistake) and adopted_course.course_id:
                from deermind.spaces.interaction.notebook import Notebook

                selected = await Notebook(self.conversation).selected(
                    db, work.scope_id, adopted_course.course_id, action.entry_id, action.revision
                )
                requested_question = {
                    "title": selected.title,
                    "card": selected.card.model_dump(mode="json"),
                }
            if post_close and assessment and question:
                # 检测后求助：回查本轮题目实例作为固定题面。
                source = await db.scalar(
                    text(
                        "SELECT instance_ref FROM interaction.task_uses "
                        "WHERE scope_id=:scope AND task_use_id=:id"
                    ),
                    {"scope": work.scope_id, "id": UUID(assessment.task_use_ref.id)},
                )
                if source is not None:
                    fixed_question = await question(db, Ref.model_validate(source))
            leaf = current.current_activity
            pending = await next_request(
                db,
                work.scope_id,
                leaf.activity_ref.activity_id if leaf and leaf.type != "free_chat" else None,
            )
            active = (
                await history.activity_at(db, work.scope_id, leaf.activity_ref.activity_id)
                if leaf
                else None
            )
            memories = (
                await memory_facts.read(db, work.scope_id, leaf.activity_ref.activity_id)
                if leaf
                else []  # 无叶活动时无可继承记忆
            )
            preferences = (
                await memory_facts.space_entries(db, work.scope_id)
                if not current.current_round
                else []
            )
            covered_through = next(
                (item.basis_message_seq for item in memories if item.kind == "summary"), 0
            )
            # 摘要未保存时，继续读取本轮能放入预算的原消息。
            recent = await db.execute(
                text(
                    "SELECT m.message_id,m.message_seq,m.role,m.parts FROM interaction.messages m "
                    "LEFT JOIN interaction.message_assignments a ON a.message_id=m.message_id "
                    "WHERE m.scope_id=:scope AND m.source_input_ref IS DISTINCT FROM :input "
                    "AND a.activity_id IS NOT DISTINCT FROM CAST(:activity AS uuid) "
                    "AND m.role IN ('student','assistant') AND m.message_seq>:covered "
                    "ORDER BY m.message_seq DESC LIMIT :limit"
                ),
                {
                    "scope": work.scope_id,
                    "input": UUID(work.input_ref.id),
                    "activity": leaf.activity_ref.activity_id if leaf else None,
                    "covered": covered_through,
                    "limit": memory_facts.HISTORY_WINDOW,
                },
            )
            history_text: list[dict[str, JsonValue]] = []
            message_refs: list[Ref] = []
            before = current.latest_message_seq + 1
            remaining = 32 * 1024
            for item in recent.mappings():
                # 历史题面已有完整文字，不让图片编码耗尽近期对话的取材预算。
                parts = [
                    {k: v for k, v in part.items() if k != "card"}
                    if part.get("type") == "question"
                    else part
                    for part in item["parts"]
                ]
                message: dict[str, JsonValue] = {"role": item["role"], "parts": parts}
                remaining -= len(canonical_json(message).encode("utf-8"))
                if remaining < 0:
                    # 预算耗尽，停止纳入更早消息。
                    break
                history_text.append(message)
                message_refs.append(ref("message", item["message_id"]))
                before = item["message_seq"]
            allow_reads = (
                self.course_index is not None
                and mastery_ref is None
                and (active is None or str(active.identity.adoption_ref) == grant.basis_refs[0].id)
                and await self._reads_enabled(db, work)
            )
            readable = (
                await activity_index(
                    db,
                    work.scope_id,
                    UUID(grant.basis_refs[0].id),
                    before,
                    [item.activity_ref.activity_id for item in current.path],
                )
                if allow_reads
                else []  # 不允许取材时不登记可读材料
            )
            if allow_reads and not assessment and not (leaf and leaf.type == "detection"):
                current_id = leaf.activity_ref.activity_id if leaf else None
                chosen_message = next(
                    (
                        UUID(r.id)
                        for r in selected_input.materials
                        if detection_reports.is_report(r)
                    ),
                    None,
                )
                if not chosen_message and current_id:
                    chosen_message = await detection_reports.discussed(
                        db, work.scope_id, current_id
                    )
                reports = await detection_reports.completed(
                    db, work.scope_id, adoption_id, chosen_message
                )
                for label, reference in detection_reports.references(
                    reports, current_id, bool(chosen_message)
                ):
                    readable.append(
                        ReadableMaterial(kind="published", label=label, reference=reference)
                    )
        source = selected_input
        # 只向教师提供已授权的内容及学生选择。输入事实保留定位和版本。
        raw.pop("reference", None)
        if mistake := source.selected_mistake:
            raw["mistake"] = {
                "focus_unit_key": mistake.focus_unit_key,
                "action": source.intent or getattr(mistake, "action", None),
            }
        contexts: list[dict[str, JsonValue]] = []
        quoted: list[dict[str, JsonValue]] = []
        images: list[list[str]] = []
        selection = source.reference
        if isinstance(selection, PageReference):
            if not self.read_page_image:
                raise ValueError("无法读取引用的教材。")
            image = await self.read_page_image(work.scope_id, adoption_id, selection)
            label = "学生框选的教材区域" if selection.box else "学生引用的教材原页"
            images.append([label, image])
            quoted.append({"material": label})
        if isinstance(selection, AbilityReference):
            ability = next(
                (
                    item
                    for item in adopted_course.items
                    if item.item_id == selection.item_id and item.task_ref == selection.task_ref
                ),
                None,
            )
            if not ability:
                raise ValueError("找不到采用的能力。")
            quoted.append(
                {
                    "ability": ability.title,
                    "task": selection.task_ref.model_dump(mode="json"),
                    "aspect": selection.aspect,
                    "requirements": ability.task_conditions.description,
                }
            )
        for reference in source.materials:
            if detection_reports.is_report(reference):
                continue
            parts = await self.read_chapter(work.scope_id, adoption_id, reference)
            if len(canonical_json(parts).encode()) <= 16 * 1024:
                # 章节在取材预算内，整段引用。
                quoted.append(
                    {
                        "ref": reference.model_dump(mode="json"),
                        "parts": [item for item in parts],
                    }
                )
            else:
                # 章节超长，只记省略提示。
                quoted.append(
                    {
                        "ref": reference.model_dump(mode="json"),
                        "omission": "章节超出本轮取材范围，请学生指出具体段落。",
                    }
                )
        adoption = active.identity.adoption_ref if active else adoption_id
        if (
            not source.selected_mistake
            and source.text
            and adopted_course.course_id
            and not post_close
        ):
            topic = planning_topic(
                leaf, source.text, has_history=bool(covered_through or history_text)
            )
            if topic:
                async with self.engine.connect() as db:
                    hints = await teaching_hints(
                        db,
                        work.scope_id,
                        adopted_course.course_id,
                        self.conversation.bank.notebook_items,
                        topic,
                    )
        if allow_reads and self.course_index:
            # 允许取材：从课程目录补登记可读材料。
            async with self.engine.connect() as db:
                readable.extend(
                    await self.course_index(
                        db,
                        work.scope_id,
                        adoption,
                        [Ref(owner="product", type="goal_item", id=str(selection.item_id))]
                        if isinstance(selection, AbilityReference)
                        else [r for r in source.materials if not detection_reports.is_report(r)],
                        source.text or "",
                    )
                )
        lifecycle["enabled"] = any(
            r.type == "activity_guide" for r in adopted_course.activity_config_refs
        )
        if active is None or active.identity.type != "detection" or post_close:
            # 追问和讲授共用同一个教学入口。
            kind: ActivityType = "explanation"
            positions: list[history.ActivityState | None] = [None]
            if active and active.identity.type == kind:
                positions.append(active)  # 当前活动同型时，按当前节点取配置
            for position in positions:
                config, course = await self.activity_config(
                    work.scope_id,
                    adoption,
                    kind,
                    position.identity.settings_id if position else None,
                )
                if config is not None and not config.gaps:
                    # 配置完整无缺口，才打包教学上下文。
                    chosen = await self._prepare_lesson(
                        run,
                        work,
                        adoption,
                        config,
                        course,
                        position,
                        [*message_refs, *source.materials],
                        [value.identity for value in [*memories, *preferences]],
                        [r.printed for r in readable if r.printed],
                    )
                    if chosen is not None:
                        contexts.append(chosen)
        if allow_reads and self.course_index:
            mastery: dict[str, JsonValue] | None = {
                "state": "reference_available"
                if any(item.reference.type == "mastery_snapshot" for item in readable)
                else "unknown",
            }
        else:
            mastery = (
                await self.read_mastery(work.scope_id, adoption, mastery_ref)
                if self.read_mastery
                else None  # 无掌握度读取器则不附掌握度
            )
        return (
            canonical_json(
                {
                    "lifecycle": lifecycle,
                    "mode": "post_detection_help" if post_close else "conversation",
                    "question": fixed_question.model_dump(mode="json")
                    if fixed_question
                    else requested_question,
                    "quoted_material": quoted,
                    **({"question_images": images} if images else {}),
                    **({"related_topics": hints} if hints else {}),
                    "memory": [value.content for value in memories],
                    "space_memory": [value.content for value in preferences],
                    "activity": current.current_activity.model_dump(mode="json")
                    if current.current_activity
                    else None,  # 无叶活动时活动字段留空
                    "pending_practice": pending[1].model_dump(mode="json") if pending else None,
                    "recent": list(reversed(history_text)),
                    "teaching_contexts": contexts,
                    "activity_guides": activity_guides,
                    "published_mastery": mastery,
                    **(
                        {"readable_materials": [item.model_dump(mode="json") for item in readable]}
                        if readable
                        else {}  # 无可读材料时省略该字段
                    ),
                }
            )
            + "\n本轮输入（JSON）\n"
            + canonical_json(raw)
        )

    @staticmethod
    async def _reads_enabled(db: AsyncConnection, work: Execution) -> bool:
        config = await ai_store.configuration(db, work.execution_id)
        return config.budget.max_tool_attempts > 0 and any(
            ref in binding.tool_refs
            for binding in config.purpose_bindings.values()
            for ref in TOOL_REFS.values()
        )

    async def _prepare_lesson(
        self,
        run: RunInput,
        work: Execution,
        adoption: UUID,
        config: ConfigView,
        course: CourseSnapshot,
        activity: history.ActivityState | None,
        messages: list[Ref],
        memory_refs: list[Ref],
        printed: list[str],
    ) -> dict[str, JsonValue] | None:
        definition = config.definition
        kind = definition.activity_type
        if kind != "explanation" and kind != "question_answer":
            # 教学上下文只接受讲解/问答两类活动。
            raise ValueError("Expected a teaching activity configuration")
        node = (
            next(
                item
                for item in definition.blueprint.nodes
                if item.node_id == activity.position.node_id
            )
            if activity
            else entry_node(definition.blueprint)
        )
        if node is None:
            # 蓝图找不到入口/当前节点，无法打包上下文。
            return None
        binding = effective_binding(definition, node.node_id)
        rules = [item for item in definition.rules if UUID(item.ref.id) in binding.rule_ids]
        strategies = [
            item for item in definition.strategies if UUID(item.ref.id) in binding.strategy_ids
        ]
        transitions = [
            edge
            for edge in definition.blueprint.transitions
            if edge.source_node_id == node.node_id and edge.when in {"on_input", "after_reply"}
        ]
        position = "current" if activity else "entry"
        bundle_id = uuid5(NAMESPACE_URL, f"{work.execution_id}:{kind}:{position}")
        current_ref = (
            ref("activity", activity.identity.activity_id, activity.position.revision)
            if activity
            else None
        )
        source_refs = [
            work.input_ref,
            config.config_ref,
            Ref(owner="product", type="space_adoption", id=str(adoption)),
            *messages,
            *(rule.ref for rule in rules),
            *(strategy.ref for strategy in strategies),
        ]
        materials: list[dict[str, JsonValue]] = [
            {"ref": value.model_dump(mode="json")} for value in source_refs
        ]
        for page in dict.fromkeys(printed):
            materials.append({"printed": page})
        row = facts.ContextFact(
            bundle_id=bundle_id,
            scope_id=work.scope_id,
            run_ref=work.execution_id,
            source_ref=work.input_ref,
            purpose=kind,
            activity_revision_ref=current_ref,
            adoption_ref=adoption,
            config_ref=UUID(config.config_ref.id)
            if config.config_ref.type == "activity_config"
            else None,
            guide_ref=UUID(config.config_ref.id)
            if config.config_ref.type == "activity_guide"
            else None,
            materials=materials,
            memory_refs=memory_refs,
            publication_refs=[],
            omissions=[],
            created_at=datetime.now(UTC),
        )
        async with self.engine.begin() as db:
            await store.active(db, self.registry, run, "step")
            existing = await db.scalar(
                text("SELECT bundle_id FROM interaction.context_bundles WHERE bundle_id=:id"),
                {"id": bundle_id},
            )
            if existing is None:
                # 同批上下文尚未落库，登记新的上下文包事件。
                authorization = await store.authorization(db, work.execution_id)
                request_id = await db.scalar(
                    text("SELECT request_id FROM interaction.inputs WHERE input_id=:id"),
                    {"id": UUID(work.input_ref.id)},
                )
                if not isinstance(request_id, str):
                    raise RuntimeError("Context must reference an accepted input")
                owner = ref("context_bundle", bundle_id)
                await self.conversation.append(
                    db,
                    work.scope_id,
                    UUID(authorization.initiator_ref.id),
                    UUID(work.acceptance_key),
                    [
                        draft(
                            work.scope_id,
                            facts.CONTEXT_PREPARED,
                            owner,
                            facts.ContextPrepared(
                                subject_ref=owner,
                                records=[facts.record(facts.CONTEXT, bundle_id, row)],
                            ),
                            request_id,
                        )
                    ],
                )
        return {
            "context_ref": str(bundle_id),
            "activity_type": kind,
            "position": position,
            "node": node.model_dump(mode="json"),
            "rules": [item.model_dump(mode="json") for item in rules],
            "strategies": [item.model_dump(mode="json") for item in strategies],
            "transitions": [item.model_dump(mode="json") for item in transitions],
            "course": {
                "textbook": course.textbook_title,
                "target": course.target_title,
                "chapters": [
                    {"number": n, "title": c.title} for n, c in enumerate(course.chapters, 1)
                ],
                "items": [
                    # 目标与章节任务的排列顺序不同，按同版引用选择，避免凭序号猜测。
                    {
                        "title": item.title,
                        "number": number,
                        "aspects": [a.aspect_ref.aspect_code for a in item.aspects],
                        "task_conditions": item.task_conditions.description,
                        "task": item.task_ref.model_dump(mode="json") if item.task_ref else None,
                    }
                    for number, item in enumerate(course.items, 1)
                ],
                "question_tasks": [
                    task.model_dump(mode="json") for task in teaching_options(course)
                ],
            },
        }
