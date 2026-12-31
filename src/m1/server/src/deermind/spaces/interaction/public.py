"""活动配置保存、固定读取及可选草稿缺口的公开合同。"""

from collections.abc import AsyncIterator
from contextvars import ContextVar
from datetime import date, datetime
from hashlib import sha256
from typing import Annotated, Literal, Protocol
from uuid import UUID

from deermind.abstractions.encoding import canonical_json
from deermind.abstractions.event_reading import EventPartRef
from deermind.abstractions.events import FactModel, Ref
from deermind.abstractions.question import QuestionType, ResponseKey
from deermind.foundation.system.files.uploads import JsonUUID
from deermind.foundation.system.public.errors import Issue
from deermind.product.public.authentication import AccountView
from deermind.product.public.courses import LearningDay
from deermind.product.public.materials import RequestId, Revision
from deermind.spaces.domain.public import CardQuestion, QuestionCard, RichContent, TaskRef
from deermind.spaces.evaluation.public import ClaimRef
from pydantic import (
    AwareDatetime,
    Field,
    JsonValue,
    StringConstraints,
    field_validator,
    model_validator,
)

detection_headers: ContextVar[tuple[str, str]] = ContextVar("detection_headers", default=("", ""))

MANAGE_ACTIVITY = "interaction.manage_activity_config"
CONTROL_ACTIVITY = "interaction.control_activity"
HANDLE_INPUT = "interaction.handle_input"
SUBMIT_ANSWER = "interaction.submit_answer"
PREPARE_DETECTION = "interaction.prepare_detection"


type EvaluationMaterialRole = Literal[
    "answer",
    "help_basis",
    "question",
    "round_opened",
    "round_closed",
    "help",
    "provided_help",
    "prior_question",
    "teaching",
    "closure",
]


# 原文片段保留正式事件引用和摘要，评价解释依这些位置核对引文。
class EvaluationMaterial(FactModel):
    role: EvaluationMaterialRole
    ref: EventPartRef
    sha256: str
    content: JsonValue


class AssessmentTarget(FactModel):
    """随用题固定的评价对象，评分时沿原 Claim 及方面取证。"""

    task_ref: TaskRef
    claim_ref: ClaimRef
    aspect_codes: list[str]


class EvaluationSource(FactModel):
    """缺失的轮次、题目或帮助材料单列原因，供评价区分未知和已证实。"""

    scope_id: UUID
    trigger_event_id: UUID
    source_seq: int
    source_kind: Literal["answer", "teaching"]
    source_id: UUID
    adoption_ref: Ref
    activity_ref: Ref
    task_use_ref: Ref | None
    round_ref: Ref | None
    plan_ref: Ref | None
    task_instance_ref: Ref | None
    assessment_targets: list[AssessmentTarget] | None = None
    occurred_at: AwareDatetime
    materials: list[EvaluationMaterial]
    missing_reasons: list[str]


type ActivityType = Literal["explanation", "question_answer", "detection", "free_chat"]
type ConfigKind = Literal["blueprint", "rule", "strategy", "binding"]
type Wording = Annotated[
    str, StringConstraints(strip_whitespace=True, min_length=1, max_length=4096)
]
type NodeId = Annotated[str, StringConstraints(pattern=r"^[a-z0-9][a-z0-9_-]{0,63}$")]
type Action = Literal[
    "reply",
    "clarify",
    "wait_input",
    "start_child",
    "prepare_detection",
    "start_detection",
    "continue_detection",
    "record_answer",
    "return_parent",
    "pause",
    "finish",
    "switch",
]


type RunState = Literal["active", "waiting_child", "paused", "completed", "cancelled", "blocked"]
type ControlAction = Literal["pause", "resume", "finish", "interrupt_detection", "skip_question"]
type DirectoryView = Literal["current", "activity_tree", "activity_path", "messages"]


class ActivityRef(FactModel):
    """固定活动运行修订。"""

    activity_id: JsonUUID
    revision: Revision


class LessonStep(FactModel):
    key: NodeId
    text: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=100)]


class LessonProgress(FactModel):
    purpose: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=240)]
    plan: list[LessonStep] = Field(default_factory=list[LessonStep], max_length=12)
    current_step: NodeId | None = None

    @model_validator(mode="after")
    def consistent_position(self) -> "LessonProgress":
        keys = {s.key for s in self.plan}
        if (
            len(keys) != len(self.plan)
            or self.current_step is not None
            and self.current_step not in keys
        ):
            raise ValueError("教学步骤键不得重复，当前位置必须属于本次计划。")
        return self


