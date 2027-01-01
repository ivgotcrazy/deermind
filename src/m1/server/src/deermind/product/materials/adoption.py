"""旧资料候选的采用结果及收据只读查询。"""

from hashlib import sha256
from uuid import UUID

from deermind.abstractions.encoding import canonical_json
from deermind.foundation.system.public.errors import RequestError
from deermind.foundation.system.public.receipts import ReceiptQuery, ReceiptView
from deermind.product.materials import adoption_facts as facts
from deermind.product.materials.receiving import MaterialReceiving
from deermind.product.persistence.receipts import claim_request
from deermind.product.public.authentication import SessionView
from deermind.product.public.material_assistant import (
    DECIDE,
    AdoptedMaterialResult,
    DecideMaterialBatch,
    MaterialAdoptionReceipt,
    MaterialCurrentContents,
)
from pydantic import JsonValue
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncConnection


def _result(decision: facts.MaterialDecision) -> AdoptedMaterialResult:
    return AdoptedMaterialResult.model_validate(
        {
            "decision_ref": {
                "owner": "product",
                "type": "material_adoption",
                "id": str(decision.decision_id),
            },
            "batch_ref": {
                "batch_id": str(decision.batch_id),
                "batch_revision": decision.batch_revision,
            },
            "decision": decision.decision,
            "adopted_content_refs": decision.after_refs,
            "affected_source_refs": decision.before_refs,
            "content_revision": decision.impact["content_revision"],
        }
    )


class MaterialAdoptions:
    """读取管理员已决定的候选批次及其来源。"""

    def __init__(self, materials: MaterialReceiving) -> None:
        self.materials = materials
        self.engine = materials.engine

    async def _saved(
        self, connection: AsyncConnection, import_id: UUID, identity: str
    ) -> facts.MaterialDecision:
        row = await connection.scalar(
            text(
                "SELECT to_jsonb(d)-'source_event_id' FROM product.material_adoption d "
                "JOIN product.material_candidate_batch b USING(batch_id) "
                "JOIN product.material_turn t ON b.turn_ref=t.request_ref "
                "WHERE d.decision_id=:id AND t.import_id=:scope"
            ),
            {"id": UUID(identity), "scope": import_id},
        )
        if row is None:
            raise LookupError("Missing adoption result")
        # 命中决定记录后转为事实模型。
        return facts.MaterialDecision.model_validate_json(canonical_json(row))

    async def decide(
        self, session: SessionView, import_id: UUID, command: DecideMaterialBatch
    ) -> MaterialAdoptionReceipt:
        """仅读取同一请求的原决定。拒绝新请求时回滚收据占位。"""
        principal = self.materials.administrator(session)
        async with self.engine.begin() as connection:
            receipt = await claim_request(
                connection,
                principal_id=str(principal),
                action=DECIDE,
                scope_id=str(import_id),
                request_id=command.request_id,
                normalized_input=command.model_dump(mode="json"),
            )
            if receipt.result_ref is not None:
                # 幂等重放：读回原决定事实。
                result = await self._saved(connection, import_id, receipt.result_ref.id)
            else:
                raise RequestError(
                    409, "retired_operation", "旧资料候选审核已停用，请使用教材解析。"
                )
        return MaterialAdoptionReceipt(request_ref=receipt.request_ref, result=_result(result))

    async def receipt(
        self, principal: UUID, _session: UUID, query: ReceiptQuery
    ) -> ReceiptView[AdoptedMaterialResult]:
        """回读原采用决定，保留该次采用时的内容修订与来源。"""
        async with self.engine.connect() as connection:
            row = (
                (
                    await connection.execute(
                        text(
                            "SELECT request_ref,result_ref FROM product.command_receipt "
                            "WHERE principal_id=:owner AND action=:action AND scope_id=:scope "
                            "AND request_id=:request AND state='completed'"
                        ),
                        {
                            "owner": str(principal),
                            "action": DECIDE,
                            "scope": str(query.resource_id),
                            "request": query.request_id,
                        },
                    )
                )
                .mappings()
                .one_or_none()
            )
            if row is None:
                # 无已完成决定收据，按未找到返回。
                return ReceiptView[AdoptedMaterialResult](receipt_state="not_found")
            result = await self._saved(connection, query.resource_id, row["result_ref"]["id"])
        return ReceiptView[AdoptedMaterialResult](
            receipt_state="completed", receipt_ref=row["request_ref"], result=_result(result)
        )

    async def contents(
        self,
        session: SessionView,
        import_id: UUID,
        chapter_id: UUID | None,
        *,
        catalog_only: bool = False,
    ) -> MaterialCurrentContents:
        """读取当前采用内容及其章节，可只返回目录用于定位。"""
        self.materials.administrator(session)
        async with self.engine.connect() as connection:
            imported = await self.materials.read_import(connection, import_id, lock=True)
            keys = {"id": import_id, "chapter": chapter_id, "book": imported["textbook_id"]}
            items = (
                []
                if catalog_only
                else list(
                    (
                        await connection.scalars(
                            text(
                                "SELECT (to_jsonb(c)-'source_event_id') || "
                                "jsonb_build_object('validity',v.validity,"
                                "'intake_status',s.status,'intake_ref',s.submission_id) "
                                "FROM product.material_content_current v "
                                "JOIN product.material_candidate c "
                                "USING(candidate_id,candidate_revision) "
                                "LEFT JOIN LATERAL (SELECT status,submission_id FROM "
                                "product.material_intake_submission sub "
                                "WHERE sub.import_id=v.import_id "
                                "AND sub.candidate_refs @> jsonb_build_array(jsonb_build_object("
                                "'candidate_id',v.candidate_id,"
                                "'candidate_revision',v.candidate_revision)) "
                                "ORDER BY sub.created_at DESC LIMIT 1) s ON true "
                                "WHERE v.import_id=:id AND v.validity<>'retired' "
                                "AND (CAST(:chapter AS uuid) IS NULL OR v.chapter_id=:chapter) "
                                "ORDER BY v.chapter_id,c.local_key LIMIT 101"
                            ),
                            keys,
                        )
                    ).all()
                )
            )
            chapters = list(
                (
                    await connection.scalars(
                        text(
                            "SELECT to_jsonb(c)-'source_event_id' FROM product.material_chapter c "
                            "WHERE c.textbook_id=:book ORDER BY c.sort_order,c.chapter_id"
                        ),
                        keys,
                    )
                ).all()
            )
        content_revision: int = imported["content_revision"]
        view: dict[str, JsonValue] = {
            "content_revision": content_revision,
            "items": items,
            "chapters": chapters,
        }
        if len(items) > 100 or len(canonical_json(view).encode()) > 4 * 1024**2:
            # 条目数或体积超限，提示收窄到单章查看。
            raise RequestError(413, "payload_too_large", "内容太多，请选择一个章节。")
        return MaterialCurrentContents.model_validate(
            {
                **view,
                "read_token": sha256(
                    f"{import_id}:{content_revision}:{chapter_id}".encode()
                ).hexdigest(),
            }
        )
