"""固定受理绑定对照。仅支持已接入业务步骤，不能传入自选指令或凭据。"""

import json
from collections.abc import Sequence
from copy import deepcopy
from functools import cache
from typing import Any, cast
from unittest.mock import Mock
from uuid import UUID

import httpx2
from deermind.abstractions.ai.calls import CallService
from deermind.abstractions.ai.contracts import (
    FLASH_REQUEST_SECONDS,
    CallHandle,
    ExecutionConfig,
    ModelProfile,
    PromptCallInput,
)
from deermind.abstractions.ai.tools import ToolDescription, ToolResult, ToolService
from deermind.abstractions.hashing import digest
from deermind.bootstrap import book_operation as book
from deermind.bootstrap import notebook_proof as proof
from deermind.bootstrap import recognition
from deermind.bootstrap import student_operation as student
from deermind.bootstrap import supply_operation as supply
from deermind.bootstrap.prompts import configure_prompts
from deermind.bootstrap.student_tools import configure_student_tools
from deermind.infrastructure.ai.agent import Purpose, build_agent
from deermind.infrastructure.ai.execution import manifest, run_model
from deermind.infrastructure.ai.models import provider_model
from deermind.product.materials.anchors import Step
from deermind.spaces.interaction.learning_materials import (
    TOOL_REFS,
    ReadKind,
    selected_reference,
)
from pydantic import BaseModel, JsonValue
from pydantic_ai.messages import UserContent
from pydantic_ai.models import Model

from .transport import Trace

# 独立于待测请求，业务步骤取自 next_step 或学生工作流。未接入的分支不能算对照。
_PAGES = (
    book.SOURCE_INVENTORY,
    book.OUTLINE,
    book.PAGE_REVIEW,
    book.PAGE_PROOF,
    book.SOURCE_CROPS,
    *book.EXTRACTION_PURPOSES,
)
_REGISTERED = (
    *_PAGES,
    book.READ_QUESTION,
    book.CHECK_QUESTION,
    *book.ANCHORS,
    recognition.PURPOSE,
    proof.SOLVE,
    proof.REVIEW,
    supply.GENERATE,
    supply.SOLVE,
    supply.CHECK,
    book.SOURCE_COMPARE,
    book.LEGACY_SOURCE_COMPARE,
    student.GREETING,
    student.PURPOSE,
)
_STEPS = {
    **{(p.name, "parse"): ["instructions"] for p in _PAGES},
    **{(p.name, p.name): ["instructions"] for p in (book.READ_QUESTION, book.CHECK_QUESTION)},
    (proof.SOLVE.name, proof.SOLVE.name): ["instructions"],
    (proof.REVIEW.name, proof.REVIEW.name): ["instructions"],
    ("growth_greeting", "greeting"): ["instructions"],
    ("student_conversation", "activity_summary"): ["summary"],
    ("student_conversation", "post_detection_help"): ["instructions", "after_round"],
    ("book_source_compare", "parse"): ["instructions"],
}


# 每进程预检一次登记表，每次仍从固定版本读取原文件。
library = cache(configure_prompts)


def prepare(
    config: ExecutionConfig, request: PromptCallInput, step: Step | None = None
) -> tuple[Purpose, CallHandle]:
    binding = config.binding(request.purpose, request.step_key)
    if binding is None:
        raise ValueError("未绑定用途")
    purpose = next(
        (
            p
            for p in _REGISTERED
            if p.name == request.purpose
            and (p.contract_ref, p.prompt_ref, p.schema_ref)
            == (binding.contract_ref, binding.prompt_ref, binding.schema_ref)
        ),
        None,
    )
    if purpose is None:
        raise ValueError("无法还原受理时的输出合同")
    parts = _STEPS.get((purpose.name, request.step_key))
    if purpose == recognition.PURPOSE and request.step_key == "recognize":
        parts = recognition.recognition_parts(request.prompt)
    if purpose in (proof.SOLVE, proof.REVIEW):
        data = json.loads(request.prompt)
        if ("proposed" in data) != (purpose == proof.REVIEW):
            raise ValueError("求解与核验材料混用")
    if purpose == student.PURPOSE and request.step_key == "reply":
        parts = student.reply_parts(request.prompt, False)
    if purpose in (supply.GENERATE, supply.SOLVE, supply.CHECK):
        parts = supply.supply_parts(request.purpose, request.step_key, request.prompt)
    if step is not None:
        if (request.step_key, request.purpose, request.prompt) != (
            "anchor",
            step.purpose,
            step.prompt,
        ):
            raise ValueError("业务步骤不匹配")
        if (
            step.purpose in ("anchor_generate", "anchor_review")
            and json.loads(step.prompt).get("role") != step.role
        ):
            raise ValueError("建题角色不匹配")
        parts = book.anchor_parts(step.purpose, step.role, binding.prompt_ref.version)
    if request.prompt_parts != parts:
        raise ValueError("业务选片不匹配")
    if any(r not in binding.tool_refs for r in request.tool_grants) or (
        request.tool_grants and request.step_key not in {"reply", "post_detection_help"}
    ):
        raise ValueError("工具授权越界")
    instructions = library().read(binding.prompt_ref, request.prompt_parts)
    if "<!-- shared:" in instructions:
        raise ValueError("存在未展开的公共片段")
    return purpose, CallHandle(
        input=request.assemble(instructions),
        binding=binding,
        budget=config.budget,
        attempt_id=request.run.attempt_id,
        call_id=UUID(int=1),
        candidate_ref=None,
    )


