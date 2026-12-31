"""把评价解释接到共享 Temporal Worker 和受控模型。"""

import json
import re
from base64 import b64decode
from typing import Any, ClassVar
from uuid import UUID

from deermind.abstractions.ai.contracts import (
    Budget,
    CallHandle,
    ExecutionConfig,
    PromptCallInput,
    PurposeBinding,
)
from deermind.abstractions.encoding import canonical_json
from deermind.abstractions.events import FactModel, Ref
from deermind.abstractions.executions import RunInput
from deermind.bootstrap.material_operation import STEP_OPTIONS
from deermind.bootstrap.model_config import model_profile
from deermind.bootstrap.question_images import answer_photos, card_images
from deermind.foundation.ai.execution import Calls
from deermind.foundation.ai.tools import Tools
from deermind.foundation.system.events.query import EventReader
from deermind.infrastructure.ai.agent import Purpose, build_agent
from deermind.infrastructure.ai.execution import execute_ai_task
from deermind.infrastructure.ai.models import SecretReader
from deermind.spaces.domain.public import QuestionCard
from deermind.spaces.evaluation import interpretation
from deermind.spaces.evaluation.inputs import INTERPRETATION_REF, EvaluationInputs
from deermind.spaces.evaluation.mastery import Mastery
from deermind.spaces.evaluation.operations import TEACHING_WORKFLOW, WORKFLOW, EvaluationOperations
from deermind.spaces.interaction.conversation import Conversation
from pydantic import BaseModel
from pydantic_ai import Agent
from pydantic_ai.durable_exec.temporal import PydanticAIWorkflow
from pydantic_ai.messages import BinaryContent, UserContent
from temporalio import activity, workflow
from temporalio.exceptions import ActivityError, ApplicationError

PURPOSE = Purpose(
    "interpret_submission",
    Ref(owner="evaluation", type="ai_purpose", id="interpret_submission", version=1),
    Ref(owner="evaluation", type="prompt", id="interpret_submission", version=9),
    Ref(owner="evaluation", type="ai_schema", id=INTERPRETATION_REF, version=2),
    interpretation.Interpretation,
)
TEACHING = Purpose(
    "interpret_teaching",
    Ref(owner="evaluation", type="ai_purpose", id="interpret_teaching", version=1),
    Ref(owner="evaluation", type="prompt", id="interpret_teaching", version=5),
    PURPOSE.schema_ref,
    interpretation.Interpretation,
)


def evaluation_config(combinations: int) -> tuple[ExecutionConfig, int]:
    """按固定候选规模计算请求和工作上限，模型配置与教学分开。"""
    count = max(1, combinations)
    requests = 8 * count
    profile = model_profile("evaluation")
    config = ExecutionConfig(
        revision="evaluation-6",
        purpose_bindings={
            purpose.name: PurposeBinding(
                contract_ref=purpose.contract_ref,
                prompt_ref=purpose.prompt_ref,
                schema_ref=purpose.schema_ref,
                tool_refs=[],
                profile=profile,
            )
            for purpose in (TEACHING,)
        },
        budget=Budget(
            max_model_requests=requests,
            max_tool_attempts=0,
            max_repairs=1,
            max_input_tokens=32768,
            max_output_tokens=8192,
            max_total_tokens=requests * 40960,
            max_input_bytes=128 * 1024,
            max_result_bytes=64 * 1024,
            finalize_reserve_seconds=30,
        ),
    )
    return config, 600 * count


def configure_evaluation_operation(
    inputs: EvaluationInputs, task_queue: str, reader: EventReader
) -> EvaluationOperations:
    """接入评价专用预算、任务队列和已保存的事实。"""
    return EvaluationOperations(inputs, task_queue, evaluation_config, reader)


# 固定评价输入与可复用解释；仅有待解释的选项时才生成提示词。
class ModelMaterial(FactModel):
    input_ref: Ref
    material_refs: list[Ref]
    prompt: str | None
    pictures: list[tuple[str, str]] = []
    interpretation_ref: Ref | None = None


def question_images(prompt: str) -> tuple[str, list[tuple[str, str]]]:
    """只解析本次出题快照。移除文本中的图像编码，按原序附上原图和作答。"""
    if '"question_card"' not in prompt:
        return prompt, []
    data = json.loads(prompt)
    pictures: list[tuple[str, str]] = []
    answer: dict[str, Any] = {}
    for number, material in enumerate(data["materials"], 1):
        material["material_number"] = number
        if material["role"] == "answer" and isinstance(material["content"], dict):
            answer = material["content"]
            for index, link in enumerate(answer.get("attachments", []), 1):
                link.pop("file_ref", None)
                link["label"] = f"【照片{index}】"
    for item in data["materials"]:
        if item["role"] != "question" or not isinstance(item["content"], dict):
            continue
        raw = item["content"].get("method_conditions", {}).get("question_card")
        if not raw:
            continue
        card = QuestionCard.model_validate(raw)
        pictures.extend(card_images(card, answer))
    prompt = canonical_json(data)
    return re.sub(r'"jpeg":"[^"]+"', '"jpeg":"附图"', prompt), pictures


