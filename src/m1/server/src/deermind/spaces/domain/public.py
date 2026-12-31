"""领域管理的公开模型和应用端口。"""

from datetime import datetime
from typing import TYPE_CHECKING, Annotated, Literal, Protocol, cast
from uuid import UUID

from pydantic import (
    Discriminator,
    Field,
    JsonValue,
    StringConstraints,
    Tag,
    field_validator,
    model_validator,
)

from deermind.abstractions.encoding import canonical_json
from deermind.abstractions.events import FactModel, Ref
from deermind.abstractions.question import (
    AnswerValue,
    QuestionType,
    ResponseItem,
    ResponseOption,
    check_responses,
    question_type,
)
from deermind.foundation.system.public.errors import Issue
from deermind.foundation.system.public.receipts import ReceiptQuery, ReceiptView
from deermind.product.public.authentication import SessionView
from deermind.spaces.domain.rich_content import RichContent, SourceRef, invalid, paragraph

if TYPE_CHECKING:
    from deermind.spaces.domain.item_bank.public import MaterialBank

__all__ = [
    "AnswerValue",
    "QuestionType",
    "ResponseItem",
    "ResponseOption",
    "SAVE_ACTION",
    "CreateDomainRequest",
    "CreateDomainResponse",
    "CreateDomainResult",
    "DomainContentRef",
    "DomainDefinition",
    "DomainDetail",
    "DomainList",
    "DomainRef",
    "DomainRow",
    "DomainService",
    "BookDomainService",
    "paragraph",
    "DomainView",
    "NonBlank",
    "RichContent",
    "SourceRef",
]

SAVE_ACTION = "domain.save_definition"
CONFIRM_PATH_ACTION = "domain.confirm_kc_path"

type NonBlank = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1)]
type RequestId = Annotated[str, Field(min_length=1, max_length=128)]
type Version = Annotated[int, Field(ge=1, le=2**63 - 1)]
type JsonUuid = Annotated[UUID, Field(strict=False)]
type MemberKind = Literal["kc", "task", "solution"]
type IntakeKind = Literal["kc", "task_instance", "reference"]


class IntakeView(FactModel):
    item_ref: Ref
    kind: IntakeKind
    title: str
    state: Literal["pending", "completed", "removed"]
    parent_ref: Ref | None
    result_ref: Ref | None


class IntakeList(FactModel):
    items: list[IntakeView]
    next_cursor: str | None
    read_token: str


class IntakeDetail(FactModel):
    item: IntakeView


class DomainIntakeQueries(Protocol):
    """在指定领域内回读待办及其教材来源。"""

    async def list_items(
        self,
        domain_id: UUID,
        kind: IntakeKind | None,
        cursor: str | None,
        limit: int,
        reader_id: UUID,
    ) -> IntakeList: ...

    async def detail(self, domain_id: UUID, item_id: UUID) -> IntakeDetail: ...

    async def find_material_parent(
        self,
        domain_id: UUID,
        import_id: UUID,
        candidate_id: UUID,
        revision: int,
    ) -> IntakeDetail:
        """按导入、候选及修订找到尚未移除的题目待办，供题内参考绑定父题。"""
        ...


# 领域、知识成分、任务与解法各有类型标签，读取关系时同时核对对象身份和版本。
class DomainRef(FactModel):
    kind: Literal["domain"] = "domain"
    object_id: JsonUuid


class KnowledgeRef(FactModel):
    kind: Literal["kc"]
    object_id: JsonUuid
    version: Version


class TaskRef(FactModel):
    kind: Literal["task"]
    object_id: JsonUuid
    version: Version


class CompletionRequirement(FactModel):
    id: NonBlank
    text: NonBlank


class UnderstandingRequirements(FactModel):
    goal: Annotated[NonBlank, Field(max_length=4096)]
    requirements: list[CompletionRequirement] = Field(min_length=1)

    @model_validator(mode="after")
    def validate_items(self) -> "UnderstandingRequirements":
        import re

        ids = {item.id for item in self.requirements}
        if (
            len(ids) != len(self.requirements)
            or any(not re.fullmatch(r"understanding\.[1-9][0-9]*", key) for key in ids)
            or len({item.text.strip() for item in self.requirements}) != len(ids)
        ):
            raise ValueError("理解要求须使用独立编号 understanding.1 等，编号和内容不能重复。")
        return self


