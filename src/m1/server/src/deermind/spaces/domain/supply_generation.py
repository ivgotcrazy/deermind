"""库存不足时保留本次供题事实，按已固定条件执行生成与复核。"""

import re
from collections.abc import Awaitable, Callable
from datetime import UTC, datetime
from hashlib import sha256
from uuid import UUID, uuid4, uuid5

from pydantic import Field, JsonValue
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncConnection, AsyncEngine

from deermind.abstractions.ai.contracts import ExecutionConfig
from deermind.abstractions.encoding import canonical_json
from deermind.abstractions.events import (
    EventDraft,
    FactModel,
    FactRecord,
    InlineContent,
    PreparedEvents,
    ProducerAccess,
    Ref,
)
from deermind.abstractions.executions import Authorization, Execution, RunInput, State
from deermind.abstractions.task_supply import (
    COMPLETED,
    DomainTaskSupplyCompleted,
    SuppliedCandidate,
    SuppliedTask,
    TaskSupplyRequested,
    UnfilledSupply,
)
from deermind.foundation.ai import store as ai_store
from deermind.foundation.system.events.attachments import FactAttachments
from deermind.foundation.system.events.store import EventStore, lock_scope_sequence
from deermind.foundation.system.executions import commands, store
from deermind.foundation.system.executions.contracts import Caller, Entry, Registry
from deermind.product.public.item_bank_sources import CourseBankSources
from deermind.spaces.domain import analysis_facts, supply_facts
from deermind.spaces.domain.bank_queries import (
    BankSupplyUnit,
    previously_banked_statements,
    selected_bank_versions,
)
from deermind.spaces.domain.course_supply import (
    NotebookAuthorization,
    anchor_chain,
    authorized_original,
    freeze_question,
    question_snapshot,
    use_check_id,
    valid_chain,
)
from deermind.spaces.domain.generated_tasks import (
    GeneratedQuestion,
    GeneratedQuestions,
    QualityChecks,
    QuestionCheck,
    accepted_numbers,
    materialize,
)
from deermind.spaces.domain.instance_facts import InstanceVersion, project_instance
from deermind.spaces.domain.instances import instance_event, validate_instance
from deermind.spaces.domain.item_bank import facts as bank_facts
from deermind.spaces.domain.public import QuestionCard, SolutionRef, TaskInstance, TaskRef
from deermind.spaces.domain.question_matching.public import card_terms, duplicate_keys, similarity
from deermind.spaces.domain.runtime_anchors import normalized

OPERATION = "domain.supply_task"
WORKFLOW = OPERATION
ACTOR = Ref(owner="domain", type="service", id="task_supply")


# 生成按先前已保存的缺额、任务和允许方法工作，后续复核仍沿该依据。


BANK_WINDOW = 5


