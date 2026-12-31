"""教材、基准题和课程供题共用的作答配置与确定性校验。"""

import re
from typing import Annotated, Literal, Self

from pydantic import Field, StrictBool, StringConstraints, model_validator

from deermind.abstractions.events import FactModel

type QuestionType = Literal["choice", "judge", "fill", "solution"]
type ResponseKind = Literal["single", "multiple", "boolean", "blank", "free"]
type ResponseKey = Annotated[str, Field(pattern=r"^[A-Za-z0-9_-]{1,64}$")]
type AnswerValue = str | list[str] | StrictBool


class ResponseOption(FactModel):
    key: ResponseKey
    text: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1)]


class ResponseItem(FactModel):
    key: ResponseKey
    kind: ResponseKind
    label: Annotated[str, StringConstraints(strip_whitespace=True, max_length=80)] = Field(
        default_factory=str, exclude_if=lambda text: not text
    )
    options: list[ResponseOption] = Field(default_factory=list[ResponseOption])

    @model_validator(mode="after")
    def check_options(self) -> Self:
        if self.kind in {"single", "multiple"}:
            if len(self.options) < 2 or len({o.key for o in self.options}) != len(self.options):
                raise ValueError("单选、多选至少需要两个选项，选项键不能重复。")
        elif self.options:
            raise ValueError("仅单选和多选可以设置选项。")
        return self

    def accepts(self, value: AnswerValue) -> bool:
        """只判断值的结构和选项归属，正确性另由盲解或人工核验。"""
        keys = {o.key for o in self.options}
        if self.kind == "single":
            return isinstance(value, str) and value in keys
        if self.kind == "multiple":
            return (
                isinstance(value, list)
                and bool(value)
                and len(value) == len(set(value))
                and set(value) <= keys
            )
        if self.kind == "boolean":
            return isinstance(value, bool)
        return isinstance(value, str) and bool(value.strip())


def question_type(kinds: set[str]) -> QuestionType:
    if not kinds or kinds - {"single", "multiple", "boolean", "blank", "free"}:
        raise ValueError("不能对缺失或未知的作答方式归类。")
    if kinds <= {"single", "multiple"}:
        return "choice"
    if kinds == {"blank"}:
        return "fill"
    if kinds == {"boolean"}:
        return "judge"
    return "solution"


def check_responses(prompt: str, responses: list[ResponseItem], draw: bool) -> None:
    if len({r.key for r in responses}) != len(responses):
        raise ValueError("本问的作答项键重复。")
    if draw and not any(r.kind == "free" for r in responses):
        raise ValueError("画图要求必须配置自由作答项。")
    slots = re.findall(r"\{\{([A-Za-z0-9_-]{1,64})\}\}", prompt)
    if sorted(slots) != sorted(r.key for r in responses if r.kind == "blank"):
        raise ValueError("小问设问中的 {{空位键}} 必须和填空项逐一对应，不能遗漏或重复。")


def check_answer_key(
    responses: list[ResponseItem], answers: dict[str, AnswerValue], *, complete: bool
) -> None:
    objective = {r.key: r for r in responses if r.kind in {"single", "multiple", "boolean"}}
    for key, value in answers.items():
        if key not in objective or not objective[key].accepts(value):
            raise ValueError(f"作答项 {key} 的客观答案键或值无效。")
    if complete and (missing := objective.keys() - answers.keys()):
        raise ValueError(f"缺少作答项 {sorted(missing)[0]} 的唯一客观答案。")
