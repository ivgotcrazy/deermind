"""教材编辑所用的版本合同及学生按目标版本读取的教材视图。"""

from datetime import datetime
from typing import Annotated, Literal
from uuid import UUID

from deermind.abstractions.events import FactModel, Ref
from deermind.abstractions.material_intake import JsonUUID
from deermind.product.public.materials import Name, RequestId
from deermind.spaces.domain.public import (
    BankTaskAssignment,
    KnowledgeRef,
    Prerequisite,
    SolutionRef,
    TaskRef,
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
    name: str
    method_names: list[str]
    method_knowledge: list[list[KnowledgeRef]]
    knowledge: list[KnowledgeRef]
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


class ModelMethod(FactModel):
    key: Name
    name: Name
    steps: str
    rationale: str
    applicability: str
    dependencies: list[TeachingDependency]


class ModelKnowledge(FactModel):
    key: Name
    name: Name
    meaning: str
    applicability: str


class CapabilityTask(FactModel):
    key: Name
    name: Name
    task_type: Literal["knowledge", "composite"]
    knowledge_key: Name | None
    chapter_id: JsonUUID
    source_nodes: list[JsonUUID]
    description: str
    expected_output: str
    completion_conditions: str
    insufficient_example: str = ""
    prerequisites: list[TeachingDependency] = Field(default_factory=list[TeachingDependency])
    reuse_nodes: list[JsonUUID] = Field(default_factory=list[JsonUUID])


# 历史快照仍能读出原有方法，新命令与生成合同只接收 CapabilityTask。
class ModelTask(CapabilityTask):
    methods: list[ModelMethod] = Field(default_factory=list[ModelMethod])


class CapabilityModel(FactModel):
    knowledge: list[ModelKnowledge]
    tasks: list[CapabilityTask]
    item_links: list[BankTaskAssignment] = Field(default_factory=list[BankTaskAssignment])


# 草稿中的 key 用于同版互引，发布时才映射成领域对象的固定编号。
class TeachingModel(FactModel):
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


class ReviewFinding(FactModel):
    """一条待核对的提炼依据，涉及的原文节点和任务局部键均属于本版。"""

    title: str
    detail: str
    kind: Literal["model", "item", "note"]
    node_ids: list[JsonUUID]
    task_keys: list[str]


class TeachingReview(ReviewFinding):
    """同一版内身份不变，最近一次决定随教材事件留存。"""

    key: str
    resolution: Literal["resolved", "kept"] | None = None
    reason: str = ""
    reviewed_by: str | None = None
    reviewed_at: datetime | None = None


class Edition(EditionInfo):
    teaching: TeachingModel | list[TeachingTask] | None = None
    base_edition_id: UUID | None = None
    pages: list[BookPage]
    nodes: list[ContentNode]
    entries: list[MapTask]
    related_tasks: list[MapTask] = Field(default_factory=list[MapTask])
    pending: list[ContentNode] | None = None
    issues: list[str] = Field(default_factory=list)
    reviews: list[TeachingReview] = Field(default_factory=list[TeachingReview])


class EditionCommand(FactModel):
    request_id: RequestId
    action: Literal[
        "copy",
        "publish",
        "discard",
        "edit_tree",
        "edit_teaching",
        "review_teaching",
    ]
    revision: int = Field(ge=1)
    teaching: CapabilityModel | None = None
    nodes: list[ContentNode] | None = None
    review_key: Name | None = None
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


# 目标固定提炼版，再由该版定位对应内容树及教学模型局部键。
class StudentBook(FactModel):
    tree: Edition
    extraction: Edition
    model_keys: dict[str, str] = Field(default_factory=dict[str, str])
    related_tasks: list[MapTask] = Field(default_factory=list[MapTask])
