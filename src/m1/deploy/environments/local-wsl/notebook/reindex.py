"""隔离重建验收。先暂停本课程写入与 Worker，再在挂载原编码器的应用容器内运行。

rebuild 使用正式整课重建和索引消费逻辑。verify 只回读并逐片段对照权威来源。
两者都仅接受本批已清理的隔离库，不接收连接串或模型参数。
"""

import argparse
import asyncio
import json
import math
from collections import Counter
from collections.abc import Iterable, Mapping
from uuid import UUID

from deermind.abstractions.retrieval import Documents, Encoder
from deermind.bootstrap import retrieval
from deermind.bootstrap.database import DatabaseSettings
from deermind.foundation.retrieval import worker
from deermind.foundation.retrieval.index import fingerprint, vector
from deermind.foundation.retrieval.ranking import expressions
from deermind.infrastructure.database.connection import application_engine
from deermind.product.materials.retrieval import book_snapshot
from deermind.spaces.domain.item_bank.retrieval import bank_snapshot
from sqlalchemy import RowMapping, text
from sqlalchemy.ext.asyncio import AsyncConnection, AsyncEngine

DATABASE = "deermind_nb_01"


async def target(db: AsyncConnection, args: argparse.Namespace) -> UUID:
    """从冻结版反查课程。原向量 Worker 全局领取，不能有其他课程的工作。"""
    if await db.scalar(text("SELECT current_database()")) != DATABASE:
        raise RuntimeError("拒绝连接非隔离库")
    course = await db.scalar(
        text("""
        SELECT b.course_id FROM notebook_rebuild.run r
        CROSS JOIN notebook_rebuild.old_batch o
        JOIN product.material_edition e USING(edition_id)
        JOIN product.textbook b USING(textbook_id)
        WHERE r.batch_id=:batch AND r.manifest=:manifest AND r.phase='cleaned'
          AND e.status='published' AND b.textbook_id=:book
          AND EXISTS (SELECT FROM notebook_rebuild.old_items)
          AND NOT EXISTS (
              SELECT FROM domain.bank_entry JOIN notebook_rebuild.old_items USING(item_id)
          ) AND NOT EXISTS (
              SELECT FROM domain.anchor_reference JOIN notebook_rebuild.old_items USING(item_id)
          )
        """),
        {"batch": args.batch, "manifest": args.manifest, "book": args.book},
    )
    if not isinstance(course, UUID):
        raise RuntimeError("批号、清单、教材或清理结果不符")
    if await db.scalar(
        text("""
        SELECT 1 WHERE EXISTS (
            SELECT FROM runtime.retrieval_entries
            WHERE scope_id<>:course AND status IN ('pending','processing')
        ) OR EXISTS (
            SELECT FROM runtime.retrieval_updates
            WHERE (owner='bank' AND scope_id<>:course) OR (owner='textbook' AND scope_id<>:book)
        ) OR EXISTS (
            SELECT FROM runtime.executions WHERE state NOT IN ('completed','cancelled','failed')
        )
        """),
        {"course": course, "book": args.book},
    ):
        raise RuntimeError("存在其他范围的索引工作或未完成的业务执行")
    return course


def compare(
    docs: Documents, rows: Iterable[RowMapping | Mapping[str, object]], encoder: Encoder
) -> dict[str, object]:
    """逐条检查版本、修订、内容、来源和向量，不能以总数相同代替。"""
    expected = {
        (s.kind, s.key, s.version, f.key): (s.revision, f)
        for s, fragments in docs.items()
        for f in fragments
    }
    if len(expected) != sum(map(len, docs.values())):
        raise RuntimeError("来源包含重复的片段键")
    counts: Counter[str] = Counter()
    for row in rows:
        key = (
            str(row["object_kind"]),
            str(row["source_key"]),
            str(row["version_key"]),
            str(row["part_key"]),
        )
        pair = expected.pop(key, None)
        if pair is None:
            raise RuntimeError(f"重复、多余或版本错误的索引 {key}")
        revision, part = pair
        if (
            row["source_revision"] != revision
            or row["source_refs"] != list(part.refs)
            or row["usage"] != part.usage
            or row["search_text"] != part.text
            or row["content_hash"] != fingerprint(part.text)
            or row["expressions"] != expressions(part.text)
            or row["error_kind"] is not None
        ):
            raise RuntimeError(f"来源、内容或修订不一致 {key}")
        value = row["embedding"]
        if part.encode:
            if (
                row["status"] != "ready"
                or row["model_key"] != encoder.model_key
                or not isinstance(value, str)
            ):
                raise RuntimeError(f"向量尚未就绪或编码器不符 {key}")
            actual: list[float] = json.loads(value)
            vector(actual)
            # pgvector 保存单精度值。重新编码排除向量与正文错配。
            if math.dist(actual, encoder.encode(part.text, query=False)) > 1e-5:
                raise RuntimeError(f"向量与正文不匹配 {key}")
        elif row["status"] != "text_only" or row["model_key"] is not None or value is not None:
            raise RuntimeError(f"仅文本片段出现了向量 {key}")
        counts[str(row["status"])] += 1
    if expected:
        raise RuntimeError(f"缺少 {len(expected)} 个片段，首项 {next(iter(expected))}")
    return {"sources": Counter(s.kind for s in docs), "fragments": counts}


