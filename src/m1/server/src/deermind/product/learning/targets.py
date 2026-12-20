"""用所选教材版本和 Claim 修订保存课程的学习目标。"""

from collections.abc import Awaitable, Callable, Mapping
from datetime import UTC, datetime
from hashlib import sha256
from uuid import NAMESPACE_URL, UUID, uuid4, uuid5

from deermind.abstractions.command_receipts import CommandReceipt
from deermind.abstractions.encoding import canonical_json
from deermind.abstractions.event_reading import EventPartRef
from deermind.abstractions.events import EventDraft, FactRecord, InlineContent, ProducerAccess, Ref
from deermind.foundation.system.events.store import lock_scope_sequence
from deermind.foundation.system.public.errors import Issue, RequestError
from deermind.foundation.system.public.receipts import ReceiptQuery, ReceiptView
from deermind.product.learning import target_facts as facts
from deermind.product.learning.book_chapters import association, published
from deermind.product.learning.catalog import check_guides
from deermind.product.learning.requirements import ConditionResolver, prepare_item
from deermind.product.materials.chapter_associations import AssociationFact
from deermind.product.materials.receiving import MaterialReceiving, cursor_position
from deermind.product.persistence.receipts import (
    claim_request,
    complete_request,
    find_completed_request,
)
from deermind.product.public.chapter_associations import ChapterAssociationView
from deermind.product.public.learning_targets import (
    SAVE_TARGET,
    CreateTarget,
    DeleteTarget,
    GoalItem,
    GoalItemDraft,
    GoalItemFields,
    ReviseTarget,
    TargetCommand,
    TargetDetail,
    TargetList,
    TargetReceipt,
    TargetRef,
)
from deermind.spaces.evaluation.public import ClaimDetail, ClaimRef, ClaimView
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncConnection

type ClaimReader = Callable[[UUID, int | None], Awaitable[ClaimDetail]]


