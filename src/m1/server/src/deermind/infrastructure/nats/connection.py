"""只绑定既有持久订阅；创建和调整消息资源由独立维护入口执行。"""

import asyncio
import json
import logging
import os
from collections.abc import AsyncGenerator, Sequence
from contextlib import asynccontextmanager
from typing import Literal

from deermind.abstractions.delivery import (
    DeliveryAdvisory,
    DeliveryUnavailable,
    EventNotice,
    IncomingMessage,
    SubscriptionSpec,
)
from deermind.abstractions.events import Ref
from pydantic import BaseModel, ConfigDict, Field, SecretStr

from nats.aio.client import Client
from nats.aio.msg import Msg
from nats.errors import TimeoutError as NatsTimeout
from nats.js.api import (
    AckPolicy,
    ConsumerConfig,
    DeliverPolicy,
    DiscardPolicy,
    RetentionPolicy,
    StorageType,
    StreamConfig,
)
from nats.js.client import JetStreamContext
from nats.js.errors import NotFoundError

LOGGER = logging.getLogger("runtime")


# 消息地址、部署名和凭据由环境分别提供，异常中隐藏输入。
class MessagingSettings(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid", hide_input_in_errors=True)
    address: str = Field(pattern=r"^nats://[^/@:]+:[0-9]+$")
    deployment: str = Field(pattern=r"^[a-z][a-z0-9-]{0,31}$")
    user: str = Field(min_length=1)
    password: SecretStr

    @classmethod
    def from_environment(cls) -> "MessagingSettings":
        """按固定字段读取本部署的 M1_NATS 配置。"""
        return cls.model_validate(
            {
                field: os.environ[f"M1_NATS_{field.upper()}"]
                for field in cls.model_fields
                # 仅读取已配置的环境变量，缺失字段由模型校验兜底。
                if f"M1_NATS_{field.upper()}" in os.environ
            }
        )

    @property
    def stream(self) -> str:
        """派生本部署业务通知的流名。"""
        return "DM_" + self.deployment.upper().replace("-", "_") + "_EVENTS"

    @property
    def failures(self) -> str:
        """派生本部署投递故障提示的流名。"""
        return "DM_" + self.deployment.upper().replace("-", "_") + "_DELIVERY_FAILURES"

    def subject(self, event_type: str) -> str:
        """将事件类型映射为本部署的消息主题。"""
        return f"dm.{self.deployment}.event.{event_type}"


@asynccontextmanager
async def connect(settings: MessagingSettings) -> AsyncGenerator["JetStream"]:
    """重连只恢复连接，不重做业务；关闭不删除消费者或消息。"""

    async def error(error: Exception) -> None:
        LOGGER.warning(
            "消息连接异常，已保存的交接安排仍保留",
            extra={
                "action": "message_connection",
                "outcome": "failed",
                "error_code": type(error).__name__,
            },
        )

    client = Client()
    try:
        async with asyncio.timeout(5):
            await client.connect(
                servers=[settings.address],
                user=settings.user,
                password=settings.password.get_secret_value(),
                connect_timeout=5,
                max_reconnect_attempts=-1,
                reconnect_time_wait=2,
                error_cb=error,
                pending_size=64 * 1024,
            )
        yield JetStream(client, settings)
    finally:
        await client.close()


class JetStream:
    """网络层只处理登记、投递和查询，不能决定谁应当订阅业务事件。"""

    def __init__(self, client: Client, settings: MessagingSettings) -> None:
        self.settings = settings
        self.js = JetStreamContext(client, timeout=5)

    def stream_config(self, *, failure: bool) -> StreamConfig:
        """分别构造普通事件流或监听本部署投递故障的提示流配置。"""
        # 失败流只订阅消费失败/终止的系统建议；业务流订阅全部事件主题。
        subjects = (
            [
                f"$JS.EVENT.ADVISORY.CONSUMER.{kind}.{self.settings.stream}.*"
                for kind in ("MAX_DELIVERIES", "MSG_TERMINATED")
            ]
            if failure
            else [self.settings.subject("*")]
        )
        return StreamConfig(
            name=self.settings.failures if failure else self.settings.stream,
            subjects=subjects,
            retention=RetentionPolicy.INTEREST,
            storage=StorageType.FILE,
            discard=DiscardPolicy.NEW,
            max_age=0,
            max_msg_size=64 * 1024,
            max_bytes=(32 if failure else 768) * 1024 * 1024,
            num_replicas=1,
            deny_delete=True,
            deny_purge=True,
        )

    def consumer_config(self, name: str, event_types: frozenset[str] | None) -> ConsumerConfig:
        """为业务订阅接收新事件，为故障订阅读取保留提示。"""
        return ConsumerConfig(
            durable_name=name,
            name=name,
            # 按事件类型筛选的订阅只收安装后新事件；失败收集器回放全部历史。
            deliver_policy=DeliverPolicy.NEW if event_types else DeliverPolicy.ALL,
            ack_policy=AckPolicy.EXPLICIT,
            ack_wait=30,
            # 筛选订阅投递上限 5 次，失败收集器不限投递次数。
            max_deliver=5 if event_types else -1,
            max_ack_pending=1,
            filter_subjects=sorted(self.settings.subject(item) for item in event_types)
            if event_types
            else None,
        )

    async def initialize(self, subscriptions: Sequence[SubscriptionSpec]) -> None:
        """仅维护凭据使用；已有资源只核对，不覆盖或删除不一致配置。"""
        # 先核对/创建失败流与业务流，再逐个登记持久消费者。
        for failure in (True, False):
            expected = self.stream_config(failure=failure)
            assert expected.name is not None
            try:
                await self.js.stream_info(expected.name)
            except NotFoundError:
                # 流不存在才创建；已存在的流只做配置核对。
                # SDK的**params未标注；仅传入其已声明的StreamConfig。
                await self.js.add_stream(expected)  # pyright: ignore[reportUnknownMemberType]
            await self.check_stream(failure=failure)
            if failure:
                # 失败流绑定固定的失败收集消费者。
                await self._create_consumer(
                    self.settings.failures, self.consumer_config("failure_collector", None)
                )
        for item in subscriptions:
            # 业务流按各订阅方登记持久消费者。
            await self._create_consumer(
                self.settings.stream, self.consumer_config(item.subscriber_id, item.event_types)
            )

    async def _create_consumer(self, stream: str, expected: ConsumerConfig) -> None:
        assert expected.durable_name is not None
        try:
            await self.js.consumer_info(stream, expected.durable_name)
        except NotFoundError:
            # 消费者不存在才创建，固定快照保证新订阅不回放旧事件。
            # 新订阅只收安装后的事件；固定快照使旧事件不会自动加入新订阅。
            # SDK的**params未标注；不使用动态参数扩展。
            await self.js.add_consumer(stream, expected)  # pyright: ignore[reportUnknownMemberType]
        await self._check_consumer(stream, expected)

    async def _check_consumer(self, stream: str, expected: ConsumerConfig) -> None:
        assert expected.durable_name is not None
        actual = (await self.js.consumer_info(stream, expected.durable_name)).config
        for field in ("ack_policy", "ack_wait", "max_deliver", "max_ack_pending"):
            if getattr(actual, field) != getattr(expected, field):
                # 既有消费者关键字段与期望不符，拒绝沿用。
                raise ValueError(f"Consumer configuration mismatch: {field}")
        filters = set(
            actual.filter_subjects or ([actual.filter_subject] if actual.filter_subject else [])
        )
        if filters != set(expected.filter_subjects or []):
            # 订阅主题过滤范围不一致，避免漏收或越权收到事件。
            raise ValueError("Consumer filter mismatch")

    async def check_stream(self, *, failure: bool) -> None:
        """只核对指定流的实际配置，差异交给维护入口处置。"""
        expected = self.stream_config(failure=failure)
        assert expected.name is not None
        actual = (await self.js.stream_info(expected.name)).config
        for field in (
            "retention",
            "storage",
            "discard",
            "max_age",
            "max_msg_size",
            "max_bytes",
            "deny_delete",
            "deny_purge",
        ):
            if getattr(actual, field) != getattr(expected, field):
                # 流保留策略、存储类型或限额与期望不符。
                raise ValueError(f"Stream configuration mismatch: {field}")
        if set(actual.subjects or []) != set(expected.subjects or []):
            # 流订阅主题集合不一致。
            raise ValueError("Stream subject mismatch")

    async def check_subscribers(self, subscriptions: Sequence[SubscriptionSpec]) -> None:
        """核对既有持久订阅及其配置，缺失时报告不可用。"""
        try:
            for item in subscriptions:
                await self._check_consumer(
                    self.settings.stream, self.consumer_config(item.subscriber_id, item.event_types)
                )
        except NotFoundError as error:
            # 已登记消费者缺失，投递链路不可用。
            raise DeliveryUnavailable("Registered consumer is absent") from error

    async def publish(self, notice: EventNotice) -> tuple[str, int]:
        """以投递编号去重，只发布通知字段并返回流名和序号。"""
        body = notice.model_dump_json(exclude={"handoff_id"}).encode("utf-8")
        if len(body) > 64 * 1024:
            # 事件通知体超出单消息上限，避免超大消息进入流。
            raise ValueError("Event notice exceeds 64KiB")
        receipt = await self.js.publish(
            self.settings.subject(notice.event_type),
            body,
            headers={"Nats-Msg-Id": str(notice.delivery_id)},
            timeout=5,
        )
        if receipt.stream != self.settings.stream:
            # 回执流与业务流不符，防止发布到错误持久化域。
            raise ValueError("Publish receipt belongs to a different stream")
        return receipt.stream, receipt.seq

    @asynccontextmanager
    async def receive(
        self, subscriber: str, *, failure: bool = False
    ) -> AsyncGenerator[IncomingMessage | None]:
        """绑定已存在的持久订阅，每次最多读一条，退出时释放本次绑定。"""
        consumer = await self.js.pull_subscribe_bind(
            stream=self.settings.failures if failure else self.settings.stream, durable=subscriber
        )
        try:
            try:
                messages = await consumer.fetch(batch=1, timeout=1)
            except (TimeoutError, NatsTimeout):
                # 短轮询窗口内无消息，返回 None 供上层继续等待。
                yield None
            else:
                yield NatsMessage(messages[0])
        finally:
            # 释放本地订阅，不删除服务端持久消费者。
            await consumer.unsubscribe()

    def matches(self, message: IncomingMessage, event_type: str) -> bool:
        """使用实际主题核对通知所声明的事件类型。"""
        return message.subject == self.settings.subject(event_type)

    def advisory(self, message: IncomingMessage) -> DeliveryAdvisory:
        """核验故障提示属于本部署的流，再提取原始订阅及消息序号。"""
        data = json.loads(message.data)
        stream, sequence, subscriber = (
            data.get("stream"),
            data.get("stream_seq"),
            data.get("consumer"),
        )
        if (
            stream != self.settings.stream
            or type(sequence) is not int
            or not isinstance(subscriber, str)
        ):
            # 建议流、序号或订阅方缺失/非法，无法识别为失败通知。
            raise ValueError("Unrecognized failure advisory")
        return DeliveryAdvisory(
            stream,
            sequence,
            subscriber,
            "delivery_exhausted" if ".MAX_DELIVERIES." in message.subject else "rejected",
            Ref(owner="runtime", type="nats_advisory", id=str(data.get("id", sequence))),
        )

    async def delivery_status(
        self, subscriber: str, sequence: int | None
    ) -> Literal["unknown", "consumer_missing", "transport_lost"]:
        """核对订阅与原消息是否存在，缺乏丢失依据时保留 unknown。"""
        try:
            await self.js.consumer_info(self.settings.stream, subscriber)
        except NotFoundError:
            # 持久消费者已不存在，判定订阅侧缺失。
            return "consumer_missing"
        try:
            await self.js.get_msg(self.settings.stream, seq=sequence)
        except NotFoundError:
            # 消费者在但消息已从流中移除，判定传输侧丢失。
            return "transport_lost"
        return "unknown"


class NatsMessage:
    """SDK消息确认的最小适配；不接触业务收据。"""

    def __init__(self, message: Msg) -> None:
        self.message = message

    @property
    def data(self) -> bytes:
        """提供原始消息字节，通知解码由承接方完成。"""
        return self.message.data

    @property
    def subject(self) -> str:
        """返回 Broker 实际投递的主题。"""
        return self.message.subject

    async def retry(self) -> None:
        """延迟重投，给承接失败的订阅留出恢复时间。"""
        await self.message.nak(delay=30)

    async def reject(self) -> None:
        """终止当前消息自动投递，由故障收集处理拒收。"""
        await self.message.term()

    async def acknowledge(self) -> None:
        """等待 Broker 确认消息回执，调用前应已提交承接事务。"""
        await self.message.ack_sync(timeout=5)
