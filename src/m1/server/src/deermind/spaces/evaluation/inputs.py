"""以当时的采用版本和原始事实生成有限的评价材料。"""

from collections.abc import Awaitable, Callable
from dataclasses import dataclass
from datetime import UTC, datetime
from uuid import UUID, uuid4

from deermind.abstractions.encoding import canonical_json
from deermind.abstractions.events import EventDraft, FactRecord, InlineContent, ProducerAccess, Ref
from deermind.abstractions.hashing import digest
from deermind.abstractions.task_supply import review_digest
from deermind.foundation.system.events.attachments import FactAttachments
from deermind.foundation.system.events.store import EventStore, lock_scope_sequence
from deermind.product.public.courses import AdoptionView, CourseSnapshot
from deermind.product.public.learning_targets import GoalItem
from deermind.spaces.domain.public import (
    SolutionRef,
    TaskDefinition,
    TaskInstance,
    TaskRef,
    UnderstandingRequirements,
)
from deermind.spaces.evaluation import belief, input_facts
from deermind.spaces.evaluation.public import ClaimDetail, ClaimRef, ClaimView
from deermind.spaces.interaction.public import EvaluationMaterial, EvaluationSource
from pydantic import JsonValue
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncConnection, AsyncEngine

SCOPE = "learning_space"
INTERPRETATION_REF = "M1-EVIDENCE-01"
ACTOR = Ref(owner="evaluation", type="handler", id="evaluation.prepare_input")

type ReadSource = Callable[[UUID, UUID], Awaitable[EvaluationSource]]
type ReadPriorQuestions = Callable[
    [UUID, int, TaskRef, SolutionRef | None], Awaitable[list[EvaluationMaterial] | None]
]
type ReadAdoption = Callable[[AsyncConnection, UUID, UUID], Awaitable[AdoptionView]]
type ReadClaim = Callable[[UUID, int], Awaitable[ClaimDetail]]
type ReadDomain = Callable[
    [AsyncConnection, UUID, Ref], Awaitable[tuple[dict[str, JsonValue], UUID] | None]
]


@dataclass(frozen=True)
class EvaluationMaterials:
    """把同次评价的固定输入、触发原文、领域定义与所用目标汇集供解释读取。"""

    record: input_facts.InputRecord
    source: EvaluationSource
    claims: list[ClaimView]
    domain: dict[Ref, dict[str, JsonValue]]
    targets: tuple[GoalItem, ...] = ()


def candidate_scope(
    snapshot: CourseSnapshot,
    claims: dict[ClaimRef, ClaimView],
    source: EvaluationSource | None = None,
) -> list[input_facts.CandidateTask]:
    """取得目标采用的 Task，并按教材保留每种方法的独立出处。"""
    selected: dict[TaskRef, dict[SolutionRef, list[Ref]]] = {}
    for chapter in snapshot.chapters:
        for association in chapter.associations:
            # 只统计仍生效的章节关联。
            if association.active:
                methods = selected.setdefault(association.task_ref, {})
                for method in association.method_refs:
                    # 记录每种解法在哪些章节关联中出现，保留独立出处。
                    methods.setdefault(method, []).append(association.association_ref)
    result: list[input_facts.CandidateTask] = []
    # 按快照中出现的主张逐个组装候选任务。
    for claim in dict.fromkeys(item.claim_ref for item in snapshot.items):
        definition = claims[claim].definition
        adopted = selected.get(definition.task_ref, {})
        if definition.aspect_rules:
            permitted = {
                aspect.aspect_ref.aspect_code
                for item in snapshot.items
                if item.claim_ref == claim and item.task_ref == definition.task_ref
                for aspect in item.aspects
            }
            if source is not None and source.source_kind == "answer":
                # 作答只允许本次发题时冻结的目标，旧题或纯练习不得补认掌握。
                selected_codes = {
                    code
                    for target in source.assessment_targets or []
                    if target.claim_ref == claim and target.task_ref == definition.task_ref
                    for code in target.aspect_codes
                }
                permitted &= selected_codes
            codes = [
                rule.aspect_code
                for rule in definition.aspect_rules
                if rule.aspect_code in permitted
            ]
            if codes and definition.task_ref in selected:
                result.append(
                    input_facts.CandidateTask(
                        task_ref=definition.task_ref,
                        claim_ref=claim,
                        methods=[],
                        aspect_codes=codes,
                        gaps=[],
                    )
                )
            continue
        if source is not None and source.assessment_targets is not None:
            continue
        choices = [
            input_facts.CandidateMethod(method_ref=item.method_ref, chapter_sources=sources)
            for item in definition.methods
            if (sources := adopted.get(item.method_ref))
        ]
        result.append(
            input_facts.CandidateTask(
                task_ref=definition.task_ref,
                claim_ref=claim,
                methods=choices,
                # 定义中的解法在采用教材里一个都没匹配上，记为解法缺失。
                gaps=[] if choices else ["adopted_method_missing"],
            )
        )
    return result


