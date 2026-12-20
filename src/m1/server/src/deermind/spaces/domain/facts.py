"""领域定义保存的事件正文和固定版本记录。"""

from datetime import datetime, timedelta
from typing import Literal
from uuid import UUID

from pydantic import field_validator

from deermind.abstractions.encoding import canonical_json
from deermind.abstractions.events import (
    EventDraft,
    EventPayload,
    EventRegistration,
    FactModel,
    InlineContent,
    Ref,
)
from deermind.spaces.domain.public import (
    DefinitionContent,
    DomainDefinition,
    DomainRef,
    KnowledgeComponent,
    MemberRef,
    NonBlank,
    SolutionDefinition,
    TaskDefinition,
    Version,
)

EVENT_TYPE = "DomainDefinitionSaved"
RECORD_TYPE = "domain.object_version"
RECORD_ID = "version"


class DomainVersion(FactModel):
    """事件中完整的 object_version v1 记录，生成投影时补来源事件。"""

    object_id: UUID
    version: Version
    content_schema_version: Literal[1]
    content: DefinitionContent
    is_deleted: bool
    created_at: datetime
    created_by: Ref
    change_note: NonBlank

    @field_validator("created_at")
    @classmethod
    def utc_time(cls, value: datetime) -> datetime:
        """拒绝带非零 UTC 偏移的领域版本时间戳。"""
        if value.utcoffset() != timedelta(0):
            # 领域版本时间戳统一存 UTC，禁止带本地时区偏移。
            raise ValueError("Domain version timestamps must be UTC")
        return value


class LegacyDomainRef(DomainRef):
    """仅用于读取早期领域根的历史事件。"""

    version: Version


type StoredRef = LegacyDomainRef | MemberRef


class DomainSaved(EventPayload):
    source_edition_id: UUID | None = None
    object_ref: StoredRef
    previous_ref: StoredRef | None
    action: Literal["create", "update", "soft_delete"]
    request_ref: UUID


def version_ref(object_ref: StoredRef) -> Ref:
    """保留对象种类、身份与版本，构造指向领域固定修订的跨模块引用。"""
    return Ref(
        owner="domain",
        type=object_ref.kind,
        id=str(object_ref.object_id),
        version=object_ref.version,
    )


def version_content(payload: EventPayload) -> DomainVersion:
    """验证正文和版本投影使用同一固定记录。"""
    if not isinstance(payload, DomainSaved) or len(payload.records) != 1:
        # 保存事件须只含一条版本记录。
        raise ValueError("Domain save must contain one version record")
    record = payload.records[0]
    if (
        record.record_type != RECORD_TYPE
        or record.record_id != RECORD_ID
        or record.schema_version != 1
        or not isinstance(record.content, InlineContent)
    ):
        raise ValueError("Invalid domain version record")
    value = DomainVersion.model_validate_json(canonical_json(record.content.value))
    if (
        value.object_id != payload.object_ref.object_id
        or value.version != payload.object_ref.version
    ):
        # 记录内对象身份/版本须与事件引用一致。
        raise ValueError("Domain object identity or version mismatch")
    return value


def validate_saved(draft: EventDraft, payload: EventPayload) -> None:
    """对照动作核对对象种类、版本记录、前序引用及软删除标志。"""
    if not isinstance(payload, DomainSaved):
        raise ValueError("Invalid domain save payload")
    value = version_content(payload)
    ref = payload.object_ref
    if draft.owner_ref != version_ref(ref):
        # 事件归属须与对象版本引用一致。
        raise ValueError("Domain save does not match its scope or owner")
    if isinstance(ref, DomainRef):
        # 根 Domain 定义：内容类型、作用域与创建动作须匹配。
        if (
            not isinstance(value.content, DomainDefinition)
            or draft.scope_id != ref.object_id
            or payload.action not in {"create", "soft_delete"}
        ):
            raise ValueError("Invalid Domain root definition")
    elif draft.scope_id == ref.object_id or not isinstance(
        value.content,
        {"kc": KnowledgeComponent, "task": TaskDefinition, "solution": SolutionDefinition}[
            ref.kind
        ],
    ):
        # 成员定义不得挂在根作用域下，且内容类型须与种类匹配。
        raise ValueError("Invalid member definition")

    previous = payload.previous_ref
    if payload.action == "create":
        if previous is not None or ref.version != 1:
            # 新建必须无前版本且从 v1 起。
            raise ValueError("A new definition must start at version one")
    elif (
        previous is None
        or previous.kind != ref.kind
        or previous.object_id != ref.object_id
        or previous.version != ref.version - 1
    ):
        # 修订必须接在同一对象的前一版本之后。
        raise ValueError("A revision must append to its previous version")
    if value.is_deleted != (payload.action == "soft_delete"):
        # 动作与软删状态必须一致。
        raise ValueError("The definition action and deletion state disagree")


DOMAIN_SAVED = EventRegistration(
    event_type=EVENT_TYPE,
    schema_version=1,
    producer="domain",
    scope_kind="domain",
    payload_model=DomainSaved,
    validate=validate_saved,
    record_models={(RECORD_TYPE, 1): DomainVersion},
)


class DirectoryEntry(FactModel):
    """目录事实只记录创建与移除，领域成员继续使用固定版本。"""

    domain_id: UUID
    definition: DomainDefinition
    created_at: datetime
    deleted: bool
    change_note: NonBlank


def directory_record(payload: EventPayload) -> DirectoryEntry:
    if len(payload.records) != 1 or not isinstance(payload.records[0].content, InlineContent):
        raise ValueError("Missing directory record")
    return DirectoryEntry.model_validate_json(canonical_json(payload.records[0].content.value))


def validate_directory(draft: EventDraft, payload: EventPayload) -> None:
    entry = directory_record(payload)
    if (
        entry.domain_id != draft.scope_id
        or payload.records[0].record_id != str(entry.domain_id)
        or draft.owner_ref != Ref(owner="domain", type="domain", id=str(entry.domain_id))
    ):
        raise ValueError("Invalid directory identity")


DIRECTORY_SAVED = EventRegistration(
    "DomainDirectorySaved",
    1,
    "domain",
    "domain",
    EventPayload,
    validate_directory,
    {("domain.directory", 1): DirectoryEntry},
)
