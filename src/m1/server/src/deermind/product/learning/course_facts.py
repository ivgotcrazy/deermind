"""保存课程与空间采用事实，按事件顺序更新 Product 的查询表。"""

from datetime import date, datetime
from uuid import UUID, uuid4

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
from deermind.foundation.system.public.errors import Issue
from deermind.product.public.courses import CourseCheckCommand, CourseSnapshot, PurposeCheck
from deermind.product.public.learning_targets import TargetRef
from pydantic import JsonValue
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncConnection

CHECKED = "ApplicationChecked"
APPLIED = "CourseApplied"
CREATED = "LearningSpaceCreated"
ADOPTION = "LearningSpaceAdoptionChanged"
TARGET_APPLIED = "LearningTargetApplied"
ENTERED = "LearningSpaceEntered"
DEFERRED = "RetestDeferred"
BADGES_SHOWN = "GrowthBadgesShown"
CHECK = "product.application_check"
BASIS = "product.target_basis"
COURSE = "product.course_application"
SPACE = "product.learning_space"
SPACE_ADOPTION = "product.space_adoption"


# 检查行保存准备时的完整输入和结果；发布阶段按其身份重新核对基线。
class CheckRow(FactModel):
    check_id: UUID
    request_ref: UUID
    base_application_ref: Ref | None
    input: CourseCheckCommand
    proposed_application: CourseSnapshot
    purpose_checks: list[PurposeCheck]
    blockers: list[Issue]
    created_at: datetime


# 规范化目标依据独立于应用版号，相同内容可被多个采用记录引用。
class BasisRow(FactModel):
    basis_id: UUID
    textbook_id: UUID
    target_id: UUID
    normalized_basis: dict[str, JsonValue]
    digest: str
    created_at: datetime


class CourseRow(FactModel):
    application_id: UUID
    textbook_id: UUID
    target_id: UUID
    previous_application_id: UUID | None
    check_ref: UUID
    content_snapshot: CourseSnapshot
    target_basis_ref: UUID
    actor_ref: Ref
    created_at: datetime


class SpaceHead(FactModel):
    space_id: UUID
    student_id: UUID
    textbook_id: UUID
    target_id: UUID
    current_adoption_ref: UUID
    created_at: datetime


# 空间进入后依据该记录定位课程和目标的固定版本。
class AdoptionRow(FactModel):
    use_activity_guides: bool = False
    adoption_id: UUID
    space_id: UUID
    adoption_seq: int
    application_ref: UUID
    target_basis_ref: UUID
    previous_adoption_id: UUID | None
    reason: str
    event_ref: UUID
    created_at: datetime


class ApplicationChecked(EventPayload):
    check_ref: Ref
    textbook_id: UUID
    target_ref: TargetRef
    check_status: str
    request_ref: UUID


class CourseApplied(EventPayload):
    application_ref: Ref
    previous_application_ref: Ref | None
    check_ref: Ref
    textbook_id: UUID
    target_ref: TargetRef
    request_ref: UUID


class LearningSpaceCreated(EventPayload):
    student_id: UUID
    textbook_id: UUID
    target_id: UUID
    adoption_ref: Ref


# 旧采用变更事件仍可回放，其空间绑定来自事件所存的采用记录。
class LearningSpaceAdoptionChanged(EventPayload):
    previous_adoption_ref: Ref
    adoption_ref: Ref
    previous_target_basis_ref: Ref
    target_basis_ref: Ref
    cause_ref: Ref


class LearningTargetApplied(EventPayload):
    adoption_ref: Ref
    application_ref: Ref
    target_basis_ref: Ref
    previous_target_basis_ref: Ref | None
    applied_at: datetime
    cause_ref: Ref


class GrowthBadgesShown(EventPayload):
    badges: list[str]
    request_ref: UUID
    shown_at: datetime


class RetestDeferred(EventPayload):
    day: date
    reminder_id: UUID
    request_ref: UUID


class LearningSpaceEntered(EventPayload):
    adoption_ref: Ref
    application_ref: Ref
    target_basis_ref: Ref
    request_ref: UUID
    created: bool


SHAPES: dict[str, tuple[type[EventPayload], dict[str, type[FactModel]]]] = {
    CHECKED: (ApplicationChecked, {CHECK: CheckRow}),
    APPLIED: (CourseApplied, {BASIS: BasisRow, COURSE: CourseRow}),
    CREATED: (LearningSpaceCreated, {SPACE: SpaceHead, SPACE_ADOPTION: AdoptionRow}),
    ADOPTION: (LearningSpaceAdoptionChanged, {SPACE: SpaceHead, SPACE_ADOPTION: AdoptionRow}),
    TARGET_APPLIED: (LearningTargetApplied, {}),
    ENTERED: (LearningSpaceEntered, {}),
    DEFERRED: (RetestDeferred, {}),
    BADGES_SHOWN: (GrowthBadgesShown, {}),
}


def validate(draft: EventDraft, payload: EventPayload) -> None:
    """依事件类型核对允许的记录组合、采用身份及事件归属。"""
    _, allowed = SHAPES[draft.event_type]
    kinds = {record.record_type for record in payload.records}
    required = allowed.keys() - ({BASIS} if draft.event_type == APPLIED else set())
    if not required <= kinds <= allowed.keys() or len(kinds) != len(payload.records):
        # 记录类型集合须满足事件矩阵，且无重复类型。
        raise ValueError("Course fact records do not match its event type")
    for record in payload.records:
        assert isinstance(record.content, InlineContent)
        value = record.content.value
        if record.record_type in {SPACE, SPACE_ADOPTION} and value["space_id"] != str(
            draft.scope_id
        ):
            raise ValueError("Projection belongs to a different learning space")
        if record.record_type == SPACE_ADOPTION and value["event_ref"] != str(draft.event_id):
            # 采用记录须引用产生它的本事件。
            raise ValueError("Adoption must cite its own fact")


