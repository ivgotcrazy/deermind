"""已配关系复核必须识别同题中的不同交付物，结果只能缩小原有范围。"""

import json
import unittest
from uuid import uuid4

from deermind.abstractions.question import ResponseItem
from deermind.product.materials.item_match_check import (
    TargetCheck,
    TargetCheckBatch,
    checked_assignments,
    target_check_prompt,
)
from deermind.product.materials.item_matching import prepare_tasks
from deermind.product.public.material_editions import ModelTask
from deermind.spaces.domain.item_bank.public import (
    BankItemContent,
    BankItemView,
    BankUnit,
    ManualOrigin,
)
from deermind.spaces.domain.public import BankTaskAssignment


class OutputTargetTests(unittest.TestCase):
    def setUp(self) -> None:
        self.item = BankItemView(
            course_id=uuid4(),
            item_id=uuid4(),
            revision=2,
            version=1,
            selected_version=1,
            status="approved",
            links=[],
            at_risk_tasks=[],
            content=BankItemContent(
                structured=True,
                title="农场记录",
                statement="某果园有30棵苹果树，占果树的60%。",
                units=[
                    BankUnit(
                        responses=[ResponseItem(key="r1", kind="free")],
                        key="share",
                        prompt="写出苹果树所占的百分比。",
                        answer_basis="60%",
                    ),
                    BankUnit(
                        responses=[ResponseItem(key="r1", kind="free")],
                        key="total",
                        prompt="计算果园果树总棵数。",
                        answer_basis="50棵",
                    ),
                ],
                source=ManualOrigin(kind="manual"),
            ),
        )
        self.tasks = prepare_tasks(
            [
                ModelTask(
                    key="count-total",
                    name="根据分率求总体数量",
                    description="根据部分数量和分率求总棵数。",
                    expected_output="果树总棵数",
                    completion_conditions="结果正确。",
                    chapter_id=uuid4(),
                    source_nodes=[],
                    task_type="knowledge_application",
                    knowledge_key=None,
                )
            ]
        )
        self.links = [
            BankTaskAssignment(
                item_id=self.item.item_id,
                item_version=1,
                task_key="count-total",
                unit_key=key,
                requirement_ids=["R1"],
                origin="automatic",
                rationale="旧结论不得送回审核。",
                can_assess=True,
            )
            for key in ("share", "total")
        ]
        self.percent = TargetCheck(
            unit_key="share",
            task_key="count-total",
            requirement_id="R1",
            provided="苹果树数量",
            minimum_response="百分比",
            production="produce",
            question_quote="写出苹果树所占的百分比",
            actual_output="苹果树占全部果树的60%",
            actual_kind="ratio_or_percentage",
            task_quote="果树总棵数",
            required_output="果树总数50棵",
            required_kind="count",
            alignment="same",
            extent="whole_requirement",
            elicitation="required",
            reason="同一果园，但百分数无法代替总棵数。",
        )
        self.count = self.percent.model_copy(
            update={
                "unit_key": "total",
                "question_quote": "果园果树总棵数",
                "actual_kind": "count",
                "actual_output": "50棵",
                "reason": "所问与要求都为全部果树的棵数。",
            }
        )

    def test_same_verdict_cannot_override_different_output_types(self) -> None:
        checked = checked_assignments(
            self.item, self.tasks, self.links, TargetCheckBatch(checks=[self.percent, self.count])
        )
        self.assertEqual([(a.unit_key, a.can_assess) for a in checked], [("total", True)])
        body = target_check_prompt(self.item.content, self.tasks, self.links[:1])
        self.assertEqual(set(json.loads(body)["units"]), {"share"})
        self.assertNotIn("旧结论", body)
        self.assertNotIn("answer_basis", body)

    def test_same_class_still_requires_correct_object_and_student_production(self) -> None:
        for change in [
            {"alignment": "different_object"},
            {"alignment": "different_action"},
            {"elicitation": "given"},
            {"production": "read"},
            {"production": "uncertain"},
            {"elicitation": "optional"},
            {"extent": "partial"},
            {"extent": "needs_other_units"},
            {"extent": "condition_absent"},
        ]:
            result = TargetCheckBatch(checks=[self.count.model_copy(update=change)])
            self.assertEqual(checked_assignments(self.item, self.tasks, self.links[1:], result), [])

    def test_missing_basis_preserves_partial_exercise_and_scoped_quantifier(self) -> None:
        # 同一结果既可称「棵数」也可称「绝对数量」。单问不能代替对三个果园逐一计数。
        task = self.tasks[0].model_copy(
            update={
                "capability_requirements": [],
                "completion_conditions": "所求总棵数正确；三个果园的种类与计数单位均判断正确。",
            }
        )
        tasks = prepare_tasks([task])
        content = self.item.content.model_copy(
            update={
                "units": [
                    BankUnit(
                        responses=[ResponseItem(key="r1", kind="free")],
                        key="total",
                        prompt="计算果园果树总棵数。",
                    )
                ]
            }
        )
        draft = self.item.model_copy(
            update={"content": content, "status": "draft", "selected_version": None}
        )
        proposal = self.links[1].model_copy(
            update={"requirement_ids": ["R1", "R2"], "can_assess": False}
        )
        actual = self.count.model_copy(update={"required_kind": "absolute_quantity"})
        three = self.count.model_copy(
            update={"requirement_id": "R2", "extent": "needs_other_units"}
        )
        result = checked_assignments(
            draft, tasks, [proposal], TargetCheckBatch(checks=[actual, three])
        )
        self.assertEqual([(a.requirement_ids, a.can_assess) for a in result], [(["R1"], False)])
        self.assertNotIn("缺少答案判定依据", result[0].rationale)
        self.assertIn("[R2] 需要合并其他小问才能满足。", result[0].rationale)

    def test_reviewer_must_check_every_candidate_and_ground_positive_question(self) -> None:
        for rows in (
            [self.count],
            [self.percent, self.count, self.count],
            [self.percent, self.count.model_copy(update={"question_quote": "课堂答案：50棵"})],
        ):
            with self.subTest(rows=rows), self.assertRaises(ValueError):
                checked_assignments(
                    self.item, self.tasks, self.links, TargetCheckBatch(checks=rows)
                )

    def test_negative_needs_no_quote_and_reason_uses_requirement_id(self) -> None:
        negative = TargetCheck.model_validate(
            self.percent.model_dump()
            | {"question_quote": "", "task_quote": "", "alignment": "outside_scope"}
        )
        for quote in ("结果正确", "无此段落"):
            positive = self.count.model_copy(update={"task_quote": quote})
            links = checked_assignments(
                self.item, self.tasks, self.links, TargetCheckBatch(checks=[negative, positive])
            )
            self.assertEqual([link.unit_key for link in links], ["total"])
            self.assertEqual(links[0].rationale, "[R1] 题面原文「果园果树总棵数」")
            self.assertNotIn("无此段落", links[0].rationale)

    def test_normalized_quote_echoes_original_and_repair_identifies_specific_requirement(
        self,
    ) -> None:
        item = self.item.model_copy(
            update={
                "content": self.item.content.model_copy(
                    update={
                        "units": [
                            BankUnit(
                                responses=[ResponseItem(key="r1", kind="free")],
                                key="total",
                                prompt="按表（Ａ） 计算\n总棵数。",
                                answer_basis="50棵",
                            )
                        ]
                    }
                )
            }
        )
        accepted = self.count.model_copy(update={"question_quote": "按表(A)计算 总棵数"})
        links = checked_assignments(
            item, self.tasks, self.links[1:], TargetCheckBatch(checks=[accepted])
        )
        self.assertEqual(links[0].requirement_ids, ["R1"])
        for quote in ("不存在于题面的描述", "50棵"):
            wrong = accepted.model_copy(update={"question_quote": quote})
            with self.assertRaisesRegex(
                ValueError, "unit=total task=count-total requirement=R1"
            ) as captured:
                checked_assignments(
                    item, self.tasks, self.links[1:], TargetCheckBatch(checks=[wrong])
                )
            self.assertIn("按表（Ａ）", str(captured.exception))
            self.assertIn("结果正确。", str(captured.exception))
