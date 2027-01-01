"""题目候选与检查结论使用固定内容合同，身份由 Domain 分配。"""

import re
from fractions import Fraction
from typing import Annotated, Literal, Self
from uuid import UUID, uuid5

from pydantic import Field, StringConstraints, model_validator

from deermind.abstractions.events import FactModel
from deermind.abstractions.question import (
    AnswerValue,
    ResponseItem,
    check_answer_key,
    check_responses,
    question_type,
)
from deermind.spaces.domain.item_bank.public import (
    BankItemContent,
    BankUnit,
    GeneratedOrigin,
    WorkedSolution,
)
from deermind.spaces.domain.public import (
    CardQuestion,
    QuestionCard,
    ReferenceSolution,
    SolutionRef,
    TaskInstance,
    TaskRef,
)
from deermind.spaces.domain.question_matching.public import answers_match
from deermind.spaces.domain.rich_content import paragraph as paragraph

type Title = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=120)]
type QuestionText = Annotated[
    str, StringConstraints(strip_whitespace=True, min_length=1, max_length=4096)
]


class GeneratedUnit(FactModel):
    """小问包含公开作答配置及仅供服务端核验的答案和解法。"""

    prompt: QuestionText
    responses: list[ResponseItem] = Field(min_length=1)
    answer_key: dict[str, AnswerValue]
    draw: bool = False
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
        for u in self.units:
            check_responses(u.prompt, u.responses, u.draw)
            check_answer_key(u.responses, u.answer_key, complete=True)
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

    def card(self) -> QuestionCard:
        """盲解只接收最终学生可见的整卡。"""
        return QuestionCard(
            stem=self.stem,
            question_type=question_type({r.kind for u in self.units for r in u.responses}),
            questions=[
                CardQuestion(key=str(n), prompt=u.prompt, responses=u.responses, draw=u.draw)
                for n, u in enumerate(self.units, 1)
            ],
        )

    def content(self, identity: UUID, check: UUID) -> BankItemContent:
        """复用与首次出示都用整题，私有依据和解法留在所属问。"""
        return BankItemContent(
            title=self.title,
            statement=self.stem,
            structured=True,
            units=[
                BankUnit(
                    key=str(n),
                    prompt=u.prompt,
                    responses=u.responses,
                    draw=u.draw,
                    answer_key=u.answer_key,
                    solutions=[WorkedSolution(content=u.solution, origin="system")],
                    answer=u.answer,
                    answer_origin="system",
                    answer_basis=u.answer_basis,
                )
                for n, u in enumerate(self.units, 1)
            ],
            source=GeneratedOrigin(kind="generated", generated_id=identity, check_id=check),
        )


class GeneratedQuestions(FactModel):
    questions: list[GeneratedQuestion]


class SolvedResponse(FactModel):
    response_key: str
    value: AnswerValue


class SolvedUnit(FactModel):
    unit_key: str
    responses: list[SolvedResponse]


class IndependentAnswer(FactModel):
    question_number: int
    solvable: bool
    units: list[SolvedUnit]
    reasoning: QuestionText


class IndependentSolutions(FactModel):
    """只看学生题面得到的独立解答，不读取生成时的私有答案。"""

    results: list[IndependentAnswer]

    def accepts(self, n: int, q: GeneratedQuestion) -> bool:
        matches = [v for v in self.results if v.question_number == n]
        if len(matches) != 1 or not matches[0].solvable:
            return False
        actual: dict[str, dict[str, AnswerValue]] = {}
        for result in matches[0].units:
            values_by_key = {item.response_key: item.value for item in result.responses}
            if result.unit_key in actual or len(values_by_key) != len(result.responses):
                return False
            actual[result.unit_key] = values_by_key
        expected = {str(i): u.answer_key for i, u in enumerate(q.units, 1)}
        if not answers_match(q.card(), expected, actual):
            return False
        for i, unit in enumerate(q.units, 1):
            if len(unit.responses) != 1 or unit.responses[0].kind not in {"blank", "free"}:
                continue
            answer = actual[str(i)][unit.responses[0].key]
            if not isinstance(answer, str):
                return False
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
class RequirementCheck(FactModel):
    id: QuestionText
    mandatory: bool
    bypassable: bool
    lines: list[QuestionText]


class QuestionCheck(FactModel):
    question_number: Annotated[int, Field(gt=0)]
    judgment: Literal["pass", "fail", "unknown"]
    reason: QuestionText
    requirements: list[RequirementCheck]
    extra_required: bool

    @property
    def coverage(self) -> dict[str, list[str]]:
        return {r.id: r.lines for r in self.requirements}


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
        card=candidate.card(),
        answer_key={str(n): u.answer_key for n, u in enumerate(candidate.units, 1)},
        unit_bases={str(n): u.answer_basis for n, u in enumerate(candidate.units, 1)},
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