async def verify(
    engine: AsyncEngine, args: argparse.Namespace, encoder: Encoder
) -> dict[str, object]:
    """在新事务中回读已提交的数据，释放连接后再复算向量。"""
    async with engine.begin() as db:
        await db.execute(text("SET TRANSACTION ISOLATION LEVEL REPEATABLE READ, READ ONLY"))
        course = await target(db, args)
        current, docs = await book_snapshot(db, args.book)
        if course != current:
            raise RuntimeError("课程已变化")
        docs.update(await bank_snapshot(db, course))
        if {s.kind for s in docs} != {"material", "kc", "task", "item"}:
            raise RuntimeError("教材、知识、任务或供选题快照为空")
        selected = await db.execute(
            text("""
            SELECT item_id,selected_version,revision FROM domain.bank_entry
            WHERE course_id=:course AND status<>'retired' AND selected_version IS NOT NULL
            """),
            {"course": course},
        )
        if {(str(k), str(v), r) for k, v, r in selected} != {
            (s.key, s.version, s.revision) for s in docs if s.kind == "item"
        }:
            raise RuntimeError("供选题存在缺失版本或失效引用")
        if await db.scalar(
            text("""
            SELECT 1 FROM runtime.retrieval_entries e JOIN notebook_rebuild.old_items o
              ON e.object_kind='item' AND e.source_key=o.item_id::text
            LIMIT 1
        """)
        ):
            raise RuntimeError("索引仍命中旧题 ID")
        if await db.scalar(text("SELECT 1 FROM runtime.retrieval_updates LIMIT 1")):
            raise RuntimeError("仍有未消费的索引更新，请检查重试状态")
        rows = await db.execute(
            text("""
            SELECT object_kind,source_key,version_key,part_key,source_revision,source_refs,
                   usage,search_text,content_hash,expressions,model_key,status,error_kind,
                   embedding::text AS embedding
            FROM runtime.retrieval_entries WHERE scope_kind='course' AND scope_id=:course
            """),
            {"course": course},
        )
    return {
        "course": str(course),
        "batch": str(args.batch),
        "model": encoder.model_key,
        "old_items_indexed": 0,
        **compare(docs, rows.mappings(), encoder),
    }


async def rebuild(engine: AsyncEngine, args: argparse.Namespace, encoder: Encoder) -> None:
    """消费本课程已排队的通知，按正式快照重建，再由原 Worker 按需编码。"""
    async with engine.begin() as db:
        await target(db, args)
    vector(encoder.encode("索引资源检查", query=False))
    # 本批只有一本教材和一个题库，按来源各最多一条合并通知。
    for _ in range(2):
        if not await worker.consume(engine, retrieval.refresh, encoder.model_key):
            break
    async with engine.begin() as db:
        course = await target(db, args)
        if await db.scalar(text("SELECT 1 FROM runtime.retrieval_updates LIMIT 1")):
            raise RuntimeError("索引更新未消费完，拒绝重建")
        await retrieval.rebuild_course(db, args.book, encoder.model_key)
        pending = int(
            await db.scalar(
                text(
                    "SELECT count(*) FROM runtime.retrieval_entries "
                    "WHERE scope_id=:c AND status='pending'"
                ),
                {"c": course},
            )
            or 0
        )
    for _ in range(pending):
        if not await worker.encode_one(engine, encoder, retrieval.current):
            break


async def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", nargs="?", default="verify", choices=["verify", "rebuild"])
    parser.add_argument("--batch", required=True, type=UUID)
    parser.add_argument("--manifest", required=True)
    parser.add_argument("--book", required=True, type=UUID)
    args = parser.parse_args()
    settings = DatabaseSettings.from_environment()
    if settings.name != DATABASE or settings.user != "deermind_app":
        raise RuntimeError("只允许本批隔离库的应用账号")
    engine = application_engine(settings.url())
    try:
        encoder = retrieval.local_encoder()
        if args.action == "rebuild":
            await rebuild(engine, args, encoder)
        print(json.dumps(await verify(engine, args, encoder), ensure_ascii=False))
    finally:
        await engine.dispose()


if __name__ == "__main__":
    asyncio.run(main())
