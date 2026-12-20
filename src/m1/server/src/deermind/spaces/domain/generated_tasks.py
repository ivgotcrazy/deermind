"""题目候选与检查结论使用固定内容合同，身份由 Domain 分配。"""

import re
from fractions import Fraction
from typing import Annotated, Literal, Self
from uuid import UUID, uuid5

from pydantic import Field, StringConstraints, model_validator

from deermind.abstractions.events import FactModel
from deermind.spaces.domain.item_bank.public import (
    BankItemContent,
    BankUnit,
    GeneratedOrigin,
    WorkedSolution,
)
from deermind.spaces.domain.public import ReferenceSolution, SolutionRef, TaskInstance, TaskRef
from deermind.spaces.domain.rich_content import paragraph as paragraph

type Title = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=120)]
type QuestionText = Annotated[
    str, StringConstraints(strip_whitespace=True, min_length=1, max_length=4096)
]


class GeneratedUnit(FactModel):
    """每问有独立判据；依赖序号从 1 开始，只能指向前问。"""

    prompt: QuestionText
    depends_on: list[int] = Field(default_factory=list[int])
    answer: QuestionText
    answer_basis: QuestionText
    solution: QuestionText


class GeneratedQuestion(FactModel):
    title: Title
    stem: str = Field(max_length=4096)
    units: list[GeneratedUnit] = Field(min_length=1, max_length=12)
    method_number: Annotated[int, Field(gt=0)] | None = None

    @model_validator(mode="after")
    def check_structure(self) -> Self:
        prompts: set[str] = set()
        for n, u in enumerate(self.units, 1):
            if len(set(u.depends_on)) != len(u.depends_on) or any(
                i < 1 or i >= n for i in u.depends_on
            ):
                raise ValueError("依赖只能引用此前的小问且不能重复")
            if u.prompt in self.stem or u.prompt in prompts:
                raise ValueError("题干与小问不能重复设问")
            prompts.add(u.prompt)
        if re.search(r"[（(]1[）)].*[（(]2[）)]", self.stem, re.S):
            raise ValueError("请将编号设问拆出公共题干")
        return self

    @property
    def statement(self) -> str:
        return "\n".join(filter(None, [self.stem, *(u.prompt for u in self.units)]))

    @property
    def answer_basis(self) -> str:
        return "\n".join(f"{u.answer} {u.answer_basis}" for u in self.units)

    @property
    def method_body(self) -> str:
        return "\n".join(u.solution for u in self.units)

    def content(self, identity: UUID, check: UUID) -> BankItemContent:
        """当次投递整题，复用时可以按真实依赖选择部分小问。"""
        return BankItemContent(
            title=self.title,
            statement=self.stem,
            structured=True,
            units=[
                BankUnit(
                    key=str(n),
                    prompt=u.prompt,
                    depends_on=[str(i) for i in u.depends_on],
                    answer=u.answer,
                    answer_origin="system",
                    answer_basis=u.answer_basis,
                )
                for n, u in enumerate(self.units, 1)
            ],
            solutions=[
                WorkedSolution(content=u.solution, origin="system", unit_keys=[str(n)])
                for n, u in enumerate(self.units, 1)
            ],
            source=GeneratedOrigin(kind="generated", generated_id=identity, check_id=check),
        )


class GeneratedQuestions(FactModel):
    questions: list[GeneratedQuestion]


class IndependentAnswer(FactModel):
    question_number: int
    solvable: bool
    answers: list[QuestionText]
    reasoning: QuestionText


class IndependentSolutions(FactModel):
    """只看学生题面得到的独立解答，不读取生成时的私有答案。"""

    results: list[IndependentAnswer]

    def accepts(self, n: int, q: GeneratedQuestion) -> bool:
        matches = [v for v in self.results if v.question_number == n]
        if len(matches) != 1 or not matches[0].solvable or len(matches[0].answers) != len(q.units):
            return False
        if re.search(r"如图|下图|看图|根据图|图中|下表|右图|左图", q.statement):
            return False
        for unit, answer in zip(q.units, matches[0].answers, strict=True):
            # 仅在两边都是明确的数值时比较；文字、单位与多解由独立复核判断。
            values = [a.replace(" ", "") for a in (unit.answer, answer)]
            if all(re.fullmatch(r"-?\d{1,60}(?:[./]\d{1,60})?", v) for v in values):
                try:
                    if Fraction(values[0]) != Fraction(values[1]):
                        return False
                except ZeroDivisionError:
                    return False
        return True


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
