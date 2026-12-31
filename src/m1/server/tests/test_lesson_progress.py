"""教学目的和步骤随活动修订保存，切换时原计划不串用。"""

from unittest import TestCase

from deermind.spaces.interaction.public import LessonProgress
from pydantic import ValidationError


class LessonProgressTests(TestCase):
    def test_current_step_belongs_to_this_plan(self) -> None:
        step = {"key": "why", "text": "用乘除互逆说明乘倒数的原因"}
        for plan, current in [([], "why"), ([step], "unknown"), ([step, step], "why")]:
            with self.assertRaises(ValidationError):
                LessonProgress.model_validate(
                    {"purpose": "解释计算法则", "plan": plan, "current_step": current}
                )
        value = LessonProgress.model_validate(
            {"purpose": "解释计算法则", "plan": [step], "current_step": "why"}
        )
        self.assertEqual(value.plan[0].text, step["text"])
        self.assertIsNone(LessonProgress(purpose="回答一个问题").current_step)
