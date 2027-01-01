"""复用正式 Agent 与供应商适配器，仅以进程内记录代替工作流的账本和附件。"""

from collections.abc import Callable, Sequence
from datetime import UTC, datetime, timedelta
from typing import Any, cast
from uuid import uuid4

import httpx2
from deermind.abstractions.ai.calls import AIRejected, CallService
from deermind.abstractions.ai.contracts import (
    FLASH_REQUEST_SECONDS,
    Budget,
    CallHandle,
    CallInput,
    ModelProfile,
    PurposeBinding,
)
from deermind.abstractions.ai.requests import ModelRequestFact
from deermind.abstractions.ai.tools import ToolDescription, ToolService
from deermind.abstractions.events import Ref
from deermind.abstractions.executions import RunInput
from deermind.bootstrap.material_operation import material_config
from deermind.bootstrap.model_config import FLASH_MODELS, model_credential
from deermind.infrastructure.ai.agent import Purpose, build_agent
from deermind.infrastructure.ai.execution import run_model
from deermind.infrastructure.ai.models import provider_model
from pydantic_ai.messages import UserContent
from pydantic_ai.models import Model


def lab_profile(profile: ModelProfile, thinking: str | None) -> ModelProfile:
    """只调整实验副本，沿用正式模型、凭据、地址与预算。"""
    if thinking is None or thinking == profile.thinking:
        return profile
    if (
        profile.connection_ref.id != "deepseek"
        or profile.model not in FLASH_MODELS
        or thinking not in {"disabled", "high"}
    ):
        raise ValueError("仅允许 DeepSeek Flash 选择 disabled 或 high 思考档")
    return profile.model_copy(update={"thinking": thinking})


def material_settings(
    purpose: Purpose, thinking: str | None = None
) -> tuple[PurposeBinding, Budget]:
    config = material_config()
    if config is None:
        raise ValueError("需要启用教材模型配置")
    binding = config.purpose_bindings.get(purpose.name)
    if binding is None:
        raise ValueError("该用途已退出或未登记，不能创建新实验。")
    binding = binding.model_copy(
        update={
            "prompt_ref": purpose.prompt_ref,
            "schema_ref": purpose.schema_ref,
            "profile": lab_profile(binding.profile, thinking),
        }
    )
    budget = config.budget
    if binding.max_output_tokens:
        budget = budget.model_copy(update={"max_output_tokens": binding.max_output_tokens})
    return binding, budget


def handle_for(
    purpose: Purpose,
    instructions: str,
    prompt: str,
    local: tuple[PurposeBinding, Budget] | None = None,
) -> CallHandle:
    binding, budget = local or material_settings(purpose)
    run = RunInput(
        execution_id=uuid4(),
        attempt_id=uuid4(),
        input_ref=purpose.prompt_ref,
        implementation_ref=purpose.contract_ref,
        ai_config_ref=None,
        deadline_at=datetime.now(UTC) + timedelta(seconds=2 * FLASH_REQUEST_SECONDS + 40),
    )
    return CallHandle(
        input=CallInput(
            run=run,
            step_key="explore" if purpose.name == "lab_explore" else "anchor",
            call_key="lab",
            purpose=purpose.name,
            prompt=prompt,
            instructions=instructions,
            material_refs=[],
            tool_grants=[],
        ),
        call_id=uuid4(),
        attempt_id=run.attempt_id,
        binding=binding,
        budget=budget,
        candidate_ref=None,
    )


