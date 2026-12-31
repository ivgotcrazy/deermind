"""交接前核对基准与普通生成题的盲解、混合问原答引用及迟到结果。"""

from unittest import IsolatedAsyncioTestCase, TestCase
from unittest.mock import AsyncMock, MagicMock, patch
from uuid import uuid4

from deermind.abstractions.events import Ref
from deermind.abstractions.question import AnswerValue, ResponseItem
from deermind.product.materials.anchor_jobs import revise
from deermind.product.materials.anchors import blind_error
from deermind.product.public.anchors import Anchor, AnchorCommand, Card, Part, Solve
from deermind.spaces.domain.generated_tasks import (
    IndependentAnswer,
    IndependentSolutions,
    SolvedResponse,
    SolvedUnit,
)
from deermind.spaces.evaluation import interpretation
from deermind.spaces.interaction import student_turns, task_facts
from deermind.spaces.interaction.answer_feedback import AnswerContext
from deermind.spaces.interaction.grading import grade_saved
from deermind.spaces.interaction.public import AnswerInput
from pydantic import JsonValue
from test_evaluation_interpretation import assess, bundle, candidate
from test_whole_supply import exercise, option


def anchor_card(response: ResponseItem, key: AnswerValue) -> Card:
    return Card(
        title="计算",
        stem="4/5 ÷ 2",
        parts=[
            Part(
                prompt="选择正确答案。",
                answer="2/5",
                solution="4/5 ÷ 2 = 2/5",
                basis="根据等分计算。",
                responses=[response],
                answer_key={response.key: key},
            )
        ],
    )


class GradingHandoffTests(TestCase):
    def test_anchor_and_generated_use_same_blind_comparison(self) -> None:
        multiple = option().model_copy(update={"kind": "multiple"})
        boolean = ResponseItem(key="r", kind="boolean")
        cases: list[tuple[ResponseItem, AnswerValue, AnswerValue, bool]] = [
            (option(), "b", "a", False),
            (option(), "a", "a", True),
            (boolean, False, True, False),
            (boolean, False, False, True),
            (multiple, ["a", "b"], ["b", "a"], True),
            (multiple, ["a", "b"], ["b"], False),
            (multiple, ["a", "b"], ["a", "a"], False),
        ]
        for response, key, answer, expected in cases:
            with self.subTest(kind=response.kind, key=key, answer=answer):
                blind = Solve(answers=["2/5"], responses={"1": {"r": answer}}, issue="")
                issue = blind_error(anchor_card(response, key), blind)
                self.assertEqual(not issue, expected)
                if issue:
                    self.assertIn("第 1 问", issue)
                solved = SolvedResponse(response_key="r", value=answer)
                proof = IndependentAnswer(
                    question_number=1,
                    solvable=True,
                    units=[SolvedUnit(unit_key="1", responses=[solved])],
                    reasoning="分成两份。",
                )
                generated = exercise(response, key)
                self.assertEqual(
                    IndependentSolutions(results=[proof]).accepts(1, generated), expected
                )

    def test_revising_public_options_invalidates_old_blind_answer(self) -> None:
        original = anchor_card(option(), "a")
        blind = Solve(answers=["2/5"], responses={"1": {"r": "a"}}, issue="")
        accepted = Anchor(
            task="division",
            role="independent",
            fingerprint="f",
            card=original,
            blind=blind,
            status="accepted",
            approval="signed",
        )
        for changed in (option("ba", ("8/5", "2/5")), option("ab", ("4/5", "8/5"))):
            rows = [accepted]
            revise(
                rows,
                AnchorCommand(
                    request_id=uuid4(),
                    revision=1,
                    generation=1,
                    action="edit",
                    task="division",
                    role="independent",
                    card=anchor_card(changed, "a"),
                ),
                uuid4(),
            )
            self.assertIsNone(rows[0].blind)
            self.assertEqual(rows[0].status, "waiting")
            self.assertFalse(rows[0].approval)

    def test_mixed_choice_key_is_never_a_text_fragment(self) -> None:
        original = bundle()
        responses: list[JsonValue] = [
            {
                "key": "choice",
                "kind": "single",
                "options": [{"key": "A", "text": "8/5"}, {"key": "AA", "text": "2/5"}],
            },
            {"key": "why", "kind": "free"},
        ]
        conditions: dict[str, JsonValue] = {
            "answer_key": {"1": {"choice": "AA"}},
            "unit_bases": {"1": "正确选择并解释。", "2": "写出等分关系。"},
            "question_card": {
                "question_type": "solution",
                "stem": "4/5 ÷ 2",
                "questions": [
                    {"key": "1", "prompt": "选择并说明理由。", "responses": responses},
                    {
                        "key": "2",
                        "prompt": "把已知量{{how}}，每份是多少？",
                        "responses": [{"key": "how", "kind": "blank"}],
                    },
                ],
            },
        }
        raw = AnswerInput.model_validate(
            {
                "parts": [
                    {
                        "unit_key": "1",
                        "responses": [
                            {"key": "choice", "value": "AA"},
                            {"key": "why", "value": [{"type": "text", "value": "平均分成两份"}]},
                        ],
                    },
                    {
                        "unit_key": "2",
                        "responses": [{"key": "how", "value": "平均分成两份"}],
                    },
                ]
            }
        ).model_dump(mode="json")
        checked = grade_saved(conditions, raw)
        self.assertEqual((checked.results, checked.review_keys), ([], ["1", "2"]))
        materials = original.source.materials
        materials[0] = materials[0].model_copy(update={"content": {**raw, "program_results": []}})
        materials[1] = materials[1].model_copy(
            update={"content": {"method_conditions": conditions}}
        )

        def cite(key: str, quote: str, unit: str = "1") -> interpretation.EvidenceSpan:
            ref = interpretation.QuotedSource(
                material=1, unit_key=unit, response_key=key, quote=quote
            )
            choice = candidate(1).model_copy(update={"source_spans": [ref], "method_source": ref})
            return assess(original, choice)[0].source_spans[0]

        self.assertIsNone(cite("choice", "AA").objective_match)
        self.assertEqual(cite("why", "两份").unit_key, "1")
        self.assertEqual(cite("how", "两份", "2").unit_key, "2")
        with self.assertRaises(interpretation.InvalidCitation):
            cite("why", "两份", "2")
        with self.assertRaises(interpretation.InvalidCitation):
            cite("choice", "A")


