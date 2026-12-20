"""课程身份和学习目标所引用的版本化教学指引。"""

from datetime import datetime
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
    remark: str = Field(default="", max_length=500)
    deleted: bool = False


class CourseRow(CourseRecord):
    created_at: datetime
    textbook_id: JsonUUID | None
    textbook_title: str | None


class SaveCourse(CourseRecord):
    request_id: JsonUUID


type GuideKind = Literal["explanation", "question", "detection", "chat"]


# family 标识同一指引的版本系列，每个已发布版本有自己的 id，目标引用具体版本。
class ActivityGuide(FactModel):
    id: JsonUUID
    family: JsonUUID
    activity: GuideKind
    name: Name
    version: int = Field(ge=1)
    status: Literal["draft", "published", "retired", "deleted"]
    body: str = Field(min_length=1, max_length=4096)


# expected_event 属于编辑基线，用于识别基于过期版本的写入。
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
