"""把 Domain 的新题生成和独立检查接到现有模型底座。"""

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
from deermind.bootstrap.material_operation import PURPOSE as MATERIAL_PURPOSE
from deermind.bootstrap.material_operation import STEP_OPTIONS, material_config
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
)
from deermind.spaces.domain.supply_generation import (
    WORKFLOW,
    Basis,
    GenerateSupply,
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

GENERATE = Purpose(
    "generate_supply",
    Ref(owner="domain", type="ai_purpose", id="generate_supply", version=1),
    Ref(owner="domain", type="prompt", id="generate_supply", version=10),
    Ref(owner="domain", type="ai_schema", id="GeneratedQuestions", version=4),
    GeneratedQuestions,
)
SOLVE = Purpose(
    "solve_supply",
    Ref(owner="domain", type="ai_purpose", id="solve_supply", version=1),
    Ref(owner="domain", type="prompt", id="solve_supply", version=2),
    Ref(owner="domain", type="ai_schema", id="IndependentSolutions", version=1),
    IndependentSolutions,
)
CHECK = Purpose(
    "check_supply",
    Ref(owner="domain", type="ai_purpose", id="check_supply", version=1),
    Ref(owner="domain", type="prompt", id="check_supply", version=11),
    Ref(owner="domain", type="ai_schema", id="QualityChecks", version=3),
    QualityChecks,
)


def supply_config() -> ExecutionConfig | None:
    """复用教材模型连接，分别固定新题生成和独立核验的用途。"""
    base = material_config()
    if base is None:
        # 未配置模型/预算，供题生成与检查暂不可用。
        return None
    profile = base.purpose_bindings[MATERIAL_PURPOSE.name].profile
    return ExecutionConfig(
        revision="domain-supply-11",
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
        # 题库核验、生成、独立解题、最终复核各留一次结构修正，总令牌上限不变。
        budget=base.budget.model_copy(update={"max_model_requests": 8}),
    )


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
                source.requested.task_ref,
                *source.requested.allowed_method_refs,
            ]
            bank_review = None
            if source.bank_units:
                prompt = canonical_json(
                    {
                        "basis": source.question_context(),
                        "questions": [
                            {
                                "statement": unit.question_text(),
                                "source_lines": question_lines(
                                    unit.question_text(), unit.card, display=True
                                ),
                                "answer_basis": unit.answer_basis,
                                "reference_solution": unit.solution,
                            }
                            for unit in source.bank_units
                        ],
                    }
                )
                inputs: list[UserContent] = [prompt]
                for n, u in enumerate(source.bank_units, 1):
                    if u.card:
                        for k, pics in enumerate(
                            [u.card.pictures, *(q.pictures for q in u.card.questions)]
                        ):
                            for j, pic in enumerate(pics, 1):
                                label = f"第{k}问" if k else "公共"
                                inputs.extend(
                                    [
                                        f"候选{n} P{k}.{j} {label}配图{j}",
                                        BinaryContent(
                                            data=b64decode(pic.jpeg), media_type="image/jpeg"
                                        ),
                                    ]
                                )
                bank_review = await execute_ai_task(
                    self.check,
                    PromptCallInput(
                        run=run,
                        step_key="check_bank",
                        call_key="bank",
                        purpose=CHECK.name,
                        prompt_parts=["instructions"],
                        prompt=prompt,
                        material_refs=material_refs,
                        tool_grants=[],
                    ),
                    user_content=inputs if len(inputs) > 1 else None,
                )
                packed = await workflow.execute_activity(
                    "domain.supply_after_bank",
                    args=[raw, str(bank_review)],
                    result_type=str,
                    **STEP_OPTIONS,
                )
                if Basis.model_validate_json(packed).remaining == 0:
                    await workflow.execute_activity(
                        "domain.supply_commit",
                        args=[raw, None, None, str(bank_review)],
                        **STEP_OPTIONS,
                    )
                    return str(bank_review)
            candidate = await execute_ai_task(
                self.generate,
                PromptCallInput(
                    run=run,
                    step_key="generate_candidates",
                    call_key="generate",
                    purpose=GENERATE.name,
                    prompt_parts=["instructions"],
                    prompt=canonical_json(Basis.model_validate_json(packed).question_context()),
                    material_refs=material_refs,
                    tool_grants=[],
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
                PromptCallInput(
                    run=run,
                    step_key="solve_candidates",
                    call_key="solve",
                    purpose=SOLVE.name,
                    prompt_parts=["instructions"],
                    prompt=visible,
                    material_refs=material_refs,
                    tool_grants=[],
                ),
            )
            check_input = await workflow.execute_activity(
                "domain.supply_review_context",
                args=[raw, str(candidate), str(solved)],
                result_type=str,
                **STEP_OPTIONS,
            )
            decision = await execute_ai_task(
                self.check,
                PromptCallInput(
                    run=run,
                    step_key="check_candidates",
                    call_key="check",
                    purpose=CHECK.name,
                    prompt_parts=["instructions"],
                    prompt=check_input,
                    material_refs=material_refs,
                    tool_grants=[],
                ),
            )
            await workflow.execute_activity(
                "domain.supply_commit",
                args=[
                    raw,
                    str(candidate),
                    str(decision),
                    str(bank_review) if bank_review else None,
                    str(solved),
                ],
                **STEP_OPTIONS,
            )
            return str(decision)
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

    @activity.defn(name="domain.supply_after_bank")
    async def after_bank(self, raw: str, decision: str) -> str:
        run = RunInput.model_validate_json(raw)
        basis = await self.service.basis(run)
        checks = QualityChecks.model_validate(
            await self.calls.candidate_content(run, UUID(decision))
        )
        approved = reviewed_bank(
            basis,
            bind_review_lines(
                basis, checks, [u.question_text() for u in basis.bank_units], bank=True
            ),
        )
        # 只为题库未补足的名额生成，避免重复使用已入选的题目。
        return basis.model_copy(
            update={
                "remaining": basis.remaining - len(approved),
                "bank_units": [],
                "seen_statements": [
                    *basis.seen_statements,
                    *(u.question_text() for u, _ in approved),
                ],
            }
        ).model_dump_json()

    @activity.defn(name="domain.supply_review_context")
    async def review(self, raw: str, candidate: str, solved: str | None = None) -> str:
        """以已保存的新题候选及供题依据准备独立核验材料。"""
        run = RunInput.model_validate_json(raw)
        basis = await self.service.basis(run)
        content = await self.calls.candidate_content(run, UUID(candidate))
        questions = GeneratedQuestions.model_validate(content).questions
        if not solved:
            return canonical_json(
                {
                    "questions": [
                        {
                            "question_number": n,
                            "stem": q.stem,
                            "prompts": [u.prompt for u in q.units],
                            "answer_count": len(q.units),
                        }
                        for n, q in enumerate(questions, 1)
                    ]
                }
            )
        independent = await self.calls.candidate_content(run, UUID(solved))
        return canonical_json(
            {
                "basis": basis.question_context(),
                "independent": independent,
                "questions": [
                    {
                        **q.model_dump(mode="json"),
                        "statement": q.statement,
                        "source_lines": question_lines(q.statement, display=True),
                    }
                    for q in questions
                ],
            }
        )

    @activity.defn(name="domain.supply_commit")
    async def commit(
        self,
        raw: str,
        candidate: str | None,
        selected: str | None,
        bank_review: str | None = None,
        solved: str | None = None,
    ) -> None:
        """在未完成的工作上读取生成和检查候选，提交供题结论。"""
        run = RunInput.model_validate_json(raw)
        async with self.service.engine.connect() as db:
            execution = await store.load(db, run.execution_id)
        if execution.state == "completed":
            # 执行已完成，重复提交不覆盖选定结果。
            return
        assert selected or bank_review
        body: dict[str, JsonValue] = (
            await self.calls.candidate_content(run, UUID(candidate))
            if candidate
            else {"questions": []}
        )
        checked: dict[str, JsonValue] = (
            await self.calls.candidate_content(run, UUID(selected)) if selected else {"checks": []}
        )
        bank_checks = (
            QualityChecks.model_validate(await self.calls.candidate_content(run, UUID(bank_review)))
            if bank_review
            else None
        )
        basis = await self.service.basis(run)
        if bank_checks:
            bank_checks = bind_review_lines(
                basis, bank_checks, [u.question_text() for u in basis.bank_units], bank=True
            )
        generated = GeneratedQuestions.model_validate(body)
        checks = bind_review_lines(
            basis, QualityChecks.model_validate(checked), [q.statement for q in generated.questions]
        )
        if candidate:
            answers = (
                IndependentSolutions.model_validate(
                    await self.calls.candidate_content(run, UUID(solved))
                )
                if solved
                else IndependentSolutions(results=[])
            )
            checks = QualityChecks(
                checks=[
                    check
                    if (
                        1 <= check.question_number <= len(generated.questions)
                        and answers.accepts(
                            check.question_number, generated.questions[check.question_number - 1]
                        )
                    )
                    else check.model_copy(update={"judgment": "fail", "reason": "独立解题未通过"})
                    for check in checks.checks
                ]
            )
        await self.service.save(
            run,
            generated,
            checks,
            UUID(selected or str(bank_review)),
            bank_checks,
            UUID(bank_review) if bank_review else None,
            UUID(candidate) if candidate else None,
        )
