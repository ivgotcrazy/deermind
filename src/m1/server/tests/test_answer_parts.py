"""整题作答的定位、容量、确认、判题及迟到反馈隔离。"""

from hashlib import sha256
from types import SimpleNamespace
from unittest import IsolatedAsyncioTestCase, TestCase
from unittest.mock import AsyncMock, MagicMock, patch
from uuid import uuid4

from deermind.abstractions.encoding import canonical_json
from deermind.abstractions.events import Ref
from deermind.spaces.domain.public import QuestionCard
from deermind.spaces.interaction import student_turns
from deermind.spaces.interaction.grading import grade, grade_saved
from deermind.spaces.interaction.public import AnswerInput, AnswerPart
from deermind.spaces.interaction.reply_candidate import UnitFeedback
from pydantic import JsonValue


def part(key: str, *values: object, **extra: object) -> dict[str, object]:
    return {
        "unit_key": key,
        "responses": [{"key": f"r{i}", "value": v} for i, v in enumerate(values, 1)],
        **extra,
    }


def card(*kinds: list[str]) -> QuestionCard:
    controls = {k for row in kinds for k in row}
    kind = "solution"
    if controls == {"boolean"}:
        kind = "judge"
    elif controls == {"blank"}:
        kind = "fill"
    elif controls <= {"multiple", "single"}:
        kind = "choice"
    choices = [{"key": c, "text": c} for c in "ABC"]
    return QuestionCard.model_validate(
        {
            "stem": "公共题干",
            "question_type": kind,
            "questions": [
                {
                    "key": f"q{n}",
                    "prompt": "作答"
                    + "".join("{{r" + str(i) + "}}" for i, k in enumerate(row, 1) if k == "blank"),
                    "draw": "free" in row,
                    "responses": [
                        {
                            "key": f"r{i}",
                            "kind": k,
                            "options": choices if k in ("single", "multiple") else [],
                        }
                        for i, k in enumerate(row, 1)
                    ],
                }
                for n, row in enumerate(kinds, 1)
            ],
        }
    )


