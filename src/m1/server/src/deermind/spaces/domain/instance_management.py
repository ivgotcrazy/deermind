"""旧题目实例的版本与收据查询。"""

from uuid import UUID, uuid5

from sqlalchemy import text

from deermind.abstractions.events import Ref
from deermind.abstractions.hashing import digest
from deermind.foundation.system.public.errors import RequestError
from deermind.foundation.system.public.receipts import ReceiptQuery, ReceiptView
from deermind.spaces.domain.analysis import DomainAnalysis
from deermind.spaces.domain.instances import load_instance
from deermind.spaces.domain.public import (
    SAVE_INSTANCE,
    InstanceCommand,
    InstanceList,
    InstanceReceipt,
    InstanceView,
)


class InstanceManagement:
    """在领域内维护题目的版本历史，使用命令收据还原原请求的结果。"""

    def __init__(self, analysis: DomainAnalysis) -> None:
        self.engine = analysis.engine

    async def read(self, domain_id: UUID, identity: UUID, version: int | None) -> InstanceView:
        """读取领域内题目的指定修订，按头版本读取时核对软删除状态。"""
        async with self.engine.connect() as connection:
            result = await load_instance(connection, domain_id, identity, version)
        if version is None and result.is_deleted:
            # 读取头部版本且已软删，按移除处理。
            raise RequestError(404, "not_found", "题目已移除。")
        return result

    async def list_instances(self, domain_id: UUID, cursor: str | None, limit: int) -> InstanceList:
        """按领域分页列出题目实例，并保留续读位置。"""
        try:
            after = UUID(cursor) if cursor else None
        except ValueError as error:
            # 续页游标不是合法 UUID。
            raise RequestError(400, "invalid_request", "题目列表的续页位置无效。") from error
        async with self.engine.connect() as connection:
            ids = (
                await connection.scalars(
                    text(
                        "SELECT i.object_id FROM domain.object_identity i "
                        "JOIN domain.object_version h "
                        "ON (h.object_id,h.version)=(i.object_id,i.head_version) "
                        "WHERE i.domain_id=:domain AND i.kind='task_instance' AND NOT h.is_deleted "
                        "AND (CAST(:after AS uuid) IS NULL OR i.object_id>:after) "
                        "ORDER BY i.object_id LIMIT :limit"
                    ),
                    {"domain": domain_id, "after": after, "limit": limit + 1},
                )
            ).all()
            items = [
                await load_instance(connection, domain_id, identity) for identity in ids[:limit]
            ]
        return InstanceList(
            items=items,
            next_cursor=str(ids[limit - 1]) if len(ids) > limit else None,  # 超出一页才给续页游标
        )

    async def save(
        self,
        domain_id: UUID,
        principal: UUID,
        command: InstanceCommand,
    ) -> InstanceReceipt:
        """旧实例只返回已有收据，新录题使用课程题库。"""
        request = uuid5(domain_id, f"{SAVE_INSTANCE}:{principal}:{command.request_id}")
        body = command.model_dump(mode="json")
        signature = digest(body)
        async with self.engine.connect() as connection:
            row = (
                await connection.execute(
                    text(
                        "SELECT input_hash,result_ref FROM domain.command_receipt "
                        "WHERE receipt_id=:id"
                    ),
                    {"id": request},
                )
            ).one_or_none()
            if row is not None:
                if row.input_hash != signature:
                    # 同请求编号对应不同输入，幂等键冲突。
                    raise RequestError(409, "request_conflict", "此编号已用于另一题目修改。")
                ref = Ref.model_validate(row.result_ref)
                saved = await load_instance(connection, domain_id, UUID(ref.id), ref.version)
                return InstanceReceipt(request_ref=request, result=saved)
        raise RequestError(409, "retired_operation", "旧题目实例写入已停用，请使用课程题库。")

    async def receipt(
        self,
        principal: UUID,
        _session: UUID,
        query: ReceiptQuery,
    ) -> ReceiptView[InstanceView]:
        """查回同领域、同发起人的题目命令及其原结果。"""
        domain = query.resource_id
        identity = uuid5(domain, f"{SAVE_INSTANCE}:{principal}:{query.request_id}")
        async with self.engine.connect() as connection:
            row = await connection.scalar(
                text(
                    "SELECT result_ref FROM domain.command_receipt "
                    "WHERE receipt_id=:id AND state='completed'"
                ),
                {"id": identity},
            )
            if row is None:
                # 无完成回执，按未找到返回。
                return ReceiptView[InstanceView](receipt_state="not_found")
            ref = Ref.model_validate(row)
            saved = await load_instance(connection, domain, UUID(ref.id), ref.version)
        return ReceiptView[InstanceView](
            receipt_state="completed", receipt_ref=identity, result=saved
        )