class ActivityView(FactModel):
    """目录和当前路径共同使用的活动摘要。"""

    activity_ref: ActivityRef
    type: ActivityType
    name: str
    started_at: datetime
    parent_id: UUID | None
    root_id: UUID
    node_id: str
    run_state: RunState
    first_message_ref: UUID
    has_children: bool
    lesson: LessonProgress | None = None
    topic: str | None = None


class TextPart(FactModel):
    """消息中的原样文字。"""

    part_id: str
    type: Literal["text"]
    text: str
    textbook_pages: list[str] = Field(default_factory=list)
    textbook_node_id: str | None = None


class ActivityNotice(FactModel):
    """已保存的活动变动提示。"""

    part_id: str
    type: Literal["activity_notice"]
    text: str


class QuestionPart(FactModel):
    """题目卡片固定本次使用身份，练习和正式检测只带题面。"""

    part_id: str
    type: Literal["question"]
    title: str
    purpose: Literal["example", "practice", "detection"]
    task_use_ref: Ref
    statement: RichContent
    card: QuestionCard | None = Field(default=None, exclude_if=lambda v: v is None)
    worked_solution: RichContent | None = None

    @model_validator(mode="after")
    def check_visibility(self) -> "QuestionPart":
        # 题干须为陈述角色；仅例题可带参考答案，且答案角色须为 reference。
        if self.statement.role != "statement" or (
            self.worked_solution is not None
            and (self.purpose != "example" or self.worked_solution.role != "reference")
        ):
            raise ValueError("Question card cannot expose a reference answer")
        return self


class DetectionPlanPart(FactModel):
    part_id: str
    type: Literal["detection_plan"]
    plan_ref: Ref
    question_count: int
    topics: list[str] = Field(default_factory=list[str])
    gaps: list[str]


type MessagePart = Annotated[
    TextPart | ActivityNotice | QuestionPart | DetectionPlanPart, Field(discriminator="type")
]


type Coord = Annotated[int, Field(ge=0, le=999)]
type Point = Annotated[list[Coord], Field(min_length=2, max_length=2)]


class RegisterImage(FactModel):
    request_id: RequestId
    task_use_ref: Ref
    unit_key: str = Field(min_length=1, max_length=256)
    media_type: Literal["image/jpeg", "image/png"]
    byte_count: int = Field(ge=1, le=32 * 1024 * 1024)
    sha256: str = Field(pattern=r"^[0-9a-f]{64}$")
    round_ref: Ref | None = None


class ImageStatus(FactModel):
    image_id: UUID
    status: Literal["pending", "ready", "bound", "expired"]
    expires_at: datetime | None


class AnswerImageService(Protocol):
    async def register(
        self, account: AccountView, scope: UUID, spec: RegisterImage
    ) -> ImageStatus: ...
    async def expire(self) -> None: ...
    async def status(self, account: AccountView, scope: UUID, image: UUID) -> ImageStatus: ...
    async def content(
        self, account: AccountView, scope: UUID, image: UUID
    ) -> tuple[str, bytes]: ...
    async def upload(
        self,
        account: AccountView,
        scope: UUID,
        image: UUID,
        media: str,
        chunks: AsyncIterator[bytes],
    ) -> ImageStatus: ...


class AnswerText(FactModel):
    type: Literal["text", "formula"]
    value: str = Field(min_length=1, max_length=4096)


class AnswerInk(FactModel):
    type: Literal["ink"]
    picture_index: int = Field(ge=0)
    strokes: list[list[Point]] = Field(min_length=1)

    @model_validator(mode="after")
    def drawn(self) -> "AnswerInk":
        if not any(stroke and any(p != stroke[0] for p in stroke[1:]) for stroke in self.strokes):
            raise ValueError("作图至少需要一条有效笔迹。")
        return self

    @property
    def coordinates(self) -> str:
        return ";".join(" ".join(f"{x},{y}" for x, y in line) for line in self.strokes)


type Writing = Annotated[AnswerText | AnswerInk, Field(discriminator="type")]
type ResponseValue = str | bool | list[str] | Annotated[list[Writing], Field(max_length=64)] | None


class ResponseAnswer(FactModel):
    key: ResponseKey
    value: ResponseValue

    @field_validator("value")
    @classmethod
    def normalize_empty(cls, value: ResponseValue) -> ResponseValue:
        if isinstance(value, str) and not value.strip():
            return None
        if isinstance(value, list) and all(
            isinstance(b, AnswerText) and not b.value.strip() for b in value
        ):
            return None
        return value

    @property
    def text(self) -> str:
        if self.value is None:
            return ""
        if isinstance(self.value, bool):
            return "正确" if self.value else "错误"
        if isinstance(self.value, str):
            return self.value
        return "".join(
            b.value if isinstance(b, AnswerText) else b if isinstance(b, str) else "【作图】"
            for b in self.value
        )


