"""管理整本教材的草稿、发布版本及其引用关系。"""

from collections.abc import Awaitable, Callable
from datetime import UTC, datetime
from uuid import UUID, uuid4

from deermind.abstractions.encoding import canonical_json
from deermind.abstractions.event_reading import EventPartRef
from deermind.abstractions.events import EventDraft, EventPayload, ProducerAccess, Ref
from deermind.foundation.system.events.store import lock_scope_sequence
from deermind.foundation.system.public.errors import RequestError
from deermind.product.materials import anchor_release, edition_facts
from deermind.product.materials.content_tree import validate_tree
from deermind.product.materials.facts import record
from deermind.product.materials.receiving import MaterialReceiving
from deermind.product.materials.source_checks import (
    after_node_edit,
    decide_check,
    require_source_review,
)
from deermind.product.materials.teaching_copy import editable_copy, edited_model, legacy_review
from deermind.product.materials.teaching_model import (
    build_teaching,
    published_method_id,
    published_task_id,
    validate_model,
)
from deermind.product.materials.teaching_reviews import (
    decide_review,
    legacy_reviews,
    pending_review,
    recheck,
    unpaired,
)
from deermind.product.persistence.receipts import claim_request, complete_request
from deermind.product.public.authentication import SessionView
from deermind.product.public.material_editions import (
    BookPage,
    ContentNode,
    Edition,
    EditionCommand,
    EditionInfo,
    EditionListItem,
    EditionUsage,
    MapTask,
    ReadingMethod,
    ReadingModel,
    ReadingPage,
    ReadingTask,
    ReadingTree,
    StudentBook,
    TeachingModel,
)
from deermind.product.public.pending import PendingCategory
from deermind.spaces.domain.public import TaskDefinition, TaskRef
from pydantic import JsonValue, TypeAdapter
from pydantic_core import to_json
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncConnection

PENDING_REVIEW_COUNT = """
CASE WHEN kind='extraction' AND status IN ('draft','published') THEN
    (CASE WHEN jsonb_array_length(pending->'reviews') > 0 THEN
        (SELECT count(*) FROM jsonb_array_elements(pending->'reviews') r
         WHERE r->>'kind'='model' AND r->>'resolution' IS NULL)
     ELSE coalesce(jsonb_array_length(pending->'issues'), 0) END)
    + (CASE WHEN status='draft' AND (jsonb_typeof(teaching)='array'
        OR jsonb_path_exists(teaching, '$.tasks[*].methods[0]'))
        THEN 1 ELSE 0 END)
WHEN kind='tree' AND jsonb_typeof(pending->'source_checks')='array' THEN
    (SELECT count(*) FROM jsonb_array_elements(pending->'source_checks') c
     WHERE c->>'state' NOT IN ('text','figure','not_required')
       AND c->>'resolution' IS NULL)
ELSE 0 END
"""

_COLUMNS = "edition_id,textbook_id,kind,number,tree_id,status,revision,created_at"


async def pages_of(db: AsyncConnection, book: UUID) -> list[BookPage]:
    """按原件登记顺序展开该教材的物理页和印刷页标。"""
    rows = await db.execute(
        text("""
        SELECT s.* FROM product.material_source s JOIN product.textbook t USING(import_id)
        WHERE t.textbook_id=:book ORDER BY source_order
    """),
        {"book": book},
    )
    return [
        BookPage(
            page_id=UUID(page["page_id"]),
            source_id=r.source_id,
            file_id=r.file_id,
            name=r.original_name,
            index=page["file_page_index"],
            printed=page["printed_page_label"],
        )
        for r in rows
        for page in r.pages
    ]