class Offline(Trace):
    """使用真实 SDK 的序列化和反序列化，HTTP 传输只允许进程内替身。"""

    def __init__(
        self,
        replies: Sequence[str | tuple[str, str]],
        *,
        reads: Sequence[tuple[str, dict[str, JsonValue], ToolResult]] = (),
    ) -> None:
        super().__init__(preview=True)
        self.replies = iter(replies)
        self.reads = iter(reads)
        self.tool_count = 0

    async def invoke(
        self,
        handle: CallHandle,
        name: str,
        parameters: dict[str, JsonValue],
        turn: int,
        ordinal: int,
    ) -> ToolResult:
        """只读冻结的工具回执。参数、顺序、授权对象错误时停止，禁止查库补齐。"""
        expected = next(self.reads, None)
        number = parameters.get("number")
        kind: ReadKind | None = None
        for key, tool in TOOL_REFS.items():
            if tool.id == name:
                kind = key
                break
        if (
            not expected
            or expected[0] != name
            or digest(expected[1]) != digest(parameters)
            or turn != 1
            or ordinal != self.tool_count + 1
            or ordinal > min(2, handle.budget.max_tool_attempts)
            or kind is None
            or TOOL_REFS[kind] not in handle.input.tool_grants
            or TOOL_REFS[kind] not in handle.binding.tool_refs
            or type(number) is not int
        ):
            raise ValueError("工具请求与冻结授权不符")
        ref = selected_reference(handle, kind, number)
        result = expected[2]
        if not ref or result.source_refs != [ref] or result.status != "ok":
            raise ValueError("工具回执与授权对象不符")
        self.tool_count += 1
        return result

    def descriptions(self) -> tuple[ToolDescription, ...]:
        # 只取得正式登记的描述。不会给 Agent 注入数据库和实际工具执行器。
        return configure_student_tools(Mock(), None, Mock()).descriptions()

    async def credential_reference(self, _connection: str) -> str:
        return "offline"

    def model(self, profile: ModelProfile, key: str) -> Model[Any]:
        if profile.adapter != "openai_chat":
            raise ValueError("本轮离线回放仅支持 Chat 协议")
        return provider_model(profile, key, transport=httpx2.MockTransport(self.respond))

    async def respond(self, request: httpx2.Request) -> httpx2.Response:
        body = json.loads(await request.aread())
        self.attempts[-1]["request"] = body
        raw = next(self.replies, None)
        if raw is None:
            raise ValueError("离线回执已用尽")
        name, arguments = ("submit_candidate", raw) if isinstance(raw, str) else raw
        tool = {
            "id": f"fixture-{len(self.attempts)}",
            "type": "function",
            "function": {"name": name, "arguments": arguments},
        }
        return httpx2.Response(
            200,
            json={
                "id": "offline",
                "model": body["model"],
                "created": 1,
                "object": "chat.completion",
                "usage": {"prompt_tokens": 1, "completion_tokens": 1, "total_tokens": 2},
                "choices": [
                    {
                        "index": 0,
                        "finish_reason": "tool_calls",
                        "message": {"role": "assistant", "content": None, "tool_calls": [tool]},
                    }
                ],
            },
        )

    async def replay(
        self, purpose: Purpose, handle: CallHandle, content: Sequence[UserContent] | None = None
    ) -> BaseModel:
        if self.attempts or handle.candidate_ref is not None:
            raise ValueError("调用已处理")
        if content is not None and (not content or content[0] != handle.input.prompt):
            raise ValueError("多模态正文与固定输入不符")
        manifest(content)
        agent = build_agent(
            purpose,
            cast(CallService, self),
            cast(ToolService, self),
            lambda _: "offline",
            factory=self.model,
            local_context=True,
            first_batch_limit=2 if purpose == student.PURPOSE else None,
            allow_repeated_closers=purpose in (book.SOURCE_COMPARE, book.LEGACY_SOURCE_COMPARE),
            request_timeout=FLASH_REQUEST_SECONDS if purpose in book.ANCHORS else 90,
        )
        output = await run_model(agent, handle, content)
        if next(self.reads, None) is not None:
            raise ValueError("冻结的工具回执未被消费")
        return output

    def snapshot(
        self, handle: CallHandle, content: Sequence[UserContent] | None = None
    ) -> dict[str, Any]:
        """只输出摘要，不导出学生正文、图片、地址、标头或模型回执。"""
        frozen = handle.input.model_dump(mode="json", exclude={"run"})
        result: dict[str, Any] = {
            "input": {k: digest(v) for k, v in frozen.items()},
            "binding": digest(handle.binding.model_dump(mode="json")),
            "budget": digest(handle.budget.model_dump(mode="json")),
            "media": manifest(content),
        }
        for n, attempt in enumerate(self.attempts, 1):
            prepared = deepcopy(attempt["prepared"])
            for message in prepared["messages"]:
                message.pop("timestamp", None)
                message.pop("run_id", None)
                message.pop("conversation_id", None)
                for part in message["parts"]:
                    part.pop("timestamp", None)
            for layer, values in (("agent", prepared), ("sdk", attempt["request"])):
                result[f"{layer}.{n}"] = {k: digest(v) for k, v in values.items()}
        return result


def differences(left: dict[str, Any], right: dict[str, Any]) -> list[str]:
    result: list[str] = []
    for layer in sorted(left.keys() | right.keys()):
        a, b = left.get(layer), right.get(layer)
        if isinstance(a, dict) and isinstance(b, dict):
            old, new = cast(dict[str, str], a), cast(dict[str, str], b)
            result.extend(
                f"{layer}.{k}" for k in sorted(old.keys() | new.keys()) if old.get(k) != new.get(k)
            )
        elif a != b:
            result.append(layer)
    return result
