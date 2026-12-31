"""题型交接样例仅检查逐问判据和公开题面，不模拟已发生错题入本。"""

from unittest import TestCase

from deermind.spaces.interaction.grading import grade
from deermind.spaces.interaction.public import AnswerPart
from deermind.spaces.interaction.reply_candidate import UnitFeedback
from pydantic import JsonValue
from test_answer_parts import card, part


class QuestionHandoffTests(TestCase):
    def test_empty_or_ambiguous_responses_cannot_become_mistakes(self) -> None:
        frozen = card(["boolean"], ["free"], ["boolean"])
        basis: dict[str, JsonValue] = {
            "answer_key": {"q1": {"r1": False}, "q2": {}, "q3": {"r1": True}},
            "unit_bases": {"q2": "说明理由"},
        }
        uncertain = UnitFeedback.model_validate(
            {"unit_key": "q2", "status": "unknown", "incorrect_keys": [], "reason": "无法辨认"}
        )
        for choice, expected in ((False, "correct"), (True, "incorrect")):
            with self.subTest(choice=choice):
                parts = [
                    AnswerPart.model_validate(part("q1", choice)),
                    AnswerPart.model_validate(part("q2", "？")),
                    AnswerPart.model_validate(part("q3", None)),
                ]
                first = grade(frozen, basis, parts)
                self.assertEqual(first.review_keys, ["q2"])
                complete = grade(frozen, basis, parts, [uncertain])
                self.assertEqual(
                    [r.status for r in complete.results], [expected, "unknown", "unanswered"]
                )
                self.assertEqual(
                    [r.incorrect_keys for r in complete.results], [["r1"] if choice else [], [], []]
                )
                self.assertEqual(complete, grade(frozen, basis, parts, [uncertain]))
                self.assertEqual(first.results, [complete.results[0], complete.results[2]])
        self.assertEqual([q.key for q in frozen.questions], ["q1", "q2", "q3"])
        self.assertNotIn("answer_key", frozen.model_dump_json())
        self.assertNotIn("unit_bases", frozen.model_dump_json())
