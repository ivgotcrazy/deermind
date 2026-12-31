"""目标状态尊重观测精度、方法边界和证据条件。"""

import unittest
from datetime import UTC, datetime, timedelta
from decimal import Decimal
from unittest.mock import AsyncMock
from uuid import uuid4

from deermind.abstractions.events import Ref
from deermind.product.public.learning_targets import (
    GoalItem,
    MethodRequirement,
    TargetAspect,
    TargetAspectRef,
    TaskConditions,
)
from deermind.spaces.domain.public import SolutionRef
from deermind.spaces.evaluation import belief
from deermind.spaces.evaluation.goal_calculation import (
    BeliefKey,
    CoveredAnswer,
    GoalKey,
    Observation,
    current_mastery,
    derive_target,
)
from deermind.spaces.evaluation.goal_results import GoalResults
from deermind.spaces.evaluation.public import ClaimRef


class GoalCalculationTests(unittest.TestCase):
    def test_three_aspects_use_mean_and_retest_without_creating_evidence(self) -> None:
        stamp = datetime(2026, 12, 1, tzinfo=UTC)
        claim = ClaimRef(claim_id=uuid4(), revision=1)
        aspects = [
            TargetAspect(
                aspect_ref=TargetAspectRef(claim_ref=claim, aspect_code=code), condition_values={}
            )
            for code in ("independent", "understanding", "transfer")
        ]
        item = GoalItem(
            item_id=uuid4(),
            title="由部分量和分率求整体",
            claim_ref=claim,
            chapter_refs=[uuid4()],
            aspects=aspects,
            methods=[],
            task_conditions=TaskConditions(description=""),
        )
        answer = CoveredAnswer(
            Ref(owner="evaluation", type="evidence", id=str(uuid4())), "eligible", {}
        )
        observations: dict[BeliefKey, Observation] = {
            (claim, None, aspect.aspect_ref.aspect_code): Observation(Decimal(p), [answer], stamp)
            for aspect, p in zip(aspects, ("0.98", "0.97", "0.75"), strict=True)
        }
        stored = derive_target([item], {}, observations, as_of=stamp)
        self.assertEqual(stored.items[0].current_probability, Decimal("0.90"))
        self.assertEqual(stored.items[0].attainment, "met")
        later = stamp + timedelta(days=10)
        live = current_mastery(stored, later)
        self.assertTrue(live.items[0].aspects[0].retest_due)
        self.assertFalse(live.items[0].aspects[2].retest_due)
        self.assertEqual(live.items[0].aspects[0].evidence_refs, [answer.evidence_ref])
        self.assertEqual(current_mastery(live, later), live)
        self.assertEqual(stored.items[0].attainment, "met")
        # 普通检测到期后的正证和负证都消除本方面提醒，其他方面仍到期。
        for verdict in ("positive", "negative"):
            prior = live.items[0].aspects[0].current_probability
            assert prior is not None
            update = belief.update_observation(float(prior), verdict, belief.M1_PARAMETERS)
            after = derive_target(
                [item],
                {},
                {
                    **observations,
                    (claim, None, "independent"): Observation(
                        Decimal(str(update.p_obs)), [answer], later
                    ),
                },
                as_of=later,
            )
            received = after.items[0].aspects
            self.assertFalse(received[0].retest_due)
            self.assertEqual(received[0].attainment == "met", verdict == "positive")
            self.assertTrue(received[1].retest_due)
            self.assertEqual(received[2], live.items[0].aspects[2])
        untested = derive_target([item], {}, {}, as_of=later).items[0]
        self.assertEqual(untested.current_probability, Decimal("0.5"))
        self.assertEqual(untested.attainment, "unknown")
        self.assertFalse(any(a.retest_due for a in untested.aspects))

    def test_threshold_needs_eligible_evidence_and_precise_observation(self) -> None:
        claim = ClaimRef(claim_id=uuid4(), revision=1)
        first, second = (
            SolutionRef(kind="solution", object_id=uuid4(), version=1) for _ in range(2)
        )
        chapter = uuid4()
        aspect = TargetAspect(
            aspect_ref=TargetAspectRef(claim_ref=claim, aspect_code="independent"),
            condition_values={"help": "none"},
        )
        item = GoalItem(
            item_id=uuid4(),
            title="四分之一",
            claim_ref=claim,
            chapter_refs=[chapter],
            task_conditions=TaskConditions(description="增加四分之一"),
            method_mode="each",
            methods=[
                MethodRequirement(method_ref=method, chapter_refs=[chapter], aspects=[aspect])
                for method in (first, second)
            ],
        )
        self.assertEqual(derive_target([item], {}, {}).attainment, "unknown")
        evidence = Ref(owner="evaluation", type="evidence", id=str(uuid4()))
        correct_scope = CoveredAnswer(evidence, "eligible", {"help": "none"}, "增加四分之一")
        other_scope = CoveredAnswer(evidence, "eligible", {"help": "none"}, "增加五分之一")
        first_key, second_key = (claim, first, "independent"), (claim, second, "independent")
        snapshot: dict[BeliefKey, Observation] = {
            first_key: Observation(Decimal("0.9000"), [correct_scope]),
            second_key: Observation(Decimal("0.96"), [other_scope]),
        }
        self.assertEqual(derive_target([item], {}, snapshot).attainment, "unknown")
        alternative = item.model_copy(update={"method_mode": "any_one"})
        self.assertEqual(derive_target([alternative], {}, snapshot).attainment, "met")
        snapshot[second_key] = Observation(Decimal("0.89999"), [correct_scope])
        self.assertEqual(derive_target([item], {}, snapshot).attainment, "needs_strengthening")
        gaps: dict[GoalKey, list[str]] = {
            (item.item_id, second, "independent"): ["missing_aspect_rule"]
        }
        self.assertEqual(derive_target([item], gaps, snapshot).readiness, "unprepared")
        self.assertEqual(derive_target([alternative], gaps, snapshot).attainment, "met")


class GoalHistoryTests(unittest.IsolatedAsyncioTestCase):
    async def test_history_uses_cutoff_and_only_applied_results(self) -> None:
        stamp = datetime(2026, 12, 1, tzinfo=UTC)
        scope, basis = uuid4(), uuid4()
        db = AsyncMock()
        db.scalar.return_value = None
        self.assertIsNone(await GoalResults.at_time(db, scope, basis, stamp))
        query, params = db.scalar.await_args.args
        self.assertEqual(params, {"scope": scope, "basis": basis, "cutoff": stamp})
        self.assertIn("g.current_state_applied AND g.created_at<=:cutoff", str(query))
        self.assertIn("i.mastery_publication_seq DESC", str(query))
        stored = derive_target([], {}, {}, as_of=stamp)
        db.scalar.return_value = stored.model_dump(mode="json")
        self.assertEqual(await GoalResults.at_time(db, scope, basis, stamp), stored)
