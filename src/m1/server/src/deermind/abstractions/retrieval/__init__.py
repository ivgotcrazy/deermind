"""业务方限定授权清单和用途，底座只返回候选引用。"""

from dataclasses import dataclass, field
from typing import Literal, Protocol
from uuid import UUID, uuid4

type Kind = Literal["material", "kc", "task", "item"]
type Usage = Literal["material", "definition", "question", "answer", "solution"]


@dataclass(frozen=True, order=True)
class Source:
    kind: Kind
    key: str
    version: str
    revision: int


@dataclass(frozen=True)
class Fragment:
    key: str
    usage: Usage
    text: str
    refs: tuple[str, ...] = ()
    encode: bool = True


type Documents = dict[Source, list[Fragment]]


@dataclass(frozen=True)
class Hit:
    source: Source
    parts: tuple[str, ...]
    score: float
    text_rank: int | None = None
    vector_rank: int | None = None


@dataclass(frozen=True)
class Result:
    status: Literal["complete", "partial", "failed"]
    hits: list[Hit]
    reasons: tuple[str, ...] = ()
    next_window: int | None = None
    execution_id: UUID = field(default_factory=uuid4)


class Encoder(Protocol):
    model_key: str

    def encode(self, value: str, *, query: bool) -> list[float]: ...
