"""个人确认与管理员课程归属审核的公开视图。"""

from datetime import datetime
from typing import Literal, Self
from uuid import UUID

from deermind.product.notebook.public import RecognitionCandidateRef, RecognitionRequest
from deermind.spaces.domain.public import QuestionCard
from pydantic import BaseModel, Field, model_validator


class ConfirmQuestions(RecognitionRequest):
    selected: list[RecognitionCandidateRef] = Field(min_length=1, max_length=100)

    @model_validator(mode="after")
    def unique(self) -> Self:
        if len({s.candidate_id for s in self.selected}) != len(self.selected):
            raise ValueError("同一候选只能确认一次。")
        return self


class MistakeConfirmationResult(RecognitionCandidateRef):
    status: Literal["added", "existing", "pending", "failed"]
    reason: str = ""
    entry_id: UUID | None = None
    display_changed: bool = False
    review_id: UUID | None = None


class ConfirmationReceipt(BaseModel):
    request_id: UUID
    results: list[MistakeConfirmationResult]


class WithdrawReview(RecognitionRequest):
    revision: int = Field(strict=True, ge=1)


class ScopeReviewDecision(WithdrawReview):
    decision: Literal["approve", "reject"]
    reason: str = Field(default="", max_length=500)

    @model_validator(mode="after")
    def readable(self) -> Self:
        if self.decision == "reject" and not self.reason.strip():
            raise ValueError("请说明未通过的原因。")
        return self


type ReviewStatus = Literal["pending", "approved", "rejected", "withdrawn", "expired"]


class ScopeReview(BaseModel):
    review_id: UUID
    revision: int
    status: ReviewStatus
    title: str
    created_at: datetime
    reason: str
    entry_id: UUID | None
    display_changed: bool
    item_id: UUID | None


class ScopeReviewDetail(ScopeReview):
    card: QuestionCard | None
    basis: str


class ReviewPage(BaseModel):
    items: list[ScopeReview]
    next_cursor: UUID | None
    pending_count: int
    total: int