class BlankPosition(FactModel):
    unit_key: str = Field(min_length=1)
    response_key: ResponseKey


class AnswerPart(FactModel):
    unit_key: str = Field(min_length=1)
    responses: list[ResponseAnswer] = Field(min_length=1)
    image_ids: list[JsonUUID] = Field(default_factory=list[UUID], max_length=6)
    image_targets: dict[JsonUUID, list[ResponseKey]] = Field(default_factory=dict[UUID, list[str]])

    def photos_for(self, key: str) -> list[UUID]:
        return [
            image
            for image in self.image_ids
            if image not in self.image_targets or key in self.image_targets[image]
        ]

    @property
    def missing(self) -> list[str]:
        return [r.key for r in self.responses if r.value is None and not self.photos_for(r.key)]

    def check_question(self, question: CardQuestion) -> int:
        """冻结题面决定每项的可用控件。只累计学生书写的文字、公式和坐标。"""
        keys = [r.key for r in question.responses]
        if [r.key for r in self.responses] != keys or len(keys) != len(set(keys)):
            raise ValueError("请按题面顺序逐项提交作答。")
        if len(set(self.image_ids)) != len(self.image_ids) or not set(self.image_targets) <= set(
            self.image_ids
        ):
            raise ValueError("照片未关联本问或重复关联。")
        written = {r.key for r in question.responses if r.kind in {"blank", "free"}}
        if any(not set(self.image_targets.get(image, keys)) <= written for image in self.image_ids):
            raise ValueError("照片范围无效。只能用于填空或自由作答，选择和判断请直接点选。")
        for targets in self.image_targets.values():
            if not targets or len(set(targets)) != len(targets) or not set(targets) <= set(keys):
                raise ValueError("照片的作答范围无效。")
        size = 0
        for item, response in zip(question.responses, self.responses, strict=True):
            value = response.value
            if value is None:
                continue
            if item.kind == "free":
                if not isinstance(value, list):
                    raise ValueError("自由作答须提交文字、公式或笔迹。")
                for block in value:
                    if isinstance(block, AnswerInk):
                        canvases = [
                            n for n, p in enumerate(question.pictures) if p.usage == "canvas"
                        ]
                        if not question.draw or block.picture_index not in (canvases or [0]):
                            raise ValueError("笔迹与本问底图不匹配。")
                        size += len(block.coordinates)
                    elif isinstance(block, AnswerText):
                        size += len(block.value)
                    else:
                        raise ValueError("自由作答不能提交选项。")
            elif isinstance(value, list):
                choices = [v for v in value if isinstance(v, str)]
                if len(choices) != len(value) or not item.accepts(choices):
                    raise ValueError("请选择本项有效且不重复的选项。")
            elif not item.accepts(value):
                raise ValueError("作答类型或选项与题面不符。")
            elif item.kind == "blank" and isinstance(value, str):
                size += len(value)
        return size


class AnswerInput(FactModel):
    parts: list[AnswerPart] = Field(min_length=1, max_length=100)
    confirmed_blanks: list[BlankPosition] = Field(default_factory=list[BlankPosition])
    confirmed_digest: str | None = Field(default=None, pattern=r"^[0-9a-f]{64}$")

    @property
    def photos(self) -> list[UUID]:
        return list(dict.fromkeys(image for part in self.parts for image in part.image_ids))

    @property
    def text(self) -> str:
        """仅用于对话摘要，判题、图像还原和证据均按实际作答项读取。"""
        lines: list[str] = []
        for i, part in enumerate(self.parts, 1):
            prefix = f"【第{i}问】" if len(self.parts) > 1 else ""
            row = "、".join(r.text for r in part.responses)
            photos = "".join(f"【照片{self.photos.index(p) + 1}】" for p in part.image_ids)
            lines.append(prefix + row + photos)
        return "\n".join(lines)

    @model_validator(mode="after")
    def check_size(self) -> "AnswerInput":
        if not self.photos and all(r.value is None for p in self.parts for r in p.responses):
            raise ValueError("请至少填写一项作答。")
        if len(self.photos) > 6:
            raise ValueError("每题最多提交六张不同照片。")
        if len(canonical_json(self.model_dump(mode="json")).encode()) > 24000:
            raise ValueError("作答数据超过 24000 字节，请精简后再提交。")
        return self

    def check_card(self, use: Ref, card: QuestionCard | None) -> None:
        if card is None:
            raise ValueError("本题缺少作答结构，请重新出题。")
        keys = [q.key for q in card.questions]
        if len(set(keys)) != len(keys) or [x.unit_key for x in self.parts] != keys:
            raise ValueError("请按出示顺序提交每个小问。")
        size = sum(p.check_question(q) for p, q in zip(self.parts, card.questions, strict=True))
        if size > 4096:
            raise ValueError("文字、公式与笔迹超过 4096 字符，请精简后再提交。")
        blanks = [
            BlankPosition(unit_key=p.unit_key, response_key=k)
            for p in self.parts
            for k in p.missing
        ]
        if blanks != self.confirmed_blanks:
            raise ValueError("请确认本次留空的位置。")
        payload = self.model_dump(mode="json", exclude={"confirmed_digest"})
        payload["task_use_ref"] = use.model_dump(mode="json", exclude_none=True)
        digest = sha256(canonical_json(payload).encode()).hexdigest() if blanks else None
        if self.confirmed_digest != digest:
            raise ValueError("作答已变化，请重新确认。")


