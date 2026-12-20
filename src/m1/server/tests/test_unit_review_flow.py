"""核查正式单元提炼的最终复核次序、原文取材与待核对项保存。"""

import json
from datetime import UTC, datetime
from unittest import IsolatedAsyncioTestCase
from unittest.mock import AsyncMock, Mock, patch
from uuid import UUID, uuid4

from deermind.abstractions.executions import RunInput
from deermind.bootstrap.book_operation import EditionActivities, EditionInput
from deermind.bootstrap.material_operation import MaterialWorkflow
from deermind.product.materials.unit_teaching import UnitDraft
from deermind.product.public.material_editions import ContentNode, Edition
from pydantic import JsonValue


class UnitReviewFlowTests(IsolatedAsyncioTestCase):
    def setUp(self) -> None:
        chapter, example, book = uuid4(), uuid4(), uuid4()
        tree = Edition(
            edition_id=uuid4(),
            textbook_id=book,
            kind="tree",
            number=1,
            tree_id=None,
            status="published",
            revision=1,
            created_at=datetime.now(UTC),
            pages=[],
            entries=[],
            nodes=[
                ContentNode(
                    node_id=chapter,
                    parent_id=None,
                    node_kind="section",
                    sibling_order=1,
                    content={"text": "分数除法"},
                    covered_page_ids=[],
                ),
                ContentNode(
                    node_id=example,
                    parent_id=chapter,
                    node_kind="example",
                    sibling_order=1,
                    content={"text": "每半张为一份"},
                    covered_page_ids=[],
                ),
            ],
        )
        self.tree = tree
        self.run_input = RunInput.model_construct(execution_id=uuid4())
        self.assistant = Mock()
        turn = Mock(
            request_ref=uuid4(),
            input={
                "edition_job": {
                    "action": "extract",
                    "edition_id": str(tree.edition_id),
                    "revision": 1,
                },
                "edition_context": {"source": tree.model_dump(mode="json")},
                "textbook_id": str(book),
                "pages": [],
                "unit_teaching": True,
                "unit_outline": True,
                "knowledge_admission": True,
                "task_admission": True,
                "teaching_coverage": True,
            },
        )
        self.assistant.current_input = AsyncMock(return_value=(None, turn))
        self.assistant.finish = AsyncMock()
        self.stored: dict[UUID, dict[str, JsonValue]] = {}

        async def saved(_: RunInput, key: UUID) -> dict[str, JsonValue]:
            return self.stored[key]

        calls = Mock()
        calls.candidate_content = saved
        self.activities = EditionActivities(self.assistant, calls)

    async def test_empty_draft_stops_before_coverage_and_keeps_the_domain_error(self) -> None:
        values: list[dict[str, JsonValue]] = [
            {"observations": []},
            {"aims": []},
            {"tasks": [], "reuse": [], "gaps": []},
            {"tasks": [], "remove": [], "reuse": None, "gaps": None},
            {"candidates": [], "comparisons": []},
            {"candidates": []},
            {"candidates": []},
        ]
        self.stored.update({uuid4(): data for data in values})
        keys = list(map(str, self.stored))
        mode = EditionInput.model_validate_json(
            await self.activities.unit_input(
                self.run_input,
                self.tree,
                "",
                len(keys),
                ",".join(keys),
                with_outline=True,
                check_knowledge=True,
                check_tasks=True,
                check_coverage=True,
            )
        )
        self.assertTrue(mode.finish_only)
        self.assertIsNone(mode.next_offset)
        self.assistant.finish.assert_not_awaited()
        with patch.object(RunInput, "model_validate_json", return_value=self.run_input):
            await self.activities.finish("", keys)
        self.assistant.finish.assert_awaited_once()
        args = self.assistant.finish.await_args.args
        self.assertEqual(args[4], "needs_input")
        self.assertIn("未提炼出教学任务", args[3])
        self.assertNotIn("edition", self.assistant.finish.await_args.kwargs)

    async def test_workflow_finishes_without_calling_an_agent_for_failed_assembly(self) -> None:
        run = Mock()
        run.input_ref.id = "entry"
        mode = EditionInput(
            purpose="book_unit_coverage", prompt="", next_offset=None, finish_only=True
        )
        with (
            patch.object(RunInput, "model_validate_json", return_value=run),
            patch("deermind.bootstrap.material_operation.workflow.patched", return_value=True),
            patch("deermind.bootstrap.material_operation.workflow.execute_activity") as step,
            patch("deermind.bootstrap.material_operation.execute_ai_task") as ai,
        ):
            step.side_effect = [None, mode.model_dump_json(), None]
            self.assertEqual(await MaterialWorkflow().run("body"), "entry")
            ai.assert_not_awaited()
            self.assertEqual(
                [c.args[0] for c in step.await_args_list],
                ["runtime.execution_started", "material.edition_input", "material.edition_finish"],
            )

    async def test_only_new_runs_append_one_check_and_save_a_source_only_gap(self) -> None:
        tree, run, activities = self.tree, self.run_input, self.activities
        draft = UnitDraft.model_validate(
            dict(
                tasks=[
                    dict(
                        key="t",
                        name="计算",
                        knowledge=None,
                        chapter_id="n1",
                        source_nodes=["n2"],
                        description="算出份数",
                        expected_output="算式",
                        completion_conditions="结果正确",
                        assessment_requirements=dict(understanding=None, transfer_constraint=None),
                        insufficient_example="",
                        prerequisites=[],
                    )
                ],
                reuse=[],
                gaps=[],
            )
        )
        values: list[dict[str, JsonValue]] = [
            {"observations": []},
            {"aims": []},
            draft.model_dump(mode="json"),
            {"tasks": [], "remove": [], "reuse": None, "gaps": None},
            {"candidates": [], "comparisons": []},
            {"candidates": []},
            {"candidates": []},
            {"tasks": []},
            {"tasks": []},
        ]
        stored = self.stored
        stored.update({uuid4(): data for data in values})
        keys = ",".join(map(str, stored))
        legacy = EditionInput.model_validate_json(
            await activities.unit_input(
                run, tree, "", 8, keys, with_outline=True, check_knowledge=True, check_tasks=True
            )
        )
        self.assertIsNone(legacy.next_offset)
        last = EditionInput.model_validate_json(
            await activities.unit_input(
                run,
                tree,
                "",
                8,
                keys,
                with_outline=True,
                check_knowledge=True,
                check_tasks=True,
                check_coverage=True,
            )
        )
        self.assertEqual(last.next_offset, 9)
        audit = EditionInput.model_validate_json(
            await activities.unit_input(
                run,
                tree,
                "",
                9,
                keys,
                with_outline=True,
                check_knowledge=True,
                check_tasks=True,
                check_coverage=True,
            )
        )
        self.assertIsNone(audit.next_offset)
        payload = json.loads(audit.prompt)
        self.assertEqual(payload["source_text"]["n2"]["text"], "每半张为一份")
        self.assertEqual(payload["final_tasks"][0]["key"], "t")
        stored[uuid4()] = {
            "checks": [
                {
                    "target": None,
                    "outcome": "missing",
                    "task_key": None,
                    "sources": ["n2"],
                    "reason": "请核对是否还需说明商的含义。",
                }
            ]
        }
        with patch.object(RunInput, "model_validate_json", return_value=run):
            await activities.finish("", list(map(str, stored)))
        result = self.assistant.finish.await_args.kwargs["edition"]
        actual = [r for r in result.reviews if r.title.startswith("核对教学覆盖")]
        self.assertEqual(len(actual), 1)
        self.assertEqual(actual[0].node_ids, [tree.nodes[1].node_id])
        self.assertIsNone(actual[0].resolution)
        self.assertEqual([t.key for t in result.teaching.tasks], ["t"])
