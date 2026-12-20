"""活动配置保存、固定读取及可选草稿缺口的公开合同。"""

from datetime import datetime
from typing import Annotated, Literal, Protocol
from uuid import UUID

from deermind.abstractions.event_reading import EventPartRef
from deermind.abstractions.events import FactModel, Ref
from deermind.foundation.system.files.uploads import JsonUUID
from deermind.foundation.system.public.errors import Issue
from deermind.product.public.authentication import AccountView
from deermind.product.public.materials import RequestId, Revision
from deermind.spaces.domain.public import QuestionCard, RichContent, TaskRef
from deermind.spaces.evaluation.public import ClaimRef
from pydantic import AwareDatetime, Field, JsonValue, StringConstraints, model_validator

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
type ControlAction = Literal["pause", "resume", "finish"]
type DirectoryView = Literal["current", "activity_tree", "activity_path", "messages"]


class ActivityRef(FactModel):
    """固定活动运行修订。"""

    activity_id: JsonUUID
    revision: Revision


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
    topic: str | None = None


class TextPart(FactModel):
    """消息中的原样文字。"""

    part_id: str
    type: Literal["text"]
    text: str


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
    gaps: list[str]


type MessagePart = Annotated[
    TextPart | ActivityNotice | QuestionPart | DetectionPlanPart, Field(discriminator="type")
]


class SubmittedAnswerView(FactModel):
    """仅公开学生实际提交的文本和受理时间。"""

    text: str
    submitted_at: datetime


class StudentQuestionPart(QuestionPart):
    """读取消息时附上这次出示的作答，原始题卡事实仍只包含题面。"""

    submitted_answers: list[SubmittedAnswerView] = Field(default_factory=list[SubmittedAnswerView])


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


class DetectionPlanRef(FactModel):
    plan_id: JsonUUID
    revision: Revision


class DetectionRoundView(FactModel):
    round_ref: Ref
    task_use_ref: Ref
    plan_ref: DetectionPlanRef
    state: Literal["open", "paused", "closed"]
    can_continue: bool


class CurrentConversation(FactModel):
    """当前活动与正在处理的输入。"""

    current_activity: ActivityView | None
    path: list[ActivityView]
    active_input_id: UUID | None
    allowed_actions: list[ControlAction]
    latest_message_seq: int
    current_round: DetectionRoundView | None = None


class RetryableWork(FactModel):
    """原发起人在当前交流位置仍可重试的请求。"""

    action: Literal[
        "interaction.handle_input", "interaction.prepare_detection", "interaction.submit_answer"
    ]
    request_id: RequestId
    execution_ref: UUID


class CurrentView(FactModel):
    current: CurrentConversation
    retryable_work: RetryableWork | None = None


class ActivityPage(FactModel):
    items: list[ActivityView]
    next_cursor: str | None


class ActivitySearchPage(ActivityPage):
    """本页匹配的活动及其祖先；祖先不占分页名额。"""

    match_ids: list[UUID]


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


class StudentInput(FactModel):
    """保持实际输入原文，当前浏览位置不进入引用。"""

    text: str | None
    attachment_refs: list[JsonUUID]
    explicit_refs: list[Ref]

    @model_validator(mode="after")
    def require_content(self) -> "StudentInput":
        # 文本去空白后为空且无附件，视为空输入。
        if not (self.text and self.text.strip()) and not self.attachment_refs:
            raise ValueError("请输入消息或附上材料。")
        return self


class LearningInputCommand(FactModel):
    """学生消息首次送达和受理不明时使用同一请求编号。"""

    request_id: RequestId
    input: StudentInput


class LearningInputAcceptance(FactModel):
    """输入及后台工作已经共同保存。"""

    request_ref: UUID
    execution_ref: UUID
    input_id: UUID


class RetryLearningWork(FactModel):
    request_id: RequestId
    execution_ref: JsonUUID


class AnswerInput(FactModel):
    text: Wording


class AnswerCommand(FactModel):
    request_id: RequestId
    submission_id: JsonUUID
    task_use_ref: Ref
    activity_ref: ActivityRef
    round_ref: Ref | None
    expected_round_revision: Revision | None = None
    answer: AnswerInput


class PrepareDetectionCommand(FactModel):
    request_id: RequestId
    goal_item_id: JsonUUID | None = None
    aspect_code: Literal["independent", "understanding", "transfer"] | None = None

    @model_validator(mode="after")
    def complete_target(self) -> "PrepareDetectionCommand":
        if (self.goal_item_id is None) != (self.aspect_code is None):
            raise ValueError("复测须同时指定目标任务和评价方面。")
        return self


# 提交事实、结果等待键和反馈执行分别定位，提交成功后反馈可能仍在处理中。
class AnswerReceipt(FactModel):
    request_ref: UUID
    submission_ref: Ref
    event_ref: UUID
    round_state: Literal["closed"] | None = None
    result_keys: list[Ref] = Field(default_factory=list[Ref])
    feedback_runtime_ref: UUID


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


class StudentTurnService(Protocol):
    """按学生身份和空间当前输入受理交流、检测准备和作答。"""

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


class ConversationService(Protocol):
    """按获准空间查询和变更活动。"""

    async def search_history(
        self,
        account: AccountView,
        scope: UUID,
        kind: ActivityType | None,
        state: RunState | None,
        since: datetime | None,
        cursor: str | None,
        limit: int,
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
