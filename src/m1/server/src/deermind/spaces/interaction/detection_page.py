"""凭据仅存在于原页。开测、刷新和交卷均在空间位置锁内改变绑定。"""

import re
from hashlib import sha256
from hmac import compare_digest
from uuid import UUID

from deermind.foundation.system.public.errors import RequestError
from deermind.spaces.interaction.public import detection_headers
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncConnection


def digest(token: str) -> str:
    if not re.fullmatch("[0-9a-f]{64}", token):
        raise RequestError(409, "page_required", "请回到原检测页面，或确认中断检测。")
    return sha256(token.encode("ascii")).hexdigest()


def token_digest() -> str:
    return digest(detection_headers.get()[0])


async def pending(db: AsyncConnection, scope: UUID, input_id: UUID) -> None:
    await db.execute(
        text("DELETE FROM interaction.detection_confirmations WHERE scope_id=:s"), {"s": scope}
    )
    if detection_headers.get()[0]:
        await db.execute(
            text(
                "INSERT INTO interaction.detection_confirmations"
                "(scope_id,input_id,token_digest) VALUES(:s,:i,:d)"
            ),
            {"s": scope, "i": input_id, "d": token_digest()},
        )


async def start(
    db: AsyncConnection, scope: UUID, principal: UUID, activity: UUID, source: UUID | None
) -> None:
    value = (
        await db.scalar(
            text(
                "DELETE FROM interaction.detection_confirmations WHERE scope_id=:s "
                "AND input_id=:i RETURNING token_digest"
            ),
            {"s": scope, "i": source},
        )
        if source
        else token_digest()
    )
    if not value:
        raise RequestError(409, "page_required", "请在原页点确认并开始。")
    await db.execute(
        text(
            "INSERT INTO interaction.detection_pages"
            "(scope_id,detection_id,principal_id,generation,token_digest) VALUES(:s,:a,:p,1,:d)"
        ),
        {"s": scope, "a": activity, "p": principal, "d": value},
    )


async def release(db: AsyncConnection, scope: UUID, activity: UUID) -> None:
    await db.execute(
        text("DELETE FROM interaction.detection_pages WHERE scope_id=:s AND detection_id=:a"),
        {"s": scope, "a": activity},
    )


async def owns(db: AsyncConnection, scope: UUID, principal: UUID, activity: UUID) -> bool:
    value = await db.scalar(
        text(
            "SELECT token_digest FROM interaction.detection_pages WHERE "
            "scope_id=:s AND detection_id=:a AND principal_id=:p"
        ),
        {"s": scope, "a": activity, "p": principal},
    )
    token, _ = detection_headers.get()
    return bool(value and token and compare_digest(value, digest(token)))


async def check(
    db: AsyncConnection, scope: UUID, principal: UUID, activity: UUID | None = None
) -> None:
    if not activity:
        activity = await db.scalar(
            text("SELECT detection_id FROM interaction.detection_pages WHERE scope_id=:s"),
            {"s": scope},
        )
    if activity and not await owns(db, scope, principal, activity):
        raise RequestError(409, "page_required", "请回到原检测页面，或确认中断检测。")


async def rotate(db: AsyncConnection, scope: UUID, principal: UUID) -> int:
    old, new = detection_headers.get()
    before, after = digest(old), digest(new)
    if before == after:
        raise RequestError(422, "invalid_request", "请更换页面凭据。")
    params = {"s": scope, "p": principal, "old": before, "new": after}
    value = await db.scalar(
        text("""UPDATE interaction.detection_pages SET generation=generation+1,token_digest=:new
    WHERE scope_id=:s AND principal_id=:p AND token_digest=:old RETURNING generation"""),
        params,
    )
    if value is None:
        value = await db.scalar(
            text(
                "SELECT generation FROM interaction.detection_pages WHERE "
                "scope_id=:s AND principal_id=:p AND token_digest=:new"
            ),
            params,
        )
    if value is None:
        raise RequestError(409, "page_required", "原检测页已失效。")
    return value
