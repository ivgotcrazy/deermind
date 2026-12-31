"""AI 调用服务接口；适配器不得穿透账本或附件实现。"""

from typing import Protocol
from uuid import UUID

from pydantic import JsonValue

from deermind.abstractions.ai.contracts import CallHandle, CallInput, PromptCallInput
from deermind.abstractions.ai.requests import ModelRequestFact
from deermind.abstractions.events import Ref


class AIRejected(ValueError):
    """只携带固定错误码，不向日志或Temporal错误复制模型材料和密钥。"""


class CallService(Protocol):
    """AI 调用账本端口：准备调用、剩余时限、预约/结算模型请求、候选落盘、失败与材料读写。"""

    async def prepare(self, incoming: CallInput | PromptCallInput) -> CallHandle:
        """按固定输入建立调用，恢复时返回同一调用已有的候选引用。"""
        ...

    async def credential_reference(self, connection_id: str) -> str:
        """取当前凭据的非秘密引用，避免在执行快照内固定已撤销的密钥。"""
        ...

    async def remaining(self, handle: CallHandle) -> float:
        """返回本次外调尚可使用的秒数，须给工作收尾留下预留时间。"""
        ...

    async def reserve(
        self,
        handle: CallHandle,
        ordinal: int,
        transport: int,
        request_ref: Ref,
        input_tokens: int,
        *,
        repair: bool,
    ) -> ModelRequestFact:
        """外发前在工作预算内预约模型请求，同一传输位置不能换用其他输入。"""
        ...

    async def settle(
        self,
        handle: CallHandle,
        request: ModelRequestFact,
        *,
        response_ref: Ref | None,
        actual_usage: tuple[int, int] | None,
        provider_id: str | None,
        error_code: str | None,
    ) -> None:
        """以服务方返回的用量结算预约，取不到实际用量时传 None。"""
        ...

    async def candidate(self, handle: CallHandle, content: dict[str, JsonValue]) -> UUID:
        """保存技术候选并返回其编号，业务结果由 Operation 另行确认。"""
        ...

    async def fail(self, handle: CallHandle, error_code: str) -> None:
        """按稳定错误码结束调用，错误信息中不能夹带模型原文。"""
        ...

    async def save_material(
        self,
        content: dict[str, JsonValue],
        *,
        actor: Ref,
        source: Ref,
        artifact_key: str,
        max_bytes: int,
    ) -> Ref:
        """在调用方给定的归属、工件键和字节上限下固定内容。"""
        ...

    async def read_material(
        self, reference: Ref, *, source: Ref, max_bytes: int
    ) -> dict[str, JsonValue]:
        """按来源复核材料归属，在给定字节上限内返回正文。"""
        ...
