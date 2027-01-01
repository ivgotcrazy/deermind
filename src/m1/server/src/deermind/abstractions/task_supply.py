"""Interaction 和 Domain 共享的供题请求及结果事实。"""

from typing import Annotated, Literal, Self
from uuid import UUID

from pydantic import Field, JsonValue, model_validator

from deermind.abstractions.events import EventPayload, FactModel, Ref
from deermind.abstractions.hashing import digest
from deermind.abstractions.question import QuestionType

REQUESTED = "TaskSupplyRequested"
COMPLETED = "DomainTaskSupplyCompleted"
type SupplyPurpose = Literal["example", "practice", "assessment"]


def review_digest(check: Ref, payload: dict[str, JsonValue]) -> str:
    """把本次复核与发题凭据、题版、任务和评价方面固定在同一份快照中。"""
    return digest(
        [
            check.model_dump(mode="json"),
            *[
                payload.get(k)
                for k in (
                    "item_id",
                    "item_version",
                    "generated",
                    "claim_aspects",
                    "question",
                    "review_candidate_ref",
                    "review",
                )
            ],
        ]
    )


class NotebookTarget(FactModel):
    """服务端从有效个人来源锁定本次点名的整题，不能代表常规供题资格。"""

    action: Literal["redo", "similar"]
    entry_id: UUID
    revision: str = Field(min_length=1)
    item_id: UUID
    version: int = Field(ge=1)
    strict_key: str = Field(pattern=r"^[0-9a-f]{64}$")


class PracticeStep(FactModel):
    """只练指定一步时，保留学生原话和原题设问依据。"""

    action: Literal["calculation", "setup", "other"]
    quote: str = Field(min_length=1, max_length=160, pattern=r"\S")
    source: str = Field(min_length=1, max_length=240, pattern=r"\S")


class TaskSupplyRequested(EventPayload):
    """供题请求正文：用途、题目/方法/约束、已接触实例与所需数量。"""

    request_ref: Ref
    supply_input_ref: Ref
    parent_execution: UUID | None = Field(default=None, exclude_if=lambda v: v is None)
    domain_id: UUID
    course_id: UUID | None = None
    claim_aspects: list[Ref] = Field(default_factory=list[Ref])
    # 学生可在首条消息索题；供题时活动尚未创建，实际归属由呈现事实记录。
    activity_ref: Ref | None
    purpose: SupplyPurpose
    task_ref: Ref | None
    allowed_method_refs: list[Ref]
    assessment_constraints_ref: Ref
    assessment_constraints: str | None
    method_source_refs: list[Ref]
    transfer_role: Literal["A", "B", "C"] | None = None
    last_transfer_role: str | None = None
    exposure_refs: list[Ref]
    exposed_instances: list[Ref] | None
    # 明确指定每题的小问数时才约束作答区数量，count 仍指题数。
    question_type: QuestionType | None = None
    practice_request: Ref | None = None
    repeat_ref: Ref | None = None
    practice_step: PracticeStep | None = Field(default=None, exclude_if=lambda v: v is None)
    notebook: NotebookTarget | None = Field(default=None, exclude_if=lambda v: v is None)
    part_count: int | None = Field(default=None, gt=0, exclude_if=lambda v: v is None)
    count: Annotated[int, Field(gt=0)]

    @model_validator(mode="after")
    def check_topic(self) -> Self:
        if self.practice_step and (
            not self.notebook
            or self.notebook.action != "similar"
            or self.practice_step.quote not in (self.assessment_constraints or "")
        ):
            raise ValueError("指定步骤必须来自本次同构练习的学生原话")
        if self.notebook and (
            self.course_id is None
            or self.purpose != "practice"
            or self.count != 1
            or self.claim_aspects
            or self.repeat_ref
        ):
            raise ValueError("错题只可点名练习一道整题，不能与历史重做或正式评价混用。")
        if self.practice_request and self.purpose != "practice":
            raise ValueError("只能为练习扣减明确题量。")
        if self.repeat_ref and (
            self.purpose == "assessment"
            or self.claim_aspects
            or self.repeat_ref not in (self.exposed_instances or [])
        ):
            raise ValueError("重做只允许本空间已出示且不计入评价的题。")
        if self.task_ref is None and (
            self.course_id is None
            or self.purpose == "assessment"
            or self.claim_aspects
            or self.allowed_method_refs
            or self.method_source_refs
            or not (self.assessment_constraints or "").strip()
        ):
            raise ValueError("只按主题供题须指定课程和具体内容，不能用于评价。")
        return self

    @property
    def target(self) -> Ref:
        if self.task_ref:
            return self.task_ref
        return Ref(owner="product", type="course", id=str(self.course_id))


class DomainTaskSupplyCompleted(EventPayload):
    """供题完成正文：触发事件、供题批次引用与结果引用。"""

    trigger_event_id: UUID
    supply_batch_ref: Ref
    result_ref: Ref


class SuppliedCandidate(FactModel):
    """一道已供题目：实例、正文、参考解法、匹配方法、使用核验；来源为既有或生成。"""

    task_instance_ref: Ref
    content_ref: Ref
    reference_solution_refs: list[Ref]
    matched_method_refs: list[Ref]
    use_check_ref: Ref
    source: Literal["existing", "generated"]
    practice_request: Ref | None = None
    can_assess: bool | None = None
    verified_aspect: str | None = None
    transfer_role: str | None = None
    claim_aspects: list[Ref] = Field(default_factory=list[Ref])


class SuppliedTask(SuppliedCandidate):
    """同一要求本批已核验的备选仅保留引用，不产生额外供题名额。"""

    alternative_refs: list[SuppliedCandidate] = Field(default_factory=list[SuppliedCandidate])


class UnfilledSupply(FactModel):
    """未满足供题项：数量、条件、原因类别与是否可重试。"""

    count: Annotated[int, Field(gt=0)]
    condition: str | None
    reason: Literal[
        "exposure_unknown",
        "requires_semantic_check",
        "no_eligible_instance",
        "retrieval_incomplete",
    ]
    retryable: bool
