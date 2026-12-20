"""固定目标的知识汇总只读原任务结果，不推导前置或关联知识的成绩。"""

import unittest
from datetime import UTC, datetime
from decimal import Decimal
from uuid import uuid4

from deermind.abstractions.events import Ref
from deermind.product.learning.knowledge_progress import Processing, summarize
from deermind.product.public.learning_targets import (
    GoalItem,
    TargetAspect,
    TargetAspectRef,
    TaskConditions,
)
from deermind.product.public.material_editions import MapTask
from deermind.spaces.domain.public import KnowledgeRef, TaskAssessmentRequirements, TaskRef
from deermind.spaces.evaluation.goal_calculation import CoveredAnswer, Observation, derive_target
from deermind.spaces.evaluation.public import ClaimRef, ItemDecision


class KnowledgeProgressTests(unittest.TestCase):
    def setUp(self) -> None:
        self.core = KnowledgeRef(kind="kc", object_id=uuid4(), version=2)
        self.items: list[GoalItem] = []
        self.entries: list[MapTask] = []
        for title in ("释义", "求份数", "连续求整体"):
            claim = ClaimRef(claim_id=uuid4(), revision=1)
            task = TaskRef(kind="task", object_id=uuid4(), version=2)
            chapter = uuid4()
            self.items.append(
                GoalItem(
                    title=title,
                    item_id=uuid4(),
                    task_ref=task,
                    claim_ref=claim,
                    chapter_refs=[chapter],
                    task_conditions=TaskConditions(description=""),
                    aspects=[
                        TargetAspect(
                            aspect_ref=TargetAspectRef(claim_ref=claim, aspect_code="independent"),
                            condition_values={},
                        )
                    ],
                )
            )
            composite = title == "连续求整体"
            self.entries.append(
                MapTask(
                    name=title,
                    chapter_id=chapter,
                    task_ref=task,
                    assessment_basis="task_requirements",
                    assessment_requirements=TaskAssessmentRequirements(
                        understanding=None, transfer=None
                    ),
                    method_names=[],
                    method_refs=[],
                    method_knowledge=[],
                    prerequisites=[],
                    knowledge=[] if composite else [self.core],
                    knowledge_names=[] if composite else ["分数除法中的份数"],
                )
            )
        stamp = datetime(2026, 12, 1, tzinfo=UTC)
        answer = CoveredAnswer(
            Ref(owner="evaluation", type="evidence", id=str(uuid4())), "eligible", {}
        )
        self.results = derive_target(
            self.items,
            {},
            {
                (i.claim_ref, None, "independent"): Observation(Decimal(p), [answer], stamp)
                for i, p in zip(self.items, ("0.96", "0.84", "0.99"), strict=True)
            },
            as_of=stamp,
        ).items

    def test_goal_order_and_reused_chapters_do_not_change_mean(self) -> None:
        first, second, third = self.items
        self.entries[2] = self.entries[2].model_copy(update={"related_knowledge": [self.core]})
        self.entries.append(self.entries[1].model_copy(update={"chapter_id": uuid4()}))
        groups, composite, missing = summarize(self.items, self.entries, self.results, set(), None)
        self.assertEqual(composite, [third.item_id])
        self.assertEqual(missing, [])
        self.assertEqual(len(groups), 1)
        group = groups[0]
        self.assertEqual(group.item_ids, [first.item_id, second.item_id])
        self.assertEqual(
            (group.mean, group.met_count, group.selected_count), (Decimal("0.90"), 1, 2)
        )
        self.assertEqual(group.status, "needs_strengthening")
        single = summarize([first], self.entries, self.results[:1], set(), None)[0][0]
        self.assertEqual((single.mean, single.status), (Decimal("0.96"), "met"))
        self.assertEqual(summarize([third], self.entries, self.results[2:], set(), None)[0], [])

    def test_unknown_initial_estimate_and_space_processing_are_not_scores(self) -> None:
        untested = derive_target(self.items, {}, {}).items
        cases: list[tuple[str, list[ItemDecision] | None, Processing]] = [
            ("untested", untested, None),
            ("partial", [self.results[0], *untested[1:]], None),
            ("unavailable", self.results[:1], None),
            ("failed", self.results, "failed"),
            ("pending", self.results, "pending"),
            ("pending", None, None),
        ]
        for state, results, processing in cases:
            with self.subTest(state=state):
                group = summarize(self.items, self.entries, results, set(), processing)[0][0]
                self.assertEqual(group.status, state)
                self.assertIsNone(group.mean)

    def test_conflicting_claim_and_missing_task_version_block_summary(self) -> None:
        wrong = self.results[1].model_copy(update={"claim_ref": self.items[0].claim_ref})
        groups, _, missing = summarize(
            self.items, self.entries, [self.results[0], wrong, self.results[2]], set(), None
        )
        self.assertEqual(missing, [self.items[1].item_id])
        self.assertEqual(groups[0].status, "unavailable")
        self.assertIsNone(groups[0].mean)
        self.entries.pop(1)
        groups, _, missing = summarize(self.items, self.entries, self.results, set(), None)
        self.assertEqual(missing, [self.items[1].item_id])
        self.assertIsNone(groups[0].mean)

    def test_retest_and_rounding_preserve_task_attainment(self) -> None:
        item = self.results[1]
        aspect = item.aspects[0].model_copy(update={"retest_due": True})
        close = item.model_copy(
            update={"aspects": [aspect], "current_probability": Decimal("0.89999")}
        )
        group = summarize([self.items[1]], self.entries, [close], set(), None)[0][0]
        self.assertEqual(group.mean, Decimal("0.89999"))
        self.assertEqual(group.status, "needs_strengthening")
        self.assertEqual(group.retest_item_ids, [item.item_id])

    def test_conflicting_reuse_does_not_choose_the_first_definition(self) -> None:
        changed = TaskAssessmentRequirements(understanding="说明理由", transfer=None)
        self.entries.append(
            self.entries[0].model_copy(
                update={"chapter_id": uuid4(), "assessment_requirements": changed}
            )
        )
        groups, _, missing = summarize(self.items, self.entries, self.results, set(), None)
        self.assertEqual(missing, [self.items[0].item_id])
        self.assertEqual(groups[0].status, "unavailable")
        self.assertIsNone(groups[0].mean)
