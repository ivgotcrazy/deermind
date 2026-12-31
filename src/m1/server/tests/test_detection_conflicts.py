"""按真实的课程供题、重做和组卷边界核对公开题卡，数据库查询用隔离替身。"""

from collections import Counter
from datetime import UTC, datetime
from types import SimpleNamespace
from unittest import IsolatedAsyncioTestCase, TestCase
from unittest.mock import AsyncMock, patch
from uuid import UUID

from deermind.abstractions.events import Ref
from deermind.abstractions.question import ResponseItem, ResponseOption
from deermind.abstractions.task_supply import SuppliedTask, TaskSupplyRequested
from deermind.spaces.domain.course_supply import question_snapshot, repeat_question
from deermind.spaces.domain.item_bank.public import BankItemContent, BankUnit, ManualOrigin
from deermind.spaces.domain.public import PresentedQuestion, TaskRef
from deermind.spaces.domain.question_matching.public import (
    card_fingerprint,
    card_terms,
    duplicate_keys,
    similarity,
)
from deermind.spaces.domain.runtime_anchors import approved_anchors
from deermind.spaces.interaction.detection_plans import PlanItem, PlanRequirement
from deermind.spaces.interaction.detection_preparation import (
    choose_candidate,
    prefer_related,
    visible_question_key,
)
from pydantic import ValidationError

TASK = TaskRef(kind="task", object_id=UUID(int=1), version=1)
COURSE = UUID(int=2)
TRIGGER = UUID(int=3)
SOURCE = Ref(owner="interaction", type="input", id=str(TRIGGER))
ASPECT = Ref(owner="evaluation", type="claim", id=str(UUID(int=4)), path="independent")
REQUIREMENT = PlanRequirement(
    key="first",
    task_ref=TASK,
    course_id=COURSE,
    methods=[],
    sources=[],
    assessment_constraints=None,
    aspects=["independent"],
    claim_aspects=[ASPECT],
)


def problem(stem: str, prompt: str = "求结果。", options: tuple[str, ...] = ()) -> BankItemContent:
    """构造已固定题面的课程题库条目，省去无关的私有解答。"""
    response = ResponseItem(key="r", kind="free")
    if options:
        response = ResponseItem(
            key="r",
            kind="single",
            options=[ResponseOption(key=str(i), text=v) for i, v in enumerate(options)],
        )
    return BankItemContent(
        structured=True,
        title="计算",
        statement=stem,
        units=[BankUnit(prompt=prompt, responses=[response], answer_basis="结果正确。")],
        source=ManualOrigin(kind="manual"),
    )


def candidate(item: BankItemContent, number: int) -> tuple[PresentedQuestion, SuppliedTask, UUID]:
    """一组已通过本次独立评价用途核验的整题、引用与完成事件。"""
    fixed = Ref(owner="domain", type="bank_item", id=str(UUID(int=number)), version=1)
    question = question_snapshot(TASK, item.title, item.statement, "结果正确。")
    supplied = SuppliedTask(
        task_instance_ref=fixed,
        content_ref=fixed,
        reference_solution_refs=[],
        matched_method_refs=[],
        use_check_ref=fixed,
        source="existing",
        can_assess=True,
        claim_aspects=[ASPECT],
        verified_aspect="independent",
    )
    return question.model_copy(update={"card": item.card()}), supplied, TRIGGER


