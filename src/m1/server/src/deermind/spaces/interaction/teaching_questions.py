"""从本次采用中固定例题或练习的 Task 与方法范围。"""

from collections.abc import Awaitable, Callable
from dataclasses import replace
from datetime import timedelta
from typing import TYPE_CHECKING, Literal
from uuid import NAMESPACE_URL, UUID, uuid5

from deermind.abstractions.encoding import canonical_json
from deermind.abstractions.events import EventDraft, FactModel, Ref
from deermind.abstractions.executions import Execution, RunInput
from deermind.abstractions.task_supply import (
    COMPLETED,
    REQUESTED,
    NotebookTarget,
    PracticeStep,
    TaskSupplyRequested,
)
from deermind.abstractions.waits import Condition, Wait, WaitCall
from deermind.foundation.system.executions import store
from deermind.foundation.system.executions.contracts import Registry
from deermind.foundation.system.waits.service import Waits
from deermind.product.public.courses import CourseSnapshot
from deermind.spaces.domain.public import TaskRef
from deermind.spaces.interaction import conversation_facts as facts
from deermind.spaces.interaction import history, task_facts
from deermind.spaces.interaction.blueprints import entry_node
from deermind.spaces.interaction.conversation import Conversation, draft, ref
from deermind.spaces.interaction.notebook import Notebook
from deermind.spaces.interaction.practice_requests import (
    PracticeRequest,
    explicit_requests,
    next_request,
    notebook_type,
    revise,
)
from deermind.spaces.interaction.public import (
    AbilityReference,
    ActivityView,
    QuestionPart,
    StudentInput,
)
from deermind.spaces.interaction.supply_wait import PROBE
from deermind.spaces.interaction.uploads import exposures
from pydantic import Field, JsonValue
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncConnection

if TYPE_CHECKING:
    from deermind.spaces.interaction.student_context import ActivityConfig


# 候选提出题目用途及任务，供题范围还须与本空间的选课依据核对。
class TeachingQuestion(FactModel):
    practice_step: PracticeStep | None = Field(default=None, exclude_if=lambda v: v is None)
    requests: list[PracticeRequest] = Field(default_factory=list[PracticeRequest])
    redo: bool = False
    format_request: str | None = Field(default=None, max_length=120, exclude_if=lambda v: not v)
    part_count: int | None = Field(default=None, gt=0, exclude_if=lambda v: v is None)
    purpose: Literal["example", "practice"]
    task: TaskRef | None


# 将供题返回的固定题目和方法绑定到展示片段，供正式呈现事件引用。
class TeachingCard(FactModel):
    part: QuestionPart
    instance_ref: Ref
    method_refs: list[Ref]
    supply_event_id: UUID
    practice_request: Ref | None = None
    assessment_conditions: dict[str, JsonValue] = Field(default_factory=dict[str, JsonValue])


def teaching_options(course: CourseSnapshot) -> list[TaskRef]:
    """同一固定 Task 跨章采用时仍只给出一个供题选项。"""
    options: dict[tuple[UUID, int], TaskRef] = {}
    for chapter in course.chapters:
        for link in chapter.associations:
            if link.active and (link.method_refs or course.course_id):
                options[(link.task_ref.object_id, link.task_ref.version)] = link.task_ref
    return list(options.values())


def teaching_sources(course: CourseSnapshot, task: TaskRef) -> tuple[list[Ref], list[Ref]]:
    """汇总课程实际采用的方法，同时保留每个相关章节的关联来源。"""
    methods: dict[tuple[UUID, int], Ref] = {}
    sources: list[Ref] = []
    for chapter in course.chapters:
        for link in chapter.associations:
            if not link.active or link.task_ref != task:
                continue
            sources.append(link.association_ref)
            for method in link.method_refs:
                methods[(method.object_id, method.version)] = Ref(
                    owner="domain",
                    type="solution",
                    id=str(method.object_id),
                    version=method.version,
                )
    return list(methods.values()), sources


