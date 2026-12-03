"""按课程串行核对题库决定、请求收据和发布覆盖，失败时整体回滚。"""

from uuid import UUID, uuid4, uuid5

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncConnection, AsyncEngine

from deermind.abstractions.encoding import canonical_json
from deermind.abstractions.events import (
    EventDraft,
    EventPayload,
    FactRecord,
    InlineContent,
    ProducerAccess,
    Ref,
)
from deermind.abstractions.hashing import digest
from deermind.foundation.system.events.attachments import FactAttachments
from deermind.foundation.system.events.store import EventStore, lock_scope_sequence
from deermind.foundation.system.public.errors import RequestError
from deermind.foundation.system.public.receipts import ReceiptQuery, ReceiptView
from deermind.product.public.item_bank_sources import CourseBankSources
from deermind.spaces.domain.bank_queries import read_item, require_course_member
from deermind.spaces.domain.item_bank.candidates import generated_items, textbook_items
from deermind.spaces.domain.item_bank.facts import EVENT, RECORD, BankChange, project
from deermind.spaces.domain.item_bank.public import (
    MANAGE_BANK,
    BankCandidates,
    BankCommand,
    BankItemContent,
    BankItemList,
    BankItemView,
    BankLink,
    BankReceipt,
    BankStatus,
    GeneratedOrigin,
    OriginKind,
    TextbookOrigin,
)
from deermind.spaces.domain.public import BankTaskAssignment, TaskRef


def check_link(item: BankItemView, link: BankLink) -> None:
    if item.selected_version != link.item_version or item.version != link.item_version:
        raise RequestError(409, "item_version_unavailable", "配题所指版本已停用或尚未审核。")
    unit = next((unit for unit in item.content.units if unit.key == link.unit_key), None)
    if unit is None or (link.can_assess and not unit.answer_basis):
        raise RequestError(422, "item_unit_ineligible", "找不到该设问，或可评价设问缺少判定依据。")


def plan_change(
    course: UUID,
    domain: UUID,
    identity: UUID,
    actor: Ref,
    cmd: BankCommand,
    previous: BankItemView | None,
) -> BankChange:
    """revision 串行化所有目录决定，version 只在改题时递增。"""
    version = previous.version if previous else 1
    selected = previous.selected_version if previous else None
    status: BankStatus = previous.status if previous else "draft"
    if previous and cmd.expected_revision != previous.revision:
        raise RequestError(409, "version_conflict", "题目目录已更新，请重新读取。")
    if cmd.action == "revise":
        version += 1
        if selected is None:
            status = "draft"
    elif cmd.action == "approve":
        assert previous is not None
        if previous.content.missing_materials:
            raise RequestError(422, "item_material_missing", "请先补齐题目注明的缺失材料。")
        if not any(unit.answer_basis for unit in previous.content.units):
            raise RequestError(422, "item_basis_missing", "请至少为一个作答单元补充判定依据。")
        status, selected = "approved", version
    elif cmd.action == "retire":
        status, selected = "retired", None
    return BankChange(
        course_id=course,
        domain_id=domain,
        item_id=identity,
        revision=previous.revision + 1 if previous else 1,
        version=version,
        selected_version=selected,
        status=status,
        action=cmd.action,
        change_note=cmd.change_note,
        actor=actor,
        content=cmd.content,
        link=cmd.link,
    )