REGISTRATIONS = [
    EventRegistration(
        kind,
        1,
        "product",
        "course_application" if kind in {CHECKED, APPLIED} else "learning_space",
        model,
        validate,
        {(table, 1): shape for table, shape in rows.items()},
    )
    for kind, (model, rows) in SHAPES.items()
]


def ref(kind: str, identity: UUID, revision: int | None = None) -> Ref:
    """构造 Product 业务引用，只有需要固定修订的记录才带修订号。"""
    return Ref(owner="product", type=kind, id=str(identity), revision=revision)


def record(table: str, identity: UUID, row: FactModel) -> FactRecord:
    """将完整快照编码为内联事实记录，投影时按表类型解码。"""
    return FactRecord(
        record_id=str(identity),
        record_type=table,
        schema_version=1,
        content=InlineContent(storage="inline", value=row.model_dump(mode="json")),
    )


def event(
    kind: str,
    scope: tuple[str, UUID],
    owner: Ref,
    body: EventPayload,
    *,
    identity: UUID | None = None,
    request_id: str | None = None,
) -> EventDraft:
    """在指定业务作用域准备课程事件，由调用方统一提交同批事实。"""
    return EventDraft(
        identity or uuid4(), kind, 1, *scope, owner, body.model_dump(mode="json"), request_id
    )


async def project(db: AsyncConnection, saved: StoredEvent) -> None:
    """按同批外键依赖应用课程事实，进入事件只更新空间最近进入时间。"""
    if isinstance(saved.payload, GrowthBadgesShown):
        await db.execute(
            text("""
            INSERT INTO product.badge_notice(space_id,badge,request_ref,shown_at)
            SELECT :scope,badge,:ref,:stamp FROM unnest(CAST(:badges AS text[])) badge
            ON CONFLICT (space_id,badge) DO NOTHING
        """),
            {
                "scope": saved.draft.scope_id,
                "ref": saved.payload.request_ref,
                "stamp": saved.payload.shown_at,
                "badges": saved.payload.badges,
            },
        )
        return
    if isinstance(saved.payload, RetestDeferred):
        await db.execute(
            text("""
            INSERT INTO product.retest_deferral(space_id,day,reminder_id,source_event_id)
            VALUES (:id,:day,:reminder,:event) ON CONFLICT (space_id,day) DO NOTHING
        """),
            {
                "id": saved.draft.scope_id,
                "day": saved.payload.day,
                "reminder": saved.payload.reminder_id,
                "event": saved.draft.event_id,
            },
        )
        return
    if saved.draft.event_type == ENTERED:
        # 进入事件只刷新空间最近进入时间，不写事实行。
        await db.execute(
            text("""
                UPDATE product.learning_space SET last_entered_at=:entered
                WHERE space_id=:id AND (last_entered_at IS NULL OR last_entered_at<:entered)
            """),
            {"id": saved.draft.scope_id, "entered": saved.recorded_at},
        )
        return
    if not saved.payload.records:
        return
    async with application(db, "product.course_views", 1, saved.draft.event_id) as needed:
        if not needed:
            # 事件已投影过，幂等重放跳过。
            return
        # 外键指向同一批次中的记录，先写被引用的行。
        for row in saved.payload.records:
            table = row.record_type
            assert isinstance(row.content, InlineContent)
            body = {**row.content.value, "source_event_id": str(saved.draft.event_id)}
            sql = (
                f"INSERT INTO {table} SELECT * FROM "
                f"jsonb_populate_record(NULL::{table},CAST(:body AS jsonb))"
            )
            if table == SPACE_ADOPTION:
                body.setdefault("use_activity_guides", False)
            if table == SPACE:
                # 空间头需回填当前采用记录对应的应用引用。
                # 回放旧采用事件时恢复事件登记的空间绑定。
                adoption = next(
                    record
                    for record in saved.payload.records
                    if record.record_type == SPACE_ADOPTION
                    and record.record_id == body["current_adoption_ref"]
                )
                assert isinstance(adoption.content, InlineContent)
                body["application_ref"] = adoption.content.value["application_ref"]
                sql += (
                    " ON CONFLICT(space_id) DO UPDATE "
                    "SET current_adoption_ref=EXCLUDED.current_adoption_ref,"
                    "application_ref=EXCLUDED.application_ref,"
                    "source_event_id=EXCLUDED.source_event_id"
                )
            if table == COURSE:
                previous = body["previous_application_id"]
                revision = 1
                if previous is not None:
                    # 修订版本号接前一应用版本递增。
                    parent = await db.scalar(
                        text(
                            "SELECT revision FROM product.course_application "
                            "WHERE application_id=:id"
                        ),
                        {"id": previous},
                    )
                    if not isinstance(parent, int):
                        raise ValueError("The previous course version is missing")
                    revision = parent + 1
                body["revision"] = revision
            await db.execute(text(sql), {"body": canonical_json(body)})
            if table == COURSE:
                # 同步刷新教材-目标维度的当前应用头。
                await db.execute(
                    text(
                        "INSERT INTO product.application_head "
                        "SELECT textbook_id,target_id,application_id,revision FROM "
                        "product.course_application "
                        "WHERE application_id=:id ON CONFLICT(textbook_id,target_id) DO UPDATE "
                        "SET current_application_ref=EXCLUDED.current_application_ref,"
                        "revision=EXCLUDED.revision"
                    ),
                    {"id": UUID(row.record_id)},
                )