class DetectionConflictTests(TestCase):
    """按原组合顺序保留已合格的备选，选定前不写出示事实。"""

    def test_mistake_threshold_and_exclusions(self) -> None:
        self.assertIn("说明", card_fingerprint(problem("求值", "写出{{说明}}。").card()))
        self.assertEqual(similarity({"余分", "分率"}, [{"余分"}]), 0.5)
        self.assertEqual(similarity({"剩余", "余分", "分率"}, [{"余分"}]), 0)
        self.assertEqual(similarity(set(), [set()]), 0)
        self.assertEqual(similarity({"剩余"}, []), 0)

    def test_post_selection_does_not_leak_the_second_answer(self) -> None:
        first = candidate(problem("1/4÷2"), 22)
        second = candidate(problem("3/4÷2"), 23)
        leak = candidate(problem("已知3/4÷2=3/8，求原式的值。"), 24)
        eligible = candidate(problem("已知5/6÷2=5/12，求原式的值。"), 25)
        items = [
            PlanItem(item_id=str(i), title=q[0].title, requirement=REQUIREMENT, supplied=q[1])
            for i, q in enumerate([first, second])
        ]
        history = problem("已知7/8÷2=7/16，求原式的值。").card()
        profiles = [card_terms(history)]
        for proposed in (leak, eligible):
            card = proposed[0].card
            assert card is not None
            self.assertFalse(duplicate_keys(history) & duplicate_keys(card))
            self.assertGreater(similarity(card_terms(card), profiles), 0)
        batches = [[first, leak, eligible], [second]]
        result = prefer_related(items, [first[0], second[0]], batches, profiles)
        self.assertEqual(result[0].supplied, eligible[1])
        self.assertEqual(result[0].requirement, items[0].requirement)
        self.assertEqual(result[1], items[1])
        self.assertEqual(items[0].supplied, first[1])
        self.assertEqual(prefer_related(items, [first[0], second[0]], batches, []), items)

    def test_mixed_number_distinct_from_improper_fraction(self) -> None:
        """数字间分隔有意义，运算符两边的空格不影响同题判断。"""
        mixed = problem("计算 1  1 / 2 ÷ 2").card()
        self.assertEqual(card_fingerprint(mixed), card_fingerprint(problem("计算1 1/2÷2").card()))
        self.assertFalse(duplicate_keys(mixed) & duplicate_keys(problem("计算11/2÷2").card()))

    def test_bidirectional_leak_falls_back_without_borrowing_or_mutating_counts(self) -> None:
        """直接泄露正确结果的两题，无论先后均不得同时入卷。"""
        asked = candidate(problem("4/5 ÷ 2"), 10)
        shown = candidate(
            problem("利用已知条件。", r"已知 \frac{4}{5} \div 2 = 2/5，求相反数。"), 11
        )
        alternate = candidate(problem("4/5 × 2"), 12)
        counts = Counter({"solution": 1})
        for first, other in [(asked, shown), (shown, asked)]:
            used = {first[1].task_instance_ref.id}
            visible = {visible_question_key(first[0])}
            for _ in range(2):
                picked = choose_candidate(
                    [first, other, alternate], REQUIREMENT, used, visible, counts
                )
                self.assertEqual(picked, alternate[:2])
                self.assertEqual(counts, Counter({"solution": 1}))
            self.assertIsNone(choose_candidate([first, other], REQUIREMENT, used, visible, counts))

    def test_false_equality_changed_operands_and_wrong_proof(self) -> None:
        """不把故意出错的等式当作答案，缺题卡或证明不符均不选用。"""
        asked = candidate(problem("4/5 ÷ 2"), 10)
        visible = {visible_question_key(asked[0])}
        for stem in ["4/5 ÷ 2 = 8/5", "14/5÷2 = 7/5", "4/5 × 2 = 8/5"]:
            other = candidate(problem(stem, "判断等式是否成立。"), 11)
            self.assertIsNotNone(choose_candidate([other], REQUIREMENT, set(), visible, Counter()))
        card, supplied, event = candidate(problem("3/4 ÷ 2"), 12)
        missing = card.model_copy(update={"card": None})
        wrong = supplied.model_copy(update={"verified_aspect": "transfer"})
        self.assertIsNone(
            choose_candidate(
                [(missing, supplied, event), (card, wrong, event)],
                REQUIREMENT,
                set(),
                visible,
                Counter(),
            )
        )

    def test_mixed_number_leak_and_independent_occupancy(self) -> None:
        """同题身份和泄题各自生效，不因同卡任务编号或题面不同而借位。"""
        original = candidate(problem("1 1/2 ÷ 2"), 10)
        visible = {visible_question_key(original[0])}
        used = {original[1].task_instance_ref.id}
        occupied = candidate(problem("4/5 ÷ 2"), 10)
        disclosed = candidate(problem("已知 3/4 = 1 1/2 ÷ 2", "解释理由。"), 12)
        other = candidate(problem("已知 11/2 ÷ 2 = 11/4", "解释理由。"), 13)
        self.assertIsNone(
            choose_candidate([occupied, disclosed], REQUIREMENT, used, visible, Counter())
        )
        self.assertEqual(
            choose_candidate([occupied, disclosed, other], REQUIREMENT, used, visible, Counter()),
            other[:2],
        )


