"""核对并发布某一教材提炼版本下整套任务的评价定义。"""

from collections.abc import Mapping
from datetime import UTC, datetime
from uuid import UUID, uuid4, uuid5

from deermind.abstractions.encoding import canonical_json
from deermind.abstractions.events import (
    EventDraft,
    EventPayload,
    EventRegistration,
    FactModel,
    FactRecord,
    InlineContent,
    ProducerAccess,
    Ref,
    StoredEvent,
)
from deermind.foundation.system.events.attachments import FactAttachments
from deermind.foundation.system.events.store import EventStore, lock_scope_sequence
from deermind.foundation.system.projections.receipts import application
from deermind.foundation.system.public.errors import RequestError
from deermind.spaces.domain.public import (
    SolutionRef,
    TaskAssessmentRequirements,
    TaskDefinition,
    TaskRef,
    TransferRequirements,
    UnderstandingRequirements,
)
from deermind.spaces.evaluation import definition_facts as facts
from deermind.spaces.evaluation.public import (
    STANDARD_ASPECTS,
    AspectDefinition,
    AspectRule,
    AssessmentModel,
    ClaimDefinition,
    ClaimRef,
    EvidenceRule,
    ExecutionCriterion,
    MethodDefinition,
    PerformanceStandard,
    TaskStandard,
)
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncConnection


def item(kind: str, identifier: str, model: FactModel) -> FactRecord:
    """将标准快照编码为内联事件记录，使用传入的稳定记录编号。"""
    return FactRecord(
        record_id=identifier,
        record_type=kind,
        schema_version=1,
        content=InlineContent(storage="inline", value=model.model_dump(mode="json")),
    )


RECORD = "evaluation.assessment_model"
EVENT = "AssessmentModelSaved"


def validate(draft: EventDraft, payload: EventPayload) -> None:
    """核对整套评估标准记录与事件的模型、提炼版本引用一致。"""
    if len(payload.records) != 1:
        raise ValueError("Expected one assessment model snapshot")
    rec = payload.records[0]
    if (
        rec.record_type != RECORD
        or not isinstance(rec.content, InlineContent)
        or (rec.content.value.get("model_id"), rec.content.value.get("extraction_id"))
        != (rec.record_id, str(draft.scope_id))
    ):
        raise ValueError("Assessment snapshot does not belong to its source edition")


REGISTRATION = EventRegistration(
    EVENT, 1, "evaluation", "extraction", EventPayload, validate, {(RECORD, 1): AssessmentModel}
)


async def project(db: AsyncConnection, event: StoredEvent) -> None:
    """按事件收据更新评估标准的查询快照。"""
    rec = event.payload.records[0]
    assert isinstance(rec.content, InlineContent)
    async with application(db, "evaluation.assessment_models", 1, event.draft.event_id) as needed:
        if needed:
            await db.execute(
                text(
                    "INSERT INTO evaluation.assessment_model SELECT * FROM jsonb_populate_record("
                    "NULL::evaluation.assessment_model,CAST(:body AS jsonb)) ON "
                    "CONFLICT(model_id) DO UPDATE SET "
                    "revision=excluded.revision,status=excluded.status,claims=excluded.claims,source_event_id=excluded.source_event_id"
                ),
                {
                    "body": canonical_json(
                        {**rec.content.value, "source_event_id": str(event.draft.event_id)}
                    )
                },
            )


async def save_fact(
    db: AsyncConnection,
    events: EventStore,
    files: FactAttachments,
    actor: Ref,
    request: UUID,
    kind: str,
    scope_id: UUID,
    event_type: str,
    owner: Ref,
    payload: EventPayload,
) -> StoredEvent:
    """在调用方事务中准备并追加评价事件，以作用域序号防止并发错序。"""
    scope = (kind, scope_id)
    access = ProducerAccess("evaluation", actor, frozenset({scope}))
    draft = EventDraft(
        uuid4(), event_type, 1, *scope, owner, payload.model_dump(mode="json"), str(request)
    )
    prepared = await files.prepare(events, access, (draft,))
    seq = await lock_scope_sequence(db, *scope)
    (saved,) = await events.append(
        db, access, prepared, commit_id=uuid4(), correlation_id=request, expected_seq={scope: seq}
    )
    return saved


