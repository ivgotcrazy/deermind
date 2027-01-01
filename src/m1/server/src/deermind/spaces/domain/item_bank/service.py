"""按课程串行核对题库决定、请求收据和发布覆盖，失败时整体回滚。"""

from uuid import UUID, uuid4, uuid5

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncConnection, AsyncEngine

from deermind.abstractions.encoding import canonical_json
from deermind.abstractions.events import (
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
from deermind.spaces.domain.course_supply import read_use_payload, valid_issued
from deermind.spaces.domain.item_bank.candidates import generated_items, textbook_items
from deermind.spaces.domain.item_bank.facts import BankChange, change_event, project
from deermind.spaces.domain.item_bank.notebook import face, notebook_items, presented, uploaded
from deermind.spaces.domain.item_bank.public import (
    MANAGE_BANK,
    AdmitItem,
    AnchorBinding,
    BankCandidates,
    BankCommand,
    BankItemContent,
    BankItemList,
    BankItemView,
    BankLink,
    BankReceipt,
    BankStatus,
    CleanQuestion,
    ExternalOrigin,
    GeneratedOrigin,
    NotebookItem,
    OriginKind,
    TextbookIntakeResult,
    TextbookOrigin,
)
from deermind.spaces.domain.public import (
    BankTaskAssignment,
    QuestionType,
    TaskRef,
)

AUTO_INTAKE = "已发布教材原题自动收录，待管理员核验"


def check_link(item: BankItemView, link: BankLink | BankTaskAssignment) -> None:
    if (
        item.status == "retired"
        or item.version != link.item_version
        or (
            link.can_assess
            and (item.status != "approved" or item.selected_version != link.item_version)
        )
    ):
        raise RequestError(409, "item_version_unavailable", "配题所指版本已停用或尚未审核。")
    unit = next((unit for unit in item.content.units if unit.key == link.unit_key), None)
    if unit is None or (link.can_assess and not unit.answer_basis):
        raise RequestError(422, "item_unit_ineligible", "找不到该设问，或可评价设问缺少判定依据。")
    if link.can_assess and not item.content.text_presentable():
        raise RequestError(422, "item_material_missing", "学生题卡目前无法完整呈现该设问。")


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
    if status == "retired" or (status == "approved" and cmd.action != "retire"):
        raise RequestError(409, "item_locked", "已核验题仅可停用，已停用题不可修改或恢复。")
    if cmd.action == "revise":
        assert previous is not None and cmd.content is not None
        if previous.edit_mode == "none" or (
            previous.edit_mode == "answers" and face(previous.content) != face(cmd.content)
        ):
            raise RequestError(409, "item_locked", "题面已锁定，仅可补充答案、解法和判据。")
        version += 1
    elif cmd.action == "approve":
        assert previous is not None
        if not previous.content.structured or any(
            not u.prompt.strip() for u in previous.content.units
        ):
            raise RequestError(422, "missing_prompt", "请先修订旧题，分开填写题干和各问。")
        if previous.content.missing_materials:
            raise RequestError(422, "item_material_missing", "请先补齐题目注明的缺失材料。")
        try:
            previous.content.check_ready()
        except ValueError as error:
            raise RequestError(422, "item_incomplete", str(error)) from error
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
        retirement_reason=cmd.retirement_reason,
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

    async def protect_course(self, db: AsyncConnection, course: UUID) -> None:
        await self.sources.domain(db, course, lock=True)

    async def require_answerable(self, db: AsyncConnection, course: UUID, fixed: Ref) -> None:
        """出示后只检查停用，不用新供题条件重审原题。调用方已持有课程写锁。"""
        status = await db.scalar(
            text("SELECT status FROM domain.bank_entry WHERE course_id=:course AND item_id=:item"),
            {"course": course, "item": UUID(fixed.id)},
        )
        payload = await read_use_payload(db, fixed) if fixed.path else None
        if status == "retired" or (
            payload and payload.get("assessment_rule") == 2 and not await valid_issued(db, fixed)
        ):
            raise RequestError(409, "item_retired", "本题已停用，不计入评价。请跳过本题。")

    async def lock_presented(
        self, db: AsyncConnection, course: UUID, fixed: Ref, request: UUID, *, admit: AdmitItem
    ) -> NotebookItem | None:
        """仅在调用方于同一事务实际新增来源时写锁面事件。"""
        item, change = await presented(db, course, fixed, await read_use_payload(db, fixed))
        return await self._admit(db, request, item, change, admit)

    async def admit_upload(
        self,
        db: AsyncConnection,
        course: UUID,
        question: CleanQuestion,
        request: UUID,
        *,
        admit: AdmitItem,
    ) -> NotebookItem | None:
        """调用者须先 protect_course，再取学习空间锁，收录和建题共用事务。"""
        domain = await self.sources.domain(db, course)
        item, change = await uploaded(db, course, domain, question)
        return await self._admit(db, request, item, change, admit)

    async def _admit(
        self,
        db: AsyncConnection,
        request: UUID,
        item: NotebookItem | None,
        change: BankChange | None,
        admit: AdmitItem,
    ) -> NotebookItem | None:
        if item is None or not await admit(item):
            return None
        if change:
            await self.append(db, uuid5(request, f"lock-face:{change.item_id}"), change)
        return item

    async def notebook_items(
        self, db: AsyncConnection, course: UUID, versions: set[tuple[UUID, int]]
    ) -> dict[tuple[UUID, int], NotebookItem]:
        return await notebook_items(db, course, versions)

    async def read(self, course: UUID, item: UUID, version: int | None) -> BankItemView:
        async with self.engine.begin() as db:
            await db.execute(text("SET TRANSACTION ISOLATION LEVEL REPEATABLE READ"))
            await self.sources.domain(db, course)
            return await read_item(db, course, item, version)

    async def read_for_parse(self, db: AsyncConnection, course: UUID, item: UUID) -> BankItemView:
        return await read_item(db, course, item)

    async def save_parsed(
        self,
        db: AsyncConnection,
        item: BankItemView,
        actor: Ref,
        request: UUID,
        content: BankItemContent | None,
        note: str = "",
    ) -> None:
        """解析在锁外运行，保存前必须在课程写锁内复读权限及修订号。"""
        domain = await self.sources.domain(db, item.course_id, lock=True)
        current = await read_item(db, item.course_id, item.item_id)
        if not current.can_reparse or current.revision != item.revision:
            raise RequestError(409, "item_changed", "解析期间题目发生变更，未覆盖。")
        if content is None:
            if (
                current.revision != 1
                or current.version != 1
                or current.selected_version
                or not current.trace
                or current.trace.note != AUTO_INTAKE
            ):
                raise RequestError(409, "item_changed", "只能移出未经处理的自动收录原题。")
            command = BankCommand(
                request_id=str(request),
                action="retire",
                item_id=item.item_id,
                expected_revision=1,
                retirement_reason="ordinary",
                change_note=note,
            )
            change = plan_change(item.course_id, domain, item.item_id, actor, command, current)
            await self.append(db, request, change.model_copy(update={"action": "lecture"}))
            return
        # 仅供讲解依据不足时原样保留占位正文，记录阻止核验的原因。
        if not (
            content.missing_materials
            and content
            == current.content.model_copy(update={"missing_materials": content.missing_materials})
        ):
            await self.check_content(db, item.course_id, content, current)
        cmd = BankCommand(
            request_id=str(request),
            action="revise",
            item_id=item.item_id,
            expected_revision=item.revision,
            content=content,
            change_note="教材原题结构化解析与独立复核" + ("。重点核对：" + note if note else ""),
        )
        await self.append(
            db, request, plan_change(item.course_id, domain, item.item_id, actor, cmd, current)
        )

    async def list_items(
        self,
        course: UUID,
        status: BankStatus | None,
        source: OriginKind | None,
        task_id: UUID | None,
        cursor: UUID | None,
        limit: int,
        question_type: QuestionType | None = None,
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
                WHERE e.course_id=:course AND NOT e.lecture_only
                  AND (CAST(:status AS text) IS NULL OR e.status=:status)
                  AND (CAST(:source AS text) IS NULL OR v.content #>> '{source,kind}'=:source)
                  AND (CAST(:question_type AS text) IS NULL
                       OR v.content->>'question_type'=:question_type)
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
                        "question_type": question_type,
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

    async def matching_items(
        self, db: AsyncConnection, course: UUID, item_id: UUID | None
    ) -> list[BankItemView]:
        if item_id:
            item = await read_item(db, course, item_id)
            return [] if item.status == "retired" else [item]
        ids = await db.scalars(
            text(
                "SELECT item_id FROM domain.bank_entry WHERE course_id=:course "
                "AND status<>'retired' ORDER BY item_id"
            ),
            {"course": course},
        )
        return [await read_item(db, course, k) for k in ids]

    async def add_published_matches(
        self,
        db: AsyncConnection,
        course: UUID,
        actor: Ref,
        request: UUID,
        item: BankItemView,
        tasks: dict[str, TaskRef],
        assignments: list[BankTaskAssignment],
    ) -> None:
        domain = await self.sources.domain(db, course, lock=True)
        current = await read_item(db, course, item.item_id)
        if (
            current.version != item.version
            or current.status == "retired"
            or any(a.item_id != item.item_id or a.item_version != item.version for a in assignments)
        ):
            raise RequestError(409, "item_changed", "题目版本已变化，请重新比对。")
        task_refs = set(tasks.values())
        retained = {(a.unit_key, tasks[a.task_key]) for a in assignments}
        for old in current.links:
            if (
                old.origin == "automatic"
                and old.item_version == item.version
                and old.task_ref in task_refs
                and (old.unit_key, old.task_ref) not in retained
            ):
                latest = await read_item(db, course, item.item_id)
                await self.append_assignment(
                    db,
                    request,
                    domain,
                    actor,
                    latest,
                    old,
                    "当前复核已排除此自动关联",
                    active=False,
                )
        for assignment in assignments:
            ref = tasks[assignment.task_key]
            current = await read_item(db, course, assignment.item_id)
            if current.version != assignment.item_version or current.status == "retired":
                raise RequestError(409, "item_changed", "题目版本已变化，请重新比对。")
            # 包含已取消的人工关联，后台补配不得复活管理员刚删除的一项。
            decided = await db.scalar(
                text("""
                SELECT 1 FROM domain.item_task_link WHERE origin='manual'
                    AND item_id=:i AND item_version=:v AND unit_key=:u
                    AND task_id=:t AND task_version=:tv
                """),
                {
                    "i": current.item_id,
                    "v": current.version,
                    "u": assignment.unit_key,
                    "t": ref.object_id,
                    "tv": ref.version,
                },
            )
            if decided:
                continue
            link = BankLink(
                item_version=current.version,
                unit_key=assignment.unit_key,
                task_ref=ref,
                can_assess=assignment.can_assess and current.selected_version == current.version,
                requirement_ids=assignment.requirement_ids,
                rationale=assignment.rationale,
                origin=assignment.origin,
            )
            check_link(current, link)
            if link in current.links:
                continue
            await self.append_assignment(
                db, request, domain, actor, current, link, "课程全量比对配题"
            )

    async def append_assignment(
        self,
        db: AsyncConnection,
        request: UUID,
        domain: UUID,
        actor: Ref,
        current: BankItemView,
        link: BankLink,
        note: str,
        *,
        active: bool = True,
    ) -> None:
        """可信的后台比对与发布步骤保留配题原始来源；管理员接口独立校验命令。"""
        await self.append(
            db,
            request,
            BankChange(
                course_id=current.course_id,
                domain_id=domain,
                item_id=current.item_id,
                revision=current.revision + 1,
                version=current.version,
                selected_version=current.selected_version,
                status=current.status,
                action="link" if active else "unlink",
                change_note=note,
                actor=actor,
                content=None,
                link=link,
            ),
        )

    async def textbook_candidates(self, course: UUID, tree: UUID) -> BankCandidates:
        async with self.engine.connect() as db:
            await self.sources.domain(db, course)
            return BankCandidates(
                items=textbook_items(tree, await self.sources.tree_nodes(db, course, tree))
            )

    async def backfill_textbook(
        self, course: UUID, principal: UUID, tree: UUID
    ) -> TextbookIntakeResult:
        """对旧发布版复用正常收题事务；已核对、修订和停用的题均保留。"""
        actor = Ref(owner="product", type="account", id=str(principal))
        async with self.engine.begin() as db:
            return await self.collect_textbook_items(db, course, actor, uuid4(), tree)

    async def current_anchors(
        self, db: AsyncConnection, edition: UUID
    ) -> dict[tuple[str, str], tuple[UUID, int, int, bool]]:
        rows = await db.execute(
            text("""
            SELECT DISTINCT ON (r.task_key,r.role) r.task_key,r.role,r.item_id,
            r.item_version,r.revision,
              e.status='approved' AND e.selected_version=r.item_version AS usable
            FROM domain.anchor_reference r JOIN domain.bank_entry e USING(item_id)
            WHERE r.edition_id=:id ORDER BY r.task_key,r.role,r.revision DESC
        """),
            {"id": edition},
        )
        return {
            (r.task_key, r.role): (r.item_id, r.item_version, r.revision, bool(r.usable))
            for r in rows
        }

    async def bind_anchor(
        self, db: AsyncConnection, course: UUID, actor: Ref, request: UUID, binding: AnchorBinding
    ) -> tuple[UUID, int]:
        """课程写锁内按完整题版复用。基准身份只由正式引用表达。"""
        domain = await self.sources.domain(db, course, lock=True)
        rows = await db.execute(
            text("""
            SELECT e.item_id,e.status,e.selected_version,v.version,v.content
            FROM domain.bank_entry e JOIN domain.object_version v ON v.object_id=e.item_id
            WHERE e.course_id=:course AND v.content->>'statement'=:stem
            AND v.version=(SELECT max(u.version) FROM domain.object_version u WHERE
            u.object_id=e.item_id)
            ORDER BY e.item_id
        """),
            {"course": course, "stem": binding.content.statement},
        )
        target = binding.content.model_dump(mode="json", exclude={"title", "source"})
        item = None
        version = 1
        for row in rows:
            old = BankItemContent.model_validate(row.content)
            if old.model_dump(mode="json", exclude={"title", "source"}) != target:
                continue
            if row.status != "approved" or row.selected_version != row.version:
                raise RequestError(
                    409,
                    "anchor_unavailable",
                    f"{binding.task_key} · {binding.role} 命中待核验或停用题，请重新出题。",
                )
            if (
                binding.revision
                or not isinstance(old.source, GeneratedOrigin)
                or not await db.scalar(
                    text("""SELECT 1 FROM domain.anchor_reference WHERE item_id=:item
                    AND item_version=:iv AND task_id=:task AND task_version=:tv
                    AND role=:role AND proof->>'approval'<>''"""),
                    {
                        "item": row.item_id,
                        "iv": row.version,
                        "task": binding.task.object_id,
                        "tv": binding.task.version,
                        "role": binding.role,
                    },
                )
            ):
                raise RequestError(409, "anchor_duplicate", "命中旧题或非本任务基准，需另选新题。")
            item, version = row.item_id, row.version
        if item is None:
            item = uuid4()
            create = BankCommand(
                request_id=str(request),
                action="create",
                content=binding.content,
                change_note="基准题通过盲解和逐项复核",
            )
            await self.append(db, request, plan_change(course, domain, item, actor, create, None))
            previous = await self.read_for_parse(db, course, item)
            approve = BankCommand(
                request_id=str(request),
                action="approve",
                item_id=item,
                expected_revision=previous.revision,
                change_note="领域模型基准题核验入库",
            )
            await self.append(
                db, request, plan_change(course, domain, item, actor, approve, previous)
            )
        current = (await self.current_anchors(db, binding.edition)).get(
            (binding.task_key, binding.role)
        )
        if binding.revision != (current[2] if current else 0):
            raise RequestError(409, "anchor_changed", "基准引用已更新，请刷新。")
        await db.execute(
            text("""
            INSERT INTO domain.anchor_reference(edition_id,task_key,role,revision,task_id,
            task_version,item_id,item_version,proof,request_id)
            VALUES (:id,:key,:role,:rev,:task,:version,:item,:iv,CAST(:proof AS jsonb),:request)
        """),
            {
                "id": binding.edition,
                "key": binding.task_key,
                "role": binding.role,
                "rev": binding.revision + 1,
                "task": binding.task.object_id,
                "version": binding.task.version,
                "item": item,
                "iv": version,
                "proof": binding.proof,
                "request": request,
            },
        )
        return item, version

    async def collect_textbook_items(
        self, db: AsyncConnection, course: UUID, actor: Ref, request: UUID, tree: UUID
    ) -> TextbookIntakeResult:
        """课程锁覆盖原题查重与题库事件提交，并与正常发布共用外层事务。"""
        domain = await self.sources.domain(db, course, lock=True)
        candidates = textbook_items(tree, await self.sources.tree_nodes(db, course, tree))
        known = await self.textbook_entries(db, course, tree, candidates)
        ids: list[UUID] = []
        created = 0
        for content in candidates:
            origin = content.source
            assert isinstance(origin, TextbookOrigin) and origin.question_node_id is not None
            root = origin.question_node_id
            if root in known:
                if (existing := known[root]) is not None:
                    ids.append(existing)
                continue
            # 已收录的题按课程、树版和题根复用。清空后另批重建必须与旧题号隔离。
            identity = uuid5(request, f"textbook-item:{course}:{tree}:{root}")
            cmd = BankCommand(
                request_id=str(request),
                action="create",
                content=content,
                change_note=AUTO_INTAKE,
            )
            change = plan_change(course, domain, identity, actor, cmd, None)
            await self.append(db, request, change)
            ids.append(identity)
            created += 1
        return TextbookIntakeResult(created=created, existing=len(ids) - created, item_ids=ids)

    async def textbook_entries(
        self, db: AsyncConnection, course: UUID, tree: UUID, candidates: list[BankItemContent]
    ) -> dict[UUID, UUID | None]:
        """旧题没有独立题根字段，仅在其原文节点唯一命中一题时复用。"""
        roots = {
            item.source.question_node_id
            for item in candidates
            if isinstance(item.source, TextbookOrigin) and item.source.question_node_id is not None
        }
        rows = await db.execute(
            text("""
            SELECT e.item_id,e.lecture_only,v.content->'source' AS source
            FROM domain.bank_entry e
            JOIN domain.object_version v ON (v.object_id,v.version)=(e.item_id,1)
            WHERE e.course_id=:course AND v.content #>> '{source,kind}'='textbook'
              AND v.content #>> '{source,tree_id}'=:tree ORDER BY e.item_id
        """),
            {"course": course, "tree": str(tree)},
        )
        known: dict[UUID, UUID | None] = {}
        for row in rows:
            source = TextbookOrigin.model_validate(row.source)
            matches = (
                {source.question_node_id}
                if source.question_node_id
                else roots.intersection(source.node_ids)
            )
            if len(matches) == 1:
                known.setdefault(next(iter(matches)), None if row.lecture_only else row.item_id)
        return known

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
        if not content.structured or any(not u.prompt.strip() for u in content.units):
            raise RequestError(422, "missing_prompt", "请将设问从公共题干中分离，逐问填写。")
        if previous and source != previous.content.source:
            raise RequestError(422, "source_changed", "同题修订须保留原始出处。")
        if previous is None and isinstance(source, ExternalOrigin):
            raise RequestError(422, "external_reserved", "外部题目须从确认收录流程创建。")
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
            if previous is None and (source.question_node_id is not None or source.clips):
                originals = textbook_items(source.tree_id, list(nodes.values()))
                if not any(original.source == source for original in originals):
                    raise RequestError(422, "textbook_source_mismatch", "原题身份或原页选区不符。")
                entries = await self.textbook_entries(db, course, source.tree_id, originals)
                if source.question_node_id in entries:
                    raise RequestError(
                        409, "textbook_already_collected", "本版原题已收录，请在课程题库中修订。"
                    )
        knowledge = {
            (ref.object_id, ref.version): ref
            for unit in content.units
            for solution in unit.solutions
            for ref in solution.kc_refs
        }
        for kc in knowledge.values():
            await require_course_member(db, self.sources, course, kc)

    async def append(self, db: AsyncConnection, request: UUID, change: BankChange) -> None:
        scope = ("course", change.course_id)
        draft = change_event(request, change)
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
                SELECT input_hash,normalized_input,result_ref FROM domain.command_receipt
                WHERE receipt_id=:id
            """),
                    {"id": request},
                )
            ).one_or_none()
            if receipt:
                if receipt.input_hash != signature:
                    # 旧收据未包含后来新增的可选出处字段，按同一合同补默认值后比较。
                    saved = BankCommand.model_validate_json(
                        canonical_json(receipt.normalized_input)
                    )
                    if saved != command:
                        raise RequestError(
                            409, "request_conflict", "此请求编号已用于另一项题库决定。"
                        )
                return BankReceipt.model_validate_json(canonical_json(receipt.result_ref))
            identity = command.item_id or uuid5(request, "new-bank-item")
            previous = await read_item(db, course, identity) if command.item_id else None
            actor = Ref(owner="product", type="account", id=str(principal))
            if command.link is not None:
                raise RequestError(
                    422, "runtime_task_selection", "课程题目的适用性在本次供题时核对。"
                )
            if command.content and command.content.initial_clips is not None:
                # 手工修订后的配图不再是本次自动复核结果。
                command = command.model_copy(
                    update={"content": command.content.model_copy(update={"initial_clips": None})}
                )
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
        if assignments:
            await self.sources.domain(db, course_id, lock=True)
        for assignment in assignments:
            fixed = await read_item(db, course_id, assignment.item_id, assignment.item_version)
            try:
                check_link(fixed, assignment)
            except RequestError as exc:
                raise RequestError(
                    exc.status, exc.code, f"任务 {assignment.task_key}：{exc.message}"
                ) from exc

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
                requirement_ids=assignment.requirement_ids,
                rationale=assignment.rationale,
                origin=assignment.origin,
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
            await self.append_assignment(
                db, request, domain, actor, current, link, "课程模型发布配题"
            )
