"""只将学生确认后的公开题卡与净图交给求解和核验两次独立调用。"""

import json
from typing import ClassVar
from uuid import UUID

from deermind.abstractions.ai.contracts import CallHandle, ExecutionConfig
from deermind.abstractions.encoding import canonical_json
from deermind.abstractions.events import Ref
from deermind.abstractions.executions import RunInput
from deermind.bootstrap.material_operation import STEP_OPTIONS
from deermind.bootstrap.model_config import model_credential
from deermind.bootstrap.notebook_models import notebook_config, notebook_input
from deermind.foundation.ai.execution import Calls
from deermind.foundation.ai.tools import Tools
from deermind.foundation.system.executions import store
from deermind.infrastructure.ai.agent import Purpose, build_agent
from deermind.infrastructure.ai.execution import execute_ai_task
from deermind.spaces.domain.item_bank.proof import WORKFLOW, NotebookProofs
from deermind.spaces.domain.item_bank.public import ProofAnswers, ProofReview, blocked_reason
from deermind.spaces.domain.public import QuestionCard
from pydantic import BaseModel
from pydantic_ai import Agent
from pydantic_ai.durable_exec.temporal import PydanticAIWorkflow
from sqlalchemy.ext.asyncio import AsyncConnection, AsyncEngine
from temporalio import activity, workflow
from temporalio.exceptions import ActivityError, ApplicationError


def check_result(handle: CallHandle, value: BaseModel) -> None:
    """第一次解析即核对原题位置。求解的明确受阻与格式错误分开处理。"""
    if not isinstance(value, (ProofAnswers, ProofReview)):
        raise ValueError("不支持的核对结果")
    question = json.loads(handle.input.prompt)["question"]
    expected = {q["key"]: sorted(r["key"] for r in q["responses"]) for q in question["questions"]}
    if sorted(u.key for u in value.units) != sorted(expected):
        raise ValueError("请逐问保留原题编号，不能重复或遗漏")
    if isinstance(value, ProofAnswers):
        for unit in value.units:
            if not unit.answers:
                blocked_reason(unit.basis)
            elif sorted(r.key for r in unit.answers) != expected[unit.key]:
                raise ValueError("请逐项保留本问作答键")


SOLVE = Purpose(
    "notebook_solve",
    Ref(owner="domain", type="ai_purpose", id="notebook_solve", version=1),
    Ref(owner="domain", type="prompt", id="notebook_solve", version=2),
    Ref(owner="domain", type="ai_schema", id="ProofAnswers", version=1),
    ProofAnswers,
    check_result,
)
REVIEW = Purpose(
    "notebook_review",
    Ref(owner="domain", type="ai_purpose", id="notebook_review", version=1),
    Ref(owner="domain", type="prompt", id="notebook_review", version=2),
    Ref(owner="domain", type="ai_schema", id="ProofReview", version=1),
    ProofReview,
    check_result,
)


async def proof_config(db: AsyncConnection) -> ExecutionConfig:
    return await notebook_config(db, (SOLVE, REVIEW))


def configure_proofs(engine: AsyncEngine, queue: str) -> NotebookProofs:
    """供 Worker 登记执行入口，API 另外校验学生本人对原题的引用。"""
    return NotebookProofs(engine, queue, proof_config)


def proof_input(card: QuestionCard, proposed: ProofAnswers | None) -> list[str]:
    """先整题、后各问同时按标注顺序发送图像。图像字节不进入模型文本。"""
    images = [
        (f"第{unit}问图{number}" if unit else f"公共图{number}", pic.jpeg)
        for unit, group in enumerate([card.pictures, *(q.pictures for q in card.questions)])
        for number, pic in enumerate(group, 1)
    ]
    visible = card.model_dump(
        mode="json",
        exclude={
            "pictures": {"__all__": {"jpeg"}},
            "questions": {"__all__": {"pictures": {"__all__": {"jpeg"}}}},
        },
    )
    material = canonical_json(
        {
            "question": visible,
            "image_order": [label for label, _ in images],
            **({"proposed": proposed.model_dump(mode="json")} if proposed else {}),
        }
    )
    return [material, *(jpeg for _, jpeg in images)]


@workflow.defn(name=WORKFLOW, sandboxed=False)
class NotebookProofWorkflow(PydanticAIWorkflow):
    """求解时不见任何答案。核验时读取该次求解，不向模型提供人工状态或写权限。"""

    agents: ClassVar[dict[str, Agent[CallHandle, BaseModel]]]

    @workflow.run
    async def run(self, body: str) -> str:
        run = RunInput.model_validate_json(body)
        keys: list[str] = []
        try:
            await workflow.execute_activity("runtime.execution_started", body, **STEP_OPTIONS)
            for purpose in (SOLVE, REVIEW):
                material = await workflow.execute_activity(
                    "notebook.proof_input",
                    args=[body, keys[0] if keys else ""],
                    result_type=list[str],
                    **STEP_OPTIONS,
                )
                if purpose == REVIEW and not material:
                    break
                request, content = notebook_input(run, purpose, material, ["instructions"])
                candidate = await execute_ai_task(
                    self.agents[purpose.name], request, user_content=content
                )
                keys.append(str(candidate))
            await workflow.execute_activity(
                "notebook.proof_finish",
                args=[body, keys[0], keys[1] if len(keys) == 2 else None],
                **STEP_OPTIONS,
            )
            return keys[-1]
        except (ActivityError, ApplicationError):
            await workflow.execute_activity(
                "runtime.execution_failed", args=[body, "NOTEBOOK_PROOF_FAILED"], **STEP_OPTIONS
            )
            raise ApplicationError("Notebook proof failed", non_retryable=True) from None


class ProofActivities:
    def __init__(self, service: NotebookProofs, calls: Calls) -> None:
        self.service = service
        self.calls = calls
        NotebookProofWorkflow.agents = {
            p.name: build_agent(p, calls, Tools(calls, []), model_credential)
            for p in (SOLVE, REVIEW)
        }
        NotebookProofWorkflow.__pydantic_ai_agents__ = list(NotebookProofWorkflow.agents.values())

    @activity.defn(name="notebook.proof_input")
    async def prepare(self, body: str, prior: str) -> list[str]:
        run = RunInput.model_validate_json(body)
        proposed = (
            ProofAnswers.model_validate(await self.calls.candidate_content(run, UUID(prior)))
            if prior
            else None
        )
        card = await self.service.question(run, proposed)
        return proof_input(card, proposed) if card else []

    @activity.defn(name="notebook.proof_finish")
    async def finish(self, body: str, solved: str, reviewed: str | None) -> None:
        run = RunInput.model_validate_json(body)
        async with self.service.engine.connect() as db:
            if (await store.load(db, run.execution_id)).state == "completed":
                return
        answers = ProofAnswers.model_validate(await self.calls.candidate_content(run, UUID(solved)))
        review_key = UUID(reviewed) if reviewed else None
        verdict = (
            ProofReview.model_validate(await self.calls.candidate_content(run, review_key))
            if review_key
            else None
        )
        await self.service.save(run, answers, verdict, UUID(solved), review_key)