async def store_model(
    db: AsyncConnection,
    events: EventStore,
    files: FactAttachments,
    actor: Ref,
    request: UUID,
    model: AssessmentModel,
) -> UUID:
    """保存评估标准的事件及投影，返回用于追溯本次变更的事件编号。"""
    payload = EventPayload(records=[item(RECORD, str(model.model_id), model)])
    event = await save_fact(
        db,
        events,
        files,
        actor,
        request,
        "extraction",
        model.extraction_id,
        EVENT,
        Ref(
            owner="evaluation",
            type="assessment_model",
            id=str(model.model_id),
            revision=model.revision,
        ),
        payload,
    )
    await project(db, event)
    return event.draft.event_id


type TaskAssessmentBasis = list[SolutionRef] | TaskAssessmentRequirements | None


def task_standards(
    claims: list[TaskStandard], expected: Mapping[TaskRef, TaskAssessmentBasis]
) -> dict[UUID, TaskStandard]:
    """生成草稿与发布共享检查，防止模型擅自增删 Task 的评估方面。"""
    by_task = {entry.task_id: entry for entry in claims}
    if (
        len(by_task) != len(claims)
        or set(by_task) != {task.object_id for task in expected}
        or not expected
    ):
        raise RequestError(422, "incomplete", "每个教学任务都需要且只能有一项 Claim。")
    for task, basis in expected.items():
        if isinstance(basis, TaskAssessmentRequirements):
            standard = by_task[task.object_id]
            codes = [a.aspect for a in standard.performance.aspects] if standard.performance else []
            if (
                standard.methods
                or len(codes) != len(set(codes))
                or set(codes) != basis.assessed_aspects()
            ):
                raise RequestError(
                    422, "incomplete", f"《{standard.title}》的评价方面必须与任务定义一致。"
                )
    return by_task


def derive_model(extraction: UUID, tasks: Mapping[TaskRef, TaskDefinition]) -> AssessmentModel:
    """只根据本版任务派生，复用章节不会增加判据或评价方面。"""
    claims: list[TaskStandard] = []
    for ref, task in tasks.items():
        profile = task.assessment_requirements
        if (
            profile is None
            or not isinstance(profile.transfer, TransferRequirements)
            or isinstance(profile.understanding, str)
            or not task.capability_requirements
            or not task.responsibility
            or len({item.id for item in task.capability_requirements})
            != len(task.capability_requirements)
            or len({item.text.strip() for item in task.capability_requirements})
            != len(task.capability_requirements)
            or any(
                not item.id.startswith("R") or not item.id[1:].isdigit()
                for item in task.capability_requirements
            )
        ):
            raise RequestError(
                422, "incomplete", f"请核对《{task.name}》的完成要求、理解与迁移设置。"
            )
        description = task.responsibility.model_dump(mode="json")["blocks"][0]["payload"]["spans"][
            0
        ]["text"]
        rules = [EvidenceRule(aspect="independent", evidence="无实质帮助，独立满足全部完成要求。")]
        if profile.understanding:
            rules.append(EvidenceRule(aspect="understanding", evidence=profile.understanding.goal))
        if profile.transfer.enabled:
            rules.append(
                EvidenceRule(
                    aspect="transfer",
                    evidence=profile.transfer_text() or "在变化条件下满足全部完成要求",
                )
            )
        claims.append(
            TaskStandard(
                task_id=ref.object_id,
                title=task.name,
                description=description,
                performance=PerformanceStandard(
                    pass_description="；".join(item.text for item in task.capability_requirements),
                    fail_description="有一项必备要求明确未满足。",
                    unknown_description="没有明确未满足的要求，但证据不足以判定全部满足。",
                    aspects=rules,
                ),
            )
        )
    return AssessmentModel(
        model_id=uuid5(extraction, "assessment:1"),
        extraction_id=extraction,
        name="随领域模型发布的任务判据",
        number=1,
        revision=1,
        derivation_version=1,
        status="published",
        created_at=datetime.now(UTC),
        claims=claims,
    )


async def derive_and_publish(
    db: AsyncConnection,
    events: EventStore,
    files: FactAttachments,
    actor: Ref,
    request: UUID,
    domain: UUID,
    extraction: UUID,
    tasks: dict[TaskRef, TaskDefinition],
) -> None:
    """沿用领域发布的事务、操作者和请求。"""
    model = derive_model(extraction, tasks)
    expected = {ref: task.assessment_requirements for ref, task in tasks.items()}
    await store_model(db, events, files, actor, request, model)
    await publish_claims(db, events, files, model, actor, request, domain, expected, tasks)
    await require_members(
        db,
        extraction,
        model.model_id,
        set(
            ClaimRef(claim_id=uuid5(model.model_id, str(ref.object_id)), revision=1)
            for ref in tasks
        ),
    )