async def read_edition(
    db: AsyncConnection, book: UUID, edition: UUID, page: UUID | None = None
) -> Edition:
    """从指定教材回读未丢弃的版本，给定页码身份时仅展开覆盖该页的节点。"""
    row = (
        (
            await db.execute(
                text(
                    "SELECT * FROM product.material_edition "
                    "WHERE textbook_id=:book AND edition_id=:id AND status<>'discarded'"
                ),
                {"book": book, "id": edition},
            )
        )
        .mappings()
        .one_or_none()
    )
    if row is None:
        raise RequestError(404, "not_found", "找不到该教材版本。")
    predicate = " AND covered_page_ids @> ARRAY[CAST(:page AS uuid)]" if page else ""
    nodes = (
        await db.execute(
            text(
                "SELECT node_id,parent_id,node_kind,sibling_order,content,covered_page_ids "
                "FROM product.material_content_node WHERE material_version_id=:id"
                + predicate
                + " ORDER BY parent_id NULLS FIRST,sibling_order"
            ),
            {"id": edition, "page": page},
        )
    ).mappings()
    result = Edition.model_validate_json(
        to_json(
            {
                **{key: row[key] for key in _COLUMNS.split(",")},
                "teaching": row["teaching"],
                "pages": row["pages"],
                "entries": row["entries"],
                "nodes": [dict(n) for n in nodes],
                "original_event_id": row["pending"].get("original_event_id"),
                "extraction_execution_id": row["pending"].get("extraction_execution_id"),
                "base_edition_id": row["pending"].get("base_edition_id"),
                "pending": row["pending"]["correction"],
                "issues": row["pending"]["issues"],
                "reviews": row["pending"].get("reviews", []),
                "source_checks": row["pending"].get("source_checks"),
                "knowledge_admission": row["pending"].get("knowledge_admission"),
                "task_admission": row["pending"].get("task_admission"),
                "related_tasks": row["pending"]["related"],
            },
        )
    )

    if result.kind == "extraction" and result.status in {"draft", "published"}:
        reviews = result.reviews or legacy_reviews(edition, result.issues)
        # 只有进入编辑流程的旧草稿才转换结构，已发布版本继续按原样读取。
        if result.status == "draft" and (messages := legacy_review(result.teaching)):
            reviews = [*reviews, *legacy_reviews(edition, messages)]
            result = result.model_copy(update={"teaching": editable_copy(result.teaching)})
        if isinstance(result.teaching, TeachingModel):
            reviews = recheck(reviews, result.teaching)
        result = result.model_copy(update={"reviews": reviews})
    if isinstance(result.teaching, TeachingModel):
        from deermind.product.materials.item_matching import prepare_tasks

        result = result.model_copy(
            update={
                "teaching": result.teaching.model_copy(
                    update={"tasks": prepare_tasks(result.teaching.tasks)}
                )
            }
        )
    return result


def reading_view(tree: Edition, extraction: Edition, allowed: set[tuple[UUID, int]]) -> StudentBook:
    """由已采用的精确任务版本构造学生视图，原件、审核和生成记录不进入响应。"""
    if (
        extraction.kind != "extraction"
        or extraction.status != "published"
        or tree.kind != "tree"
        or tree.status != "published"
        or tree.textbook_id != extraction.textbook_id
        or tree.edition_id != extraction.tree_id
    ):
        raise RequestError(409, "invalid_reference", "教材与采用的已发布领域模型不匹配。")
    entries = [
        e.model_copy(
            update={
                "prerequisites": [
                    p
                    for p in e.prerequisites
                    if (p.task_ref.object_id, p.task_ref.version) in allowed
                ]
            }
        )
        for e in extraction.entries
        if (e.task_ref.object_id, e.task_ref.version) in allowed
    ]
    if {(e.task_ref.object_id, e.task_ref.version) for e in entries} != allowed:
        raise RequestError(409, "invalid_reference", "目标任务不属于采用的领域模型版本。")
    tasks: dict[str, ReadingTask] = {}
    if isinstance(extraction.teaching, TeachingModel):
        for task in extraction.teaching.tasks:
            identity = published_task_id(extraction.edition_id, task.key)
            if (identity, 1) not in allowed:
                continue
            tasks[str(identity)] = ReadingTask(
                description=task.description,
                capability_requirements=task.published_requirements(),
                methods={
                    str(published_method_id(identity, method.key)): ReadingMethod(
                        steps=method.steps,
                        rationale=method.rationale,
                        applicability=method.applicability,
                    )
                    for method in task.methods
                },
            )
    if {(UUID(key), 1) for key in tasks} != allowed:
        raise RequestError(409, "invalid_reference", "教材缺少目标任务的正式定义。")
    # 只公开目录标题及点选所需的原页坐标。原节点还可能含审校意见、图片引用和解法。
    nodes: list[ContentNode] = []
    for node in tree.nodes:
        title = (node.content or {}).get("text")
        visible = node.node_kind in {"book", "unit", "chapter", "section", "heading"}
        content: dict[str, object] = {}
        if visible and isinstance(title, str):
            content["text"] = title
        clip = (node.content or {}).get("source_clip")
        if isinstance(clip, dict):
            page_id, box = clip.get("page_id"), clip.get("box")
            if (
                isinstance(page_id, str)
                and page_id in {str(value) for value in node.covered_page_ids}
                and isinstance(box, list)
                and len(box) == 4
                and all(type(value) is int and 0 <= value <= 1000 for value in box)
            ):
                content["source_clip"] = {"page_id": page_id, "box": box}
        nodes.append(node.model_copy(update={"content": content or None}))
    return StudentBook(
        tree=ReadingTree(
            edition_id=tree.edition_id,
            nodes=nodes,
            pages=[
                ReadingPage(page_id=p.page_id, name=p.name, printed=p.printed) for p in tree.pages
            ],
        ),
        extraction=ReadingModel(
            edition_id=extraction.edition_id,
            tree_id=tree.edition_id,
            entries=entries,
            tasks=tasks,
        ),
    )


