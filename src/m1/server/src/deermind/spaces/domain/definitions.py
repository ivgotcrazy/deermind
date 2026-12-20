"""领域、知识成分及其固定版本的读写。"""

from collections.abc import Awaitable, Callable
from datetime import datetime
from hashlib import sha256
from uuid import UUID, uuid4

from sqlalchemy import text
from sqlalchemy.engine import RowMapping
from sqlalchemy.ext.asyncio import AsyncConnection, AsyncEngine

from deermind.abstractions.encoding import canonical_json
from deermind.abstractions.event_reading import EventPartRef
from deermind.abstractions.events import (
    EventDraft,
    EventPayload,
    FactRecord,
    InlineContent,
    ProducerAccess,
    Ref,
    StoredEvent,
)
from deermind.foundation.system.events.attachments import FactAttachments
from deermind.foundation.system.events.query import EventReader
from deermind.foundation.system.events.store import EventStore, lock_scope_sequence
from deermind.foundation.system.projections.receipts import application
from deermind.foundation.system.public.errors import RequestError
from deermind.foundation.system.public.receipts import ReceiptQuery, ReceiptView
from deermind.product.public.authentication import SessionView
from deermind.product.public.item_bank_sources import CourseBankSources
from deermind.spaces.domain.facts import (
    EVENT_TYPE,
    RECORD_ID,
    RECORD_TYPE,
    DirectoryEntry,
    DomainSaved,
    DomainVersion,
    directory_record,
    version_content,
    version_ref,
)
from deermind.spaces.domain.item_bank.service import CourseItemBank
from deermind.spaces.domain.kc_paths import KCTestPaths, read_task_paths
from deermind.spaces.domain.public import (
    SAVE_ACTION,
    BankTaskAssignment,
    ConfirmKCPathRequest,
    ConfirmKCPathResponse,
    ConfirmKCPathResult,
    CreateDomainRequest,
    CreateDomainResponse,
    CreateDomainResult,
    CreateKnowledgeRequest,
    CreateSolutionRequest,
    CreateTaskRequest,
    DefinitionContent,
    DeleteDomainRequest,
    DeleteKnowledgeRequest,
    DeleteSolutionRequest,
    DeleteTaskRequest,
    DomainContentRef,
    DomainDefinition,
    DomainDetail,
    DomainList,
    DomainRef,
    DomainRow,
    DomainView,
    KnowledgeComponent,
    KnowledgeContentRef,
    KnowledgeDetail,
    KnowledgeRef,
    KnowledgeView,
    MemberKind,
    MemberList,
    MemberRef,
    MemberRow,
    ObjectDetail,
    ObjectRef,
    Prerequisite,
    SaveKnowledgeResult,
    SaveRequest,
    SaveResult,
    SaveSolutionResult,
    SaveTaskResult,
    SolutionContentRef,
    SolutionDefinition,
    SolutionDetail,
    SolutionRef,
    SolutionView,
    TaskContentRef,
    TaskDefinition,
    TaskDependencies,
    TaskDetail,
    TaskRef,
    TaskView,
    UpdateKnowledgeRequest,
    UpdateSolutionRequest,
    UpdateTaskRequest,
    solution_gaps,
    task_gaps,
)
from deermind.spaces.domain.relationships import (
    apply_references,
    method_knowledge,
    relationship_error,
    validate_relationships,
    validate_teaching_members,
)

_RECEIPT = text(
    "SELECT r.receipt_id,r.input_hash,r.normalized_input,r.state,r.result_ref,v.content "
    "FROM domain.command_receipt r LEFT JOIN domain.object_version v "
    "ON r.result_ref->>'type' IN ('task','solution') "
    "AND v.object_id=CAST(r.result_ref->>'id' AS uuid) "
    "AND v.version=CAST(r.result_ref->>'version' AS bigint) "
    "WHERE r.principal_id=:principal AND r.action=:action "
    "AND r.scope_id=:scope AND r.request_id=:request_id"
)
_ROOT = (
    "SELECT i.catalog_revision FROM domain.object_identity i "
    "JOIN domain.directory v USING(object_id) "
    "WHERE i.object_id=:id AND i.kind='domain' AND NOT v.is_deleted"
)
_VERSION = text(
    "SELECT i.kind,i.domain_id,v.version,v.source_event_id,head.is_deleted "
    "FROM domain.object_identity i "
    "JOIN domain.object_version head ON (head.object_id,head.version)=(i.object_id,i.head_version) "
    "JOIN domain.object_version v ON v.object_id=i.object_id "
    "AND v.version=COALESCE(CAST(:version AS bigint),i.head_version) "
    "WHERE i.object_id=:id AND i.kind IN ('domain','kc','task','solution') "
    "AND (CAST(:version AS bigint) IS NOT NULL OR NOT head.is_deleted)"
)


def administrator(session: SessionView) -> UUID:
    """从当前会话取管理员账号，普通学生不能访问此管理入口。"""
    if session.account.role != "admin":
        # 领域读写仅限管理员账号。
        raise RequestError(403, "forbidden", "当前账号无领域管理权限。")
    return session.account.account_id


