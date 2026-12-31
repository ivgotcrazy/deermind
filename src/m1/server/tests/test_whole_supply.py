"""验证公开题面、盲解键、检测备选与练习清单四条边界。"""

from collections import Counter
from unittest import IsolatedAsyncioTestCase, TestCase
from unittest.mock import AsyncMock, patch
from uuid import UUID

from deermind.abstractions.events import Ref
from deermind.abstractions.question import AnswerValue, ResponseItem, ResponseOption
from deermind.abstractions.task_supply import SuppliedTask
from deermind.spaces.domain.course_supply import question_snapshot, seen_questions
from deermind.spaces.domain.generated_tasks import (
    GeneratedQuestion,
    GeneratedUnit,
    IndependentAnswer,
    IndependentSolutions,
    SolvedResponse,
    SolvedUnit,
)
from deermind.spaces.domain.public import PresentedQuestion, QuestionCard, TaskRef
from deermind.spaces.domain.question_matching.public import (
    answers_match,
    card_fingerprint,
    duplicate_keys,
)
from deermind.spaces.interaction.detection_plans import PlanRequirement
from deermind.spaces.interaction.detection_preparation import choose_candidate, visible_question_key
from deermind.spaces.interaction.practice_requests import (
    PracticeRequest,
    explicit_requests,
    remaining,
)

TASK = TaskRef(kind="task", object_id=UUID(int=1), version=1)


def exercise(
    item: ResponseItem, correct: AnswerValue, prompt: str = "选出正确的商。"
) -> GeneratedQuestion:
    return GeneratedQuestion(
        title="除法",
        stem="4/5 ÷ 2",
        units=[
            GeneratedUnit(
                prompt=prompt,
                responses=[item],
                answer_key={item.key: correct},
                answer="2/5",
                answer_basis="把四个五分之一平分。",
                solution="4/5 ÷ 2 = 2/5",
            )
        ],
    )


def option(keys: str = "ab", values: tuple[str, ...] = ("2/5", "8/5")) -> ResponseItem:
    return ResponseItem(
        key="r",
        kind="single",
        options=[ResponseOption(key=k, text=v) for k, v in zip(keys, values, strict=True)],
    )


def candidate(card: QuestionCard, n: int) -> tuple[PresentedQuestion, SuppliedTask, UUID]:
    instance = question_snapshot(TASK, "除法", card.stem, "正确计算。").model_copy(
        update={"card": card}
    )
    fixed = Ref(owner="domain", type="bank_item", id=str(UUID(int=n)), version=1)
    return (
        instance,
        SuppliedTask(
            task_instance_ref=fixed,
            content_ref=fixed,
            reference_solution_refs=[],
            matched_method_refs=[],
            use_check_ref=fixed,
            source="existing",
        ),
        UUID(int=n),
    )


class ExposureTests(IsolatedAsyncioTestCase):
    async def test_unavailable_snapshot_blocks_assessment(self) -> None:
        exposed = [Ref(owner="domain", type="bank_item", id=str(UUID(int=1)), version=1)]
        with patch("deermind.spaces.domain.course_supply.read_snapshot", return_value=None):
            self.assertIsNone(await seen_questions(AsyncMock(), exposed, require_complete=True))
            self.assertEqual(await seen_questions(AsyncMock(), exposed), [])