def teaching_recheck(prompt: str) -> str:
    """重新取证时只开放实际讲解文字，保留判据与原始材料序号。"""
    data = json.loads(prompt)
    for i, item in enumerate(data["materials"]):
        if item["role"] != "teaching":
            data["materials"][i] = {"role": item["role"]}
    return (
        "引用时 material 必须照抄 teaching 正文的 material_number，不能重新编号。"
        "没有实际讲解的候选不输出。只布置题目让学生回答"
        "而未讲解时，candidates 和 unattributed 都返回空列表，declared_external_help 返回 null。\n"
        + canonical_json(data)
    )


async def _evaluate(raw: str, agent: Agent[CallHandle, BaseModel], purpose: Purpose) -> str:
    run = RunInput.model_validate_json(raw)
    try:
        await workflow.execute_activity("runtime.execution_started", raw, **STEP_OPTIONS)
        payload = await workflow.execute_activity(
            "evaluation.prepare_input", raw, result_type=str, **STEP_OPTIONS
        )
        material = ModelMaterial.model_validate_json(payload)
        publish_mastery = workflow.patched("evaluation-publish-mastery")
        if material.interpretation_ref is not None or (publish_mastery and material.prompt is None):
            # 已有解释可复用，或纯主流程无需生成解释，直接按依据发布掌握度。
            basis = material.interpretation_ref or material.input_ref
            return await _publish(raw, basis)
        if material.prompt is None:
            # 无提示词、也不发布掌握度：直接按输入完成执行。
            await workflow.execute_activity(
                "runtime.execution_completed",
                args=[raw, material.input_ref.model_dump_json()],
                **STEP_OPTIONS,
            )
            return material.input_ref.id
        key = (
            "interpret-card"
            if material.pictures and workflow.patched("interpret-card-materials")
            else "interpret"
        )
        if purpose.name == TEACHING.name:
            key = "interpret-numbered-teaching"
        elif workflow.patched("evaluation-numbered-submission"):
            # 作答材料新增显式 choice 编号。恢复执行不能复用旧材料的候选。
            key = "interpret-numbered-submission"
        prompt = material.prompt
        repairable = workflow.patched("evaluation-recite-once")
        while True:
            inputs: list[UserContent] = [prompt]
            for label, image in material.pictures:
                inputs.extend(
                    [label, BinaryContent(data=b64decode(image), media_type="image/jpeg")]
                )
            candidate = await execute_ai_task(
                agent,
                PromptCallInput(
                    run=run,
                    step_key=purpose.name,
                    call_key=key,
                    purpose=purpose.name,
                    prompt_parts=["instructions"],
                    prompt=prompt,
                    material_refs=material.material_refs,
                    tool_grants=[],
                ),
                user_content=inputs if material.pictures else None,
            )
            # 旧历史中的 Activity 只有两个参数，重放时须保留原调用形状。
            arguments = (
                [raw, str(candidate), publish_mastery] if publish_mastery else [raw, str(candidate)]
            )
            try:
                interpretation_id = await workflow.execute_activity(
                    "evaluation.save_interpretation",
                    args=arguments,
                    result_type=str,
                    **STEP_OPTIONS,
                )
                break
            except ActivityError as exc:
                # 作答范围越界和引文错误共用一次重新取证机会，所有校验照常执行。
                if not repairable or not isinstance(exc.cause, ApplicationError):
                    raise
                bad_choice = exc.cause.type == "InvalidChoice" and purpose.name == PURPOSE.name
                if not bad_choice and exc.cause.type != "InvalidCitation":
                    raise
                repairable = False
                key += "-recite"
                if bad_choice:
                    prompt = (
                        "上次 choice 编号越界。请只照抄 choices[].choice，按一个编号一条候选汇总"
                        "整题所有小问。小问、材料和判据的序号都不能充当 choice。\n" + prompt
                    )
                    continue
                if purpose.name == TEACHING.name and workflow.patched("recite-teaching-materials"):
                    # 保持材料编号，避免模型把活动名或结束原因误引作讲解内容。
                    key += "-" + str(run.attempt_id)
                    prompt = teaching_recheck(prompt)
                prompt = (
                    "上次引文未命中原文。请重新核对材料编号，逐字引用简短连续的原句，保留标点，不拼接或转述。没有原文支持就标为未知。\n"
                    + prompt
                )
        if not publish_mastery:
            return interpretation_id
        return await _publish(
            raw, Ref(owner="evaluation", type="interpretation", id=interpretation_id)
        )
    except (ActivityError, ApplicationError):
        # 业务活动失败：落失败回执后转不可重试应用错误。
        await workflow.execute_activity(
            "runtime.execution_failed",
            args=[raw, "EVALUATION_INTERPRETATION_FAILED"],
            **STEP_OPTIONS,
        )
        raise ApplicationError("Evaluation interpretation failed", non_retryable=True) from None