def receipt_key(principal_id: UUID, request_id: str) -> dict[str, str]:
    """将发起人、领域定义写入用途及请求编号组成收据查询键。"""
    return {
        "principal": canonical_json(["product", "account", str(principal_id)]),
        "action": SAVE_ACTION,
        "scope": str(principal_id),
        "request_id": request_id,
    }


def save_result(ref: ObjectRef, content: DefinitionContent | None = None) -> SaveResult:
    """按固定对象种类返回内容引用，任务和解法还保留缺口。"""
    if isinstance(ref, KnowledgeRef):
        # KC 结果不带内容缺口。
        return SaveKnowledgeResult(object_ref=ref, content_ref=KnowledgeContentRef(object_ref=ref))
    if isinstance(ref, TaskRef):
        if not isinstance(content, TaskDefinition):
            raise RuntimeError("A Task receipt must reference its fixed definition")
        # 任务结果附任务字段缺口。
        return SaveTaskResult(
            object_ref=ref, content_ref=TaskContentRef(object_ref=ref), gaps=task_gaps(content)
        )
    if isinstance(ref, SolutionRef):
        if not isinstance(content, SolutionDefinition):
            raise RuntimeError("A Solution receipt must reference its fixed definition")
        # 解法结果附解法字段缺口。
        return SaveSolutionResult(
            object_ref=ref,
            content_ref=SolutionContentRef(object_ref=ref),
            gaps=solution_gaps(content),
        )
    return CreateDomainResult(object_ref=ref, content_ref=DomainContentRef(object_ref=ref))


def saved_response(row: RowMapping) -> CreateDomainResponse:
    """从已完成的领域收据还原原始对象引用及内容缺口。"""
    if row["state"] != "completed":
        raise RuntimeError("A domain save receipt must be committed with its result")
    saved = Ref.model_validate(row["result_ref"])
    content = None
    if saved.owner == "domain" and saved.type == "domain":
        ref = DomainRef(object_id=UUID(saved.id))
    elif saved.owner == "domain" and saved.type == "kc" and saved.version is not None:
        ref = KnowledgeRef(kind="kc", object_id=UUID(saved.id), version=saved.version)
    elif saved.owner == "domain" and saved.type == "task" and saved.version is not None:
        ref = TaskRef(kind="task", object_id=UUID(saved.id), version=saved.version)
        content = TaskDefinition.model_validate(row["content"])
    elif saved.owner == "domain" and saved.type == "solution" and saved.version is not None:
        ref = SolutionRef(kind="solution", object_id=UUID(saved.id), version=saved.version)
        content = SolutionDefinition.model_validate(row["content"])
    else:
        # 回执结果引用不在允许的版本类型内。
        raise RuntimeError("A domain receipt must reference a saved definition version")
    return CreateDomainResponse(request_ref=row["receipt_id"], result=save_result(ref, content))


def replay(row: RowMapping, body: str, digest: str) -> CreateDomainResponse:
    """核对规范化输入及摘要后回放原响应，拒绝同键异义。"""
    if row["input_hash"] != digest or canonical_json(row["normalized_input"]) != body:
        # 幂等键对应不同输入，冲突。
        raise RequestError(409, "request_conflict", "请求编号已用于其他内容。")
    return saved_response(row)


async def project_directory(
    connection: AsyncConnection, entry: DirectoryEntry, event_id: UUID
) -> None:
    """领域目录按 ID 唯一，删除保留原创建时间及其他对象的引用。"""
    if entry.deleted:
        await connection.execute(
            text(
                "UPDATE domain.directory SET is_deleted=true,source_event_id=:event "
                "WHERE object_id=:id"
            ),
            {"id": entry.domain_id, "event": event_id},
        )
        return
    await connection.execute(
        text(
            "INSERT INTO domain.object_identity (object_id,kind,catalog_revision) "
            "VALUES (:id,'domain',1)"
        ),
        {"id": entry.domain_id},
    )
    await connection.execute(
        text(
            "INSERT INTO domain.directory(object_id,content,created_at,is_deleted,source_event_id) "
            "VALUES (:id,CAST(:content AS jsonb),:created,false,:event)"
        ),
        {
            "id": entry.domain_id,
            "content": entry.definition.model_dump_json(),
            "created": entry.created_at,
            "event": event_id,
        },
    )


