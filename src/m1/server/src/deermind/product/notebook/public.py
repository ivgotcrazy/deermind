"""错题上传的受理与回读合同。只接受字段级更正，不接受客户端提交完整题卡。"""

from collections.abc import AsyncIterator
from datetime import datetime
from typing import Annotated, Literal, Protocol, Self
from uuid import UUID

from deermind.product.public.authentication import AccountView
from deermind.spaces.domain.item_bank.public import CleanQuestion
from deermind.spaces.domain.public import NonBlank, QuestionCard
from pydantic import BaseModel, ConfigDict, Field, model_validator

type Region = Annotated[
    list[Annotated[int, Field(strict=True, ge=0, le=1000)]], Field(min_length=4, max_length=4)
]


class RecognitionRequest(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)
    request_id: UUID


class RegisterRecognitionImage(RecognitionRequest):
    media: Literal["image/jpeg", "image/png"]
    size: int = Field(strict=True, ge=1)
    digest: str = Field(pattern="^[0-9a-f]{64}$")


class RecognitionImage(BaseModel):
    image_id: UUID
    uploaded: bool


class RecognitionCandidateRef(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)
    candidate_id: UUID
    revision: int = Field(strict=True, ge=1)


class LocalEdit(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)
    field: Literal["stem", "prompt", "option"]
    unit_key: NonBlank | None = None
    response_key: NonBlank | None = None
    option_key: NonBlank | None = None
    value: NonBlank = Field(max_length=4000)

    @model_validator(mode="after")
    def address(self) -> Self:
        """限定为题干、原问或原选项之一。"""
        keys = (self.unit_key, self.response_key, self.option_key)
        count = {"stem": 0, "prompt": 1, "option": 3}[self.field]
        if not all(keys[:count]) or any(keys[count:]):
            raise ValueError("更正字段位置不完整。")
        return self


class RecognizeImage(RecognitionRequest):
    image_id: UUID
    region: Region | None = None
    replaces: RecognitionCandidateRef | None = None
    edits: list[LocalEdit] = Field(default_factory=list[LocalEdit], max_length=100)

    @model_validator(mode="after")
    def selection(self) -> Self:
        if self.region:
            left, top, right, bottom = self.region
            if right <= left or bottom <= top:
                raise ValueError("请框选有效区域。")
        if self.edits and (not self.replaces or self.region):
            raise ValueError("更正须指定一题，不能同时框选。")
        if len({(e.field, e.unit_key, e.response_key, e.option_key) for e in self.edits}) != len(
            self.edits
        ):
            raise ValueError("同一处只能更正一次。")
        return self


class RecognitionJob(BaseModel):
    work_id: UUID
    image_id: UUID
    state: Literal["running", "completed", "failed"]
    issues: list[str]


class RecognitionCandidate(RecognitionCandidateRef):
    image_id: UUID
    box: Region
    title: str
    card: QuestionCard | None
    picture_descriptions: list[str]
    gaps: list[str]
    scope_decision: Literal["in_course", "uncertain", "outside"]
    reason: str
    state: Literal["ready", "running", "confirmed", "failed"]
    changes: list[str]

    def clean(self) -> CleanQuestion:
        """再次按入库合同检查，候选本身不能授予入库权限。"""
        if self.card is None or self.gaps:
            raise ValueError("请先补全题面。")
        return CleanQuestion(
            title=self.title, card=self.card, picture_descriptions=self.picture_descriptions
        )


class RecognitionBatch(BaseModel):
    batch_id: UUID
    expires_at: datetime
    state: Literal["open", "closed"]
    images: list[RecognitionImage]
    jobs: list[RecognitionJob]
    candidates: list[RecognitionCandidate]


class RecognitionService(Protocol):
    """本人空间内暂存，不产生正式题版或已见记录。"""

    async def create(
        self,
        account: AccountView,
        scope: UUID,
        command: RecognitionRequest,
    ) -> RecognitionBatch: ...

    async def read(
        self,
        account: AccountView,
        scope: UUID,
        batch_id: UUID,
    ) -> RecognitionBatch: ...

    async def register(
        self,
        account: AccountView,
        scope: UUID,
        batch_id: UUID,
        command: RegisterRecognitionImage,
    ) -> RecognitionImage: ...

    async def upload(
        self,
        account: AccountView,
        scope: UUID,
        batch_id: UUID,
        image_id: UUID,
        media: str,
        chunks: AsyncIterator[bytes],
        declared: int | None,
    ) -> RecognitionImage: ...

    async def recognize(
        self,
        account: AccountView,
        scope: UUID,
        batch_id: UUID,
        command: RecognizeImage,
    ) -> RecognitionJob: ...

    async def close(
        self,
        account: AccountView,
        scope: UUID,
        batch_id: UUID,
        command: RecognitionRequest,
    ) -> RecognitionBatch: ...