class TransferRequirements(FactModel):
    enabled: bool
    constraint: Annotated[NonBlank, Field(max_length=4096)] | None

    @model_validator(mode="after")
    def check_disabled(self) -> "TransferRequirements":
        if not self.enabled and self.constraint is not None:
            raise ValueError("关闭迁移时不能同时保留迁移约束。")
        return self


class TaskAssessmentRequirements(FactModel):
    """独立适用于所有任务，保持驱动复测；只有两项专项要求随任务而变化。"""

    # 旧版字符串仅用于回读，发布入口要求结构化定义。
    understanding: UnderstandingRequirements | NonBlank | None
    transfer: TransferRequirements | NonBlank | None

    def transfer_enabled(self) -> bool:
        return (
            self.transfer.enabled
            if isinstance(self.transfer, TransferRequirements)
            else self.transfer is not None
        )

    def understanding_text(self) -> str | None:
        value = self.understanding
        if isinstance(value, UnderstandingRequirements):
            return "；".join([value.goal, *(r.text for r in value.requirements)])
        return value

    def transfer_text(self) -> str | None:
        if isinstance(self.transfer, TransferRequirements):
            if not self.transfer.enabled:
                return None
            return self.transfer.constraint or "在本课程范围内改变应用条件，仍满足全部完成要求"
        return self.transfer

    def assessed_aspects(self) -> set[str]:
        codes = {"independent"}
        if self.understanding is not None:
            codes.add("understanding")
        if self.transfer_enabled():
            codes.add("transfer")
        return codes


def check_requirement_coverage(
    requirements: list[CompletionRequirement], covered: list[str], rationale: str, can_assess: bool
) -> None:
    """允许查阅旧版本；有明细要求的任务必须能从每条新关联回查覆盖。"""
    if not requirements and not covered:
        return
    expected = {r.id for r in requirements}
    if (
        not covered
        or len(set(covered)) != len(covered)
        or not set(covered) <= expected
        or not rationale.strip()
        or (can_assess and set(covered) != expected)
    ):
        raise ValueError("请标明本题实际覆盖的完成要求和依据。评价整个任务需覆盖全部要求。")


class BankTaskAssignment(FactModel):
    """模型草稿用局部 Task 键固定一道题的修订及可单独判定的设问。"""

    task_key: NonBlank
    item_id: JsonUuid
    item_version: Version
    unit_key: NonBlank
    can_assess: bool
    requirement_ids: list[NonBlank] = Field(default_factory=list[str])
    rationale: str = ""
    origin: Literal["automatic", "manual"] = "manual"


class SolutionRef(FactModel):
    kind: Literal["solution"]
    object_id: JsonUuid
    version: Version


type MemberRef = KnowledgeRef | TaskRef | SolutionRef
type ObjectRef = DomainRef | MemberRef


def definition_content(content: RichContent | None, title: str) -> RichContent | None:
    """可选的领域正文须使用定义角色，管理入口尚未授权外部来源。"""
    if content is None:
        # 可空字段直接放行。
        return None
    if content.role != "definition":
        invalid(title, ("role",), "此字段只能使用定义正文。")
    if content.source_refs:
        # 定义入口暂不允许挂外部来源。
        invalid(title, ("source_refs",), "此入口暂未提供外部来源授权。")
    return content


class DomainDefinition(FactModel):
    """拥有名称及可选的说明和覆盖范围。"""

    name: NonBlank
    remark: str = Field(default="", max_length=500)
    coverage: RichContent | None = None
    description: RichContent | None = None

    @field_validator("coverage", "description")
    @classmethod
    def validate_content(cls, content: RichContent | None) -> RichContent | None:
        return definition_content(content, cls.__name__)


class KnowledgeComponent(FactModel):
    """含义与适用条件为必填，例子可单独补充。"""

    name: NonBlank
    definition: RichContent
    applicability: RichContent
    examples: RichContent | None = None
    non_examples: RichContent | None = None

    @field_validator("definition", "applicability", "examples", "non_examples")
    @classmethod
    def validate_content(cls, content: RichContent | None) -> RichContent | None:
        if content is not None and not content.blocks:
            # 非空定义不得留空正文块。
            invalid(cls.__name__, ("blocks",), "请提供正文。")
        return definition_content(content, cls.__name__)


# 任务先导可对整个任务或所选方法生效，回读依赖时沿固定版本筛选。
class Prerequisite(FactModel):
    task_ref: TaskRef
    reason: NonBlank
    applies_to: Literal["all", "specified"]
    method_refs: list[SolutionRef] = Field(default_factory=list[SolutionRef])


class MethodDependency(FactModel):
    task_ref: TaskRef
    reason: NonBlank


