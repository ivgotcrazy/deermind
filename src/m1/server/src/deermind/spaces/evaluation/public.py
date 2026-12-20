"""评价定义及其管理合同。"""

from datetime import datetime
from decimal import Decimal
from typing import Annotated, Literal, Protocol
from uuid import UUID

from deermind.abstractions.event_reading import EventPartRef
from deermind.abstractions.events import FactModel, Ref
from deermind.foundation.system.files.uploads import JsonUUID
from deermind.foundation.system.public.errors import Issue
from deermind.product.public.materials import RequestId, Revision
from deermind.spaces.domain.public import SolutionRef, TaskRef
from pydantic import Field, JsonValue, StringConstraints

MANAGE_CLAIM = "evaluation.manage_claim"
STANDARD_ASPECTS = {
    "independent": "独立",
    "understanding": "理解",
    "transfer": "迁移",
    "retention": "保持",
}
type Title = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=160)]
type Explanation = Annotated[
    str, StringConstraints(strip_whitespace=True, min_length=1, max_length=4096)
]
type AspectCode = Annotated[str, StringConstraints(pattern=r"^[a-z][a-z0-9_]{0,63}$")]


class ClaimRef(FactModel):
    claim_id: JsonUUID
    revision: Revision


class AspectDefinition(FactModel):
    code: AspectCode
    label: Title
    description: Explanation
    change_reason: Explanation | None = None


# 分别给出通过、未通过和无法判断的依据，核验时须定位实际使用的引文。
class CriterionFields(FactModel):
    title: Title
    required_inputs: list[Explanation]
    judgement_basis: Explanation
    pass_description: Explanation
    fail_description: Explanation
    unknown_description: Explanation


class CriterionDraft(CriterionFields):
    criterion_id: JsonUUID | None = None


class ExecutionCriterion(CriterionFields):
    criterion_id: JsonUUID


# 目标选取某方面时可提供条件值，按该方面声明的条件模式及默认值解析。
class AspectRule(FactModel):
    aspect_code: AspectCode
    criterion_ids: list[JsonUUID] = Field(default_factory=list[JsonUUID])
    judgement_basis: Explanation
    evidence_requirements: list[Explanation]
    condition_schema: dict[str, JsonValue]
    default_values: dict[str, JsonValue]


class MethodDefinition(FactModel):
    method_ref: SolutionRef
    criterion_ids: list[JsonUUID]
    aspect_rules: list[AspectRule]


# 一份 Claim 修订固定任务版本、各方法使用的判据和方面规则。
class ClaimDefinition(FactModel):
    derivation_version: Literal[1] | None = None
    domain_id: JsonUUID
    task_ref: TaskRef
    title: Title
    description: Explanation
    aspects: list[AspectDefinition] = Field(min_length=1)
    criteria: list[ExecutionCriterion]
    methods: list[MethodDefinition]
    aspect_rules: list[AspectRule] = Field(default_factory=list[AspectRule])


class CreateClaim(FactModel):
    request_id: RequestId
    action: Literal["create_claim"]
    domain_id: JsonUUID
    task_ref: TaskRef
    title: Title
    description: Explanation
    aspects: list[AspectDefinition] = Field(min_length=1)


class ReviseClaim(FactModel):
    request_id: RequestId
    domain_id: JsonUUID
    task_ref: TaskRef
    claim_id: JsonUUID
    expected_revision: Revision


class SaveClaim(ReviseClaim):
    action: Literal["save_claim"]
    title: Title
    description: Explanation
    aspects: list[AspectDefinition] = Field(min_length=1)


class SaveCriterion(ReviseClaim):
    action: Literal["save_criterion"]
    criterion: CriterionDraft


class SetMethodCriteria(ReviseClaim):
    action: Literal["set_method_criteria"]
    method_ref: SolutionRef
    criterion_ids: list[JsonUUID]


class SaveAspectRule(ReviseClaim):
    action: Literal["save_aspect_rule"]
    method_ref: SolutionRef
    rule: AspectRule


