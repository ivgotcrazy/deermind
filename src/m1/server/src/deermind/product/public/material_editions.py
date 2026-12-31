"""教材编辑所用的版本合同及学生按目标版本读取的教材视图。"""

from datetime import datetime
from typing import Annotated, Literal, cast
from uuid import UUID

from deermind.abstractions.events import FactModel, Ref
from deermind.abstractions.material_intake import JsonUUID
from deermind.product.public.materials import Name, RequestId
from deermind.spaces.domain.public import (
    BankTaskAssignment,
    CompletionRequirement,
    KnowledgeRef,
    Prerequisite,
    SolutionRef,
    TaskAssessmentRequirements,
    TaskRef,
    UnderstandingRequirements,
)
from pydantic import Field, JsonValue

type NodeKind = Literal[
    "book",
    "unit",
    "chapter",
    "section",
    "group",
    "example",
    "exercise",
    "subquestion",
    "solution",
    "heading",
    "paragraph",
    "caption",
    "formula",
    "table",
    "chart",
    "diagram",
    "image",
]
type EditionKind = Literal["tree", "extraction"]
type ReviewDecision = Literal["resolved", "kept", "reopen"]


# index 是原件中的物理页，printed 是原书印刷页标，两者可不同。
class BookPage(FactModel):
    page_id: UUID
    source_id: UUID
    file_id: UUID
    name: str
    index: int
    printed: str | None


# 同一父级下的 sibling_order 决定阅读次序，覆盖原页供回查出处。
class ContentNode(FactModel):
    node_id: JsonUUID
    parent_id: JsonUUID | None
    node_kind: NodeKind
    sibling_order: Annotated[int, Field(ge=1)]
    content: dict[str, JsonValue] | None
    covered_page_ids: list[JsonUUID]


class ChapterTask(FactModel):
    chapter_id: JsonUUID
    task_ref: TaskRef
    method_refs: list[SolutionRef]
    source_nodes: list[JsonUUID] = Field(default_factory=list[JsonUUID])


class MapTask(ChapterTask):
    task_key: str | None = None
    assessment_basis: Literal["methods", "task_requirements"] = "methods"
    assessment_requirements: TaskAssessmentRequirements | None = None
    name: str
    method_names: list[str]
    method_knowledge: list[list[KnowledgeRef]]
    knowledge: list[KnowledgeRef]
    related_knowledge: list[KnowledgeRef] = Field(default_factory=list[KnowledgeRef])
    knowledge_names: list[str]
    prerequisites: list[Prerequisite]


class TeachingMethod(FactModel):
    name: Name
    rationale: str = ""
    applicability: str = ""
    steps: str
    knowledge: list[Name]


class TeachingConcept(FactModel):
    name: Name
    meaning: Name
    applicability: Name
    observable_behavior: str = ""
    insufficient_example: str = ""
    test_method: Name


# 旧提炼版按任务嵌套方法和知识；复制为新草稿时才转换为下方的局部键模型。
class TeachingTask(FactModel):
    chapter_id: JsonUUID
    name: Name
    description: str
    expected_output: str = ""
    completion_conditions: str = ""
    source_nodes: list[JsonUUID]
    methods: list[TeachingMethod]
    prerequisites: list[Name]
    # 每个正式知识点须有直接考查它的任务与方法；其他方法也可引用它。
    direct_knowledge: list[TeachingConcept]


class TeachingDependency(FactModel):
    task_key: Name
    reason: Name
    source_nodes: list[JsonUUID] = Field(default_factory=list[JsonUUID])


class TeachingKnowledge(FactModel):
    """教学关联需要独立的教学理由和原文，不能成为第二个核心知识。"""

    knowledge_key: Name
    reason: Name
    source_nodes: list[JsonUUID] = Field(min_length=1)


class ModelMethod(FactModel):
    key: Name
    name: Name
    steps: str
    rationale: str
    applicability: str
    dependencies: list[TeachingDependency]


class IntentRef(FactModel):
    section_id: JsonUUID
    id: Name


class TeachingIntent(IntentRef):
    description: Annotated[str, Field(pattern=r"\S")]
    source_nodes: list[JsonUUID] = Field(min_length=1)
    basis: list[Literal["直接讲授", "专门示范", "引导发现", "明确训练", "建立联系"]] = Field(
        min_length=1
    )
    reason: Annotated[str, Field(pattern=r"\S")]


class CapabilityRequirement(CompletionRequirement):
    source_nodes: list[JsonUUID] = Field(default_factory=list[JsonUUID])


