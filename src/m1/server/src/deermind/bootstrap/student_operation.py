"""装配学习助手的模型、输入与持久回复步骤。"""

import asyncio
import json
import os
from base64 import b64decode
from collections.abc import Awaitable, Callable
from typing import ClassVar
from uuid import UUID, uuid5

from deermind.abstractions.ai.contracts import (
    Budget,
    CallHandle,
    ExecutionConfig,
    PromptCallInput,
    PurposeBinding,
)
from deermind.abstractions.events import Ref
from deermind.abstractions.executions import RunInput
from deermind.abstractions.task_supply import SuppliedTask
from deermind.abstractions.waits import WaitCall
from deermind.bootstrap.material_operation import STEP_OPTIONS
from deermind.bootstrap.model_config import model_credential, model_profile
from deermind.bootstrap.question_images import student_material, unpack_feedback
from deermind.bootstrap.student_tools import configure_student_tools
from deermind.foundation.ai.execution import Calls
from deermind.foundation.system.executions import store
from deermind.foundation.system.waits.service import Waits
from deermind.infrastructure.ai.agent import Purpose, build_agent
from deermind.infrastructure.ai.execution import execute_ai_task
from deermind.infrastructure.temporal.waits import WaitSignals
from deermind.spaces.domain.public import PresentedQuestion, TaskRef
from deermind.spaces.evaluation.public import ClaimDetail, ClaimRef
from deermind.spaces.interaction import greetings, memory_steps
from deermind.spaces.interaction.answer_feedback import check_feedback
from deermind.spaces.interaction.detection_help import prepare_help
from deermind.spaces.interaction.detection_preparation import DetectionPreparation, PlanWork
from deermind.spaces.interaction.learning_materials import TOOL_REFS, reply_materials
from deermind.spaces.interaction.public import PREPARE_DETECTION, SUBMIT_ANSWER, QuestionPart
from deermind.spaces.interaction.reply_candidate import ReplyCandidate
from deermind.spaces.interaction.student_context import ReadQuestion
from deermind.spaces.interaction.student_turns import StudentTurns
from deermind.spaces.interaction.task_facts import assessment_conditions
from deermind.spaces.interaction.teaching_questions import (
    TeachingCard,
    question_trigger,
    request_question,
)
from deermind.spaces.interaction.turn_requests import WORKFLOW
from pydantic import BaseModel
from pydantic_ai import Agent
from pydantic_ai.durable_exec.temporal import PydanticAIWorkflow
from pydantic_ai.messages import BinaryContent, UserContent
from sqlalchemy.ext.asyncio import AsyncConnection
from temporalio import activity, workflow
from temporalio.exceptions import ActivityError, ApplicationError


def reply_parts(prompt: str, after_round: bool) -> list[str]:
    """由业务输入确定场景，判题不携带教学、记忆和活动选择指令。"""
    if after_round:
        return ["instructions", "after_round"]
    if json.loads(prompt.partition("\n本轮输入（JSON）")[0]).get("mode") == "answer_feedback":
        return ["feedback"]
    return ["instructions"]


def check_reply(handle: CallHandle, value: BaseModel) -> None:
    """首次解析时验证输出职责，避免默认值掩盖漏报。"""
    if not isinstance(value, ReplyCandidate):
        raise ValueError("学生回复合同不匹配")
    request = handle.input
    if request.step_key == "activity_summary":
        if (
            value.intent != "memory_summary"
            or len(value.wording) > 768
            or any(v for k, v in value if k not in {"intent", "wording", "topic"})
        ):
            raise ValueError("摘要不合规")
        return
    data = json.loads(request.prompt.partition("\n本轮输入（JSON）")[0])
    if data.get("mode") == "answer_feedback":
        check_feedback(True, value)
        expected = [(r["unit_key"], r["response_key"]) for r in data["review_targets"]]
        actual = [(r.unit_key, r.response_key) for r in value.response_results]
        if (
            sorted(actual) != sorted(expected)
            or len(set(actual)) != len(actual)
            or value.unit_results
        ):
            raise ValueError("作答项编号不匹配")
    elif value.intent == "memory_summary" or value.response_results:
        raise ValueError("普通对话不能判题或写摘要")


