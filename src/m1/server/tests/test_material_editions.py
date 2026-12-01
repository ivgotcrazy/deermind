"""校验整本教材的内容树、节点修订和原页定位。"""

import unittest
from uuid import UUID, uuid4

from deermind.foundation.system.public.errors import RequestError
from deermind.product.materials.edition_proposals import (
    OutlineBatch,
    OutlineItem,
    TeachingModelBatch,
    assemble,
    assemble_teaching_draft,
)
from deermind.product.materials.teaching_model import build_teaching
from deermind.product.public.material_editions import (
    BookPage,
    ContentNode,
    NodeKind,
    TeachingDependency,
    TeachingModel,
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
        self.batch = TeachingModelBatch.model_validate(
            dict(
                knowledge=[],
                gaps=["原有缺口"],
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
                        methods=[
                            dict(
                                key="calculate",
                                name="计算",
                                steps="列式",
                                rationale="据原式",
                                applicability="本题",
                                dependencies=[],
                            )
                        ],
                    )
                ],
            )
        )

    def assemble_with(self, *sources: UUID) -> tuple[TeachingModel, list[str]]:
        task = self.batch.tasks[0].model_copy(update={"source_nodes": list(sources)})
        return assemble_teaching_draft(
            [self.batch.model_copy(update={"tasks": [task]})], self.nodes
        )

    def test_valid_nested_sources_and_duplicates(self) -> None:
        _, exercise, solution, _ = self.nodes
        model, issues = self.assemble_with(solution.node_id, exercise.node_id, solution.node_id)
        self.assertEqual(model.tasks[0].source_nodes, [solution.node_id, exercise.node_id])
        self.assertEqual(issues, ["原有缺口"])
        build_teaching(uuid4(), model, self.nodes)

    def test_mixed_sources_retain_valid_and_flag_unknown_and_foreign(self) -> None:
        _, exercise, _, foreign = self.nodes
        missing = uuid4()
        model, issues = self.assemble_with(foreign.node_id, exercise.node_id, missing)
        self.assertEqual(model.tasks[0].source_nodes, [exercise.node_id])
        self.assertIn("其他章节的填空", issues[1])
        self.assertIn(str(missing), issues[1])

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
            update={"key": "base", "source_nodes": [self.nodes[1].node_id]}
        )
        method = original.methods[0].model_copy(
            update={
                "dependencies": [
                    TeachingDependency(task_key=key, reason="需先掌握")
                    for key in ("base", "base", "solve", "unknown")
                ]
            }
        )
        task = original.model_copy(
            update={"methods": [method], "source_nodes": [self.nodes[1].node_id]}
        )
        model, issues = assemble_teaching_draft(
            [
                self.batch.model_copy(update={"tasks": [task]}),
                self.batch.model_copy(update={"tasks": [base_task]}),
            ],
            self.nodes,
        )
        self.assertEqual([d.task_key for d in model.tasks[0].methods[0].dependencies], ["base"])
        self.assertEqual(len(issues), 4)
        build_teaching(uuid4(), model, self.nodes)

    def test_inconsistent_batch_graph_or_unknown_chapter_fails(self) -> None:
        with self.assertRaises(RequestError):
            assemble_teaching_draft([self.batch, self.batch], self.nodes)
        self.batch = self.batch.model_copy(
            update={"tasks": [self.batch.tasks[0].model_copy(update={"chapter_id": uuid4()})]}
        )
        with self.assertRaises(RequestError):
            self.assemble_with()
        with self.assertRaises(RequestError):
            assemble_teaching_draft([], self.nodes)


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
