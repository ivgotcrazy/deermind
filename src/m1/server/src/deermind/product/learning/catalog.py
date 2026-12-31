"""在同一事务中保存课程的事实与查询投影。"""

from uuid import UUID, uuid4

from deermind.abstractions.encoding import canonical_json
from deermind.abstractions.events import (
    EventDraft,
    EventPayload,
    EventRegistration,
    InlineContent,
    ProducerAccess,
    Ref,
)
from deermind.foundation.system.events.store import lock_scope_sequence
from deermind.foundation.system.public.errors import RequestError
from deermind.product.materials.facts import record
from deermind.product.materials.receiving import MaterialReceiving
from deermind.product.public.authentication import SessionView
from deermind.product.public.catalog import (
    CourseRecord,
    CourseRow,
    SaveCourse,
)
from sqlalchemy import text

COURSE = "product.course"


def validate(draft: EventDraft, payload: EventPayload) -> None:
    """按记录类型选择身份字段，核对目录记录编号与事件作用域一致。"""
    if len(payload.records) != 1:
        raise ValueError("Expected one catalog record")
    row = payload.records[0]
    if not isinstance(row.content, InlineContent):
        raise ValueError("Missing catalog record")
    key = "course_id"
    if row.record_id != str(draft.scope_id) or row.content.value[key] != row.record_id:
        raise ValueError("Catalog record identity mismatch")


COURSE_EVENT = EventRegistration(
    "CourseDefinitionSaved",
    1,
    "product",
    "course",
    EventPayload,
    validate,
    {(COURSE, 1): CourseRecord},
)


class Catalog:
    """管理课程目录，沿用教材服务的身份校验和事件存储。"""

    def __init__(self, materials: MaterialReceiving) -> None:
        self.materials = materials

    async def courses(self, domain: UUID | None) -> list[CourseRow]:
        """列出未删除的课程和当前关联教材，可按领域筛选。"""
        async with self.materials.engine.connect() as db:
            rows = await db.execute(
                text("""
                SELECT c.course_id,c.domain_id,c.name,c.remark,c.created_at,c.deleted,b.textbook_id,
                       b.metadata->>'title' AS textbook_title
                FROM product.course c LEFT JOIN (
                    SELECT t.* FROM product.textbook t JOIN product.material_import i
                      USING(import_id)
                    WHERE i.status='active'
                ) b USING(course_id) WHERE NOT c.deleted AND
                (CAST(:domain AS uuid) IS NULL OR c.domain_id=:domain) ORDER BY c.name,c.course_id
            """),
                {"domain": domain},
            )
            return [CourseRow.model_validate(dict(row)) for row in rows.mappings()]

    async def save(self, session: SessionView, cmd: SaveCourse) -> None:
        """校验管理员身份，在同一事务中保存目录变更事件及投影。"""
        principal = self.materials.administrator(session)
        value = CourseRecord(**cmd.model_dump(exclude={"request_id"}))
        scope, key, table, event = "course", cmd.course_id, COURSE, "CourseDefinitionSaved"
        actor = Ref(owner="product", type="account", id=str(principal))
        access = ProducerAccess("product", actor, frozenset({(scope, key)}))
        payload = EventPayload(records=[record(table, key, value)])
        draft = EventDraft(
            uuid4(),
            event,
            1,
            scope,
            key,
            Ref(owner="product", type=scope, id=str(key)),
            payload.model_dump(mode="json"),
            str(cmd.request_id),
        )
        prepared = await self.materials.attachments.prepare(self.materials.events, access, (draft,))
        async with self.materials.engine.begin() as db:
            await self.materials.domain.lock_active_domain(db, cmd.domain_id)
            seq = await lock_scope_sequence(db, scope, key)
            old = (
                (
                    await db.execute(
                        text("SELECT * FROM product.course WHERE course_id=:id FOR UPDATE"),
                        {"id": key},
                    )
                )
                .mappings()
                .first()
            )
            if old and old["domain_id"] != cmd.domain_id:
                raise RequestError(409, "course_domain", "课程所属领域已固定。")
            if old and all(old[k] == v for k, v in value.model_dump().items()):
                return
            if old and old["deleted"] or not old and cmd.deleted:
                raise RequestError(404, "not_found", "课程不存在。")
            if cmd.deleted and await db.scalar(
                text(
                    "SELECT 1 FROM product.textbook t JOIN product.material_import i "
                    "USING(import_id) WHERE t.course_id=:id AND i.status='active'"
                ),
                {"id": key},
            ):
                raise RequestError(409, "course_in_use", "请先处理课程下的教材。")
            if not cmd.deleted and await db.scalar(
                text(
                    "SELECT 1 FROM product.course WHERE domain_id=:domain AND "
                    "name=:name AND course_id<>:id AND NOT deleted"
                ),
                {"domain": cmd.domain_id, "name": cmd.name, "id": key},
            ):
                raise RequestError(409, "name_taken", "本领域已有同名课程。")
            statement = (
                "INSERT INTO product.course "
                "(course_id,domain_id,name,remark,deleted,source_event_id) "
                "SELECT course_id,domain_id,name,remark,deleted,source_event_id FROM "
                "jsonb_populate_record(NULL::product.course,CAST(:body AS jsonb)) "
                "ON CONFLICT(course_id) DO UPDATE SET "
                "name=excluded.name,remark=excluded.remark,deleted=excluded.deleted,source_event_id=excluded.source_event_id"
            )
            (stored,) = await self.materials.events.append(
                db,
                access,
                prepared,
                commit_id=uuid4(),
                correlation_id=cmd.request_id,
                expected_seq={(scope, key): seq},
            )
            await db.execute(
                text(statement),
                {
                    "body": canonical_json(
                        {
                            **value.model_dump(mode="json"),
                            "source_event_id": str(stored.draft.event_id),
                        }
                    )
                },
            )