class Basis(FactModel):
    allow_generation: bool = True
    scope_id: UUID
    trigger_event_id: UUID
    requested: TaskSupplyRequested
    task: TaskRef | None
    methods: list[SolutionRef]
    existing: list[SuppliedTask]
    remaining: int
    task_text: dict[str, JsonValue]
    method_text: list[dict[str, JsonValue]]
    seen_statements: list[str]
    selected: list[str] = Field(default_factory=list[str])

    bank_units: list[BankSupplyUnit] = Field(default_factory=list[BankSupplyUnit])
    similar_source: QuestionCard | None = Field(default=None, exclude_if=lambda v: v is None)
    source_diagrams: list[str] = Field(default_factory=list[str], exclude_if=lambda v: not v)
    anchor_refs: dict[str, JsonValue] = Field(default_factory=dict[str, JsonValue])
    claim_rule: dict[str, JsonValue] = Field(default_factory=dict[str, JsonValue])

    def coverage_ids(self) -> set[str]:
        if not self.requested.course_id or not self.requested.claim_aspects:
            return set()
        aspects = {aspect.path for aspect in self.requested.claim_aspects}
        if aspects == {"understanding"}:
            rows = understanding_rows(self.task_text)
            return {str(row["id"]) for row in rows} if rows else {"understanding"}
        requirements = self.task_text.get("capability_requirements")
        ids: set[str] = (
            {str(item["id"]) for item in requirements if isinstance(item, dict) and "id" in item}
            if isinstance(requirements, list)
            else set()
        )
        if "transfer" in aspects:
            ids.add("transfer")
        return ids

    def question_context(self) -> dict[str, JsonValue]:
        """只投影本次出题和复核共同需要的事实。完整依据仍由服务端保存。"""
        req = self.requested
        aspect = next((a.path for a in req.claim_aspects), None)
        task = {
            k: self.task_text[k]
            for k in ("name", "responsibility", "applicability", "boundaries")
            if k in self.task_text
        }
        if aspect in ("transfer", "independent"):
            task["capability_requirements"] = self.task_text.get("capability_requirements")
        specific = self.task_text.get("assessment_requirements")
        if aspect in ("transfer", "understanding") and isinstance(specific, dict):
            task["assessment_requirements"] = {aspect: specific.get(aspect)}
        anchors: dict[str, JsonValue] = {}
        for key, value in self.anchor_refs.items():
            if isinstance(value, dict) and key in {"independent", "A", "B", "C"}:
                anchors[key] = {k: value[k] for k in ("stem", "questions") if k in value}
        data: dict[str, JsonValue] = {
            "requested": req.model_dump(
                mode="json",
                include={
                    "purpose",
                    "assessment_constraints",
                    "part_count",
                    "question_type",
                    "practice_step",
                },
            ),
            "task_text": task,
            "remaining": self.remaining,
            "active_aspect": aspect,
            "required_coverage_keys": list[JsonValue](sorted(self.coverage_ids())),
            "already_selected": list(self.selected),
            "seen_statements": [
                x for x in self.seen_statements if not re.fullmatch(r"[0-9a-f]{64}", x)
            ],
        }
        if self.similar_source:
            data["similar_source"] = self.similar_source.model_dump(
                mode="json", exclude={"pictures": True, "questions": {"__all__": {"pictures"}}}
            )
            data["source_diagrams"] = list(self.source_diagrams)
        if anchors:
            data["anchor_refs"] = anchors
        if aspect:
            data["claim_rule"] = self.claim_rule
        if not req.course_id:
            data["method_text"] = list(self.method_text)
        return data


def understanding_rows(task: dict[str, JsonValue]) -> list[dict[str, JsonValue]]:
    profile = task.get("assessment_requirements")
    spec = profile.get("understanding") if isinstance(profile, dict) else None
    rows = spec.get("requirements") if isinstance(spec, dict) else None
    return [r for r in rows if isinstance(r, dict)] if isinstance(rows, list) else []


def question_lines(
    statement: str, card: QuestionCard | None = None, *, display: bool = False
) -> dict[str, str]:
    """编号与该份学生题面绑定；增删文字后原编号不再有效。"""
    body = canonical_json([statement, card.model_dump(mode="json")]) if card else statement
    stamp = sha256(body.encode()).hexdigest()[:16]
    parts = [p.strip() for p in re.split(r"(?<=[。！？；])|[\r\n]+", statement) if p.strip()]
    lines = {f"L{n}": part for n, part in enumerate(parts, 1)}
    if card:
        for i, pictures in enumerate([card.pictures, *(q.pictures for q in card.questions)]):
            for j, _ in enumerate(pictures, 1):
                lines[f"P{i}.{j}"] = (f"第{i}问" if i else "公共") + f"配图{j}"
    return lines if display else {f"{key}-{stamp}": value for key, value in lines.items()}


def bind_review_lines(
    basis: Basis,
    checks: QualityChecks,
    statements: list[str],
    *,
    bank: bool = False,
    cards: list[QuestionCard] | None = None,
) -> QualityChecks:
    """模型只选本题短行号；程序从复核时固定的题面生成不可跨题面复用的引用。"""
    # 无评价目的时不采纳多报的覆盖引用，保留质量裁决。正式评价仍须逐项校验。
    if not basis.requested.claim_aspects:
        return QualityChecks(
            checks=[c.model_copy(update={"requirements": []}) for c in checks.checks]
        )
    bound: list[QuestionCheck] = []
    for check in checks.checks:
        ids: dict[str, str] = {}
        if 1 <= check.question_number <= len(statements):
            ids = {
                line.split("-")[0]: line
                for line in question_lines(
                    statements[check.question_number - 1],
                    basis.bank_units[check.question_number - 1].card
                    if bank
                    else (cards[check.question_number - 1] if cards else None),
                )
            }
        requirements = [
            r.model_copy(update={"lines": [ids.get(line, line) for line in r.lines]})
            for r in check.requirements
        ]
        bound.append(check.model_copy(update={"requirements": requirements}))
    return QualityChecks(checks=bound)


