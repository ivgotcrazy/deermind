"""检测题单使用固定目标和章节方法来源，准备阶段不出题。"""

from collections.abc import Mapping
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from typing import Literal
from uuid import UUID, uuid5

from deermind.abstractions.encoding import canonical_json
from deermind.abstractions.events import (
    EventDraft,
    EventPayload,
    EventRegistration,
    FactModel,
    FactRecord,
    InlineContent,
    Ref,
    StoredEvent,
)
from deermind.abstractions.executions import Execution, RunInput
from deermind.abstractions.question import QuestionType
from deermind.abstractions.task_supply import COMPLETED, SuppliedTask, TaskSupplyRequested
from deermind.abstractions.waits import Condition, WaitCall
from deermind.foundation.system.projections.receipts import application
from deermind.foundation.system.waits.service import Waits
from deermind.product.public.courses import CourseSnapshot
from deermind.spaces.domain.public import SolutionRef, TaskRef
from deermind.spaces.evaluation.public import STANDARD_ASPECTS, ClaimRef
from deermind.spaces.interaction.supply_wait import PROBE
from pydantic import Field, JsonValue
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncConnection

PREPARED = "DetectionPlanPrepared"
PLAN = "interaction.detection_plans"
REVISION = "interaction.plan_revisions"
PROGRESS = "interaction.plan_progress"


class DetectionScope(FactModel):
    """序号只引用当前采用快照，未匹配时不得扩大到整门课。"""

    question_type: QuestionType | None = None
    question_limit: int | None = Field(default=None, gt=0)
    transfer_role: Literal["A", "B", "C"] | None = None
    whole: bool = False
    chapters: list[int] = Field(default_factory=list[int])
    tasks: list[int] = Field(default_factory=list[int])
    aspects: list[Literal["independent", "understanding", "transfer"]] = Field(
        default_factory=lambda: []
    )

    def select(
        self, goals: list[UUID], chapter_goals: list[list[UUID]], keys: list[str]
    ) -> list[str]:
        if self.transfer_role and self.aspects != ["transfer"]:
            return []
        if not (self.whole or self.tasks or self.chapters):
            return []
        if any(not 1 <= n <= len(goals) for n in self.tasks) or any(
            not 1 <= n <= len(chapter_goals) for n in self.chapters
        ):
            return []
        allowed = set(goals)
        if self.tasks:
            allowed.intersection_update(goals[n - 1] for n in self.tasks)
        if self.chapters:
            allowed.intersection_update(
                item for n in self.chapters for item in chapter_goals[n - 1]
            )
        prefixes = {str(v) for v in allowed}
        return [
            k
            for k in keys
            if k.partition(":")[0] in prefixes
            and (not self.aspects or k.partition(":")[2] in self.aspects)
        ]


def scoped_requirements(
    course: CourseSnapshot, required: "PlanRequirements", scope: DetectionScope
) -> "PlanRequirements":
    goals = [g.item_id for g in course.items]
    chapters = [
        [g.item_id for g in course.items if c.chapter_id in g.chapter_refs] for c in course.chapters
    ]
    keys = set(scope.select(goals, chapters, [i.key for i in required.items]))
    seen: set[tuple[UUID, int, tuple[str, ...]]] = set()
    selected: list[PlanRequirement] = []
    for item in required.items:
        key = (item.task_ref.object_id, item.task_ref.version, tuple(item.aspects))
        if item.key in keys and key not in seen:
            if scope.question_type:
                item = item.model_copy(update={"question_type": scope.question_type})
            selected.append(item)
            seen.add(key)
    return PlanRequirements(
        selected, required.gaps if selected else ["请在学习目标里选一个要检测的章节或内容。"]
    )


def allocate(
    required: "PlanRequirements",
    request: str,
    limit: int | None,
    transfer: str | None,
    active: set[tuple[UUID, int, str]],
    met: set[tuple[str, int, str]],
) -> "PlanRequirements":
    """固定请求打散平级项，每轮同任务最多占一个名额。"""
    groups: dict[tuple[UUID, int], dict[str, PlanRequirement]] = {}
    gaps = list(required.gaps)
    for item in sorted(required.items, key=lambda it: it.key):
        task = (item.task_ref.object_id, item.task_ref.version)
        aspect = item.aspects[0]
        if aspect != "understanding" and (
            (*task, "independent") not in active
            or (
                aspect == "transfer"
                and not any(
                    (*task, r) in active for r in ([transfer] if transfer else ["A", "B", "C"])
                )
            )
        ):
            if not limit or len(required.items) <= limit:
                gaps.append(item.gap("缺少可用基准题。", show_task=True))
            continue
        groups.setdefault(task, {}).setdefault(aspect, item)

    def priority(item: PlanRequirement) -> bool:
        return any(
            (ref.id, ref.revision or 0, item.aspects[0]) in met for ref in item.claim_aspects
        )

    rounds: list[tuple[int, bool, UUID, PlanRequirement]] = []
    for (identity, version), items in groups.items():
        salt = uuid5(identity, f"{request}/{version}")
        for index, item in enumerate(
            sorted(items.values(), key=lambda v: (priority(v), uuid5(salt, v.aspects[0])))
        ):
            rounds.append((index, priority(item), salt, item))
    chosen = [row[-1] for row in sorted(rounds, key=lambda row: row[:3])][:limit]
    if limit and len(chosen) < limit:
        gaps.append(f"本次可安排 {len(chosen)} 题，少于要求的 {limit} 题。")
    return PlanRequirements(chosen, gaps)


