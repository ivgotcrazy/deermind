"""按选定版本核对课程材料，并保存供发布复核的检查快照。"""

from collections.abc import Awaitable, Callable
from datetime import UTC, datetime
from uuid import UUID, uuid4

from deermind.abstractions.encoding import canonical_json
from deermind.abstractions.events import ProducerAccess, Ref
from deermind.foundation.system.events.store import lock_scope_sequence
from deermind.foundation.system.public.errors import RequestError
from deermind.foundation.system.public.receipts import ReceiptQuery, ReceiptView
from deermind.product.learning import course_facts as facts
from deermind.product.learning.book_chapters import chapters as edition_chapters
from deermind.product.learning.readiness import MethodCheck, issue, prepare_course
from deermind.product.learning.targets import TargetDefinitions
from deermind.product.materials.chapter_associations import AssociationFact
from deermind.product.persistence.receipts import (
    claim_request,
    complete_request,
    find_completed_request,
)
from deermind.product.public.courses import (
    CHECK_COURSE,
    ApplicationHead,
    ChapterSelection,
    ChapterSnapshot,
    CourseCheckCommand,
    CourseCheckReceipt,
    CourseCheckResult,
    PurposeCheck,
)
from deermind.spaces.interaction.public import ConfigView
from pydantic import TypeAdapter
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncConnection

type ConfigReader = Callable[[Ref], Awaitable[ConfigView]]
REFS = TypeAdapter(list[Ref])


def view(check: facts.CheckRow) -> CourseCheckResult:
    """从已保存的检查行还原结果，保留检查时的阻断项和基线。"""
    return CourseCheckResult(
        check_ref=facts.ref("application_check", check.check_id),
        base_application_ref=check.base_application_ref,
        proposed_application=check.proposed_application,
        changes=[
            issue(
                "chapters_selected", "/chapters", f"本次核对 {len(check.input.chapters)} 个章节。"
            )
        ],
        readiness=check.purpose_checks,
        can_apply=not check.blockers,
    )


