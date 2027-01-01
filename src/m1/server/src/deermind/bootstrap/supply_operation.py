"""把 Domain 的新题生成和独立检查接到现有模型底座。"""

import json
import re
from base64 import b64decode
from typing import ClassVar
from uuid import UUID

from deermind.abstractions.ai.contracts import (
    CallHandle,
    ExecutionConfig,
    PromptCallInput,
    PurposeBinding,
)
from deermind.abstractions.encoding import canonical_json
from deermind.abstractions.events import Ref
from deermind.abstractions.executions import RunInput
from deermind.bootstrap.material_operation import STEP_OPTIONS, material_defaults
from deermind.bootstrap.model_config import model_credential
from deermind.foundation.ai.execution import Calls
from deermind.foundation.ai.tools import Tools
from deermind.foundation.system.executions import store
from deermind.infrastructure.ai.agent import Purpose, build_agent
from deermind.infrastructure.ai.execution import execute_ai_task
from deermind.spaces.domain.generated_tasks import (
    GeneratedQuestions,
    IndependentSolutions,
    QualityChecks,
    QuestionCheck,
)
from deermind.spaces.domain.supply_generation import (
    BANK_WINDOW,
    WORKFLOW,
    Basis,
    GenerateSupply,
    IncompleteReview,
    bank_decisions,
    bind_review_lines,
    question_lines,
    reviewed_bank,
)
from pydantic import BaseModel, JsonValue
from pydantic_ai import Agent
from pydantic_ai.durable_exec.temporal import PydanticAIWorkflow
from pydantic_ai.messages import BinaryContent, UserContent
from temporalio import activity, workflow
from temporalio.exceptions import ActivityError, ApplicationError


def check_result(handle: CallHandle, value: BaseModel) -> None:
    """只纠正结构及编号。明确不合格是有效结论，不能让模型重出。"""
    data = json.loads(handle.input.prompt)
    if isinstance(value, GeneratedQuestions):
        if len(value.questions) != data["remaining"]:
            raise ValueError("生成数量与缺额不符")
        return
    questions = {row["question_number"]: row for row in data["questions"]}
    if isinstance(value, IndependentSolutions):
        if sorted(r.question_number for r in value.results) != sorted(questions):
            raise ValueError("缺少盲解题号或重复")
        for answer in value.results:
            card = questions[answer.question_number]["card"]
            units = {u["key"]: [r["key"] for r in u["responses"]] for u in card["questions"]}
            if (answer.solvable and len(answer.units) != len(units)) or len(
                {u.unit_key for u in answer.units}
            ) != len(answer.units):
                raise ValueError("盲解小问缺失或重复")
            for unit in answer.units:
                keys = [r.response_key for r in unit.responses]
                if (
                    unit.unit_key not in units
                    or len(set(keys)) != len(keys)
                    or set(keys) - set(units[unit.unit_key])
                    or (answer.solvable and sorted(keys) != sorted(units[unit.unit_key]))
                ):
                    raise ValueError("盲解作答项编号错误")
        return
    if not isinstance(value, QualityChecks) or sorted(
        c.question_number for c in value.checks
    ) != sorted(questions):
        raise ValueError("复核遗漏或重复题号")
    required = sorted(data["basis"]["required_coverage_keys"])
    for check in value.checks:
        if sorted(r.id for r in check.requirements) != required:
            raise ValueError("复核要求缺失或重复")
        lines = questions[check.question_number]["source_lines"]
        for r in check.requirements:
            if (
                len(set(r.lines)) != len(r.lines)
                or any(line not in lines for line in r.lines)
                or (r.mandatory and not r.lines)
            ):
                raise ValueError("请只引用本题可见行号")


GENERATE = Purpose(
    "generate_supply",
    Ref(owner="domain", type="ai_purpose", id="generate_supply", version=1),
    Ref(owner="domain", type="prompt", id="generate_supply", version=21),
    Ref(owner="domain", type="ai_schema", id="GeneratedQuestions", version=5),
    GeneratedQuestions,
    check_result,
)
SOLVE = Purpose(
    "solve_supply",
    Ref(owner="domain", type="ai_purpose", id="solve_supply", version=1),
    Ref(owner="domain", type="prompt", id="solve_supply", version=6),
    Ref(owner="domain", type="ai_schema", id="IndependentSolutions", version=3),
    IndependentSolutions,
    check_result,
)
CHECK = Purpose(
    "check_supply",
    Ref(owner="domain", type="ai_purpose", id="check_supply", version=1),
    Ref(owner="domain", type="prompt", id="check_supply", version=24),
    Ref(owner="domain", type="ai_schema", id="QualityChecks", version=5),
    QualityChecks,
    check_result,
)