class UnitResult(FactModel):
    """仅反馈学生已答部分，确认空缺和错误分别定位到本问作答项。"""

    unit_key: str
    status: Literal["correct", "incorrect", "unknown", "unanswered"]
    missing_keys: list[str]
    incorrect_keys: list[str]
    reason: str


class SubmittedAnswerView(FactModel):
    """按小问返回本次提交原件及其时间。"""

    text: str
    parts: list[AnswerPart]
    submitted_at: datetime
    grading_state: Literal["pending", "ready", "failed", "invalid"] | None = None
    unit_results: list[UnitResult] = Field(default_factory=list[UnitResult])


class StudentQuestionPart(QuestionPart):
    """读取消息时附上这次出示的作答，原始题卡事实仍只包含题面。"""

    submitted_answers: list[SubmittedAnswerView] = Field(default_factory=list[SubmittedAnswerView])


class MaterialReference(FactModel):
    kind: Literal["material"]
    source: Ref


class PageReference(FactModel):
    kind: Literal["page"]
    tree_id: JsonUUID
    page_id: JsonUUID
    box: list[Annotated[int, Field(strict=True, ge=0, le=1000)]] | None = Field(
        default=None, min_length=4, max_length=4
    )

    @model_validator(mode="after")
    def valid_region(self) -> "PageReference":
        if self.box:
            left, top, right, bottom = self.box
            if left >= right or top >= bottom:
                raise ValueError("请在教材原页框选有宽度和高度的区域。")
        return self


class AbilityReference(FactModel):
    kind: Literal["ability"]
    item_id: JsonUUID
    task_ref: TaskRef
    aspect: Literal["independent", "understanding", "transfer"] | None = None


class MistakeReference(FactModel):
    kind: Literal["mistake"]
    entry_id: JsonUUID
    revision: str = Field(pattern="^[0-9a-f]{64}$")
    focus_unit_key: str | None = Field(default=None, min_length=1, max_length=160)


type StudyReference = Annotated[
    MaterialReference | PageReference | AbilityReference | MistakeReference,
    Field(discriminator="kind"),
]
type StudyIntent = Literal["explain", "practice", "redo", "detect", "retest"]


class DetectionResult(FactModel):
    ordinal: int
    task_use_id: UUID | None
    instance_ref: Ref | None
    submission_id: UUID | None
    status: Literal[
        "correct",
        "incorrect",
        "partial",
        "uncertain",
        "pending",
        "skipped",
        "unmeasured",
        "failed",
        "invalid",
        "insufficient",
    ]
    feedback: str
    unit_results: list[UnitResult]
    collection: Literal["added", "existing", "unconfirmed", "not_applicable"]
    entry_id: UUID | None


class MessageView(FactModel):
    """正式提供的聊天消息。"""

    message_id: UUID
    message_seq: int
    role: Literal["student", "assistant", "system"]
    parts: list[
        Annotated[
            TextPart | ActivityNotice | StudentQuestionPart | DetectionPlanPart,
            Field(discriminator="type"),
        ]
    ]
    activity_ref: ActivityRef | None
    committed_at: datetime
    detection_results: list[DetectionResult] = Field(default_factory=list[DetectionResult])
    reference: StudyReference | None = None


class DetectionPlanRef(FactModel):
    plan_id: JsonUUID
    revision: Revision


class DetectionRoundView(FactModel):
    round_ref: Ref
    task_use_ref: Ref
    plan_ref: DetectionPlanRef
    state: Literal["open", "paused", "closed"]
    can_continue: bool
    ordinal: int = 1
    total: int = 1


class CurrentConversation(FactModel):
    """当前活动与正在处理的输入。"""

    current_activity: ActivityView | None
    path: list[ActivityView]
    active_input_id: UUID | None
    allowed_actions: list[ControlAction]
    latest_message_seq: int
    current_round: DetectionRoundView | None = None
    prepared_plan: DetectionPlanRef | None = None