class CourseChecks:
    """读取应用基线和教材输入，为确认发布固定所见的课程检查结果。"""

    def __init__(
        self, targets: TargetDefinitions, configs: ConfigReader, check_methods: MethodCheck
    ) -> None:
        self.targets = targets
        self.materials = targets.materials
        self.engine = targets.engine
        self.configs = configs
        self.check_methods = check_methods

    async def head(self, textbook: UUID, target: UUID) -> ApplicationHead:
        """读取教材和目标组合的当前应用头，供下一次检查选择基线。"""
        async with self.engine.connect() as db:
            await self.book(db, textbook, lock=False)
            row = (
                await db.execute(
                    text("""
                        SELECT c.application_id, c.revision,
                            c.content_snapshot->'target_ref' AS target_ref,
                            c.content_snapshot->'readiness' AS readiness
                        FROM product.application_head h
                        JOIN product.course_application c
                            ON c.application_id=h.current_application_ref
                        WHERE h.textbook_id=:book AND h.target_id=:target
                    """),
                    {"book": textbook, "target": target},
                )
            ).one_or_none()
        return ApplicationHead(
            readiness=TypeAdapter(list[PurposeCheck]).validate_json(canonical_json(row.readiness))
            if row
            else [],
            application_ref=facts.ref("course_application", row.application_id) if row else None,
            application_version=row.revision if row else None,
            target_revision=row.target_ref["revision"] if row else None,
        )

    async def book(self, db: AsyncConnection, book: UUID, *, lock: bool) -> tuple[UUID, UUID, str]:
        """从有效导入读取教材信息，提交阶段可锁定导入行防止并发修改。"""
        row = (
            await db.execute(
                text(
                    "SELECT import_id,domain_id,metadata->>'title' AS title "
                    "FROM product.textbook WHERE textbook_id=:id"
                ),
                {"id": book},
            )
        ).one_or_none()
        if row is None:
            # 教材不存在或已删除。
            raise RequestError(404, "not_found", "找不到教材。")
        await self.materials.read_import(db, row.import_id, lock=lock)
        return row.import_id, row.domain_id, row.title

    async def current(
        self, db: AsyncConnection, textbook: UUID, target: UUID
    ) -> facts.CourseRow | None:
        """读取教材和目标已发布的应用，尚未发布时返回空。"""
        raw = await db.scalar(
            text(
                "SELECT to_jsonb(a)-'source_event_id'-'revision' FROM product.application_head h "
                "JOIN product.course_application a ON a.application_id=h.current_application_ref "
                "JOIN product.learning_target t ON t.target_id=h.target_id AND NOT t.deleted "
                "WHERE h.textbook_id=:book AND h.target_id=:target"
            ),
            {"book": textbook, "target": target},
        )
        return None if raw is None else facts.CourseRow.model_validate_json(canonical_json(raw))

    async def fixed_check(self, db: AsyncConnection, reference: Ref) -> facts.CheckRow:
        """按 Product 检查引用读回原检查行，拒绝其他类型和未知编号。"""
        if reference.owner != "product" or reference.type != "application_check":
            # 引用主体或类型不是课程检查记录。
            raise RequestError(400, "invalid_reference", "请选择一条课程检查。")
        try:
            identity = UUID(reference.id)
        except ValueError as error:
            # 编号不是合法 UUID。
            raise RequestError(400, "invalid_reference", "课程检查编号无效。") from error
        raw = await db.scalar(
            text(
                "SELECT to_jsonb(c)-'source_event_id' FROM product.application_check c "
                "WHERE check_id=:id"
            ),
            {"id": identity},
        )
        if raw is None:
            # 检查记录已不存在。
            raise RequestError(404, "not_found", "找不到课程检查。")
        return facts.CheckRow.model_validate_json(canonical_json(raw))

    async def receipt(
        self, principal: UUID, _session: UUID, query: ReceiptQuery
    ) -> ReceiptView[CourseCheckResult]:
        """从已完成请求定位不可变检查，返回当时的就绪结果。"""
        async with self.engine.connect() as db:
            receipt = await find_completed_request(
                db,
                principal,
                CHECK_COURSE,
                query.resource_id,
                query.request_id,
            )
            if receipt is None or receipt.result_ref is None:
                # 无已完成回执，或回执尚未落结果。
                return ReceiptView[CourseCheckResult](receipt_state="not_found")
            result = view(await self.fixed_check(db, receipt.result_ref))
        return ReceiptView[CourseCheckResult](
            receipt_state="completed",
            receipt_ref=receipt.request_ref,
            result=result,
        )

    async def chapter(
        self,
        db: AsyncConnection,
        textbook: UUID,
        import_id: UUID,
        selection: ChapterSelection,
    ) -> ChapterSnapshot:
        """将所选章节、修订和正文引用限定在该教材有效的内容范围内。"""
        key = {"book": textbook, "id": selection.chapter_id, "import": import_id}
        row = (
            await db.execute(
                text(
                    "SELECT title,revision,page_refs FROM product.material_chapter "
                    "WHERE textbook_id=:book AND chapter_id=:id"
                ),
                key,
            )
        ).one_or_none()
        if row is None or row.revision != selection.revision:
            # 章节不存在，或章节版本与选择时不一致。
            raise RequestError(409, "check_stale", "选用章节已变化，请重新检查。")
        contents = (
            await db.execute(
                text(
                    "SELECT candidate_id,candidate_revision FROM product.material_content_current "
                    "WHERE import_id=:import AND chapter_id=:id AND validity='current'"
                ),
                key,
            )
        ).all()
        available = [
            facts.ref("material_candidate", item.candidate_id, item.candidate_revision)
            for item in contents
        ]
        canonical = {canonical_json(ref.model_dump(mode="json")) for ref in available}
        given = {canonical_json(ref.model_dump(mode="json")) for ref in selection.content_refs}
        if not given <= canonical or len(given) != len(selection.content_refs):
            # 所选内容中有失效项，或同一引用被重复选择。
            raise RequestError(409, "check_stale", "选用的内容已变化，请重新检查。")
        associations = (
            await db.scalars(
                text(
                    "SELECT to_jsonb(a)-'source_event_id' FROM product.chapter_association a "
                    "WHERE textbook_id=:book AND chapter_id=:id AND active ORDER BY association_id"
                ),
                key,
            )
        ).all()
        return ChapterSnapshot(
            title=row.title,
            chapter_id=selection.chapter_id,
            revision=row.revision,
            page_refs=REFS.validate_json(canonical_json(row.page_refs)),
            content_refs=sorted(selection.content_refs, key=lambda ref: ref.id),
            associations=[
                AssociationFact.model_validate_json(canonical_json(body)).view()
                for body in associations
            ],
        )

    async def validate_base(
        self, db: AsyncConnection, command: CourseCheckCommand
    ) -> facts.CourseRow | None:
        """核对当前应用及目标修订仍对应检查命令的基线。"""
        current = await self.current(db, command.textbook_id, command.target_ref.target_id)
        ref = facts.ref("course_application", current.application_id) if current else None
        if ref != command.expected_application_ref:
            # 当前已发布应用与命令所基于的版本不一致。
            raise RequestError(409, "check_stale", "当前课程已变化，请重新检查。")
        head = await db.scalar(
            text(
                "SELECT head_revision FROM product.learning_target "
                "WHERE textbook_id=:book AND target_id=:target AND NOT deleted FOR SHARE"
            ),
            {"book": command.textbook_id, "target": command.target_ref.target_id},
        )
        if head != command.target_ref.revision:
            # 学习目标版本已更新，检查所基于的目标过期。
            raise RequestError(409, "check_stale", "学习目标已变化，请重新检查。")
        return current

    async def selections(
        self,
        db: AsyncConnection,
        book: UUID,
        import_id: UUID,
        command: CourseCheckCommand,
    ) -> list[ChapterSnapshot]:
        """按目标所绑定的提炼版或旧教材关联定位参与检查的章节。"""
        extraction = await db.scalar(
            text(
                "SELECT extraction_id FROM product.learning_target_version "
                "WHERE target_id=:id AND revision=:r"
            ),
            {"id": command.target_ref.target_id, "r": command.target_ref.revision},
        )
        if extraction:
            available = {c.chapter_id: c for c in await edition_chapters(db, book, extraction)}
            selected: list[ChapterSnapshot] = []
            for item in command.chapters:
                chapter = available.get(item.chapter_id)
                if (
                    chapter is None
                    or chapter.revision != item.revision
                    or any(r not in chapter.content_refs for r in item.content_refs)
                ):
                    raise RequestError(409, "check_stale", "所选章节不属于该目标的教材版本。")
                selected.append(chapter)
            return selected
        return [await self.chapter(db, book, import_id, entry) for entry in command.chapters]

    async def check(self, principal: UUID, command: CourseCheckCommand) -> CourseCheckReceipt:
        """固定一个待确认的课程快照，准备期间教材、章节或目标变化时拒绝保存。"""
        textbook = command.textbook_id
        chapter_ids = {chapter.chapter_id for chapter in command.chapters}
        if len(chapter_ids) != len(command.chapters):
            raise RequestError(400, "invalid_reference", "选用章节不能重复。")
        scope = ("course_application", textbook)
        normalized = command.model_dump(mode="json")
        request = uuid4()
        async with self.engine.connect() as db:
            saved = await find_completed_request(
                db, principal, CHECK_COURSE, textbook, command.request_id, normalized
            )
            if saved is not None and saved.result_ref is not None:
                # 检查请求幂等重放，直接返回原检查结果。
                return CourseCheckReceipt(
                    request_ref=saved.request_ref,
                    result=view(await self.fixed_check(db, saved.result_ref)),
                )
        target = (
            await self.targets.detail(command.target_ref.target_id, command.target_ref.revision)
        ).target
        if target.textbook_id != textbook:
            raise RequestError(409, "invalid_reference", "学习目标不属于本课程教材。")
        if (
            not target.title.strip()
            or not target.extraction_id
            or not target.assessment_id
            or len(target.activity_guides) != 4
            or not target.items
            or any(
                not i.chapter_refs
                or not (i.aspects or i.methods)
                or any(not m.aspects or not m.chapter_refs for m in i.methods)
                for i in target.items
            )
        ):
            raise RequestError(409, "not_ready", "请补全目标名称、课程、活动和达标要求。")
        configs: dict[str, ConfigView] = {}
        # 逐份读取活动配置，并按活动类型归集。
        for reference in command.activity_config_refs:
            config = await self.configs(reference)
            key = config.definition.activity_type
            if key in configs:
                # 同一活动类型被选择了多份配置。
                raise RequestError(400, "invalid_reference", "每类活动只能选用一份配置。")
            configs[key] = config

        async with self.engine.begin() as db:
            import_id, domain, title = await self.book(db, textbook, lock=True)
            old = await self.validate_base(db, command)
            selected = await self.selections(db, textbook, import_id, command)
            chapters = list(selected)
            if old is not None and not target.extraction_id:
                # 保留上一版已选、本轮未改动也未剔除的章节，避免它们从快照中丢失。
                chapters.extend(
                    chapter
                    for chapter in old.content_snapshot.chapters
                    if chapter.chapter_id not in chapter_ids
                )
            snapshot, blockers = await prepare_course(
                db,
                domain,
                title,
                target,
                sorted(chapters, key=lambda row: row.chapter_id),
                configs,
                self.check_methods,
            )

        check = facts.CheckRow(
            check_id=uuid4(),
            request_ref=request,
            base_application_ref=command.expected_application_ref,
            input=command,
            proposed_application=snapshot,
            purpose_checks=snapshot.readiness,
            blockers=blockers,
            created_at=datetime.now(UTC),
        )
        reference = facts.ref("application_check", check.check_id)
        draft = facts.event(
            facts.CHECKED,
            scope,
            reference,
            facts.ApplicationChecked(
                check_ref=reference,
                textbook_id=textbook,
                target_ref=command.target_ref,
                check_status="blocked" if blockers else "ready",
                request_ref=request,
                records=[facts.record(facts.CHECK, check.check_id, check)],
            ),
            request_id=command.request_id,
        )
        access = ProducerAccess("product", facts.ref("account", principal), frozenset({scope}))
        prepared = await self.materials.attachments.prepare(self.materials.events, access, (draft,))
        async with self.engine.begin() as db:
            saved = await claim_request(
                db,
                principal_id=str(principal),
                action=CHECK_COURSE,
                scope_id=str(textbook),
                request_id=command.request_id,
                normalized_input=normalized,
                reserved_ref=request,
            )
            if saved.result_ref is not None:
                # 事务内再次核对：并发请求已完成本单，直接返回其回执。
                return CourseCheckReceipt(
                    request_ref=saved.request_ref,
                    result=view(await self.fixed_check(db, saved.result_ref)),
                )
            import_id, domain, title = await self.book(db, textbook, lock=True)
            await self.validate_base(db, command)
            if title != snapshot.textbook_title or selected != await self.selections(
                db, textbook, import_id, command
            ):
                # 加锁后复核教材标题或所选章节集合已变。
                raise RequestError(409, "check_stale", "本次选用的教材内容已变化。")
            verified, latest_blockers = await prepare_course(
                db, domain, title, target, snapshot.chapters, configs, self.check_methods
            )
            if verified != snapshot or blockers != latest_blockers:
                # 二次准备得到的快照或阻断项与首次不一致，准备依据已变。
                raise RequestError(409, "check_stale", "课程准备依据已变化，请重新检查。")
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
            await complete_request(db, saved, reference)
        return CourseCheckReceipt(request_ref=request, result=view(check))