PURPOSE = Purpose(
    "student_conversation",
    Ref(owner="interaction", type="ai_purpose", id="student_conversation", version=2),
    Ref(owner="interaction", type="prompt", id="student_conversation", version=45),
    Ref(owner="interaction", type="ai_schema", id="ReplyCandidate", version=25),
    ReplyCandidate,
    check_reply,
)


GREETING = Purpose(
    "growth_greeting",
    Ref(owner="interaction", type="ai_purpose", id="growth_greeting", version=1),
    Ref(owner="interaction", type="prompt", id="growth_greeting", version=1),
    Ref(owner="interaction", type="ai_schema", id="Greeting", version=1),
    greetings.Greeting,
)


def greeting_config() -> ExecutionConfig:
    return ExecutionConfig(
        revision="growth-greeting-1",
        purpose_bindings={
            GREETING.name: PurposeBinding(
                contract_ref=GREETING.contract_ref,
                prompt_ref=GREETING.prompt_ref,
                schema_ref=GREETING.schema_ref,
                tool_refs=[],
                profile=model_profile("student"),
                max_output_tokens=128,
            )
        },
        budget=Budget(
            max_model_requests=1,
            max_tool_attempts=0,
            max_repairs=0,
            max_input_tokens=4096,
            max_output_tokens=128,
            max_total_tokens=4224,
            max_input_bytes=16384,
            max_result_bytes=4096,
            finalize_reserve_seconds=15,
        ),
    )


def student_config() -> ExecutionConfig | None:
    """仅在显式启用学生模型时固定学习助手的用途、工具权限和预算。"""
    if os.environ.get("M1_STUDENT_MODEL_ENABLED") != "true":
        # 未显式启用对话模型，返回空配置关闭该路径。
        return None
    return ExecutionConfig(
        revision="student-conversation-44",
        purpose_bindings={
            PURPOSE.name: PurposeBinding(
                contract_ref=PURPOSE.contract_ref,
                prompt_ref=PURPOSE.prompt_ref,
                schema_ref=PURPOSE.schema_ref,
                tool_refs=list(TOOL_REFS.values()),
                profile=model_profile("student"),
            )
        },
        budget=Budget(
            max_model_requests=4,
            max_tool_attempts=2,
            max_repairs=1,
            max_input_tokens=96_000,
            max_output_tokens=2048,
            max_total_tokens=200_000,
            max_input_bytes=128 * 1024,
            max_result_bytes=32 * 1024,
            finalize_reserve_seconds=15,
        ),
    )


def configure_detection(
    student: StudentTurns,
    waiting: Waits,
    domain_for: Callable[[AsyncConnection, UUID], Awaitable[UUID]],
    read_claim: Callable[[UUID, int | None], Awaitable[ClaimDetail]],
    supplied: Callable[
        [AsyncConnection, UUID, UUID],
        Awaitable[list[tuple[PresentedQuestion, SuppliedTask, UUID]]],
    ],
) -> DetectionPreparation:
    """从固定 Claim 修订读取任务，接入供题和持久等待。"""

    async def read_task(claim: ClaimRef) -> TaskRef:
        return (await read_claim(claim.claim_id, claim.revision)).claim.definition.task_ref

    async def preflight(
        scope: UUID, adoption: UUID, course: UUID, tasks: list[UUID]
    ) -> tuple[set[tuple[UUID, int, str]], set[tuple[str, int, str]]]:
        from datetime import UTC, datetime
        from decimal import Decimal

        from deermind.spaces.domain.runtime_anchors import active_roles
        from deermind.spaces.evaluation.belief import decayed_probability
        from deermind.spaces.evaluation.goal_calculation import THRESHOLD

        read = student.context_builder.read_mastery
        met: set[tuple[str, int, str]] = set()
        if read:
            items = (await read(scope, adoption, None))["items"]
            assert isinstance(items, list)
            for row in items:
                if (
                    isinstance(row, dict)
                    and row.get("p_obs") is not None
                    and row.get("last_observed_at")
                ):
                    if (
                        decayed_probability(
                            Decimal(str(row["p_obs"])),
                            datetime.fromisoformat(str(row["last_observed_at"])),
                            datetime.now(UTC),
                        )
                        >= THRESHOLD
                    ):
                        met.add(
                            (
                                str(row["claim_id"]),
                                int(str(row["claim_revision"])),
                                str(row["aspect_code"]),
                            )
                        )
        async with student.conversation.engine.connect() as db:
            return await active_roles(db, course, tasks), met

    prepared = DetectionPreparation(
        student.conversation,
        student.registry,
        student.activity_config,
        waiting,
        domain_for,
        read_task,
        supplied,
    )
    prepared.preflight = preflight
    return prepared