def question_trigger(identity: UUID) -> UUID:
    """用当前执行身份派生教学供题触发号，重试可找到同一批次。"""
    return uuid5(identity, "teaching-supply")


async def wait_for_question(
    db: AsyncConnection,
    conversation: Conversation,
    waits: Waits,
    run: RunInput,
    work: Execution,
    activity_ref: Ref | None,
    course: CourseSnapshot,
    question: TeachingQuestion,
    domain_for: Callable[[AsyncConnection, UUID], Awaitable[UUID]],
    principal: UUID,
    request_id: str,
) -> Wait | None:
    """按采用快照中的任务与方法登记供题及其等待，时间不足时放弃。"""
    saved_input = await db.scalar(
        text("SELECT input FROM interaction.inputs WHERE input_id=:id AND scope_id=:scope"),
        {"id": UUID(work.input_ref.id), "scope": work.scope_id},
    )
    original = (
        StudentInput.model_validate_json(canonical_json(saved_input))
        if saved_input and (saved_input.get("reference") or saved_input.get("mistake"))
        else None
    )
    selection = original.selected_mistake if original else None
    if (
        original
        and isinstance(original.reference, AbilityReference)
        and original.intent == "practice"
    ):
        question = question.model_copy(
            update={"task": original.reference.task_ref, "purpose": "practice", "redo": False}
        )
    target = None
    preferred_type = None
    instruction = None
    if selection and original and (original.intent in ("redo", "practice") or original.mistake):
        action = selection
        intent = original.intent or getattr(action, "action", None)
        if not course.course_id or intent == "explain":
            return None
        item = await Notebook(conversation).selected(
            db, work.scope_id, course.course_id, action.entry_id, action.revision
        )
        target = NotebookTarget(
            entry_id=action.entry_id,
            revision=action.revision,
            item_id=item.item_id,
            version=item.version,
            strict_key=item.strict_key,
            action="redo" if intent == "redo" else "similar",
        )
        if target.action == "similar":
            instruction = str(saved_input.get("text") or "")
            preferred_type = notebook_type(instruction)
        step = question.practice_step
        if step and (
            not instruction
            or step.quote not in instruction
            or not any(step.source in q.prompt for q in item.card.questions)
        ):
            return None
        question = TeachingQuestion(
            practice_step=step,
            part_count=question.part_count,
            purpose="practice",
            task=None,
            format_request="重做指定原题"
            if target.action == "redo"
            else (question.format_request or "照指定原题另练一道同构题"),
        )
    methods, sources = teaching_sources(course, question.task) if question.task else ([], [])
    course_id = course.course_id if not methods else None
    if not (course_id or methods) or (
        not sources if question.task else not (question.format_request or "").strip()
    ):
        return None
    now = await db.scalar(text("SELECT clock_timestamp()"))
    deadline = min(now + timedelta(seconds=180), run.deadline_at - timedelta(seconds=20))
    if deadline <= now:
        # 剩余时间已不足以预留等待，不发起。
        return None
    scope = work.scope_id
    identity = question_trigger(work.execution_id)
    owner = ref("supply_request", identity)
    recorded = await db.scalar(
        text("SELECT 1 FROM runtime.events WHERE event_id=:id"), {"id": identity}
    )
    if recorded is None:
        # 供题请求事件尚未落库，先追加事件再登记等待。
        history = (
            await db.execute(
                text(
                    "SELECT instance_ref,source_event_id FROM interaction.task_uses "
                    "WHERE scope_id=:scope AND instance_ref IS NOT NULL ORDER BY prepared_at"
                ),
                {"scope": scope},
            )
        ).all()
        activity = UUID(activity_ref.id) if activity_ref else None
        pending = None
        repeat = None
        if question.redo:
            # 明确重做只取上次已提交的固定题，不允许同类题替换。
            last = await db.scalar(
                text("""
                SELECT t.instance_ref FROM interaction.task_uses t
                JOIN interaction.submissions s ON s.task_use_ref=t.task_use_id
                WHERE t.scope_id=:scope AND t.instance_ref IS NOT NULL
                ORDER BY s.accepted_at DESC LIMIT 1
            """),
                {"scope": scope},
            )
            if not last:
                return None
            repeat = Ref.model_validate(last)
        elif question.purpose == "practice" and not target:
            requests = question.requests
            if not requests:
                message = await db.scalar(
                    text("SELECT input->>'text' FROM interaction.inputs WHERE input_id=:id"),
                    {"id": UUID(work.input_ref.id)},
                )
                requests = explicit_requests(message or "")
            if requests:
                await revise(db, scope, activity, UUID(work.input_ref.id), requests)
            pending = await next_request(db, scope, activity)
        # 教学用题只限定主题与练习动作，Task 不产生评价目标。
        requested = TaskSupplyRequested(
            request_ref=owner,
            supply_input_ref=work.input_ref,
            parent_execution=work.execution_id,
            domain_id=await domain_for(db, scope),
            course_id=course_id,
            claim_aspects=[],
            activity_ref=activity_ref,
            purpose=question.purpose,
            task_ref=Ref(
                owner="domain",
                type="task",
                id=str(question.task.object_id),
                version=question.task.version,
            )
            if question.task
            else None,
            allowed_method_refs=methods,
            assessment_constraints_ref=owner,
            assessment_constraints=instruction or f"本次练习题型：{question.format_request}"
            if question.format_request
            else None,
            method_source_refs=sources,
            exposure_refs=[
                Ref(owner="interaction", type="task_use_event", id=str(item.source_event_id))
                for item in history
            ],
            exposed_instances=list(
                dict.fromkeys(Ref.model_validate(item.instance_ref) for item in history)
            )
            + await exposures(db, scope),
            question_type=pending[1].question_type if pending else preferred_type,
            practice_request=pending[0] if pending else None,
            repeat_ref=repeat,
            notebook=target,
            practice_step=question.practice_step if target else None,
            part_count=question.part_count,
            count=1,
            records=[],
        )
        trigger = replace(draft(scope, REQUESTED, owner, requested, request_id), event_id=identity)
        await conversation.append(db, scope, principal, UUID(work.acceptance_key), [trigger])
    return await waits.register(
        db,
        run,
        step_key="teaching_supply",
        owner=owner,
        condition=Condition(
            event_types=[COMPLETED],
            scope_kind="learning_space",
            scope_id=scope,
            equals={"producer": "domain", "correlation_id": str(identity)},
        ),
        probe_ref=PROBE,
        deadline=deadline,
        reserve_seconds=20,
    )


