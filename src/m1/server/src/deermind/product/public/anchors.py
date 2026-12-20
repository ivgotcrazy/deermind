"""领域模型草稿的基准题、盲解与审核合同。正式题版由课程题库管理。"""

from typing import Annotated, Literal
from uuid import UUID

from deermind.abstractions.events import FactModel
from deermind.abstractions.material_intake import JsonUUID
from pydantic import Field

type Role = Literal["independent", "A", "B", "C"]
type Category = Literal["A", "B", "C"]
type Detail = Annotated[str, Field(min_length=1, max_length=4096, pattern=r"\S")]
ROLES: tuple[Role, ...] = ("independent", "A", "B", "C")


class Part(FactModel):
    prompt: Detail
    answer: Detail
    solution: Detail
    basis: Detail


class Card(FactModel):
    title: Detail
    stem: str = Field(max_length=4096)
    parts: list[Part] = Field(min_length=1, max_length=8)


class Solve(FactModel):
    answers: list[Detail]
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
    role: Category
    decision: Literal["try", "exclude", "uncertain"]
    reason: Detail


class Assessment(FactModel):
    choices: list[Choice]


class Anchor(FactModel):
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
    history: list[str] = Field(default_factory=list[str])


class AnchorCommand(FactModel):
    request_id: JsonUUID
    revision: int = Field(ge=1)
    generation: int = Field(ge=0)
    action: Literal[
        "prepare", "stop", "regenerate", "edit", "reject", "exclude", "replace", "confirm"
    ]
    task: str | None = None
    role: Role | None = None
    reason: str = Field(default="", max_length=2000)
    response: str = Field(default="", max_length=2000)
    card: Card | None = None