def review_snapshot(
    basis: Basis, check: QuestionCheck, statement: str, card: QuestionCard | None = None
) -> dict[str, JsonValue]:
    """冻结当次要求名称，历史说明可直接阅读，审核编号仍可回查。"""
    labels = {"understanding": "理解专项", "transfer": "迁移条件"}
    for item in understanding_rows(basis.task_text):
        labels[str(item["id"])] = str(item["text"])
    requirements = basis.task_text.get("capability_requirements")
    if isinstance(requirements, list):
        labels.update(
            {
                str(row["id"]): str(row["text"])
                for row in requirements
                if isinstance(row, dict) and "id" in row and "text" in row
            }
        )
    result = check.model_dump(mode="json")
    result["anchor_chain"] = anchor_chain(basis.anchor_refs)
    lines = question_lines(statement, card)
    if "transfer" in basis.coverage_ids():
        result["transfer_role"] = next((k for k in ("A", "B", "C") if k in basis.anchor_refs), None)
    result["coverage_line_ids"] = check.coverage
    result["coverage"] = {
        key: " … ".join(lines[line] for line in ids) for key, ids in check.coverage.items()
    }
    result["coverage_labels"] = {key: labels.get(key, key) for key in check.coverage}
    return result


def coverage_passes(
    basis: Basis, check: QuestionCheck, statement: str, card: QuestionCard | None = None
) -> bool:
    """引用须来自真正向学生出示的文字，每项必备产出均须能定位。"""
    required = basis.coverage_ids()
    if basis.requested.course_id and basis.requested.claim_aspects and not required:
        return False
    if (
        check.judgment != "pass"
        or check.extra_required
        or len(check.requirements) != len(required)
        or set(check.coverage) != required
        or any(not r.mandatory or r.bypassable for r in check.requirements)
    ):
        return False
    lines = question_lines(statement, card)
    return all(
        ids
        and any(line.startswith("L") for line in ids)
        and len(ids) == len(set(ids))
        and all(line in lines for line in ids)
        for ids in check.coverage.values()
    )


class IncompleteReview(ValueError):
    """题库复核遗漏候选或混淆编号，不代表无可用题目。"""


def bank_decisions(basis: Basis, batches: list[QualityChecks]) -> tuple[Basis, QualityChecks]:
    """每批从 1 编号，核对齐全后才映射到冻结候选的全局序号。"""
    checked: list[QuestionCheck] = []
    if not 1 <= len(batches) <= 2:
        raise ValueError("题库复核批次不正确")
    for n, batch in enumerate(batches):
        start = n * BANK_WINDOW
        window = basis.bank_units[start : start + BANK_WINDOW]
        if not window or sorted(c.question_number for c in batch.checks) != list(
            range(1, len(window) + 1)
        ):
            raise IncompleteReview("题库复核序号重复或不完整")
        checked.extend(
            c.model_copy(update={"question_number": start + c.question_number})
            for c in batch.checks
        )
    units = basis.bank_units[: len(checked)]
    limited = basis.model_copy(update={"bank_units": units})
    return limited, bind_review_lines(
        limited, QualityChecks(checks=checked), [u.question_text() for u in units], bank=True
    )


def matches_format(
    requested: TaskSupplyRequested, card: QuestionCard | None, original: QuestionCard | None = None
) -> bool:
    """检测只看偏好。练习明确要求的作答方式不能用其他同主题题目替代。"""
    if requested.purpose != "practice":
        return True
    if requested.question_type and (not card or card.question_type != requested.question_type):
        return False
    spec = requested.assessment_constraints or ""
    if requested.notebook:
        if not original or not card or requested.notebook.action != "similar":
            return False
        if duplicate_keys(original) & duplicate_keys(card):
            return False
        step = requested.practice_step
        if step and not any(step.source in q.prompt for q in original.questions):
            return False
        if step and step.action in ("calculation", "setup") and not requested.question_type:
            if card.question_type not in ("fill", "solution") or any(
                q.draw or any(r.kind not in ("free", "blank") for r in q.responses)
                for q in card.questions
            ):
                return False
        elif not step and not requested.question_type:
            if original.question_type != card.question_type:
                return False
            expected = [(q.draw, [r.kind for r in q.responses]) for q in original.questions]
            actual = [(q.draw, [r.kind for r in q.responses]) for q in card.questions]
            if expected != actual:
                return False
    if not card:
        return True
    kinds = [r.kind for q in card.questions for r in q.responses]
    if requested.question_type == "choice":
        if re.search(r"多(项)?选", spec) and "multiple" not in kinds:
            return False
        if re.search(r"单(项)?选", spec) and "single" not in kinds:
            return False
    if requested.question_type == "fill":
        count = re.search(r"([1-9]|[一二两三四五六七八九])个?空", spec)
        if count:
            n = count[1].replace("两", "二")
            if len(kinds) != (int(n) if n.isdigit() else "零一二三四五六七八九".index(n)):
                return False
    if re.search(r"(判断|对错|正误|正确或错误).{0,20}(写出?理由|说明理由|解释原因|说明原因)", spec):
        return any({"boolean", "free"} <= {r.kind for r in q.responses} for q in card.questions)
    return True


