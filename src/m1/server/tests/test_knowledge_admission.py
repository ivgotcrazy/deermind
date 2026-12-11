"""验证提炼、独立复核和出处共同约束自动入选，边界抽样不影响正式候选。"""

import unittest
from uuid import uuid4

from deermind.product.materials.knowledge_admission import (
    CRITERIA,
    BoundaryCandidate,
    BoundaryCatalog,
    CandidateResponse,
    CheckResponse,
    JudgmentBatch,
    PeerComparison,
    candidates,
    decide,
    finalize,
)
from deermind.product.materials.unit_teaching import UnitDraft, UnitPlan, UnitTask, reviewed_draft
from deermind.product.public.material_editions import (
    ContentNode,
    ModelKnowledge,
    ModelTask,
    TeachingDependency,
    TeachingModel,
)
from deermind.spaces.domain.public import TaskAssessmentRequirements


class KnowledgeAdmissionTests(unittest.TestCase):
    def setUp(self) -> None:
        self.kc = ModelKnowledge(
            key="relation",
            name="等分关系",
            meaning="总量平均分给若干份",
            applicability="份数为正整数",
        )
        self.sources = {"n1": uuid4()}
        self.yes = CandidateResponse(
            key="relation",
            outcome="include",
            reason="教材引导归纳等分关系。",
            merge_key=None,
            checks=[
                CheckResponse(code=r.code, reason=r.question, verdict="pass", sources=["n1"])
                for r in CRITERIA
            ],
        )

    def test_every_criterion_has_two_traceable_answers(self) -> None:
        result = decide(self.kc, self.yes, self.yes, self.sources, True)
        self.assertEqual(result.outcome, "include")
        self.assertEqual([r.code for r in result.review], [r.code for r in CRITERIA])
        self.assertEqual([g.group for g in CRITERIA], ["定义"] * 4 + ["范围"] * 4 + ["规则"] * 5)
        self.assertTrue(
            all(r.node_ids == [self.sources["n1"]] for r in result.extraction + result.review)
        )

    def test_prerequisite_can_transfer_but_fails_teaching_scope(self) -> None:
        checks = [
            c.model_copy(update={"verdict": "fail", "reason": "练习预设此关系，未专门教授。"})
            if c.code in {"S1", "S2", "S3", "S4"}
            else c
            for c in self.yes.checks
        ]
        no = self.yes.model_copy(update={"outcome": "exclude", "checks": checks})
        self.assertEqual(decide(self.kc, no, no, self.sources, True).outcome, "exclude")
        self.assertEqual(decide(self.kc, self.yes, no, self.sources, True).outcome, "pending")
        inconsistent = no.model_copy(update={"outcome": "include"})
        self.assertEqual(
            decide(self.kc, inconsistent, inconsistent, self.sources, True).outcome, "pending"
        )

    def test_missing_duplicate_foreign_or_unfounded_answers_cannot_pass(self) -> None:
        first, *rest = self.yes.checks
        for checks in (
            rest,
            [first, first, *rest],
            [first.model_copy(update={"sources": ["n99"]}), *rest],
            [first.model_copy(update={"verdict": "na"}), *rest],
            [first.model_copy(update={"reason": " "}), *rest],
        ):
            with self.subTest(checks=checks[0].code):
                second = self.yes.model_copy(update={"checks": checks})
                r = decide(self.kc, self.yes, second, self.sources, True)
                self.assertEqual(r.outcome, "pending")
                self.assertEqual(r.review[0].verdict, "uncertain")
        self.assertEqual(decide(self.kc, self.yes, None, self.sources, True).outcome, "pending")

    def test_clear_scope_exclusion_does_not_require_settling_a_synonym(self) -> None:
        checks = [
            c.model_copy(update={"verdict": "fail"})
            if c.code in {"S1", "S2", "S3", "S4"}
            else c.model_copy(update={"verdict": "uncertain"})
            if c.code == "R2"
            else c
            for c in self.yes.checks
        ]
        outside = self.yes.model_copy(update={"outcome": "exclude", "checks": checks})
        self.assertEqual(decide(self.kc, outside, outside, self.sources, True).outcome, "exclude")
        missing_scope = outside.model_copy(
            update={
                "checks": [
                    c.model_copy(update={"sources": []}) if c.code == "S3" else c for c in checks
                ]
            }
        )
        self.assertEqual(
            decide(self.kc, outside, missing_scope, self.sources, True).outcome, "pending"
        )

    def test_boundary_sample_does_not_cap_generated_knowledge(self) -> None:
        task = UnitTask(
            assessment_requirements=TaskAssessmentRequirements(understanding=None, transfer=None),
            key="t",
            name="解释等分",
            knowledge=self.kc,
            chapter_id="n1",
            source_nodes=["n1"],
            description="解释",
            expected_output="等量关系",
            completion_conditions="关系正确",
            insufficient_example="只报答案",
            prerequisites=[],
        )
        addition = BoundaryCandidate(
            knowledge=self.kc.model_copy(update={"name": "生活换算"}), source_nodes=["n1"]
        )
        rows = candidates(
            UnitDraft(tasks=[task], reuse=[], gaps=[]), BoundaryCatalog(candidates=[addition]), 0, 0
        )
        self.assertEqual([r.knowledge for r in rows], [self.kc])
        original = UnitDraft(tasks=[task], reuse=[], gaps=[]).model_dump(mode="json")
        no_changes = reviewed_draft(
            original, {"tasks": [], "remove": [], "gaps": None, "reuse": None}
        )
        self.assertEqual(no_changes.tasks, [task])
        change = task.model_copy(update={"name": "解释等分关系"})
        updated = reviewed_draft(
            original,
            {"tasks": [change.model_dump(mode="json")], "remove": [], "gaps": None, "reuse": None},
        )
        self.assertEqual(updated.tasks, [change])

    def test_merging_a_candidate_preserves_other_tasks_prerequisite(self) -> None:
        node_id = self.sources["n1"]
        node = ContentNode(
            node_id=node_id,
            parent_id=None,
            node_kind="section",
            sibling_order=1,
            content={"text": "等分"},
            covered_page_ids=[uuid4()],
        )
        plan = UnitPlan(0, groups=[{node_id: [node]}])
        old = self.kc.model_copy(update={"key": "other", "name": "同义表述"})
        winner = ModelTask(
            key="mastery",
            name="解释",
            task_type="knowledge",
            knowledge_key=self.kc.key,
            chapter_id=node_id,
            source_nodes=[node_id],
            description="解释关系",
            expected_output="说明",
            completion_conditions="解释成立",
        )
        previous = winner.model_copy(update={"key": "previous", "knowledge_key": old.key})
        app = winner.model_copy(
            update={
                "key": "application",
                "task_type": "composite",
                "knowledge_key": None,
                "prerequisites": [TeachingDependency(task_key="previous", reason="需要等分关系")],
            }
        )
        merge = self.yes.model_copy(
            update={
                "key": old.key,
                "outcome": "merge",
                "merge_key": self.kc.key,
                "checks": [
                    c.model_copy(update={"verdict": "fail"}) if c.code == "R2" else c
                    for c in self.yes.checks
                ],
            }
        )
        batch = JudgmentBatch(candidates=[self.yes, merge])
        subjects = [BoundaryCandidate(knowledge=k, source_nodes=["n1"]) for k in (self.kc, old)]
        model, reviews, log = finalize(
            uuid4(),
            TeachingModel(knowledge=[self.kc, old], tasks=[winner, previous, app]),
            [],
            [subjects],
            [plan],
            {node_id: "n1"},
            [batch, batch],
        )
        self.assertFalse(reviews)
        self.assertEqual([r.outcome for r in log.decisions], ["include", "merge"])
        self.assertEqual(model.knowledge, [self.kc])
        self.assertEqual(model.tasks[-1].prerequisites[0].task_key, "mastery")

        both_include = JudgmentBatch(
            candidates=[self.yes, self.yes.model_copy(update={"key": old.key})]
        )
        pair = PeerComparison(
            representative=self.kc.key,
            duplicate=old.key,
            reason="符号与文字描述同一平均分关系。",
            sources=["n1"],
        )
        for sources, outcome in ((["n1"], "pending"), (["n2"], "include")):
            catalog = BoundaryCatalog(
                candidates=[], comparisons=[pair.model_copy(update={"sources": sources})]
            )
            _, issues, log = finalize(
                uuid4(),
                TeachingModel(knowledge=[self.kc, old], tasks=[winner, previous]),
                [],
                [subjects],
                [plan],
                {node_id: "n1"},
                [both_include, both_include],
                [catalog],
            )
            self.assertEqual([r.outcome for r in log.decisions], ["include", outcome])
            if outcome == "pending":
                self.assertIn("同一平均分关系", log.decisions[1].reason)
                self.assertEqual(issues[0].candidate_key, old.key)

        second_id = uuid4()
        another = node.model_copy(update={"node_id": second_id})
        _, _, unchanged = finalize(
            uuid4(),
            TeachingModel(knowledge=[self.kc, old], tasks=[winner, previous]),
            [],
            [[subjects[0], subjects[1].model_copy(update={"source_nodes": ["n2"]})]],
            [UnitPlan(0, groups=[{node_id: [node, another]}])],
            {node_id: "n1", second_id: "n2"},
            [both_include, both_include],
            [BoundaryCatalog(candidates=[], comparisons=[pair])],
        )
        self.assertEqual([r.outcome for r in unchanged.decisions], ["include", "include"])
