"""个人错题的移出事实。保留原提交及已见记录，按事件顺序抑制旧来源。"""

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

REMOVED = "MistakeRemoved"
REMOVALS = "interaction.mistake_removals"


class Removal(FactModel):
    scope_id: UUID
    entry_id: UUID
    request_id: UUID
    revision: str
    strict_key: str


def owner(entry: UUID) -> Ref:
    return Ref(owner="interaction", type="mistake", id=str(entry))


def payload(value: Removal) -> EventPayload:
    return EventPayload(records=[record(REMOVALS, value.request_id, value)])


def removed(value: Removal) -> EventDraft:
    return EventDraft(
        uuid4(),
        REMOVED,
        1,
        "learning_space",
        value.scope_id,
        owner(value.entry_id),
        payload(value).model_dump(mode="json"),
        str(value.request_id),
    )


def removal(draft: EventDraft, body: EventPayload) -> Removal:
    if len(body.records) != 1:
        raise ValueError("移出一次仅处理一道整题")
    item = body.records[0]
    if item.record_type != REMOVALS or not isinstance(item.content, InlineContent):
        raise ValueError("移出记录不完整")
    saved = Removal.model_validate_json(canonical_json(item.content.value))
    if (
        saved.scope_id != draft.scope_id
        or draft.owner_ref != owner(saved.entry_id)
        or str(saved.request_id) != draft.source_request_id
        or item.record_id != draft.source_request_id
    ):
        raise ValueError("移出事件的空间、条目或请求不符")
    return saved


def validate(draft: EventDraft, body: EventPayload) -> None:
    removal(draft, body)


REGISTRATION = EventRegistration(
    REMOVED, 1, "interaction", "learning_space", EventPayload, validate, {(REMOVALS, 1): Removal}
)


async def project(db: AsyncConnection, event: StoredEvent) -> None:
    value = removal(event.draft, event.payload)
    async with application(db, "interaction.mistakes", 1, event.draft.event_id) as apply:
        if apply:
            await db.execute(
                text("""
                    INSERT INTO interaction.mistake_removals
                       (scope_id,request_id,entry_id,revision,strict_key,removed_seq,source_event_id)
                    VALUES (:scope_id,:request_id,:entry_id,:revision,:strict_key,:seq,:event)
                """),
                {**value.model_dump(), "seq": event.scope_event_seq, "event": event.draft.event_id},
            )
