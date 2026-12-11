"""管理员核对题库的合同。学生用题只投递已选择单元的题面。"""

import re
from typing import Annotated, Literal, Protocol, Self
from uuid import UUID

from pydantic import Field, model_validator

from deermind.abstractions.events import FactModel, Ref
from deermind.spaces.domain.public import (
    BankTaskAssignment,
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


class TextbookClip(FactModel):
    """原页上的千分比矩形，保留题干、小问与私有题解之间的归属。"""

    node_id: JsonUuid
    page_id: JsonUuid
    box: list[Annotated[int, Field(ge=0, le=1000)]] = Field(min_length=4, max_length=4)
    role: Literal["statement", "unit", "solution"]
    unit_key: NonBlank | None = None
    solution_node_id: JsonUuid | None = None

    @model_validator(mode="after")
    def valid_bounds(self) -> Self:
        if self.box[0] >= self.box[2] or self.box[1] >= self.box[3]:
            raise ValueError("教材裁图须有正面积。")
        return self


class TextbookOrigin(FactModel):
    kind: Literal["textbook"]
    tree_id: JsonUuid
    node_ids: list[JsonUuid] = Field(min_length=1)
    page_ids: list[JsonUuid] = Field(min_length=1)
    question_node_id: JsonUuid | None = None
    clips: list[TextbookClip] = Field(default_factory=list[TextbookClip])


class GeneratedOrigin(FactModel):
    kind: Literal["generated"]
    generated_id: JsonUuid
    check_id: JsonUuid


class BankUnit(FactModel):
    key: NonBlank = "whole"
    prompt: str = ""
    answer_basis: NonBlank | None = None
    # 每问可有不同材料要求。None 保留未核验原图的保守处理。
    requires_source_image: bool | None = Field(default=None, exclude_if=lambda value: value is None)


class WorkedSolution(FactModel):
    content: NonBlank
    origin: Literal["textbook", "teacher", "system"]
    source_node_id: JsonUuid | None = None
    kc_refs: list[KnowledgeRef] = Field(default_factory=list[KnowledgeRef])
    unit_keys: list[NonBlank] = Field(default_factory=list[str])


class BankItemContent(FactModel):
    title: NonBlank
    statement: NonBlank
    units: list[BankUnit] = Field(default_factory=lambda: [BankUnit()], min_length=1)
    solutions: list[WorkedSolution] = Field(default_factory=list[WorkedSolution])
    missing_materials: list[NonBlank] = Field(default_factory=list[str])
    source: Annotated[ManualOrigin | TextbookOrigin | GeneratedOrigin, Field(discriminator="kind")]

    def text_presentable(self, unit_key: str) -> bool:
        """当前学生题卡只投递文字，题干或本小问的图不能由教材原页链接替代。"""
        unit = next((u for u in self.units if u.key == unit_key), None)
        if unit is None or self.missing_materials or unit.requires_source_image:
            return False
        if re.search(
            "如图|看图|下图|右图|左图|图中|下表|上表|如下表", self.statement + "\n" + unit.prompt
        ):
            return False
        return not (
            isinstance(self.source, TextbookOrigin)
            and unit.requires_source_image is None
            and any(
                clip.role == "statement" or (clip.role == "unit" and clip.unit_key == unit_key)
                for clip in self.source.clips
            )
        )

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
    requirement_ids: list[NonBlank] = Field(default_factory=list[str])
    rationale: str = ""
    origin: Literal["automatic", "manual"] = "manual"


class BankCommand(FactModel):
    request_id: RequestId
    action: BankAction
    model_id: JsonUuid | None = None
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
        if self.action == "link" and self.link and self.link.origin != "manual":
            raise ValueError("管理员新增或修改的配题须登记为人工核对。")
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


class TextbookIntakeResult(FactModel):
    created: int
    existing: int
    upgraded: int = 0
    item_ids: list[UUID]


class BankReceipt(FactModel):
    request_ref: UUID
    result: BankItemView


class MatchingBank[Tx](Protocol):
    async def matching_items(
        self, db: Tx, course: UUID, item_id: UUID | None
    ) -> list[BankItemView]: ...

    async def add_published_matches(
        self,
        db: Tx,
        course: UUID,
        actor: Ref,
        request: UUID,
        item: BankItemView,
        tasks: dict[str, TaskRef],
        assignments: list[BankTaskAssignment],
    ) -> None: ...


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

    async def backfill_textbook(
        self, course: UUID, principal: UUID, tree: UUID
    ) -> TextbookIntakeResult: ...

    async def generated_candidates(self, course: UUID) -> BankCandidates: ...
