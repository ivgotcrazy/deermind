"""教材范围内的学习目标及固定要求。"""

from typing import Annotated, Literal, Protocol
from uuid import UUID

from deermind.abstractions.events import FactModel, Ref
from deermind.foundation.system.files.uploads import JsonUUID
from deermind.foundation.system.public.errors import Issue
from deermind.product.public.catalog import ActivityGuide
from deermind.product.public.materials import RequestId, Revision
from deermind.spaces.domain.public import SolutionRef, TaskRef
from deermind.spaces.evaluation.public import AspectCode, ClaimRef
from pydantic import Field, JsonValue, StringConstraints

SAVE_TARGET = "product.save_learning_target"
type Label = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=160)]


# 目标身份与修订共同定位已保存版本，目标项另保留自己的稳定编号。
class TargetRef(FactModel):
    target_id: JsonUUID
    revision: Revision


# 方面代码只在所选 Claim 修订内解释，与方法和目标项一同决定取证范围。
class TargetAspectRef(FactModel):
    claim_ref: ClaimRef
    aspect_code: AspectCode


class TargetAspect(FactModel):
    aspect_ref: TargetAspectRef
    condition_values: dict[str, JsonValue]


class MethodRequirement(FactModel):
    method_ref: SolutionRef
    chapter_refs: list[JsonUUID]
    aspects: list[TargetAspect]


class TaskConditions(FactModel):
    description: Annotated[str, StringConstraints(strip_whitespace=True, max_length=4096)]


class GoalItemFields(FactModel):
    title: Label
    claim_ref: ClaimRef
    chapter_refs: list[JsonUUID]
    task_conditions: TaskConditions
    task_ref: TaskRef | None = None
    aspects: list[TargetAspect] = Field(default_factory=list[TargetAspect])
    method_mode: Literal["specified", "any_one", "each"] | None = None
    methods: list[MethodRequirement] = Field(default_factory=list[MethodRequirement])


# 提交草稿时可省略新条目的编号，固定后的目标项必须有编号。
class GoalItemDraft(GoalItemFields):
    item_id: JsonUUID | None = None


class GoalItem(GoalItemFields):
    item_id: JsonUUID


# 提炼版和评估标准确定教材及 Claim 的来源，引用的指引在保存时核对发布状态。
class TargetFields(FactModel):
    activity_guides: list[ActivityGuide] = Field(max_length=4)
    domain_id: JsonUUID | None = None
    extraction_id: JsonUUID | None
    assessment_id: JsonUUID | None
    request_id: RequestId
    textbook_id: JsonUUID | None
    title: Annotated[str, StringConstraints(strip_whitespace=True, max_length=160)]
    items: list[GoalItemDraft]


class CreateTarget(TargetFields):
    action: Literal["create"]


class ReviseTarget(TargetFields):
    action: Literal["update"]
    target_id: JsonUUID
    expected_revision: Revision


class DeleteTarget(FactModel):
    action: Literal["delete"]
    request_id: RequestId
    target_id: JsonUUID
    expected_revision: Revision


type TargetCommand = Annotated[
    CreateTarget | ReviseTarget | DeleteTarget, Field(discriminator="action")
]


class TargetView(FactModel):
    activity_guides: list[ActivityGuide] = Field(default_factory=list[ActivityGuide])
    extraction_id: JsonUUID | None = None
    assessment_id: JsonUUID | None = None
    target_ref: TargetRef
    domain_id: JsonUUID | None = None
    published: bool = False
    textbook_id: JsonUUID | None
    title: str
    items: list[GoalItem]
    chapter_basis_refs: list[Ref]
    gaps: list[Issue]


class TargetDetail(FactModel):
    target: TargetView


class TargetList(FactModel):
    items: list[TargetView]
    next_cursor: str | None


class TargetReceipt(FactModel):
    request_ref: UUID
    result: TargetDetail


class LearningTargets(Protocol):
    """保存教材下的学习目标，每次修订保留其采用的教材、方法和评价依据。"""

    async def list_targets(
        self,
        principal: UUID,
        textbook_id: UUID | None,
        cursor: str | None,
        limit: int,
    ) -> TargetList: ...

    async def detail(self, target_id: UUID, revision: int | None) -> TargetDetail:
        """传入修订号时读取对应历史版本，省略时读取当前目标。"""
        ...

    async def save(self, principal: UUID, body: TargetCommand) -> TargetReceipt:
        """按命令的教材及基线修订保存整份目标，依据变化时拒绝覆盖。"""
        ...
