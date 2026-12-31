"""检测范围严格限定在采用版的章节、目标任务与启用方面。"""

from types import SimpleNamespace
from typing import cast
from unittest import TestCase
from uuid import uuid4

from deermind.product.public.courses import CourseSnapshot
from deermind.spaces.interaction.detection_plans import (
    DetectionScope,
    PlanRequirement,
    PlanRequirements,
    allocate,
    scoped_requirements,
)
from pydantic import ValidationError


class ScopeTests(TestCase):
    def test_filter_never_expands_unmatched_request(self) -> None:
        a, b = uuid4(), uuid4()
        keys = [f"{a}:independent", f"{a}:transfer", f"{b}:independent"]
        chapters = [[a, b], [b]]
        self.assertEqual(DetectionScope(chapters=[2]).select([a, b], chapters, keys), keys[2:])
        self.assertEqual(
            DetectionScope(tasks=[1], aspects=["transfer"]).select([a, b], chapters, keys),
            keys[1:2],
        )
        self.assertEqual(DetectionScope(whole=True).select([a, b], chapters, keys), keys)
        for scope in (
            DetectionScope(),
            DetectionScope(tasks=[0]),
            DetectionScope(tasks=[1, 3]),
            DetectionScope(chapters=[2], tasks=[1]),
            DetectionScope(tasks=[2], aspects=["transfer"]),
        ):
            self.assertEqual(scope.select([a, b], chapters, keys), [])

    def test_limit_after_matching_and_deduplication(self) -> None:
        a, b, c, d = (uuid4() for _ in range(4))
        course = cast(
            CourseSnapshot,
            SimpleNamespace(items=[SimpleNamespace(item_id=i) for i in (a, b, c, d)], chapters=[]),
        )

        def requirement(goal: object) -> PlanRequirement:
            return cast(
                PlanRequirement,
                SimpleNamespace(
                    key=f"{goal}:independent",
                    task_ref=SimpleNamespace(object_id=goal, version=1),
                    claim_aspects=[],
                    aspects=["independent"],
                ),
            )

        items = [requirement(goal) for goal in (a, b, b, c, d)]
        required = PlanRequirements(items, [])
        scope = DetectionScope(tasks=[2, 3, 4], question_limit=2)
        self.assertEqual(
            scoped_requirements(course, required, scope).items, [items[1], items[3], items[4]]
        )
        active = {(goal, 1, "independent") for goal in (b, c, d)}
        chosen = allocate(required, str(a), 2, None, active, set()).items
        self.assertEqual(len(chosen), 2)
        self.assertNotIn(items[0], chosen)
        self.assertEqual(
            chosen,
            allocate(PlanRequirements(items[::-1], []), str(a), 2, None, active, set()).items,
        )
        with self.assertRaises(ValidationError):
            DetectionScope(whole=True, question_limit=0)


class RotationTests(TestCase):
    def test_fixed_selection_with_paused_roles_and_explicit_requests(self) -> None:
        from deermind.spaces.domain.runtime_anchors import transfer_role

        trigger = uuid4()
        available = {"A", "C"}
        initial = transfer_role(available, trigger, None, None)
        self.assertIn(initial, available)
        self.assertEqual(initial, transfer_role(available, trigger, None, None))
        self.assertEqual("C", transfer_role(available, trigger, "A", None))
        self.assertEqual("C", transfer_role(available, trigger, "B", None))
        self.assertEqual("A", transfer_role(available, trigger, "C", None))
        self.assertEqual("A", transfer_role(available, trigger, "A", "A"))
        self.assertIsNone(transfer_role(available, trigger, None, "B"))
        self.assertIsNone(transfer_role(set(), trigger, None, None))