async def _publish(raw: str, basis: Ref) -> str:
    return await workflow.execute_activity(
        "evaluation.publish_mastery",
        args=[raw, basis.model_dump_json()],
        result_type=str,
        **STEP_OPTIONS,
    )


@workflow.defn(name=WORKFLOW, sandboxed=False)
class EvaluationWorkflow(PydanticAIWorkflow):
    """按评价解释用途执行候选生成及结果发布。"""

    agent: ClassVar[Agent[CallHandle, BaseModel]]

    @workflow.run
    async def run(self, raw: str) -> str:
        """使用评价解释的 Agent 和用途绑定运行本次工作。"""
        return await _evaluate(raw, self.agent, PURPOSE)


@workflow.defn(name=TEACHING_WORKFLOW, sandboxed=False)
class TeachingWorkflow(PydanticAIWorkflow):
    """按教学解释用途复用评价执行和发布流程。"""

    agent: ClassVar[Agent[CallHandle, BaseModel]]

    @workflow.run
    async def run(self, raw: str) -> str:
        """使用教学用途绑定读取材料并解释评价输入。"""
        return await _evaluate(raw, self.agent, TEACHING)


class EvaluationActivities:
    """在 Activity 中取材、校验解释候选和提交正式掌握度。"""

    def __init__(
        self,
        service: EvaluationOperations,
        calls: Calls,
        credential: SecretReader,
        conversation: Conversation | None = None,
    ) -> None:
        self.service, self.calls = service, calls
        if conversation:
            from functools import partial

            from deermind.spaces.domain.course_supply import valid_issued
            from deermind.spaces.interaction.answer_feedback import complete_mistake

            service.inputs.collect_mistake = partial(complete_mistake, conversation)
            service.inputs.valid_issued = partial(
                valid_issued, protect=conversation.bank.protect_course
            )
        self.mastery = Mastery(service.inputs, service.registry)
        tools = Tools(calls, [])
        # 保留模型原始响应，按同一完整 JSON 对象校验。额外闭括号不应堵住空间评价队列。
        EvaluationWorkflow.agent = build_agent(
            PURPOSE, calls, tools, credential, allow_repeated_closers=True
        )
        EvaluationWorkflow.__pydantic_ai_agents__ = [EvaluationWorkflow.agent]
        TeachingWorkflow.agent = build_agent(
            TEACHING, calls, tools, credential, allow_repeated_closers=True
        )
        TeachingWorkflow.__pydantic_ai_agents__ = [TeachingWorkflow.agent]

    @activity.defn(name="evaluation.prepare_input")
    async def prepare(self, raw: str) -> str:
        """读取检查点及材料，仅在需要新解释时组装提示词。"""
        run = RunInput.model_validate_json(raw)
        checkpoint = await self.service.checkpoint(run)
        bundle = await self.service.materials(run)
        input_ref = Ref(owner="evaluation", type="evaluation_input", id=str(bundle.record.input_id))
        prompt = None
        if checkpoint is None and bundle.record.source_kind == "answer":
            if bundle.record.input.round_ref:
                checkpoint = await self.service.save(
                    run,
                    None,
                    interpretation.Interpretation(
                        candidates=[], unattributed=[], declared_external_help=None
                    ),
                    True,
                )
        elif checkpoint is None and interpretation.choices(bundle):
            # 先按当前输入判断是否有解释选项，确需解释时再查询可比较的历史。
            historical = await self.service.history(bundle)
            prompt = interpretation.prompt(bundle, historical.checks, list(historical.comparison))
        prompt, pictures = question_images(prompt) if prompt else (None, [])
        if prompt and bundle.source.source_kind == "answer":
            for material in bundle.source.materials:
                if material.role == "answer" and isinstance(material.content, dict):
                    pictures.extend(
                        await answer_photos(self.service.inputs.attachments, material.content)
                    )
        return ModelMaterial(
            input_ref=input_ref,
            material_refs=[input_ref, *bundle.domain.keys()],
            prompt=prompt,
            pictures=pictures,
            interpretation_ref=checkpoint,
        ).model_dump_json()

    @activity.defn(name="evaluation.save_interpretation")
    async def save(self, raw: str, candidate: str, publish_mastery: bool = False) -> str:
        """按本次执行读取并校验候选，返回已保存解释的引用编号。"""
        run = RunInput.model_validate_json(raw)
        candidate_id = UUID(candidate)
        content = await self.calls.candidate_content(run, candidate_id)
        decoded = interpretation.Interpretation.model_validate_json(canonical_json(content))
        try:
            result = await self.service.save(run, candidate_id, decoded, publish_mastery)
        except (interpretation.InvalidCitation, interpretation.InvalidChoice) as exc:
            raise ApplicationError(str(exc), type=type(exc).__name__, non_retryable=True) from exc
        return result.id

    @activity.defn(name="evaluation.publish_mastery")
    async def publish(self, raw: str, basis: str) -> str:
        """依据固定评价输入或解释记录保存掌握度，返回结果编号。"""
        reference = await self.mastery.save(
            RunInput.model_validate_json(raw), Ref.model_validate_json(basis)
        )
        return reference.id
