"""学习助手候选只表达本增量允许的回复，正式状态由程序决定。"""

from typing import Annotated, Literal, Self

from deermind.abstractions.events import FactModel
from deermind.spaces.interaction.detection_plans import DetectionScope
from deermind.spaces.interaction.memory_facts import Remember
from deermind.spaces.interaction.teaching_flow import TeachingProposal
from deermind.spaces.interaction.teaching_questions import TeachingQuestion
from pydantic import Field, StringConstraints, model_validator


class ActivitySignal(FactModel):
    """本轮原话及其含义，程序复核活动、对象和状态。"""

    action: Literal["finish", "finish_tree", "confirmed", "pause", "resume", "open_round"]
    quote: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=512)]
    resume_id: str | None = None

    @model_validator(mode="after")
    def require_resume_target(self) -> Self:
        if self.action == "resume" and not self.resume_id:
            raise ValueError("resume 需要已暂停活动的编号。结束子活动并回到父活动应使用 finish。")
        return self


class ResponseFeedback(FactModel):
    unit_key: str
    response_key: str
    result: Literal["correct", "wrong", "omitted", "abstain", "unclear"]
    reason: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=512)]


class HelpDeclaration(FactModel):
    unit_key: str
    response_key: str
    quote: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=512)]


class UnitFeedback(FactModel):
    """语义判题只能引用原小问中的已答项，不回填答案或覆盖程序的判题结果。"""

    unit_key: str
    status: Literal["correct", "incorrect", "unknown"]
    incorrect_keys: list[str]
    reason: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=512)]


# 模型只能提议措辞与动作，结束活动、开轮及记忆保存由程序复核后执行。
class ReplyCandidate(FactModel):
    intent: Literal[
        "free_chat",
        "activity_control",
        "clarify",
        "explanation",
        "learning",
        "feedback",
        "detection",
        "detection_help",
        "memory_summary",
    ]
    wording: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=4096)]
    topic: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=48)]
    teaching: TeachingProposal | None = None
    activity_signal: ActivitySignal | None = None
    ready_for_feedback: bool = False
    question: TeachingQuestion | None = None
    cancel_practice: bool = False
    detection_scope: DetectionScope | None = None
    verdict: Literal["correct", "incorrect", "partial", "uncertain"] | None = None
    response_results: list[ResponseFeedback] = Field(default_factory=list[ResponseFeedback])
    external_help: HelpDeclaration | None = None
    unit_results: list[UnitFeedback] = Field(default_factory=list[UnitFeedback], max_length=100)
    help_quote: str | None = None
    use_latest_evaluation: bool = False
    memory: Remember | None = None
