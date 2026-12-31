"""课程身份与内置教学指引。"""

from datetime import datetime
from typing import Literal
from uuid import NAMESPACE_URL, uuid5

from deermind.abstractions.events import FactModel
from deermind.abstractions.material_intake import JsonUUID
from deermind.product.public.materials import Name
from pydantic import Field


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


class ActivityGuide(FactModel):
    id: JsonUUID
    family: JsonUUID
    activity: GuideKind
    name: Name
    version: int = Field(ge=1)
    status: Literal["draft", "published", "retired", "deleted"]
    body: str = Field(min_length=1, max_length=4096)


def default_guides() -> list[ActivityGuide]:
    """课程采用时固定内置指引，目标只选择任务。"""
    defaults: dict[GuideKind, tuple[str, str]] = {
        "explanation": (
            "教学",
            "围绕学生的问题制定简短计划。分步讲解，按反馈调整，阶段结束前通常先确认学生是否还有疑问。",
        ),
        "chat": ("自由交谈", "了解学生想做什么。不确定时澄清，推荐新的学习活动后请学生确认。"),
        "detection": ("检测", "只在已确认的范围内出题，作答期间不提供解题帮助，不穿插其他活动。"),
    }
    return [
        ActivityGuide(
            id=uuid5(NAMESPACE_URL, f"deermind:activity-guide:{kind}:default:v1"),
            family=uuid5(NAMESPACE_URL, f"deermind:activity-guide:{kind}"),
            activity=kind,
            name=name,
            version=1,
            status="published",
            body=body,
        )
        for kind, (name, body) in defaults.items()
    ]