class MaterialEditions:
    """按教材读写内容树与提炼版，已发布内容通过复制建立下一份草稿。"""

    queue_question: Callable[[AsyncConnection, UUID, UUID, int, Ref], Awaitable[UUID]] | None = None

    def __init__(self, materials: MaterialReceiving) -> None:
        self.materials = materials
        self.engine = materials.engine

    async def pages(self, book: UUID) -> list[BookPage]:
        """读取指定教材已登记的物理页，顺序沿用原件登记顺序。"""
        async with self.engine.connect() as db:
            return await pages_of(db, book)

    async def for_target(
        self, book: UUID, target: UUID, revision: int, adopted: UUID, allowed: set[tuple[UUID, int]]
    ) -> tuple[StudentBook, list[BookPage]] | None:
        """沿目标修订绑定的提炼版及其内容树回读，缺少绑定时返回空。"""
        async with self.engine.connect() as db:
            identity = await db.scalar(
                text(
                    "SELECT v.extraction_id FROM product.learning_target_version v "
                    "JOIN product.learning_target h USING(target_id) WHERE h.textbook_id=:book "
                    "AND v.target_id=:id AND v.revision=:revision"
                ),
                {"book": book, "id": target, "revision": revision},
            )
            if identity is None:
                return None
            if identity != adopted:
                raise RequestError(409, "invalid_reference", "教材与学习空间采用的版本不匹配。")
            extraction = await read_edition(db, book, identity)
            if extraction.status != "published" or not extraction.tree_id:
                raise RequestError(409, "invalid_reference", "课程未绑定已发布的领域模型。")
            tree = await read_edition(db, book, extraction.tree_id)
            return reading_view(tree, extraction, allowed), tree.pages

    async def pending(self) -> list[PendingCategory]:
        from deermind.product.materials.pending import pending

        return await pending(self.engine)

    async def listing(self, book: UUID, include_generation: bool = False) -> list[EditionListItem]:
        """列出该教材尚未丢弃的版本元数据，不展开整棵内容树。"""
        async with self.engine.connect() as db:
            rows = await db.execute(
                text(
                    f"SELECT {_COLUMNS}, (SELECT count(DISTINCT p->>'source_id') "
                    "FROM jsonb_array_elements(pages) p) AS source_count, "
                    f"{PENDING_REVIEW_COUNT} AS pending_review_count, "
                    "CASE WHEN status='failed' THEN pending->'issues'->>0 END AS failure_reason, "
                    "CASE WHEN status='failed' AND kind='extraction' THEN (SELECT runtime_ref "
                    "FROM product.material_turn t WHERE t.request_ref=edition_id"
                    " AND t.state='failed' "
                    "AND t.input->>'section_extraction'='true') END AS retry_execution_id "
                    "FROM product.material_edition WHERE textbook_id=:book AND status<>'discarded' "
                    "AND (:include_generation OR status IN ('draft','published')) "
                    "ORDER BY created_at DESC"
                ),
                {"book": book, "include_generation": include_generation},
            )
            return [EditionListItem.model_validate(dict(row)) for row in rows.mappings()]

    async def detail(self, book: UUID, edition: UUID, page: UUID | None = None) -> Edition:
        """按教材身份和版本身份回读，可只展开覆盖单页的节点。"""
        async with self.engine.connect() as db:
            return await read_edition(db, book, edition, page)

    async def original(self, book: UUID, edition: UUID) -> Edition:
        """原稿只能由该版的首个成稿事件读取，管理员不能指定其他事实编号。"""
        current = await self.detail(book, edition)
        event = current.original_event_id
        if not event or current.kind != "extraction":
            raise RequestError(404, "not_found", "此版无自动提炼原稿。")
        facts = await self.materials.reader.read_facts(
            "textbook",
            book,
            event,
            refs=[EventPartRef(event_id=event, record_id=str(edition), path="")],
            expected_event_type=edition_facts.EVENT,
            correlation_id=edition,
            schema_version=1,
        )
        data = TypeAdapter(list[dict[str, JsonValue]]).validate_python(facts["items"])[0]["content"]
        original = Edition.model_validate_json(canonical_json(data))
        if (
            original.original_event_id != event
            or original.edition_id != edition
            or original.textbook_id != book
        ):
            raise RequestError(409, "invalid_original", "提炼原稿与版本不匹配。")
        return original

    async def usage(self, book: UUID, edition: UUID) -> list[EditionUsage]:
        """按目标修订列出引用此提炼版的使用位置。"""
        async with self.engine.connect() as db:
            rows = await db.execute(
                text("""
                SELECT v.target_id,v.revision,v.title FROM product.learning_target_version v
                JOIN product.learning_target h USING(target_id)
                WHERE h.textbook_id=:book AND v.extraction_id=:id ORDER BY v.title,v.revision
            """),
                {"book": book, "id": edition},
            )
            return [
                EditionUsage(
                    title=r.title,
                    target_ref=Ref(
                        owner="product",
                        type="learning_target",
                        id=str(r.target_id),
                        revision=r.revision,
                    ),
                )
                for r in rows
            ]

    async def catalog(self, book: UUID, edition: UUID | None) -> list[MapTask]:
        """读取本书的已发布目录。省略版本时才选取最新发布版。"""
        async with self.engine.connect() as db:
            if edition is None:
                edition = await db.scalar(
                    text(
                        "SELECT edition_id FROM product.material_edition WHERE textbook_id=:book "
                        "AND kind='extraction' AND status='published' ORDER BY number DESC LIMIT 1"
                    ),
                    {"book": book},
                )
                if edition is None:
                    return []
            value = await read_edition(db, book, edition)
            if value.kind != "extraction" or value.status != "published":
                raise RequestError(404, "not_found", "未找到本教材的已发布领域模型。")
            return value.entries

    async def persist(self, db: AsyncConnection, actor: Ref, value: Edition, request: UUID) -> None:
        """将完整版本写成教材事件并投影，事务由调用方管理。"""
        scope = ("textbook", value.textbook_id)
        event = uuid4()
        if value.extraction_execution_id and not value.original_event_id:
            value = value.model_copy(update={"original_event_id": event})
        owner = Ref(
            owner="product",
            type="material_edition",
            id=str(value.edition_id),
            revision=value.revision,
        )
        payload = EventPayload(records=[record(edition_facts.RECORD, value.edition_id, value)])
        draft = EventDraft(
            event,
            edition_facts.EVENT,
            1,
            *scope,
            owner,
            payload.model_dump(mode="json"),
            str(request),
        )
        access = ProducerAccess("product", actor, frozenset({scope}))
        prepared = await self.materials.attachments.prepare(self.materials.events, access, (draft,))
        seq = await lock_scope_sequence(db, *scope)
        (stored,) = await self.materials.events.append(
            db,
            access,
            prepared,
            commit_id=uuid4(),
            correlation_id=request,
            expected_seq={scope: seq},
        )
        await edition_facts.project(db, stored)

    async def command(
        self,
        session: SessionView,
        book: UUID,
        identity: UUID,
        cmd: EditionCommand,
        *,
        retry: Callable[[AsyncConnection, Ref, UUID, Edition, UUID, str], Awaitable[None]]
        | None = None,
    ) -> EditionInfo:
        """按管理员提交的基线修订编辑教材，在同一事务中落版本事实、投影和收据。"""
        principal = self.materials.administrator(session)
        actor = Ref(owner="product", type="account", id=str(principal))
        if (cmd.action == "retry_extraction") != (cmd.execution_id is not None):
            raise RequestError(422, "invalid_execution", "继续提炼必须指定原执行。")
        ignored: set[str] = set() if cmd.review_node_id else {"review_node_id"}
        if not (cmd.action == "review_tree" or cmd.review_key or cmd.decision or cmd.reason):
            ignored.update({"review_key", "decision", "reason"})
        async with self.engine.begin() as db:
            receipt = await claim_request(
                db,
                principal_id=str(principal),
                action="product.edit_material_edition",
                scope_id=str(book),
                request_id=cmd.request_id,
                normalized_input={
                    "edition": str(identity),
                    **cmd.model_dump(
                        mode="json",
                        exclude=ignored,
                    ),
                },
            )
            if receipt.result_ref:
                row = (
                    (
                        await db.execute(
                            text(
                                f"SELECT {_COLUMNS} FROM product.material_edition "
                                "WHERE edition_id=:id"
                            ),
                            {"id": UUID(receipt.result_ref.id)},
                        )
                    )
                    .mappings()
                    .one()
                )
                # 重试时教材可能已再次修订，返回原命令的状态和收据登记的修订号。
                status = {
                    "publish": "published",
                    "discard": "discarded",
                    "retry_extraction": "processing",
                }.get(cmd.action, "draft")
                return EditionInfo.model_validate(
                    {**dict(row), "status": status, "revision": receipt.result_ref.revision}
                )
            imported = (
                await db.execute(
                    text(
                        "SELECT import_id,domain_id,course_id FROM product.textbook "
                        "WHERE textbook_id=:id"
                    ),
                    {"id": book},
                )
            ).one_or_none()
            if not imported:
                raise RequestError(404, "not_found", "教材不存在。")
            # 同一本教材的命令锁住导入行后再读修订，复制草稿也在此锁内分配版号。
            await self.materials.read_import(db, imported.import_id, lock=True)
            value = await read_edition(db, book, identity)
            if value.kind == "extraction" and cmd.action != "copy":
                state = await db.scalar(
                    text("SELECT state FROM product.anchor_batch WHERE edition_id=:id FOR UPDATE"),
                    {"id": identity},
                )
                if state in {"running", "stopping"}:
                    raise RequestError(
                        409, "anchor_work_active", "请等待本轮基准题处理完成或停止后再修改。"
                    )
            if value.revision != cmd.revision:
                raise RequestError(409, "revision_conflict", "版本已变化，请刷新后重试。")
            if value.status == "processing":
                raise RequestError(409, "generation_pending", "版本解析中，请等待本次解析结束。")
            if value.status == "failed" and cmd.action not in {"discard", "retry_extraction"}:
                raise RequestError(409, "generation_failed", "解析失败的版本只能删除。")
            tasks: dict[TaskRef, TaskDefinition] = {}
            if cmd.action == "retry_extraction":
                if (
                    value.kind != "extraction"
                    or value.status != "failed"
                    or retry is None
                    or cmd.execution_id is None
                ):
                    raise RequestError(409, "not_retryable", "仅可继续因技术故障失败的领域提炼。")
                await retry(db, actor, imported.import_id, value, cmd.execution_id, cmd.request_id)
                value = value.model_copy(
                    update={"status": "processing", "revision": value.revision + 1, "issues": []}
                )
            elif cmd.action == "copy" and value.status == "published":
                if value.kind == "extraction" and value.teaching is None:
                    raise RequestError(
                        422, "invalid_teaching", "该快照只保存了索引，请从教材内容生成草稿。"
                    )
                value = await new_draft(db, value, uuid4(), base=value.edition_id)
            elif cmd.action == "discard":
                if value.kind == "tree":
                    used = await db.scalar(
                        text(
                            "SELECT '领域模型 v' || number FROM product.material_edition "
                            "WHERE tree_id=:id AND status<>'discarded' ORDER BY number LIMIT 1"
                        ),
                        {"id": identity},
                    )
                else:
                    used = await db.scalar(
                        text(
                            "SELECT '评估标准《' || name || '》' FROM evaluation.assessment_model "
                            "WHERE extraction_id=:id AND derivation_version IS NULL "
                            "UNION ALL SELECT '目标《' || title || '》' "
                            "FROM product.learning_target_version WHERE extraction_id=:id LIMIT 1"
                        ),
                        {"id": identity},
                    )
                if used:
                    raise RequestError(409, "edition_in_use", f"{used} 正在使用此版本，无法删除。")
                value = value.model_copy(
                    update={"status": "discarded", "revision": value.revision + 1}
                )
            elif value.status != "draft" or cmd.action == "copy":
                raise RequestError(409, "revision_conflict", "已发布版本只读，请从发布版建草稿。")
            else:
                value = value.model_copy(update={"revision": value.revision + 1})
                if cmd.action == "publish":
                    if (
                        value.pending is not None
                        or (value.kind == "tree" and value.issues)
                        or any(r.kind == "model" and r.resolution is None for r in value.reviews)
                        or (value.kind == "extraction" and not (value.teaching or value.entries))
                    ):
                        raise RequestError(409, "incomplete", "请先处理待核对内容并补全教学任务。")
                    if value.kind == "tree":
                        require_source_review(value.source_checks)
                        validate_tree(value.nodes, value.pages)
                    elif isinstance(value.teaching, TeachingModel) and value.tree_id is not None:
                        for task in value.teaching.tasks:
                            if task.assessment_requirements is None:
                                raise RequestError(
                                    409,
                                    "incomplete",
                                    f"请在《{task.name}》的评估要求中填写理解要求及可选的迁移约束。",
                                )
                        tree = await read_edition(db, book, value.tree_id)
                        if tree.kind != "tree" or tree.status != "published":
                            raise RequestError(
                                409, "invalid_reference", "模型来源须为本课程已发布的教材内容。"
                            )
                        cards = await anchor_release.load_cards(
                            db, identity, value.teaching, tree.nodes
                        )
                        verdicts = anchor_release.verify(value.teaching, cards)
                        entries, members, paths = build_teaching(
                            value.edition_id,
                            value.teaching,
                            tree.nodes,
                            transfer_decisions=verdicts,
                        )
                        if any(entry.assessment_requirements is None for entry in entries):
                            raise RequestError(
                                409,
                                "anchors_required",
                                "请先完成基准题核验和迁移裁决，再发布领域模型。",
                            )
                        tasks = {
                            ref: content
                            for ref, content in members
                            if isinstance(ref, TaskRef) and isinstance(content, TaskDefinition)
                        }
                        await self.materials.domain.publish_members(
                            db,
                            imported.domain_id,
                            actor,
                            receipt.request_ref,
                            value.edition_id,
                            members,
                            paths,
                        )
                        await anchor_release.bind(
                            db,
                            self.materials.domain.bank,
                            identity,
                            imported.course_id,
                            actor,
                            receipt.request_ref,
                            cards,
                        )
                        value = value.model_copy(update={"entries": entries, "related_tasks": []})
                    else:
                        raise RequestError(
                            422, "invalid_teaching", "缺少教学定义，请选择已发布教材内容重新提炼。"
                        )
                    value = value.model_copy(update={"status": "published"})
                elif cmd.action == "edit_tree":
                    if value.kind != "tree" or cmd.nodes is None:
                        raise RequestError(400, "invalid_reference", "请选择教材内容草稿。")
                    try:
                        validate_tree(cmd.nodes, value.pages)
                    except ValueError as exc:
                        raise RequestError(422, "invalid_tree", str(exc)) from exc
                    checks = after_node_edit(value.source_checks, value.nodes, cmd.nodes)
                    if cmd.review_key:
                        if cmd.decision != "resolved" or not cmd.review_node_id:
                            raise RequestError(422, "invalid_review", "请选择本次校正的内容节点。")
                        checks = decide_check(
                            checks,
                            cmd.review_key,
                            cmd.decision,
                            cmd.review_node_id,
                            cmd.nodes,
                            actor.id,
                            datetime.now(UTC),
                        )
                    value = value.model_copy(
                        update={"nodes": cmd.nodes, "pending": None, "source_checks": checks}
                    )
                elif cmd.action == "review_tree":
                    if value.kind != "tree":
                        raise RequestError(422, "invalid_review", "请选择教材内容草稿。")
                    checks = decide_check(
                        value.source_checks,
                        cmd.review_key,
                        cmd.decision,
                        cmd.review_node_id,
                        value.nodes,
                        actor.id,
                        datetime.now(UTC),
                    )
                    value = value.model_copy(update={"source_checks": checks})
                elif cmd.action in {"review_teaching", "edit_teaching"}:
                    tree_id = value.tree_id
                    if value.kind != "extraction" or tree_id is None:
                        raise RequestError(422, "invalid_reference", "请选择领域模型草稿。")
                    if cmd.action == "review_teaching":
                        if not isinstance(value.teaching, TeachingModel):
                            raise RequestError(422, "invalid_teaching", "请选择领域模型草稿。")
                        if cmd.teaching is not None and cmd.decision != "resolved":
                            raise RequestError(422, "invalid_review", "修改模型后请选择已处理。")
                    elif cmd.teaching is None:
                        raise RequestError(422, "invalid_teaching", "请提交要保存的领域模型。")
                    if cmd.teaching is not None:
                        tree = await read_edition(db, book, tree_id)
                        model = edited_model(value.teaching, cmd.teaching)
                        previous = (
                            value.teaching if isinstance(value.teaching, TeachingModel) else None
                        )
                        pending: set[str] = unpaired(previous, value.reviews) if previous else set()
                        validate_model(
                            model,
                            tree.nodes,
                            previous=previous,
                            pending=pending,
                        )
                        if model.item_links and (
                            not isinstance(value.teaching, TeachingModel)
                            or model.item_links != value.teaching.item_links
                        ):
                            raise RequestError(
                                422, "runtime_task_selection", "题目适用性在实际供题时核对。"
                            )
                        value = value.model_copy(
                            update={
                                "teaching": model,
                                "entries": [],
                                "reviews": recheck(value.reviews, model, previous),
                            }
                        )
                    if cmd.action == "review_teaching" and isinstance(
                        value.teaching, TeachingModel
                    ):
                        reviews = recheck(value.reviews, value.teaching)
                        selected = next((r for r in reviews if r.key == cmd.review_key), None)
                        if selected and cmd.decision not in selected.allowed_actions:
                            raise RequestError(
                                409, "invalid_review", "请先补齐缺失的任务或刷新核对状态。"
                            )
                        reviews = decide_review(
                            reviews,
                            cmd.review_key,
                            cmd.decision,
                            cmd.reason,
                            actor.id,
                            datetime.now(UTC),
                        )
                        value = value.model_copy(
                            update={"reviews": recheck(reviews, value.teaching)}
                        )
            await self.persist(db, actor, value, receipt.request_ref)
            if cmd.action == "publish" and value.kind == "extraction":
                if (
                    not self.materials.publish_assessment
                    or not tasks
                    or set(tasks) != set(entry.task_ref for entry in value.entries)
                ):
                    raise RequestError(422, "incomplete", "领域任务与评价定义不完整。")
                await self.materials.publish_assessment(
                    db,
                    self.materials.events,
                    self.materials.attachments,
                    actor,
                    receipt.request_ref,
                    imported.domain_id,
                    value.edition_id,
                    tasks,
                )
            if cmd.action == "publish" and value.kind == "tree":
                created = await self.materials.domain.collect_textbook_items(
                    db, imported.course_id, actor, receipt.request_ref, value.edition_id
                )
                if self.queue_question:
                    for item in created:
                        await self.queue_question(db, imported.course_id, item, 1, actor)
            await complete_request(
                db,
                receipt,
                Ref(
                    owner="product",
                    type="material_edition",
                    id=str(value.edition_id),
                    revision=value.revision,
                ),
            )
            return EditionInfo.model_validate(
                value.model_dump(include=set(EditionInfo.model_fields))
            )