class RetryableWork(FactModel):
    """原发起人在当前交流位置仍可重试的请求。"""

    action: Literal[
        "interaction.handle_input", "interaction.prepare_detection", "interaction.submit_answer"
    ]
    request_id: RequestId
    execution_ref: UUID


class CurrentView(FactModel):
    occupied: bool = False
    current: CurrentConversation
    retryable_work: RetryableWork | None = None


class ActivityPage(FactModel):
    items: list[ActivityView]
    next_cursor: str | None


type RecordKind = Literal["teaching", "detection", "chat", "challenge"]
type RecordStatus = Literal[
    "active", "paused", "ended", "done", "expired", "interrupted", "pending"
]


type RecordFilter = Literal["all", "teaching", "detection", "chat", "challenge"]


class LearningRecord(FactModel):
    """按根活动展示，继续学习时使用实际叶活动。"""

    root_id: UUID
    kind: RecordKind
    status: RecordStatus
    last_at: datetime
    resume: ActivityView | None


class ActivitySearchPage(ActivityPage):
    """本页匹配的活动及其祖先；祖先不占分页名额。"""

    match_ids: list[UUID]
    continuable_ids: list[UUID]
    record_count: int | None = None
    records: list[LearningRecord] = Field(default_factory=list[LearningRecord])


# upper_seq 固定本次回看上界，last_seq 定位已读消息位置。
class MessagePage(FactModel):
    items: list[MessageView]
    next_cursor: str | None
    last_seq: int
    upper_seq: int


class ActivityCommand(FactModel):
    """暂停、恢复或结束固定修订。"""

    request_id: RequestId
    activity_ref: ActivityRef
    expected_activity_revision: Revision
    expected_path_revision: int = Field(ge=0)
    action: ControlAction


# 开轮同时核对当前活动修订与已准备题单版本，避免并发操作开启旧题。
class OpenDetectionRound(FactModel):
    request_id: RequestId
    action: Literal["start_detection", "continue_detection"]
    activity_ref: ActivityRef
    expected_activity_revision: Revision
    plan_ref: DetectionPlanRef


class ActivityControlResult(FactModel):
    current: CurrentConversation
    outcome: Literal["changed", "stopped", "already_committed"]
    committed_refs: list[Ref]


class ActivityControlReceipt(FactModel):
    request_ref: UUID
    result: ActivityControlResult


class MistakeAction(FactModel):
    entry_id: JsonUUID
    revision: str = Field(pattern="^[0-9a-f]{64}$")
    action: Literal["explain", "redo", "practice"]
    focus_unit_key: str | None = Field(default=None, min_length=1, max_length=160)

    @model_validator(mode="after")
    def entire_question(self) -> "MistakeAction":
        if self.action != "explain" and self.focus_unit_key is not None:
            raise ValueError("练习只能使用整题。")
        return self


class StudentMessage(FactModel):
    """保持实际输入原文，当前浏览位置不进入引用。"""

    text: str | None
    attachment_refs: list[JsonUUID]
    explicit_refs: list[Ref]

    @model_validator(mode="after")
    def require_content(self) -> "StudentMessage":
        # 文本去空白后为空且无附件，视为空输入。
        if not (self.text and self.text.strip()) and not self.attachment_refs:
            raise ValueError("请输入消息或附上材料。")
        return self


class StudentInput(StudentMessage):
    reference: StudyReference | None = Field(default=None, exclude_if=lambda v: v is None)
    intent: StudyIntent | None = Field(default=None, exclude_if=lambda v: v is None)
    mistake: MistakeAction | None = Field(default=None, exclude_if=lambda v: v is None)

    @property
    def materials(self) -> list[Ref]:
        if isinstance(self.reference, MaterialReference):
            return [self.reference.source]
        return self.explicit_refs

    @property
    def selected_mistake(self) -> MistakeReference | MistakeAction | None:
        return self.reference if isinstance(self.reference, MistakeReference) else self.mistake


