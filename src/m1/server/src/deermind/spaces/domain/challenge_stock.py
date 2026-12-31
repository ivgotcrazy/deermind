"""从已有、审核通过的随堂练习供题结果中选一份未见题版。"""

from uuid import UUID

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncConnection

from deermind.abstractions.encoding import canonical_json
from deermind.abstractions.events import Ref
from deermind.abstractions.task_supply import SuppliedTask
from deermind.spaces.domain.course_supply import available_snapshot
from deermind.spaces.domain.public import PresentedQuestion


async def challenge_stock(
    db: AsyncConnection, course: UUID, keys: list[str], seen: list[UUID], fixed: Ref | None
) -> tuple[str, PresentedQuestion, SuppliedTask] | None:
    """仅按同课程、同任务版本或本人仍在本的错题指纹选取，排除重做原题。"""
    if not keys:
        return None
    candidates = await db.execute(
        text("""
        WITH options AS (
          SELECT CASE WHEN a.payload#>>'{notebook,action}'='similar'
                   THEN 'mistake/'||(a.payload#>>'{notebook,strict_key}')
                   WHEN a.payload#>>'{notebook,action}' IS NULL
                   THEN (a.payload#>>'{task_ref,id}')||'/'||(a.payload#>>'{task_ref,version}')
                 END AS key, s AS supplied,b.created_at,e.item_id
          FROM domain.supply_batch b JOIN domain.artifact a ON a.artifact_id=b.input_artifact_id
          CROSS JOIN LATERAL jsonb_array_elements(b.items) s
          JOIN domain.bank_entry e ON e.item_id=(s#>>'{task_instance_ref,id}')::uuid
             AND e.selected_version=(s#>>'{task_instance_ref,version}')::int
          WHERE e.course_id=:course AND e.status='approved'
            AND a.payload->>'purpose'='practice' AND s->>'can_assess'='false'
            AND (CAST(:fixed AS text) IS NULL OR s#>>'{task_instance_ref,path}'=:fixed)
            AND NOT EXISTS (
              SELECT FROM domain.bank_entry old WHERE old.course_id=e.course_id
                AND old.item_id=ANY(CAST(:seen AS uuid[]))
                AND (old.item_id=e.item_id OR old.strict_key=e.strict_key))
        )
        SELECT * FROM options WHERE key=ANY(CAST(:keys AS text[]))
        ORDER BY array_position(CAST(:keys AS text[]),key),created_at DESC,item_id LIMIT 24
    """),
        {"course": course, "seen": seen, "keys": keys, "fixed": fixed.path if fixed else None},
    )
    for row in candidates:
        supplied = SuppliedTask.model_validate_json(canonical_json(row.supplied))
        ref = supplied.task_instance_ref
        if fixed and fixed != ref:
            continue
        question = await available_snapshot(db, ref)
        if not question or not question.card or not question.answer_basis:
            continue
        task = question.task_ref
        if task and row.key != f"{task.object_id}/{task.version}":
            continue
        if not task and not row.key.startswith("mistake/"):
            continue
        return row.key, question, supplied
    return None
