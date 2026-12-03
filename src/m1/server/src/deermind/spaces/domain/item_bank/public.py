"""管理员核对题库的合同。学生用题只投递已选择单元的题面。"""

from typing import Annotated, Literal, Protocol, Self
from uuid import UUID

from pydantic import Field, model_validator

from deermind.abstractions.events import FactModel
from deermind.spaces.domain.public import (
    JsonUuid,
    KnowledgeRef,
    NonBlank,
    RequestId,
    TaskRef,
    Version,
)

type BankStatus = Literal["draft", "approved", "retired"]
type OriginKind = Literal["manual", "textbook", "generated"]
type BankAction = Literal["create", "revise", "approve", "retire", "link", "unlink"]
MANAGE_BANK = "domain.manage_course_item"


class ManualOrigin(FactModel):
    kind: Literal["manual"]


class TextbookOrigin(FactModel):
    kind: Literal["textbook"]
    tree_id: JsonUuid
    node_ids: list[JsonUuid] = Field(min_length=1)
    page_ids: list[JsonUuid] = Field(min_length=1)


class GeneratedOrigin(FactModel):
    kind: Literal["generated"]
    generated_id: JsonUuid
    check_id: JsonUuid


class BankUnit(FactModel):
    key: NonBlank = "whole"
    prompt: str = ""
    answer_basis: NonBlank | None = None


class WorkedSolution(FactModel):
    content: NonBlank
    origin: Literal["textbook", "teacher", "system"]
    kc_refs: list[KnowledgeRef] = Field(default_factory=list[KnowledgeRef])
    unit_keys: list[NonBlank] = Field(default_factory=list[str])


class BankItemContent(FactModel):
    title: NonBlank
    statement: NonBlank
    units: list[BankUnit] = Field(default_factory=lambda: [BankUnit()], min_length=1)
    solutions: list[WorkedSolution] = Field(default_factory=list[WorkedSolution])
    missing_materials: list[NonBlank] = Field(default_factory=list[str])
    source: Annotated[ManualOrigin | TextbookOrigin | GeneratedOrigin, Field(discriminator="kind")]

    @model_validator(mode="after")
    def unique_units(self) -> Self:
        if len({unit.key for unit in self.units}) != len(self.units):
            raise ValueError("同一题目版本不能重复使用作答单元键。")
        if len(self.units) > 1 and any(not unit.prompt.strip() for unit in self.units):
            raise ValueError("多问题需要分别填写各单元的设问。")
        keys = {unit.key for unit in self.units}
        if any(set(solution.unit_keys) - keys for solution in self.solutions):
            raise ValueError("题内解法指向了本版中不存在的单元。")
        return self


class BankLink(FactModel):
    item_version: Version
    unit_key: NonBlank
    task_ref: TaskRef
    can_assess: bool


class BankCommand(FactModel):
    request_id: RequestId
    action: BankAction
    item_id: JsonUuid | None = None
    expected_revision: Version | None = None
    content: BankItemContent | None = None
    link: BankLink | None = None
    change_note: NonBlank

    @model_validator(mode="after")
    def command_fields(self) -> Self:
        create = self.action == "create"
        if (self.item_id is None) != create or (self.expected_revision is None) != create:
            raise ValueError("新题不带旧版本。已有题目必须指明题目和目录修订。")
        if (self.content is not None) != (self.action in {"create", "revise"}):
            raise ValueError("创建和修订需要完整题目。")
        if (self.link is not None) != (self.action in {"link", "unlink"}):
            raise ValueError("关联操作需要确定的题目版本、单元和任务版本。")
        return self


class BankItemView(FactModel):
    course_id: UUID
    item_id: UUID
    revision: Version
    version: Version
    selected_version: Version | None
    status: BankStatus
    content: BankItemContent
    links: list[BankLink]
    at_risk_tasks: list[TaskRef]


class BankItemList(FactModel):
    items: list[BankItemView]
    next_cursor: str | None


class BankCandidates(FactModel):
    items: list[BankItemContent]


class BankReceipt(FactModel):
    request_ref: UUID
    result: BankItemView


class CourseBankService(Protocol):
    async def save(self, course: UUID, principal: UUID, command: BankCommand) -> BankReceipt: ...

    async def read(self, course: UUID, item: UUID, version: int | None) -> BankItemView: ...

    async def list_items(
        self,
        course: UUID,
        status: BankStatus | None,
        source: OriginKind | None,
        task_id: UUID | None,
        cursor: UUID | None,
        limit: int,
    ) -> BankItemList: ...

    async def textbook_candidates(self, course: UUID, tree: UUID) -> BankCandidates: ...

    async def generated_candidates(self, course: UUID) -> BankCandidates: ...