def reviewed_bank(
    basis: Basis, checks: QualityChecks
) -> list[tuple[BankSupplyUnit, QuestionCheck]]:
    seen = {normalized(s) for s in basis.seen_statements}
    selected: list[tuple[BankSupplyUnit, QuestionCheck]] = []
    by_number = {c.question_number: c for c in checks.checks}
    for number in accepted_numbers(checks, len(basis.bank_units)):
        unit = basis.bank_units[number - 1]
        if not matches_format(basis.requested, unit.card, basis.similar_source):
            continue
        required = basis.requested.part_count
        if required is not None and (len(unit.card.questions) if unit.card else 1) != required:
            continue
        check = by_number[number]
        statement = unit.question_text()
        keys = duplicate_keys(unit.card) if unit.card else {normalized(statement)}
        if keys & seen or not coverage_passes(basis, check, statement, unit.card):
            continue
        seen.update(keys)
        selected.append((unit, check))
    return selected


def reference(kind: str, identity: UUID) -> Ref:
    """用领域所有者与产物种类标识本次供题输入或结果。"""
    return Ref(owner="domain", type=kind, id=str(identity))


def verified_questions(
    basis: Basis,
    proposed: GeneratedQuestions,
    checks: QualityChecks,
    *,
    banked: set[str] | None = None,
) -> tuple[list[TaskInstance], list[GeneratedQuestion]]:
    """从独立核验通过的候选中按缺额取题；重复、无效或多给的候选不占名额。"""
    instances: list[TaskInstance] = []
    questions: list[GeneratedQuestion] = []
    seen = {normalized(s) for s in basis.seen_statements}
    seen_texts = {normalized(s) for s in banked or ()}
    for number in accepted_numbers(checks, len(proposed.questions)):
        if len(questions) + len(instances) >= basis.remaining:
            break
        candidate = proposed.questions[number - 1]
        if (
            basis.requested.part_count is not None
            and len(candidate.units) != basis.requested.part_count
        ):
            continue
        card = candidate.card()
        if basis.anchor_refs:
            ref = next(
                (
                    basis.anchor_refs[k]
                    for k in ("A", "B", "C", "independent")
                    if k in basis.anchor_refs
                ),
                None,
            )
            qs = ref.get("questions") if isinstance(ref, dict) else None
            if not isinstance(qs, list) or len(qs) != len(card.questions):
                continue
        if not matches_format(basis.requested, card, basis.similar_source):
            continue
        keys = duplicate_keys(card)
        if basis.requested.course_id and keys & (seen_texts | seen):
            continue
        if not coverage_passes(
            basis,
            next(c for c in checks.checks if c.question_number == number),
            candidate.statement,
            card,
        ):
            continue
        if basis.requested.course_id:
            fixed = question_snapshot(
                basis.task, candidate.title, candidate.statement, candidate.answer_basis
            )
        else:
            try:
                assert basis.task
                fixed = materialize(
                    candidate, basis.task, basis.methods, basis.trigger_event_id, number
                )
            except ValueError:
                continue
        key = canonical_json(fixed.statement.model_dump(mode="json"))
        key = normalized(key)
        if not basis.requested.course_id and key in seen:
            continue
        if basis.requested.course_id:
            seen_texts.update(keys)
            questions.append(candidate)
        else:
            seen.add(key)
            assert isinstance(fixed, TaskInstance)
            instances.append(fixed)
    return instances, questions


