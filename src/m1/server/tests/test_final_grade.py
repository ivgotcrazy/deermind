"""混合题的判题与评价使用相同的逐项结果。"""

from unittest import TestCase

from deermind.spaces.interaction.grading import grade_items
from deermind.spaces.interaction.public import AnswerPart
from deermind.spaces.interaction.reply_candidate import ResponseFeedback
from pydantic import JsonValue
from test_answer_parts import card, part


class FinalGradeTests(TestCase):
    def test_mixed(self) -> None:
        basis: dict[str, JsonValue] = {
            "answer_key": {"q1": {"r1": False}},
            "unit_bases": {"q1": "理由"},
        }
        ok = ResponseFeedback(unit_key="q1", response_key="r2", result="correct", reason="理由正确")
        cases: list[tuple[bool | None, str | None, str, list[str]]] = [
            (True, "说明", "not_met", ["r1"]),
            (False, "说明", "met", []),
            (False, None, "not_met", []),
            (None, None, "unknown", []),
            (True, "不会", "not_met", ["r1"]),
            (False, "不会", "not_met", []),
        ]
        for choice, reason, judgement, wrong in cases:
            answer = AnswerPart.model_validate(
                part("q1", choice, [{"type": "text", "value": reason}] if reason else None)
            )
            question = card(["boolean", "free"])
            initial = grade_items(question, basis, [answer])
            result = grade_items(question, basis, [answer], [ok] if initial.review_keys else [])
            self.assertEqual(result.judgement, judgement)
            self.assertEqual(result.results[0].incorrect_keys, wrong)
            if initial.review_keys:
                for invalid in (
                    list[ResponseFeedback](),
                    [ok, ok],
                    [ok.model_copy(update={"response_key": "r1"})],
                ):
                    with self.assertRaises(ValueError):
                        grade_items(question, basis, [answer], invalid)

    def test_rice(self) -> None:
        question = card(["blank"])
        basis: dict[str, JsonValue] = {"unit_bases": {"q1": "32 千克"}}
        for value, status, expected in [
            ("4.5", "wrong", "not_met"),
            ("32", "correct", "met"),
            ("0", "wrong", "not_met"),
        ]:
            answer = AnswerPart.model_validate(part("q1", value))
            result = grade_items(
                question,
                basis,
                [answer],
                [
                    ResponseFeedback.model_validate(
                        dict(unit_key="q1", response_key="r1", result=status, reason="核对")
                    )
                ],
            )
            self.assertEqual(result.judgement, expected)

    def test_written_but_missing_reason(self) -> None:
        result = grade_items(
            card(["free"]),
            {"unit_bases": {"q1": "算式和答语"}},
            [AnswerPart.model_validate(part("q1", [{"type": "text", "value": "32千克"}]))],
            [
                ResponseFeedback(
                    unit_key="q1", response_key="r1", result="omitted", reason="缺少算式"
                )
            ],
        )
        self.assertEqual(result.judgement, "not_met")
        self.assertEqual(result.results[0].missing_keys, [])
        self.assertEqual(result.results[0].incorrect_keys, [])

    def test_evidence_from_one_locked_aspect(self) -> None:
        from unittest.mock import patch
        from uuid import uuid4

        from deermind.spaces.evaluation import interpretation as rules
        from test_evaluation_interpretation import bundle

        fixed = bundle()
        material = fixed.source.materials[0].content
        assert isinstance(material, dict)
        material["parts"] = [{"unit_key": "q1", "responses": [{"key": "r1", "value": False}]}]
        for aspect in ("independent", "understanding", "transfer"):
            choice = rules.Choice(fixed.claims[0].claim_ref, None, aspect, (), {}, True)
            with patch.object(rules, "choices", return_value=[choice]):
                for result, help_status, expected in [
                    ("not_met", "none", "negative"),
                    ("met", "none", "positive"),
                    ("met", "declared", "positive"),
                    ("unknown", "none", None),
                    ("met", "unknown", "positive"),
                ]:
                    grade: dict[str, JsonValue] = {
                        "state": "ready",
                        "feedback_id": str(uuid4()),
                        "judgement": result,
                        "help_status": help_status,
                    }
                    (evidence,) = rules.program_evidence(fixed, grade)
                    self.assertEqual((evidence.aspect_code, evidence.verdict), (aspect, expected))
                    self.assertEqual(evidence.source_spans[0].quote, "错误")
                self.assertEqual(rules.program_evidence(fixed, {"state": "failed"}), [])
        material["parts"] = []
        self.assertEqual(rules.program_evidence(fixed, {"state": "ready"}), [])

    def test_program_summary_rejects_missing_or_duplicate_questions(self) -> None:
        from uuid import uuid4

        from deermind.spaces.evaluation.interpretation_facts import ProgramGrade

        grade: dict[str, JsonValue] = {
            "feedback_id": str(uuid4()),
            "event_id": str(uuid4()),
            "units": [{"unit_key": "q1", "status": "correct"}],
        }
        submission = uuid4()
        summary = ProgramGrade.from_grade(submission, grade)
        self.assertEqual(summary.submission_id, submission)
        self.assertEqual(summary.feedback_event_ref.id, grade["event_id"])
        self.assertEqual(summary.units[0].status, "correct")
        with self.assertRaises(ValueError):
            ProgramGrade.from_grade(submission, {**grade, "units": []})
        with self.assertRaises(ValueError):
            ProgramGrade.from_grade(submission, {**grade, "event_id": None})
        with self.assertRaises(ValueError):
            sample: JsonValue = {"unit_key": "q1", "status": "correct"}
            grade["units"] = [sample, sample]
            ProgramGrade.from_grade(submission, grade)