class Trace:
    """没有业务工具和历史缓存。预览在 HTTP 发送前停止，保留 SDK 最终请求体。"""

    def __init__(
        self, preview: bool, before_send: Callable[[dict[str, Any]], None] | None = None
    ) -> None:
        self.preview = preview
        self.before_send = before_send
        self.attempts: list[dict[str, Any]] = []

    def descriptions(self) -> tuple[ToolDescription, ...]:
        return ()

    async def remaining(self, handle: CallHandle) -> float:
        left = (
            handle.input.run.deadline_at - datetime.now(UTC)
        ).total_seconds() - handle.budget.finalize_reserve_seconds
        if left <= 0:
            raise AIRejected("time_exhausted")
        return left

    async def save_material(
        self, content: dict[str, Any], *, max_bytes: int, **kwargs: object
    ) -> Ref:
        from deermind.abstractions.encoding import canonical_json

        if len(canonical_json(content).encode()) > max_bytes:
            raise AIRejected("material_too_large")
        if "parameters" in content:
            self.attempts.append({"prepared": content})
        else:
            self.attempts[-1]["response"] = content
        return Ref(owner="lab", type="material", id=str(uuid4()))

    async def reserve(
        self, h: CallHandle, ordinal: int, transport: int, ref: Ref, estimate: int, *, repair: bool
    ) -> ModelRequestFact:
        spent = sum(
            sum(a["usage"])
            if self.preview and a.get("usage")
            else a.get("estimate", 0) + h.output_limit
            for a in self.attempts[:-1]
        )
        if (
            len(self.attempts) > h.budget.max_model_requests
            or (not self.preview and len(self.attempts) > 1 + h.budget.max_repairs)
            or (
                repair and sum(bool(a.get("repair")) for a in self.attempts) >= h.budget.max_repairs
            )
            or estimate > h.budget.max_input_tokens
            or spent + h.output_limit + estimate > h.budget.max_total_tokens
        ):
            raise AIRejected("budget_exhausted")
        self.attempts[-1].update(estimate=estimate, repair=repair, reserved_output=h.output_limit)
        return ModelRequestFact(
            call_id=h.call_id,
            attempt_id=h.attempt_id,
            request_ordinal=ordinal,
            transport_attempt=transport,
            model=h.binding.profile.model,
            request_ref=ref,
            reserved_input_tokens=estimate,
            reserved_output_tokens=h.output_limit,
            actual_input_tokens=None,
            actual_output_tokens=None,
            usage_state="reserved",
            provider_request_id=None,
            outcome="pending",
            started_at=datetime.now(UTC),
            finished_at=None,
            response_ref=None,
        )

    async def settle(
        self,
        h: CallHandle,
        request: ModelRequestFact,
        *,
        actual_usage: tuple[int, int] | None,
        error_code: str | None,
        **kwargs: object,
    ) -> None:
        self.attempts[-1].update(usage=actual_usage, error=error_code if not self.preview else None)

    async def capture(self, request: httpx2.Request) -> None:
        import json

        body = json.loads(await request.aread())
        self.attempts[-1]["request"] = body
        if self.preview:
            raise AIRejected("preview_only")
        if body.get("model") not in FLASH_MODELS:
            raise AIRejected("configuration_unavailable")
        if self.before_send:
            self.before_send(body)
            self.attempts[-1]["sent"] = True

    def model(self, profile: ModelProfile, key: str) -> Model[Any]:
        model = provider_model(profile, key)
        # 只取请求体，不读取 URL 参数、认证头和客户端配置。
        client = cast(Any, model).client
        client._client.event_hooks["request"].append(self.capture)
        return model

    async def execute(
        self, purpose: Purpose, handle: CallHandle, content: Sequence[UserContent] | None = None
    ) -> dict[str, Any] | None:
        # 仅实现 ControlledModel 在无工具、无缓存时访问的端口。未提供的操作一律无法执行。
        profile = handle.binding.profile
        if not self.preview and (
            profile.connection_ref.id != "deepseek"
            or profile.model not in FLASH_MODELS
            or profile.thinking not in {"disabled", "high"}
        ):
            raise AIRejected("configuration_unavailable")
        agent = build_agent(
            purpose,
            cast(CallService, self),
            cast(ToolService, self),
            (lambda _: "preview") if self.preview else model_credential,
            factory=self.model,
            request_timeout=FLASH_REQUEST_SECONDS,
        )
        try:
            output = await run_model(agent, handle, content)
        except Exception:
            if self.preview and self.attempts and "request" in self.attempts[-1]:
                return None
            raise
        return output.model_dump(mode="json")