class RelatedKnowledge(FactModel):
    """仅用于讲解和学习建议，评价归属由直接考查的知识确定。"""

    knowledge_ref: KnowledgeRef
    reason: NonBlank


class TaskDefinition(FactModel):
    """可保存未填齐的定义；就绪要求与个人评价独立。"""

    name: NonBlank
    assessment_basis: Literal["methods", "task_requirements"] = "methods"
    task_type: Literal["knowledge_understanding", "knowledge_application"] | None = None
    knowledge_ref: KnowledgeRef | None = None
    related_knowledge: list[RelatedKnowledge] = Field(default_factory=list[RelatedKnowledge])
    responsibility: RichContent | None = None
    expected_output: RichContent | None = None
    completion_conditions: RichContent | None = None
    capability_requirements: list[CompletionRequirement] = Field(
        default_factory=list[CompletionRequirement]
    )
    assessment_requirements: TaskAssessmentRequirements | None = None
    applicability: RichContent | None = None
    boundaries: RichContent | None = None
    method_refs: list[SolutionRef] = Field(default_factory=list[SolutionRef])
    prerequisites: list[Prerequisite] = Field(default_factory=list[Prerequisite])

    @model_validator(mode="after")
    def task_level_requirements(self) -> "TaskDefinition":
        if self.assessment_basis == "task_requirements" and (
            self.method_refs
            or any(p.applies_to != "all" or p.method_refs for p in self.prerequisites)
        ):
            raise ValueError("能力任务只登记任务级先修，具体解法须归属题目。")
        return self

    @field_validator(
        "responsibility", "expected_output", "completion_conditions", "applicability", "boundaries"
    )
    @classmethod
    def validate_content(cls, content: RichContent | None) -> RichContent | None:
        if content is not None and not any(
            block.type != "paragraph"
            or any(span.type != "text" or span.text.strip() for span in block.payload.spans)
            for block in content.blocks
        ):
            # 所有段落都是空文本时，视为未填。
            invalid(cls.__name__, ("blocks",), "请提供正文，未填项请留空。")
        return definition_content(content, cls.__name__)


def task_gaps(content: TaskDefinition) -> list[Issue]:
    """汇总任务定义尚缺的教学字段，供保存和课程检查分别呈现。"""
    fields = [
        ("responsibility", content.responsibility, "认知责任"),
    ]
    if content.assessment_basis == "methods":
        fields.extend(
            [
                ("expected_output", content.expected_output, "预期表现"),
                ("completion_conditions", content.completion_conditions, "完成条件"),
                ("applicability", content.applicability, "适用条件"),
                ("boundaries", content.boundaries, "适用边界"),
            ]
        )
    gaps = [
        Issue(code="missing_content", path=f"/{field}", message=f"请补充{label}。")
        for field, value, label in fields
        if value is None
    ]
    if content.assessment_basis == "task_requirements" and not content.capability_requirements:
        gaps.append(
            Issue(
                code="missing_content", path="/capability_requirements", message="请补充能力要求。"
            )
        )
    if content.assessment_basis == "task_requirements" and content.assessment_requirements is None:
        gaps.append(
            Issue(
                code="missing_content",
                path="/assessment_requirements",
                message="请分别注明理解与迁移的专项要求或明确不单独评价。",
            )
        )
    if content.assessment_basis == "methods" and not content.method_refs:
        # 任务未关联任何方法，记缺口。
        gaps.append(Issue(code="missing_methods", path="/method_refs", message="尚未关联方法。"))
    return gaps


class SolutionDefinition(FactModel):
    """方法描述本层思路、依据、适用条件和关键过程。"""

    name: NonBlank
    dependencies: list[MethodDependency] | None = None
    approach: RichContent | None = None
    rationale: RichContent | None = None
    applicability: RichContent | None = None
    key_process: RichContent | None = None
    kc_refs: list[KnowledgeRef] = Field(default_factory=list[KnowledgeRef])

    @field_validator("approach", "rationale", "applicability", "key_process")
    @classmethod
    def validate_content(cls, content: RichContent | None) -> RichContent | None:
        if content is not None and not content.blocks:
            invalid(cls.__name__, ("blocks",), "请提供正文，未填项请留空。")
        return definition_content(content, cls.__name__)