def supply_config() -> ExecutionConfig | None:
    """复用教材模型连接，分别固定新题生成和独立核验的用途。"""
    base = material_defaults()
    if base is None:
        # 未配置模型/预算，供题生成与检查暂不可用。
        return None
    profile, budget = base
    return ExecutionConfig(
        revision="domain-supply-24",
        purpose_bindings={
            item.name: PurposeBinding(
                contract_ref=item.contract_ref,
                prompt_ref=item.prompt_ref,
                schema_ref=item.schema_ref,
                tool_refs=[],
                profile=profile,
            )
            for item in (GENERATE, SOLVE, CHECK)
        },
        # 至多两次题库核验、生成、独立解题、最终复核各留一次结构修正，总令牌上限不变。
        budget=budget.model_copy(update={"max_model_requests": 14}),
    )


def supply_parts(purpose: str, step: str, prompt: str) -> list[str]:
    if purpose == SOLVE.name:
        if step != "solve_candidates":
            raise ValueError("盲解步骤错误")
        return ["instructions"]
    data = json.loads(prompt)
    parts = ["instructions"]
    if purpose == CHECK.name:
        bank = bool(re.fullmatch(r"check_bank_\d+_0", step))
        if (not bank and step != "check_candidates") or bank == ("independent" in data):
            raise ValueError("复核来源不符")
        parts.append("bank" if bank else "generated")
        data = data["basis"]
    elif purpose != GENERATE.name or step != "generate_candidates":
        raise ValueError("供题步骤不符")
    aspect = data.get("active_aspect")
    if aspect:
        if aspect not in ("independent", "transfer", "understanding"):
            raise ValueError("评价方面无效")
        parts.extend(["assessment", aspect])
        if aspect == "transfer":
            roles = [role for role in "ABC" if role in data["anchor_refs"]]
            if len(roles) != 1:
                raise ValueError("未唯一指定迁移类型")
            parts.extend(roles)
    elif "similar_source" in data:
        parts.append("similar")
    else:
        parts.append("practice")
    if "method_text" in data:
        parts.append("method")
    return parts


def supply_input(
    run: RunInput, purpose: Purpose, step: str, key: str, prompt: str, refs: list[Ref]
) -> PromptCallInput:
    return PromptCallInput(
        run=run,
        step_key=step,
        call_key=key,
        purpose=purpose.name,
        prompt_parts=supply_parts(purpose.name, step, prompt),
        prompt=prompt,
        material_refs=refs,
        tool_grants=[],
    )


def bank_prompt(source: Basis, offset: int) -> tuple[str, list[UserContent]]:
    window = source.bank_units[offset : offset + BANK_WINDOW]
    prompt = canonical_json(
        {
            "basis": source.question_context(),
            "required_question_numbers": list(range(1, len(window) + 1)),
            "questions": [
                {
                    "question_number": number,
                    "statement": unit.question_text(),
                    "card": unit.card.model_dump(
                        mode="json",
                        exclude={
                            "pictures": True,
                            "questions": {"__all__": {"pictures"}},
                        },
                    )
                    if unit.card
                    else None,
                    "answer_key": unit.answer_key,
                    "unit_bases": unit.unit_bases,
                    "source_lines": question_lines(unit.question_text(), unit.card, display=True),
                    "answer_basis": unit.answer_basis,
                    "reference_solution": unit.solution,
                }
                for number, unit in enumerate(window, 1)
            ],
        }
    )
    inputs: list[UserContent] = [prompt]
    for n, u in enumerate(window, 1):
        if u.card:
            for k, pics in enumerate([u.card.pictures, *(q.pictures for q in u.card.questions)]):
                for j, pic in enumerate(pics, 1):
                    label = f"第{k}问" if k else "公共"
                    inputs.extend(
                        [
                            f"候选{n} P{k}.{j} {label}配图{j}",
                            BinaryContent(data=b64decode(pic.jpeg), media_type="image/jpeg"),
                        ]
                    )
    return prompt, inputs


def blind_prompt(proposed: GeneratedQuestions) -> str:
    return canonical_json(
        {
            "questions": [
                {"question_number": n, "card": q.card().model_dump(mode="json")}
                for n, q in enumerate(proposed.questions, 1)
            ]
        }
    )


def review_prompt(basis: Basis, proposed: GeneratedQuestions, answers: IndependentSolutions) -> str:
    """留下原批次题号，只送独立作答通过的题目。"""
    rows = [
        {
            **q.model_dump(mode="json"),
            "question_number": n,
            "statement": q.statement,
            "card": q.card().model_dump(mode="json"),
            "source_lines": question_lines(q.statement, q.card(), display=True),
        }
        for n, q in enumerate(proposed.questions, 1)
        if answers.accepts(n, q)
    ]
    if not rows:
        return ""
    numbers = [r["question_number"] for r in rows]
    return canonical_json(
        {
            "basis": basis.question_context(),
            "required_question_numbers": numbers,
            "independent": [
                a.model_dump(mode="json") for a in answers.results if a.question_number in numbers
            ],
            "questions": rows,
        }
    )