class LearningInputCommand(FactModel):
    """学生消息首次送达和受理不明时使用同一请求编号。"""

    request_id: RequestId
    input: StudentMessage
    mistake: MistakeAction | None = Field(default=None, exclude_if=lambda v: v is None)
    entry: Literal["home", "reading", "activity"]
    expected_path_revision: int = Field(ge=0)
    activity_ref: ActivityRef | None = None

    reference: StudyReference | None = Field(default=None, exclude_if=lambda v: v is None)
    intent: StudyIntent | None = Field(default=None, exclude_if=lambda v: v is None)

    @model_validator(mode="after")
    def validate_entry(self) -> "LearningInputCommand":
        if (
            len(self.input.explicit_refs)
            + int(self.reference is not None)
            + int(self.mistake is not None)
            > 1
        ):
            raise ValueError("每条消息只能引用一份材料。")
        if self.mistake and (self.entry != "home" or self.input.attachment_refs):
            raise ValueError("从错题本进入讲练时只指定一道原题。")
        if self.intent and not self.reference:
            raise ValueError("请先指定本次操作的材料。")
        if self.intent in ("detect", "retest"):
            raise ValueError("请通过题单入口发起检测。")
        if self.intent == "redo" and not isinstance(self.reference, MistakeReference):
            raise ValueError("请指定要重做的原题。")
        if (self.entry == "activity") != (self.activity_ref is not None):
            raise ValueError("在活动中追问需要指定当前活动，首页不能携带旧活动。")
        if self.entry == "reading" and not (
            self.input.explicit_refs
            or isinstance(self.reference, (MaterialReference, PageReference))
        ):
            raise ValueError("请指定正在阅读的教材内容。")
        return self

    def student_input(self) -> StudentInput:
        reference = self.reference
        intent = self.intent
        if self.input.explicit_refs:
            reference = MaterialReference(kind="material", source=self.input.explicit_refs[0])
        elif self.mistake:
            reference = MistakeReference(
                kind="mistake",
                entry_id=self.mistake.entry_id,
                revision=self.mistake.revision,
                focus_unit_key=self.mistake.focus_unit_key,
            )
            intent = self.mistake.action
        return StudentInput(
            text=self.input.text,
            attachment_refs=self.input.attachment_refs,
            explicit_refs=[],
            reference=reference,
            intent=intent,
        )


class LearningInputAcceptance(FactModel):
    """输入及后台工作已经共同保存。"""

    request_ref: UUID
    execution_ref: UUID
    input_id: UUID


class RetryLearningWork(FactModel):
    request_id: RequestId
    execution_ref: JsonUUID


class AnswerCommand(FactModel):
    request_id: RequestId
    submission_id: JsonUUID
    task_use_ref: Ref
    activity_ref: ActivityRef
    round_ref: Ref | None
    expected_round_revision: Revision | None = None
    expected_path_revision: int = Field(ge=0)
    answer: AnswerInput


class PrepareDetectionCommand(FactModel):
    request_id: RequestId
    purpose: Literal["test", "retest"] = "test"
    goal_item_id: JsonUUID | None = None
    aspect_code: Literal["independent", "understanding", "transfer"] | None = None
    chapter_ids: list[JsonUUID] = Field(default_factory=list[UUID])
    goal_item_ids: list[JsonUUID] = Field(default_factory=list[UUID])
    target_basis_id: JsonUUID | None = None
    message: str | None = Field(default=None, min_length=1, max_length=500)
    expected_path_revision: int | None = Field(default=None, ge=0)

    @model_validator(mode="after")
    def complete_target(self) -> "PrepareDetectionCommand":
        modes = sum((bool(self.goal_item_id), bool(self.goal_item_ids), bool(self.chapter_ids)))
        if modes > 1 or (self.aspect_code and not self.goal_item_id):
            raise ValueError("请指定单一检测范围，只有单项能力可以选择评价方面。")
        if self.purpose == "retest" and not self.aspect_code:
            raise ValueError("复测须同时指定目标任务和评价方面。")
        if modes and not self.target_basis_id:
            raise ValueError("请重新读取当前学习目标。")
        if self.message is not None and not self.message.strip():
            raise ValueError("检测请求不能为空。")
        return self


# 提交事实、结果等待键和反馈执行分别定位，提交成功后反馈可能仍在处理中。
class AnswerReceipt(FactModel):
    request_ref: UUID
    submission_ref: Ref
    event_ref: UUID
    round_state: Literal["closed"] | None = None
    result_keys: list[Ref] = Field(default_factory=list[Ref])
    feedback_runtime_ref: UUID | None


class StopReply(FactModel):
    """停止当前输入继续提交结果，保留已经保存的事实。"""

    request_id: RequestId
    action: Literal["stop_reply"]
    target_input_id: JsonUUID


class LearningTurnResult(FactModel):
    """固定已保存的当前回复和此次输入的结束结果。"""

    input_id: UUID
    message_refs: list[UUID]
    current: CurrentConversation
    outcome: Literal["completed", "needs_input", "blocked", "failed", "cancelled"]


class DailyCommand(FactModel):
    request_id: RequestId
    day: LearningDay
    action: Literal["prepare", "start"]
    challenge_ref: JsonUUID | None = None

    @model_validator(mode="after")
    def require_arrangement(self) -> "DailyCommand":
        if (self.action == "start") != (self.challenge_ref is not None):
            raise ValueError("开始挑战时必须指定当天安排。")
        return self


