"""通知、收据与技术传输合同；不包含订阅处理实现。"""

from collections.abc import Sequence
from contextlib import AbstractAsyncContextManager
from dataclasses import dataclass
from datetime import datetime
from typing import Annotated, Literal, Protocol
from uuid import UUID

from pydantic import Field, model_validator

from deermind.abstractions.events import FactModel, NonEmpty, Ref

Name = Annotated[str, Field(pattern=r"^[a-zA-Z][a-zA-Z0-9_-]{0,63}$")]


class DeliveryNotice(FactModel):
    """引用必须与库中事件及交接安排一致，不能把外部通知当作事实。"""

    delivery_id: UUID
    event_id: UUID
    event_type: Name
    schema_version: Annotated[int, Field(ge=1)]
    producer: NonEmpty
    scope_kind: NonEmpty
    scope_id: UUID


class EventNotice(DeliveryNotice):
    """内部安排另存handoff_id；传输副本只使用DeliveryNotice字段。"""

    handoff_id: UUID


class Acceptance(FactModel):
    """回调在同一事务内保存安排，返回其引用；不允许在回调内执行远程工作。"""

    disposition: Literal["accepted", "rejected", "ignored"]
    arrangement_refs: list[Ref]
    error: dict[str, str] | None = None

    @model_validator(mode="after")
    def check_result(self) -> "Acceptance":
        """要求已受理的回执指向保存的安排，拒收回执提供错误。"""
        if (self.disposition == "rejected") != (self.error is not None):
            raise ValueError("Only rejected receipts must contain an error")
        if self.disposition == "accepted" and not self.arrangement_refs:
            raise ValueError("Acceptance requires a saved arrangement")
        return self


class Handoff(FactModel):
    """一次事件交接安排：投递状态、租约归属、订阅快照与流位置。"""

    handoff_id: UUID
    kind: Literal["publish", "start", "signal", "cancel"]
    logical_key: NonEmpty
    source_ref: Ref
    payload: EventNotice
    state: Literal["pending", "leased", "delivered", "exhausted"]
    next_attempt_at: datetime
    lease_owner: str | None
    lease_until: datetime | None
    subscription_snapshot: dict[str, str]
    delivery_id: UUID
    stream_name: str | None
    stream_sequence: int | None
    authorization_ref: Ref | None
    last_failure_ref: Ref | None
    created_at: datetime


class HandoffAttempt(FactModel):
    """一次投递尝试的结果、错误与传输回执。"""

    handoff_id: UUID
    attempt_no: int
    started_at: datetime
    finished_at: datetime | None
    outcome: Literal["delivered", "failed", "unknown"]
    error: dict[str, str] | None
    transport_receipt: Ref | None


class SubscriptionReceipt(FactModel):
    """某订阅者对事件的接收回执：处置结论、已保存安排引用与错误。"""

    subscriber_id: str
    event_id: UUID
    handler_revision: str
    disposition: Literal["accepted", "rejected", "ignored"]
    arrangement_refs: list[Ref]
    error: dict[str, str] | None
    created_at: datetime


class DeliveryFailure(FactModel):
    """交接失败记录：失败类别、处置状态、依据引用与恢复引用。"""

    failure_id: UUID
    handoff_id: UUID
    event_id: UUID
    subscriber_id: str
    failure_kind: Literal[
        "delivery_exhausted", "consumer_missing", "transport_lost", "rejected", "unknown"
    ]
    state: Literal["needs_check", "confirmed", "resolved"]
    basis_refs: list[Ref]
    recovery_ref: Ref | None
    created_at: datetime
    updated_at: datetime


@dataclass(frozen=True)
class SubscriptionSpec:
    """订阅者登记：身份、处理器版本与订阅的事件类型、范围种类集合。"""

    subscriber_id: str
    revision: str
    event_types: frozenset[str]
    scope_kinds: frozenset[str]


class DeliveryUnavailable(LookupError):
    """已登记的技术订阅或消息不存在。"""


class IncomingMessage(Protocol):
    """传输层收到的入站消息端口：读取载荷与主题，决定重试、拒绝或确认。"""

    @property
    def data(self) -> bytes:
        """取得传输原始字节，承接前仍须核验正式事件。"""
        ...

    @property
    def subject(self) -> str:
        """取得消息实际投递主题，用于核对通知声明的事件类型。"""
        ...

    async def retry(self) -> None:
        """延后再投递尚未成功承接的消息。"""
        ...

    async def reject(self) -> None:
        """终止此消息的自动重投。"""
        ...

    async def acknowledge(self) -> None:
        """在承接事务提交后确认此条消息。"""
        ...


@dataclass(frozen=True)
class DeliveryAdvisory:
    """传输层给出的失败/耗尽提示定位：流、序号、订阅者、类别与依据引用。"""

    stream: str
    sequence: int
    subscriber: str
    kind: Literal["delivery_exhausted", "rejected"]
    reference: Ref


class MessageTransport(Protocol):
    """消息中间件端口：登记订阅、发布通知、接收消息、类型匹配与投递状态查询。"""

    async def check_subscribers(self, subscriptions: Sequence[SubscriptionSpec]) -> None:
        """核对已配置的持久订阅，缺失时向发布方报告。"""
        ...

    async def publish(self, notice: EventNotice) -> tuple[str, int]:
        """发布引用通知并返回流名和序号，供后续核对投递结果。"""
        ...

    def receive(
        self, subscriber: str, *, failure: bool = False
    ) -> AbstractAsyncContextManager[IncomingMessage | None]:
        """在上下文中接收一条通知或故障提示，本轮没有消息时返回 None。"""
        ...

    def matches(self, message: IncomingMessage, event_type: str) -> bool:
        """判断传输主题是否与声明的事件类型一致。"""
        ...

    def advisory(self, message: IncomingMessage) -> DeliveryAdvisory:
        """从失败提示定位原始流、序号及接收方。"""
        ...

    async def delivery_status(
        self, subscriber: str, sequence: int | None
    ) -> Literal["unknown", "consumer_missing", "transport_lost"]:
        """核对订阅和流中原消息是否存在，证据不足时返回 unknown。"""
        ...