def solution_gaps(content: SolutionDefinition) -> list[Issue]:
    """汇总解法内容和知识依赖中的缺口，供课程按用途判定就绪。"""
    fields = (
        ("approach", content.approach, "方法思路"),
        ("rationale", content.rationale, "方法依据"),
        ("applicability", content.applicability, "适用条件"),
        ("key_process", content.key_process, "关键过程"),
    )
    gaps = [
        Issue(code="missing_content", path=f"/{field}", message=f"请补充{label}。")
        for field, value, label in fields
        if value is None
    ]
    if content.dependencies is None and not content.kc_refs:
        # 方法未关联知识成分，记缺口。
        gaps.append(Issue(code="missing_knowledge", path="/kc_refs", message="尚未关联知识成分。"))
    return gaps


type DefinitionContent = DomainDefinition | KnowledgeComponent | TaskDefinition | SolutionDefinition


class DomainContentRef(FactModel):
    owner: Literal["domain"] = "domain"
    object_ref: DomainRef
    path: Literal[""] = ""


class CreateDomainRequest(FactModel):
    request_id: RequestId
    object_kind: Literal["domain"]
    action: Literal["create"]
    definition: DomainDefinition
    change_note: NonBlank


class DeleteDomainRequest(FactModel):
    request_id: RequestId
    object_kind: Literal["domain"]
    action: Literal["soft_delete"]
    object_ref: DomainRef
    change_note: NonBlank


class _KnowledgeRequest(FactModel):
    request_id: RequestId
    object_kind: Literal["kc"]
    change_note: NonBlank


class CreateKnowledgeRequest(_KnowledgeRequest):
    action: Literal["create"]
    domain_id: JsonUuid
    definition: KnowledgeComponent


class UpdateKnowledgeRequest(_KnowledgeRequest):
    action: Literal["update"]
    object_ref: KnowledgeRef
    expected_version: Version
    definition: KnowledgeComponent


class DeleteKnowledgeRequest(_KnowledgeRequest):
    action: Literal["soft_delete"]
    object_ref: KnowledgeRef
    expected_version: Version


class _TaskRequest(FactModel):
    request_id: RequestId
    object_kind: Literal["task"]
    change_note: NonBlank


# 任务与解法的新建可引用分析候选，服务端在持锁保存时核对该候选。
class CreateTaskRequest(_TaskRequest):
    action: Literal["create"]
    domain_id: JsonUuid
    definition: TaskDefinition
    candidate_ref: Ref | None = None


class UpdateTaskRequest(_TaskRequest):
    action: Literal["update"]
    object_ref: TaskRef
    expected_version: Version
    definition: TaskDefinition


class DeleteTaskRequest(_TaskRequest):
    action: Literal["soft_delete"]
    object_ref: TaskRef
    expected_version: Version


class _SolutionRequest(FactModel):
    request_id: RequestId
    object_kind: Literal["solution"]
    change_note: NonBlank


class CreateSolutionRequest(_SolutionRequest):
    action: Literal["create"]
    domain_id: JsonUuid
    definition: SolutionDefinition
    candidate_ref: Ref | None = None


class UpdateSolutionRequest(_SolutionRequest):
    action: Literal["update"]
    object_ref: SolutionRef
    expected_version: Version
    definition: SolutionDefinition


class DeleteSolutionRequest(_SolutionRequest):
    action: Literal["soft_delete"]
    object_ref: SolutionRef
    expected_version: Version


def save_variant(value: object) -> str | None:
    """同时以对象种类和动作定位唯一请求模型。"""
    if isinstance(value, dict):
        data = cast(dict[str, object], value)
        kind, action = data.get("object_kind"), data.get("action")
    else:
        kind, action = getattr(value, "object_kind", None), getattr(value, "action", None)
    if isinstance(kind, str) and isinstance(action, str):
        # 种类+动作拼成判别标签。
        return f"{kind}.{action}"
    return None


type SaveRequest = Annotated[
    Annotated[CreateDomainRequest, Tag("domain.create")]
    | Annotated[DeleteDomainRequest, Tag("domain.soft_delete")]
    | Annotated[CreateKnowledgeRequest, Tag("kc.create")]
    | Annotated[UpdateKnowledgeRequest, Tag("kc.update")]
    | Annotated[DeleteKnowledgeRequest, Tag("kc.soft_delete")]
    | Annotated[CreateTaskRequest, Tag("task.create")]
    | Annotated[UpdateTaskRequest, Tag("task.update")]
    | Annotated[DeleteTaskRequest, Tag("task.soft_delete")]
    | Annotated[CreateSolutionRequest, Tag("solution.create")]
    | Annotated[UpdateSolutionRequest, Tag("solution.update")]
    | Annotated[DeleteSolutionRequest, Tag("solution.soft_delete")],
    Discriminator(save_variant),
]


