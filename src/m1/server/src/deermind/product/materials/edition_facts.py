"""按教材版本事实更新快照，在同一事务内替换内容树的节点。"""

from uuid import UUID

from deermind.abstractions.encoding import canonical_json
from deermind.abstractions.events import (
    EventDraft,
    EventPayload,
    EventRegistration,
    InlineContent,
    StoredEvent,
)
from deermind.foundation.system.projections.receipts import application
from deermind.product.public.material_editions import Edition
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncConnection

EVENT = "MaterialEditionSaved"
RECORD = "product.material_edition"


def validate(draft: EventDraft, payload: EventPayload) -> None:
    """核对唯一版本记录与教材作用域及版本对象编号一致。"""
    if len(payload.records) != 1:
        raise ValueError("Expected one textbook edition")
    record = payload.records[0]
    if not isinstance(record.content, InlineContent) or record.record_type != RECORD:
        raise ValueError("Incomplete textbook edition")
    body = record.content.value
    if (body["textbook_id"], body["edition_id"]) != (str(draft.scope_id), record.record_id):
        raise ValueError("Edition belongs to another textbook")


REGISTRATION = EventRegistration(
    EVENT, 1, "product", "textbook", EventPayload, validate, {(RECORD, 1): Edition}
)


async def project(db: AsyncConnection, event: StoredEvent) -> None:
    """按投影收据将完整版本写入快照和教材节点。"""
    record = event.payload.records[0]
    if not isinstance(record.content, InlineContent):
        raise ValueError("Projection requires a hydrated edition")
    async with application(db, "product.material_editions", 1, event.draft.event_id) as needed:
        if needed:
            value = Edition.model_validate_json(canonical_json(record.content.value))
            await write_snapshot(db, value, event.draft.event_id)


async def write_snapshot(db: AsyncConnection, value: Edition, event_id: UUID) -> None:
    """以该版全量内容替换快照，节点替换仅适用于内容树。"""
    data = value.model_dump(mode="json", exclude={"nodes", "issues"})
    data["pending"] = {
        "correction": data["pending"],
        "original_event_id": data.pop("original_event_id"),
        "extraction_execution_id": data.pop("extraction_execution_id"),
        "base_edition_id": data.pop("base_edition_id"),
        "issues": value.issues,
        "reviews": data.pop("reviews"),
        "source_checks": data.pop("source_checks"),
        "knowledge_admission": data.pop("knowledge_admission"),
        "task_admission": data.pop("task_admission"),
        "related": data.pop("related_tasks"),
    }
    await db.execute(
        text("""
        INSERT INTO product.material_edition SELECT * FROM jsonb_populate_record(
            NULL::product.material_edition, CAST(:data AS jsonb))
        ON CONFLICT (edition_id) DO UPDATE SET revision=excluded.revision,status=excluded.status,
            pages=excluded.pages,teaching=excluded.teaching,pending=excluded.pending,entries=excluded.entries,
            source_event_id=excluded.source_event_id
    """),
        {"data": canonical_json({**data, "source_event_id": str(event_id)})},
    )
    if value.kind != "tree":
        return
    # 内容树事件保存全量快照。先清本版旧节点，确保草稿中移除的节点不再可读。
    await db.execute(
        text("DELETE FROM product.material_content_node WHERE material_version_id=:id"),
        {"id": value.edition_id},
    )
    rows = [
        {"material_version_id": str(value.edition_id), **n.model_dump(mode="json")}
        for n in value.nodes
    ]
    await db.execute(
        text("""
        INSERT INTO product.material_content_node SELECT * FROM jsonb_populate_recordset(
            NULL::product.material_content_node, CAST(:rows AS jsonb))
    """),
        {"rows": canonical_json(rows)},
    )