class AnswerPartsTests(TestCase):
    def setUp(self) -> None:
        self.use = Ref(owner="interaction", type="task_use", id="abc")
        self.card = card(["single", "multiple"], ["boolean", "blank", "free"])
        self.ink = {"type": "ink", "picture_index": 0, "strokes": [[[10, 0], [15, 999]]]}
        self.first = part("q1", "B", ["B", "A"])
        self.second = part("q2", False, "0", [self.ink, {"type": "formula", "value": "3/4"}])
        self.data = [self.first, self.second]

    def read(self, parts: object, **extra: object) -> AnswerInput:
        answer = AnswerInput.model_validate({"parts": parts, **extra})
        answer.check_card(self.use, self.card)
        return answer

    def test_identity_and_order(self) -> None:
        ok = self.read(self.data)
        self.assertIs(ok.parts[1].responses[0].value, False)
        self.assertEqual(ok.parts[1].responses[1].value, "0")
        self.assertIn("3/4", ok.text)
        for parts in ([], self.data[:1], self.data[::-1], self.data[:1] * 2):
            with self.assertRaises(ValueError):
                self.read(parts)
        for row in (
            part("q1", "D", ["A"]),
            part("q1", "A", ["A", "A"]),
            part("q1", "A", ["D"]),
            part("q1", "A", "B"),
            part("q1", True, ["A"]),
            part("q1", "B"),
            part("q1", "B", ["A"], answer_key={"r2": ["A"]}),
            {"unit_key": "q1", "responses": [{"key": k, "value": "B"} for k in ("r1", "r1")]},
            {"unit_key": "q1", "responses": [{"key": k, "value": "B"} for k in ("r2", "r1")]},
        ):
            with self.subTest(row=row), self.assertRaises(ValueError):
                self.read([row, self.second])
        for bad in (
            part("q2", "false", "0", [self.ink]),
            part("q2", 0, "0", [self.ink]),
            part("q2", True, 0, [self.ink]),
            part("q2", True, "0", "文字"),
        ):
            with self.assertRaises(ValueError):
                self.read([self.first, bad])

    def test_ink_and_character_limit(self) -> None:
        for bad in (
            {"strokes": list[object]()},
            {"strokes": [[[3, 1], [3, 1]]]},
            {"strokes": [[[1, 1], [2, 1000]]]},
            {"picture_index": 3},
        ):
            with self.assertRaises(ValueError):
                self.read([self.first, part("q2", False, "0", [{**self.ink, **bad}])])
        size = 4096 - len("10,0 15,999")
        self.read([self.first, part("q2", False, "字" * size, [self.ink])])
        with self.assertRaisesRegex(ValueError, "4096"):
            self.read([self.first, part("q2", False, "字" * (size + 1), [self.ink])])

    def test_confirmed_snapshot_and_image_scopes(self) -> None:
        image = str(uuid4())
        with self.assertRaisesRegex(ValueError, "照片"):
            self.read([part("q1", None, [], image_ids=[image]), self.second])
        first = part("q1", "B", [])
        second = part("q2", False, "   ", None, image_ids=[image], image_targets={image: ["r3"]})
        blanks = [
            {"unit_key": "q1", "response_key": "r2"},
            {"unit_key": "q2", "response_key": "r2"},
        ]
        raw = {"parts": [first, second], "confirmed_blanks": blanks}
        answer = AnswerInput.model_validate(raw)
        normalized = answer.model_dump(mode="json", exclude={"confirmed_digest"})
        self.assertIsNone(answer.parts[0].responses[1].value)
        self.assertIsNone(answer.parts[1].responses[1].value)
        self.assertEqual([str(photo) for photo in answer.photos], [image])
        payload = {
            "task_use_ref": self.use.model_dump(mode="json", exclude_none=True),
            **normalized,
        }
        digest = sha256(canonical_json(payload).encode()).hexdigest()
        good = self.read(**raw, confirmed_digest=digest)
        self.assertEqual(good, self.read(**normalized, confirmed_digest=digest))
        with self.assertRaises(ValueError):
            self.read(**raw)
        with self.assertRaises(ValueError):
            self.read(
                [first, part("q2", False, "", None)],
                confirmed_blanks=blanks,
                confirmed_digest=digest,
            )
        for change in (
            {image: list[str]()},
            {image: ["r3", "r3"]},
            {image: ["other"]},
            {str(uuid4()): ["r3"]},
            {image: ["r1", "r3"]},
        ):
            with self.subTest(change=change), self.assertRaises(ValueError):
                self.read(
                    [first, {**second, "image_targets": change}],
                    confirmed_blanks=blanks,
                    confirmed_digest=digest,
                )
        with self.assertRaisesRegex(ValueError, "至少"):
            self.read([part("q1", None, []), part("q2", None, "", None)])

    def test_default_fields_count_toward_byte_limit(self) -> None:
        key = "q" * 36
        rows: list[dict[str, object]] = [
            {"unit_key": f"{i:036d}", "responses": [{"key": key, "value": False}]}
            for i in range(100)
        ]
        answer = AnswerInput.model_validate({"parts": rows})
        self.assertEqual(len(answer.model_dump_json().encode()), 16157)
        for row in rows[1:]:
            row["responses"] = [{"key": key, "value": None}]
        with self.assertRaisesRegex(ValueError, "24000"):
            AnswerInput.model_validate(
                {
                    "parts": rows,
                    "confirmed_digest": "b" * 64,
                    "confirmed_blanks": [
                        {"unit_key": row["unit_key"], "response_key": key} for row in rows[1:]
                    ],
                }
            )