def request() -> TaskSupplyRequested:
    """按一个课程任务和一个评估方面发出单题请求。"""
    return TaskSupplyRequested(
        request_ref=SOURCE,
        supply_input_ref=SOURCE,
        domain_id=UUID(int=5),
        course_id=COURSE,
        activity_ref=None,
        purpose="assessment",
        task_ref=Ref(owner="domain", type="task", id=str(TASK.object_id), version=TASK.version),
        allowed_method_refs=[],
        assessment_constraints_ref=SOURCE,
        assessment_constraints=None,
        method_source_refs=[],
        exposure_refs=[],
        exposed_instances=[],
        claim_aspects=[ASPECT],
        count=1,
        records=[],
    )


class SupplyPurposeTests(IsolatedAsyncioTestCase):
    """按用途验证已见题重做、基准直接供选与历史缺失。"""

    async def test_anchor_uses_full_card_and_order_insensitive_history(self) -> None:
        """已见基准仍可作参照，换序不得直发，其他有效题不应误排。"""
        anchor = problem("1 1/2 ÷ 2", "选出结果。", ("3/4", "3/2"))
        row = SimpleNamespace(
            item_id=UUID(int=20),
            item_version=1,
            role="independent",
            content=anchor.model_dump(mode="json"),
            revision=1,
            approval="approved",
        )
        db = AsyncMock()
        db.execute.return_value = [row]
        for seen, expected in [
            (problem("1 1/2 ÷ 2", "选出结果。", ("3/2", "3/4")), 0),
            (problem("1 1/2 ÷ 2", "选出结果。", ("3/4", "5/2")), 1),
            (problem("11/2 ÷ 2", "选出结果。", ("3/4", "3/2")), 1),
        ]:
            selected, reference = await approved_anchors(
                db,
                request(),
                TASK,
                TRIGGER,
                SOURCE,
                datetime.now(UTC),
                list(duplicate_keys(seen.card())),
            )
            self.assertEqual(len(selected), expected)
            self.assertIn("independent", reference)
        unavailable = request().model_copy(update={"exposed_instances": None})
        result = await approved_anchors(
            db, unavailable, TASK, TRIGGER, SOURCE, datetime.now(UTC), []
        )
        self.assertEqual(result, ([], {}))

    async def test_repeat_only_for_approved_and_unassessed_practice(self) -> None:
        """重做只允许未停用且版本仍获准供选的原题，保留接触史。"""
        question, item, _ = candidate(problem("4/5 ÷ 2"), 20)
        fixed = item.task_instance_ref.model_copy(update={"path": f"/supply/{TRIGGER}"})
        original = request().model_copy(update={"exposed_instances": [fixed], "repeat_ref": fixed})
        for purpose in ("assessment", "practice"):
            with self.assertRaises(ValidationError):
                TaskSupplyRequested.model_validate({**original.model_dump(), "purpose": purpose})
        practice = TaskSupplyRequested.model_validate(
            {**original.model_dump(), "purpose": "practice", "claim_aspects": []}
        )
        saved = {
            "course_id": str(COURSE),
            "question": question.model_dump(mode="json"),
            "prompt": "4/5 ÷ 2",
        }
        with patch("deermind.spaces.domain.course_supply.read_use_payload", return_value=saved):
            db = AsyncMock()
            db.scalar.side_effect = [1, 1, None, 1, None]
            result = await repeat_question(db, practice, TRIGGER, SOURCE, datetime.now(UTC))
            assert result is not None
            self.assertFalse(result[0].can_assess)
            self.assertEqual(result[0].claim_aspects, [])
            self.assertEqual(practice.exposed_instances, [fixed])
            for _ in range(2):
                self.assertIsNone(
                    await repeat_question(db, practice, TRIGGER, SOURCE, datetime.now(UTC))
                )