def presented_card(
    scope: UUID,
    card: TeachingCard,
    leaf: ActivityView,
    saved_activity: history.ActivityState,
    message: facts.MessageFact,
    request_id: str,
) -> EventDraft:
    """将题卡、固定题目和实际呈现消息绑定为本次题目使用事实。"""
    activity = leaf.activity_ref.activity_id
    adoption = saved_activity.identity.adoption_ref
    use = task_facts.TaskUseFact(
        task_use_id=UUID(card.part.task_use_ref.id),
        scope_id=scope,
        activity_id=activity,
        round_id=None,
        plan_item_ref=None,
        instance_ref=card.instance_ref,
        statement=card.part.statement.model_dump(mode="json"),
        adoption_ref=adoption,
        purpose=card.part.purpose,
        method_conditions={
            **({"question_card": card.part.card.model_dump(mode="json")} if card.part.card else {}),
            "method_refs": [item.model_dump(mode="json") for item in card.method_refs],
            **card.assessment_conditions,
            **(
                {"practice_request": card.practice_request.model_dump(mode="json")}
                if card.practice_request
                else {}
            ),
        },
        prepared_at=message.committed_at,
        provided_message_ref=message.message_id,
    )
    return replace(
        draft(
            scope,
            task_facts.PRESENTED,
            card.part.task_use_ref,
            task_facts.TaskUseCreated(
                task_use_ref=card.part.task_use_ref,
                activity_ref=ref("activity", activity, leaf.activity_ref.revision),
                round_ref=None,
                plan_ref=None,
                adoption_ref=Ref(owner="product", type="space_adoption", id=str(adoption)),
                records=[facts.record(task_facts.TASK_USE, use.task_use_id, use)],
            ),
            request_id,
        ),
        causation_event_id=card.supply_event_id,
    )