@workflow.defn(name=WORKFLOW, sandboxed=False)
class StudentWorkflow(PydanticAIWorkflow):
    """编排学生输入的应答、检测、教学复核和掌握度跟进。"""

    agent: ClassVar[Agent[CallHandle, BaseModel]]
    greeter: ClassVar[Agent[CallHandle, BaseModel]]

    def __init__(self) -> None:
        self.signals = WaitSignals()

    # 缓存已通知的等待编号，正式结果由探测步骤读取。
    @workflow.signal(name="runtime.wait_changed")
    def resume_wait(self, identity: str) -> None:
        self.signals.receive(identity)

    @workflow.run
    async def run(self, raw: str) -> str:
        """按受理的实现引用和活动上下文选择流程，失败经生命周期入口收尾。"""
        run = RunInput.model_validate_json(raw)
        try:
            await workflow.execute_activity("runtime.execution_started", raw, **STEP_OPTIONS)
            if run.implementation_ref.id == greetings.NAME:
                material = await workflow.execute_activity(
                    "interaction.prepare_greeting", raw, result_type=str, **STEP_OPTIONS
                )
                value = ""
                if material:
                    result = await execute_ai_task(self.greeter, greeting_input(run, material))
                    value = str(result)
                await workflow.execute_activity(
                    "interaction.save_greeting", args=[raw, value], **STEP_OPTIONS
                )
                return raw
            if run.implementation_ref.id == PREPARE_DETECTION:
                # 检测准备子流程：不进入对话回复，直接完成准备后返回。
                await self._prepare_detection(raw, None)
                return raw
            is_submission = run.implementation_ref.id == SUBMIT_ANSWER
            if not is_submission:
                # 检测反馈即使迟到，也只处理原作答，不可触发当前活动的摘要、开轮或出题。
                if workflow.patched(
                    "resume_registered_chat_detection"
                ) and await self._prepare_detection(raw, None, restore=True):
                    return raw
                if workflow.patched("student_activity_memory"):
                    await self._refresh_memory(run, raw)
            context = await workflow.execute_activity(
                "interaction.student_context", raw, result_type=str, **STEP_OPTIONS
            )
            mode = json.loads(context.partition("\n本轮输入（JSON）\n")[0]).get("mode")
            if is_submission and mode == "program_feedback":
                await workflow.execute_activity(
                    "interaction.student_finish", args=[raw, None], **STEP_OPTIONS
                )
                return raw
            context, request, content = reply_input(run, context)
            candidate = await execute_ai_task(self.agent, request, user_content=content)
            if is_submission:
                await workflow.execute_activity(
                    "interaction.student_finish", args=[raw, str(candidate)], **STEP_OPTIONS
                )
                return str(candidate)
            post_close = False
            if workflow.patched("student_detection_help") and mode == "detection_message":
                confirmed = await workflow.execute_activity(
                    "interaction.detection_help",
                    args=[raw, str(candidate)],
                    result_type=str,
                    **STEP_OPTIONS,
                )
                if confirmed:
                    # 帮助上下文已确认，标记为关闭后再生成后续回复。
                    context, post_close = confirmed, True
                    context, request, content = reply_input(run, context, after_round=True)
                    candidate = await execute_ai_task(self.agent, request, user_content=content)
            elif workflow.patched("student_prepare_detection") and await self._prepare_detection(
                raw, str(candidate)
            ):
                # 检测准备已闭环，直接返回候选。
                return str(candidate)
            await self._finish_reply(raw, str(candidate), post_close=post_close)
            return str(candidate)
        except (ActivityError, ApplicationError):
            # 活动失败：落失败回执后转不可重试应用错误。
            await workflow.execute_activity(
                "runtime.execution_failed",
                args=[raw, "STUDENT_REPLY_FAILED"],
                **STEP_OPTIONS,
            )
            raise ApplicationError("Student reply failed", non_retryable=True) from None

    async def _refresh_memory(self, run: RunInput, raw: str) -> None:
        try:
            material = await workflow.execute_activity(
                "interaction.prepare_memory", raw, result_type=str, **STEP_OPTIONS
            )
            if not material:
                # 无可摘要材料，跳过记忆刷新。
                return
            summary = await execute_ai_task(self.agent, summary_input(run, material))
            await workflow.execute_activity(
                "interaction.save_memory", args=[raw, material, str(summary)], **STEP_OPTIONS
            )
        except (ActivityError, ApplicationError):
            # 原消息仍可供主回应使用，摘要属于辅助步骤。
            workflow.logger.info("当前活动摘要不可用，使用已保存原文")

    async def _prepare_detection(
        self, raw: str, candidate: str | None, *, restore: bool = False
    ) -> bool:
        prepared = await workflow.execute_activity(
            "interaction.restore_detection" if restore else "interaction.prepare_detection",
            args=[raw] if restore else [raw, candidate],
            result_type=str,
            **STEP_OPTIONS,
        )
        if not prepared:
            # 无检测计划，不进入准备流程。
            return False
        plan = PlanWork.model_validate_json(prepared)
        available: list[str] = []
        # 逐组等待供题结算，记录已就绪的触发项。
        for group in plan.groups:
            settlement = await self.signals.resume(
                group.waiting,
                activity_timeout=STEP_OPTIONS["start_to_close_timeout"],
                retry_policy=STEP_OPTIONS["retry_policy"],
            )
            result = settlement.handling_receipt_ref
            if result is not None and result.type == "supply_batch":
                # 结算为供题批次，该组触发项可用。
                available.append(str(group.trigger))
        await workflow.execute_activity(
            "interaction.finish_detection_plan",
            args=[raw, prepared, available],
            **STEP_OPTIONS,
        )
        return True

    async def _finish_reply(self, raw: str, candidate: str, *, post_close: bool) -> None:
        """直接接收主回复。保留供题等待和关轮后的专用收尾。"""
        arguments = [raw, candidate]
        if post_close:
            # 帮助关闭后的收尾：不再等待供题。
            await workflow.execute_activity(
                "interaction.student_finish", args=[*arguments, False, True], **STEP_OPTIONS
            )
            return
        if workflow.patched("student_wait_for_teaching_supply"):
            settled = None
            question = await workflow.execute_activity(
                "interaction.student_question",
                args=[raw, candidate],
                result_type=str,
                **STEP_OPTIONS,
            )
            if question:
                # 已生成待解题目，等待供题批次结算。
                settled = await self.signals.resume(
                    WaitCall.model_validate_json(question),
                    activity_timeout=STEP_OPTIONS["start_to_close_timeout"],
                    retry_policy=STEP_OPTIONS["retry_policy"],
                )
            result_ref = settled.handling_receipt_ref if settled else None
            await workflow.execute_activity(
                "interaction.student_finish",
                args=[*arguments, bool(result_ref and result_ref.type == "supply_batch")],
                **STEP_OPTIONS,
            )
            return
        await workflow.execute_activity(
            "interaction.student_finish", args=arguments, **STEP_OPTIONS
        )