class CreateDomainResult(FactModel):
    object_ref: DomainRef
    content_ref: DomainContentRef
    gaps: list[Issue] = Field(default_factory=list[Issue])


class KnowledgeContentRef(FactModel):
    owner: Literal["domain"] = "domain"
    object_ref: KnowledgeRef
    path: Literal[""] = ""


class SaveKnowledgeResult(FactModel):
    object_ref: KnowledgeRef
    content_ref: KnowledgeContentRef
    gaps: list[Issue] = Field(default_factory=list[Issue])


class TaskContentRef(FactModel):
    owner: Literal["domain"] = "domain"
    object_ref: TaskRef
    path: Literal[""] = ""


class SaveTaskResult(FactModel):
    object_ref: TaskRef
    content_ref: TaskContentRef
    gaps: list[Issue]


class SolutionContentRef(FactModel):
    owner: Literal["domain"] = "domain"
    object_ref: SolutionRef
    path: Literal[""] = ""


class SaveSolutionResult(FactModel):
    object_ref: SolutionRef
    content_ref: SolutionContentRef
    gaps: list[Issue]


type SaveResult = CreateDomainResult | SaveKnowledgeResult | SaveTaskResult | SaveSolutionResult


class CreateDomainResponse(FactModel):
    request_ref: UUID
    result: SaveResult


class DomainRow(FactModel):
    created_at: datetime
    remark: str
    object_ref: DomainRef
    name: str
    description: None = None
    is_deleted: bool
    source_event_id: UUID


class DomainList(FactModel):
    items: list[DomainRow]


class DomainView(FactModel):
    created_at: datetime
    object_ref: DomainRef
    content: DomainDefinition
    content_ref: DomainContentRef
    is_identity_deleted: bool
    source_refs: list[Ref] = Field(default_factory=list[Ref])
    source_event_id: UUID
    gaps: list[Issue] = Field(default_factory=list[Issue])


class DomainDetail(FactModel):
    object: DomainView


class MemberRow(FactModel):
    object_ref: MemberRef
    name: str
    is_deleted: bool
    source_event_id: UUID


# read_token 固定目录修订和查询条件，条件或目录变化时须从头读取。
class MemberList(FactModel):
    items: list[MemberRow]
    next_cursor: str | None
    read_token: str


class KnowledgeView(FactModel):
    object_ref: KnowledgeRef
    content: KnowledgeComponent
    content_ref: KnowledgeContentRef
    is_identity_deleted: bool
    source_refs: list[Ref] = Field(default_factory=list[Ref])
    source_event_id: UUID
    gaps: list[Issue] = Field(default_factory=list[Issue])


class KnowledgeDetail(FactModel):
    object: KnowledgeView


class TaskView(FactModel):
    object_ref: TaskRef
    content: TaskDefinition
    content_ref: TaskContentRef
    is_identity_deleted: bool
    source_refs: list[Ref] = Field(default_factory=list[Ref])
    source_event_id: UUID
    gaps: list[Issue]


class TaskDetail(FactModel):
    object: TaskView


class SolutionView(FactModel):
    object_ref: SolutionRef
    content: SolutionDefinition
    content_ref: SolutionContentRef
    is_identity_deleted: bool
    source_refs: list[Ref] = Field(default_factory=list[Ref])
    source_event_id: UUID
    gaps: list[Issue]


class SolutionDetail(FactModel):
    object: SolutionView


type ObjectDetail = DomainDetail | KnowledgeDetail | TaskDetail | SolutionDetail


class KnowledgeUse(FactModel):
    method_ref: SolutionRef
    kc_ref: KnowledgeRef


class KnowledgeSources(FactModel):
    kc_id: UUID
    uses: list[KnowledgeUse]


# 确认绑定固定 KC、任务与解法，还须记录可观察表现及不能构成直接证据的情形。
class ConfirmKCPathRequest(FactModel):
    request_id: RequestId
    kc_ref: KnowledgeRef
    task_ref: TaskRef
    solution_ref: SolutionRef
    observable_behavior: NonBlank
    insufficient_examples: Annotated[list[NonBlank], Field(min_length=1)]
    not_direct_reason: NonBlank | None = None


class ConfirmKCPathResult(FactModel):
    confirmation_ref: Ref


class ConfirmKCPathResponse(FactModel):
    request_ref: UUID
    result: ConfirmKCPathResult


