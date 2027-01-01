"""旧入库待办的来源失效处理与结果查询。"""

from uuid import UUID, uuid4, uuid5

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncConnection

from deermind.abstractions.delivery import Acceptance, EventNotice
from deermind.abstractions.encoding import canonical_json
from deermind.abstractions.event_reading import EventPartRef
from deermind.abstractions.events import EventDraft, FactRecord, ProducerAccess, Ref
from deermind.abstractions.hashing import digest
from deermind.foundation.system.events.store import lock_scope_sequence
from deermind.foundation.system.public.errors import RequestError
from deermind.foundation.system.public.receipts import ReceiptQuery, ReceiptView
from deermind.spaces.domain import instance_facts as facts
from deermind.spaces.domain.analysis import DomainAnalysis
from deermind.spaces.domain.instances import (
    load_instance,
)
from deermind.spaces.domain.intake import ITEM, IntakeItem
from deermind.spaces.domain.public import (
    PROCESS_INTAKE,
    InstanceView,
    IntakeAction,
    IntakeActionReceipt,
    IntakeActionResult,
)


def _record(name: str, identity: str, body: dict[str, object]) -> FactRecord:
    return FactRecord.model_validate(
        {
            "record_id": identity,
            "record_type": name,
            "schema_version": 1,
            "content": {"storage": "inline", "value": body},
        }
    )