async def new_draft(
    db: AsyncConnection, template: Edition, identity: UUID, *, base: UUID | None = None
) -> Edition:
    """在调用方的教材写事务中从模板创建独立的新草稿和版号。"""
    number = await db.scalar(
        text(
            "SELECT coalesce(max(number),0)+1 FROM product.material_edition "
            "WHERE textbook_id=:book AND kind=:kind"
        ),
        {"book": template.textbook_id, "kind": template.kind},
    )
    return template.model_copy(
        update={
            "edition_id": identity,
            "original_event_id": None,
            "extraction_execution_id": None,
            "teaching": editable_copy(template.teaching),
            "issues": template.issues if template.kind == "tree" else [],
            "reviews": [
                *(
                    pending_review(identity, review, i).model_copy(
                        update={
                            "candidate_key": review.candidate_key,
                            "task_criteria": review.task_criteria,
                        }
                    )
                    for i, review in enumerate(template.reviews)
                    if review.resolution is None
                ),
                *legacy_reviews(identity, legacy_review(template.teaching)),
            ],
            "base_edition_id": base,
            "entries": [] if template.teaching is not None else template.entries,
            "related_tasks": [] if template.teaching is not None else template.related_tasks,
            "number": number,
            "status": "draft",
            "created_at": datetime.now(UTC),
            "revision": 1,
            "pending": None,
        }
    )