class KCPathView(FactModel):
    confirmation_ref: Ref
    basis_ref: Ref
    kc_ref: KnowledgeRef
    task_ref: TaskRef
    solution_ref: SolutionRef
    observable_behavior: str
    insufficient_examples: list[str]
    confirmed_by: Ref
    confirmed_at: datetime
    source_event_id: UUID


# 方法与知识的来源保留各自版本，解释时可据此追溯已确认的直接检验路径。
class TaskDependencies(FactModel):
    task_ref: TaskRef
    method_refs: list[SolutionRef]
    kc_refs: list[KnowledgeRef]
    kc_sources: list[KnowledgeSources]
    prerequisites: list[Prerequisite]
    gaps: list[Issue]
    kc_test_paths: list[KCPathView]


class DomainService(Protocol):
    """当前会话由入口核验，应用端口执行领域权限和范围判断。"""

    async def list_domains(self, session: SessionView) -> DomainList: ...

    async def list_members(
        self,
        session: SessionView,
        domain_id: UUID,
        name: str,
        cursor: str | None,
        limit: int,
        kinds: list[MemberKind] | None,
    ) -> MemberList:
        """按目录修订和筛选条件分页，目录变更时原游标失效。"""
        ...

    async def read_object(
        self,
        session: SessionView,
        domain_id: UUID,
        object_id: UUID,
        version: int | None = None,
    ) -> ObjectDetail:
        """指定版本时按领域回读该版本的正式内容。"""
        ...

    async def save_definition(
        self, session: SessionView, body: SaveRequest
    ) -> CreateDomainResponse:
        """保存领域或成员修订，同一请求编号重用时核对输入和原收据。"""
        ...

    async def read_dependencies(
        self,
        session: SessionView,
        domain_id: UUID,
        task_id: UUID,
        version: int,
        solution_ids: list[UUID] | None,
    ) -> TaskDependencies:
        """按固定任务版本返回先导条件及所选方法的知识来源。"""
        ...

    async def read_receipt(
        self, principal_id: UUID, session_id: UUID, query: ReceiptQuery
    ) -> ReceiptView[SaveResult]: ...

    async def confirm_kc_path(
        self, session: SessionView, domain_id: UUID, body: ConfirmKCPathRequest
    ) -> ConfirmKCPathResponse:
        """验证固定 Task、Solution 与 KC 的直接检验关系，保存核对依据。"""
        ...

    async def read_path_receipt(
        self, principal_id: UUID, session_id: UUID, query: ReceiptQuery
    ) -> ReceiptView[ConfirmKCPathResult]: ...


EXTRACT = "domain.extract_template"
CLASSIFY = "domain.classify_instance"

type ShortText = Annotated[
    str, StringConstraints(strip_whitespace=True, min_length=1, max_length=1200)
]
type SubjectKind = Literal["task", "solution"]


class ExtractDefinition(FactModel):
    request_id: RequestId
    intake_item_ref: Ref
    template_kind: SubjectKind
    extraction_instruction: ShortText | None = None
    prior_candidate_ref: Ref | None = None


class CheckClassification(FactModel):
    request_id: RequestId
    intake_item_ref: Ref
    task_ref: TaskRef
    solution_ref: SolutionRef | None = None
    confirm_add_method: bool = False


class AnalysisAcceptance(FactModel):
    request_ref: UUID
    operation_run_id: UUID


class Finding(FactModel):
    criterion: ShortText
    conclusion: ShortText
    material_locations: list[ShortText] = Field(max_length=12)
    definition_locations: list[ShortText] = Field(max_length=12)


class Assessment(FactModel):
    candidate_key: ShortText
    findings: list[Finding] = Field(max_length=12)
    issues: list[ShortText] = Field(max_length=12)
    result: Literal["matched", "mismatch", "unresolved"]


class DraftDefinition(FactModel):
    kind: SubjectKind
    name: ShortText
    responsibility: ShortText | None = None
    expected_output: ShortText | None = None
    completion_conditions: ShortText | None = None
    boundaries: ShortText | None = None
    applicability: ShortText | None = None
    approach: ShortText | None = None
    rationale: ShortText | None = None
    key_process: ShortText | None = None
    evidence: list[ShortText] = Field(max_length=12)


# 模型输出仅作建议，正式定义或题目实例须由后续入库决定保存。
class AnalysisOutput(FactModel):
    draft: DraftDefinition | None
    results: list[Assessment] = Field(max_length=10)
    unresolved: list[ShortText] = Field(max_length=12)


class AnalysisReceipt(FactModel):
    candidate_ref: Ref | None
    check_ref: Ref
    proposed_definition: dict[str, JsonValue] | None
    output: AnalysisOutput


