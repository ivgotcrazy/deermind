"""消费持久化更新安排，短事务领取向量工作，计算时不占数据库连接。"""

import asyncio
import logging
from collections.abc import Awaitable, Callable
from typing import Literal
from uuid import UUID, uuid4

from deermind.abstractions.delivery import Acceptance, EventNotice
from deermind.abstractions.events import Ref
from deermind.abstractions.retrieval import Encoder, Source
from deermind.foundation.retrieval.index import vector
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncConnection, AsyncEngine

type Refresh = Callable[[AsyncConnection, str, UUID, str], Awaitable[None]]
type Current = Callable[[AsyncConnection, UUID, Source], Awaitable[bool]]
log = logging.getLogger(__name__)


async def schedule(
    db: AsyncConnection, notice: EventNotice, owner: Literal["textbook", "bank"]
) -> Acceptance:
    """同一范围只需一次全量回读。重放旧通知不使用其中的陈旧正文。"""
    await db.execute(
        text("""
        INSERT INTO runtime.retrieval_updates(owner,scope_id,event_id)
        VALUES (:owner,:scope,:event)
        ON CONFLICT(owner,scope_id) DO UPDATE SET event_id=excluded.event_id,
            attempts=0,next_attempt_at=now(),error_kind=NULL
    """),
        {"owner": owner, "scope": notice.scope_id, "event": notice.event_id},
    )
    ref = Ref(owner="retrieval", type=owner, id=str(notice.scope_id))
    return Acceptance(disposition="accepted", arrangement_refs=[ref])


async def consume(engine: AsyncEngine, refresh: Refresh, model: str) -> bool:
    async with engine.begin() as db:
        row = (
            await db.execute(
                text("""
            SELECT owner,scope_id,event_id FROM runtime.retrieval_updates
            WHERE next_attempt_at<=now() ORDER BY next_attempt_at
            LIMIT 1 FOR UPDATE SKIP LOCKED
        """)
            )
        ).first()
        if row is None:
            return False
        params = {"owner": row.owner, "scope": row.scope_id}
        try:
            async with db.begin_nested():
                await refresh(db, row.owner, row.scope_id, model)
        except Exception:
            log.warning("Retrieval refresh failed for event %s", row.event_id)
            await db.execute(
                text("""
                UPDATE runtime.retrieval_updates SET attempts=attempts+1,error_kind='read_or_write',
                  next_attempt_at=CASE WHEN attempts<2 THEN now()+interval '10 seconds' END
                WHERE owner=:owner AND scope_id=:scope
            """),
                params,
            )
        else:
            await db.execute(
                text("""
                DELETE FROM runtime.retrieval_updates WHERE owner=:owner AND scope_id=:scope
            """),
                params,
            )
        return True


async def encode_one(engine: AsyncEngine, encoder: Encoder, current: Current) -> bool:
    lease = uuid4()
    async with engine.begin() as db:
        row = (
            await db.execute(
                text("""
          UPDATE runtime.retrieval_entries SET status='processing',next_attempt_at=NULL,
            lease_id=:lease,lease_until=now()+interval '60 seconds',attempts=attempts+1
          WHERE entry_id=(
            SELECT entry_id FROM runtime.retrieval_entries WHERE model_key=:model AND
            (next_attempt_at<=now() OR lease_until<=now())
            ORDER BY coalesce(lease_until,next_attempt_at),entry_id LIMIT 1 FOR UPDATE SKIP LOCKED
          ) RETURNING entry_id,scope_id,object_kind,source_key,version_key,source_revision,
            search_text,content_hash
        """),
                {"lease": lease, "model": encoder.model_key},
            )
        ).first()
    if row is None:
        return False
    error = None
    value = None
    try:
        value = vector(await asyncio.to_thread(encoder.encode, row.search_text, query=False))
    except Exception:
        error = "encoding"
        log.warning("Retrieval encoding failed for entry %s", row.entry_id)
    async with engine.begin() as db:
        source = Source(row.object_kind, row.source_key, row.version_key, row.source_revision)
        if not await current(db, row.scope_id, source):
            value = None
            error = "stale"
        await db.execute(
            text("""
            UPDATE runtime.retrieval_entries SET embedding=CAST(:value AS public.vector),
              status=CASE WHEN CAST(:error AS text) IS NULL THEN 'ready'
                          WHEN :error='stale' OR attempts>=3 THEN 'failed' ELSE 'pending' END,
              next_attempt_at=CASE WHEN :error='encoding' AND attempts<3
                                   THEN now()+interval '15 seconds' END,
              error_kind=:error,lease_id=NULL,lease_until=NULL
            WHERE entry_id=:id AND lease_id=:lease AND lease_until>clock_timestamp()
              AND content_hash=:hash AND source_revision=:rev AND model_key=:model
        """),
            dict(
                value=value,
                error=error,
                id=row.entry_id,
                lease=lease,
                hash=row.content_hash,
                rev=row.source_revision,
                model=encoder.model_key,
            ),
        )
    return True


async def run(
    engine: AsyncEngine,
    stopped: asyncio.Event,
    refresh: Refresh,
    current: Current,
    encoder: Encoder,
) -> None:
    """优先写入文字，单路补算。连接故障不终止同进程的教学服务。"""
    while not stopped.is_set():
        try:
            changed = await consume(engine, refresh, encoder.model_key)
            if changed or await encode_one(engine, encoder, current):
                await asyncio.sleep(0)
                continue
        except Exception:
            log.warning("Retrieval worker temporarily unavailable")
        try:
            await asyncio.wait_for(stopped.wait(), timeout=1)
        except TimeoutError:
            pass