class RemoveCriterion(ReviseClaim):
    action: Literal["remove_criterion"]
    criterion_id: JsonUUID


type ClaimCommand = Annotated[
    CreateClaim | SaveClaim | SaveCriterion | SetMethodCriteria | SaveAspectRule | RemoveCriterion,
    Field(discriminator="action"),
]


class ClaimRow(FactModel):
    claim_ref: ClaimRef
    task_ref: TaskRef
    title: str
    gaps: list[Issue]


class ClaimList(FactModel):
    items: list[ClaimRow]
    next_cursor: str | None


class ClaimView(FactModel):
    claim_ref: ClaimRef
    definition: ClaimDefinition
    gaps: list[Issue]


class ClaimDetail(FactModel):
    claim: ClaimView


class ClaimResult(FactModel):
    claim_ref: ClaimRef
    changed: bool
    gaps: list[Issue]
    affected_method_refs: list[SolutionRef]


class ClaimReceipt(FactModel):
    request_ref: UUID
    result: ClaimResult


class ClaimService(Protocol):
    """按任务版本维护 Claim 和方法判据的完整修订。"""

    async def list_claims(
        self,
        principal: UUID,
        domain_id: UUID,
        task_id: UUID | None,
        name: str,
        cursor: str | None,
        limit: int,
    ) -> ClaimList: ...

    async def detail(self, claim_id: UUID, revision: int | None) -> ClaimDetail:
        """返回指定修订的定义与缺口，省略修订号时读取当前版本。"""
        ...

    async def save(self, principal: UUID, command: ClaimCommand) -> ClaimReceipt: ...


type Attainment = Literal["met", "needs_strengthening", "unknown"]
type Readiness = Literal["ready", "unprepared"]


# readiness 描述定义是否就绪，attainment 描述在该定义下观察到的达成程度。
class Decision(FactModel):
    readiness: Readiness
    attainment: Attainment | None
    reasons: list[str]


class AspectDecision(Decision):
    aspect_code: str
    p_obs: Decimal | None
    evidence_refs: list[Ref]
    last_observed_at: datetime | None = None
    current_probability: Decimal | None = None
    retest_due: bool = False


class MethodDecision(Decision):
    method_ref: SolutionRef
    aspects: list[AspectDecision]


class ItemDecision(Decision):
    item_id: UUID
    claim_ref: ClaimRef
    method_mode: Literal["specified", "any_one", "each"] | None = None
    aspects: list[AspectDecision] = Field(default_factory=list[AspectDecision])
    methods: list[MethodDecision]
    current_probability: Decimal | None = None


class GoalDecision(Decision):
    items: list[ItemDecision]


# 计算结果保留触发与目标依据，current_state_applied 单独标明是否更新当前态。
class GoalEvaluation(FactModel):
    goal_evaluation_id: UUID
    scope_id: UUID
    trigger_event_id: UUID
    input_ref: UUID
    target_basis_ref: UUID
    result: GoalDecision
    previous_current_ref: UUID | None
    current_state_applied: bool
    created_at: datetime


class EvidenceSummary(FactModel):
    task_title: str
    claim_id: UUID
    claim_revision: int
    method_id: UUID | None
    method_version: int | None
    evidence_ref: Ref
    occurred_at: datetime | None
    source_activity: Literal["detection", "answer", "teaching"] | None
    timed_event_id: UUID | None
    aspect_code: str
    qualification: str
    verdict: str | None
    reason: str
    source_event_refs: list[UUID]


class EvidenceQuote(FactModel):
    ref: EventPartRef
    quote: str


# p_obs 随观测更新，p_current 还可来自教学机会预测，回查时保留算法与参数引用。
class BeliefChange(FactModel):
    update_kind: Literal["observation", "learning_transition"]
    p_obs_before: float | None = None
    p_obs_after: float | None = None
    p_current_before: float
    p_current_after: float
    parameter_ref: str
    algorithm_ref: str


class ItemUseReview(FactModel):
    title: str
    prompt: str
    generated: bool
    reason: str
    coverage: dict[str, str]


