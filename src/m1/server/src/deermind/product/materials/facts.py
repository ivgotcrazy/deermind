"""教材收件事实及 Product 自己的投影器。"""

from datetime import datetime
from typing import Literal
from uuid import UUID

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
from deermind.foundation.system.public.errors import Issue
from deermind.product.public.materials import Revision, TextbookRow
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncConnection

RECEIVED = "MaterialReceived"
TEXTBOOK = "product.textbook"
IMPORT = "product.material_import"
SOURCE = "product.material_source"


class MaterialImportFact(FactModel):
    import_id: UUID
    textbook_id: UUID
    status: Literal["active", "deleted"]
    revision: Revision
    source_revision: Revision
    content_revision: int
    created_at: datetime
    updated_at: datetime


# 原件内的物理页和教材印刷页标分别保存，回查按登记的来源编号定位。
class SourcePage(FactModel):
    page_id: UUID
    file_page_index: Revision
    printed_page_label: str | None
    derived_file_ref: Ref | None


class MaterialSourceFact(FactModel):
    source_id: UUID
    import_id: UUID
    file_id: UUID
    original_name: str
    source_order: Revision
    pages: list[SourcePage]
    sha256: str
    created_at: datetime

    def ref(self) -> Ref:
        """用原件来源记录的身份定位教材来源。"""
        return Ref(owner="product", type="material_source", id=str(self.source_id))


class MaterialReceived(EventPayload):
    import_id: UUID
    textbook_id: UUID
    source_refs: list[Ref]
    source_revision: Revision
    failed: list[Issue]


def record(kind: str, identity: UUID, value: FactModel) -> FactRecord:
    """将教材业务快照编码为有类型及版本的内联事件记录。"""
    return FactRecord(
        record_id=str(identity),
        record_type=kind,
        schema_version=1,
        content=InlineContent(storage="inline", value=value.model_dump(mode="json")),
    )


def validate(draft: EventDraft, payload: EventPayload) -> None:
    """核对收件事件中的导入、教材和原件记录与所属作用域一致。"""
    if not isinstance(payload, MaterialReceived) or draft.scope_id != payload.import_id:
        raise ValueError("MaterialReceived belongs to its import")
    imports: list[MaterialImportFact] = []
    textbooks: list[TextbookRow] = []
    sources: list[MaterialSourceFact] = []
    for row in payload.records:
        if not isinstance(row.content, InlineContent):
            raise ValueError("Validation requires complete material records")
        raw = canonical_json(row.content.value)
        if row.record_type == IMPORT:
            imports.append(MaterialImportFact.model_validate_json(raw))
        elif row.record_type == TEXTBOOK:
            textbooks.append(TextbookRow.model_validate_json(raw))
        elif row.record_type == SOURCE:
            sources.append(MaterialSourceFact.model_validate_json(raw))
        else:
            # 未登记的记录类型不能进入教材投影。
            raise ValueError("Unexpected material record")
    if len(imports) != 1 or (not sources and (not textbooks or payload.failed)):
        raise ValueError("Only a new textbook can be registered without files")
    imported = imports[0]
    if (
        draft.owner_ref != Ref(owner="product", type="material_import", id=str(payload.import_id))
        or imported.status != "active"
        or imported.import_id != payload.import_id
        or imported.textbook_id != payload.textbook_id
        or imported.source_revision != payload.source_revision
        or len(textbooks) != (1 if imported.source_revision == 1 else 0)
        or any(
            book.import_id != imported.import_id or book.textbook_id != imported.textbook_id
            for book in textbooks
        )
        or any(source.import_id != imported.import_id for source in sources)
        or [source.ref() for source in sources] != payload.source_refs
    ):
        # owner、状态、归属、修订及来源引用须与记录一致。
        raise ValueError("MaterialReceived records do not match their references")


REGISTRATION = EventRegistration(
    event_type=RECEIVED,
    schema_version=1,
    producer="product",
    scope_kind="material_import",
    payload_model=MaterialReceived,
    record_models={
        (TEXTBOOK, 1): TextbookRow,
        (IMPORT, 1): MaterialImportFact,
        (SOURCE, 1): MaterialSourceFact,
    },
    validate=validate,
)

_IMPORT_COLUMNS = (
    "import_id,textbook_id,status,revision,source_revision,content_revision,"
    "created_at,updated_at,source_event_id"
)


async def project(connection: AsyncConnection, event: StoredEvent) -> None:
    """首次写入导入及教材，之后只推进原件修订和追加来源。"""
    for record_ in event.payload.records:
        if not isinstance(record_.content, InlineContent):
            raise ValueError("Projection requires hydrated records")
        table = record_.record_type
        if table == IMPORT:
            # 导入记录：冲突时推进修订与时间戳。
            statement = (
                f"INSERT INTO product.material_import ({_IMPORT_COLUMNS}) "
                f"SELECT {_IMPORT_COLUMNS} FROM jsonb_populate_record("
                "NULL::product.material_import,CAST(:value AS jsonb)) "
                "ON CONFLICT (import_id) DO UPDATE SET revision=excluded.revision,"
                "source_revision=excluded.source_revision,updated_at=excluded.updated_at,"
                "source_event_id=excluded.source_event_id"
            )
        elif table == TEXTBOOK:
            # 教材记录：首次写入。
            statement = (
                "INSERT INTO product.textbook SELECT * FROM "
                "jsonb_populate_record(NULL::product.textbook,CAST(:value AS jsonb))"
            )
        elif table == SOURCE:
            # 来源页记录：追加写入。
            statement = (
                "INSERT INTO product.material_source SELECT * FROM "
                "jsonb_populate_record(NULL::product.material_source,CAST(:value AS jsonb))"
            )
        else:
            # 投影表类型不在登记范围内。
            raise ValueError("Unknown material projection")
        await connection.execute(
            text(statement),
            {
                "value": canonical_json(
                    {**record_.content.value, "source_event_id": str(event.draft.event_id)}
                )
            },
        )


# 只解除此导入关联的原件并推进来源修订，教材登记仍可继续使用。
class OriginalsRemoved(EventPayload):
    import_id: UUID
    source_ids: list[UUID]


def validate_removal(draft: EventDraft, payload: EventPayload) -> None:
    """核对原件移除事件与导入修订，避免删除范围与记录错配。"""
    if (
        not isinstance(payload, OriginalsRemoved)
        or not payload.source_ids
        or len(payload.records) != 1
    ):
        raise ValueError("Original removal requires the import and its source identities")
    item = payload.records[0]
    if (
        draft.scope_id != payload.import_id
        or item.record_type != IMPORT
        or item.record_id != str(payload.import_id)
        or not isinstance(item.content, InlineContent)
        or item.content.value.get("status") != "active"
    ):
        raise ValueError("Removal must preserve the owning textbook")


REMOVAL = EventRegistration(
    "MaterialOriginalsRemoved",
    1,
    "product",
    "material_import",
    OriginalsRemoved,
    validate_removal,
    {(IMPORT, 1): MaterialImportFact},
)


async def project_removal(db: AsyncConnection, event: StoredEvent) -> None:
    """按原件移除事实更新来源投影及导入修订。"""
    payload = event.payload
    assert isinstance(payload, OriginalsRemoved)
    await project(db, event)
    await db.execute(
        text("DELETE FROM product.material_source WHERE import_id=:id AND source_id=ANY(:sources)"),
        {"id": payload.import_id, "sources": payload.source_ids},
    )