class FeedbackHandoffTests(IsolatedAsyncioTestCase):
    async def test_replayed_result_writes_only_original_detection_feedback(self) -> None:
        service, run, work = MagicMock(), MagicMock(), MagicMock()
        service.engine.begin.return_value = AsyncMock()
        service.conversation.append = AsyncMock()
        work.execution_id = run.execution_id = uuid4()
        work.scope_id = uuid4()
        work.acceptance_key = str(uuid4())
        work.input_ref = Ref(owner="interaction", type="input", id=str(uuid4()))
        work.state = "running"
        auth = MagicMock()
        auth.initiator_ref.id = str(uuid4())
        original = AnswerContext(
            submission_id=uuid4(),
            task_use_ref=uuid4(),
            instance_ref=Ref(owner="domain", type="bank_item", id=str(uuid4()), version=1),
            answer={"parts": [{"unit_key": "1", "responses": [{"key": "r", "value": "b"}]}]},
            conditions={
                "question_card": exercise(option(), "a").card().model_dump(mode="json"),
                "answer_key": {"1": {"r": "a"}},
            },
            request_id=str(uuid4()),
            round_id=uuid4(),
        )
        with (
            patch.object(student_turns.detection_mistakes, "protect_feedback", return_value=None),
            patch(
                "deermind.spaces.interaction.detection_mistakes.submission_sequence",
                return_value=None,
            ),
            patch.object(student_turns.store, "lock_owned", return_value=work),
            patch.object(student_turns.store, "active", return_value=work),
            patch.object(student_turns.store, "authorization", return_value=auth),
            patch.object(student_turns, "read_answer_context", return_value=original) as read,
            patch.object(student_turns.commands, "complete") as complete,
            patch.object(student_turns, "complete_turn") as reply,
            patch.object(student_turns.history, "current") as current,
        ):
            await student_turns.StudentTurns.finish_feedback(service, run, None, None)
            work.state = "completed"
            await student_turns.StudentTurns.finish_feedback(service, run, None, None)
            read.assert_awaited_once()
            assert read.await_args is not None
            self.assertEqual(str(read.await_args.args[-1]), work.input_ref.id)
            complete.assert_awaited_once()
            current.assert_not_awaited()
            reply.assert_not_awaited()
        service.conversation.append.assert_awaited_once()
        assert service.conversation.append.await_args is not None
        events = service.conversation.append.await_args.args[-1]
        self.assertEqual([event.event_type for event in events], [task_facts.FEEDBACK])
        payload = task_facts.AnswerFeedbackPrepared.model_validate(events[0].payload)
        self.assertEqual(payload.submission_ref.id, str(original.submission_id))
        self.assertEqual(payload.source_input_ref, work.input_ref)
        task_facts.validate(events[0], payload)