class CourseItemBank:
    def __init__(
        self,
        engine: AsyncEngine,
        events: EventStore,
        attachments: FactAttachments,
        sources: CourseBankSources[AsyncConnection],
    ) -> None:
        self.engine = engine
        self.events = events
        self.attachments = attachments
        self.sources = sources

    async def read(self, course: UUID, item: UUID, version: int | None) -> BankItemView:
        async with self.engine.begin() as db:
            await db.execute(text("SET TRANSACTION ISOLATION LEVEL REPEATABLE READ"))
            await self.sources.domain(db, course)
            return await read_item(db, course, item, version)

    async def list_items(
        self,
        course: UUID,
        status: BankStatus | None,
        source: OriginKind | None,
        task_id: UUID | None,
        cursor: UUID | None,
        limit: int,
    ) -> BankItemList:
        async with self.engine.begin() as db:
            await db.execute(text("SET TRANSACTION ISOLATION LEVEL REPEATABLE READ"))
            await self.sources.domain(db, course)
            ids = (
                await db.scalars(
                    text("""
                SELECT e.item_id FROM domain.bank_entry e
                JOIN domain.object_identity i ON i.object_id=e.item_id
                JOIN domain.object_version v ON (v.object_id,v.version)=(i.object_id,i.head_version)
                WHERE e.course_id=:course AND (CAST(:status AS text) IS NULL OR e.status=:status)
                  AND (CAST(:source AS text) IS NULL OR v.content #>> '{source,kind}'=:source)
                  AND (CAST(:cursor AS uuid) IS NULL OR e.item_id>:cursor)
                  AND (CAST(:task AS uuid) IS NULL OR EXISTS (
                    SELECT 1 FROM domain.item_task_link l WHERE l.course_id=e.course_id
                    AND l.item_id=e.item_id AND l.item_version=e.selected_version
                    AND l.task_id=:task AND l.active))
                ORDER BY e.item_id LIMIT :limit
            """),
                    {
                        "course": course,
                        "status": status,
                        "source": source,
                        "cursor": cursor,
                        "task": task_id,
                        "limit": limit + 1,
                    },
                )
            ).all()
            return BankItemList(
                items=[await read_item(db, course, key) for key in ids[:limit]],
                next_cursor=str(ids[limit - 1]) if len(ids) > limit else None,
            )

    async def textbook_candidates(self, course: UUID, tree: UUID) -> BankCandidates:
        async with self.engine.connect() as db:
            await self.sources.domain(db, course)
            return BankCandidates(
                items=textbook_items(tree, await self.sources.tree_nodes(db, course, tree))
            )

    async def generated_candidates(self, course: UUID) -> BankCandidates:
        async with self.engine.connect() as db:
            await self.sources.domain(db, course)
            return BankCandidates(items=await generated_items(db, course))

    async def check_content(
        self,
        db: AsyncConnection,
        course: UUID,
        content: BankItemContent,
        previous: BankItemView | None,
    ) -> None:
        source = content.source
        if previous and source != previous.content.source:
            raise RequestError(422, "source_changed", "同题修订须保留原始出处。")
        if isinstance(source, GeneratedOrigin) and previous is None:
            originals = await generated_items(db, course, source.check_id)
            if originals != [content]:
                raise RequestError(
                    422, "generated_mismatch", "未找到与题目相符的本课程生成核验记录。"
                )
        if isinstance(source, TextbookOrigin):
            nodes = {
                n.node_id: n for n in await self.sources.tree_nodes(db, course, source.tree_id)
            }
            ids = set(source.node_ids)
            pages = {page for n in ids if n in nodes for page in nodes[n].covered_page_ids}
            if ids - nodes.keys() or set(source.page_ids) != pages:
                raise RequestError(
                    422, "textbook_source_mismatch", "教材版本、原文节点或覆盖原页不符。"
                )
        knowledge = {
            (ref.object_id, ref.version): ref
            for solution in content.solutions
            for ref in solution.kc_refs
        }
        for kc in knowledge.values():
            await require_course_member(db, self.sources, course, kc)

    async def append(self, db: AsyncConnection, request: UUID, change: BankChange) -> None:
        scope = ("course", change.course_id)
        record = FactRecord(
            record_id=str(change.item_id),
            record_type=RECORD,
            schema_version=1,
            content=InlineContent(storage="inline", value=change.model_dump(mode="json")),
        )
        owner = Ref(
            owner="domain", type="bank_item", id=str(change.item_id), revision=change.revision
        )
        draft = EventDraft(
            uuid4(),
            EVENT,
            1,
            *scope,
            owner,
            EventPayload(records=[record]).model_dump(mode="json"),
            str(request),
        )
        access = ProducerAccess("domain", change.actor, frozenset({scope}))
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
        await project(db, event)

    async def save(self, course: UUID, principal: UUID, command: BankCommand) -> BankReceipt:
        request = uuid5(course, f"{MANAGE_BANK}:{principal}:{command.request_id}")
        body = command.model_dump(mode="json")
        signature = digest(body)
        async with self.engine.begin() as db:
            domain = await self.sources.domain(db, course, lock=True)
            receipt = (
                await db.execute(
                    text("""
                SELECT input_hash,result_ref FROM domain.command_receipt WHERE receipt_id=:id
            """),
                    {"id": request},
                )
            ).one_or_none()
            if receipt:
                if receipt.input_hash != signature:
                    raise RequestError(409, "request_conflict", "此请求编号已用于另一项题库决定。")
                return BankReceipt.model_validate_json(canonical_json(receipt.result_ref))
            identity = command.item_id or uuid5(request, "new-bank-item")
            previous = await read_item(db, course, identity) if command.item_id else None
            actor = Ref(owner="product", type="account", id=str(principal))
            change = plan_change(course, domain, identity, actor, command, previous)
            existing = None
            if command.content is not None:
                await self.check_content(db, course, command.content, previous)
                origin = command.content.source
                if previous is None and isinstance(origin, GeneratedOrigin):
                    existing = await db.scalar(
                        text("""
                        SELECT item_id FROM domain.bank_entry
                        WHERE course_id=:course AND generated_from=:id
                    """),
                        {"course": course, "id": origin.generated_id},
                    )
            if command.link is not None:
                link = command.link
                await require_course_member(db, self.sources, course, link.task_ref)
                fixed = await read_item(db, course, identity, link.item_version)
                if command.action == "link":
                    check_link(fixed, link)
                elif link not in fixed.links:
                    raise RequestError(409, "link_changed", "该版本上的关联已变化。")
            if existing is None:
                await self.append(db, request, change)
            result = BankReceipt(
                request_ref=request, result=await read_item(db, course, existing or identity)
            )
            await db.execute(
                text("""
                INSERT INTO domain.command_receipt
                  (receipt_id,principal_id,action,scope_id,request_id,normalized_input,input_hash,
                   state,result_ref,created_at,updated_at)
                VALUES(:id,:actor,:action,:course,:request,CAST(:body AS jsonb),:hash,
                       'completed',CAST(:result AS jsonb),clock_timestamp(),clock_timestamp())
            """),
                {
                    "id": request,
                    "actor": str(principal),
                    "action": MANAGE_BANK,
                    "course": str(course),
                    "request": command.request_id,
                    "body": canonical_json(body),
                    "hash": signature,
                    "result": result.model_dump_json(),
                },
            )
            return result

    async def receipt(
        self,
        principal: UUID,
        _session: UUID,
        query: ReceiptQuery,
    ) -> ReceiptView[BankItemView]:
        """即使新版本后来获准，原请求的结果仍返回当时的修订及目录快照。"""
        request = uuid5(query.resource_id, f"{MANAGE_BANK}:{principal}:{query.request_id}")
        async with self.engine.connect() as db:
            saved = await db.scalar(
                text("""
                SELECT result_ref FROM domain.command_receipt
                WHERE receipt_id=:id AND state='completed'
            """),
                {"id": request},
            )
        if saved is None:
            return ReceiptView[BankItemView](receipt_state="not_found")
        original = BankReceipt.model_validate_json(canonical_json(saved))
        return ReceiptView[BankItemView](
            receipt_state="completed", receipt_ref=request, result=original.result
        )

    async def check_draft_item_links(
        self,
        db: AsyncConnection,
        course_id: UUID,
        assignments: list[BankTaskAssignment],
    ) -> None:
        for assignment in assignments:
            fixed = await read_item(db, course_id, assignment.item_id, assignment.item_version)
            if not any(unit.key == assignment.unit_key for unit in fixed.content.units):
                raise RequestError(
                    422, "unknown_unit", f"任务 {assignment.task_key} 所选的作答单元不存在。"
                )

    async def publish_item_links(
        self,
        db: AsyncConnection,
        course_id: UUID,
        actor: Ref,
        request: UUID,
        tasks: dict[str, TaskRef],
        assignments: list[BankTaskAssignment],
    ) -> None:
        """同一课程锁下确认所有配题及覆盖，再逐条留下发布依据。"""
        domain = await self.sources.domain(db, course_id, lock=True)
        covered: set[str] = set()
        links: dict[tuple[UUID, int, str, UUID, int], BankLink] = {}
        for assignment in assignments:
            key = assignment.task_key
            task = tasks.get(key)
            if task is None:
                raise RequestError(422, "missing_task", f"配题所指草稿任务 {key} 已不存在。")
            item = await read_item(db, course_id, assignment.item_id, assignment.item_version)
            link = BankLink(
                item_version=assignment.item_version,
                unit_key=assignment.unit_key,
                task_ref=task,
                can_assess=assignment.can_assess,
            )
            try:
                check_link(item, link)
            except RequestError as error:
                raise RequestError(
                    error.status, error.code, f"任务 {key}：{error.message}"
                ) from error
            unique = (item.item_id, item.version, link.unit_key, task.object_id, task.version)
            if unique in links:
                raise RequestError(
                    422, "duplicate_assignment", f"任务 {key} 重复关联了同一题目单元。"
                )
            links[unique] = link
            if link.can_assess:
                covered.add(key)
        missing = sorted(tasks.keys() - covered)
        if missing:
            raise RequestError(
                422, "item_coverage_missing", "以下任务缺少合格的可评价题目：" + "、".join(missing)
            )
        for task in tasks.values():
            await require_course_member(db, self.sources, course_id, task, publishing=True)
        for (identity, _, _, _, _), link in links.items():
            current = await read_item(db, course_id, identity)
            cmd = BankCommand(
                request_id=str(request),
                action="link",
                item_id=identity,
                expected_revision=current.revision,
                link=link,
                change_note="课程模型发布配题",
            )
            await self.append(
                db, request, plan_change(course_id, domain, identity, actor, cmd, current)
            )
