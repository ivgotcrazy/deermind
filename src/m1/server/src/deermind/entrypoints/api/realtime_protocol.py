"""WebSocket 传输信封。业务动作仍由各自的处理方校验。"""

import json
from typing import Annotated, Literal

from deermind.abstractions.events import Ref
from deermind.foundation.system.public.errors import ErrorDetail
from pydantic import BaseModel, ConfigDict, Field, JsonValue, SecretStr, TypeAdapter

SUBPROTOCOL = "deermind.v1"
MESSAGE_BYTES = 64 * 1024
Id = Annotated[str, Field(min_length=1)]

ACTION_RESOURCES = {
    "learning.input": "learning_space",
    "learning.answer": "learning_space",
    "learning.activity_action": "learning_space",
    "learning.proactive_response": "learning_space",
    "learning.presentation": "learning_space",
    "material.input": "material_import",
}
RESOURCE_VIEWS = {
    "learning_space": frozenset({"conversation", "activity_tree", "goal", "events"}),
    "material_import": frozenset({"messages", "contents", "candidates", "intake"}),
}


# 收发共用的严格信封，拒绝未知字段并隐藏不合法的输入正文。
class Frame(BaseModel):
    model_config = ConfigDict(extra="forbid", hide_input_in_errors=True, strict=True, frozen=True)


# 标识动作或视图所属资源，授权由接收端按 kind 和 id 执行。
class Resource(Frame):
    kind: Id
    id: Id


# 首帧将 WebSocket 连接绑定到已登录的会话及 CSRF。
class Hello(Frame):
    type: Literal["hello"] = "hello"
    session_id: Id
    csrf_token: SecretStr


# 服务端完成握手后返回连接编号和服务器时间。
class Ready(Frame):
    type: Literal["ready"] = "ready"
    connection_id: Id
    server_time: str


# 帧编号用于传输，业务请求编号供重试查询使用。
class Command(Frame):
    type: Literal["command"] = "command"
    frame_id: Id
    request_id: Id
    action: Id
    resource: Resource
    payload: dict[str, JsonValue]

    def business_size(self) -> int:
        """按请求编号统一帧标识，计算紧凑 UTF-8 信封的业务限额。"""
        normal = self.model_dump()
        # 同一请求改用 HTTP 或重发新帧时，传输编号长度不应改变业务限额。
        normal["frame_id"] = self.request_id
        # 禁止将 NaN、Infinity 或无法表示的数字悄悄改写为 null。
        data = json.dumps(normal, ensure_ascii=False, allow_nan=False, separators=(",", ":"))
        return len(data.encode("utf-8"))


# 业务所有者返回受理或完成状态及正式收据引用。
class CommandResult(Frame):
    state: Literal["accepted", "completed"]
    owner_receipt_ref: Id
    execution_ref: Id | None = None
    result_refs: list[Ref] = Field(default_factory=lambda: list[Ref]())


# 把业务受理结果关联回原始帧和请求。
class Receipt(CommandResult):
    type: Literal["receipt"] = "receipt"
    frame_id: Id
    request_id: Id


# 区分明确未受理与结果未知，便于客户端决定是否补查。
class Error(Frame):
    type: Literal["error"] = "error"
    frame_id: str | None = None
    request_id: str | None = None
    error: ErrorDetail
    acceptance: Literal["not_accepted", "unknown"] = "not_accepted"


# 用观察编号将资源和至少一个视图绑定到连接。
class WatchFields(Frame):
    frame_id: Id
    watch_id: Id
    resource: Resource
    views: list[Id] = Field(min_length=1)


# 申请接收指定资源及视图的变更提示。
class Watch(WatchFields):
    type: Literal["watch"] = "watch"


# 回传已接受的资源和视图订阅。
class WatchReady(WatchFields):
    type: Literal["watch_ready"] = "watch_ready"


# 按连接内的观察编号取消订阅。
class Unwatch(Frame):
    type: Literal["unwatch"] = "unwatch"
    frame_id: Id
    watch_id: Id


# 向请求帧确认对应观察编号已停止订阅。
class UnwatchReady(Frame):
    type: Literal["unwatch_ready"] = "unwatch_ready"
    frame_id: Id
    watch_id: Id


# 通知客户端按资源与视图重新读取，消息中只给变更线索。
class Changed(Frame):
    type: Literal["changed"] = "changed"
    watch_id: Id
    resource: Resource
    views: list[Id]
    request_id: Id | None = None


# 用帧编号关联连接保活请求与响应。
class Heartbeat(Frame):
    type: Literal["ping", "pong"]
    frame_id: Id


# 提示客户端重读指定订阅，观察编号为空时适用于连接范围。
class ResyncRequired(Frame):
    type: Literal["resync_required"] = "resync_required"
    watch_id: Id | None
    reason: str


type Incoming = Annotated[
    Hello | Command | Watch | Unwatch | Heartbeat,
    Field(discriminator="type"),
]
INCOMING = TypeAdapter[Incoming](Incoming)