class EvidenceView(FactModel):
    use_review: ItemUseReview | None = None
    task_instance_ref: Ref | None = None
    task_use_ref: Ref | None = None
    evidence_id: UUID
    activity_ref: Ref | None = None
    occurred_at: datetime | None = None
    aspect_code: str
    qualification: str
    verdict: str | None = None
    reason: str
    reason_codes: list[str]
    source_refs: list[EventPartRef]
    source_spans: list[EvidenceQuote]
    belief_change: BeliefChange | None = None


class BeliefView(FactModel):
    p_obs: float | None = None
    p_current: float
    last_observed_at: datetime | None = None
    belief_revision_ref: Ref | None = None
    observation_status: Literal["observed", "unknown"]
    unknown_reasons: list[str]


class SourceExcerpt(FactModel):
    event_id: UUID
    content: list[JsonValue]


class BasisView(FactModel):
    view: Literal["target", "belief", "evidence", "event", "processing"]
    basis_ref: Ref | None = None
    items: list[EvidenceSummary] | None = None
    next_cursor: str | None = None
    evidence: EvidenceView | None = None
    source: SourceExcerpt | None = None
    belief: BeliefView | None = None
    processing: Literal["not_found", "pending", "completed", "failed"] | None = None


class EvaluationBasisService(Protocol):
    """在调用方获准读取的学习空间内，按正式结果或源事件回溯证据。"""

    async def reference_counts(self, scope: UUID, events: list[UUID]) -> dict[str, int]: ...

    async def update_details(self, scope: UUID, event: UUID) -> list[dict[str, JsonValue]]: ...

    async def target(
        self,
        scope: UUID,
        identity: UUID,
        item: UUID,
        after: UUID | None,
        limit: int,
        method_id: UUID | None = None,
        method_version: int | None = None,
        aspect_code: str | None = None,
    ) -> BasisView:
        """只展开固定目标结果中所选目标项及方法、方面所引用的证据。"""
        ...

    async def evidence(
        self, scope: UUID, identity: UUID, origin: UUID | None, *, include_use_review: bool = False
    ) -> BasisView: ...

    async def from_event(
        self, scope: UUID, event: UUID, after: UUID | None, limit: int
    ) -> BasisView: ...

    async def belief(
        self,
        scope: UUID,
        snapshot: UUID,
        claim: UUID,
        revision: int,
        method: UUID | None,
        version: int | None,
        aspect: str,
        after: UUID | None,
        limit: int,
    ) -> BasisView:
        """沿掌握快照中指定的 Claim、方法版本与方面回溯观测依据。"""
        ...

    async def processing(self, scope: UUID, trigger: UUID) -> BasisView:
        """查询指定触发事件的评价处理状态，供区分在办与已有结果。"""
        ...


class EvidenceRule(FactModel):
    aspect: Literal["independent", "understanding", "transfer", "retention"]
    evidence: Explanation


class PerformanceStandard(FactModel):
    pass_description: Explanation
    fail_description: Explanation
    unknown_description: Explanation
    aspects: list[EvidenceRule]


class MethodStandard(PerformanceStandard):
    method_id: JsonUUID


class TaskStandard(FactModel):
    task_id: JsonUUID
    title: Title
    description: Explanation
    performance: PerformanceStandard | None = None
    methods: list[MethodStandard] = Field(default_factory=list[MethodStandard])


class AssessmentBatch(FactModel):
    claims: list[TaskStandard]


# 整套标准绑定一个教材提炼版本，发布后才能按该套标准选择 Claim。
class AssessmentModel(AssessmentBatch):
    derivation_version: Literal[1] | None = None
    model_id: UUID
    extraction_id: UUID
    name: Title
    number: int
    revision: int
    status: Literal["draft", "published"]
    created_at: datetime


class AssessmentCommand(FactModel):
    request_id: str = Field(min_length=1, max_length=128)
    revision: int = Field(ge=1)
    action: Literal["save", "publish"]
    claims: list[TaskStandard] | None = None