class ModelKnowledge(FactModel):
    chapter_id: JsonUUID | None = Field(default=None, exclude_if=lambda value: value is None)
    intent_refs: list[IntentRef] = Field(
        default_factory=list[IntentRef], exclude_if=lambda value: not value
    )
    source_nodes: list[JsonUUID] = Field(
        default_factory=list[JsonUUID], exclude_if=lambda value: not value
    )
    reuse_nodes: list[JsonUUID] = Field(
        default_factory=list[JsonUUID], exclude_if=lambda value: not value
    )
    key: Name
    name: Name
    meaning: str
    applicability: str


class AdmissionCriterion(FactModel):
    code: str
    group: Literal["定义", "范围", "规则"]
    title: str
    question: str


type CriterionVerdict = Literal["pass", "fail", "uncertain", "na"]


class AdmissionAnswer(FactModel):
    code: str
    verdict: CriterionVerdict
    reason: str
    node_ids: list[JsonUUID]


class KnowledgeDecision(FactModel):
    knowledge: ModelKnowledge
    outcome: Literal["include", "exclude", "merge", "pending"]
    reason: str
    merge_key: str | None
    extraction: list[AdmissionAnswer]
    review: list[AdmissionAnswer]
    first_summary: str = ""
    review_summary: str = ""


class KnowledgeAdmission(FactModel):
    version: int
    criteria: list[AdmissionCriterion]
    decisions: list[KnowledgeDecision]


def normalize_requirements(value: object) -> object:
    """结构化要求是编辑入口；兼容读者仍可获得完整的文字要求。"""
    if not isinstance(value, dict):
        return value
    data = cast(dict[str, object], value)
    rows = data.get("requirements")
    if not isinstance(rows, list) or not rows:
        return data
    combined = "；".join(
        CompletionRequirement.model_validate(row).text for row in cast(list[object], rows)
    )
    return {
        **data,
        "completion_conditions": combined,
        "expected_output": data.get("expected_output") or combined,
    }


class DraftAssessment(FactModel):
    """草稿只表达教学要求。迁移是否启用须由后续基准题裁决决定。"""

    understanding: UnderstandingRequirements | None
    transfer_constraint: Annotated[str, Field(min_length=1, max_length=4096, pattern=r"\S")] | None

    def understanding_text(self) -> str | None:
        if self.understanding is None:
            return None
        return "；".join(
            [self.understanding.goal, *(r.text for r in self.understanding.requirements)]
        )


class CapabilityTask(FactModel):
    intent_refs: list[IntentRef] = Field(default_factory=list[IntentRef])
    key: Name
    name: Name
    task_type: Literal["knowledge_understanding", "knowledge_application"]
    knowledge_key: Name | None
    related_knowledge: list[TeachingKnowledge] = Field(default_factory=list[TeachingKnowledge])
    chapter_id: JsonUUID
    source_nodes: list[JsonUUID]
    description: str
    expected_output: str = ""
    completion_conditions: str = ""
    capability_requirements: list[CapabilityRequirement] = Field(
        default_factory=list[CapabilityRequirement]
    )
    assessment_requirements: DraftAssessment | None = None
    insufficient_example: str = ""
    prerequisites: list[TeachingDependency] = Field(default_factory=list[TeachingDependency])
    reuse_nodes: list[JsonUUID] = Field(default_factory=list[JsonUUID])

    def published_requirements(self) -> list[CompletionRequirement]:
        return [CompletionRequirement(id=r.id, text=r.text) for r in self.capability_requirements]


# 历史快照仍能读出原有方法，新命令与生成合同只接收 CapabilityTask。
class ModelTask(CapabilityTask):
    methods: list[ModelMethod] = Field(default_factory=list[ModelMethod])


class TaskCriterion(FactModel):
    code: str
    group: Literal["能力定义", "教学范围", "达标要求", "任务粒度"]
    title: str
    question: str


class TaskDecision(FactModel):
    task: CapabilityTask
    extraction: list[AdmissionAnswer]
    review: list[AdmissionAnswer]
    disputed_codes: list[str]


class TaskAdmission(FactModel):
    version: int
    criteria: list[TaskCriterion]
    decisions: list[TaskDecision]


class CapabilityModel(FactModel):
    intents: list[TeachingIntent] = Field(default_factory=list[TeachingIntent])
    knowledge: list[ModelKnowledge]
    tasks: list[CapabilityTask]
    item_links: list[BankTaskAssignment] = Field(default_factory=list[BankTaskAssignment])


# 草稿中的 key 用于同版互引，发布时才映射成领域对象的固定编号。
class TeachingModel(FactModel):
    merged_keys: dict[str, str] = Field(default_factory=dict[str, str])
    intents: list[TeachingIntent] = Field(default_factory=list[TeachingIntent])
    retired_requirements: dict[str, list[str]] = Field(default_factory=dict[str, list[str]])
    knowledge: list[ModelKnowledge]
    tasks: list[ModelTask]
    item_links: list[BankTaskAssignment] = Field(default_factory=list[BankTaskAssignment])