def summary_input(run: RunInput, material: str) -> PromptCallInput:
    picked = memory_steps.SummaryMaterial.model_validate_json(material)
    return PromptCallInput(
        run=run,
        step_key="activity_summary",
        call_key="student-summary",
        purpose=PURPOSE.name,
        prompt_parts=["summary"],
        prompt=material,
        material_refs=picked.covered_refs,
        tool_grants=[],
    )


def greeting_input(run: RunInput, material: str) -> PromptCallInput:
    return PromptCallInput(
        run=run,
        step_key="greeting",
        call_key="growth-greeting",
        purpose=GREETING.name,
        prompt_parts=["instructions"],
        prompt=material,
        material_refs=[run.input_ref],
        tool_grants=[],
    )


def reply_input(
    run: RunInput, raw: str, *, after_round: bool = False
) -> tuple[str, PromptCallInput, list[UserContent] | None]:
    """按受理场景选择专用指令，图片仅按原顺序传给模型。"""
    context, images = unpack_feedback(raw)
    prompt, refs, tools = reply_materials(context, run.input_ref)
    request = PromptCallInput(
        run=run,
        step_key="post_detection_help" if after_round else "reply",
        call_key="student-after-round" if after_round else "student-conversation",
        purpose=PURPOSE.name,
        prompt_parts=reply_parts(prompt, after_round),
        prompt=prompt,
        material_refs=refs,
        tool_grants=tools,
    )
    return context, request, feedback_inputs(prompt, images)


