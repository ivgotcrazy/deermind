"""管理员核对题库的合同。学生用题只投递已选择单元的题面。"""

import re
from datetime import datetime
from typing import Annotated, Literal, Protocol, Self
from uuid import UUID

from pydantic import Field, model_validator

from deermind.abstractions.events import FactModel, Ref
from deermind.spaces.domain.public import (
    BankTaskAssignment,
    CardPicture,
    CardQuestion,
    JsonUuid,
    KnowledgeRef,
    NonBlank,
    QuestionCard,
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


class ItemPicture(CardPicture):
    """管理端保留原页定位及读图信息，投递时以白名单重新组合。"""

    page_id: JsonUuid
    box: list[Annotated[int, Field(ge=0, le=1000)]] = Field(min_length=4, max_length=4)
    unit_key: NonBlank | None = None
    description: NonBlank

    @model_validator(mode="after")
    def bounds(self) -> Self:
        a, b, c, d = self.box
        if a >= c or b >= d:
            raise ValueError("选区必须有正面积。")
        return self


class BankUnit(FactModel):
    depends_on: list[NonBlank] = Field(default_factory=list[str], exclude_if=lambda v: not v)
    draw: bool = Field(default=False, exclude_if=lambda v: not v)
    answer: NonBlank | None = Field(default=None, exclude_if=lambda v: v is None)
    answer_origin: Literal["textbook", "system", "teacher"] | None = Field(
        default=None, exclude_if=lambda v: v is None
    )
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
    statement: str
    structured: bool = Field(default=False, exclude_if=lambda v: not v)
    pictures: list[ItemPicture] = Field(
        default_factory=list[ItemPicture], exclude_if=lambda v: not v
    )
    units: list[BankUnit] = Field(default_factory=lambda: [BankUnit()], min_length=1)
    solutions: list[WorkedSolution] = Field(default_factory=list[WorkedSolution])
    missing_materials: list[NonBlank] = Field(default_factory=list[str])
    source: Annotated[ManualOrigin | TextbookOrigin | GeneratedOrigin, Field(discriminator="kind")]

    def selection(self, key: str) -> list[BankUnit]:
        """依赖只指向前问，逆序展开后按教材顺序返回，公共前问只出示一次。"""
        selected = {key}
        for unit in reversed(self.units):
            if unit.key in selected:
                selected.update(unit.depends_on)
        return [u for u in self.units if u.key in selected]

    def card(self, key: str | None) -> QuestionCard:
        def images(k: str | None) -> list[CardPicture]:
            return [
                CardPicture(jpeg=p.jpeg, usage=p.usage) for p in self.pictures if p.unit_key == k
            ]

        return QuestionCard(
            stem=self.statement,
            pictures=images(None),
            questions=[
                CardQuestion(key=u.key, prompt=u.prompt, draw=u.draw, pictures=images(u.key))
                for u in (self.units if key is None else self.selection(key))
            ],
        )

    def text_presentable(self, unit_key: str) -> bool:
        """旧版仍按文字可用性判断。新版检查每一问实际可见的必要素材。"""
        if self.structured:
            chosen = self.selection(unit_key)
            return (
                bool(chosen)
                and not self.missing_materials
                and all(
                    not u.requires_source_image
                    or any(
                        pic.unit_key in (None, u.key) and pic.usage != "optional"
                        for pic in self.pictures
                    )
                    for u in chosen
                )
            )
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
        keys: set[str] = set()
        for unit in self.units:
            if not (self.statement.strip() or unit.prompt.strip()):
                raise ValueError("题目不得为空。")
            if set(unit.depends_on) - keys or len(set(unit.depends_on)) != len(unit.depends_on):
                raise ValueError("前问必须已存在，不能重复或形成循环。")
            if self.structured and unit.prompt and unit.prompt.strip() in self.statement:
                raise ValueError("公共题干重复包含设问。")
            keys.add(unit.key)
        if self.pictures and (
            not self.structured or sum(len(pic.jpeg) for pic in self.pictures) > 400000
        ):
            raise ValueError("题图须属于结构化题目且总量不超过上限。")
        for pic in self.pictures:
            if (
                not isinstance(self.source, TextbookOrigin)
                or pic.page_id not in self.source.page_ids
                or (pic.unit_key and pic.unit_key not in keys)
            ):
                raise ValueError("配图不能超出本题来源和小问范围。")
            if pic.usage == "canvas" and not any(
                u.key == pic.unit_key and u.draw for u in self.units
            ):
                raise ValueError("作答底图须对应画图要求。")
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


class ItemTrace(FactModel):
    """只返回原始入库及出题依据，不暴露学习空间或学生信息。"""

    created_at: datetime
    note: str
    author: str | None = None
    purpose: str | None
    task: str | None
    aspect: str | None
    review: str | None


class BankItemView(FactModel):
    trace: ItemTrace | None = Field(default=None, exclude_if=lambda v: v is None)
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


class AnchorBinding(FactModel):
    edition: UUID
    task: TaskRef
    task_key: str
    role: Literal["independent", "A", "B", "C"]
    content: BankItemContent
    proof: str
    revision: int


class ParsingBank[Tx](Protocol):
    async def bind_anchor(
        self, db: Tx, course: UUID, actor: Ref, request: UUID, binding: AnchorBinding
    ) -> tuple[UUID, int]: ...

    async def current_anchors(
        self, db: Tx, edition: UUID
    ) -> dict[tuple[str, str], tuple[UUID, int, int, bool]]: ...

    async def read_for_parse(self, db: Tx, course: UUID, item: UUID) -> BankItemView: ...

    async def save_parsed(
        self, db: Tx, item: BankItemView, actor: Ref, request: UUID, content: BankItemContent
    ) -> None: ...