class GradingTests(TestCase):
    def test_objective_checks_use_set_and_boolean_without_model(self) -> None:
        frozen = card(["single", "multiple"], ["boolean"])
        basis: dict[str, JsonValue] = {
            "answer_key": {"q1": {"r1": "B", "r2": ["A", "B"]}, "q2": {"r1": False}}
        }
        for selected, status, missing in (
            (["B", "A"], "correct", []),
            (["A"], "incorrect", []),
            (None, "correct", ["r2"]),
        ):
            parts = [
                AnswerPart.model_validate(part("q1", "B", selected)),
                AnswerPart.model_validate(part("q2", False)),
            ]
            result = grade(frozen, basis, parts)
            self.assertEqual(result.review_keys, [])
            self.assertEqual([r.status for r in result.results], [status, "correct"])
            self.assertEqual(result.results[0].missing_keys, missing)
        mixed = [
            AnswerPart.model_validate(part("q1", "C", None)),
            AnswerPart.model_validate(part("q2", None)),
        ]
        shown = grade(frozen, basis, mixed)
        self.assertEqual(shown.results[0].incorrect_keys, ["r1"])
        self.assertEqual(shown.results[0].missing_keys, ["r2"])
        self.assertEqual(shown.results[1].status, "unanswered")
        self.assertEqual(grade(frozen, {}, mixed).results[0].status, "unknown")

    def test_semantic_results_are_isolated_by_question(self) -> None:
        frozen = card(["single"], ["boolean", "free"], ["blank"])
        basis: dict[str, JsonValue] = {
            "question_card": frozen.model_dump(mode="json"),
            "answer_key": {"q1": {"r1": "B"}, "q2": {"r1": False}},
            "unit_bases": {"q2": "说明理由", "q3": "写数值"},
        }
        answer = AnswerInput.model_validate(
            {
                "parts": [
                    part("q1", "B"),
                    part("q2", True, None),
                    part("q3", "0"),
                ]
            }
        ).model_dump(mode="json")
        partial = grade_saved(basis, answer)
        self.assertEqual(partial.review_keys, ["q2", "q3"])
        self.assertEqual([x.status for x in partial.results], ["correct"])
        correct = UnitFeedback(unit_key="q3", status="correct", incorrect_keys=[], reason="对。")
        bad = UnitFeedback(unit_key="q2", status="incorrect", incorrect_keys=["r2"], reason="错。")
        attack = bad.model_copy(update={"unit_key": "q1", "incorrect_keys": ["r1"]})
        reply = grade_saved(basis, answer, [attack, bad, correct])
        self.assertEqual([x.status for x in reply.results], ["correct", "unknown", "correct"])
        wrong = bad.model_copy(update={"incorrect_keys": ["r1"]})
        reply = grade_saved(basis, answer, [wrong])
        self.assertEqual([x.status for x in reply.results], ["correct", "incorrect", "unknown"])
        self.assertEqual(reply.results[1].missing_keys, ["r2"])
        self.assertEqual(grade_saved(basis, answer, [wrong, wrong]).results[1].status, "unknown")


class FeedbackTests(IsolatedAsyncioTestCase):
    async def test_late_detection_feedback_only_finishes_its_own_execution(self) -> None:
        service = MagicMock()
        service.engine.begin.return_value = AsyncMock()
        run = MagicMock()
        work = MagicMock()
        work.input_ref.id = str(uuid4())
        ref = Ref(owner="interaction", type="answer_feedback", id=str(uuid4()))
        submission = SimpleNamespace(round_id=uuid4())
        with (
            patch.object(student_turns.detection_mistakes, "protect_feedback", return_value=None),
            patch.object(student_turns.store, "lock_owned", return_value=work) as lock,
            patch.object(student_turns.store, "active", return_value=work),
            patch.object(student_turns, "read_answer_context", return_value=submission),
            patch.object(
                student_turns, "save_answer_feedback", return_value=(ref, "已判题")
            ) as save,
            patch.object(student_turns.commands, "complete") as close,
            patch.object(student_turns, "complete_turn") as reply,
            patch.object(student_turns.history, "current") as current,
        ):
            await student_turns.StudentTurns.finish_feedback(service, run, None, None)
            lock.return_value.state = "completed"
            await student_turns.StudentTurns.finish_feedback(service, run, None, None)
            save.assert_awaited_once()
            close.assert_awaited_once()
            assert close.await_args is not None
            self.assertEqual(close.await_args.args[-1], ref)
            current.assert_not_awaited()
            reply.assert_not_awaited()
