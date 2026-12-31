"""按可处理对象聚合。同一版本的失败批次与逐条审核不重复计数。"""

import logging

from deermind.product.materials.editions import PENDING_REVIEW_COUNT
from deermind.product.public.pending import PendingCategory, PendingGroup, PendingKind
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.ext.asyncio import AsyncEngine

_EDITION = f"""
SELECT e.textbook_id,e.edition_id,e.number,e.kind AS source,({PENDING_REVIEW_COUNT}) AS count
FROM product.material_edition e WHERE status='draft' AND kind=:kind
"""
_ANCHOR = """
SELECT e.textbook_id,e.edition_id,e.number,'anchors' AS source,
CASE WHEN e.status='draft' THEN
 (SELECT count(DISTINCT (r->>'task',r->>'role')) FROM jsonb_array_elements(b.results) r
 WHERE r->>'status' IN ('confirmation','review','stale','rejected'))
ELSE
 (SELECT count(*) FROM domain.anchor_reference a
 LEFT JOIN domain.bank_entry i ON a.item_id=i.item_id
 WHERE a.edition_id=e.edition_id AND (i.status IS DISTINCT FROM 'approved'
 OR i.selected_version IS DISTINCT FROM a.item_version))
END AS count
FROM product.material_edition e LEFT JOIN product.anchor_batch b USING(edition_id)
WHERE e.kind='extraction' AND e.status IN ('draft','published')
AND coalesce(b.state,'idle') NOT IN ('running','stopping')
"""
_OPERATIONS = """
SELECT textbook_id,edition_id,number,kind AS source,1 AS count FROM product.material_edition
WHERE status='failed'
UNION ALL
SELECT e.textbook_id,e.edition_id,e.number,'anchors',1
FROM product.material_edition e JOIN product.anchor_batch b USING(edition_id)
WHERE b.state IN ('failed','stopped') AND e.status IN ('draft','published')
AND NOT EXISTS(SELECT 1 FROM jsonb_array_elements(b.results) r
 WHERE r->>'status' IN ('confirmation','review','stale','rejected'))
"""
_COURSE = """
SELECT c.course_id,c.name AS course_name,t.textbook_id,NULL AS edition_id,NULL AS number,
:kind AS source,count(*) AS count FROM product.course c
LEFT JOIN product.textbook t USING(course_id) JOIN ({items}) x USING(course_id)
WHERE NOT c.deleted GROUP BY c.course_id,c.name,t.textbook_id
"""
_QUERIES: dict[PendingKind, str] = {
    "tree": _EDITION,
    "extraction": _EDITION,
    "anchors": _ANCHOR,
    "bank": _COURSE.format(
        items="""SELECT e.course_id FROM domain.bank_entry e
    JOIN domain.object_identity i ON i.object_id=e.item_id
    WHERE e.status='draft' OR (e.status='approved'
     AND e.selected_version IS DISTINCT FROM i.head_version)"""
    ),
    "reviews": _COURSE.format(
        items="SELECT course_id FROM product.mistake_reviews WHERE status='pending'"
    ),
    "operations": _OPERATIONS,
}


def query(kind: PendingKind) -> str:
    sql = _QUERIES[kind]
    if kind not in ("bank", "reviews"):
        sql = f"""SELECT c.course_id,c.name AS course_name,x.* FROM ({sql}) x
        JOIN product.textbook t USING(textbook_id) JOIN product.course c USING(course_id)
        WHERE NOT c.deleted AND x.count>0"""
    return sql + " ORDER BY course_name,course_id,number DESC,edition_id"


async def pending(engine: AsyncEngine) -> list[PendingCategory]:
    categories: list[PendingCategory] = []
    async with engine.connect() as db:
        await db.execute(text("SET TRANSACTION ISOLATION LEVEL REPEATABLE READ, READ ONLY"))
        for kind in _QUERIES:
            try:
                async with db.begin_nested():
                    rows = (await db.execute(text(query(kind)), {"kind": kind})).mappings()
                    groups = [PendingGroup.model_validate(dict(row)) for row in rows]
                categories.append(
                    PendingCategory(kind=kind, count=sum(g.count for g in groups), groups=groups)
                )
            except SQLAlchemyError:
                logging.getLogger(__name__).warning("待处理事项读取失败 %s", kind, exc_info=True)
                categories.append(PendingCategory(kind=kind, count=None, groups=[]))
    return categories