async def request_question(
    conversation: Conversation,
    registry: Registry,
    activity_config: ActivityConfig,
    run: RunInput,
    question: TeachingQuestion,
    intent: Literal["explanation", "question_answer"],
    placement: str,
    waits: Waits,
    domain_for: Callable[[AsyncConnection, UUID], Awaitable[UUID]],
) -> WaitCall | None:
    """在持锁复核活动后发起例题或练习供题，等待使用原输入的触发身份。"""
    async with conversation.engine.connect() as db:
        work = await store.load(db, run.execution_id)
        active = (await history.current(db, work.scope_id)).current_activity
        first_turn = active is None or active.type == "free_chat"
        if first_turn:
            # 首轮先供题，题卡由同一次执行在创建正式活动后呈现。
            bundle = (
                await db.execute(
                    text(
                        "SELECT adoption_ref,guide_ref FROM interaction.context_bundles "
                        "WHERE bundle_id=:id AND scope_id=:scope AND guide_ref IS NOT NULL"
                    ),
                    {
                        "id": uuid5(NAMESPACE_URL, f"{run.execution_id}:{intent}:entry"),
                        "scope": work.scope_id,
                    },
                )
            ).one_or_none()
            if bundle is None:
                return None
            adoption, kind, settings = bundle.adoption_ref, intent, bundle.guide_ref
        elif (
            active and active.type in {"explanation", "question_answer"} and placement == "continue"
        ):
            state = await history.activity_at(db, work.scope_id, active.activity_ref.activity_id)
            adoption, kind, settings = (
                state.identity.adoption_ref,
                active.type,
                state.identity.settings_id,
            )
        else:
            return None
    config, course = await activity_config(work.scope_id, adoption, kind, settings)
    if config is None:
        return None
    blueprint = config.definition.blueprint
    node = (
        entry_node(blueprint)
        if first_turn
        else next(
            (node for node in blueprint.nodes if active and node.node_id == active.node_id), None
        )
    )
    if node is None or "reply" not in node.allowed_actions:
        return None
    async with conversation.engine.begin() as db:
        work = await store.active(db, registry, run, "step")
        leaf = (await history.current(db, work.scope_id)).current_activity
        # 事务内重新读叶活动，与初次判定不一致则中止，避免活动已切换。
        if (leaf.activity_ref if leaf else None) != (active.activity_ref if active else None):
            return None
        principal = UUID((await store.authorization(db, run.execution_id)).initiator_ref.id)
        request_id = await db.scalar(
            text("SELECT request_id FROM interaction.inputs WHERE input_id=:id"),
            {"id": UUID(work.input_ref.id)},
        )
        if not isinstance(request_id, str):
            # 供题须挂在原始输入上，缺失请求编号则报错。
            raise ValueError("Question supply requires its original input")
        saved = await wait_for_question(
            db,
            conversation,
            waits,
            run,
            work,
            ref("activity", leaf.activity_ref.activity_id, leaf.activity_ref.revision)
            if leaf and not first_turn
            else None,
            course,
            question,
            domain_for,
            principal,
            request_id,
        )
        # 等待已登记则返回等待调用，否则返回空。
        return WaitCall(run=run, wait_id=saved.wait_id) if saved else None
