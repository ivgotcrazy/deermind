"""检测题单的缺口按实际请求的任务及方面命名。"""

import unittest
from uuid import uuid4

from deermind.spaces.domain.public import TaskRef
from deermind.spaces.interaction.detection_plans import PlanRequirement


class DetectionGapTests(unittest.TestCase):
    def test_gap_names_only_the_known_task_and_aspect(self) -> None:
        req = PlanRequirement(
            key="rate",
            task_ref=TaskRef(kind="task", object_id=uuid4(), version=1),
            task_title="由部分量求整体",
            methods=[],
            sources=[],
            assessment_constraints=None,
            aspects=["understanding"],
        )
        self.assertEqual(req.gap("暂无合格题。", show_task=False), "理解 · 缺题。暂无合格题。")
        transfer = req.model_copy(update={"aspects": ["transfer"]})
        self.assertEqual(
            transfer.gap("暂无合格题。", show_task=True),
            "由部分量求整体 · 迁移 · 缺题。暂无合格题。",
        )
        old = PlanRequirement.model_validate(
            req.model_dump(exclude={"task_title"}) | {"aspects": []}
        )
        self.assertEqual(old.gap("暂无合格题。", show_task=True), "缺题。暂无合格题。")