class AnalysisArtifactView(FactModel):
    artifact: dict[str, JsonValue]


class DomainAnalysisService(Protocol):
    """领域分析固定题目和定义版本，保存建议产物，留待后续入库决定。"""

    async def accept(
        self,
        domain_id: UUID,
        principal: UUID,
        command: "ExtractDefinition | CheckClassification | CheckManualInstance",
    ) -> AnalysisAcceptance:
        """受理定义提取或实例归类请求，返回本次执行的身份。"""
        ...

    async def artifact(self, domain_id: UUID, identity: UUID) -> AnalysisArtifactView: ...


PROCESS_INTAKE = "domain.process_intake"
SAVE_INSTANCE = "domain.save_instance"


class InstanceRef(FactModel):
    kind: Literal["task_instance"] = "task_instance"
    object_id: JsonUuid
    version: Version

    def reference(self) -> Ref:
        return Ref(owner="domain", type=self.kind, id=str(self.object_id), version=self.version)


class ReferenceSolution(FactModel):
    reference_id: JsonUuid
    solution_ref: SolutionRef
    content: RichContent
    origin: Literal["textbook", "system_generated", "admin_authored"]
    source_refs: list[SourceRef]


# 题内参考保留对应解法版本和来源，人工维护实例时据此复核归属。
class CardPicture(FactModel):
    """只含实际裁出的 JPEG 和用途，不含可访问原件的地址。"""

    jpeg: str = Field(min_length=16, max_length=160000, pattern=r"^/9j/[a-zA-Z0-9+/]+={0,2}$")
    usage: Literal["required", "optional", "canvas"]


class CardQuestion(FactModel):
    key: NonBlank
    prompt: NonBlank
    draw: bool = False
    pictures: list[CardPicture] = []
    responses: list[ResponseItem] = Field(min_length=1)

    @model_validator(mode="after")
    def validate_responses(self) -> "CardQuestion":
        check_responses(self.prompt, self.responses, self.draw)
        return self


class QuestionCard(FactModel):
    question_type: QuestionType
    stem: str
    questions: list[CardQuestion] = Field(min_length=1, max_length=100)
    pictures: list[CardPicture] = []

    @model_validator(mode="after")
    def validate_questions(self) -> "QuestionCard":
        if len(self.questions) != len({q.key for q in self.questions}):
            raise ValueError("同一张题卡的小问键不能重复。")
        if (
            question_type({r.kind for q in self.questions for r in q.responses})
            != self.question_type
        ):
            raise ValueError("题型与作答配置不一致。")
        self.check_capacity()
        return self

    def check_capacity(self, samples: dict[str, str] | None = None) -> None:
        """按提交编码保守预留六张复用照片、最长选择值及每项留空确认。"""
        photos = [str(UUID(int=i)) for i in range(6)]
        parts: list[object] = []
        blanks: list[dict[str, str]] = []
        characters = 0
        for unit in self.questions:
            values: list[object] = []
            keys = [r.key for r in unit.responses]
            example = (samples or {}).get(unit.key, "1")
            for r in unit.responses:
                blanks.append({"unit_key": unit.key, "response_key": r.key})
                value: object = False
                if r.kind == "single":
                    value = max((o.key for o in r.options), key=len)
                elif r.kind == "multiple":
                    value = [o.key for o in r.options]
                elif r.kind in {"free", "blank"}:
                    characters += len(example)
                    value = [{"type": "text", "value": example}] if r.kind == "free" else example
                    example = "1"
                values.append(
                    {"key": r.key, "value": value if len(canonical_json(value)) >= 4 else None}
                )
            parts.append(
                {
                    "unit_key": unit.key,
                    "responses": values,
                    "image_ids": photos,
                    "image_targets": dict.fromkeys(photos, keys),
                }
            )
        payload = {"parts": parts, "confirmed_blanks": blanks, "confirmed_digest": "0" * 64}
        if characters > 4096 or len(canonical_json(payload).encode()) > 24_000:
            raise ValueError("整题超出可提交容量（4096 字符或 24000 字节），请缩减题目。")


class QuestionContent(FactModel):
    card: QuestionCard | None = Field(default=None, exclude_if=lambda v: v is None)
    answer_key: dict[str, dict[str, AnswerValue]] = Field(default_factory=dict)
    unit_bases: dict[str, str] = Field(default_factory=dict)
    title: NonBlank
    statement: RichContent
    answer_basis: RichContent | None
    reference_solutions: list[ReferenceSolution]
    source_refs: list[SourceRef]