class PlanRef(FactModel):
    plan_id: UUID
    revision: int


# 要求固定任务版本与可供题的方法来源，供题批次返回后还会复核。
class PlanRequirement(FactModel):
    question_type: QuestionType | None = None
    key: str
    task_ref: TaskRef
    task_title: str | None = None
    methods: list[SolutionRef]
    sources: list[Ref]
    assessment_constraints: str | None
    aspects: list[str]
    course_id: UUID | None = None
    claim_aspects: list[Ref] = Field(default_factory=list[Ref])

    def gap(self, reason: str, *, show_task: bool) -> str:
        aspects = "、".join(
            STANDARD_ASPECTS[code] for code in self.aspects if code in STANDARD_ASPECTS
        )
        task = self.task_title if show_task or not aspects else None
        return " · ".join(label for label in (task, aspects, "缺题") if label) + "。" + reason


class PlanItem(FactModel):
    item_id: str
    title: str
    requirement: PlanRequirement
    supplied: SuppliedTask


class PlanWait(FactModel):
    requirement: PlanRequirement
    trigger: UUID
    waiting: WaitCall


class PlanIdentity(FactModel):
    plan_id: UUID
    activity_id: UUID
    source_input_ref: UUID
    scope_id: UUID
    created_at: datetime


# 固定题单内容按修订保存，开轮和续做的动态位置另由进度记录维护。
class PlanRevision(FactModel):
    plan_id: UUID
    revision: int
    adoption_ref: UUID
    source_revision: int
    purpose: str
    items: list[PlanItem]
    coverage: dict[str, JsonValue]
    gaps: list[str]
    feedback_policy: dict[str, JsonValue]
    created_at: datetime


class PlanProgress(FactModel):
    plan_id: UUID
    plan_revision: int
    detection_id: UUID | None = None
    confirmed_by_input: UUID | None
    status: Literal["prepared", "confirmed", "finished", "cancelled", "superseded"]
    cancelled_items: list[dict[str, JsonValue]]
    system_unmeasured_items: list[str] = Field(default_factory=list[str])
    current_round_ref: UUID | None


class PlanPrepared(EventPayload):
    plan_ref: PlanRef
    activity_ref: Ref
    coverage_ref: Ref
    source_input_ref: Ref


def prepared_plan(
    work: Execution,
    activity_ref: Ref,
    adoption: UUID,
    items: list[PlanItem],
    gaps: list[str],
) -> tuple[Ref, PlanPrepared]:
    """学生确认前的持久记录不带作答、评分和当前轮。"""
    plan_id = uuid5(work.execution_id, "detection-plan")
    owner = Ref(owner="interaction", type="detection_plan", id=str(plan_id), revision=1)
    now = datetime.now(UTC)
    identity = PlanIdentity(
        plan_id=plan_id,
        activity_id=UUID(activity_ref.id),
        source_input_ref=UUID(work.input_ref.id),
        scope_id=work.scope_id,
        created_at=now,
    )
    revision = PlanRevision(
        plan_id=plan_id,
        revision=1,
        adoption_ref=adoption,
        purpose="learning_target_check",
        source_revision=activity_ref.revision or 1,
        items=items,
        coverage={"planned_method_checks": len(items)},
        gaps=gaps,
        feedback_policy={"individual_rounds": True, "show_reference_after_round": False},
        created_at=now,
    )
    progress = PlanProgress(
        plan_id=plan_id,
        plan_revision=1,
        status="prepared",
        confirmed_by_input=None,
        cancelled_items=[],
        current_round_ref=None,
    )
    records = [
        FactRecord(
            record_type=table,
            record_id=f"{plan_id}:{number}",
            schema_version=1,
            content=InlineContent(storage="inline", value=value.model_dump(mode="json")),
        )
        for number, (table, value) in enumerate(
            ((PLAN, identity), (REVISION, revision), (PROGRESS, progress))
        )
    ]
    return owner, PlanPrepared(
        plan_ref=PlanRef(plan_id=plan_id, revision=1),
        activity_ref=activity_ref,
        source_input_ref=work.input_ref,
        coverage_ref=owner.model_copy(update={"path": "/coverage"}),
        records=records,
    )