def feedback_inputs(prompt: str, images: list[tuple[str, str]]) -> list[UserContent] | None:
    """仅在存在题图或笔迹时使用多模态输入。"""
    if not images:
        return None
    inputs: list[UserContent] = [prompt]
    for label, image in images:
        inputs.extend([label, BinaryContent(data=b64decode(image), media_type="image/jpeg")])
    return inputs


def post_round_reply(candidate: ReplyCandidate) -> ReplyCandidate:
    """检测帮助已结束时，将带教学内容的后续回复归为教学。"""
    if candidate.intent == "detection_help" and candidate.teaching is not None:
        # 帮助回复带教学内容时，归并为教学意图。
        return candidate.model_copy(update={"intent": "explanation"})
    return candidate


class StudentActivities:
    """为学习工作流读取当前业务材料、检查模型候选并保存正式回应。"""

    def __init__(
        self,
        service: StudentTurns,
        calls: Calls,
        waits: Waits,
        domain_for: Callable[[AsyncConnection, UUID], Awaitable[UUID]],
        question: Callable[
            [AsyncConnection, UUID, UUID],
            Awaitable[tuple[PresentedQuestion, SuppliedTask, UUID, bool] | None],
        ],
        fixed_question: ReadQuestion,
        detection: DetectionPreparation,
    ) -> None:
        self.service = service
        self.calls = calls
        self.waits, self.domain_for, self.question = waits, domain_for, question
        self.fixed_question = fixed_question
        self.detection = detection
        tools = configure_student_tools(service.engine, service.read_course, calls)
        StudentWorkflow.greeter = build_agent(GREETING, calls, tools, model_credential)
        StudentWorkflow.agent = build_agent(
            PURPOSE,
            calls,
            tools,
            model_credential,
            first_batch_limit=2,
        )
        StudentWorkflow.__pydantic_ai_agents__ = [StudentWorkflow.agent, StudentWorkflow.greeter]

    @activity.defn(name="interaction.student_context")
    async def prepare(self, raw: str) -> str:
        """按固定执行输入建立本轮上下文。"""
        context = await self.service.context_builder.build(
            RunInput.model_validate_json(raw), self.fixed_question
        )
        return await student_material(self.service.conversation.attachments, context)

    async def greetings(self, stopped: asyncio.Event) -> None:
        """按空间受理已提交事实，不占用学生当前的对话位置。"""
        if self.service.requests.config:
            await greetings.run(
                self.service.engine, self.service.registry, greeting_config(), stopped
            )

    @activity.defn(name="interaction.prepare_greeting")
    async def prepare_greeting(self, raw: str) -> str:
        return await greetings.material(
            self.service.engine, self.service.registry, RunInput.model_validate_json(raw)
        )

    @activity.defn(name="interaction.save_greeting")
    async def save_greeting(self, raw: str, candidate_id: str) -> None:
        run = RunInput.model_validate_json(raw)
        wording = ""
        if candidate_id:
            value = await self.calls.candidate_content(run, UUID(candidate_id))
            wording = greetings.Greeting.model_validate(value).wording
        await greetings.save(self.service.engine, self.service.registry, run, wording)

    @activity.defn(name="interaction.prepare_memory")
    async def prepare_memory(self, raw: str) -> str:
        """提取可供摘要的活动材料，没有待处理内容时返回空串。"""
        material = await memory_steps.prepare(
            self.service.engine, self.service.registry, RunInput.model_validate_json(raw)
        )
        # 无待摘要材料时返回空串。
        return material.model_dump_json() if material else ""

    @activity.defn(name="interaction.save_memory")
    async def save_memory(self, raw: str, material: str, candidate_id: str) -> None:
        """从本次候选提取记忆摘要后交给活动记忆步骤保存。"""
        run = RunInput.model_validate_json(raw)
        value = await self.calls.candidate_content(run, UUID(candidate_id))
        candidate = ReplyCandidate.model_validate(value)
        if candidate.intent == "memory_summary":
            # 候选为记忆摘要时，落保存活动记忆。
            await memory_steps.save(
                self.service.conversation,
                self.service.registry,
                run,
                memory_steps.SummaryMaterial.model_validate_json(material),
                candidate.wording,
                UUID(candidate_id),
            )

    @activity.defn(name="interaction.detection_help")
    async def detection_help(self, raw: str, candidate_id: str) -> str:
        """按本次候选的帮助意图向检测轮查询处理结果。"""
        run = RunInput.model_validate_json(raw)
        saved = await self.calls.candidate_content(run, UUID(candidate_id))
        candidate = ReplyCandidate.model_validate(saved)
        if candidate.intent != "detection_help" or not await prepare_help(
            self.service.conversation, self.service.registry, run, candidate.help_quote
        ):
            # 非帮助意图，或帮助上下文准备失败。
            return ""
        context = await self.service.context_builder.build(
            run, self.fixed_question, post_close=True
        )
        return await student_material(self.service.conversation.attachments, context)

    @activity.defn(name="interaction.restore_detection")
    async def restore_detection(self, raw: str) -> str:
        """沿原工作已登记的供题批次继续处理，没有准备记录时交给正常聊天。"""
        plan = await self.detection.restore(RunInput.model_validate_json(raw))
        return plan.model_dump_json() if plan else ""

    @activity.defn(name="interaction.prepare_detection")
    async def prepare_detection(self, raw: str, candidate_id: str | None) -> str:
        """核对候选意图后准备检测计划，没有匹配计划时返回空串。"""
        run = RunInput.model_validate_json(raw)
        if candidate_id:
            candidate = await self.calls.candidate_content(run, UUID(candidate_id))
            choice = ReplyCandidate.model_validate(candidate)
            if choice.intent != "detection" or choice.detection_scope is None:
                # 候选不是检测意图，无需准备检测计划。
                return ""
            return (await self.detection.prepare(run, choice.detection_scope)).model_dump_json()
        return (await self.detection.prepare(run)).model_dump_json()

    @activity.defn(name="interaction.finish_detection_plan")
    async def finish_detection_plan(self, raw: str, prepared: str, available: list[str]) -> None:
        """按已就绪的供题触发项收尾检测计划。"""
        await self.detection.finish(
            RunInput.model_validate_json(raw),
            PlanWork.model_validate_json(prepared),
            {UUID(value) for value in available},
        )

    @activity.defn(name="interaction.student_question")
    async def prepare_question(self, raw: str, candidate_id: str) -> str:
        """依据已保存的候选检查出题请求，返回供题等待所需的信息。"""
        run = RunInput.model_validate_json(raw)
        saved = await self.calls.candidate_content(run, UUID(candidate_id))
        proposal = ReplyCandidate.model_validate(saved)
        if (
            proposal.question is None
            or proposal.teaching is None
            or proposal.intent != "explanation"
            or proposal.teaching.action != "reply"
        ):
            # 缺题目、教学定位不符或动作不是回复，不触发出题等待。
            return ""
        got = await request_question(
            self.service.conversation,
            self.service.registry,
            self.service.activity_config,
            run,
            proposal.question,
            proposal.intent,
            proposal.teaching.placement,
            self.waits,
            self.domain_for,
        )
        return got.model_dump_json() if got else ""

    async def _read_card(
        self, run: RunInput, work_scope: UUID, proposal: ReplyCandidate
    ) -> TeachingCard | None:
        request = proposal.question
        if request is None:
            # 候选未带题目请求，不构造教学卡片。
            return None
        trigger = question_trigger(run.execution_id)
        async with self.service.engine.connect() as db:
            got = await self.question(db, work_scope, trigger)
        if got is None:
            # 未取到匹配的供题。
            return None
        question, supplied, cause, notebook = got
        # 指定错题以供题时锁定的练习用途为准，不能被模型改成带答案的例题。
        purpose = "practice" if notebook else request.purpose
        if not notebook and not request.redo and question.task_ref != request.task:
            # 供题所属任务与请求不一致。
            return None
        # 在题目参考解法中匹配供题带出的解法引用。
        solution = next(
            (
                item.content
                for item in question.reference_solutions
                if any(str(item.reference_id) == key.id for key in supplied.reference_solution_refs)
            ),
            None,
        )
        identity = uuid5(run.execution_id, "teaching-task-use")
        return TeachingCard(
            part=QuestionPart(
                part_id="question",
                type="question",
                title=question.title,
                purpose=purpose,
                task_use_ref=Ref(owner="interaction", type="task_use", id=str(identity)),
                statement=question.statement,
                card=question.card,
                # 仅示范用途附带已解出的解法。
                worked_solution=(solution or question.answer_basis)
                if purpose == "example"
                else None,
            ),
            practice_request=supplied.practice_request,
            instance_ref=supplied.task_instance_ref,
            method_refs=supplied.matched_method_refs,
            assessment_conditions=assessment_conditions(
                question.task_ref,
                supplied,
                question.answer_basis.model_dump(mode="json") if question.answer_basis else None,
                question,
            ),
            supply_event_id=cause,
        )

    @activity.defn(name="interaction.student_finish")
    async def finish(
        self,
        raw: str,
        candidate_id: str | None,
        supply_ready: bool = False,
        post_close: bool = False,
    ) -> None:
        """读取当前执行及本次候选，已完成的同一尝试不再写入回复。"""
        run = RunInput.model_validate_json(raw)
        async with self.service.engine.connect() as connection:
            work = await store.load(connection, run.execution_id)
        if work.state == "completed" and work.active_attempt_id == run.attempt_id:
            # 执行已由本次尝试完成，重复收尾不覆盖结果。
            return
        if candidate_id is None:
            if run.implementation_ref.id != SUBMIT_ANSWER:
                raise ValueError("消息回复需要模型候选。")
            await self.service.finish_feedback(run, None, None)
            return
        saved = await self.calls.candidate_content(run, UUID(candidate_id))
        original = ReplyCandidate.model_validate(saved)
        if run.implementation_ref.id == SUBMIT_ANSWER:
            await self.service.finish_feedback(run, original, UUID(candidate_id))
            return
        if post_close:
            # 帮助关闭后的轮次先归并意图。
            original = post_round_reply(original)
        # 供题就绪时才读取教学卡片。
        card = await self._read_card(run, work.scope_id, original) if supply_ready else None
        await self.service.finish(run, original, UUID(candidate_id), card, post_close=post_close)