def _domain_ref(reference: TaskRef | SolutionRef) -> Ref:
    return Ref(
        owner="domain", type=reference.kind, id=str(reference.object_id), version=reference.version
    )


async def find_prepared(
    db: AsyncConnection, scope: UUID, trigger: UUID
) -> input_facts.InputRecord | None:
    """按空间和触发事件找回已冻结的评价输入，供重试复用。"""
    row = await db.scalar(
        text(
            "SELECT to_jsonb(i)-'source_event_id' FROM evaluation.evaluation_input i "
            "WHERE scope_id=:scope AND trigger_event_id=:trigger"
        ),
        {"scope": scope, "trigger": trigger},
    )
    # 未找到该触发对应的准备记录，返回空。
    if row is None:
        return None
    return input_facts.InputRecord.model_validate_json(canonical_json(row))


def matches_review(
    payload: dict[str, JsonValue],
    question: dict[str, JsonValue],
    fixed: Ref,
    target: input_facts.CandidateTask,
    task: TaskDefinition,
) -> bool:
    """审核通过的内容、实际出题与所评任务必须逐项吻合。"""
    if len(target.aspect_codes) != 1 or not fixed.path:
        return False
    aspect = target.aspect_codes[0]
    claim = Ref(
        owner="evaluation",
        type="claim",
        id=str(target.claim_ref.claim_id),
        revision=target.claim_ref.revision,
        path=aspect,
    )
    check = Ref(owner="domain", type="use_check", id=fixed.path.removeprefix("/supply/"))
    conditions = question.get("method_conditions")
    original = payload.get("question")
    review = payload.get("review")
    if (
        not isinstance(conditions, dict)
        or not isinstance(original, dict)
        or not isinstance(review, dict)
    ):
        return False
    required = {r.id for r in task.capability_requirements}
    if aspect == "understanding":
        spec = task.assessment_requirements.understanding if task.assessment_requirements else None
        if not isinstance(spec, UnderstandingRequirements):
            return False
        required = {r.id for r in spec.requirements}
    if aspect == "transfer":
        required.add("transfer")
    lines = review.get("coverage_line_ids")
    signed = payload.get("signed_anchor") is True and (
        (aspect == "independent" and review.get("anchor_role") == "independent")
        or (aspect == "transfer" and review.get("anchor_role") in ("A", "B", "C"))
    )
    findings = review.get("requirements")
    reviewed = (
        bool(payload.get("review_candidate_ref"))
        and payload.get("review_digest") == review_digest(check, payload)
        and (
            bool(payload.get("ai_candidate_ref"))
            if fixed.type == "generated_item"
            else bool(review.get("original_check"))
        )
        and review.get("extra_required") is False
        and isinstance(findings, list)
        and len(findings) == len(required)
        and isinstance(lines, dict)
        and all(
            isinstance(r, dict)
            and isinstance(r.get("id"), str)
            and r.get("mandatory") is True
            and r.get("bypassable") is False
            and lines.get(str(r["id"])) == r.get("lines")
            for r in findings
        )
        and {str(r["id"]) for r in findings if isinstance(r, dict)} == required
        and review.get("judgment") == "pass"
        and set(lines) == required
        and all(isinstance(v, list) and v for v in lines.values())
    )
    return (
        fixed.owner == "domain"
        and fixed.type in ("bank_item", "generated_item")
        and fixed.path.startswith("/supply/")
        and payload.get("item_id") == fixed.id
        and payload.get("item_version") == fixed.version
        and payload.get("generated") == (fixed.type == "generated_item")
        and payload.get("result") == "passed"
        and payload.get("can_assess") is True
        and bool(required)
        and (signed or reviewed)
        and payload.get("claim_aspects") == [claim.model_dump(mode="json")]
        and conditions.get("verified_aspect") == aspect
        and conditions.get("use_check_ref") == check.model_dump(mode="json")
        and original.get("task_ref") == target.task_ref.model_dump(mode="json")
        and original.get("statement") == question.get("statement")
        and original.get("card") == conditions.get("question_card")
        and original.get("answer_basis") == conditions.get("answer_basis")
        and original.get("answer_key", {}) == conditions.get("answer_key", {})
        and original.get("unit_bases", {}) == conditions.get("unit_bases", {})
    )


