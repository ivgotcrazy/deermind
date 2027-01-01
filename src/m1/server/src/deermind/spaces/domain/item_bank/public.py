"""管理员核对题库的合同。学生用题只投递整题公开内容。"""

from base64 import b64decode
from collections.abc import Awaitable, Callable
from datetime import datetime
from io import BytesIO
from typing import Annotated, Literal, Protocol, Self
from uuid import UUID

from PIL import Image
from pydantic import Field, model_validator

from deermind.abstractions.events import FactModel, Ref
from deermind.abstractions.question import (
    AnswerValue,
    QuestionType,
    ResponseItem,
    check_answer_key,
    check_responses,
    question_type,
)
from deermind.product.public.authentication import AccountView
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
type OriginKind = Literal["manual", "textbook", "generated", "external"]
type BankAction = Literal["create", "revise", "approve", "retire", "link", "unlink"]
MANAGE_BANK = "domain.manage_course_item"


class ManualOrigin(FactModel):
    kind: Literal["manual"]


class ExternalOrigin(FactModel):
    """个人来源只保存在学习空间，课程题版不留上传标识。"""

    kind: Literal["external"]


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


class ExternalPicture(CardPicture):
    unit_key: NonBlank | None = None
    description: NonBlank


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


class WorkedSolution(FactModel):
    content: NonBlank
    origin: Literal["textbook", "teacher", "system"]
    source_node_id: JsonUuid | None = None
    kc_refs: list[KnowledgeRef] = Field(default_factory=list[KnowledgeRef])


class BankUnit(FactModel):
    responses: list[ResponseItem] = Field(default_factory=list[ResponseItem])
    answer_key: dict[str, AnswerValue] = Field(default_factory=dict)
    solutions: list[WorkedSolution] = Field(default_factory=list[WorkedSolution])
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

    @model_validator(mode="after")
    def valid_configuration(self) -> Self:
        if self.responses:
            check_responses(self.prompt, self.responses, self.draw)
        check_answer_key(self.responses, self.answer_key, complete=False)
        return self

    def check_basis(self) -> None:
        check_answer_key(self.responses, self.answer_key, complete=True)
        if not self.answer_basis or not self.solutions:
            raise ValueError("请补齐判据和参考解法。")
        if not self.answer and any(r.kind in {"blank", "free"} for r in self.responses):
            raise ValueError("请补齐填空或自由作答参考答案。")

    def basis(self) -> str:
        return "\n".join(filter(None, (self.answer, self.answer_basis)))


class BankItemContent(FactModel):
    # 仅非一致的双轮读图留存第一轮定位，不能投递给学生。
    initial_clips: list[TextbookClip] | None = Field(default=None, exclude_if=lambda v: v is None)
    question_type: QuestionType | None = None
    title: NonBlank
    statement: str
    structured: bool = Field(default=False, exclude_if=lambda v: not v)
    pictures: list[ItemPicture | ExternalPicture] = Field(
        default_factory=list[ItemPicture | ExternalPicture], exclude_if=lambda v: not v
    )
    units: list[BankUnit] = Field(default_factory=lambda: [BankUnit()], min_length=1)
    missing_materials: list[NonBlank] = Field(default_factory=list[str])
    source: Annotated[
        ManualOrigin | TextbookOrigin | GeneratedOrigin | ExternalOrigin,
        Field(discriminator="kind"),
    ]

    def card(self) -> QuestionCard:
        if not self.question_type:
            raise ValueError("题型尚未确定，请补齐每问的设问和作答项。")

        def images(k: str | None) -> list[CardPicture]:
            return [
                CardPicture(jpeg=p.jpeg, usage=p.usage) for p in self.pictures if p.unit_key == k
            ]

        return QuestionCard(
            question_type=self.question_type,
            stem=self.statement,
            pictures=images(None),
            questions=[
                CardQuestion(
                    key=u.key,
                    prompt=u.prompt,
                    draw=u.draw,
                    pictures=images(u.key),
                    responses=u.responses,
                )
                for u in self.units
            ],
        )

    def text_presentable(self) -> bool:
        """有任何一问缺图或缺少作答项，均不能截取其余小问供选。"""
        return (
            self.structured
            and bool(self.question_type)
            and not self.missing_materials
            and all(
                not u.requires_source_image
                or any(p.unit_key in (None, u.key) and p.usage != "optional" for p in self.pictures)
                for u in self.units
            )
        )

    def check_ready(self) -> None:
        if not self.text_presentable():
            raise ValueError("请逐问检查作答项和必要配图，补齐缺失材料。")
        for n, unit in enumerate(self.units, 1):
            try:
                unit.check_basis()
            except ValueError as error:
                raise ValueError(f"第 {n} 问：{error}") from error
        self.card().check_capacity({u.key: u.answer or "1" for u in self.units})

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
            if self.structured and unit.prompt and unit.prompt.strip() in self.statement:
                raise ValueError("公共题干重复包含设问。")
            keys.add(unit.key)
        if self.pictures and (
            not self.structured or sum(len(pic.jpeg) for pic in self.pictures) > 400000
        ):
            raise ValueError("题图须属于结构化题目且总量不超过上限。")
        for pic in self.pictures:
            if isinstance(pic, ItemPicture):
                valid = (
                    isinstance(self.source, TextbookOrigin) and pic.page_id in self.source.page_ids
                )
            else:
                valid = isinstance(self.source, ExternalOrigin)
            if not valid or (pic.unit_key and pic.unit_key not in keys):
                raise ValueError("配图不能超出本题来源和小问范围。")
            if pic.usage == "canvas" and not any(
                u.key == pic.unit_key and u.draw for u in self.units
            ):
                raise ValueError("作答底图须对应画图要求。")
        complete = all(u.responses and u.prompt.strip() for u in self.units)
        derived = (
            question_type({r.kind for u in self.units for r in u.responses}) if complete else None
        )
        object.__setattr__(self, "question_type", derived)
        return self


