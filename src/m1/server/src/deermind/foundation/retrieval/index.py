"""仅处理已授权的课程片段。整组写入共享来源锁，不保存业务发布或授权结论。"""

import hashlib
import json
import math
from uuid import UUID, uuid4

from deermind.abstractions.retrieval import Documents, Fragment, Kind, Result, Source, Usage
from deermind.foundation.retrieval.ranking import expressions, rank
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncConnection


def fingerprint(value: str) -> str:
    return hashlib.sha256(("course-text-v1\n" + value).encode()).hexdigest()


def vector(value: list[float]) -> str:
    if len(value) != 512 or not math.isclose(math.hypot(*value), 1.0, abs_tol=1e-5):
        raise ValueError("Expected a normalized 512-dimensional vector")
    return json.dumps(value, allow_nan=False)


async def replace(
    db: AsyncConnection, course: UUID, kinds: tuple[Kind, ...], docs: Documents, model: str
) -> None:
    """仅在拥有整组权威快照时调用。相同文本复用向量，换版或删改令旧领取作废。"""
    parts: list[dict[str, object]] = []
    for source, fragments in docs.items():
        if source.kind not in kinds or not fragments:
            raise ValueError("Incomplete course source")
        for f in fragments:
            if not f.text.strip():
                raise ValueError("Empty search fragment")
            parts.append(
                dict(
                    entry_id=str(uuid4()),
                    object_kind=source.kind,
                    source_key=source.key,
                    version_key=source.version,
                    part_key=f.key,
                    source_revision=source.revision,
                    usage=f.usage,
                    search_text=f.text,
                    expressions=expressions(f.text),
                    content_hash=fingerprint(f.text),
                    source_refs=f.refs,
                    model_key=model if f.encode else None,
                )
            )
    # 完整输入只展开一次。删除与写入的键集不相交，失败时随外层事务回滚。
    await db.execute(
        text("""
      WITH input AS MATERIALIZED (
        SELECT * FROM jsonb_populate_recordset(
          NULL::runtime.retrieval_entries,CAST(:parts AS jsonb))
      ), obsolete AS (
        DELETE FROM runtime.retrieval_entries e WHERE scope_id=:course AND object_kind=ANY(:kinds)
        AND NOT EXISTS (SELECT FROM input i WHERE
        (i.object_kind,i.source_key,i.version_key,i.part_key)=
        (e.object_kind,e.source_key,e.version_key,e.part_key))
      )
      INSERT INTO runtime.retrieval_entries AS e
       (entry_id,scope_kind,scope_id,object_kind,source_key,version_key,part_key,source_revision,
        source_refs,usage,search_text,expressions,context,content_hash,model_key,status,next_attempt_at)
      SELECT entry_id,'course',:course,object_kind,source_key,version_key,part_key,source_revision,
        source_refs,usage,search_text,expressions,'{}',content_hash,model_key,
        CASE WHEN model_key IS NULL THEN 'text_only' ELSE 'pending' END,
        CASE WHEN model_key IS NOT NULL THEN now() END FROM input
      ON CONFLICT(scope_kind,scope_id,object_kind,source_key,version_key,part_key) DO UPDATE SET
        entry_id=excluded.entry_id,source_revision=excluded.source_revision,source_refs=excluded.source_refs,
        usage=excluded.usage,search_text=excluded.search_text,
        expressions=excluded.expressions,
        content_hash=excluded.content_hash,model_key=excluded.model_key,occurred_at=now(),
        status=excluded.status,next_attempt_at=excluded.next_attempt_at,embedding=NULL,
        attempts=0,error_kind=NULL,lease_id=NULL,lease_until=NULL
      WHERE (e.source_revision,e.source_refs,e.usage,e.content_hash,e.model_key) IS DISTINCT FROM
        (excluded.source_revision,excluded.source_refs,excluded.usage,excluded.content_hash,excluded.model_key)
      OR e.status='failed'
    """),
        dict(parts=json.dumps(parts, ensure_ascii=False), course=course, kinds=list(kinds)),
    )


