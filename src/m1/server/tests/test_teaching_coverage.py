"""用不同教学意图共享一道题的反例，验证最终复核不会把同源等同于同一能力。"""

from unittest import TestCase
from uuid import uuid4

from deermind.product.materials import teaching_coverage as coverage
from deermind.product.materials.unit_teaching import TeachingAim, UnitDraft, UnitOutline, UnitTask
from deermind.product.public.material_editions import (
    DraftAssessment,
    ModelKnowledge,
    ModelTask,
    TeachingModel,
)
from deermind.spaces.domain.public import CompletionRequirement, UnderstandingRequirements


class CoverageTests(TestCase):
    def setUp(self) -> None:
        self.edition = uuid4()
        self.sources = {"n1": uuid4(), "n2": uuid4()}
        self.aim = TeachingAim(
            ability="解释商表示的份数",
            knowledge="总量中包含几个每份量",
            observable="指出商的含义",
            source_nodes=["n2"],
        )
        self.outline = UnitOutline(aims=[self.aim])
        self.task = ModelTask(
            key="count",
            name="计算份数",
            description="给出份数",
            task_type="knowledge_application",
            knowledge_key=None,
            chapter_id=self.sources["n1"],
            source_nodes=[self.sources["n2"]],
            completion_conditions="计算正确",
        )
        self.model = TeachingModel(tasks=[self.task], knowledge=[])
        self.draft = UnitDraft(tasks=[], gaps=[], reuse=[])

    def test_removing_a_knowledge_task_preserves_its_distinct_assessment_for_review(self) -> None:
        self.draft.tasks.append(
            UnitTask(
                key="explain",
                name="解释包含关系",
                knowledge=ModelKnowledge(
                    key="contains", name="包含关系", meaning="求份数", applicability="每份量大于零"
                ),
                chapter_id="n1",
                source_nodes=["n2"],
                description="说明为什么能除",
                expected_output="解释",
                completion_conditions="说出每半张为一份",
                insufficient_example="只有数字",
                prerequisites=[],
                assessment_requirements=DraftAssessment(
                    understanding=None, transfer_constraint=None
                ),
            )
        )
        points = coverage.targets(self.outline, self.draft, self.model)
        self.assertEqual(len(points), 2)
        self.assertEqual(points["r1"].observable, "说出每半张为一份")
        rows = [
            coverage.Check(
                target="a1",
                outcome="covered",
                task_key="count",
                sources=["n2"],
                reason="能判断份数",
            ),
            coverage.Check(
                target="r1",
                outcome="missing",
                task_key="count",
                sources=["n2"],
                reason="计算任务不要求说明每份量。请补充解释要求。",
            ),
        ]
        issues = coverage.reviews(
            self.edition, points, self.sources, self.model, coverage.Audit(checks=rows)
        )
        self.assertEqual(len(issues), 1)
        self.assertEqual(issues[0].task_keys, ["count"])
        self.assertEqual(issues[0].node_ids, [self.sources["n2"]])
        self.assertIn("每份量", issues[0].detail)
        self.assertEqual(self.model.tasks, [self.task])

        # 只保留计算任务时，原来单独评估的理解和迁移不能悄悄消失。
        task = self.draft.tasks[0]
        self.draft.tasks[0] = task.model_copy(
            update={
                "assessment_requirements": DraftAssessment(
                    understanding=UnderstandingRequirements(
                        goal="说明商为什么表示份数",
                        requirements=[
                            CompletionRequirement(id="understanding.1", text="指出除数表示每份量")
                        ],
                    ),
                    transfer_constraint="按图推断每份量，并求出份数",
                )
            }
        )
        targets = coverage.targets(self.outline, self.draft, self.model)
        self.assertEqual(
            targets["r1.understanding"].observable, "说明商为什么表示份数；指出除数表示每份量"
        )
        self.assertEqual(targets["r1.transfer"].observable, "按图推断每份量，并求出份数")
        claimed = coverage.Audit(checks=[rows[0].model_copy(update={"target": k}) for k in targets])
        problems = coverage.reviews(self.edition, targets, self.sources, self.model, claimed)
        self.assertEqual(len(problems), 2)
        self.assertTrue(any("理解" in item.title for item in problems))
        self.assertTrue(any("迁移" in item.title for item in problems))
        restored = self.task.model_copy(
            update={"assessment_requirements": self.draft.tasks[0].assessment_requirements}
        )
        self.assertFalse(
            coverage.reviews(
                self.edition,
                targets,
                self.sources,
                TeachingModel(tasks=[restored], knowledge=[]),
                claimed,
            )
        )

    def test_no_silent_success_for_omitted_duplicate_untraceable_or_removed_targets(self) -> None:
        points = coverage.targets(self.outline, self.draft, self.model)
        row = coverage.Check(
            target="a1", outcome="covered", task_key="count", sources=["n2"], reason="指向本节活动"
        )
        for rows in (
            [],
            [row, row],
            [row.model_copy(update={"sources": ["n9"]})],
            [row.model_copy(update={"task_key": "deleted"})],
            [row.model_copy(update={"reason": " "})],
            [row.model_copy(update={"sources": ["n1"]})],
        ):
            with self.subTest(rows=rows):
                reviews = coverage.reviews(
                    self.edition, points, self.sources, self.model, coverage.Audit(checks=rows)
                )
                self.assertEqual(len(reviews), 1)
                self.assertEqual(reviews[0].kind, "model")
                self.assertIn(self.sources["n2"], reviews[0].node_ids)
                self.assertNotIn("deleted", reviews[0].task_keys)
                self.assertIsNone(reviews[0].resolution)

    def test_new_source_finding_is_not_lost_when_outline_was_empty(self) -> None:
        audit = coverage.Audit(
            checks=[
                coverage.Check(
                    target=None,
                    outcome="missing",
                    task_key=None,
                    sources=["n2"],
                    reason="分饼引入分数份量。请核对是否遗漏商的含义。",
                )
            ]
        )
        issues = coverage.reviews(self.edition, {}, self.sources, self.model, audit)
        self.assertEqual(len(issues), 1)
        self.assertEqual(issues[0].task_keys, [])
        self.assertEqual(issues[0].node_ids, [self.sources["n2"]])
        self.assertIn("分饼", issues[0].detail)

    def test_supported_exclusion_or_reuse_does_not_open_an_issue(self) -> None:
        points = coverage.targets(self.outline, self.draft, self.model)
        for status, key in (("excluded", None), ("merged", "count"), ("covered", "count")):
            row = coverage.Check.model_validate(
                dict(target="a1", outcome=status, task_key=key, sources=["n2"], reason="有原文支持")
            )
            self.assertFalse(
                coverage.reviews(
                    self.edition, points, self.sources, self.model, coverage.Audit(checks=[row])
                )
            )