class DailyReceipt(FactModel):
    challenge_ref: UUID
    activity_id: UUID | None
    invalid: bool


class StudentTurnService(Protocol):
    """按学生身份和空间当前输入受理交流、检测准备和作答。"""

    async def daily_challenge(
        self, account: AccountView, scope: UUID, command: DailyCommand
    ) -> DailyReceipt: ...

    async def prepare_detection(
        self,
        account: AccountView,
        scope: UUID,
        command: PrepareDetectionCommand,
    ) -> LearningInputAcceptance: ...

    async def submit_answer(
        self, account: AccountView, scope: UUID, command: AnswerCommand
    ) -> AnswerReceipt:
        """核对活动和题目引用后受理作答，返回已提交的身份与收据。"""
        ...

    async def accept(
        self, account: AccountView, scope: UUID, command: LearningInputCommand
    ) -> LearningInputAcceptance: ...

    async def stop(
        self, account: AccountView, scope: UUID, command: StopReply
    ) -> ActivityControlReceipt:
        """沿目标输入定位当前交流执行，重复停止请求可回读原结果。"""
        ...

    async def retry(
        self, account: AccountView, scope: UUID, command: RetryLearningWork
    ) -> LearningInputAcceptance:
        """仅原发起人可重试此空间内符合执行状态和采用依据的请求。"""
        ...

    async def check_space(self, account: AccountView, scope: UUID) -> None: ...


class DetectionRoundService(Protocol):
    """按已准备的题单开启或继续一轮正式检测。"""

    async def open(
        self,
        account: AccountView,
        scope: UUID,
        command: OpenDetectionRound,
    ) -> ActivityControlReceipt:
        """核对活动修订、题单版本和题目接触记录，再登记轮次与题目使用。"""
        ...


# 客户端上报指定消息片段的呈现情况，服务端按消息归属与呈现编号核对。
class PresentationCommand(FactModel):
    presentation_id: JsonUUID
    surface: Literal["chat", "history", "textbook"]
    resource_ref: Ref
    content_part_refs: Annotated[list[Ref], Field(max_length=32)]
    client_reported_at: Annotated[AwareDatetime, Field(strict=False)] | None = None


class PresentationReceipt(FactModel):
    presentation_ref: Ref
    received_at: datetime


type MistakeSource = Literal["detection", "upload"]


class MistakeCounts(FactModel):
    all: int
    detection: int
    upload: int


class MistakeSummary(FactModel):
    entry_id: UUID
    revision: str
    title: str
    retired: bool
    excerpt: str
    question_type: QuestionType
    sources: list[MistakeSource]
    collected_at: AwareDatetime


class MistakePage(FactModel):
    items: list[MistakeSummary]
    counts: MistakeCounts
    next_cursor: UUID | None


class MistakeOrigin(FactModel):
    source: MistakeSource
    collected_at: AwareDatetime
    activity_id: UUID | None
    message_id: UUID | None


class MistakeDetail(MistakeSummary):
    card: QuestionCard
    origins: list[MistakeOrigin]


class RemoveMistake(FactModel):
    request_id: JsonUUID
    revision: Annotated[str, Field(pattern="^[a-f0-9]{64}$")]


class MistakeRemovedReceipt(FactModel):
    request_id: UUID
    entry_id: UUID


class MistakeService(Protocol):
    async def page(
        self,
        account: AccountView,
        scope: UUID,
        query: str,
        source: MistakeSource | None,
        question_type: QuestionType | None,
        cursor: UUID | None,
        limit: int,
    ) -> MistakePage: ...

    async def detail(self, account: AccountView, scope: UUID, entry: UUID) -> MistakeDetail: ...

    async def remove(
        self, account: AccountView, scope: UUID, entry: UUID, command: RemoveMistake
    ) -> MistakeRemovedReceipt: ...


class ConversationService(Protocol):
    """按获准空间查询和变更活动。"""

    async def rotate_page(self, account: AccountView, scope: UUID) -> int: ...

    async def search_history(
        self,
        account: AccountView,
        scope: UUID,
        kind: ActivityType | None,
        state: RunState | None,
        since: datetime | None,
        cursor: str | None,
        limit: int,
        keyword: str = "",
        learning_only: bool = False,
        continuable: bool = False,
        day: date | None = None,
        record_type: RecordFilter | None = None,
        record_status: RecordStatus | None = None,
    ) -> ActivitySearchPage: ...

    async def read(
        self,
        account: AccountView,
        scope: UUID,
        view: DirectoryView,
        *,
        activity: UUID | None,
        anchor: UUID | None,
        after: int,
        cursor: str | None,
        limit: int,
    ) -> CurrentView | ActivityPage | MessagePage:
        """按视图读取当前活动、目录或消息，消息续页固定首屏范围。"""
        ...

    async def control(
        self, account: AccountView, scope: UUID, command: ActivityCommand
    ) -> ActivityControlReceipt: ...

    async def record_presentation(
        self, account: AccountView, scope: UUID, command: PresentationCommand
    ) -> PresentationReceipt:
        """按消息片段登记客户端呈现报告，核对空间归属与重复报告的内容。"""
        ...


