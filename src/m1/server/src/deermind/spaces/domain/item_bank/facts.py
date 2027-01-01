"""将每次课程题库决定写入事件，投影保留元数据、只追加的正文和关联依据。"""

from typing import Literal
from uuid import UUID, uuid4

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncConnection

from deermind.abstractions.encoding import canonical_json
from deermind.abstractions.events import (
    EventDraft,
    EventPayload,
    EventRegistration,
    FactModel,
    FactRecord,
    InlineContent,
    Ref,
    StoredEvent,
)
from deermind.foundation.system.projections.receipts import application
from deermind.spaces.domain.item_bank.public import (
    BankAction,
    BankItemContent,
    BankLink,
    BankStatus,
    ExternalOrigin,
    GeneratedOrigin,
)
from deermind.spaces.domain.question_matching.public import card_keys

EVENT = "CourseItemBankChanged"
RECORD = "domain.bank_change"


class BankChange(FactModel):
    retirement_reason: Literal["ordinary", "item_error"] | None = None
    course_id: UUID
    domain_id: UUID
    item_id: UUID
    revision: int
    version: int
    selected_version: int | None
    status: BankStatus
    action: BankAction | Literal["lock_face", "lecture"]
    change_note: str
    actor: Ref
    content: BankItemContent | None
    link: BankLink | None


def change_event(request: UUID, change: BankChange) -> EventDraft:
    """人工决定、教材收录和临时题入库沿用同一事实格式和投影。"""
    record = FactRecord(
        record_id=str(change.item_id),
        record_type=RECORD,
        schema_version=1,
        content=InlineContent(storage="inline", value=change.model_dump(mode="json")),
    )
    owner = Ref(owner="domain", type="bank_item", id=str(change.item_id), revision=change.revision)
    return EventDraft(
        uuid4(),
        EVENT,
        1,
        "course",
        change.course_id,
        owner,
        EventPayload(records=[record]).model_dump(mode="json"),
        str(request),
    )


def validate(draft: EventDraft, payload: EventPayload) -> None:
    if len(payload.records) != 1:
        raise ValueError("Expected one bank decision")
    record = payload.records[0]
    if not isinstance(record.content, InlineContent):
        raise ValueError("Expected complete bank decision")
    value = BankChange.model_validate_json(canonical_json(record.content.value))
    if (
        value.course_id != draft.scope_id
        or record.record_id != str(value.item_id)
        or draft.owner_ref
        != Ref(owner="domain", type="bank_item", id=record.record_id, revision=value.revision)
        or (value.link is not None) != (value.action in {"link", "unlink"})
        or (value.content is not None) != (value.action in {"create", "revise"})
        or (
            value.action == "lecture"
            and (
                value.revision != 2
                or value.version != 1
                or value.status != "retired"
                or value.retirement_reason != "ordinary"
            )
        )
        or (value.action == "lock_face" and value.status != "draft")
        or (value.selected_version is not None) != (value.status == "approved")
    ):
        raise ValueError("Bank decision does not match its item, course or action")


REGISTRATION = EventRegistration(
    EVENT, 1, "domain", "course", EventPayload, validate, {(RECORD, 1): BankChange}
)


def strict_key(content: BankItemContent) -> str:
    """空串标识不完整题面，与尚未计算摘要的存量题区分。"""
    return card_keys(content.card())[0] if content.text_presentable() else ""


async def project(db: AsyncConnection, event: StoredEvent) -> None:
    """重投同一事件不重复写版本；目录及关联的每次变动均可沿事件定位。"""
    record = event.payload.records[0]
    assert isinstance(record.content, InlineContent)
    value = BankChange.model_validate_json(canonical_json(record.content.value))
    args = {
        **value.model_dump(),
        "event": event.draft.event_id,
        "time": event.recorded_at,
        "actor": value.actor.model_dump_json(),
        "strict_key": strict_key(value.content) if value.content else None,
    }
    async with application(db, "domain.course_item_bank.v1", 1, event.draft.event_id) as apply:
        if not apply:
            return
        if value.action == "create":
            await db.execute(
                text("""
                INSERT INTO domain.object_identity(object_id,kind,domain_id,head_version)
                VALUES(:item_id,'bank_item',:domain_id,1)
            """),
                args,
            )
        if value.content is not None:
            await db.execute(
                text("""
                INSERT INTO domain.object_version
                    (object_id,version,content_schema_version,content,is_deleted,created_at,
                     created_by,change_note,source_event_id)
                VALUES(:item_id,:version,1,CAST(:body AS jsonb),false,:time,
                       CAST(:actor AS jsonb),:change_note,:event)
            """),
                {**args, "body": value.content.model_dump_json()},
            )
            if value.action == "revise":
                await db.execute(
                    text("""
                    UPDATE domain.object_identity SET head_version=:version WHERE object_id=:item_id
                """),
                    args,
                )
        if value.action == "create":
            assert value.content is not None
            origin = value.content.source
            await db.execute(
                text("""
                INSERT INTO domain.bank_entry
                    (course_id,item_id,revision,status,selected_version,generated_from,
                     source_event_id,face_locked,strict_key)
                VALUES (:course_id,:item_id,:revision,:status,:selected_version,:generated,
                        :event,:locked,:strict_key)
            """),
                {
                    **args,
                    "locked": isinstance(origin, ExternalOrigin),
                    "generated": origin.generated_id
                    if isinstance(origin, GeneratedOrigin)
                    else None,
                },
            )
        else:
            updated = await db.scalar(
                text("""
                UPDATE domain.bank_entry SET revision=:revision,status=:status,
                    selected_version=:selected_version,source_event_id=:event,
                    retirement_reason=:retirement_reason,lecture_only=:lecture,
                    strict_key=coalesce(:strict_key,strict_key),
                    face_locked=face_locked OR :lock_face
                WHERE item_id=:item_id AND course_id=:course_id AND revision=:previous
                  AND (NOT :lock_face OR (status='draft' AND NOT face_locked))
                RETURNING revision
            """),
                {
                    **args,
                    "previous": value.revision - 1,
                    "lock_face": value.action == "lock_face",
                    "lecture": value.action == "lecture",
                },
            )
            if updated is None:
                raise ValueError("Bank events must advance the catalog revision in order")
        if value.link:
            link = value.link
            await db.execute(
                text("""
                INSERT INTO domain.item_task_link
                    (course_id,item_id,item_version,unit_key,task_id,task_version,can_assess,
                     active,source_event_id,requirement_ids,rationale,origin)
                VALUES (:course_id,:item_id,:linked_version,:unit,:task,:task_version,
                        :assess,:active,:event,CAST(:requirements AS jsonb),:rationale,:origin)
                ON CONFLICT(item_id,item_version,unit_key,task_id,task_version)
                DO UPDATE SET can_assess=EXCLUDED.can_assess,active=EXCLUDED.active,
                              source_event_id=EXCLUDED.source_event_id,
                              requirement_ids=EXCLUDED.requirement_ids,
                              rationale=EXCLUDED.rationale,origin=EXCLUDED.origin
            """),
                {
                    **args,
                    "linked_version": link.item_version,
                    "unit": link.unit_key,
                    "task": link.task_ref.object_id,
                    "task_version": link.task_ref.version,
                    "assess": link.can_assess,
                    "requirements": canonical_json(link.requirement_ids),
                    "rationale": link.rationale,
                    "origin": link.origin,
                    "active": value.action == "link",
                },
            )
