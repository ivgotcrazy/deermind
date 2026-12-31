"""管理端仅返回分组定位信息，不复制题干、凭据或学生数据。"""

from typing import Literal
from uuid import UUID

from deermind.abstractions.events import FactModel

type PendingKind = Literal["tree", "extraction", "anchors", "bank", "reviews", "operations"]


class PendingGroup(FactModel):
    course_id: UUID
    course_name: str
    textbook_id: UUID | None
    edition_id: UUID | None
    number: int | None
    source: Literal["tree", "extraction", "anchors", "bank", "reviews"]
    count: int


class PendingCategory(FactModel):
    kind: PendingKind
    count: int | None
    groups: list[PendingGroup]
