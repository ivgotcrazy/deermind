"""AI步骤的持久接线；候选保存独立于模型Activity，业务提交仍由调用方完成。"""

import asyncio
from collections.abc import Mapping, Sequence
from datetime import timedelta
from hashlib import sha256
from typing import Any
from uuid import UUID

from deermind.abstractions.ai.calls import AIRejected, CallService
from deermind.abstractions.ai.contracts import CallHandle, CallInput, PromptCallInput
from deermind.abstractions.encoding import canonical_json
from deermind.abstractions.hashing import digest
from pydantic import BaseModel, JsonValue, TypeAdapter
from pydantic_ai import Agent
from pydantic_ai.messages import BinaryContent, UserContent
from pydantic_ai.usage import UsageLimits
from temporalio import activity, workflow
from temporalio.common import RetryPolicy
from temporalio.exceptions import ApplicationError

CALL_INPUT = TypeAdapter(CallInput | PromptCallInput)


class Activities:
    """短步骤只操作持久状态，不把整个Agent循环塞进Activity。"""

    def __init__(self, calls: CallService, schemas: Mapping[str, type[BaseModel]]) -> None:
        self.calls = calls
        self.schemas = schemas

    @activity.defn(name="ai.prepare_call")
    async def prepare(self, body: str) -> str:
        """接受普通或固定提示词输入，校验绑定的候选 Schema 已登记。"""
        try:
            handle = await self.calls.prepare(CALL_INPUT.validate_json(body))
            if handle.binding.schema_ref.model_dump_json() not in self.schemas:
                # 绑定的模型/输出 schema 未在本环境登记，拒绝调用。
                raise AIRejected("configuration_unavailable")
            return handle.model_dump_json()
        except (ValueError, PermissionError):
            # 输入非法或无调用权限，转为不可重试的业务错误。
            raise ApplicationError(
                "AI call rejected", type="AIRequestRejected", non_retryable=True
            ) from None

    @activity.defn(name="ai.save_candidate")
    async def save(self, handle_json: str, output_json: str) -> str:
        """按句柄绑定的 Schema 校验输出，再保存本次技术候选。"""
        try:
            handle = CallHandle.model_validate_json(handle_json)
            schema = self.schemas[handle.binding.schema_ref.model_dump_json()]
            candidate = schema.model_validate_json(output_json, strict=True)
            return str(await self.calls.candidate(handle, candidate.model_dump(mode="json")))
        except (ValueError, PermissionError, KeyError):
            # 候选输出不符合 schema 或绑定缺失，同样不可重试。
            raise ApplicationError(
                "AI candidate rejected", type="AIRequestRejected", non_retryable=True
            ) from None

    @activity.defn(name="ai.fail_call")
    async def fail(self, handle_json: str, code: str) -> None:
        """以固定错误码向调用账本报告失败。"""
        await self.calls.fail(CallHandle.model_validate_json(handle_json), code)


def manifest(content: Sequence[UserContent] | None) -> list[dict[str, Any]]:
    """按发送位置记录正文、标签和图片。不能把缺图、未知清单当成无图。"""
    items: list[dict[str, Any]] = []
    for index, item in enumerate(content or ()):
        if isinstance(item, str):
            items.append(dict(index=index, text=digest(item)))
        elif isinstance(item, BinaryContent) and item.data:
            items.append(
                dict(index=index, mime=item.media_type, sha256=sha256(item.data).hexdigest())
            )
        else:
            raise ValueError("图片缺失或输入类型不支持")
    return items


def pin_content[T: CallInput | PromptCallInput](
    request: T, content: Sequence[UserContent] | None
) -> T:
    """固定实际外发的有序文本、图片摘要及类型，先于候选命中。"""
    if content is None:
        if request.media:
            raise AIRejected("missing_media")
        return request
    if not content or content[0] != request.prompt:
        raise AIRejected("input_conflict")
    actual = digest(manifest(content))
    if request.media and request.media != actual:
        raise AIRejected("input_conflict")
    return request.model_copy(update={"media": actual})


async def run_model(
    agent: Agent[CallHandle, BaseModel],
    handle: CallHandle,
    user_content: Sequence[UserContent] | None = None,
) -> BaseModel:
    """在持久化边界内外共用同一请求、预算及首次解析，保留字段存在性。"""
    if pin_content(handle.input, user_content) != handle.input:
        raise AIRejected("input_conflict")
    result = await agent.run(
        handle.input.prompt if user_content is None else user_content,
        deps=handle,
        usage_limits=UsageLimits(
            request_limit=handle.budget.max_model_requests,
            output_tokens_limit=handle.budget.max_total_tokens,
        ),
    )
    return result.output


async def execute_ai_task(
    agent: Agent[CallHandle, BaseModel],
    incoming: CallInput | PromptCallInput,
    *,
    user_content: Sequence[UserContent] | None = None,
    prior_schemas: Mapping[str, Agent[CallHandle, BaseModel]] | None = None,
) -> UUID:
    """供Operation Workflow调用；复用已存候选，不重问模型，也不直接保存业务结果。"""
    if not workflow.in_workflow():
        # 持久化 AI 步骤必须运行在 Workflow 内，保证候选与失败可回放。
        raise ValueError("Durable AI execution requires a Workflow")
    try:
        incoming = pin_content(incoming, user_content)
    except (ValueError, AIRejected):
        raise ApplicationError("invalid_media", non_retryable=True) from None
    handle_json = await workflow.execute_activity(
        "ai.prepare_call",
        incoming.model_dump_json(),
        result_type=str,
        start_to_close_timeout=timedelta(seconds=30),
        retry_policy=RetryPolicy(maximum_attempts=2),
    )
    handle = CallHandle.model_validate_json(handle_json)
    if handle.candidate_ref is not None:
        # 已有可复用候选，直接返回，不重问模型。
        return handle.candidate_ref
    # 在途执行仍使用受理时固定的输出工具及其 Temporal Activity 名称。
    if prior_schemas:
        agent = prior_schemas.get(handle.binding.schema_ref.model_dump_json(), agent)
    seconds = (
        incoming.run.deadline_at - workflow.now()
    ).total_seconds() - handle.budget.finalize_reserve_seconds
    try:
        if seconds <= 0:
            # 扣除收尾预留后已无可用时间预算，拒绝发起模型请求。
            raise AIRejected("budget_exhausted")
        async with asyncio.timeout(seconds):
            output = await run_model(agent, handle, user_content)
            body = TypeAdapter(dict[str, JsonValue]).validate_python(output.model_dump(mode="json"))
            identity = await workflow.execute_activity(
                "ai.save_candidate",
                args=[handle_json, canonical_json(body)],
                result_type=str,
                start_to_close_timeout=timedelta(seconds=30),
                retry_policy=RetryPolicy(maximum_attempts=2),
            )
            return UUID(identity)
    except (Exception, asyncio.CancelledError) as error:
        # 只保存固定分类，不把供应商错误、用户正文或认证信息写进失败历史。
        await asyncio.shield(
            workflow.execute_activity(
                "ai.fail_call",
                args=[handle_json, "ai_step_failed_" + type(error).__name__],
                start_to_close_timeout=timedelta(seconds=handle.budget.finalize_reserve_seconds),
                schedule_to_close_timeout=timedelta(seconds=handle.budget.finalize_reserve_seconds),
                retry_policy=RetryPolicy(maximum_attempts=1),
            )
        )
        raise ApplicationError(
            "AI step did not complete",
            type="AIExecutionFailed/" + type(error).__name__,
            non_retryable=True,
        ) from None
