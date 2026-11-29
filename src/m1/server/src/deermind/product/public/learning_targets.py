"""教材范围内的学习目标及固定要求。"""

from typing import Annotated, Literal, Protocol
from uuid import UUID

from deermind.abstractions.events import FactModel, Ref
from deermind.foundation.system.files.uploads import JsonUUID
from deermind.foundation.system.public.errors import Issue
from deermind.product.public.catalog import ActivityGuide
from deermind.product.public.materials import RequestId, Revision
from deermind.spaces.domain.public import SolutionRef
from deermind.spaces.evaluation.public import AspectCode, ClaimRef
from pydantic import Field, JsonValue, StringConstraints

SAVE_TARGET = "product.save_learning_target"
type Label = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=160)]


class TargetRef(FactModel):
    target_id: JsonUUID
    revision: Revision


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
    method_mode: Literal["specified", "any_one", "each"]
    methods: list[MethodRequirement]


class GoalItemDraft(GoalItemFields):
    item_id: JsonUUID | None = None


class GoalItem(GoalItemFields):
    item_id: JsonUUID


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
    async def list_targets(
        self,
        principal: UUID,
        textbook_id: UUID | None,
        cursor: str | None,
        limit: int,
    ) -> TargetList: ...

    async def detail(self, target_id: UUID, revision: int | None) -> TargetDetail: ...

    async def save(self, principal: UUID, body: TargetCommand) -> TargetReceipt: ...