class Fallback(FactModel):
    action: Literal["clarify", "wait_input", "blocked"]
    explanation: Wording


class BlueprintNode(FactModel):
    node_id: NodeId
    name: Wording
    purpose: Wording
    required_inputs: list[Wording]
    execution_guidance: Wording
    outputs: list[Wording]
    allowed_actions: list[Action]
    fallback: Fallback


class RequiredFact(FactModel):
    code: Literal[
        "plan_confirmed", "round_closed", "plan_has_next", "child_finished", "result_ready"
    ]
    value: bool


# 程序事实与语义条件分别核对，要求证据时转移还须有原文引文。
class Transition(FactModel):
    transition_id: NodeId
    source_node_id: NodeId
    target_node_id: NodeId
    order: Annotated[int, Field(ge=1)]
    when: Literal[
        "on_enter", "on_input", "after_reply", "on_child_return", "on_result", "on_control"
    ]
    condition_text: Wording | None = None
    required_facts: list[RequiredFact]
    evidence_required: bool


class BlueprintDefinition(FactModel):
    activity_type: ActivityType
    nodes: list[BlueprintNode] = Field(min_length=2)
    transitions: list[Transition]


class RuleDefinition(FactModel):
    activity_type: ActivityType
    name: Wording
    applies_when: Wording
    requirement: Wording
    basis: Wording
    limitations: list[Wording]
    enabled: bool


class StrategyDefinition(FactModel):
    activity_type: ActivityType
    name: Wording
    purpose: Wording
    applicability: Wording
    materials: list[Wording]
    approach: Wording
    adaptation: Wording
    finish_conditions: Wording
    enabled: bool


class LocalBinding(FactModel):
    rule_ids: list[JsonUUID]
    strategy_ids: list[JsonUUID]


class BindingDefinition(FactModel):
    activity_type: ActivityType
    activity: LocalBinding
    nodes: dict[NodeId, LocalBinding]


class SaveBase(FactModel):
    request_id: RequestId
    config_ref: Ref | None
    expected_revision: Revision | None


class SaveBlueprint(SaveBase):
    config_kind: Literal["blueprint"]
    definition: BlueprintDefinition


class SaveRule(SaveBase):
    config_kind: Literal["rule"]
    definition: RuleDefinition


class SaveStrategy(SaveBase):
    config_kind: Literal["strategy"]
    definition: StrategyDefinition


class SaveBinding(SaveBase):
    config_kind: Literal["binding"]
    definition: BindingDefinition


type ConfigCommand = Annotated[
    SaveBlueprint | SaveRule | SaveStrategy | SaveBinding, Field(discriminator="config_kind")
]


class BoundRule(FactModel):
    ref: Ref
    definition: RuleDefinition


class BoundStrategy(FactModel):
    ref: Ref
    definition: StrategyDefinition


# 解析包固定蓝图、绑定及规则策略的修订，使活动可重读当时的行为约束。
class ResolvedActivityConfig(FactModel):
    activity_type: ActivityType
    blueprint_ref: Ref
    binding_ref: Ref
    blueprint: BlueprintDefinition
    binding: BindingDefinition
    rules: list[BoundRule]
    strategies: list[BoundStrategy]


class ConfigView(FactModel):
    config_ref: Ref
    definition: ResolvedActivityConfig
    gaps: list[Issue]
    usage_refs: list[Ref]


class ConfigResult(FactModel):
    config_ref: Ref
    definition_ref: Ref
    affected_refs: list[Ref]
    gaps: list[Issue]


class ConfigReceipt(FactModel):
    request_ref: UUID
    result: ConfigResult


class ActivityConfigService(Protocol):
    """按活动类型保存蓝图、规则、策略及其绑定，版本可固定回读。"""

    async def detail(self, activity_type: ActivityType, config_id: UUID | None) -> ConfigView: ...

    async def save(
        self, principal: UUID, activity_type: ActivityType, body: ConfigCommand
    ) -> ConfigReceipt:
        """核对配置包基线后保存受影响修订，与解析后的配置包一并提交。"""
        ...