async def apply_domain_event(connection: AsyncConnection, event: StoredEvent) -> None:
    """由事实追加版本，推进对应对象的头和所属领域的目录。"""
    if event.draft.event_type == "DomainDirectorySaved":
        entry = directory_record(event.payload)
        async with application(connection, "domain.directory", 1, event.draft.event_id) as apply:
            if apply:
                await project_directory(connection, entry, event.draft.event_id)
        return
    value = version_content(event.payload)
    assert isinstance(event.payload, DomainSaved)
    ref = event.payload.object_ref
    root = isinstance(ref, DomainRef)
    async with application(connection, "domain.definitions.v1", 1, event.draft.event_id) as apply:
        if not apply:
            # 已被回执投影处理过，跳过落表。
            return
        if root:
            # 历史事件重建时同样只投影到领域目录。
            assert isinstance(value.content, DomainDefinition)
            await project_directory(
                connection,
                DirectoryEntry(
                    domain_id=value.object_id,
                    definition=value.content,
                    created_at=value.created_at,
                    deleted=value.is_deleted,
                    change_note=value.change_note,
                ),
                event.draft.event_id,
            )
            return
        if event.payload.action == "create":
            # 新建先写身份记录；修订复用既有身份。
            await connection.execute(
                text(
                    "INSERT INTO domain.object_identity "
                    "(object_id,kind,domain_id,head_version,catalog_revision,source_edition_id) "
                    "VALUES (:id,:kind,:domain_id,1,:catalog,:edition)"
                ),
                {
                    "id": value.object_id,
                    "kind": ref.kind,
                    "domain_id": event.draft.scope_id,
                    "catalog": None,
                    "edition": event.payload.source_edition_id,
                },
            )
        await connection.execute(
            text(
                "INSERT INTO domain.object_version "
                "(object_id,version,content_schema_version,content,is_deleted,created_at,"
                "created_by,change_note,source_event_id) VALUES "
                "(:id,:version,:schema,CAST(:content AS jsonb),:deleted,:created_at,"
                "CAST(:created_by AS jsonb),:note,:event_id)"
            ),
            {
                "id": value.object_id,
                "version": value.version,
                "schema": value.content_schema_version,
                "content": value.content.model_dump_json(),
                "deleted": value.is_deleted,
                "created_at": value.created_at,
                "created_by": value.created_by.model_dump_json(),
                "note": value.change_note,
                "event_id": event.draft.event_id,
            },
        )
        if event.payload.action != "create":
            # 修订/删除把身份头版本推进到新版本。
            await connection.execute(
                text("UPDATE domain.object_identity SET head_version=:version WHERE object_id=:id"),
                {"id": ref.object_id, "version": ref.version},
            )
        # 成员对象：重放引用关系，并推进所属领域目录修订号。
        await apply_references(connection, ref, value.content)
        await connection.execute(
            text(
                "UPDATE domain.object_identity SET catalog_revision=catalog_revision+1 "
                "WHERE object_id=:id"
            ),
            {"id": event.draft.scope_id},
        )


