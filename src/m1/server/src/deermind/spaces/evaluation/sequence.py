"""按学习空间的源事件顺序推进评价游标。"""

from uuid import UUID

from deermind.abstractions.event_reading import EventFilter
from deermind.abstractions.events import FactModel
from deermind.foundation.system.events.query import EventReader
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncConnection


# 携带学习空间自己的源序号，完成本次评价后据此推进扫描位置。
class SourceEvent(FactModel):
    event_id: UUID
    event_type: str
    scope_event_seq: int


async def next_source(
    db: AsyncConnection, reader: EventReader, scope: UUID, types: tuple[str, ...]
) -> SourceEvent | None:
    """锁住空间游标，在同一事务中选出游标之后最早的可评价事件。"""
    args = {"scope": scope}
    await db.execute(
        text("""
        INSERT INTO evaluation.evaluation_progress (scope_id) VALUES (:scope)
        ON CONFLICT DO NOTHING
    """),
        args,
    )
    row = (
        await db.execute(
            text("""
        SELECT scanned_through_seq, active_trigger_event_id
        FROM evaluation.evaluation_progress WHERE scope_id=:scope FOR UPDATE
    """),
            args,
        )
    ).one()
    # 已有进行中的触发事件，不取下一条源事件，避免并发重算。
    if row.active_trigger_event_id is not None:
        return None
    page = await reader.query_metadata(
        "learning_space",
        scope,
        filters=EventFilter(event_types=types),
        after_seq=row.scanned_through_seq,
        limit=1,
        connection=db,
    )
    items = page["items"]
    if not isinstance(items, list) or not items:
        return None
    item = items[0]
    if not isinstance(item, dict):
        raise ValueError("Evaluation source metadata is invalid")
    return SourceEvent(
        event_id=UUID(str(item["event_id"])),
        event_type=str(item["event_type"]),
        scope_event_seq=int(str(item["scope_event_seq"])),
    )


async def begin(db: AsyncConnection, scope: UUID, event: SourceEvent) -> None:
    """与受理执行共同登记在办源事件，完成前保持扫描位置不动。"""
    await db.execute(
        text("""
        UPDATE evaluation.evaluation_progress
        SET active_trigger_event_id=:trigger, active_source_seq=:seq WHERE scope_id=:scope
    """),
        {"scope": scope, "trigger": event.event_id, "seq": event.scope_event_seq},
    )


async def protect(db: AsyncConnection, scope: UUID, trigger: UUID) -> None:
    """锁定游标并确认当前触发身份，防止过期执行发布结果或推进别人的游标。"""
    active = await db.scalar(
        text("""
        SELECT active_trigger_event_id FROM evaluation.evaluation_progress
        WHERE scope_id=:scope FOR UPDATE
    """),
        {"scope": scope},
    )
    if active != trigger:
        raise ValueError("This evaluation is not the active source for its space")


async def finish(db: AsyncConnection, scope: UUID) -> None:
    """将扫描位置推进至在办事件；调用方须已核对并锁定该事件的游标。"""
    await db.execute(
        text("""
        UPDATE evaluation.evaluation_progress SET scanned_through_seq=active_source_seq,
            active_trigger_event_id=NULL, active_source_seq=NULL WHERE scope_id=:scope
    """),
        {"scope": scope},
    )
