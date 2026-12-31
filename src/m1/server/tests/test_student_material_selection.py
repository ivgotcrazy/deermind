"""书页定位使用印刷页码和课程允许清单，不能靠目录顺序猜。"""

from unittest import TestCase
from uuid import uuid4

from deermind.abstractions.events import Ref
from deermind.bootstrap.student_materials import page_selection
from deermind.product.public.material_editions import BookPage, ContentNode


class PageSelectionTests(TestCase):
    def test_uses_printed_page_and_visible_nodes_only(self) -> None:
        pages = [
            BookPage(
                page_id=uuid4(),
                source_id=uuid4(),
                file_id=uuid4(),
                name="第一单元",
                index=i,
                printed=str(i + 1),
            )
            for i in range(1, 7)
        ]

        def node(i: int, title: str) -> ContentNode:
            return ContentNode(
                node_id=uuid4(),
                parent_id=None,
                node_kind="exercise",
                sibling_order=1,
                covered_page_ids=[pages[i - 1].page_id],
                content={"short_title": title, "text": "2/5÷3/4", "answer": "不对外提供"},
            )

        board = node(4, "看黑板推导")
        unrelated = node(5, "练习")
        hidden = node(4, "未采用")
        refs = {
            str(n.node_id): Ref(
                owner="product", type="material_content_node", id=str(n.node_id), revision=1
            )
            for n in [board, unrelated]
        }
        nodes = [hidden, unrelated, board]
        found = page_selection("解释第 5 页黑板", pages, nodes, refs)
        assert found is not None
        self.assertEqual([x.reference for x in found], [refs[str(board.node_id)]])
        self.assertIn("2/5÷3/4", found[0].excerpt or "")
        self.assertNotIn("不对外提供", found[0].excerpt or "")
        self.assertEqual(page_selection("教材第1页", pages, nodes, refs), [])
        self.assertIsNone(page_selection("5道例题", pages, nodes, refs))
        self.assertEqual(page_selection("第5页", pages + [pages[3]], nodes, refs), [])

    def test_only_definitions_for_adopted_task_version(self) -> None:
        from deermind.bootstrap.student_materials import visible_definitions
        from deermind.product.materials.teaching_model import published_kc_id, published_task_id
        from deermind.product.public.material_editions import (
            Edition,
            MapTask,
            ModelKnowledge,
            ModelTask,
            TeachingModel,
        )
        from deermind.spaces.domain.public import KnowledgeRef, TaskRef

        edition = uuid4()
        task = TaskRef(kind="task", object_id=published_task_id(edition, "apply"), version=1)
        kc = KnowledgeRef(kind="kc", object_id=published_kc_id(edition, "rule"), version=1)
        model = Edition.model_construct(
            edition_id=edition,
            entries=[MapTask.model_construct(task_ref=task, related_knowledge=[kc], knowledge=[])],
            teaching=TeachingModel.model_construct(
                knowledge=[ModelKnowledge.model_construct(key=k) for k in ("rule", "hidden")],
                tasks=[ModelTask.model_construct(key=k) for k in ("apply", "other")],
            ),
        )
        ref = Ref(owner="domain", type="task", id=str(task.object_id), version=1)
        self.assertEqual(
            set(visible_definitions(model, [ref])), {("task", "apply"), ("kc", "rule")}
        )
        self.assertEqual(visible_definitions(model, [ref.model_copy(update={"version": 2})]), {})
        self.assertEqual(visible_definitions(model, []), {})