class EvaluationInputs:
    """从学习空间的触发事实和采用记录准备有界输入，供同次评价重复读取。"""

    def __init__(
        self,
        engine: AsyncEngine,
        events: EventStore,
        attachments: FactAttachments,
        sources: ReadSource,
        adoptions: ReadAdoption,
        claims: ReadClaim,
        domain: ReadDomain,
        prior_questions: ReadPriorQuestions | None = None,
        use_payload: Callable[[AsyncConnection, Ref], Awaitable[dict[str, JsonValue] | None]]
        | None = None,
    ) -> None:
        self.engine, self.events, self.attachments = engine, events, attachments
        self.sources, self.adoptions, self.claims, self.domain = sources, adoptions, claims, domain
        self.prior_questions = prior_questions
        self.use_payload = use_payload
        self.read_grade: (
            Callable[[AsyncConnection, UUID, UUID], Awaitable[dict[str, JsonValue] | None]] | None
        ) = None
        self.valid_issued: Callable[[AsyncConnection, Ref], Awaitable[bool]] | None = None
        self.collect_mistake: Callable[[AsyncConnection, UUID, UUID], Awaitable[None]] | None = None

    async def prepare(self, scope: UUID, trigger: UUID) -> EvaluationMaterials:
        """从作答或教学源事实固定当时的采用、Claim 和材料范围，相同触发复用同一输入。"""
        source = await self.sources(scope, trigger)
        # 回读到的来源事件范围与触发标识须与请求一致。
        if source.scope_id != scope or source.trigger_event_id != trigger:
            raise ValueError("Evaluation source does not match the requested scope")
        async with self.engine.connect() as db:
            adopted = await self.adoptions(db, scope, UUID(source.adoption_ref.id))
        actual, fixed = source.adoption_ref, adopted.adoption_ref
        # 采用记录的 UUID 已唯一固定该次采用；Product 另返回空间内的采用序号。
        # 固定采用引用须与来源记录一致，且修订号为空或等于已登记修订号。
        if fixed.model_copy(
            update={"revision": actual.revision}
        ) != actual or actual.revision not in (None, fixed.revision):
            raise ValueError("Evaluation requires the adoption recorded by the source")
        claims = {
            claim: (await self.claims(claim.claim_id, claim.revision)).claim
            for claim in dict.fromkeys(item.claim_ref for item in adopted.snapshot.items)
        }
        # 回读到的主张引用须与请求的版本标识一致，防止串到其他修订版。
        if any(key != value.claim_ref for key, value in claims.items()):
            raise ValueError("Claim lookup returned a different revision")
        candidates = candidate_scope(adopted.snapshot, claims, source)
        domain, domain_locators, domain_gaps = await self._read_domain(source, candidates, claims)
        saved = await self._save(
            source,
            input_facts.EvaluationInput(
                adoption_ref=fixed,
                application_ref=adopted.application_ref,
                target_basis_ref=adopted.target_basis_ref,
                activity_ref=source.activity_ref,
                task_use_ref=source.task_use_ref,
                round_ref=source.round_ref,
                plan_ref=source.plan_ref,
                task_instance_ref=source.task_instance_ref,
                occurred_at=source.occurred_at,
                candidate_scope=candidates,
                materials=[
                    input_facts.MaterialLocator(role=item.role, ref=item.ref, sha256=item.sha256)
                    for item in source.materials
                ],
                domain_materials=domain_locators,
                history_basis=[
                    item.ref for item in source.materials if item.role == "prior_question"
                ],
                missing_reasons=[*source.missing_reasons, *domain_gaps],
                interpretation_contract_ref="submission_grade_v2"
                if source.source_kind == "answer"
                else INTERPRETATION_REF,
                parameter_ref=belief.PARAMETER_REF,
                algorithm_ref=belief.ALGORITHM_REF,
            ),
        )
        return EvaluationMaterials(
            saved, source, list(claims.values()), domain, tuple(adopted.snapshot.items)
        )

    async def _read_domain(
        self,
        source: EvaluationSource,
        candidates: list[input_facts.CandidateTask],
        claims: dict[ClaimRef, ClaimView],
    ) -> tuple[dict[Ref, dict[str, JsonValue]], list[input_facts.DomainLocator], list[str]]:
        needed: dict[Ref, UUID] = {}
        domains: set[UUID] = set()
        # 汇总候选任务及其解法所属的领域引用，供后续回读领域事实。
        for candidate in candidates:
            domain = claims[candidate.claim_ref].definition.domain_id
            domains.add(domain)
            needed[_domain_ref(candidate.task_ref)] = domain
            for method in candidate.methods:
                needed[_domain_ref(method.method_ref)] = domain
        contents: dict[Ref, dict[str, JsonValue]] = {}
        locators: list[input_facts.DomainLocator] = []
        gaps: list[str] = []
        allowed_tasks = [item.task_ref for item in candidates]
        async with self.engine.connect() as db:
            # 作答类还需核对提交时绑定的任务实例是否落在评价范围内。
            if source.source_kind == "answer" and source.assessment_targets is None:
                fixed = source.task_instance_ref
                if fixed is None:
                    gaps.append("task_instance_missing")
                elif len(domains) == 1:
                    task = await self.domain(db, next(iter(domains)), fixed)
                    if task is None:
                        gaps.append("task_instance_not_found")
                    elif (
                        TaskInstance.model_validate_json(canonical_json(task[0])).task_ref
                        not in allowed_tasks
                    ):
                        # 任务实例不在本次候选任务清单内，记为越界。
                        gaps.append("task_outside_evaluation_scope")
                    else:
                        contents[fixed], event_id = task
                        locators.append(
                            input_facts.DomainLocator(
                                ref=fixed,
                                source_event_id=event_id,
                                sha256=digest(contents[fixed]),
                            )
                        )
                else:
                    # 候选跨多个领域，无法唯一判定任务实例归属，记领域不明。
                    gaps.append("evaluation_domain_unknown")
            # 逐个回读所需任务/解法的领域事实。
            for reference, domain in needed.items():
                found = await self.domain(db, domain, reference)
                if found is None:
                    # 事实缺失记入缺口清单，继续处理其余引用。
                    gaps.append(f"{reference.type}_missing:{reference.id}")
                    continue
                contents[reference], event_id = found
                locators.append(
                    input_facts.DomainLocator(
                        ref=reference,
                        source_event_id=event_id,
                        sha256=digest(contents[reference]),
                    )
                )
            if source.source_kind == "answer" and any(
                claims[c.claim_ref].definition.derivation_version for c in candidates
            ):
                fixed = source.task_instance_ref
                current = next((m.content for m in source.materials if m.role == "question"), None)
                payload = await self.use_payload(db, fixed) if fixed and self.use_payload else None
                task_data = contents.get(_domain_ref(candidates[0].task_ref))
                if not (
                    fixed
                    and payload
                    and isinstance(current, dict)
                    and task_data
                    and len(candidates) == 1
                    and len(source.assessment_targets or []) == 1
                    and matches_review(
                        payload,
                        current,
                        fixed,
                        candidates[0],
                        TaskDefinition.model_validate_json(canonical_json(task_data)),
                    )
                ):
                    gaps.append("use_check_missing")
        return contents, locators, gaps

    async def _save(
        self, source: EvaluationSource, basis: input_facts.EvaluationInput
    ) -> input_facts.InputRecord:
        scope, trigger = source.scope_id, source.trigger_event_id
        async with self.engine.connect() as db:
            previous = await find_prepared(db, scope, trigger)
        if previous:
            # 同一触发重复准备时，固定材料必须与首次一致，否则判来源不稳定。
            if previous.input != basis:
                raise ValueError("A fixed evaluation source returned different material")
            return previous
        saved = input_facts.InputRecord(
            input_id=uuid4(),
            scope_id=scope,
            trigger_event_id=trigger,
            source_seq=source.source_seq,
            source_kind=source.source_kind,
            source_id=source.source_id,
            input=basis,
            created_at=datetime.now(UTC),
        )
        reference = Ref(owner="evaluation", type="evaluation_input", id=str(saved.input_id))
        payload = input_facts.InputPrepared(
            evaluation_input_ref=reference,
            trigger_event_id=trigger,
            records=[
                FactRecord(
                    record_id=reference.id,
                    record_type=input_facts.INPUT,
                    schema_version=1,
                    content=InlineContent(storage="inline", value=saved.model_dump(mode="json")),
                )
            ],
        )
        fact_scope = (SCOPE, scope)
        draft = EventDraft(
            uuid4(),
            input_facts.PREPARED,
            1,
            *fact_scope,
            reference,
            payload.model_dump(mode="json"),
            None,
            causation_event_id=trigger,
        )
        access = ProducerAccess("evaluation", ACTOR, frozenset({fact_scope}), frozenset({trigger}))
        prepared = await self.attachments.prepare(self.events, access, (draft,))
        async with self.engine.begin() as db:
            sequence = await lock_scope_sequence(db, *fact_scope)
            previous = await find_prepared(db, scope, trigger)
            # 事务内二次查重，防止并发请求重复落同一准备记录。
            if previous:
                if previous.input != basis:
                    raise ValueError("A fixed evaluation source returned different material")
                return previous
            (event,) = await self.events.append(
                db,
                access,
                prepared,
                commit_id=uuid4(),
                correlation_id=trigger,
                expected_seq={fact_scope: sequence},
            )
            await input_facts.project(db, event)
        return saved