def record(kind: str, identity: UUID, body: FactModel) -> FactRecord:
    """将供题事实模型固化为带版本的内联事件记录。"""
    return FactRecord(
        record_id=str(identity),
        record_type=kind,
        schema_version=1,
        content=InlineContent(storage="inline", value=body.model_dump(mode="json")),
    )


class GenerateSupply:
    """对库存缺额按已有供题依据生成、复核并保存正式题目。"""

    def __init__(
        self,
        engine: AsyncEngine,
        events: EventStore,
        attachments: FactAttachments,
        queue: str,
        config: ExecutionConfig | None,
        sources: CourseBankSources[AsyncConnection],
        mistake_sets: Callable[[AsyncConnection, UUID, UUID], Awaitable[list[set[str]]]]
        | None = None,
        authorize_notebook: NotebookAuthorization | None = None,
    ) -> None:
        self.mistake_sets = mistake_sets
        self.authorize_notebook = authorize_notebook
        self.engine = engine
        self.events = events
        self.attachments = attachments
        self.config = config
        self.sources = sources
        self.registry = Registry(
            [
                Entry(
                    "domain",
                    OPERATION,
                    "ai_operation",
                    Ref(owner="domain", type="operation", id=OPERATION, version=1),
                    WORKFLOW,
                    queue,
                    self._lock,
                    self._check,
                    self._finalize,
                )
            ]
        )

    @staticmethod
    async def _lock(db: AsyncConnection, kind: str, identity: UUID) -> None:
        # 供题锁定必须落在固定领域身份上。
        if kind != "domain" or not await db.scalar(
            text("SELECT object_id FROM domain.object_identity WHERE object_id=:id FOR UPDATE"),
            {"id": identity},
        ):
            raise PermissionError("Supply requires the fixed domain")

    async def _check(
        self, db: AsyncConnection, work: Execution, _grant: Authorization, action: str
    ) -> None:
        if action in {"read", "cancel"}:
            return
        value = await self._basis(db, work)
        if value.requested.domain_id != work.scope_id:
            # 供题依据归属另一领域，拒绝。
            raise PermissionError("Supply context belongs to another domain")

    @staticmethod
    async def _finalize(
        _db: AsyncConnection, _work: Execution, _state: State, _result: Ref | None
    ) -> None:
        """技术失败保留执行记录，结果为空时才记录业务缺口。"""

    @staticmethod
    async def _basis(db: AsyncConnection, work: Execution) -> Basis:
        body = await db.scalar(
            text(
                "SELECT payload->'generation' FROM domain.artifact "
                "WHERE artifact_id=:id AND domain_id=:domain AND kind='input'"
            ),
            {"id": UUID(work.input_ref.id), "domain": work.scope_id},
        )
        if body is None:
            # 供题输入产物缺失，无法恢复依据。
            raise LookupError("Supply input is missing")
        return Basis.model_validate_json(canonical_json(body))

    async def accept(self, db: AsyncConnection, stored: Basis, input_ref: Ref) -> Ref:
        """结果未完成时同一触发重投仍返回原执行。"""
        if self.config is None:
            # 未配置模型，无法启动生成执行。
            raise ValueError("Task generation is not configured")
        domain = stored.requested.domain_id
        work_id = uuid5(stored.trigger_event_id, "generate-task-supply")
        execution = await store.accept(
            db,
            self.registry,
            Caller(ACTOR, "domain", frozenset({("domain", domain)}), frozenset({"accept"})),
            entry_name=OPERATION,
            scope_kind="domain",
            scope_id=domain,
            acceptance_key=str(stored.trigger_event_id),
            input_ref=input_ref,
            seconds=600,
            basis_refs=[stored.requested.target, *stored.requested.allowed_method_refs],
            ai_config_ref=work_id,
        )
        await ai_store.pin(db, execution, self.config, parent=stored.requested.parent_execution)
        return Ref(owner="runtime", type="execution", id=str(work_id))

    async def basis(self, run: RunInput) -> Basis:
        """为当前生成尝试读取已保存的筛选条件和缺额。"""
        async with self.engine.begin() as db:
            execution = await store.active(db, self.registry, run, "step")
            return await self._basis(db, execution)

    async def save(
        self,
        run: RunInput,
        proposed: GeneratedQuestions,
        checks: QualityChecks,
        check_candidate: UUID,
        bank_checks: QualityChecks | None = None,
        bank_review: list[UUID] | None = None,
        generation_candidate: UUID | None = None,
    ) -> None:
        """将经复核并可物化的候选写入领域，按原触发保存完整供题结果。"""
        async with self.engine.connect() as db:
            execution = await store.load(db, run.execution_id)
            if execution.state == "completed":
                # 已完成的执行不重复落结果。
                return
            basis = await self._basis(db, execution)
        trigger = basis.trigger_event_id
        domain = execution.scope_id
        now = datetime.now(UTC)
        incomplete = bool(bank_review and not bank_checks)
        if proposed.questions and (incomplete or not basis.allow_generation):
            raise ValueError("补题已关闭")
        if bank_checks:
            basis = basis.model_copy(
                update={"bank_units": basis.bank_units[: len(bank_checks.checks)]}
            )
        accepted = reviewed_bank(basis, bank_checks) if bank_checks else []
        reviews = {
            id(proposed.questions[c.question_number - 1]): c
            for c in checks.checks
            if 1 <= c.question_number <= len(proposed.questions)
        }
        async with self.engine.begin() as db:
            saved = await store.lock_owned(db, self.registry, run.execution_id)
            if saved.state == "completed":
                # 加锁后发现已完成，放弃重复提交。
                return
            await store.active(db, self.registry, run, "finish")
            course = basis.requested.course_id
            banked: set[str] = set()
            if course and (accepted or proposed.questions):
                # 同一课程的收题、人工核验及停用串行提交；模型复核发生在锁外。
                await self.sources.domain(db, course, lock=True)
                if (
                    basis.task
                    and basis.anchor_refs
                    and not await valid_chain(
                        db, course, basis.task, anchor_chain(basis.anchor_refs)
                    )
                ):
                    accepted = []
                    proposed = GeneratedQuestions(questions=[])
                if accepted:
                    selected = await selected_bank_versions(
                        db, course, [u.item_id for u, _ in accepted]
                    )
                    accepted = [
                        (u, c) for u, c in accepted if selected.get(u.item_id) == u.item_version
                    ]
                if (
                    len(accepted) > basis.remaining
                    and basis.requested.purpose == "practice"
                    and self.mistake_sets
                    and not basis.requested.notebook
                ):
                    groups = await self.mistake_sets(db, basis.scope_id, course)
                    if groups:
                        accepted.sort(
                            key=lambda pair: (
                                similarity(card_terms(pair[0].card), groups) if pair[0].card else 0
                            ),
                            reverse=True,
                        )
                if basis.requested.purpose != "assessment":
                    accepted = accepted[: basis.remaining]
                proposed_texts = {k for q in proposed.questions for k in duplicate_keys(q.card())}
                banked = await previously_banked_statements(db, course, proposed_texts)
            generation_basis = basis.model_copy(
                update={"remaining": max(0, basis.remaining - len(accepted))}
            )
            identities, course_questions = verified_questions(
                generation_basis, proposed, checks, banked=banked
            )
            locked: dict[tuple[str, UUID], int] = {}
            target = basis.requested.notebook
            if course and target and (accepted or course_questions):
                # 按事件追加顺序锁课、空间，防止模型等待期间移出或停用的母题继续供题、入库。
                for key in (("course", course), ("learning_space", basis.scope_id)):
                    locked[key] = await lock_scope_sequence(db, *key)
                original = await authorized_original(
                    db, basis.scope_id, course, target, self.authorize_notebook
                )
                if not original or original.content.card() != basis.similar_source:
                    accepted.clear()
                    course_questions.clear()
            prepared, result, versions = await self._prepare(
                basis,
                execution,
                identities,
                check_candidate,
                now,
                course_questions,
                accepted,
                bank_review,
                reviews,
                generation_candidate,
                incomplete,
            )
            for instance in identities:
                await validate_instance(db, domain, instance)
            scopes = {(draft.scope_kind, draft.scope_id) for draft in prepared.drafts}
            sequences = {
                key: locked[key] if key in locked else await lock_scope_sequence(db, *key)
                for key in sorted(scopes, key=lambda value: (value[0], str(value[1])))
            }
            for event in await self.events.append(
                db,
                prepared.access,
                prepared,
                commit_id=uuid4(),
                expected_seq=sequences,
                correlation_id=trigger,
            ):
                if instance := versions.get(event.draft.event_id):
                    # 题目版本事件投影实例表。
                    await project_instance(db, event, instance)
                elif event.draft.event_type == bank_facts.EVENT:
                    await bank_facts.project(db, event)
                else:
                    # 其余为供题批次/检查事件。
                    await supply_facts.project(db, event)
            await commands.complete(db, self.registry, run, result)

    async def _prepare(
        self,
        basis: Basis,
        work: Execution,
        new: list[TaskInstance],
        check_candidate: UUID,
        now: datetime,
        course_questions: list[GeneratedQuestion] | None = None,
        bank: list[tuple[BankSupplyUnit, QuestionCheck]] | None = None,
        bank_review: list[UUID] | None = None,
        reviews: dict[int, QuestionCheck] | None = None,
        generation_candidate: UUID | None = None,
        incomplete: bool = False,
    ) -> tuple[PreparedEvents, Ref, dict[UUID, InstanceVersion]]:
        trigger, scope, domain = basis.trigger_event_id, basis.scope_id, work.scope_id
        requested = basis.requested
        input_id = UUID(work.input_ref.id)
        input_ref = reference("supply_input", input_id)
        check_records: list[FactRecord] = []
        items = list(basis.existing)
        drafts: list[EventDraft] = []
        versions: dict[UUID, InstanceVersion] = {}
        for unit, checked in bank or []:
            prompt = unit.question_text()
            item, artifact = freeze_question(
                requested,
                trigger,
                input_ref,
                unit.item_id,
                unit.item_version,
                unit.unit_key,
                question_snapshot(basis.task, unit.title, prompt, unit.answer_basis).model_copy(
                    update={
                        "card": unit.card,
                        "answer_key": unit.answer_key,
                        "unit_bases": unit.unit_bases,
                    }
                ),
                prompt,
                unit.answer_basis,
                bool(requested.claim_aspects and unit.answer_basis),
                now,
                reviewed_by=bank_review[(checked.question_number - 1) // BANK_WINDOW]
                if bank_review
                else None,
                review={
                    **review_snapshot(basis, checked, prompt, unit.card),
                    "original_check": str(unit.original_check) if unit.original_check else None,
                },
                solution=unit.solution,
            )
            items.append(item)
            check_records.append(record(analysis_facts.ARTIFACT, artifact.artifact_id, artifact))
        # 本次供题与待核验题库记录同时提交；后续选题只读取人工核验过的版本。
        for number, proposal in enumerate(course_questions or [], 1):
            assert requested.course_id is not None
            identity = uuid5(trigger, f"generated-question:{number}")
            # 使用与复用相同的题卡。整题展示全部小问，不把独立小问伪装成前置依赖。
            content = proposal.content(identity, use_check_id(trigger, identity, 1, "whole"))
            fixed = question_snapshot(
                basis.task, proposal.title, proposal.statement, proposal.answer_basis
            ).model_copy(
                update={
                    "card": content.card(),
                    "answer_key": {u.key: u.answer_key for u in content.units},
                    "unit_bases": {u.key: u.answer_basis for u in content.units},
                }
            )
            item, artifact = freeze_question(
                requested,
                trigger,
                input_ref,
                identity,
                1,
                "whole",
                fixed,
                proposal.statement,
                proposal.answer_basis,
                bool(requested.claim_aspects),
                now,
                generated_by=generation_candidate or check_candidate,
                reviewed_by=check_candidate,
                review=review_snapshot(basis, reviews[id(proposal)], proposal.statement, fixed.card)
                if reviews
                else None,
                solution=proposal.method_body,
            )
            artifact.payload["bank_content"] = content.model_dump(mode="json")
            if origin := requested.notebook:
                artifact.payload["derivation"] = {
                    "item_id": str(origin.item_id),
                    "version": origin.version,
                    "purpose": origin.action,
                    "question_type": requested.question_type,
                }
            artifact.payload["purpose"] = requested.purpose
            artifact.payload["task_name"] = basis.task_text.get("name")
            items.append(item)
            check_records.append(record(analysis_facts.ARTIFACT, artifact.artifact_id, artifact))
            change = bank_facts.BankChange(
                course_id=requested.course_id,
                domain_id=domain,
                item_id=identity,
                revision=1,
                version=1,
                selected_version=None,
                status="draft",
                action="create",
                change_note="本次供题自动收录，待管理员核验后复用",
                actor=ACTOR,
                link=None,
                content=content,
            )
            drafts.append(bank_facts.change_event(trigger, change))
        for number, question in enumerate(new, 1):
            # 为每道新题生成检查产物、实例事件与供题条目。
            identity = uuid5(trigger, f"generated-question:{number}")
            check_id = uuid5(trigger, f"generated-check:{number}")
            check_ref = reference("use_check", check_id)
            method = question.reference_solutions[0]
            artifact = analysis_facts.AnalysisArtifact(
                artifact_id=check_id,
                domain_id=domain,
                kind="use_check",
                input_ref=input_ref,
                definition_refs=[requested.target, *requested.allowed_method_refs],
                payload={"ai_candidate_ref": str(check_candidate), "result": "passed"},
                rule_ref=Ref(owner="domain", type="rule", id="generated_supply_quality", version=1),
                model_call_ref=None,
                command_ref=requested.request_ref,
                created_at=now,
            )
            check_records.append(record(analysis_facts.ARTIFACT, check_id, artifact))
            event, instance = instance_event(
                domain,
                identity,
                None,
                question,
                ACTOR,
                trigger,
                "供题通过独立检查",
                "create",
                [check_ref],
            )
            drafts.append(event)
            versions[event.event_id] = instance
            fixed = Ref(
                owner="domain", type="task_instance", id=str(identity), version=instance.version
            )
            items.append(
                SuppliedTask(
                    task_instance_ref=fixed,
                    content_ref=fixed.model_copy(update={"path": "/statement"}),
                    reference_solution_refs=[
                        Ref(
                            owner="domain",
                            type="reference_solution",
                            id=str(method.reference_id),
                            version=instance.version,
                        )
                    ],
                    matched_method_refs=[
                        Ref(
                            owner="domain",
                            type="solution",
                            id=str(method.solution_ref.object_id),
                            version=method.solution_ref.version,
                        )
                    ],
                    use_check_ref=check_ref,
                    source="generated",
                )
            )
        if check_records:
            # 有生成检查时，先落检查事件。
            validated = supply_facts.SupplyPrepared(
                trigger_event_id=trigger,
                input_artifact_ref=input_ref,
                use_check_refs=[item.use_check_ref for item in items[len(basis.existing) :]],
                records=check_records,
            )
            drafts.insert(
                0,
                EventDraft(
                    uuid4(),
                    supply_facts.CHECKED,
                    1,
                    "learning_space",
                    scope,
                    input_ref,
                    validated.model_dump(mode="json"),
                    None,
                    causation_event_id=trigger,
                ),
            )
        batch_id, event_id = uuid5(trigger, "task-supply-batch"), uuid4()
        result = reference("supply_batch", batch_id)
        if requested.purpose == "assessment" and requested.count == 1 and len(items) > 1:
            alternatives = [
                SuppliedCandidate.model_validate(item.model_dump(exclude={"alternative_refs"}))
                for item in items[1:]
            ]
            items = [items[0].model_copy(update={"alternative_refs": alternatives})]
        still_missing = max(0, requested.count - len(items))
        missing = (
            [
                UnfilledSupply(
                    count=still_missing,
                    condition=requested.assessment_constraints,
                    reason="retrieval_incomplete" if incomplete else "no_eligible_instance",
                    retryable=True,
                )
            ]
            if still_missing
            else []  # 凑满数量则无缺口
        )
        projection = supply_facts.SupplyBatch(
            batch_id=batch_id,
            trigger_event_id=trigger,
            scope_id=scope,
            input_artifact_id=input_id,
            items=items,
            unfilled=missing,
            completed_event_id=event_id,
            created_at=now,
        )
        completed = DomainTaskSupplyCompleted(
            trigger_event_id=trigger,
            supply_batch_ref=result,
            result_ref=result,
            records=[record(supply_facts.BATCH, batch_id, projection)],
        )
        drafts.append(
            EventDraft(
                event_id,
                COMPLETED,
                1,
                "learning_space",
                scope,
                result,
                completed.model_dump(mode="json"),
                None,
                causation_event_id=trigger,
            )
        )
        access = ProducerAccess(
            "domain",
            ACTOR,
            frozenset((item.scope_kind, item.scope_id) for item in drafts),
            frozenset({trigger}),
        )
        prepared = await self.attachments.prepare(self.events, access, tuple(drafts))
        return prepared, result, versions
