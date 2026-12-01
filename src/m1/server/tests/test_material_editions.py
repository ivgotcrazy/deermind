"""校验整本教材的内容树、节点修订和原页定位。"""

import unittest
from uuid import uuid4

from deermind.product.materials.edition_proposals import (
    OutlineBatch,
    OutlineItem,
    TeachingModelBatch,
    assemble,
)
from deermind.product.public.material_editions import BookPage


class TeachingProposalTest(unittest.TestCase):
    def test_method_must_not_require_its_own_task(self) -> None:
        task = dict(
            key="explain",
            name="解释",
            task_type="knowledge",
            knowledge_key="fraction",
            chapter_id=uuid4(),
            source_nodes=[],
            description="",
            expected_output="",
            completion_conditions="",
            methods=[
                dict(
                    key="draw",
                    name="画图",
                    steps="",
                    rationale="",
                    applicability="",
                    dependencies=[dict(task_key="explain", reason="重复")],
                )
            ],
        )
        with self.assertRaisesRegex(ValueError, "把本任务列为了前置"):
            TeachingModelBatch.model_validate(dict(knowledge=[], tasks=[task], gaps=[]))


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