class CleanQuestion(FactModel):
    """确认入库只接受公开题面。净图说明先公共，后逐问，按题卡顺序对应。"""

    title: NonBlank
    card: QuestionCard
    picture_descriptions: list[NonBlank] = Field(default_factory=list[str])

    def content(self) -> BankItemContent:
        groups = [(None, self.card.pictures), *((q.key, q.pictures) for q in self.card.questions)]
        images = [(key, p) for key, group in groups for p in group]
        if len(images) != len(self.picture_descriptions):
            raise ValueError("每幅配图必须有对应说明。")
        return BankItemContent(
            source=ExternalOrigin(kind="external"),
            title=self.title,
            structured=True,
            statement=self.card.stem,
            pictures=[
                ExternalPicture(unit_key=key, usage=p.usage, jpeg=p.jpeg, description=description)
                for (key, p), description in zip(images, self.picture_descriptions, strict=True)
            ],
            units=[
                BankUnit(key=q.key, prompt=q.prompt, responses=q.responses, draw=q.draw)
                for q in self.card.questions
            ],
        )

    @model_validator(mode="after")
    def check_face(self) -> Self:
        content = self.content()
        if not content.text_presentable() or content.card() != self.card:
            raise ValueError("公开题面或作答项不完整。")
        allowed = {"jfif", "jfif_version", "jfif_unit", "jfif_density", "dpi"}
        for pic in content.pictures:
            raw = b64decode(pic.jpeg, validate=True)
            try:
                with Image.open(BytesIO(raw), formats=["JPEG"]) as image:
                    if (
                        not raw.endswith(b"\xff\xd9")
                        or image.width * image.height > 4096 * 4096
                        or image.info.keys() - allowed
                    ):
                        raise ValueError("外部配图须为重新编码的净图。")
                    image.load()
            except (OSError, Image.DecompressionBombError) as error:
                raise ValueError("外部配图无法读取。") from error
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
    retirement_reason: Literal["ordinary", "item_error"] | None = None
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
        if (self.action == "retire") != (self.retirement_reason is not None):
            raise ValueError("停用时须明确普通停用或题目错误。")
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
    edit_mode: Literal["full", "answers", "none"] = "none"
    can_approve: bool = False
    can_reparse: bool = False
    content: BankItemContent
    proof_units: list[BankUnit] = Field(default_factory=list[BankUnit], exclude_if=lambda v: not v)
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
        question_type: QuestionType | None = None,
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
        self,
        db: Tx,
        item: BankItemView,
        actor: Ref,
        request: UUID,
        content: BankItemContent | None,
        note: str = "",
    ) -> None: ...


class NotebookItem(FactModel):
    """固定题版的公开题卡。状态为实时目录状态，不携带私有答案或个人信息。"""

    item_id: UUID
    version: Version
    title: NonBlank
    status: BankStatus
    card: QuestionCard
    strict_key: NonBlank
    seen_key: NonBlank
    picture_descriptions: list[str] = Field(default_factory=list[str])
    can_reference: bool = Field(default=False, exclude=True)


class ProofValue(FactModel):
    key: NonBlank
    value: AnswerValue


class ProofUnit(FactModel):
    key: NonBlank
    answers: list[ProofValue]
    solution: NonBlank
    basis: NonBlank


def blocked_reason(basis: str) -> str:
    """空答案必须明确说明受阻类别与具体缺口，不能把空数组当业务结论。"""
    reason, _, detail = basis.partition("：")
    if reason not in ("缺少必要条件", "配图缺失或不清", "题目条件矛盾") or not detail.strip():
        raise ValueError("受阻时请在判据中注明受阻类别和具体原因")
    return reason


class ProofAnswers(FactModel):
    units: list[ProofUnit]


class ProofVerdict(FactModel):
    key: NonBlank
    accepted: bool
    reason: NonBlank


class ProofReview(FactModel):
    units: list[ProofVerdict]


class PrepareMistake(FactModel):
    request_id: JsonUuid
    revision: NonBlank


class MistakePreparation(FactModel):
    status: Literal["pending", "ready", "blocked"]
    message: NonBlank


class PreparationService(Protocol):
    async def prepare(
        self, account: AccountView, scope: UUID, entry: UUID, command: PrepareMistake
    ) -> MistakePreparation: ...


type AdmitItem = Callable[[NotebookItem], Awaitable[bool]]


def uploaded_ref(item_id: UUID, version: int) -> Ref:
    """仅用于读取已见题面，不生成出示或供题证明。"""
    return Ref(owner="domain", type="bank_item", id=str(item_id), version=version, path="/upload")


class NotebookBank[Tx](Protocol):
    async def protect_course(self, db: Tx, course: UUID) -> None: ...

    async def require_answerable(self, db: Tx, course: UUID, fixed: Ref) -> None: ...

    async def lock_presented(
        self, db: Tx, course: UUID, fixed: Ref, request: UUID, *, admit: AdmitItem
    ) -> NotebookItem | None: ...

    async def admit_upload(
        self, db: Tx, course: UUID, question: CleanQuestion, request: UUID, *, admit: AdmitItem
    ) -> NotebookItem | None: ...

    async def notebook_items(
        self, db: Tx, course: UUID, versions: set[tuple[UUID, int]]
    ) -> dict[tuple[UUID, int], NotebookItem]: ...


class MaterialBank[Tx](ParsingBank[Tx], NotebookBank[Tx], Protocol): ...