class DomainDefinitions:
    """围绕领域边界提供管理端所需的最小读写服务。"""

    def __init__(
        self,
        engine: AsyncEngine,
        events: EventStore,
        reader: EventReader,
        attachments: FactAttachments,
        require_empty_domain: Callable[[AsyncConnection, UUID], Awaitable[None]],
        bank_sources: CourseBankSources[AsyncConnection],
    ) -> None:
        self.require_empty_domain = require_empty_domain
        self.engine = engine
        self.events = events
        self.reader = reader
        self.attachments = attachments
        self.kc_paths = KCTestPaths(engine, events, attachments)
        self.bank = CourseItemBank(engine, events, attachments, bank_sources)

    async def check_draft_item_links(
        self,
        db: AsyncConnection,
        course_id: UUID,
        assignments: list[BankTaskAssignment],
    ) -> None:
        """编辑草稿时先检查课程边界，不写入供题关联。"""
        await self.bank.check_draft_item_links(db, course_id, assignments)

    async def collect_textbook_items(
        self, db: AsyncConnection, course: UUID, actor: Ref, request: UUID, tree: UUID
    ) -> list[UUID]:
        """使用教材发布事务和操作者记录本课程原题。"""
        return (await self.bank.collect_textbook_items(db, course, actor, request, tree)).item_ids

    async def publish_item_links(
        self,
        db: AsyncConnection,
        course_id: UUID,
        actor: Ref,
        request: UUID,
        tasks: dict[str, TaskRef],
        assignments: list[BankTaskAssignment],
    ) -> None:
        """课程模型发布调用此端口，在同一事务内确认固定题目能覆盖每个任务。"""
        await self.bank.publish_item_links(db, course_id, actor, request, tasks, assignments)

    async def lock_active_domain(self, connection: AsyncConnection, domain_id: UUID) -> None:
        """锁住所属领域并确认仍有效，调用方在同一事务中继续写入。"""
        identity = await connection.scalar(
            text(
                "SELECT object_id FROM domain.object_identity WHERE object_id=:id AND "
                "kind='domain' FOR UPDATE"
            ),
            {"id": domain_id},
        )
        if identity is None or await connection.scalar(text(_ROOT), {"id": domain_id}) is None:
            raise RequestError(409, "invalid_reference", "该领域已删除或不存在。")

    async def publish_members(
        self,
        db: AsyncConnection,
        domain: UUID,
        actor: Ref,
        request: UUID,
        edition: UUID,
        members: list[tuple[MemberRef, DefinitionContent]],
        paths: list[ConfirmKCPathRequest],
    ) -> None:
        """在教材版本的事务中按依赖顺序发布领域成员。"""
        validate_teaching_members(members)
        await self.lock_active_domain(db, domain)
        now = await db.scalar(text("SELECT clock_timestamp()"))
        scope = ("domain", domain)
        access = ProducerAccess("domain", actor, frozenset({scope}))
        for ref, content in members:
            value = DomainVersion(
                object_id=ref.object_id,
                version=ref.version,
                content_schema_version=1,
                content=content,
                is_deleted=False,
                created_at=now,
                created_by=actor,
                change_note="发布课程领域模型",
            )
            payload = DomainSaved(
                source_edition_id=edition,
                object_ref=ref,
                previous_ref=None,
                action="create",
                request_ref=request,
                records=[
                    FactRecord(
                        record_id=RECORD_ID,
                        record_type=RECORD_TYPE,
                        schema_version=1,
                        content=InlineContent(
                            storage="inline", value=value.model_dump(mode="json")
                        ),
                    )
                ],
            )
            draft = EventDraft(
                uuid4(),
                EVENT_TYPE,
                1,
                *scope,
                version_ref(ref),
                payload.model_dump(mode="json"),
                str(request),
            )
            prepared = await self.attachments.prepare(self.events, access, (draft,))
            seq = await lock_scope_sequence(db, *scope)
            (event,) = await self.events.append(
                db,
                access,
                prepared,
                commit_id=uuid4(),
                correlation_id=request,
                expected_seq={scope: seq},
            )
            await apply_domain_event(db, event)

        # 直接检验路径要引用本批成员，等成员事实和索引全部就绪后再登记。
        for path in paths:
            await self.kc_paths.publish_in_transaction(db, domain, actor, request, path)

    async def list_domains(self, session: SessionView) -> DomainList:
        """在管理员会话下列出领域目录。"""
        administrator(session)
        async with self.engine.connect() as connection:
            rows = (
                (
                    await connection.execute(
                        text(
                            "SELECT object_id,created_at,content->>'name' AS name,"
                            "coalesce(content->>'remark','') AS remark,is_deleted,source_event_id "
                            "FROM domain.directory WHERE NOT is_deleted "
                            "ORDER BY created_at,object_id"
                        )
                    )
                )
                .mappings()
                .all()
            )
        return DomainList(
            items=[
                DomainRow(
                    object_ref=DomainRef(object_id=row["object_id"]),
                    created_at=row["created_at"],
                    remark=row["remark"],
                    name=row["name"],
                    is_deleted=row["is_deleted"],
                    source_event_id=row["source_event_id"],
                )
                for row in rows
            ]
        )

    async def list_members(
        self,
        session: SessionView,
        domain_id: UUID,
        name: str,
        cursor: str | None,
        limit: int,
        kinds: list[MemberKind] | None,
    ) -> MemberList:
        """将领域目录修订与筛选共同绑定到读令牌，避免续页跨版本。"""
        actor = administrator(session)
        name = name.strip()
        selected = sorted(set(kinds or ["kc", "task", "solution"]))
        async with self.engine.begin() as connection:
            # 目录基准和列表来自同一快照；后续页不跨目录修订混读。
            await connection.execute(text("SET TRANSACTION ISOLATION LEVEL REPEATABLE READ"))
            catalog = await connection.scalar(text(_ROOT), {"id": domain_id})
            if catalog is None:
                # 领域不存在或已删除。
                raise RequestError(404, "not_found", "找不到指定领域。")
            token = sha256(
                canonical_json([str(actor), str(domain_id), name, selected, catalog]).encode()
            ).hexdigest()
            after = None
            if cursor is not None:
                prefix, _, position = cursor.partition(".")
                try:
                    after = UUID(position)
                except ValueError as error:
                    raise RequestError(400, "invalid_request", "续页位置无效。") from error
                if prefix != token:
                    # 目录修订或筛选条件已变，旧游标失效。
                    raise RequestError(409, "read_range_changed", "领域目录已变化，请重新读取。")
            rows = (
                (
                    await connection.execute(
                        text(
                            "SELECT i.kind,i.object_id,v.version,v.content->>'name' AS name,"
                            "v.source_event_id "
                            "FROM domain.object_identity i JOIN domain.object_version v "
                            "ON (v.object_id,v.version)=(i.object_id,i.head_version) "
                            "WHERE i.domain_id=:domain AND i.kind=ANY(CAST(:kinds AS text[])) "
                            "AND NOT v.is_deleted "
                            "AND strpos(lower(v.content->>'name'),lower(:name))>0 "
                            "AND (CAST(:after AS uuid) IS NULL OR i.object_id>:after) "
                            "ORDER BY i.object_id LIMIT :limit"
                        ),
                        {
                            "domain": domain_id,
                            "name": name,
                            "after": after,
                            "kinds": selected,
                            "limit": limit + 1,
                        },
                    )
                )
                .mappings()
                .all()
            )
        return MemberList(
            items=[
                MemberRow(
                    object_ref={"task": TaskRef, "kc": KnowledgeRef, "solution": SolutionRef}[
                        row["kind"]
                    ].model_validate(
                        {
                            "kind": row["kind"],
                            "object_id": row["object_id"],
                            "version": row["version"],
                        }
                    ),
                    name=row["name"],
                    is_deleted=False,
                    source_event_id=row["source_event_id"],
                )
                for row in rows[:limit]
            ],
            # 多拉一行判断是否还有下一页。
            next_cursor=f"{token}.{rows[limit - 1]['object_id']}" if len(rows) > limit else None,
            read_token=token,
        )

    async def read_object(
        self,
        session: SessionView,
        domain_id: UUID,
        object_id: UUID,
        version: int | None = None,
    ) -> ObjectDetail:
        """按所属领域与指定版本定位对象，回读正式内容及其依据。"""
        administrator(session)
        async with self.engine.connect() as connection:
            if object_id == domain_id:
                if version is not None:
                    raise RequestError(400, "invalid_reference", "领域按 ID 读取，无需指定版本。")
                directory = (
                    (
                        await connection.execute(
                            text(
                                "SELECT * FROM domain.directory "
                                "WHERE object_id=:id AND NOT is_deleted"
                            ),
                            {"id": object_id},
                        )
                    )
                    .mappings()
                    .one_or_none()
                )
                if not directory:
                    raise RequestError(404, "not_found", "找不到该领域。")
                root_ref = DomainRef(object_id=object_id)
                return DomainDetail(
                    object=DomainView(
                        object_ref=root_ref,
                        created_at=directory["created_at"],
                        content=DomainDefinition.model_validate_json(
                            canonical_json(directory["content"])
                        ),
                        content_ref=DomainContentRef(object_ref=root_ref),
                        is_identity_deleted=False,
                        source_event_id=directory["source_event_id"],
                    )
                )
            row = await self._version_row(connection, object_id, version)
        owner = object_id if row["kind"] == "domain" else row["domain_id"]
        if owner != domain_id:
            # 对象不属于所查领域，按未找到处理。
            raise RequestError(404, "not_found", "找不到指定领域对象或版本。")
        value = await self._read_version(row, owner, object_id)
        if row["kind"] == "solution":
            # 解法视图附解法缺口。
            if not isinstance(value.content, SolutionDefinition):
                raise RuntimeError("A Solution must reference its own content model")
            solution_ref = SolutionRef(kind="solution", object_id=object_id, version=value.version)
            return SolutionDetail(
                object=SolutionView(
                    object_ref=solution_ref,
                    content=value.content,
                    content_ref=SolutionContentRef(object_ref=solution_ref),
                    is_identity_deleted=row["is_deleted"],
                    source_event_id=row["source_event_id"],
                    gaps=solution_gaps(value.content),
                )
            )
        if row["kind"] == "task":
            # 任务视图附任务缺口。
            if not isinstance(value.content, TaskDefinition):
                raise RuntimeError("A Task must reference its own content model")
            task_ref = TaskRef(kind="task", object_id=value.object_id, version=value.version)
            return TaskDetail(
                object=TaskView(
                    object_ref=task_ref,
                    content=value.content,
                    content_ref=TaskContentRef(object_ref=task_ref),
                    is_identity_deleted=row["is_deleted"],
                    source_event_id=row["source_event_id"],
                    gaps=task_gaps(value.content),
                )
            )
        if row["kind"] == "kc":
            # 知识成分视图。
            if not isinstance(value.content, KnowledgeComponent):
                raise RuntimeError("A knowledge component must reference its own content model")
            ref = KnowledgeRef(kind="kc", object_id=value.object_id, version=value.version)
            return KnowledgeDetail(
                object=KnowledgeView(
                    object_ref=ref,
                    content=value.content,
                    content_ref=KnowledgeContentRef(object_ref=ref),
                    is_identity_deleted=row["is_deleted"],
                    source_event_id=row["source_event_id"],
                )
            )
        raise RuntimeError("Unknown domain member")

    async def _version_row(
        self, connection: AsyncConnection, object_id: UUID, version: int | None
    ) -> RowMapping:
        row = (
            (await connection.execute(_VERSION, {"id": object_id, "version": version}))
            .mappings()
            .one_or_none()
        )
        if row is None:
            # 对象或指定版本不存在、已删或跨领域。
            raise RequestError(404, "not_found", "找不到指定领域对象或版本。")
        return row

    async def _read_version(
        self, row: RowMapping, domain_id: UUID, object_id: UUID
    ) -> DomainVersion:
        event_id: UUID = row["source_event_id"]
        facts = await self.reader.read_facts(
            "domain",
            domain_id,
            event_id,
            refs=[EventPartRef(event_id=event_id, record_id=RECORD_ID, path="")],
            expected_event_type=EVENT_TYPE,
            schema_version=1,
        )
        items = facts["items"]
        if not isinstance(items, list) or len(items) != 1 or not isinstance(items[0], dict):
            raise RuntimeError("A domain version must load exactly one fact record")
        value = DomainVersion.model_validate_json(canonical_json(items[0]["content"]))
        if (value.object_id, value.version) != (object_id, row["version"]):
            # 投影指向的事实与所查版本不一致，防止版本错位。
            raise RuntimeError("The domain version projection points to a different fact")
        return value

    async def read_dependencies(
        self,
        session: SessionView,
        domain_id: UUID,
        task_id: UUID,
        version: int,
        solution_ids: list[UUID] | None,
    ) -> TaskDependencies:
        """在固定任务的直接方法范围内展开知识来源与先导任务。"""
        detail = await self.read_object(session, domain_id, task_id, version)
        if not isinstance(detail, TaskDetail):
            # 所查对象不是任务版本。
            raise RequestError(404, "not_found", "找不到指定任务版本。")
        task = detail.object
        methods = task.content.method_refs
        if solution_ids is not None:
            # 指定方法子集：必须全部属于本任务直接采用的方法。
            chosen = set(solution_ids)
            if not chosen.issubset(ref.object_id for ref in methods):
                raise relationship_error("/solution_ids", "只能查询本任务版本直接采用的方法。")
            methods = [ref for ref in methods if ref.object_id in chosen]
        selected = {(ref.object_id, ref.version) for ref in methods}
        prerequisites: list[Prerequisite] = []
        for link in task.content.prerequisites:
            if link.applies_to == "all":
                # 全任务生效的先导条件直接保留。
                prerequisites.append(link)
                continue
            applicable = [
                ref for ref in link.method_refs if (ref.object_id, ref.version) in selected
            ]
            if applicable:
                # 方法限定的先导条件，只保留本次所选方法对应的部分。
                prerequisites.append(link.model_copy(update={"method_refs": applicable}))
        async with self.engine.connect() as connection:
            kc_refs, sources = await method_knowledge(connection, methods)
            if task.content.knowledge_ref and task.content.knowledge_ref not in kc_refs:
                kc_refs.append(task.content.knowledge_ref)
            paths = await read_task_paths(connection, task.object_ref, methods)
        return TaskDependencies(
            task_ref=task.object_ref,
            method_refs=methods,
            kc_refs=kc_refs,
            kc_sources=sources,
            prerequisites=prerequisites,
            gaps=task.gaps,
            kc_test_paths=paths,
        )

    async def confirm_kc_path(
        self, session: SessionView, domain_id: UUID, body: ConfirmKCPathRequest
    ) -> ConfirmKCPathResponse:
        """以当前管理员身份提交固定 KC、任务与解法的直接检验依据。"""
        return await self.kc_paths.confirm(administrator(session), domain_id, body)

    async def read_path_receipt(
        self, principal_id: UUID, session_id: UUID, query: ReceiptQuery
    ) -> ReceiptView[ConfirmKCPathResult]:
        """用原操作人和查询范围读回路径确认或不足的结果。"""
        return await self.kc_paths.read_receipt(principal_id, query)

    async def save_definition(
        self, session: SessionView, body: SaveRequest
    ) -> CreateDomainResponse:
        """先准备固定正文，再在所属领域锁内复核关系、期望版本和原收据。"""
        actor_id = administrator(session)
        key = receipt_key(actor_id, body.request_id)
        request = body.model_dump(mode="json", exclude={"request_id"})
        if isinstance(body, CreateDomainRequest) and not body.definition.remark:
            request["definition"].pop("remark", None)
        if isinstance(body, CreateTaskRequest | UpdateTaskRequest):
            if body.definition.assessment_basis == "methods":
                # 发布新合同前登记的通用任务收据没有此字段。
                request["definition"].pop("assessment_basis", None)
            for field in ("method_refs", "prerequisites"):
                if request["definition"][field] == []:
                    # 空关系字段剔除后参与指纹计算，保证新旧请求等价可重放。
                    del request["definition"][field]
        normalized = canonical_json(request)
        digest = sha256(normalized.encode("utf-8")).hexdigest()
        row = None
        async with self.engine.connect() as connection:
            # 重试已提交请求直接查回旧结果；大正文也不会再次准备附件。
            exists = (await connection.execute(_RECEIPT, key)).mappings().one_or_none()
            if exists is not None:
                return replay(exists, normalized, digest)
            created_at = await connection.scalar(text("SELECT clock_timestamp()"))
            if isinstance(
                body,
                (
                    UpdateKnowledgeRequest,
                    DeleteKnowledgeRequest,
                    UpdateTaskRequest,
                    DeleteTaskRequest,
                    UpdateSolutionRequest,
                    DeleteSolutionRequest,
                ),
            ):
                # 修订/删除须先载入被改对象的固定版本。
                row = await self._version_row(
                    connection, body.object_ref.object_id, body.object_ref.version
                )
        assert isinstance(created_at, datetime)

        previous = None
        if isinstance(body, CreateDomainRequest):
            ref = DomainRef(object_id=uuid4())
            domain_id = ref.object_id
            content = body.definition
        elif isinstance(body, DeleteDomainRequest):
            ref = body.object_ref
            domain_id = ref.object_id
            directory = await self.read_object(session, domain_id, domain_id)
            assert isinstance(directory, DomainDetail)
            content = directory.object.content
            created_at = directory.object.created_at
        elif isinstance(body, CreateKnowledgeRequest):
            ref = KnowledgeRef(kind="kc", object_id=uuid4(), version=1)
            domain_id = body.domain_id
            content = body.definition
        elif isinstance(body, CreateTaskRequest):
            ref = TaskRef(kind="task", object_id=uuid4(), version=1)
            domain_id = body.domain_id
            content = body.definition
        elif isinstance(body, CreateSolutionRequest):
            ref = SolutionRef(kind="solution", object_id=uuid4(), version=1)
            domain_id = body.domain_id
            content = body.definition
        else:
            # 修订/删除：沿用既有对象，版本号在前一版基础上 +1。
            assert row is not None
            domain_id = row["domain_id"]
            if row["kind"] != body.object_ref.kind or not isinstance(domain_id, UUID):
                raise RequestError(404, "not_found", "找不到指定领域对象。")
            previous = body.object_ref
            if previous.version != body.expected_version:
                # 乐观锁：请求所带期望版本与底版不符。
                raise RequestError(409, "version_conflict", "编辑版本不一致，请检查原稿。")
            ref = previous.model_copy(update={"version": previous.version + 1})
            if isinstance(
                body,
                DeleteKnowledgeRequest | DeleteTaskRequest | DeleteSolutionRequest,
            ):
                # 软删除沿用原内容，仅标记 is_deleted。
                content = (await self._read_version(row, domain_id, ref.object_id)).content
            else:
                content = body.definition

        receipt_id = uuid4()
        actor = Ref(owner="product", type="account", id=str(actor_id))
        scope = ("domain", domain_id)
        access = ProducerAccess("domain", actor, frozenset({scope}))
        if isinstance(ref, DomainRef):
            assert isinstance(content, DomainDefinition)
            entry = DirectoryEntry(
                domain_id=domain_id,
                definition=content,
                created_at=created_at,
                deleted=body.action == "soft_delete",
                change_note=body.change_note,
            )
            event_type = "DomainDirectorySaved"
            owner = Ref(owner="domain", type="domain", id=str(domain_id))
            payload = EventPayload(
                records=[
                    FactRecord(
                        record_id=str(domain_id),
                        record_type="domain.directory",
                        schema_version=1,
                        content=InlineContent(
                            storage="inline", value=entry.model_dump(mode="json")
                        ),
                    )
                ]
            )
        else:
            event_type = EVENT_TYPE
            owner = version_ref(ref)
            version = DomainVersion(
                object_id=ref.object_id,
                version=ref.version,
                content_schema_version=1,
                content=content,
                is_deleted=body.action == "soft_delete",
                created_at=created_at,
                created_by=actor,
                change_note=body.change_note,
            )
            payload = DomainSaved(
                object_ref=ref,
                previous_ref=previous,
                action=body.action,
                request_ref=receipt_id,
                records=[
                    FactRecord(
                        record_id=RECORD_ID,
                        record_type=RECORD_TYPE,
                        schema_version=1,
                        content=InlineContent(
                            storage="inline", value=version.model_dump(mode="json")
                        ),
                    )
                ],
            )
        candidate = (
            body.candidate_ref
            if isinstance(body, (CreateTaskRequest, CreateSolutionRequest))
            else None
        )
        # 仅新建题目/解法可带定义候选作为事件关联依据。
        draft = EventDraft(
            event_id=uuid4(),
            event_type=event_type,
            schema_version=1,
            scope_kind=scope[0],
            scope_id=scope[1],
            owner_ref=owner,
            payload=payload.model_dump(mode="json"),
            source_request_id=body.request_id,
            subject_refs=(candidate,) if candidate is not None else (),
        )
        try:
            prepared = await self.attachments.prepare(self.events, access, (draft,))
        except OSError as error:
            # 附件落盘失败按临时不可用返回。
            raise RequestError(503, "temporarily_unavailable", "暂时无法保存领域内容。") from error

        async with self.engine.begin() as connection:
            claimed = await connection.scalar(
                text(
                    "INSERT INTO domain.command_receipt "
                    "(receipt_id,principal_id,action,scope_id,request_id,"
                    "normalized_input,input_hash,"
                    "state,created_at,updated_at) VALUES "
                    "(:receipt,:principal,:action,:scope,:request_id,CAST(:body AS jsonb),:digest,"
                    "'accepted',clock_timestamp(),clock_timestamp()) "
                    "ON CONFLICT (principal_id,action,scope_id,request_id) DO NOTHING "
                    "RETURNING receipt_id"
                ),
                {**key, "receipt": receipt_id, "body": normalized, "digest": digest},
            )
            if claimed is None:
                # 并发下回执已被插入，读取其完整收据后重放。
                existing = (await connection.execute(_RECEIPT, key)).mappings().one()
                return replay(existing, normalized, digest)
            sequence = 0
            if isinstance(body, DeleteDomainRequest):
                await self.lock_active_domain(connection, domain_id)
                await self.require_empty_domain(connection, domain_id)
                sequence = await lock_scope_sequence(connection, "domain", domain_id)
            elif not isinstance(ref, DomainRef):
                # 成员保存先锁领域并核对版本；根领域不需要成员锁。
                assert not isinstance(previous, DomainRef)
                sequence = await self._lock_member_save(connection, domain_id, previous)
                if candidate is not None:
                    if candidate.owner != "domain" or candidate.type != "artifact":
                        raise RequestError(400, "invalid_reference", "请选择此领域的定义候选。")
                    proposal = await connection.scalar(
                        text(
                            "SELECT payload->'proposed_definition' FROM domain.artifact "
                            "WHERE domain_id=:domain AND artifact_id=:id "
                            "AND kind='definition_candidate'"
                        ),
                        {"domain": domain_id, "id": UUID(candidate.id)},
                    )
                    if proposal != content.model_dump(mode="json"):
                        # 落库定义须与确认过的候选草稿一致。
                        raise RequestError(
                            409, "candidate_basis_changed", "定义与所确认的候选不一致。"
                        )
                if body.action != "soft_delete":
                    # 非删除动作才校验引用关系；删除只标记状态。
                    await validate_relationships(connection, domain_id, ref.object_id, content)
            (saved,) = await self.events.append(
                connection,
                access,
                prepared,
                commit_id=uuid4(),
                correlation_id=receipt_id,
                expected_seq={scope: sequence},
            )
            await apply_domain_event(connection, saved)
            await connection.execute(
                text(
                    "UPDATE domain.command_receipt SET state='completed',"
                    "result_ref=CAST(:result AS jsonb),updated_at=clock_timestamp() "
                    "WHERE receipt_id=:receipt"
                ),
                {
                    "receipt": receipt_id,
                    "result": owner.model_dump_json(exclude_none=True),
                },
            )
        return CreateDomainResponse(request_ref=receipt_id, result=save_result(ref, content))

    async def _lock_member_save(
        self, connection: AsyncConnection, domain_id: UUID, previous: MemberRef | None
    ) -> int:
        # 所有领域成员保存先锁所属领域，再核对成员的当前版本。
        root = await connection.scalar(text(_ROOT + " FOR UPDATE OF i"), {"id": domain_id})
        if root is None:
            # 领域已删或不存在，成员保存拒绝。
            raise RequestError(404, "not_found", "找不到指定领域。")
        if previous is not None:
            head = (
                await connection.execute(
                    text(
                        "SELECT i.head_version,i.source_edition_id,v.is_deleted "
                        "FROM domain.object_identity i "
                        "JOIN domain.object_version v ON (v.object_id,v.version)="
                        "(i.object_id,i.head_version) WHERE i.object_id=:id "
                        "AND i.kind=:kind AND i.domain_id=:domain FOR UPDATE OF i"
                    ),
                    {"id": previous.object_id, "kind": previous.kind, "domain": domain_id},
                )
            ).one_or_none()
            if head is not None and head.source_edition_id is not None:
                raise RequestError(409, "published_readonly", "请从发布的领域模型复制草稿后修改。")
            if head is None or head.is_deleted or head.head_version != previous.version:
                # 对象已删、不存在或头版本与期望版本不符，乐观锁冲突。
                raise RequestError(409, "version_conflict", "领域对象已变更，请核对最新版本。")
        sequence = await connection.scalar(
            text(
                "SELECT last_seq FROM runtime.scope_event_heads "
                "WHERE scope_kind='domain' AND scope_id=:id"
            ),
            {"id": domain_id},
        )
        if not isinstance(sequence, int):
            # 领域须已有已提交根事件，才能取事件序号。
            raise RuntimeError("A domain catalog must have a committed root event")
        return sequence

    async def read_receipt(
        self, principal_id: UUID, session_id: UUID, query: ReceiptQuery
    ) -> ReceiptView[SaveResult]:
        """入口核验当前管理员会话，领域仅查询该管理员自己的原请求。"""
        if query.action != SAVE_ACTION or query.resource_kind != "account":
            raise RequestError(400, "invalid_request", "该领域请求入口不可查询。")
        if query.resource_id != principal_id:
            # 只能查询当前管理员自己发起的请求。
            raise RequestError(404, "not_found", "找不到领域请求。")
        key = receipt_key(principal_id, query.request_id)
        async with self.engine.connect() as connection:
            row = (await connection.execute(_RECEIPT, key)).mappings().one_or_none()
        if row is None:
            return ReceiptView[SaveResult](receipt_state="not_found")
        saved = saved_response(row)
        return ReceiptView[SaveResult](
            receipt_state="completed",
            receipt_ref=saved.request_ref,
            business_state="committed",
            result=saved.result,
        )