async def rebuild(db: AsyncConnection, course: UUID, docs: Documents, model: str) -> None:
    """维护窗口内重建整课。事务提交前比较独立生成的应有清单，失败保留旧索引。"""
    expected = {
        (s.kind, s.key, s.version, s.revision, f.key, f.usage, fingerprint(f.text))
        for s, parts in docs.items()
        for f in parts
    }
    async with db.begin_nested():
        await db.execute(
            text("DELETE FROM runtime.retrieval_entries WHERE scope_kind='course' AND scope_id=:c"),
            {"c": course},
        )
        await replace(db, course, ("material", "kc", "task", "item"), docs, model)
        actual = await db.execute(
            text("""
            SELECT object_kind, source_key, version_key, source_revision,
                   part_key, usage, content_hash
            FROM runtime.retrieval_entries WHERE scope_kind='course' AND scope_id=:c
        """),
            {"c": course},
        )
        if {tuple(r) for r in actual} != expected:
            raise ValueError("Rebuilt course does not match source manifest")


async def search(
    db: AsyncConnection,
    course: UUID,
    allowed: Documents | None,
    usage: Usage,
    query: str,
    model: str,
    embedding: list[float] | None = None,
    *,
    window: int = 8,
    reviewed: frozenset[Source] = frozenset(),
) -> Result:
    """授权失败直接停止。先限定版本、片段和用途，再排名。缺失或旧内容只报告缺口。"""
    if allowed is None or not query.strip() or window < 1:
        return Result("failed", [], ("invalid_scope_or_query",))
    expected = {
        (s.kind, s.key, s.version, s.revision, f.key): (s, f)
        for s, frags in allowed.items()
        for f in frags
        if f.usage == usage
    }
    if not expected:
        return Result("complete", [])
    manifest = [
        dict(kind=k, key=i, version=v, revision=r, part=p, hash=fingerprint(f.text))
        for (k, i, v, r, p), (_, f) in expected.items()
    ]
    try:
        query_vector = vector(embedding) if embedding is not None else None
    except ValueError:
        query_vector = None
    rows = await db.execute(
        text("""
        SELECT object_kind,source_key,version_key,source_revision,part_key,status,model_key,
          CASE WHEN status='ready' AND model_key=:model
               THEN embedding <=> CAST(:query AS public.vector) END AS distance
        FROM runtime.retrieval_entries e JOIN jsonb_to_recordset(CAST(:manifest AS jsonb))
          AS a(kind text,key text,version text,revision bigint,part text,hash text)
        ON (e.object_kind,e.source_key,e.version_key,e.source_revision,e.part_key,e.content_hash)
          =(a.kind,a.key,a.version,a.revision,a.part,a.hash)
        WHERE e.scope_kind='course' AND e.scope_id=:course AND e.usage=:usage
    """),
        dict(
            course=course,
            usage=usage,
            manifest=json.dumps(manifest),
            model=model,
            query=query_vector,
        ),
    )
    reasons: set[str] = set()
    candidates: list[tuple[Source, Fragment, float | None]] = []
    for row in rows:
        s, f = expected[
            (row.object_kind, row.source_key, row.version_key, row.source_revision, row.part_key)
        ]
        if f.encode:
            if row.model_key != model or row.status != "ready":
                reasons.add("index_" + (row.status if row.model_key == model else "model_changed"))
            if query_vector is None:
                reasons.add("query_vector_missing")
        candidates.append((s, f, row.distance))
    if len(candidates) != len(expected):
        reasons.add("missing_or_stale")
    hits, more = rank(query, candidates, window)
    return Result(
        "partial" if reasons else "complete",
        [h for h in hits if h.source not in reviewed],
        tuple(sorted(reasons)),
        window * 2 if more else None,
    )
