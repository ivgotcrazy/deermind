"""配题以当前作答单元要求交付的表现为依据，每条对应回到该题面。"""

import json
import unittest
from uuid import uuid4

from deermind.abstractions.question import ResponseItem
from deermind.product.materials.item_matching import (
    ItemMatchBatch,
    assignments,
    completion_requirements,
    match_prompt,
    prepare_tasks,
    task_batches,
    verified_assignments,
)
from deermind.product.public.material_editions import ModelTask
from deermind.spaces.domain.item_bank.public import (
    BankItemContent,
    BankItemView,
    BankUnit,
    ManualOrigin,
    WorkedSolution,
)


class ItemMatchingTests(unittest.TestCase):
    def setUp(self) -> None:
        self.task = ModelTask(
            key="draw-and-solve",
            name="表示并求出整体",
            task_type="knowledge_application",
            knowledge_key=None,
            chapter_id=uuid4(),
            source_nodes=[],
            description="已知部分量及分率，表示并求出整体。",
            expected_output="关系的表示与整体量",
            completion_conditions="用图或文字正确表示数量关系；整体量与单位均正确。",
        )
        self.tasks = prepare_tasks([self.task])
        self.item = BankItemView(
            course_id=uuid4(),
            item_id=uuid4(),
            revision=9,
            version=4,
            selected_version=4,
            status="approved",
            content=BankItemContent(
                structured=True,
                title="整理记录",
                statement="已读24页，占全书的3/8。",
                units=[
                    BankUnit(
                        responses=[ResponseItem(key="r1", kind="free")],
                        key="a",
                        solutions=[WorkedSolution(content="教师演示用线段图。", origin="teacher")],
                        prompt="画图表示数量关系，并求全书页数。",
                        answer_basis="图上全书8等份，其中3份代表24页；全书64页。",
                    ),
                    BankUnit(
                        responses=[ResponseItem(key="r1", kind="free")],
                        key="b",
                        prompt="还剩多少页？",
                    ),
                ],
                source=ManualOrigin(kind="manual"),
            ),
            links=[],
            at_risk_tasks=[],
        )

    def batch(
        self,
        ids: tuple[str, ...] = ("R1", "R2"),
        quote: str = "画图表示数量关系，并求全书页数。",
        unit: str = "a",
        judgeable: bool = True,
    ) -> ItemMatchBatch:
        return ItemMatchBatch.model_validate(
            {
                "matches": [
                    {
                        "unit_key": unit,
                        "task_key": self.task.key,
                        "covered_requirements": [
                            {"requirement_id": key, "quote": quote, "reason": "设问要求此项交付。"}
                            for key in ids
                        ],
                        "judgeable": judgeable,
                        "judgment_reason": "逐项核对图示和页数。",
                    }
                ],
                "unmatched": [
                    {"unit_key": u.key, "task_keys": [] if u.key == unit else [self.task.key]}
                    for u in self.item.content.units
                ],
            }
        )

    def test_requirements_keep_alternatives_conjunctions_and_existing_ids(self) -> None:
        parts = self.tasks[0].capability_requirements
        self.assertEqual([p.id for p in parts], ["R1", "R2"])
        self.assertEqual(parts[0].text, "用图或文字正确表示数量关系")
        self.assertEqual(parts[1].text, "整体量与单位均正确。")
        self.assertEqual(prepare_tasks(self.tasks), self.tasks)
        for value in ("以下任选一项：①作图；②文字说明。", "作图；或文字说明。"):
            self.assertEqual([r.text for r in completion_requirements(value)], [value])
        numbered = completion_requirements("①给出式子（整数；小数均可）②算出1.25。")
        self.assertEqual([p.text for p in numbered], ["给出式子（整数；小数均可）", "算出1.25。"])
        numbered = completion_requirements("须满足：1. 写出关系；2. 作图；或文字说明。")
        self.assertEqual([p.text for p in numbered], ["写出关系", "作图；或文字说明。"])
        with self.assertRaisesRegex(ValueError, "编号唯一"):
            task_batches([self.task.model_copy(update={"capability_requirements": parts * 2})])
        with self.assertRaisesRegex(ValueError, "任务键唯一"):
            task_batches(self.tasks * 2)

    def test_prompt_covers_all_tasks_keeps_solution_outside_student_material(self) -> None:
        tasks = prepare_tasks(
            [self.task.model_copy(update={"key": f"task-{i}"}) for i in range(31)]
        )
        batches = task_batches(tasks)
        self.assertGreater(len(batches), 1)
        self.assertEqual([t for batch in batches for t in batch], tasks)
        prompt = match_prompt(self.item.content, batches[-1])
        data = json.loads(prompt)
        self.assertNotIn("教师演示", prompt)
        self.assertEqual(data["tasks"][-1]["key"], "task-30")
        self.assertIn("用图或文字正确表示数量关系", prompt)
        self.assertEqual([u["key"] for u in data["units"]], ["a", "b"])

    def test_partial_and_full_multiple_tasks_or_no_match(self) -> None:
        full = self.batch()
        result = assignments(self.item, self.tasks, full)[0]
        self.assertTrue(result.can_assess)
        self.assertEqual(result.requirement_ids, ["R1", "R2"])
        self.assertEqual(result.item_version, 4)
        self.assertIn("画图表示数量关系", result.rationale)
        partial = self.batch(("R2",))
        other = self.tasks[0].model_copy(update={"key": "second"})
        both = ItemMatchBatch(
            matches=[*partial.matches, full.matches[0].model_copy(update={"task_key": other.key})],
            unmatched=[
                partial.unmatched[0],
                partial.unmatched[1].model_copy(update={"task_keys": [self.task.key, other.key]}),
            ],
        )
        result = assignments(self.item, [*self.tasks, other], both)
        self.assertEqual(
            [(r.task_key, r.can_assess) for r in result], [(self.task.key, False), ("second", True)]
        )
        no_match = ItemMatchBatch.model_validate(
            {
                "matches": [],
                "unmatched": [
                    {"unit_key": u.key, "task_keys": [self.task.key]}
                    for u in self.item.content.units
                ],
            }
        )
        self.assertEqual(assignments(self.item, self.tasks, no_match), [])

    def test_complete_coverage_cannot_override_missing_basis_or_unjudgeable_material(self) -> None:
        cases = [
            (self.item, self.batch(unit="b", quote="还剩多少页？")),
            (self.item, self.batch(judgeable=False)),
            (
                self.item.model_copy(update={"status": "draft", "selected_version": None}),
                self.batch(),
            ),
            (self.item.model_copy(update={"selected_version": 3}), self.batch()),
            (
                self.item.model_copy(
                    update={
                        "content": self.item.content.model_copy(
                            update={"missing_materials": ["缺表"]}
                        )
                    }
                ),
                self.batch(),
            ),
        ]
        for item, batch in cases:
            with self.subTest(batch=batch):
                self.assertFalse(assignments(item, self.tasks, batch)[0].can_assess)

    def test_foreign_keys_duplicates_and_answer_only_evidence_are_rejected(self) -> None:
        repeated = self.batch().matches * 2
        for batch in (
            self.batch(("foreign",)),
            self.batch(("R1", "R1")),
            self.batch(unit="missing"),
            self.batch(quote="教师演示用线段图。"),
            self.batch(quote="64页"),
            self.batch(quote="还剩多少页？"),
            self.batch().model_copy(update={"matches": repeated}),
            self.batch().model_copy(
                update={"matches": [repeated[0].model_copy(update={"task_key": "foreign"})]}
            ),
            self.batch().model_copy(update={"matches": []}),
            self.batch().model_copy(update={"unmatched": []}),
            self.batch().model_copy(update={"unmatched": self.batch().unmatched * 2}),
            self.batch().model_copy(update={"unmatched": self.batch(unit="b").unmatched}),
        ):
            with self.subTest(batch=batch), self.assertRaises(ValueError):
                assignments(self.item, self.tasks, batch)

    def test_counterfactual_review_vetoes_shown_example_and_confirms_numeric_result(self) -> None:
        # 看过一段实验设计与自己设计实验是不同的作答义务；同题计算温差可以只答数字。
        content = self.item.content.model_copy(
            update={
                "statement": "老师展示了设置对照组的过程。两支温度计读数为20和24摄氏度。",
                "units": [
                    BankUnit(
                        responses=[ResponseItem(key="r1", kind="free")],
                        key="a",
                        prompt="两者温差是多少摄氏度？",
                        answer_basis="4",
                    )
                ],
            }
        )
        item = self.item.model_copy(update={"content": content})
        experiment, difference = prepare_tasks(
            [
                self.task.model_copy(
                    update={
                        "key": "design",
                        "name": "设计对照实验",
                        "description": "独立设置对照组和实验组。",
                        "expected_output": "实验方案",
                        "completion_conditions": "对照组选择正确；自变量明确。",
                    }
                ),
                self.task.model_copy(
                    update={
                        "key": "temperature",
                        "name": "计算温差",
                        "description": "由两个温度读数计算温差。",
                        "expected_output": "温差",
                        "completion_conditions": "温差数值正确。",
                    }
                ),
            ]
        )
        tasks = [experiment, difference]
        question = content.units[0].prompt
        first = self.batch(("R1",), quote=question).matches[0]
        overreach = first.model_copy(update={"task_key": experiment.key})
        correct = first.model_copy(
            update={"task_key": difference.key, "judgment_reason": "答4即可。"}
        )
        first_round = ItemMatchBatch.model_validate(
            {
                "matches": [overreach, correct],
                "unmatched": [{"unit_key": "a", "task_keys": []}],
            }
        )
        review = ItemMatchBatch.model_validate(
            {
                "matches": [correct],
                "unmatched": [{"unit_key": "a", "task_keys": [experiment.key]}],
            }
        )
        verified = verified_assignments(item, tasks, first_round, review)
        self.assertEqual(
            [(link.task_key, link.can_assess) for link in verified], [("temperature", True)]
        )
        with self.assertRaisesRegex(ValueError, "复核"):
            verified_assignments(item, tasks, first_round, None)
        review_input = json.loads(match_prompt(content, tasks, review=True))
        self.assertEqual(review_input["mode"], "counterfactual_review")
        self.assertNotIn("matches", review_input)

    def test_two_rounds_keep_only_common_requirements_and_check_negative_matrix(self) -> None:
        full = self.batch()
        partial = self.batch(("R2",), judgeable=False)
        link = verified_assignments(self.item, self.tasks, full, partial)[0]
        self.assertEqual(link.requirement_ids, ["R2"])
        self.assertFalse(link.can_assess)
        self.assertFalse(verified_assignments(self.item, self.tasks, partial, self.batch(("R1",))))
        with self.assertRaises(ValueError):
            verified_assignments(
                self.item, self.tasks, full, partial.model_copy(update={"unmatched": []})
            )
