"""首页寄语只引用本次选中的事实。"""

from unittest import TestCase

from deermind.bootstrap.prompts import configure_prompts
from deermind.bootstrap.student_operation import GREETING
from deermind.spaces.interaction.greetings import FACTS, supported


class GreetingTests(TestCase):
    def test_fact_boundary(self) -> None:
        for kind, words in FACTS.items():
            self.assertTrue(supported(kind, words[0] + "！"))
            self.assertFalse(supported(kind, words[0] + "！继续保持满分！"))
            self.assertFalse(supported(kind, ""))
        self.assertFalse(supported("day", FACTS["ability"][0]))

    def test_prompt_binding(self) -> None:
        prompt = configure_prompts().read(GREETING.prompt_ref, ["instructions"])
        self.assertIn("wording", prompt)
