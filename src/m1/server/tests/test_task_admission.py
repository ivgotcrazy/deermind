"""逐项任务判断必须能回到本单元出处，缺项、分歧及复制不能变成自动通过。"""

import unittest
from uuid import uuid4

from deermind.product.materials.knowledge_admission import CheckResponse
from deermind.product.materials.task_admission import (
    CRITERIA,
    TaskJudgments,
    TaskResponse,
    answers,
    finalize,
)
from deermind.product.materials.unit_teaching import UnitDraft, UnitPlan, UnitTask
from deermind.product.public.material_editions import ContentNode, ModelTask, TeachingModel
from deermind.spaces.domain.public import TaskAssessmentRequirements


class TaskAdmissionTests(unittest.TestCase):
    def setUp(self) -> None:
        self.node = uuid4()
        self.checks = [
            CheckResponse(code=c.code, verdict="pass", reason=c.title, sources=["n1"])
            for c in CRITERIA
        ]

    def batch(self, checks: list[CheckResponse]) -> TaskJudgments:
        return TaskJudgments(tasks=[TaskResponse(key="task", checks=checks)])

    def test_missing_duplicate_and_foreign_evidence(self) -> None:
        checks = self.checks[1:] + [self.checks[1]]
        checks[1] = checks[1].model_copy(update={"sources": ["n1", "n23"]})
        result = answers(self.batch(checks), "task", True, {"n1": self.node})
        self.assertEqual(len(result), 12)
        self.assertEqual([c.code for c in result if c.verdict == "uncertain"], ["D1", "D2", "D3"])
        self.assertTrue(all(c.node_ids == [self.node] for c in result[3:]))

    def test_only_knowledge_tasks_can_skip_composite_requirement(self) -> None:
        self.checks[-1] = self.checks[-1].model_copy(update={"verdict": "na"})
        batch = self.batch(self.checks)
        for knowledge, verdict in [(True, "na"), (False, "uncertain")]:
            answer = answers(batch, "task", knowledge, {"n1": self.node})[-1]
            self.assertEqual(answer.verdict, verdict)
            if not knowledge:
                self.assertIn("对本任务适用", answer.reason)
                self.assertIn(self.checks[-1].reason, answer.reason)

    def test_disagreement_stays_with_its_task(self) -> None:
        n = ContentNode(
            node_id=self.node,
            parent_id=None,
            node_kind="section",
            sibling_order=1,
            content={"text": "等分"},
            covered_page_ids=[uuid4()],
        )
        t = UnitTask(
            assessment_requirements=TaskAssessmentRequirements(understanding=None, transfer=None),
            key="task",
            name="解释等分关系",
            knowledge=None,
            chapter_id="n1",
            source_nodes=["n1"],
            description="解释等分",
            expected_output="说明",
            completion_conditions="必须画图",
            insufficient_example="只报答案",
            prerequisites=[],
        )
        draft = UnitDraft(tasks=[t], reuse=[], gaps=[])
        task = ModelTask.model_validate(draft.resolve({"n1": self.node}).tasks[0].model_dump())
        model = TeachingModel(knowledge=[], tasks=[task])
        review = [
            c.model_copy(update={"verdict": "fail", "reason": "教材也接受完整的口头说明。"})
            if c.code == "E2"
            else c
            for c in self.checks
        ]
        report, tickets = finalize(
            uuid4(),
            model,
            [draft],
            [UnitPlan(0, groups=[{self.node: [n]}])],
            {self.node: "n1"},
            [self.batch(self.checks), self.batch(review)],
        )
        self.assertEqual(report.decisions[0].disputed_codes, ["E2"])
        self.assertEqual(tickets[0].task_criteria, ["E2"])
        self.assertEqual(tickets[0].task_keys, ["task"])
        self.assertEqual(tickets[0].node_ids, [self.node])
        self.assertEqual(report.decisions[0].extraction[7].verdict, "pass")
        self.assertEqual(report.decisions[0].review[7].verdict, "fail")
        with self.assertRaisesRegex(ValueError, "轮次不完整"):
            finalize(
                uuid4(),
                model,
                [draft],
                [UnitPlan(0, groups=[{self.node: [n]}])],
                {self.node: "n1"},
                [self.batch(review)],
            )
