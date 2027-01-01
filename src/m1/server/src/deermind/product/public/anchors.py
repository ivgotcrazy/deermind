"""领域模型草稿的基准题、盲解与审核合同。正式题版由课程题库管理。"""

from typing import Annotated, Literal, Self
from uuid import UUID

from deermind.abstractions.events import FactModel
from deermind.abstractions.material_intake import JsonUUID
from deermind.abstractions.question import (
    AnswerValue,
    ResponseItem,
    check_answer_key,
    check_responses,
)
from pydantic import Field, model_validator

type Role = Literal["independent", "A", "B", "C"]
type Category = Literal["A", "B", "C"]
type Detail = Annotated[str, Field(min_length=1, max_length=4096, pattern=r"\S")]
ROLES: tuple[Role, ...] = ("independent", "A", "B", "C")


class Part(FactModel):
    draw: bool = Field(default=False, exclude_if=lambda v: not v)
    prompt: Detail
    answer: Detail
    solution: Detail
    basis: Detail
    responses: list[ResponseItem] = Field(min_length=1)
    answer_key: dict[str, AnswerValue]

    @model_validator(mode="after")
    def validate_responses(self) -> Self:
        check_responses(self.prompt, self.responses, self.draw)
        check_answer_key(self.responses, self.answer_key, complete=True)
        return self


class Card(FactModel):
    title: Detail
    stem: str = Field(max_length=4096)
    parts: list[Part] = Field(min_length=1, max_length=8)


class Solve(FactModel):
    # 仅在受阻时保存，空值不进入既有题卡的确认签名。
    blocked: dict[str, list[str]] = Field(
        default_factory=dict[str, list[str]], exclude_if=lambda v: not v
    )
    answers: list[Detail]
    responses: dict[str, dict[str, AnswerValue]]
    issue: str


class Finding(FactModel):
    code: Detail
    verdict: Literal["pass", "fail", "uncertain"]
    evidence: Detail


class ChangeProof(FactModel):
    kind: Literal["representation", "distractor", "input_class"]
    quote: Detail
    test: Detail
    consequence: Detail


class AnchorAudit(FactModel):
    change: ChangeProof | None
    findings: list[Finding]
    issue: str


class Choice(FactModel):
    constraint: Detail | None = Field(default=None, exclude_if=lambda v: v is None)
    criterion: Detail | None = Field(default=None, exclude_if=lambda v: v is None)
    role: Category
    decision: Literal["try", "exclude", "uncertain"]
    reason: Detail


class Assessment(FactModel):
    choices: list[Choice]


class TypeBasis(FactModel):
    constraint: Detail
    criterion: Detail
    necessity: Detail


class Anchor(FactModel):
    applicability: Literal["pending", "applicable", "excluded"] | None = None
    type_basis: TypeBasis | None = None
    replacement_revision: int | None = None
    task: str
    role: Role
    fingerprint: str
    status: Literal[
        "waiting", "accepted", "excluded", "review", "rejected", "stale", "confirmation"
    ] = "waiting"
    reason: str = ""
    initial: Choice | None = None
    counter: Choice | None = None
    attempt: int = 1
    card: Card | None = None
    blind: Solve | None = None
    audit: AnchorAudit | None = None
    reviewer: str | None = None
    requires_confirmation: bool = False
    approval: str = ""
    approval_note: str = ""
    item_id: UUID | None = None
    item_version: int | None = None
    ref_revision: int = 0


class AnchorBoard(FactModel):
    revision: int
    generation: int
    state: Literal["idle", "running", "stopping", "stopped", "finished", "failed"]
    rows: list[Anchor]
    error: str = ""
    requests: int = 0
    tokens: int = 0
    seconds: int = 0
    inactive: list[str] = Field(default_factory=list[str])
    confirmation_blocks: dict[str, str] = Field(default_factory=dict[str, str])
    history: list[str] = Field(default_factory=list[str])


class AnchorCommand(FactModel):
    type_basis: TypeBasis | None = None
    request_id: JsonUUID
    revision: int = Field(ge=1)
    generation: int = Field(ge=0)
    action: Literal[
        "prepare",
        "stop",
        "regenerate",
        "edit",
        "reject",
        "exclude",
        "replace",
        "confirm",
        "mark_applicable",
    ]
    task: str | None = None
    role: Role | None = None
    reason: str = Field(default="", max_length=2000)
    response: str = Field(default="", max_length=2000)
    card: Card | None = None