class TaskInstance(QuestionContent):
    task_ref: TaskRef


class TopicQuestion(QuestionContent):
    task_ref: None = None


type PresentedQuestion = TaskInstance | TopicQuestion


class CheckManualInstance(FactModel):
    request_id: RequestId
    instance: TaskInstance
    object_ref: InstanceRef | None = None


# 正常处理核对待办修订；连带丢弃子项或补录任务方法需显式确认。
class IntakeAction(FactModel):
    request_id: RequestId
    expected_revision: Version
    action: Literal["add_kc", "associate_task", "associate_solution", "discard"]
    definition: KnowledgeComponent | None = None
    existing_kc_ref: KnowledgeRef | None = None
    task_ref: TaskRef | None = None
    existing_instance_ref: InstanceRef | None = None
    solution_ref: SolutionRef | None = None
    task_instance_ref: InstanceRef | None = None
    expected_version: Version | None = None
    classification_check_ref: Ref | None = None
    confirm_add_method: bool = False
    expected_task_version: Version | None = None
    confirm_discard_children: bool = False


class IntakeActionResult(FactModel):
    item_ref: Ref
    state: Literal["added", "associated", "discarded"]
    object_ref: Ref | None
    reference_ref: Ref | None
    check_refs: list[Ref]
    affected_item_refs: list[Ref]
    group_pending_count: int


class IntakeActionReceipt(FactModel):
    request_ref: UUID
    result: IntakeActionResult


class InstanceCommand(FactModel):
    request_id: RequestId
    action: Literal["create", "update", "soft_delete"]
    instance: TaskInstance | None = None
    object_ref: InstanceRef | None = None
    expected_version: Version | None = None
    change_note: NonBlank
    classification_check_ref: Ref | None = None


class InstanceView(FactModel):
    instance_ref: InstanceRef
    content: TaskInstance
    is_deleted: bool


class InstanceReceipt(FactModel):
    request_ref: UUID
    result: InstanceView


class InstanceList(FactModel):
    items: list[InstanceView]
    next_cursor: str | None


class DomainInstanceService(Protocol):
    """管理领域题目的固定版本，修订和删除保留可追溯引用。"""

    async def list_instances(
        self,
        domain_id: UUID,
        cursor: str | None,
        limit: int,
    ) -> InstanceList: ...

    async def read(self, domain_id: UUID, identity: UUID, version: int | None) -> InstanceView: ...

    async def save(
        self,
        domain_id: UUID,
        principal: UUID,
        command: InstanceCommand,
    ) -> InstanceReceipt: ...


class DomainIntakeActions(Protocol):
    """将待办决定与适用的领域成员或实例事实共同保存。"""

    async def process(
        self,
        domain_id: UUID,
        item_id: UUID,
        principal: UUID,
        command: IntakeAction,
    ) -> IntakeActionReceipt: ...

    async def read_parent(self, domain_id: UUID, item_id: UUID) -> InstanceView: ...


class BookDomainService[Tx](DomainService, Protocol):
    """教材发布与领域成员共用调用方提供的事务。"""

    @property
    def bank(self) -> "MaterialBank[Tx]": ...

    async def collect_textbook_items(
        self, db: Tx, course: UUID, actor: Ref, request: UUID, tree: UUID
    ) -> list[UUID]:
        """已发布树的投影可见后，在原事务中将原题收入本课程待核对区。"""
        ...

    async def check_draft_item_links(
        self,
        db: Tx,
        course_id: UUID,
        assignments: list[BankTaskAssignment],
    ) -> None:
        """保存草稿前核对题目归属与固定单元，允许覆盖尚未齐全。"""
        ...

    async def publish_item_links(
        self,
        db: Tx,
        course_id: UUID,
        actor: Ref,
        request: UUID,
        tasks: dict[str, TaskRef],
        assignments: list[BankTaskAssignment],
    ) -> None:
        """将草稿配题解析到新发布的 Task，缺少有效覆盖时回滚整次发布。"""
        ...

    async def publish_members(
        self,
        db: Tx,
        domain: UUID,
        actor: Ref,
        request: UUID,
        edition: UUID,
        members: list[tuple[MemberRef, DefinitionContent]],
        paths: list[ConfirmKCPathRequest],
    ) -> None:
        """按传入的依赖顺序保存领域成员，再确认引用这些成员的直接检验路径。"""
        ...

    async def lock_active_domain(self, connection: Tx, domain_id: UUID) -> None:
        """在调用方事务中确认领域仍有效并锁住其记录。"""
        ...