def definitions(
    model: AssessmentModel,
    domain: UUID,
    expected: Mapping[TaskRef, TaskAssessmentBasis],
    tasks: Mapping[TaskRef, TaskDefinition] | None = None,
) -> list[tuple[ClaimRef, ClaimDefinition]]:
    """按所选提炼版核对任务、方法和评价方面的覆盖，再生成固定版本的 Claim。"""
    by_task = task_standards(model.claims, expected)
    result: list[tuple[ClaimRef, ClaimDefinition]] = []
    for task, methods in expected.items():
        standard = by_task[task.object_id]
        claim_id = uuid5(model.model_id, str(task.object_id))
        criteria: list[ExecutionCriterion] = []
        method_defs: list[MethodDefinition] = []
        task_rules: list[AspectRule] = []
        # 新版任务整体评价，旧版仍按发布模型中的方法解释。
        if not isinstance(methods, list):
            if standard.performance is None or standard.methods:
                raise RequestError(422, "incomplete", f"《{standard.title}》需要整体表现判据。")
            entries: list[tuple[SolutionRef | None, PerformanceStandard]] = [
                (None, standard.performance)
            ]
        else:
            rules = {m.method_id: m for m in standard.methods}
            if (
                not methods
                or standard.performance is not None
                or len(rules) != len(standard.methods)
                or set(rules) != {m.object_id for m in methods}
            ):
                raise RequestError(422, "incomplete", f"《{standard.title}》的判据须覆盖全部方法。")
            entries = [(method, rules[method.object_id]) for method in methods]
        for method, rule in entries:
            codes = {a.aspect for a in rule.aspects}
            if (
                not codes
                or len(codes) != len(rule.aspects)
                or (method and codes != STANDARD_ASPECTS.keys())
            ):
                raise RequestError(422, "incomplete", f"《{standard.title}》的评价方面重复或缺失。")
            if model.derivation_version == 1:
                if tasks is None or not isinstance(methods, TaskAssessmentRequirements):
                    raise RequestError(422, "incomplete", "缺少派生判据所需的任务定义。")
                groups = {"completion": tasks[task].capability_requirements}
                if isinstance(methods.understanding, UnderstandingRequirements):
                    groups["understanding"] = methods.understanding.requirements
                for group, rows in groups.items():
                    for row in rows:
                        criteria.append(
                            ExecutionCriterion(
                                criterion_id=uuid5(claim_id, row.id),
                                title=("理解要求 " if group == "understanding" else "完成要求 ")
                                + row.id,
                                required_inputs=["本次完整题面、正式作答和帮助记录"],
                                judgement_basis=row.text,
                                pass_description=row.text,
                                fail_description="已要求并可作答，提交内容明确违反或遗漏本条要求。",
                                unknown_description="缺少判断本条所需的题面、作答或可读材料。",
                            )
                        )
                for a in rule.aspects:
                    active = groups[
                        "understanding" if a.aspect == "understanding" else "completion"
                    ]
                    task_rules.append(
                        AspectRule(
                            aspect_code=a.aspect,
                            criterion_ids=[uuid5(claim_id, r.id) for r in active],
                            judgement_basis=a.evidence,
                            evidence_requirements=[a.evidence],
                            condition_schema={"type": "object", "additionalProperties": False},
                            default_values={},
                        )
                    )
                continue
            cid = uuid5(claim_id, str(method.object_id) if method else "task")
            criteria.append(
                ExecutionCriterion(
                    criterion_id=cid,
                    title=standard.title,
                    required_inputs=["学生作答原文及实际帮助记录"],
                    judgement_basis=standard.description,
                    pass_description=rule.pass_description,
                    fail_description=rule.fail_description,
                    unknown_description=rule.unknown_description,
                )
            )
            aspect_rules: list[AspectRule] = []
            for a in rule.aspects:
                criterion_ids = [cid] if isinstance(methods, TaskAssessmentRequirements) else []
                if isinstance(methods, TaskAssessmentRequirements) and a.aspect == "understanding":
                    assert isinstance(methods.understanding, str)
                    understanding_id = uuid5(claim_id, "task:understanding")
                    criteria.append(
                        ExecutionCriterion(
                            criterion_id=understanding_id,
                            title="理解专问",
                            required_inputs=["理解专问的完整题面和学生正式提交的说明"],
                            judgement_basis=methods.understanding,
                            pass_description=a.evidence,
                            fail_description="学生已经提交，但解释与原理矛盾或未能说明题目所问的原因。",
                            unknown_description="缺少可读的说明，或题面已提供所问的解释。",
                        )
                    )
                    criterion_ids = [understanding_id]
                aspect_rules.append(
                    AspectRule(
                        aspect_code=a.aspect,
                        criterion_ids=criterion_ids,
                        judgement_basis=a.evidence,
                        evidence_requirements=[a.evidence],
                        condition_schema={"type": "object", "additionalProperties": False},
                        default_values={},
                    )
                )
            if method:
                method_defs.append(
                    MethodDefinition(
                        method_ref=method, criterion_ids=[cid], aspect_rules=aspect_rules
                    )
                )
            else:
                task_rules = aspect_rules
        result.append(
            (
                ClaimRef(claim_id=claim_id, revision=1),
                ClaimDefinition(
                    derivation_version=model.derivation_version,
                    domain_id=domain,
                    task_ref=task,
                    title=standard.title,
                    description=standard.description,
                    aspects=[
                        AspectDefinition(code=k, label=v, description=v)
                        for k, v in STANDARD_ASPECTS.items()
                        if method_defs or any(r.aspect_code == k for r in task_rules)
                    ],
                    criteria=criteria,
                    methods=method_defs,
                    aspect_rules=task_rules,
                ),
            )
        )
    return result