def validate(draft: EventDraft, payload: EventPayload) -> None:
    """核对题单准备事实的身份、固定修订和初始进度三条记录。"""
    # 题单准备事件须为身份、内容、进度三记录固定顺序。
    if not isinstance(payload, PlanPrepared) or [row.record_type for row in payload.records] != [
        PLAN,
        REVISION,
        PROGRESS,
    ]:
        raise ValueError("A prepared plan requires its identity, content and progress")
    identity = str(payload.plan_ref.plan_id)
    for row in payload.records:
        # 各记录须为内联内容且共用同一题单标识。
        if not isinstance(row.content, InlineContent) or row.content.value["plan_id"] != identity:
            raise ValueError("Plan records do not share an identity")
    progress = payload.records[2].content
    assert isinstance(progress, InlineContent)
    # 所有者须匹配；准备阶段状态为 prepared 且不得悬挂当前轮次。
    if (
        draft.owner_ref.id != identity
        or progress.value["status"] != "prepared"
        or progress.value["current_round_ref"] is not None
    ):
        raise ValueError("A prepared plan cannot open a round")


REGISTRATION = EventRegistration(
    PREPARED,
    1,
    "interaction",
    "learning_space",
    PlanPrepared,
    validate,
    {(PLAN, 1): PlanIdentity, (REVISION, 1): PlanRevision, (PROGRESS, 1): PlanProgress},
)


async def project(db: AsyncConnection, event: StoredEvent) -> None:
    """根据事件登记题单、内容修订与进度，已应用的事件可重放。"""
    async with application(db, "interaction.detection_plans", 1, event.draft.event_id) as apply:
        # 事件已投影过，重复应用直接返回。
        if not apply:
            return
        await db.execute(
            text(
                "UPDATE interaction.plan_progress s SET status='superseded' "
                "FROM interaction.detection_plans h WHERE s.plan_id=h.plan_id "
                "AND h.scope_id=:scope AND s.status='prepared'"
            ),
            {"scope": event.draft.scope_id},
        )
        for row in event.payload.records:
            # 表类型须属于三类题单记录，且正文为已解码内联内容。
            if row.record_type not in {PLAN, REVISION, PROGRESS} or not isinstance(
                row.content, InlineContent
            ):
                raise ValueError("Unknown plan record")
            table = row.record_type
            await db.execute(
                text(
                    f"INSERT INTO {table} SELECT * FROM "
                    f"jsonb_populate_record(NULL::{table},CAST(:body AS jsonb))"
                ),
                {
                    "body": canonical_json(
                        {**row.content.value, "source_event_id": str(event.draft.event_id)}
                    )
                },
            )


@dataclass(frozen=True)
class PlanRequirements:
    """按目标和方法整理可供题的要求，并保留缺少合法来源的部分。"""

    items: list[PlanRequirement]
    gaps: list[str]


