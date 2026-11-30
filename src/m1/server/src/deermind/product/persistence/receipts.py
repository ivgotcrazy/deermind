"""普通写命令的事务内防重；唯一键竞争由PostgreSQL协调。"""

from dataclasses import dataclass
from hashlib import sha256
from uuid import UUID, uuid4

from deermind.abstractions.command_receipts import CommandReceipt
from deermind.abstractions.encoding import canonical_json
from deermind.abstractions.events import Ref
from deermind.foundation.system.public.errors import ErrorDetail
from deermind.product.public.errors import RequestConflict as RequestConflict
from pydantic import JsonValue
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncConnection


# 首次取得收据时尚无结果，已落定的拒绝则携带原错误以便重放。
@dataclass(frozen=True)
class Receipt(CommandReceipt):
    error: ErrorDetail | None = None


async def claim_request(
    connection: AsyncConnection,
    *,
    principal_id: str,
    action: str,
    scope_id: str,
    request_id: str,
    normalized_input: dict[str, JsonValue],
    reserved_ref: UUID | None = None,
) -> Receipt:
    """先取得收据身份；竞争者等待原事务，然后读取同一结果。

    这里的accepted不会单独提交。事件或投影失败时收据也回滚，重试仍可完整执行。
    本函数只能接收已验证、已剔除凭据的输入。
    """
    if not connection.in_transaction() or not all((principal_id, action, scope_id, request_id)):
        raise ValueError("Receipt requires a transaction and nonempty identity")
    body = canonical_json(normalized_input)
    parameters: dict[str, object] = {
        "ref": reserved_ref or uuid4(),
        "principal": principal_id,
        "action": action,
        "scope": scope_id,
        "request": request_id,
        "digest": sha256(body.encode("utf-8")).hexdigest(),
        "body": body,
    }
    # 唯一键冲突在此等待先行事务结束，对方回滚后本次仍可获得收据。
    inserted = await connection.scalar(
        text(
            "INSERT INTO product.command_receipt "
            "(request_ref, principal_id, action, scope_id, request_id, input_digest, "
            "normalized_input, "
            "state, result_ref, error, created_at, updated_at) "
            "VALUES (:ref, :principal, :action, :scope, :request, :digest, CAST(:body AS jsonb), "
            "'accepted', NULL, NULL, clock_timestamp(), clock_timestamp()) "
            "ON CONFLICT (principal_id, action, scope_id, request_id) DO NOTHING "
            "RETURNING request_ref"
        ),
        parameters,
    )
    if isinstance(inserted, UUID):
        # 本事务抢到收据身份，进入后续写流程。
        return Receipt(inserted, None)
    row = (
        (
            await connection.execute(
                text(
                    "SELECT request_ref, input_digest, normalized_input, state, result_ref,error "
                    "FROM product.command_receipt WHERE principal_id=:principal AND action=:action "
                    "AND scope_id=:scope AND request_id=:request FOR UPDATE"
                ),
                parameters,
            )
        )
        .mappings()
        .one()
    )
    if row["input_digest"] != parameters["digest"] or row["normalized_input"] != normalized_input:
        # 同一请求键被不同输入复用，属冲突而非幂等重放。
        raise RequestConflict("Request identity was already used with different input")
    if row["state"] == "failed" and row["error"] is not None:
        # 永久失败收据直接回传已落定的错误，不重复执行。
        return Receipt(row["request_ref"], None, ErrorDetail.model_validate(row["error"]))
    if row["state"] != "completed" or row["result_ref"] is None:
        # 此时已锁住现存收据，缺少同步终态属于冲突。
        raise RequestConflict("Receipt has no completed synchronous result")
    return Receipt(row["request_ref"], Ref.model_validate(row["result_ref"]))


async def complete_request(
    connection: AsyncConnection,
    receipt: CommandReceipt,
    result: Ref,
) -> Receipt:
    """原事务内一次落定，调用方仅在事务提交后返回。"""
    completed = await connection.scalar(
        text(
            "UPDATE product.command_receipt SET state='completed', "
            "result_ref=CAST(:result AS jsonb), updated_at=clock_timestamp() "
            "WHERE request_ref=:ref AND state='accepted' RETURNING request_ref"
        ),
        {"ref": receipt.request_ref, "result": result.model_dump_json(exclude_none=True)},
    )
    if completed != receipt.request_ref:
        # 收据已被其他流程落定，不能重复完成。
        raise RequestConflict("Receipt is not awaiting completion")
    return Receipt(receipt.request_ref, result)


async def reject_request(connection: AsyncConnection, receipt: Receipt, error: ErrorDetail) -> None:
    """永久的输入错误也保留稳定收据；事务故障仍完整回滚。"""
    changed = await connection.scalar(
        text(
            "UPDATE product.command_receipt SET state='failed',error=CAST(:error AS jsonb),"
            "updated_at=clock_timestamp() WHERE request_ref=:id AND state='accepted' "
            "RETURNING request_ref"
        ),
        {"id": receipt.request_ref, "error": error.model_dump_json()},
    )
    if changed != receipt.request_ref:
        # 收据状态已变更，不能再次标记失败。
        raise RequestConflict("Receipt is not awaiting a result")


async def find_completed_request(
    connection: AsyncConnection,
    principal: UUID,
    action: str,
    scope: UUID,
    request_id: str,
    normalized_input: dict[str, JsonValue] | None = None,
) -> CommandReceipt | None:
    """按已鉴权调用者、用途和范围读取已完成收据。"""
    row = (
        await connection.execute(
            text(
                "SELECT request_ref,result_ref,normalized_input FROM product.command_receipt "
                "WHERE principal_id=:principal "
                "AND action=:action AND scope_id=:scope AND request_id=:request "
                "AND state='completed'"
            ),
            {
                "principal": str(principal),
                "action": action,
                "scope": str(scope),
                "request": request_id,
            },
        )
    ).one_or_none()
    if row is None:
        return None
    if normalized_input is not None and row.normalized_input != normalized_input:
        raise RequestConflict("Request identity was already used with different input")
    return CommandReceipt(row.request_ref, Ref.model_validate(row.result_ref))