class IntakeProcessing:
    """保留旧入库收据、父题查询和已提交事件的来源失效处理。"""

    def __init__(self, analysis: DomainAnalysis) -> None:
        self.analysis = analysis
        self.intake = analysis.intake
        self.engine = analysis.engine

    async def invalidate_source(
        self,
        connection: AsyncConnection,
        notice: EventNotice,
    ) -> Acceptance:
        """在受影响领域逐一作废来自被删除教材的待办，保留来源事件。"""
        selected = {"source": f"{notice.scope_id}:%"}
        domains = (
            await connection.scalars(
                text(
                    "SELECT DISTINCT domain_id FROM domain.intake_item "
                    "WHERE state='pending' AND candidate_key LIKE :source ORDER BY domain_id"
                ),
                selected,
            )
        ).all()
        removed: list[Ref] = []
        for domain_id in domains:
            # 按领域加锁，逐个处理来源失效的待办。
            scope = ("domain", domain_id)
            await self.analysis.lock(connection, *scope)
            rows = (
                await connection.scalars(
                    text(
                        "SELECT to_jsonb(i)-'source_event_id' FROM domain.intake_item i "
                        "WHERE domain_id=:domain AND state='pending' "
                        "AND candidate_key LIKE :source "
                        "ORDER BY item_id"
                    ),
                    {**selected, "domain": domain_id},
                )
            ).all()
            drafts: list[EventDraft] = []
            for row in rows:
                item = IntakeItem.model_validate_json(canonical_json(row))
                item = item.model_copy(update={"revision": item.revision + 1, "state": "removed"})
                reference = item.reference()
                payload = facts.SourceInvalidated(
                    item_ref=reference,
                    import_id=notice.scope_id,
                    trigger_event_id=notice.event_id,
                    records=[_record(ITEM, reference.id, item.model_dump(mode="json"))],
                )
                drafts.append(
                    EventDraft(
                        uuid4(),
                        facts.INVALIDATED,
                        1,
                        *scope,
                        reference,
                        payload.model_dump(mode="json"),
                        None,
                        notice.event_id,
                    )
                )
                removed.append(reference)
            if drafts:
                # 本领域有待办被标记失效，才追加失效事件并投影。
                sequence = await lock_scope_sequence(connection, *scope)
                actor = Ref(owner="domain", type="service", id="material-invalidation")
                events = await self.intake.store.append(
                    connection,
                    ProducerAccess(
                        "domain", actor, frozenset({scope}), frozenset({notice.event_id})
                    ),
                    drafts,
                    commit_id=uuid4(),
                    correlation_id=notice.event_id,
                    expected_seq={scope: sequence},
                )
                for event in events:
                    await facts.project_items(connection, event)
        return Acceptance(
            disposition="accepted" if removed else "ignored",
            arrangement_refs=removed,
        )

    async def _result(
        self,
        domain: UUID,
        event: UUID,
    ) -> IntakeActionResult:
        raw = await self.intake.reader.read_facts(
            "domain",
            domain,
            event,
            expected_event_type=facts.PROCESSED,
            refs=[EventPartRef(event_id=event, record_id=None, path="/result")],
        )
        parts = raw["items"]
        assert isinstance(parts, list) and isinstance(parts[0], dict)
        return IntakeActionResult.model_validate_json(canonical_json(parts[0]["content"]))

    async def parent_instance(self, connection: AsyncConnection, item: IntakeItem) -> InstanceView:
        """从父待办的处理结果或已有实例引用解析父题版本。"""
        reference = item.parent_instance_ref
        if reference is None and item.parent_item_id is not None:
            pending = await self.intake.item(connection, item.domain_id, item.parent_item_id)
            if pending.state == "completed":
                # 父待办已完成，取其落库结果作为父题实例引用。
                reference = pending.result_ref
        if reference is None or reference.type != "task_instance":
            # 父题尚未关联到领域实例。
            raise RequestError(409, "parent_not_linked", "请先把父题关联到领域。")
        parent = await load_instance(connection, item.domain_id, UUID(reference.id))
        if parent.is_deleted:
            raise RequestError(409, "parent_not_linked", "父题已移除。")
        return parent

    async def read_parent(self, domain_id: UUID, item_id: UUID) -> InstanceView:
        """在本领域回读题内参考所依赖的父题实例。"""
        async with self.engine.connect() as connection:
            item = await self.intake.item(connection, domain_id, item_id)
            return await self.parent_instance(connection, item)

    async def process(
        self,
        domain_id: UUID,
        item_id: UUID,
        principal: UUID,
        command: IntakeAction,
    ) -> IntakeActionReceipt:
        """仅回读已处理的同一请求。"""
        identity = uuid5(domain_id, f"{PROCESS_INTAKE}:{principal}:{command.request_id}")
        normalized = {**command.model_dump(mode="json"), "item_id": str(item_id)}
        signature = digest(normalized)
        async with self.engine.connect() as connection:
            previous = (
                await connection.execute(
                    text(
                        "SELECT input_hash,result_ref FROM domain.command_receipt "
                        "WHERE receipt_id=:id"
                    ),
                    {"id": identity},
                )
            ).one_or_none()
            if previous:
                if previous.input_hash != signature:
                    # 同编号对应不同命令内容，幂等冲突。
                    raise RequestError(409, "request_conflict", "此编号已用于另一项处理。")
                return IntakeActionReceipt(
                    request_ref=identity,
                    result=await self._result(domain_id, UUID(previous.result_ref["id"])),
                )
        raise RequestError(409, "retired_operation", "旧资料入库已停用，请使用教材解析和课程题库。")

    async def receipt(
        self,
        principal: UUID,
        _session: UUID,
        query: ReceiptQuery,
    ) -> ReceiptView[IntakeActionResult]:
        """按领域、操作人和原请求找到待办处理的结果事实。"""
        domain = query.resource_id
        identity = uuid5(domain, f"{PROCESS_INTAKE}:{principal}:{query.request_id}")
        async with self.engine.connect() as connection:
            result = await connection.scalar(
                text(
                    "SELECT result_ref FROM domain.command_receipt "
                    "WHERE receipt_id=:id AND state='completed'"
                ),
                {"id": identity},
            )
        if result is None:
            # 无已完成回执，返回未找到视图。
            return ReceiptView[IntakeActionResult](receipt_state="not_found")
        return ReceiptView[IntakeActionResult](
            receipt_state="completed",
            receipt_ref=identity,
            result=await self._result(domain, UUID(result["id"])),
        )
