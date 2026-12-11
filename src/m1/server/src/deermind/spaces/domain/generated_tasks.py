"""题目候选与检查结论使用固定内容合同，身份由 Domain 分配。"""

from typing import Annotated, Literal
from uuid import UUID, uuid5

from pydantic import Field, StringConstraints

from deermind.abstractions.events import FactModel
from deermind.spaces.domain.public import ReferenceSolution, SolutionRef, TaskInstance, TaskRef
from deermind.spaces.domain.rich_content import paragraph as paragraph

type Title = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=120)]
type QuestionText = Annotated[
    str, StringConstraints(strip_whitespace=True, min_length=1, max_length=4096)
]


# method_number 指向此次供题允许的方法清单，候选无法自选领域对象编号。
class GeneratedQuestion(FactModel):
    title: Title
    statement: QuestionText
    answer_basis: QuestionText
    method_number: Annotated[int, Field(gt=0)] | None = None
    method_body: QuestionText


class GeneratedQuestions(FactModel):
    questions: list[GeneratedQuestion]


# 复核编号对应同批题目，必须完整覆盖且唯一，只有 pass 可进入物化。
class QuestionCheck(FactModel):
    question_number: Annotated[int, Field(gt=0)]
    judgment: Literal["pass", "fail", "unknown"]
    reason: QuestionText
    coverage: dict[str, list[str]] = Field(default_factory=dict[str, list[str]])


class QualityChecks(FactModel):
    checks: list[QuestionCheck]


def materialize(
    candidate: GeneratedQuestion,
    task: TaskRef,
    methods: list[SolutionRef],
    request: UUID,
    question_number: int,
) -> TaskInstance:
    """校验候选的结构、来源及方法，暂不保存。"""
    if candidate.method_number is None or candidate.method_number > len(methods):
        # 候选引用的方法序号超出本次请求提供的方法范围。
        raise ValueError("Generated question referred to a method outside the request")
    return TaskInstance(
        title=candidate.title,
        task_ref=task,
        statement=paragraph(candidate.statement, "statement"),
        answer_basis=paragraph(candidate.answer_basis, "reference"),
        reference_solutions=[
            ReferenceSolution(
                reference_id=uuid5(request, f"question:{question_number}:reference"),
                solution_ref=methods[candidate.method_number - 1],
                content=paragraph(candidate.method_body, "reference"),
                origin="system_generated",
                source_refs=[],
            )
        ],
        source_refs=[],
    )


def accepted_numbers(checks: QualityChecks, count: int) -> list[int]:
    """每道候选必须有一条确定检查。缺失和未知都不能把题投入使用。"""
    by_number = {item.question_number: item for item in checks.checks}
    if len(checks.checks) != len(by_number) or by_number.keys() != set(range(1, count + 1)):
        # 检查编号重复或未覆盖全部候选，整体不接受。
        return []
    return [number for number, item in sorted(by_number.items()) if item.judgment == "pass"]
