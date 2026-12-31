"""课程检索装配。回调只安排更新，提交后由共享 Worker 回读所属模块。"""

import asyncio
import os
from functools import cache
from pathlib import Path
from uuid import UUID

from deermind.abstractions.delivery import Acceptance, EventNotice
from deermind.abstractions.retrieval import Source
from deermind.foundation.retrieval import worker
from deermind.foundation.retrieval.index import rebuild, replace
from deermind.infrastructure.embedding import LocalEncoder
from deermind.product.materials import retrieval as books
from deermind.spaces.domain.item_bank import retrieval as bank
from sqlalchemy.ext.asyncio import AsyncConnection, AsyncEngine


async def receive(db: AsyncConnection, notice: EventNotice) -> Acceptance:
    if notice.schema_version != 1:
        raise ValueError("Unexpected source schema")
    if (
        notice.producer == "product"
        and notice.scope_kind == "textbook"
        and notice.event_type == "MaterialEditionSaved"
    ):
        return await worker.schedule(db, notice, "textbook")
    if (
        notice.producer == "domain"
        and notice.scope_kind == "course"
        and notice.event_type == "CourseItemBankChanged"
    ):
        return await worker.schedule(db, notice, "bank")
    raise ValueError("Unexpected retrieval source")


async def refresh(db: AsyncConnection, owner: str, scope: UUID, model: str) -> None:
    if owner == "textbook":
        course, docs = await books.book_snapshot(db, scope)
        await replace(db, course, ("material", "kc", "task"), docs, model)
    elif owner == "bank":
        await replace(db, scope, ("item",), await bank.bank_snapshot(db, scope), model)
    else:
        raise ValueError("Unknown index owner")


async def rebuild_course(db: AsyncConnection, book: UUID, model: str) -> None:
    """调用方暂停本课程写入和消费后，以当前权威来源重建，不重放原业务命令。"""
    course, docs = await books.book_snapshot(db, book)
    docs.update(await bank.bank_snapshot(db, course))
    await rebuild(db, course, docs, model)


async def current(db: AsyncConnection, course: UUID, source: Source) -> bool:
    if source.kind == "item":
        return await bank.current(db, course, source)
    return await books.current(db, course, source)


@cache
def local_encoder() -> LocalEncoder:
    return LocalEncoder(Path(os.environ.get("M1_EMBEDDING_DIR", "/opt/deermind/embedding")))


async def run(engine: AsyncEngine, stopped: asyncio.Event) -> None:
    encoder = local_encoder()
    try:
        await asyncio.to_thread(encoder.encode, "预热", query=True)
    except (ImportError, OSError, RuntimeError, ValueError):
        # 索引工作由 worker 记录失败和重试，精确引用不依赖向量。
        pass
    await worker.run(engine, stopped, refresh, current, encoder)
