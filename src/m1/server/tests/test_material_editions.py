"""校验整本教材的内容树、节点修订和原页定位。"""

import json
import unittest
from datetime import UTC, datetime
from unittest.mock import AsyncMock, MagicMock, Mock, patch
from uuid import UUID, uuid4

from deermind.foundation.system.public.errors import RequestError
from deermind.product.materials.edition_facts import write_snapshot
from deermind.product.materials.edition_proposals import (
    OutlineBatch,
    OutlineItem,
    TeachingModelBatch,
    TeachingReuse,
    assemble,
    assemble_teaching_draft,
)
from deermind.product.materials.editions import MaterialEditions, new_draft, read_edition
from deermind.product.materials.teaching_model import build_teaching
from deermind.product.materials.teaching_reviews import decide_review, legacy_reviews
from deermind.product.public.material_editions import (
    BookPage,
    CapabilityModel,
    ContentNode,
    Edition,
    EditionCommand,
    NodeKind,
    TeachingDependency,
    TeachingModel,
    TeachingReview,
)


class DraftSourcesTest(unittest.TestCase):
    def setUp(self) -> None:
        def node(
            parent: UUID | None = None, kind: NodeKind = "section", label: str = ""
        ) -> ContentNode:
            return ContentNode(
                node_id=uuid4(),
                parent_id=parent,
                node_kind=kind,
                sibling_order=1,
                content={"text": label},
                covered_page_ids=[],
            )

        chapter = node()
        exercise = node(chapter.node_id, "exercise", "本章练习")
        solution = node(exercise.node_id, "solution", "本章解法")
        foreign = node(uuid4(), "exercise", "其他章节的填空")
        self.nodes = [chapter, exercise, solution, foreign]
        self.edition = uuid4()
        self.batch = TeachingModelBatch.model_validate(
            dict(
                knowledge=[],
                gaps=[
                    dict(
                        title="原有缺口",
                        detail="题目缺少教材答案",
                        kind="item",
                        node_ids=[exercise.node_id],
                        task_keys=["solve"],
                    )
                ],
                tasks=[
                    dict(
                        key="solve",
                        name="练习",
                        chapter_id=chapter.node_id,
                        task_type="composite",
                        knowledge_key=None,
                        source_nodes=[],
                        description="求解",
                        expected_output="结果",
                        completion_conditions="算对",
                        prerequisites=[],
                    )
                ],
            )
        )

    def assemble_with(self, *sources: UUID) -> tuple[TeachingModel, list[TeachingReview]]:
        task = self.batch.tasks[0].model_copy(update={"source_nodes": list(sources)})
        return assemble_teaching_draft(
            self.edition, [self.batch.model_copy(update={"tasks": [task]})], self.nodes
        )

    def test_valid_nested_sources_and_duplicates(self) -> None:
        _, exercise, solution, _ = self.nodes
        model, issues = self.assemble_with(solution.node_id, exercise.node_id, solution.node_id)
        self.assertEqual(model.tasks[0].source_nodes, [solution.node_id, exercise.node_id])
        self.assertEqual(len(issues), 1)
        self.assertEqual(issues[0].kind, "item")
        self.assertEqual(issues[0].node_ids, [exercise.node_id])
        self.assertEqual(issues[0].task_keys, ["solve"])
        build_teaching(uuid4(), model, self.nodes)

    def test_mixed_sources_retain_valid_and_flag_unknown_and_foreign(self) -> None:
        _, exercise, _, foreign = self.nodes
        missing = uuid4()
        model, issues = self.assemble_with(foreign.node_id, exercise.node_id, missing)
        self.assertEqual(model.tasks[0].source_nodes, [exercise.node_id])
        self.assertIn("其他章节的填空", issues[1].detail)
        self.assertIn(str(missing), issues[1].detail)
        self.assertIn(foreign.node_id, issues[1].node_ids)
        self.assertNotIn(missing, issues[1].node_ids)
        self.assertEqual(issues[1].task_keys, ["solve"])

    def test_unseen_gap_references_cannot_pass_as_an_item_or_note(self) -> None:
        """其他批次的原文或不存在的任务键不能成为跳过模型核对的依据。"""
        gap = self.batch.gaps[0].model_copy(
            update={"node_ids": [self.nodes[3].node_id], "task_keys": ["unknown"]}
        )
        self.batch = self.batch.model_copy(update={"gaps": [gap]})
        _, reviews = self.assemble_with(self.nodes[1].node_id)
        self.assertEqual(len(reviews), 1)
        self.assertEqual(reviews[0].kind, "model")
        self.assertEqual(reviews[0].node_ids, [])
        self.assertEqual(reviews[0].task_keys, [])
        self.assertIn(gap.detail, reviews[0].detail)

    def test_resume_previous_batch_with_text_gaps(self) -> None:
        """已受理且保存候选的旧生成可以直接恢复。"""
        data = self.batch.model_dump(mode="json")
        self.batch = TeachingModelBatch.from_saved({**data, "gaps": ["原始说明"]})
        _, reviews = self.assemble_with(self.nodes[1].node_id)
        self.assertEqual(reviews[0].detail, "原始说明")
        self.assertEqual(reviews[0].kind, "model")
        self.assertEqual(reviews[0].node_ids, [])

    def test_empty_or_wholly_unverified_task_requires_repair_before_publication(self) -> None:
        for sources in ([], [uuid4()]):
            with self.subTest(sources=sources):
                model, issues = self.assemble_with(*sources)
                self.assertEqual(model.tasks[0].source_nodes, [])
                self.assertEqual(len(issues), 2)
                with self.assertRaises(RequestError):
                    build_teaching(uuid4(), model, self.nodes)

    def test_cross_batch_dependencies_keep_only_valid_edges_and_report_the_rest(self) -> None:
        original = self.batch.tasks[0]
        base_task = original.model_copy(
            update={
                "key": "base",
                "description": "辨认单位量",
                "source_nodes": [self.nodes[1].node_id],
            }
        )
        task = original.model_copy(
            update={
                "source_nodes": [self.nodes[1].node_id],
                "prerequisites": [
                    TeachingDependency(task_key=key, reason="需先掌握")
                    for key in ("base", "base", "solve", "unknown")
                ],
            }
        )
        model, issues = assemble_teaching_draft(
            self.edition,
            [
                self.batch.model_copy(update={"tasks": [task]}),
                self.batch.model_copy(update={"tasks": [base_task], "gaps": []}),
            ],
            self.nodes,
        )
        self.assertEqual([d.task_key for d in model.tasks[0].prerequisites], ["base"])
        self.assertEqual(len(issues), 5)  # 三项无效先修、同名任务与原有缺口。
        build_teaching(uuid4(), model, self.nodes)

    def test_later_section_reuses_task_without_creating_a_second_definition(self) -> None:
        _, exercise, _, _ = self.nodes
        chapter = self.nodes[0].model_copy(update={"node_id": uuid4()})
        later = exercise.model_copy(update={"node_id": uuid4(), "parent_id": chapter.node_id})
        original = self.batch.tasks[0].model_copy(update={"source_nodes": [exercise.node_id]})
        follow = TeachingModelBatch(
            knowledge=[],
            tasks=[],
            gaps=[],
            reuse=[TeachingReuse(task_key=original.key, source_nodes=[later.node_id])],
        )
        nodes = [*self.nodes, chapter, later]
        model, _ = assemble_teaching_draft(
            self.edition, [self.batch.model_copy(update={"tasks": [original]}), follow], nodes
        )
        self.assertEqual(model.tasks[0].reuse_nodes, [later.node_id])
        entries, members, _ = build_teaching(uuid4(), model, nodes)
        self.assertEqual(len(members), 1)
        self.assertEqual(entries[0].task_ref, entries[1].task_ref)

    def test_inconsistent_batch_graph_or_unknown_chapter_fails(self) -> None:
        with self.assertRaises(RequestError):
            assemble_teaching_draft(self.edition, [self.batch, self.batch], self.nodes)
        self.batch = self.batch.model_copy(
            update={"tasks": [self.batch.tasks[0].model_copy(update={"chapter_id": uuid4()})]}
        )
        with self.assertRaises(RequestError):
            self.assemble_with()
        with self.assertRaises(RequestError):
            assemble_teaching_draft(self.edition, [], self.nodes)

    def test_legacy_reviews_have_edition_scoped_keys_and_audit_individual_decisions(self) -> None:
        """历史文本缺少绑定，保守阻塞模型。单项决定和重开均保留原文及其他条目。"""
        issues = ["相同说明", "相同说明"]
        reviews = legacy_reviews(self.edition, issues)
        self.assertEqual(reviews, legacy_reviews(self.edition, issues))
        self.assertNotEqual(reviews[0].key, reviews[1].key)
        self.assertNotEqual(reviews[0].key, legacy_reviews(uuid4(), issues)[0].key)
        self.assertEqual(reviews[0].kind, "model")
        self.assertEqual(reviews[0].task_keys, [])
        now = datetime.now(UTC)
        key = reviews[1].key
        for wrong_key, reason in (("foreign", "核对"), (key, " ")):
            with self.assertRaises(RequestError):
                decide_review(reviews, wrong_key, "kept", reason, "admin", now)
        closed = decide_review(reviews, key, "kept", "已回查原文", "admin", now)
        self.assertEqual(closed[0], reviews[0])
        self.assertEqual(closed[1].resolution, "kept")
        self.assertEqual(closed[1].detail, reviews[1].detail)
        self.assertEqual(closed[1].reviewed_at, now)
        self.assertEqual(closed[1].reviewed_by, "admin")
        self.assertEqual(closed[1].reason, "已回查原文")
        with self.assertRaises(RequestError):
            decide_review(closed, key, "resolved", "另一决定", "admin", now)
        reopened = decide_review(closed, key, "reopen", "需要再确认", "admin2", now)
        self.assertIsNone(reopened[1].resolution)
        self.assertEqual(reopened[1].reason, "需要再确认")
        self.assertEqual(reopened[1].reviewed_by, "admin2")


