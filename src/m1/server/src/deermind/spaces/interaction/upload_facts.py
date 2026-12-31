"""学生确认决定顺序。仅收录成功的确认进入来源和已见。"""

from typing import Literal
from uuid import UUID, uuid4

from deermind.abstractions.encoding import canonical_json
from deermind.abstractions.events import (
    EventDraft,
    EventPayload,
    EventRegistration,
    FactModel,
    InlineContent,
    Ref,
    StoredEvent,
)
from deermind.foundation.system.projections.receipts import application
from deermind.spaces.interaction.conversation_facts import record
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncConnection

EVENT = "MistakeUploadRecorded"
RECORD = "interaction.mistake_upload"


class Upload(FactModel):
    scope_id: UUID
    source_id: UUID
    state: Literal["pending", "added", "approved", "rejected", "withdrawn", "expired"]
    origin_seq: int
    item_id: UUID | None = None
    version: int | None = None
    strict_key: str | None = None
    seen_key: str | None = None
    changes_display: bool = False


def owner(source: UUID) -> Ref:
    return Ref(owner="interaction", type="mistake_upload", id=str(source))


def draft(value: Upload, request: UUID) -> EventDraft:
    data = EventPayload(records=[record(RECORD, value.source_id, value)])
    return EventDraft(
        uuid4(),
        EVENT,
        1,
        "learning_space",
        value.scope_id,
        owner(value.source_id),
        data.model_dump(mode="json"),
        str(request),
    )


def read(event: EventDraft, data: EventPayload) -> Upload:
    if len(data.records) != 1 or not isinstance(data.records[0].content, InlineContent):
        raise ValueError("一次确认只能处理一道整题。")
    item = data.records[0]
    value = Upload.model_validate_json(canonical_json(data.records[0].content.value))
    admitted = value.state in {"added", "approved"}
    if (
        item.record_type != RECORD
        or item.record_id != str(value.source_id)
        or event.scope_id != value.scope_id
        or event.owner_ref != owner(value.source_id)
        or value.origin_seq < 1
        or admitted != bool(value.item_id and value.version and value.strict_key and value.seen_key)
        or (value.changes_display and not admitted)
    ):
        raise ValueError("确认事实与来源不符。")
    return value


def validate(event: EventDraft, data: EventPayload) -> None:
    read(event, data)


REGISTRATION = EventRegistration(
    EVENT, 1, "interaction", "learning_space", EventPayload, validate, {(RECORD, 1): Upload}
)


async def project(db: AsyncConnection, event: StoredEvent) -> None:
    value = read(event.draft, event.payload)
    if value.state not in {"added", "approved"}:
        return
    async with application(db, "interaction.mistakes", 1, event.draft.event_id) as apply:
        if apply:
            await db.execute(
                text("""
                    INSERT INTO interaction.mistake_sources
                        (scope_id,source_kind,source_id,item_id,version,strict_key,origin_seq,
                         changes_display,seen_key)
                    VALUES (:scope_id,'upload',:source_id,:item_id,:version,:strict_key,
                            :origin_seq,:changes_display,:seen_key)
                """),
                value.model_dump(),
            )