def requirements(
    course: CourseSnapshot, claim_tasks: Mapping[ClaimRef, TaskRef]
) -> PlanRequirements:
    """按固定 Task 及 Claim 方面组题。方法型历史目标沿用原拆分规则。"""
    items: list[PlanRequirement] = []
    gaps: list[str] = []
    for goal in course.items:
        task = claim_tasks.get(goal.claim_ref)
        if task is None:
            # 目标缺少对应任务定义，记入缺口。
            gaps.append(goal.title + "缺少可用的任务定义。")
            continue
        if goal.task_ref is not None and goal.aspects:
            sources = [
                adopted.association_ref
                for chapter in course.chapters
                if chapter.chapter_id in goal.chapter_refs
                for adopted in chapter.associations
                if adopted.active and adopted.task_ref == task
            ]
            if not sources or not course.course_id or goal.task_ref != task:
                gaps.append(goal.title + "缺少本课程的任务采用依据。")
                continue
            # 每一题只面向一个 Claim 方面；保持复测沿用需要复测的原方面。
            available = {aspect.aspect_ref.aspect_code for aspect in goal.aspects}
            for code in ("independent", "understanding", "transfer"):
                if code not in available:
                    continue
                items.append(
                    PlanRequirement(
                        key=f"{goal.item_id}:{code}",
                        task_ref=task,
                        task_title=goal.title,
                        methods=[],
                        sources=sources,
                        assessment_constraints=goal.task_conditions.description or None,
                        aspects=[code],
                        course_id=course.course_id,
                        claim_aspects=[
                            Ref(
                                owner="evaluation",
                                type="claim",
                                id=str(goal.claim_ref.claim_id),
                                revision=goal.claim_ref.revision,
                                path=code,
                            )
                        ],
                    )
                )
            continue
        eligible: list[tuple[SolutionRef, list[Ref], list[str]]] = []
        for condition in goal.methods:
            chapters = set(goal.chapter_refs).intersection(condition.chapter_refs)
            sources = [
                adopted.association_ref
                for chapter in course.chapters
                if chapter.chapter_id in chapters
                for adopted in chapter.associations
                if adopted.active
                and adopted.task_ref == task
                and condition.method_ref in adopted.method_refs
            ]
            if not sources:
                # 该方法在当前章节下没有有效采用来源，记入缺口。
                gaps.append(goal.title + "有方法缺少采用来源。")
                continue
            aspects = sorted({value.aspect_ref.aspect_code for value in condition.aspects})
            eligible.append((condition.method_ref, sources, aspects))
        # 任选其一模式：存在可用方法时合并为单条要求。
        if goal.method_mode == "any_one" and eligible:
            items.append(
                PlanRequirement(
                    key=str(goal.item_id),
                    task_ref=task,
                    task_title=goal.title,
                    methods=[item[0] for item in eligible],
                    sources=list(
                        dict.fromkeys(source for _, sources, _ in eligible for source in sources)
                    ),
                    assessment_constraints=goal.task_conditions.description or None,
                    aspects=sorted({aspect for _, _, aspects in eligible for aspect in aspects}),
                )
            )
        else:
            # 必选全部模式：每个可用方法各自拆成一条要求。
            for method, sources, aspects in eligible:
                items.append(
                    PlanRequirement(
                        key=f"{goal.item_id}:{method.object_id}:{method.version}",
                        task_ref=task,
                        task_title=goal.title,
                        methods=[method],
                        sources=sources,
                        assessment_constraints=goal.task_conditions.description or None,
                        aspects=aspects,
                    )
                )
    return PlanRequirements(items, gaps)


def supply_request(
    work: Execution,
    activity_ref: Ref,
    domain: UUID,
    item: PlanRequirement,
    exposure: list[Ref],
    exposed: list[Ref],
) -> tuple[UUID, TaskSupplyRequested]:
    """为执行中的单条题单要求派生稳定供题触发号，并固定允许的方法来源。"""
    trigger = uuid5(work.execution_id, "detection-supply:" + item.key)
    owner = Ref(owner="interaction", type="supply_request", id=str(trigger))
    payload = TaskSupplyRequested(
        request_ref=owner,
        supply_input_ref=work.input_ref,
        parent_execution=work.execution_id,
        domain_id=domain,
        course_id=item.course_id,
        claim_aspects=item.claim_aspects,
        activity_ref=activity_ref,
        purpose="assessment",
        question_type=item.question_type,
        task_ref=Ref(
            owner="domain",
            type="task",
            id=str(item.task_ref.object_id),
            version=item.task_ref.version,
        ),
        allowed_method_refs=[
            Ref(owner="domain", type="solution", id=str(method.object_id), version=method.version)
            for method in item.methods
        ],
        assessment_constraints_ref=owner,
        assessment_constraints=item.assessment_constraints,
        method_source_refs=item.sources,
        exposure_refs=exposure,
        exposed_instances=exposed,
        count=1,
        records=[],
    )
    return trigger, payload


async def register_requirement(
    db: AsyncConnection,
    waits: Waits,
    run: RunInput,
    scope: UUID,
    trigger: UUID,
    requested: TaskSupplyRequested,
    requirement: PlanRequirement,
    now: datetime,
) -> PlanWait:
    """按该条要求的触发键登记等待，供后续回收同一次供题结果。"""
    wait = await waits.register(
        db,
        run,
        step_key="detection_supply:" + requirement.key,
        owner=requested.request_ref,
        condition=Condition(
            event_types=[COMPLETED],
            scope_kind="learning_space",
            scope_id=scope,
            equals={"producer": "domain", "correlation_id": str(trigger)},
        ),
        probe_ref=PROBE,
        deadline=min(now + timedelta(seconds=180), run.deadline_at - timedelta(seconds=20)),
        reserve_seconds=20,
    )
    return PlanWait(
        requirement=requirement, trigger=trigger, waiting=WaitCall(run=run, wait_id=wait.wait_id)
    )