class TargetDefinitions:
    """将教材范围、Claim 修订和方法要求固定在每个目标版本上。"""

    def __init__(
        self,
        materials: MaterialReceiving,
        claims: ClaimReader,
        resolve: ConditionResolver,
        require_members: Callable[[AsyncConnection, UUID, UUID, set[ClaimRef]], Awaitable[None]],
    ) -> None:
        self.materials = materials
        self.engine = materials.engine
        self.claims = claims
        self.resolve = resolve
        self.require_members = require_members

    async def _book(self, db: AsyncConnection, textbook: UUID, *, lock: bool = False) -> UUID:
        row = (
            await db.execute(
                text("SELECT import_id,domain_id FROM product.textbook WHERE textbook_id=:id"),
                {"id": textbook},
            )
        ).one_or_none()
        if row is None:
            raise RequestError(404, "not_found", "找不到此教材。")
        # 读取并校验导入记录状态，必要时持锁防并发修订。
        await self.materials.read_import(db, row.import_id, lock=lock)
        return row.domain_id

    async def chapter_basis(
        self,
        db: AsyncConnection,
        book: UUID,
        item: GoalItemFields,
        claim: ClaimView,
        extraction: UUID | None = None,
    ) -> dict[UUID, ChapterAssociationView]:
        """将目标方法和章节绑定到所选任务版本适用的章节关联。"""
        task = claim.definition.task_ref
        if extraction:
            value = await published(db, book, extraction)
            return {
                r.chapter_id: association(extraction, r)
                for r in value.entries
                if r.task_ref == task
                and (claim.definition.aspect_rules or r.chapter_id in item.chapter_refs)
            }
        rows = (
            await db.execute(
                text(
                    "SELECT chapter_id,to_jsonb(a)-'source_event_id' AS body "
                    "FROM product.chapter_association a WHERE textbook_id=:book "
                    "AND chapter_id=ANY(:chapters) AND active "
                    "AND task_id=:task AND task_version=:version"
                ),
                {
                    "book": book,
                    "chapters": item.chapter_refs,
                    "task": task.object_id,
                    "version": task.version,
                },
            )
        ).all()
        return {
            row.chapter_id: AssociationFact.model_validate_json(canonical_json(row.body)).view()
            for row in rows
        }

    async def _build(
        self,
        db: AsyncConnection,
        body: CreateTarget | ReviseTarget,
        claims: Mapping[ClaimRef, ClaimView],
        prior: set[UUID],
    ) -> tuple[list[GoalItem], list[Issue], list[Ref]]:
        items: list[GoalItem] = []
        gaps: list[Issue] = []
        refs: dict[str, Ref] = {}
        seen: set[UUID] = set()
        selected_tasks: set[UUID] = set()
        source = (
            await published(db, body.textbook_id, body.extraction_id)
            if body.items and body.textbook_id and body.extraction_id
            else None
        )
        for index, draft in enumerate(body.items):
            assert source is not None
            if draft.item_id in seen:
                # 同一批内目标项标识不得重复。
                raise RequestError(400, "invalid_reference", "目标项不能重复。")
            claim = claims[draft.claim_ref]
            task_id = claim.definition.task_ref.object_id
            rules = claim.definition.aspect_rules
            if (
                not rules
                or claim.definition.methods
                or any(not r.criterion_ids or r.aspect_code == "retention" for r in rules)
            ):
                raise RequestError(409, "invalid_reference", "请选择采用任务整体评价的评估标准。")
            if task_id in selected_tasks:
                raise RequestError(400, "invalid_reference", "同一任务只能选择一次。")
            selected_tasks.add(task_id)
            entries = [e for e in source.entries if e.task_ref == claim.definition.task_ref]
            if not entries or entries[0].assessment_requirements is None:
                raise RequestError(409, "invalid_reference", "所选领域模型缺少该任务的评估要求。")
            expected = entries[0].assessment_requirements
            if (
                any(
                    entry.assessment_basis != "task_requirements"
                    or entry.assessment_requirements != expected
                    or entry.knowledge != entries[0].knowledge
                    for entry in entries
                )
                or len(rules) != len(expected.assessed_aspects())
                or {r.aspect_code for r in rules} != expected.assessed_aspects()
            ):
                raise RequestError(
                    409, "invalid_reference", f"《{entries[0].name}》的任务定义或评估方面不一致。"
                )
            chapters = {e.chapter_id: association(source.edition_id, e) for e in entries}
            if not chapters or (
                draft.chapter_refs
                and (
                    len(draft.chapter_refs) != len(chapters)
                    or set(draft.chapter_refs) != chapters.keys()
                )
            ):
                raise RequestError(
                    409, "invalid_reference", "所选任务必须采用模型中定义的全部章节范围。"
                )
            draft = draft.model_copy(
                update={"chapter_refs": list(chapters), "title": entries[0].name}
            )
            item, missing, sources = prepare_item(
                draft, claim, chapters, prior, f"/items/{index}", self.resolve
            )
            items.append(item)
            gaps.extend(missing)
            refs.update((ref.id, ref) for ref in sources)
            seen.add(item.item_id)
        return items, gaps, list(refs.values())

    async def detail(self, target_id: UUID, revision: int | None) -> TargetDetail:
        """指定修订时回读该版本，否则返回目标头指向的版本。"""
        async with self.engine.connect() as db:
            row = (
                await db.execute(
                    text(
                        "SELECT v.textbook_id,v.domain_id,v.source_event_id, EXISTS (SELECT 1 FROM "
                        "product.application_head a WHERE a.target_id=h.target_id) AS published "
                        "FROM product.learning_target h "
                        "JOIN product.learning_target_version v USING(target_id) "
                        "WHERE h.target_id=:id AND (NOT h.deleted OR CAST(:revision AS bigint) "
                        "IS NOT NULL) "
                        "AND v.revision=COALESCE(:revision,h.head_revision)"
                    ),
                    {"id": target_id, "revision": revision},
                )
            ).one_or_none()
        if row is None:
            # 未命中目标或其指定版本。
            raise RequestError(404, "not_found", "找不到此学习目标修订。")
        result = await self.materials.reader.read_facts(
            "learning_target",
            target_id,
            row.source_event_id,
            expected_event_type=facts.EVENT,
            refs=[EventPartRef(event_id=row.source_event_id, record_id=str(target_id), path="")],
        )
        parts = result["items"]
        assert isinstance(parts, list) and isinstance(parts[0], dict)
        snapshot = facts.TargetVersion.model_validate_json(canonical_json(parts[0]["content"]))
        return TargetDetail(
            target=snapshot.as_view(row.textbook_id, row.domain_id, published=row.published)
        )

    async def list_targets(
        self, principal: UUID, textbook_id: UUID | None, cursor: str | None, limit: int
    ) -> TargetList:
        """使目标列表游标与当前操作人和教材筛选一致。"""
        token = sha256(f"{principal}:{textbook_id}:targets".encode()).hexdigest()
        after = cursor_position(cursor, token)
        async with self.engine.connect() as db:
            if textbook_id is not None:
                await self._book(db, textbook_id)
            rows = (
                await db.execute(
                    text(
                        "SELECT target_id,head_revision FROM product.learning_target "
                        "WHERE NOT deleted AND (CAST(:book AS uuid) IS NULL OR "
                        "textbook_id=:book) AND "
                        "(CAST(:after AS uuid) IS NULL OR target_id>:after) "
                        "ORDER BY target_id LIMIT :limit"
                    ),
                    {"book": textbook_id, "after": after, "limit": limit + 1},
                )
            ).all()
        return TargetList(
            items=[
                (await self.detail(row.target_id, row.head_revision)).target for row in rows[:limit]
            ],
            next_cursor=f"{token}.{rows[limit - 1].target_id}" if len(rows) > limit else None,
        )

    async def _replay(self, saved: CommandReceipt) -> TargetReceipt:
        ref = saved.result_ref
        assert ref is not None and ref.revision is not None
        return TargetReceipt(
            request_ref=saved.request_ref, result=await self.detail(UUID(ref.id), ref.revision)
        )

    async def receipt(
        self, principal: UUID, _session: UUID, query: ReceiptQuery
    ) -> ReceiptView[TargetDetail]:
        """从目标请求收据定位原版本，并按该版本组装目标结果。"""
        async with self.engine.connect() as db:
            saved = await find_completed_request(
                db, principal, SAVE_TARGET, query.resource_id, query.request_id
            )
        if saved is None:
            # 无已完成收据，交由调用方按首次请求处理。
            return ReceiptView[TargetDetail](receipt_state="not_found")
        reply = await self._replay(saved)
        return ReceiptView[TargetDetail](
            receipt_state="completed", receipt_ref=reply.request_ref, result=reply.result
        )

    async def save(self, principal: UUID, body: TargetCommand) -> TargetReceipt:
        """保存目标版本和对应收据，按固定 Claim、章节关联和教学指引复核要求。"""
        normalized = body.model_dump(mode="json")
        deleting = isinstance(body, DeleteTarget)
        existing = isinstance(body, (ReviseTarget, DeleteTarget))
        target_id = body.target_id if existing else uuid4()
        expected = body.expected_revision if existing else None
        previous = (await self.detail(target_id, expected)).target if existing else None
        if isinstance(body, DeleteTarget):
            assert previous is not None
            body = ReviseTarget(
                action="update",
                target_id=target_id,
                expected_revision=body.expected_revision,
                request_id=body.request_id,
                textbook_id=previous.textbook_id,
                domain_id=previous.domain_id,
                title=previous.title,
                activity_guides=previous.activity_guides,
                extraction_id=previous.extraction_id,
                assessment_id=previous.assessment_id,
                items=[GoalItemDraft(**i.model_dump()) for i in previous.items],
            )
        book = body.textbook_id
        receipt_scope = book or (target_id if existing else uuid5(NAMESPACE_URL, body.request_id))
        async with self.engine.connect() as db:
            saved = await find_completed_request(
                db, principal, SAVE_TARGET, receipt_scope, body.request_id, normalized
            )
            domain = (
                await self._book(db, book)
                if book and not deleting and not saved
                else body.domain_id
            )
        if saved is not None:
            return await self._replay(saved)
        if body.domain_id and body.domain_id != domain:
            raise RequestError(409, "invalid_reference", "所选课程不属于此领域。")
        if (
            body.extraction_id
            and not book
            or body.assessment_id
            and not body.extraction_id
            or body.items
            and not body.assessment_id
        ):
            raise RequestError(409, "invalid_reference", "请按课程、领域模型、评估标准选择任务。")
        prior_items: set[UUID] = {item.item_id for item in previous.items} if previous else set()
        claims: dict[ClaimRef, ClaimView] = {}
        for item in [] if deleting else body.items:
            ref = item.claim_ref
            if ref not in claims:
                # 同一 Claim 引用只读取一次，结果缓存复用。
                claim = (await self.claims(ref.claim_id, ref.revision)).claim
                if claim.definition.domain_id != domain:
                    raise RequestError(409, "invalid_reference", "Claim 不属于该教材领域。")
                claims[ref] = claim
        async with self.engine.connect() as db:
            if deleting and previous:
                items, gaps, chapter_refs = (
                    previous.items,
                    previous.gaps,
                    previous.chapter_basis_refs,
                )
            else:
                items, gaps, chapter_refs = await self._build(db, body, claims, prior_items)
        now = datetime.now(UTC)
        revision = (expected or 0) + 1
        actor = Ref(owner="product", type="account", id=str(principal))
        target_ref = TargetRef(target_id=target_id, revision=revision)
        reference = Ref(
            owner="product", type="learning_target", id=str(target_id), revision=revision
        )
        scope = ("learning_target", target_id)
        access = ProducerAccess("product", actor, frozenset({scope}))
        request = uuid4()
        head = facts.TargetHead(
            target_id=target_id,
            textbook_id=book,
            deleted=deleting,
            head_revision=revision,
            created_at=now,
        )
        snapshot = facts.TargetVersion(
            textbook_id=book,
            domain_id=domain,
            activity_guides=body.activity_guides,
            extraction_id=body.extraction_id,
            assessment_id=body.assessment_id,
            target_id=target_id,
            revision=revision,
            title=body.title,
            items=items,
            chapter_basis=chapter_refs,
            gaps=gaps,
            actor_ref=actor,
            created_at=now,
        )
        change = facts.LearningTargetSaved(
            target_ref=target_ref,
            previous_target_ref=(
                TargetRef(target_id=target_id, revision=expected) if expected is not None else None
            ),
            textbook_id=book,
            request_ref=request,
            records=[
                FactRecord(
                    record_id=str(target_id) if kind == facts.VERSION else f"{target_id}-head",
                    record_type=kind,
                    schema_version=1,
                    content=InlineContent(storage="inline", value=value.model_dump(mode="json")),
                )
                for kind, value in ((facts.HEAD, head), (facts.VERSION, snapshot))
            ],
        )
        draft = EventDraft(
            uuid4(),
            facts.EVENT,
            1,
            *scope,
            reference,
            change.model_dump(mode="json"),
            body.request_id,
        )
        prepared = await self.materials.attachments.prepare(self.materials.events, access, (draft,))
        async with self.engine.begin() as db:
            receipt = await claim_request(
                db,
                principal_id=str(principal),
                action=SAVE_TARGET,
                scope_id=str(receipt_scope),
                request_id=body.request_id,
                normalized_input=normalized,
                reserved_ref=request,
            )
            if receipt.result_ref is None:
                # 本事务抢到收据身份，进入持锁校验与落事件流程。
                if book:
                    await self._book(db, book, lock=True)
                elif domain and not deleting:
                    await self.materials.domain.lock_active_domain(db, domain)
                if not deleting:
                    await check_guides(db, body.activity_guides)
                    if book and body.extraction_id:
                        await published(db, book, body.extraction_id)
                    if body.extraction_id and body.assessment_id:
                        await self.require_members(
                            db, body.extraction_id, body.assessment_id, set(claims)
                        )
                current = (
                    await db.execute(
                        text(
                            "SELECT head_revision,deleted FROM product.learning_target "
                            "WHERE target_id=:id FOR UPDATE"
                        ),
                        {"id": target_id},
                    )
                ).one_or_none()
                if expected != (current.head_revision if current else None):
                    # 持锁后复核基线修订号，防止并发覆盖。
                    raise RequestError(409, "revision_conflict", "学习目标已变化，请重新读取。")
                if current and current.deleted:
                    raise RequestError(404, "not_found", "学习目标已删除。")
                if deleting:
                    if await db.scalar(
                        text("SELECT 1 FROM product.learning_space WHERE target_id=:id LIMIT 1"),
                        {"id": target_id},
                    ):
                        raise RequestError(
                            409, "target_in_use", "已有学习空间使用此目标，无法删除。"
                        )
                elif current and await db.scalar(
                    text("SELECT 1 FROM product.application_head WHERE target_id=:id"),
                    {"id": target_id},
                ):
                    raise RequestError(409, "target_published", "已发布的学习目标只能查看。")
                for item in [] if deleting else items:
                    assert book is not None
                    chapters = await self.chapter_basis(
                        db, book, item, claims[item.claim_ref], body.extraction_id
                    )
                    if len(chapters) != len(item.chapter_refs) or any(
                        value.association_ref not in chapter_refs for value in chapters.values()
                    ):
                        # 章节关联在并发期间被改动，需重选后重试。
                        raise RequestError(409, "revision_conflict", "章节关联已变化，请重新选择。")
                sequence = await lock_scope_sequence(db, *scope)
                (stored,) = await self.materials.events.append(
                    db,
                    access,
                    prepared,
                    commit_id=uuid4(),
                    correlation_id=request,
                    expected_seq={scope: sequence},
                )
                await facts.project(db, stored)
                await complete_request(db, receipt, reference)
                return TargetReceipt(
                    request_ref=request, result=TargetDetail(target=snapshot.as_view(book))
                )
        return await self._replay(receipt)