class ReviewCommandTest(unittest.IsolatedAsyncioTestCase):
    """从版本写入口验证单项决定、修订锁、发布约束和复制边界。"""

    def setUp(self) -> None:
        self.db = AsyncMock()
        self.db.execute.return_value = Mock()
        materials = MagicMock()
        materials.engine.begin.return_value.__aenter__.return_value = self.db
        materials.read_import = AsyncMock()
        materials.domain.check_draft_item_links = AsyncMock()
        materials.administrator.return_value = uuid4()
        self.service = MaterialEditions(materials)
        self.identity = uuid4()
        self.book = uuid4()
        self.notes = legacy_reviews(self.identity, ["核对知识", "核对原题"])
        self.notes[1] = self.notes[1].model_copy(update={"kind": "item"})
        self.value = Edition(
            edition_id=self.identity,
            textbook_id=self.book,
            kind="extraction",
            number=1,
            tree_id=uuid4(),
            status="draft",
            revision=3,
            created_at=datetime.now(UTC),
            pages=[],
            nodes=[],
            entries=[],
            issues=["核对知识", "核对原题"],
            reviews=self.notes,
            teaching=TeachingModel(knowledge=[], tasks=[]),
        )
        self.read = self.enterContext(patch("deermind.product.materials.editions.read_edition"))
        self.read.return_value = self.value
        self.claim = self.enterContext(patch("deermind.product.materials.editions.claim_request"))
        self.claim.return_value = Mock(result_ref=None, request_ref=uuid4())
        self.enterContext(patch("deermind.product.materials.editions.complete_request"))
        self.persist = self.enterContext(patch.object(self.service, "persist"))
        self.cmd = EditionCommand(
            request_id="one",
            action="review_teaching",
            review_key=self.notes[0].key,
            decision="resolved",
            reason="删去无教材依据的知识与任务",
            revision=3,
            teaching=CapabilityModel(knowledge=[], tasks=[]),
        )

    async def test_review_and_model_edit_persist_and_complete_together(self) -> None:
        """模型校验失败时不能先写完成；修正后的模型和核对项共用一个事件。"""
        original = TeachingModel.model_validate(
            {
                "knowledge": [
                    {"key": "k", "name": "原知识", "meaning": "含义", "applicability": "条件"}
                ],
                "tasks": [
                    {
                        "key": "master-k",
                        "name": "原任务",
                        "task_type": "knowledge",
                        "knowledge_key": "k",
                        "chapter_id": uuid4(),
                        "source_nodes": [],
                        "description": "目标",
                        "expected_output": "作品",
                        "completion_conditions": "要求",
                    }
                ],
            }
        )
        self.read.return_value = self.value.model_copy(update={"teaching": original})
        bad = self.cmd.model_copy(
            update={
                "teaching": CapabilityModel.model_validate(
                    {
                        "knowledge": [
                            {
                                "key": "k",
                                "name": "原知识",
                                "meaning": "含义",
                                "applicability": "条件",
                            }
                        ],
                        "tasks": [],
                    }
                )
            }
        )
        with self.assertRaisesRegex(RequestError, "知识任务"):
            await self.service.command(Mock(), self.book, self.identity, bad)
        self.persist.assert_not_awaited()
        info = await self.service.command(Mock(), self.book, self.identity, self.cmd)
        self.assertEqual(info.revision, 4)
        self.persist.assert_awaited_once()
        call = self.persist.await_args
        assert call is not None
        saved: Edition = call.args[2]
        self.assertEqual(saved.teaching, TeachingModel(knowledge=[], tasks=[]))
        self.assertEqual(saved.issues, self.value.issues)
        self.assertEqual(saved.reviews[0].resolution, "resolved")
        self.assertEqual(saved.reviews[1], self.notes[1])

    async def test_command_rejects_published_stale_and_untargeted(self) -> None:
        """未选核对项、旧修订和已发布版本均不能写入处理决定。"""
        for version, cmd in (
            (self.value, self.cmd.model_copy(update={"review_key": None})),
            (self.value, self.cmd.model_copy(update={"revision": 1})),
            (self.value.model_copy(update={"status": "published"}), self.cmd),
        ):
            self.read.return_value = version
            with self.assertRaises(RequestError):
                await self.service.command(Mock(), self.book, self.identity, cmd)
            self.persist.assert_not_awaited()

    async def test_publish_preserves_other_checks_after_last_model_review(self) -> None:
        """仅未处理的模型事项拦截核对关口；继续执行的发布仍会检验教学任务。"""
        publish = EditionCommand(request_id="publish", action="publish", revision=3)
        with self.assertRaises(RequestError) as blocked:
            await self.service.command(Mock(), self.book, self.identity, publish)
        self.assertEqual(blocked.exception.code, "incomplete")
        reviewed = decide_review(
            self.notes, self.notes[0].key, "kept", "核实", "admin", datetime.now(UTC)
        )
        tree = self.value.model_copy(update={"kind": "tree", "status": "published"})
        self.read.side_effect = [self.value.model_copy(update={"reviews": reviewed}), tree]
        with self.assertRaisesRegex(RequestError, "添加教学任务"):
            await self.service.command(Mock(), self.book, self.identity, publish)
        self.persist.assert_not_awaited()

    async def test_copy_carries_only_open_items_with_new_keys(self) -> None:
        """已核对结论仍归原版；新稿继承未处理事项并分配本版身份。"""
        reviews = decide_review(
            self.notes, self.notes[0].key, "kept", "核实", "admin", datetime.now(UTC)
        )
        published = self.value.model_copy(update={"status": "published", "reviews": reviews})
        self.db.scalar.return_value = 2
        result = await new_draft(self.db, published, uuid4(), base=self.identity)
        self.assertEqual(result.issues, [])
        self.assertEqual(len(result.reviews), 1)
        self.assertNotEqual(result.reviews[0].key, self.notes[1].key)
        self.assertEqual(result.reviews[0].detail, self.notes[1].detail)

    async def test_same_receipt_returns_original_revision_without_writing_again(self) -> None:
        """同一处理请求重试返回原收据修订，即使当前草稿已继续编辑。"""
        self.claim.return_value.result_ref = Mock(id=str(self.identity), revision=4)
        row = self.value.model_dump(
            include={
                "edition_id",
                "textbook_id",
                "kind",
                "number",
                "tree_id",
                "status",
                "revision",
                "created_at",
            }
        )
        self.db.execute.return_value.mappings.return_value.one.return_value = {
            **row,
            "revision": 6,
        }
        info = await self.service.command(Mock(), self.book, self.identity, self.cmd)
        self.assertEqual(info.revision, 4)
        self.read.assert_not_awaited()
        self.persist.assert_not_awaited()

    async def test_snapshot_preserves_raw_and_structured_issues_across_read(self) -> None:
        """既存或重放得到的投影均可读取，结构化事实优先于历史说明。"""
        reviews = decide_review(
            self.notes, self.notes[0].key, "kept", "人工依据", "admin", datetime.now(UTC)
        )
        await write_snapshot(self.db, self.value.model_copy(update={"reviews": reviews}), uuid4())
        call = self.db.execute.await_args
        assert call is not None
        row = json.loads(call.args[1]["data"])
        snapshot = Mock()
        snapshot.mappings.return_value.one_or_none.return_value = row
        nodes = Mock()
        nodes.mappings.return_value = []
        self.db.execute.side_effect = [snapshot, nodes, snapshot, nodes]
        reread = await read_edition(self.db, self.book, self.identity)
        self.assertEqual(reread.issues, self.value.issues)
        self.assertEqual(reread.reviews, reviews)
        del row["pending"]["reviews"]
        old = await read_edition(self.db, self.book, self.identity)
        self.assertEqual(old.reviews, legacy_reviews(self.identity, self.value.issues))