def complete_checks(
    proposed: GeneratedQuestions, answers: IndependentSolutions, checked: QualityChecks
) -> QualityChecks:
    """只有实际失败的盲解可免复核，其他回执必须齐全。"""
    if sorted(r.question_number for r in answers.results) != list(
        range(1, len(proposed.questions) + 1)
    ):
        raise ValueError("盲解题号不完整")
    eligible = {n for n, q in enumerate(proposed.questions, 1) if answers.accepts(n, q)}
    if sorted(c.question_number for c in checked.checks) != sorted(eligible):
        raise ValueError("复核题号与盲解通过名单不一致")
    checks = list(checked.checks)
    for n in range(1, len(proposed.questions) + 1):
        if n not in eligible:
            checks.append(
                QuestionCheck(
                    question_number=n,
                    judgment="fail",
                    reason="独立解题未通过",
                    requirements=[],
                    extra_required=False,
                )
            )
    return QualityChecks(checks=sorted(checks, key=lambda c: c.question_number))


@workflow.defn(name=WORKFLOW, sandboxed=False)
class SupplyWorkflow(PydanticAIWorkflow):
    """编排供题生成和独立检查，业务接受由提交步骤决定。"""

    generate: ClassVar[Agent[CallHandle, BaseModel]]
    solve: ClassVar[Agent[CallHandle, BaseModel]]
    check: ClassVar[Agent[CallHandle, BaseModel]]

    @workflow.run
    async def run(self, raw: str) -> str:
        """同一执行中先生成再核验候选，失败经生命周期入口留痕。"""
        run = RunInput.model_validate_json(raw)
        try:
            await workflow.execute_activity("runtime.execution_started", raw, **STEP_OPTIONS)
            packed = await workflow.execute_activity(
                "domain.supply_context", raw, result_type=str, **STEP_OPTIONS
            )
            source = Basis.model_validate_json(packed)
            material_refs = [
                run.input_ref,
                source.requested.target,
                *source.requested.allowed_method_refs,
            ]
            reviews: list[str] = []
            for offset in range(0, len(source.bank_units), BANK_WINDOW):
                window = source.bank_units[offset : offset + BANK_WINDOW]
                prompt, inputs = bank_prompt(source, offset)
                bank_review = await execute_ai_task(
                    self.check,
                    supply_input(
                        run,
                        CHECK,
                        f"check_bank_{offset}_0",
                        f"bank_{offset}_0",
                        prompt,
                        material_refs,
                    ),
                    user_content=inputs if len(inputs) > 1 else None,
                )
                reviews.append(str(bank_review))
                packed = await workflow.execute_activity(
                    "domain.supply_after_bank", args=[raw, reviews], result_type=str, **STEP_OPTIONS
                )
                if (
                    not packed
                    or Basis.model_validate_json(packed).remaining == 0
                    or (
                        not source.allow_generation
                        and offset + len(window) == len(source.bank_units)
                    )
                ):
                    await workflow.execute_activity(
                        "domain.supply_commit",
                        args=[raw, None, None, reviews],
                        **STEP_OPTIONS,
                    )
                    return reviews[-1]
            candidate = await execute_ai_task(
                self.generate,
                supply_input(
                    run,
                    GENERATE,
                    "generate_candidates",
                    "generate",
                    canonical_json(Basis.model_validate_json(packed).question_context()),
                    material_refs,
                ),
            )
            # 独立解题只看到公开题面，避免参考解影响判断。
            visible = await workflow.execute_activity(
                "domain.supply_review_context",
                args=[raw, str(candidate)],
                result_type=str,
                **STEP_OPTIONS,
            )
            solved = await execute_ai_task(
                self.solve,
                supply_input(run, SOLVE, "solve_candidates", "solve", visible, material_refs),
            )
            check_input = await workflow.execute_activity(
                "domain.supply_review_context",
                args=[raw, str(candidate), str(solved), reviews],
                result_type=str,
                **STEP_OPTIONS,
            )
            decision = (
                await execute_ai_task(
                    self.check,
                    supply_input(
                        run, CHECK, "check_candidates", "check", check_input, material_refs
                    ),
                )
                if check_input
                else None
            )
            await workflow.execute_activity(
                "domain.supply_commit",
                args=[
                    raw,
                    str(candidate),
                    str(decision) if decision else None,
                    reviews,
                    str(solved),
                ],
                **STEP_OPTIONS,
            )
            return str(decision or solved)
        except (ActivityError, ApplicationError):
            # 业务活动失败：落失败回执后转不可重试应用错误。
            await workflow.execute_activity(
                "runtime.execution_failed",
                args=[raw, "TASK_SUPPLY_FAILED"],
                **STEP_OPTIONS,
            )
            raise ApplicationError("Task supply failed", non_retryable=True) from None