# number 是教材同类版本的版号，revision 识别该版草稿的并发编辑。
class EditionInfo(FactModel):
    edition_id: UUID
    textbook_id: UUID
    kind: EditionKind
    number: int
    tree_id: UUID | None
    status: Literal["processing", "failed", "draft", "published", "discarded"]
    revision: int
    created_at: datetime


class EditionListItem(EditionInfo):
    source_count: int
    pending_review_count: int
    failure_reason: str | None = None
    retry_execution_id: UUID | None = None


type ReviewCategory = Literal[
    "missing_understanding", "merge", "knowledge_use", "prerequisite", "cycle", "coverage", "legacy"
]


class ReviewFinding(FactModel):
    """一条待核对的提炼依据，涉及的原文节点和任务局部键均属于本版。"""

    intent_refs: list[IntentRef] = Field(default_factory=list[IntentRef])
    category: ReviewCategory = "legacy"
    knowledge_keys: list[str] = Field(default_factory=list[str])
    title: str
    detail: str
    kind: Literal["model", "item", "note"]
    node_ids: list[JsonUUID]
    task_keys: list[str]


class TeachingReview(ReviewFinding):
    """同一版内身份不变，最近一次决定随教材事件留存。"""

    key: str
    candidate_key: str | None = None
    task_criteria: list[str] = Field(default_factory=list[str])
    resolution: Literal["resolved", "kept"] | None = None
    reason: str = ""
    reviewed_by: str | None = None
    reviewed_at: datetime | None = None
    allowed_actions: list[ReviewDecision] = Field(default_factory=list[ReviewDecision])


type CheckState = Literal[
    "text", "figure", "not_required", "image_only", "missing", "conflict", "unclear", "unchecked"
]


class SourceCheck(FactModel):
    """教材原页的一项独立观察，以及本版草稿中可复查的对应证据。"""

    key: str
    page_id: JsonUUID
    subject: str
    location: str
    fact: str
    state: CheckState
    figure_box: list[int] | None = Field(default=None, min_length=4, max_length=4)
    node_id: JsonUUID | None
    evidence: str
    instruction: str = ""
    support_node_ids: list[JsonUUID] = Field(default_factory=list[JsonUUID])
    resolution: Literal["resolved", "kept"] | None = None
    reviewed_by: str | None = None
    reviewed_at: datetime | None = None


class Edition(EditionInfo):
    original_event_id: UUID | None = None
    extraction_execution_id: UUID | None = None
    teaching: TeachingModel | list[TeachingTask] | None = None
    knowledge_admission: KnowledgeAdmission | None = None
    task_admission: TaskAdmission | None = None
    base_edition_id: UUID | None = None
    pages: list[BookPage]
    nodes: list[ContentNode]
    entries: list[MapTask]
    related_tasks: list[MapTask] = Field(default_factory=list[MapTask])
    pending: list[ContentNode] | None = None
    issues: list[str] = Field(default_factory=list)
    reviews: list[TeachingReview] = Field(default_factory=list[TeachingReview])
    source_checks: list[SourceCheck] | None = None


class EditionCommand(FactModel):
    request_id: RequestId
    action: Literal[
        "copy",
        "publish",
        "discard",
        "edit_tree",
        "edit_teaching",
        "review_teaching",
        "review_tree",
        "retry_extraction",
    ]
    execution_id: JsonUUID | None = None
    revision: int = Field(ge=1)
    teaching: CapabilityModel | None = None
    nodes: list[ContentNode] | None = None
    review_key: Name | None = None
    review_node_id: JsonUUID | None = None
    decision: ReviewDecision | None = None
    reason: str = ""


class EditionJob(FactModel):
    action: Literal["tree", "extract", "assess"]
    edition_id: JsonUUID | None = None
    revision: int | None = None
    node_id: JsonUUID | None = None
    model_name: Name | None = None


class EditionUsage(FactModel):
    target_ref: Ref
    title: str


# 阅读端只传翻页与目录所需的材料，不暴露原件存储标识、内部待办或审核记录。
class ReadingPage(FactModel):
    page_id: UUID
    name: str
    printed: str | None


class ReadingTree(FactModel):
    edition_id: UUID
    pages: list[ReadingPage]
    nodes: list[ContentNode]


class ReadingMethod(FactModel):
    steps: str
    rationale: str
    applicability: str


class ReadingTask(FactModel):
    description: str
    capability_requirements: list[CompletionRequirement]
    methods: dict[str, ReadingMethod]


class ReadingModel(FactModel):
    edition_id: UUID
    tree_id: UUID
    entries: list[MapTask]
    tasks: dict[str, ReadingTask]


class StudentBook(FactModel):
    tree: ReadingTree
    extraction: ReadingModel
