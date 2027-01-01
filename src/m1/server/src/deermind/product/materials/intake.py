"""旧教材入库提交只读查询及在途回执处理。"""

from uuid import UUID, uuid4

from deermind.abstractions.delivery import Acceptance, EventNotice
from deermind.abstractions.encoding import canonical_json
from deermind.abstractions.event_reading import EventPartRef
from deermind.abstractions.events import EventDraft, EventPayload, ProducerAccess, Ref
from deermind.abstractions.material_intake import (
    IntakeDecided,
)
from deermind.foundation.system.delivery.outbox import delivery_state
from deermind.foundation.system.events.store import lock_scope_sequence
from deermind.foundation.system.public.errors import Issue, RequestError
from deermind.foundation.system.public.receipts import ReceiptQuery, ReceiptView
from deermind.product.materials import intake_facts as facts
from deermind.product.materials.facts import record
from deermind.product.materials.receiving import MaterialReceiving, import_ref
from deermind.product.persistence.receipts import claim_request
from deermind.product.public.authentication import SessionView
from deermind.product.public.material_intake import (
    SUBMIT_INTAKE,
    IntakeAccepted,
    IntakeSubmissionView,
    SubmitDomainIntake,
)
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncConnection


class MaterialIntake:
    """按原触发事件更新存量提交的状态。"""

    def __init__(self, materials: MaterialReceiving) -> None:
        self.materials = materials
        self.engine = materials.engine

    async def _read(
        self, connection: AsyncConnection, import_id: UUID, submission_id: UUID
    ) -> facts.SubmissionFact:
        row = await connection.scalar(
            text(
                "SELECT to_jsonb(s)-'source_event_id' FROM product.material_intake_submission s "
                "WHERE import_id=:scope AND submission_id=:id"
            ),
            {"scope": import_id, "id": submission_id},
        )
        if row is None:
            raise RequestError(404, "not_found", "找不到本教材的入库提交。")
        # 命中提交记录后转为事实模型。
        return facts.SubmissionFact.model_validate_json(canonical_json(row))

    async def _view(
        self, connection: AsyncConnection, row: facts.SubmissionFact
    ) -> IntakeSubmissionView:
        delivery = await delivery_state(connection, row.trigger_event_id)
        # 租约在途对外仍显示为待送达。
        visible_delivery = "pending" if delivery == "leased" else delivery
        retired = await connection.scalar(
            text("SELECT status='deleted' FROM product.material_import WHERE import_id=:id"),
            {"id": row.import_id},
        )
        return IntakeSubmissionView(
            submission_id=row.submission_id,
            trigger_event_ref=row.trigger_event_id,
            status=row.status,
            domain_receipt_ref=row.domain_receipt_ref,
            items=row.items,
            issues=[Issue.model_validate(item) for item in row.issues],
            # 导入已删除时提交等待状态视为关闭。
            wait_state="closed" if retired else row.wait_state,
            delivery_state=visible_delivery
            if visible_delivery in ("pending", "delivered", "exhausted")
            else "unknown",
        )

    async def detail(
        self, session: SessionView, import_id: UUID, submission_id: UUID
    ) -> IntakeSubmissionView:
        """按导入和提交身份读取领域受理及事件投递的当前进度。"""
        self.materials.administrator(session)
        async with self.engine.connect() as connection:
            return await self._view(
                connection, await self._read(connection, import_id, submission_id)
            )

    async def _write(
        self,
        connection: AsyncConnection,
        row: facts.SubmissionFact,
        event_type: str,
        payload: EventPayload,
        actor: Ref,
        event_id: UUID,
        correlation: UUID,
        *,
        request_id: str | None = None,
        cause: UUID | None = None,
    ) -> Ref:
        result = Ref(owner="product", type="material_intake_submission", id=str(row.submission_id))
        scope = ("material_import", row.import_id)
        sequence = await lock_scope_sequence(connection, *scope)
        (event,) = await self.materials.events.append(
            connection,
            ProducerAccess(
                "product",
                actor,
                frozenset({scope}),
                frozenset({cause}) if cause else frozenset(),
            ),
            [
                EventDraft(
                    event_id,
                    event_type,
                    1,
                    scope[0],
                    row.import_id,
                    result,
                    payload.model_dump(mode="json"),
                    request_id,
                    cause,
                    (import_ref(row.import_id),),
                )
            ],
            commit_id=uuid4(),
            correlation_id=correlation,
            expected_seq={scope: sequence},
        )
        await facts.project(connection, event)
        return result

    async def submit(
        self, session: SessionView, import_id: UUID, command: SubmitDomainIntake
    ) -> IntakeAccepted:
        """仅读取已提交的结果。拒绝新请求时回滚收据占位。"""
        principal = self.materials.administrator(session)
        async with self.engine.begin() as connection:
            receipt = await claim_request(
                connection,
                principal_id=str(principal),
                action=SUBMIT_INTAKE,
                scope_id=str(import_id),
                request_id=command.request_id,
                normalized_input=command.model_dump(mode="json"),
            )
            if receipt.result_ref is None:
                raise RequestError(409, "retired_operation", "旧资料入库已停用，请使用教材解析。")
            row = await self._read(connection, import_id, UUID(receipt.result_ref.id))
            return IntakeAccepted(
                request_ref=receipt.request_ref, result=await self._view(connection, row)
            )

    async def receive_result(self, connection: AsyncConnection, notice: EventNotice) -> Acceptance:
        """按原提交触发事件核实领域回执，再更新教材侧的提交状态。"""
        raw = await self.materials.reader.read_facts(
            notice.scope_kind,
            notice.scope_id,
            notice.event_id,
            expected_event_type=notice.event_type,
            refs=[EventPartRef(event_id=notice.event_id, record_id=None, path="")],
        )
        parts = raw["items"]
        assert isinstance(parts, list) and isinstance(parts[0], dict)
        content = parts[0]["content"]
        assert isinstance(content, dict)
        decision = IntakeDecided.model_validate_json(
            canonical_json(
                {
                    **content,
                    "records": [],
                }
            )
        )
        row = await self._read(connection, notice.scope_id, decision.intake_request_id)
        if row.trigger_event_id != decision.trigger_event_id:
            # 回写结果须对应原始提交触发事件，防止串单。
            raise ValueError("Intake outcome does not match the original submission")
        updated = row.model_copy(
            update={
                "status": decision.outcome,
                "wait_state": "closed",
                "domain_receipt_ref": decision.receipt_ref,
                "items": decision.items,
                "issues": decision.issues,
            }
        )
        payload = facts.IntakeStatusUpdated(
            submission_id=row.submission_id,
            domain_event_id=notice.event_id,
            domain_receipt_ref=decision.receipt_ref,
            outcome=decision.outcome,
            records=[record(facts.SUBMISSION, row.submission_id, updated)],
        )
        reference = await self._write(
            connection,
            updated,
            facts.STATUS,
            payload,
            Ref(owner="product", type="service", id="material-intake"),
            uuid4(),
            row.submission_id,
            cause=notice.event_id,
        )
        return Acceptance(disposition="accepted", arrangement_refs=[reference])

    async def receipt(
        self, principal: UUID, _session: UUID, query: ReceiptQuery
    ) -> ReceiptView[IntakeSubmissionView]:
        """找回原提交的身份及状态，供重复请求定位同一批候选。"""
        async with self.engine.connect() as connection:
            row = (
                await connection.execute(
                    text(
                        "SELECT request_ref,result_ref FROM product.command_receipt "
                        "WHERE principal_id=:owner AND action=:action AND scope_id=:scope "
                        "AND request_id=:request AND state='completed'"
                    ),
                    {
                        "owner": str(principal),
                        "action": SUBMIT_INTAKE,
                        "scope": str(query.resource_id),
                        "request": query.request_id,
                    },
                )
            ).one_or_none()
            if row is None:
                # 无已完成提交收据，按未找到返回。
                return ReceiptView[IntakeSubmissionView](receipt_state="not_found")
            saved = await self._read(connection, query.resource_id, UUID(row.result_ref["id"]))
            return ReceiptView[IntakeSubmissionView](
                receipt_state="completed",
                receipt_ref=row.request_ref,
                result=await self._view(connection, saved),
            )