class SupplyActivities:
    """读取供题依据、准备独立检查并按固定执行保存结果。"""

    def __init__(self, service: GenerateSupply, calls: Calls) -> None:
        self.service = service
        self.calls = calls
        tools = Tools(calls, [])
        SupplyWorkflow.generate = build_agent(GENERATE, calls, tools, model_credential)
        SupplyWorkflow.solve = build_agent(SOLVE, calls, tools, model_credential)
        SupplyWorkflow.check = build_agent(CHECK, calls, tools, model_credential)
        SupplyWorkflow.__pydantic_ai_agents__ = [
            SupplyWorkflow.generate,
            SupplyWorkflow.solve,
            SupplyWorkflow.check,
        ]

    @activity.defn(name="domain.supply_context")
    async def prepare(self, raw: str) -> str:
        """返回本次供题工作的固定依据。"""
        return (await self.service.basis(RunInput.model_validate_json(raw))).model_dump_json()

    async def bank_checks(
        self, run: RunInput, basis: Basis, decisions: list[str]
    ) -> tuple[Basis, QualityChecks]:
        return bank_decisions(
            basis,
            [
                QualityChecks.model_validate(await self.calls.candidate_content(run, UUID(key)))
                for key in decisions
            ],
        )

    @activity.defn(name="domain.supply_after_bank")
    async def after_bank(self, raw: str, decisions: list[str]) -> str:
        run = RunInput.model_validate_json(raw)
        basis, checks = await self.bank_checks(run, await self.service.basis(run), decisions)
        approved = reviewed_bank(basis, checks)
        # 只为题库未补足的名额生成，避免重复使用已入选的题目。
        return basis.model_copy(
            update={
                "remaining": max(0, basis.remaining - len(approved)),
                "bank_units": [],
                "selected": [u.question_text() for u, _ in approved],
            }
        ).model_dump_json()

    @activity.defn(name="domain.supply_review_context")
    async def review(
        self, raw: str, candidate: str, solved: str | None = None, reviews: list[str] | None = None
    ) -> str:
        """以已保存的新题候选及供题依据准备独立核验材料。"""
        run = RunInput.model_validate_json(raw)
        proposed = GeneratedQuestions.model_validate(
            await self.calls.candidate_content(run, UUID(candidate))
        )
        if not solved:
            return blind_prompt(proposed)
        basis = (
            Basis.model_validate_json(await self.after_bank(raw, reviews))
            if reviews
            else await self.service.basis(run)
        )
        answers = IndependentSolutions.model_validate(
            await self.calls.candidate_content(run, UUID(solved))
        )
        return review_prompt(basis, proposed, answers)

    @activity.defn(name="domain.supply_commit")
    async def commit(
        self,
        raw: str,
        candidate: str | None,
        selected: str | None,
        bank_review: list[str],
        solved: str | None = None,
    ) -> None:
        """在未完成的工作上读取生成和检查候选，提交供题结论。"""
        run = RunInput.model_validate_json(raw)
        async with self.service.engine.connect() as db:
            execution = await store.load(db, run.execution_id)
        if execution.state == "completed":
            # 执行已完成，重复提交不覆盖选定结果。
            return
        assert selected or bank_review or solved
        body: dict[str, JsonValue] = (
            await self.calls.candidate_content(run, UUID(candidate))
            if candidate
            else {"questions": []}
        )
        checked: dict[str, JsonValue] = (
            await self.calls.candidate_content(run, UUID(selected)) if selected else {"checks": []}
        )
        basis = await self.service.basis(run)
        bank_checks = None
        if bank_review:
            try:
                _, bank_checks = await self.bank_checks(run, basis, bank_review)
            except IncompleteReview:
                if candidate:
                    raise
        generated = GeneratedQuestions.model_validate(body)
        checks = bind_review_lines(
            basis,
            QualityChecks.model_validate(checked),
            [q.statement for q in generated.questions],
            cards=[q.card() for q in generated.questions],
        )
        if candidate:
            answers = (
                IndependentSolutions.model_validate(
                    await self.calls.candidate_content(run, UUID(solved))
                )
                if solved
                else IndependentSolutions(results=[])
            )
            checks = complete_checks(generated, answers, checks)
        await self.service.save(
            run,
            generated,
            checks,
            UUID(selected or solved or bank_review[-1]),
            bank_checks,
            [UUID(key) for key in bank_review],
            UUID(candidate) if candidate else None,
        )