class BookTreeTest(unittest.TestCase):
    def setUp(self) -> None:
        self.edition = uuid4()
        source = uuid4()
        self.pages = [
            BookPage(
                page_id=uuid4(),
                source_id=source,
                file_id=source,
                name="book.pdf",
                index=i,
                printed=None,
            )
            for i in (1, 2)
        ]
        self.items = [
            OutlineItem(key="section", parent="book", kind="section", text="", pages=[1], order=1),
            OutlineItem(
                key="q", parent="section", kind="exercise", text="行驶多远？", pages=[1], order=1
            ),
            OutlineItem(
                key="method", parent="q", kind="solution", text="速度乘时间", pages=[2], order=1
            ),
        ]

    def test_cross_page_parent_and_single_page_solution(self) -> None:
        nodes, pages = assemble(
            self.edition, self.pages, [OutlineBatch(nodes=self.items, printed_pages={"2": "50"})]
        )
        question = next(n for n in nodes if n.node_kind == "exercise")
        solution = next(n for n in nodes if n.node_kind == "solution")
        self.assertEqual(question.covered_page_ids, [p.page_id for p in pages])
        self.assertEqual(solution.parent_id, question.node_id)
        self.assertEqual(solution.covered_page_ids, [pages[1].page_id])
        self.assertEqual(pages[1].printed, "50")
        self.assertIsNone(pages[0].printed)

    def test_two_batches_can_restart_sibling_order_on_a_later_page(self) -> None:
        later = self.items[1].model_copy(update={"key": "next", "text": "练一练", "pages": [2]})
        nodes, _ = assemble(
            self.edition, self.pages, [OutlineBatch(nodes=self.items), OutlineBatch(nodes=[later])]
        )
        exercises = sorted(
            (n for n in nodes if n.node_kind == "exercise"), key=lambda n: n.sibling_order
        )
        self.assertEqual(
            [n.content for n in exercises], [{"text": "行驶多远？"}, {"text": "练一练"}]
        )
        self.assertEqual([n.sibling_order for n in exercises], [1, 2])

    def test_correction_preserves_identity_and_other_content(self) -> None:
        nodes, pages = assemble(self.edition, self.pages, [OutlineBatch(nodes=self.items)])
        old = next(n for n in nodes if n.node_kind == "solution")
        changed = self.items[-1].model_copy(
            update={
                "key": str(old.node_id),
                "parent": str(old.parent_id),
                "text": "路程等于速度乘时间",
            }
        )
        new, _ = assemble(self.edition, pages, [OutlineBatch(nodes=[changed])], nodes)
        self.assertEqual({n.node_id for n in new}, {n.node_id for n in nodes})
        self.assertEqual(
            next(n for n in new if n.node_id == old.node_id).content, {"text": changed.text}
        )
        self.assertNotEqual(old.content, {"text": changed.text})

    def test_invalid_page_parent_cycle_and_incomplete_coverage_fail(self) -> None:
        for replacement in (
            {"pages": [3]},
            {"parent": "missing"},
            {"parent": "method"},
            {"pages": [1]},
        ):
            with self.subTest(change=replacement), self.assertRaises(ValueError):
                assemble(
                    self.edition,
                    self.pages,
                    [
                        OutlineBatch(
                            nodes=[*self.items[:-1], self.items[-1].model_copy(update=replacement)]
                        )
                    ],
                )
