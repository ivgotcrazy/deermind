"""Course identities and versioned activity guides used when composing a target."""

from typing import Literal
from uuid import NAMESPACE_URL, uuid5

from deermind.abstractions.events import FactModel
from deermind.abstractions.material_intake import JsonUUID
from deermind.product.public.materials import Name
from pydantic import Field, computed_field


class CourseRecord(FactModel):
    course_id: JsonUUID
    domain_id: JsonUUID
    name: Name
    deleted: bool = False


class CourseRow(CourseRecord):
    textbook_id: JsonUUID | None
    textbook_title: str | None


class SaveCourse(CourseRecord):
    request_id: JsonUUID


type GuideKind = Literal["explanation", "question", "detection", "chat"]


class ActivityGuide(FactModel):
    id: JsonUUID
    family: JsonUUID
    activity: GuideKind
    name: Name
    version: int = Field(ge=1)
    status: Literal["draft", "published", "retired", "deleted"]
    body: str = Field(min_length=1, max_length=4096)


class SaveGuide(ActivityGuide):
    request_id: JsonUUID
    expected_event: JsonUUID | None = None


class GuideRow(ActivityGuide):
    source_event_id: JsonUUID

    @computed_field
    @property
    def is_default(self) -> bool:
        return self.status == "published" and self.id == uuid5(
            NAMESPACE_URL, f"deermind:activity-guide:{self.activity}:default:v1"
        )