class WholeSupplyTests(TestCase):
    def test_blind_solution_rejects_wrong_duplicate_and_missing_values(self) -> None:
        q = exercise(option(), "a")
        for values, ok in ((["a"], True), (["b"], False), ([], False), (["a", "a"], False)):
            proof = IndependentAnswer(
                question_number=1,
                solvable=True,
                reasoning="等分为两份",
                units=[
                    SolvedUnit(
                        unit_key="1",
                        responses=[
                            SolvedResponse(response_key="r", value=value) for value in values
                        ],
                    )
                ],
            )
            self.assertEqual(IndependentSolutions(results=[proof]).accepts(1, q), ok)
        judge = exercise(ResponseItem(key="j", kind="boolean"), False, "商是 8/5 吗？")
        for value, ok in ((False, True), (True, False), ("false", False)):
            self.assertEqual(
                answers_match(judge.card(), {"1": {"j": False}}, {"1": {"j": value}}), ok
            )
        multi = exercise(option().model_copy(update={"kind": "multiple"}), ["a", "b"])
        for selected, ok in ((["b", "a"], True), (["a"], False), (["a", "b", "a"], False)):
            self.assertEqual(
                answers_match(multi.card(), {"1": {"r": ["a", "b"]}}, {"1": {"r": selected}}), ok
            )

    def test_two_blanks_have_one_solution_per_question_with_distinct_slots(self) -> None:
        q = GeneratedQuestion(
            title="补全算式和规律",
            stem="",
            units=[
                GeneratedUnit(
                    prompt="5/6÷4 = 5/6×{{a}}。除以 4 等于乘 4 的{{b}}。",
                    answer="a：1/4；b：倒数",
                    answer_basis="两个空均须正确",
                    solution="4 的倒数是 1/4",
                    responses=[ResponseItem(key=k, kind="blank") for k in ("a", "b")],
                    answer_key={},
                    draw=False,
                )
            ],
            method_number=None,
        )
        pair = [
            SolvedResponse(response_key="a", value="1/4"),
            SolvedResponse(response_key="b", value="倒数"),
        ]
        for entries, expected in ((pair, True), (pair[:1], False), (pair[::-1], True)):
            blind = IndependentAnswer(
                question_number=1,
                solvable=True,
                reasoning="乘除数的倒数",
                units=[SolvedUnit(unit_key="1", responses=entries)],
            )
            self.assertEqual(IndependentSolutions(results=[blind]).accepts(1, q), expected)

    def test_public_identity_preserves_math_and_filters_option_permutations(self) -> None:
        base = exercise(option(), "a").card()
        moved = exercise(option("cd", ("8/5", "2/5")), "d").card()
        renamed = exercise(option("xy"), "x").card()
        different = exercise(option("xy", ("2/5", "4/5")), "x").card()
        self.assertEqual(card_fingerprint(base), card_fingerprint(renamed))
        self.assertNotEqual(card_fingerprint(base), card_fingerprint(moved))
        self.assertTrue(duplicate_keys(base) & duplicate_keys(moved))
        self.assertFalse(duplicate_keys(base) & duplicate_keys(different))
        self.assertFalse(
            duplicate_keys(base) & duplicate_keys(base.model_copy(update={"stem": "4/5 × 2"}))
        )

    def test_select_after_exclusion_before_preference_and_replay(self) -> None:
        a = candidate(exercise(option(), "a").card(), 1)
        b = candidate(
            exercise(ResponseItem(key="j", kind="boolean"), False, "商是 8/5 吗？").card(), 2
        )
        req = PlanRequirement(
            key="k", task_ref=TASK, methods=[], sources=[], assessment_constraints=None, aspects=[]
        )
        chosen = choose_candidate([a, b], req, set(), set(), Counter({"choice": 1}))
        self.assertEqual(chosen, b[:2])
        preferred = req.model_copy(update={"question_type": "choice"})
        self.assertEqual(
            choose_candidate([a, b], preferred, set(), set(), Counter({"choice": 1})), a[:2]
        )
        used = {visible_question_key(a[0])}
        for _ in range(2):
            self.assertEqual(choose_candidate([a, b], preferred, set(), used, Counter()), b[:2])
        self.assertIsNone(
            choose_candidate([a, b], req, {b[1].task_instance_ref.id}, used, Counter())
        )

    def test_explicit_practice_names_do_not_get_lost_in_free_text(self) -> None:
        self.assertEqual(
            explicit_requests("请直接给我一道分数除法的填空题，同一个小问填两个空"),
            [PracticeRequest(question_type="fill")],
        )
        self.assertEqual(
            explicit_requests("先两道填空，再三道判断"),
            [
                PracticeRequest(question_type="fill", count=2),
                PracticeRequest(question_type="judge", count=3),
            ],
        )
        for text in ["请判断商的大小", "不要出填空题", "再来一道", "先判断，后列式"]:
            self.assertEqual(explicit_requests(text), [])

    def test_remaining_is_based_only_on_distinct_presentations(self) -> None:
        requests = [
            PracticeRequest(question_type="fill", count=2),
            PracticeRequest(question_type="judge", count=3),
        ]
        self.assertEqual(remaining(requests, {}), (0, requests[0]))
        self.assertEqual(remaining(requests, {"0": 1}), (0, PracticeRequest(question_type="fill")))
        self.assertEqual(remaining(requests, {"0": 2}), (1, requests[1]))
        self.assertIsNone(remaining(requests, {"0": 2, "1": 3}))
        self.assertIsNone(remaining([], {}))
