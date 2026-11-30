"""工具描述与调用合同；权限和收据由底座执行。"""

from dataclasses import dataclass
from typing import Literal, Protocol

from pydantic import BaseModel, JsonValue

from deermind.abstractions.ai.contracts import CallHandle
from deermind.abstractions.events import FactModel, Ref


class ToolResult(FactModel):
    """工具调用结果：状态、数据、来源引用与所有者收据引用。"""

    status: Literal["ok", "not_found", "invalid_arguments", "source_changed"]
    data: dict[str, JsonValue]
    source_refs: list[Ref]
    owner_receipt_ref: Ref | None


@dataclass(frozen=True)
class ToolDescription:
    """下发给 SDK 的工具公开描述；校验与执行函数不随描述暴露。"""

    reference: Ref
    name: str
    description: str
    parameters: type[BaseModel]


class ToolService(Protocol):
    """工具服务端口：提供公开描述，并按调用身份受控执行工具。"""

    def descriptions(self) -> tuple[ToolDescription, ...]:
        """返回可登记给 SDK 的工具描述，本次调用仍需逐项核对授权。"""
        ...

    async def invoke(
        self,
        handle: CallHandle,
        name: str,
        parameters: dict[str, JsonValue],
        turn: int,
        ordinal: int,
    ) -> ToolResult:
        """使用响应轮次和工具位置定位动作，按该调用权限核验参数并留痕。"""
        ...