async def publish_claims(
    db: AsyncConnection,
    events: EventStore,
    files: FactAttachments,
    model: AssessmentModel,
    actor: Ref,
    request: UUID,
    domain: UUID,
    expected: Mapping[TaskRef, TaskAssessmentBasis],
    tasks: Mapping[TaskRef, TaskDefinition] | None = None,
) -> None:
    """在调用方事务中追加每个 Claim 的事实并更新投影，任一失败均由调用方回滚。"""
    for ref, definition in definitions(model, domain, expected, tasks):
        version = facts.ClaimVersion(
            model_id=model.model_id,
            claim_id=ref.claim_id,
            revision=1,
            definition=definition,
            gaps=[],
            request_ref=str(request),
            actor_ref=actor,
            created_at=await db.scalar(text("SELECT clock_timestamp()")),
        )
        payload = facts.ClaimChanged(
            domain_id=domain,
            task_ref=definition.task_ref,
            previous_claim_ref=None,
            claim_ref=ref,
            action="publish_model",
            affected_method_refs=[m.method_ref for m in definition.methods],
            affected_criterion_ids=[c.criterion_id for c in definition.criteria],
            request_ref=request,
            records=[item(facts.RECORD, facts.RECORD_ID, version)],
        )
        event = await save_fact(
            db,
            events,
            files,
            actor,
            request,
            "domain",
            domain,
            facts.EVENT,
            Ref(owner="evaluation", type="claim", id=str(ref.claim_id), revision=1),
            payload,
        )
        await facts.project(db, event)


async def read_models(db: AsyncConnection, extraction: UUID) -> list[AssessmentModel]:
    """仅列出指定提炼版本下的标准，按版号从新到旧返回。"""
    rows = await db.scalars(
        text(
            "SELECT to_jsonb(m)-'source_event_id' FROM evaluation.assessment_model m WHERE "
            "extraction_id=:id ORDER BY number DESC"
        ),
        {"id": extraction},
    )
    return [AssessmentModel.model_validate_json(canonical_json(row)) for row in rows]


async def require_members(
    db: AsyncConnection, extraction: UUID, model: UUID, claims: set[ClaimRef]
) -> None:
    """要求目标引用的每个 Claim 修订都属于所选提炼版下同一套已发布标准。"""
    rows = await db.execute(
        text(
            "SELECT c.claim_id,c.head_revision FROM evaluation.assessment_model m "
            "JOIN evaluation.claim c USING(model_id) WHERE m.extraction_id=:extraction AND "
            "m.model_id=:model AND m.status='published' AND m.derivation_version=1"
        ),
        {"extraction": extraction, "model": model},
    )
    members = {(row.claim_id, row.head_revision) for row in rows}
    if not members or not {(c.claim_id, c.revision) for c in claims} <= members:
        raise RequestError(
            409, "invalid_reference", "所选 Claim 必须属于这版提炼下同一套已发布评估标准。"
        )
