"""同一题版的判据准备和重做，核对并发、撤销、错项与供选隔离。"""

from datetime import UTC, datetime
from types import SimpleNamespace
from unittest import IsolatedAsyncioTestCase, TestCase
from unittest.mock import AsyncMock, Mock, patch
from uuid import UUID

from deermind.abstractions.events import Ref
from deermind.abstractions.question import ResponseItem, ResponseOption
from deermind.abstractions.task_supply import NotebookTarget, SuppliedTask, TaskSupplyRequested
from deermind.bootstrap.student_operation import StudentActivities
from deermind.spaces.domain.course_supply import (
    available_snapshot,
    notebook_question,
    redo_question,
)
from deermind.spaces.domain.item_bank.proof import BLOCKED, PENDING, READY, NotebookProofs
from deermind.spaces.domain.item_bank.proof_answers import (
    FixedQuestion,
    VerifiedAnswers,
    fixed_question,
    restored,
    verified_content,
)
from deermind.spaces.domain.item_bank.public import (
    CleanQuestion,
    NotebookItem,
    ProofAnswers,
    ProofReview,
    ProofUnit,
    ProofValue,
    ProofVerdict,
)
from deermind.spaces.domain.public import CardQuestion, QuestionCard
from deermind.spaces.domain.question_matching.public import card_keys
from deermind.spaces.domain.supply import TaskSupply
from deermind.spaces.domain.supply_generation import Basis, matches_format
from deermind.spaces.interaction.practice_requests import notebook_type
from deermind.spaces.interaction.teaching_questions import TeachingCard
from pydantic import ValidationError

SCOPE, COURSE, ITEM, REQ, DOMAIN, ENTRY = (UUID(int=n) for n in range(1, 7))
QUESTION = CardQuestion(
    key="q",
    prompt="4 ÷ 2 = 3，对不对？请说明理由。",
    responses=[ResponseItem(key="r", kind="boolean"), ResponseItem(key="why", kind="free")],
)
CARD = QuestionCard(question_type="solution", stem="", questions=[QUESTION])
CONTENT = CleanQuestion(title="判断并说明", card=CARD).content()
SOLVED = ProofUnit(
    key="q",
    answers=[ProofValue(key="r", value=False), ProofValue(key="why", value="2 × 2 = 4")],
    solution="4 ÷ 2 = 2",
    basis="判断错误并用乘法逆运算或直接计算说明。",
)
ANSWERS = ProofAnswers(units=[SOLVED])
VERDICT = ProofVerdict(key="q", accepted=True, reason="计算和理由正确。")
REVIEW = ProofReview(units=[VERDICT])
KEY, SEEN = card_keys(CARD)
TARGET = NotebookTarget(
    action="redo", entry_id=ENTRY, revision="1", item_id=ITEM, version=1, strict_key=KEY
)
ITEM_VIEW = NotebookItem(
    item_id=ITEM, version=1, status="draft", title="判断", card=CARD, strict_key=KEY, seen_key=SEEN
)
INPUT = Ref(owner="domain", type="supply_input", id=str(REQ))
REQUEST = TaskSupplyRequested(
    records=[],
    request_ref=INPUT,
    supply_input_ref=INPUT,
    domain_id=DOMAIN,
    course_id=COURSE,
    activity_ref=None,
    purpose="practice",
    task_ref=None,
    allowed_method_refs=[],
    assessment_constraints_ref=INPUT,
    assessment_constraints="重做指定原题",
    method_source_refs=[],
    exposure_refs=[],
    exposed_instances=[],
    notebook=TARGET,
    count=1,
)


class ProofCases(TestCase):
    def test_exact_answers_and_accepted_reviews_required(self) -> None:
        check = verified_content(CONTENT, ANSWERS, REVIEW)
        self.assertEqual(check.card(), CARD)
        self.assertEqual(check.units[0].answer_key, {"r": False})
        self.assertEqual(check.units[0].answer, "2 × 2 = 4")
        self.assertEqual(CONTENT.units[0].answer_key, {})
        saved = VerifiedAnswers(solved=ANSWERS, reviewed=REVIEW).model_dump(mode="json")
        self.assertEqual(restored(CONTENT, saved), check)
        for bad in (
            [],
            SOLVED.answers[:1],
            SOLVED.answers * 2,
            [ProofValue(key="r", value="False"), SOLVED.answers[1]],
            [ProofValue(key="x", value=False), SOLVED.answers[1]],
        ):
            with self.assertRaises(ValueError):
                verified_content(
                    CONTENT,
                    ProofAnswers(units=[SOLVED.model_copy(update={"answers": bad})]),
                    REVIEW,
                )
        for verdict in ([], [VERDICT, VERDICT], [VERDICT.model_copy(update={"accepted": False})]):
            with self.assertRaises(ValueError):
                verified_content(CONTENT, ANSWERS, ProofReview(units=verdict))
        conflict = CONTENT.units[0].model_copy(update={"answer_key": {"r": True}})
        with self.assertRaisesRegex(ValueError, "冲突"):
            verified_content(CONTENT.model_copy(update={"units": [conflict]}), ANSWERS, REVIEW)

    def test_redo_freezes_every_unit_without_assessment_or_selection(self) -> None:
        for change in (
            {"purpose": "assessment"},
            {"count": 2},
            {"claim_aspects": [INPUT]},
            {"repeat_ref": INPUT, "exposed_instances": [INPUT]},
        ):
            with self.assertRaises(ValidationError):
                TaskSupplyRequested.model_validate({**REQUEST.model_dump(), **change})
        content = verified_content(CONTENT, ANSWERS, REVIEW)
        item, proof = redo_question(REQUEST, REQ, INPUT, content, datetime.now(UTC))
        self.assertFalse(proof.payload["can_assess"])
        self.assertEqual(proof.payload["claim_aspects"], [])
        self.assertEqual(item.task_instance_ref.id, str(ITEM))
        self.assertEqual(item.task_instance_ref.version, 1)
        with self.assertRaises(ValueError):
            redo_question(REQUEST, REQ, INPUT, CONTENT, datetime.now(UTC))

    def test_explicit_practice_change_comes_from_student(self) -> None:
        self.assertIsNone(notebook_type("照这道题练一练"))
        self.assertIsNone(notebook_type("不要改填空题"))
        self.assertEqual(notebook_type("改填空"), "fill")
        self.assertEqual(notebook_type("把这道判断题改为填空题"), "fill")
        self.assertEqual(notebook_type("换成选择题"), "choice")
        new = CardQuestion(
            key="q", prompt="计算 18 ÷ (3/4)。", responses=[ResponseItem(key="r", kind="free")]
        )
        calculation = QuestionCard(question_type="solution", stem="", questions=[new])
        fill = QuestionCard(
            question_type="fill",
            stem="",
            questions=[
                CardQuestion(
                    key="q", prompt="6 ÷ 2 = {{r}}", responses=[ResponseItem(key="r", kind="blank")]
                )
            ],
        )
        target = TARGET.model_copy(update={"action": "similar"})
        from deermind.abstractions.task_supply import PracticeStep

        for spec in ["照这道题练一练", "不要只练计算", "只练计算", "仅做运算"]:
            step = (
                PracticeStep(action="calculation", quote=spec, source="4 ÷ 2")
                if spec in ("只练计算", "仅做运算")
                else None
            )
            request = REQUEST.model_copy(
                update={"notebook": target, "assessment_constraints": spec, "practice_step": step}
            )
            self.assertEqual(matches_format(request, calculation, CARD), step is not None)
            self.assertFalse(matches_format(request, CARD, CARD))
        changed = REQUEST.model_copy(
            update={"notebook": target, "assessment_constraints": "改填空", "question_type": "fill"}
        )
        self.assertTrue(matches_format(changed, fill, CARD))
        self.assertFalse(matches_format(changed, calculation, CARD))

    def test_similar_preserves_answer_mode_and_never_copies(self) -> None:
        request = REQUEST.model_copy(
            update={"notebook": TARGET.model_copy(update={"action": "similar"})}
        )
        new = QUESTION.model_copy(update={"prompt": "12 ÷ 4 = 2，对不对？请说明理由。"})
        self.assertTrue(matches_format(request, CARD.model_copy(update={"questions": [new]}), CARD))
        self.assertFalse(matches_format(request, CARD, CARD))
        reduced = new.model_copy(update={"responses": new.responses[:1]})
        self.assertFalse(
            matches_format(
                request, QuestionCard(question_type="judge", stem="", questions=[reduced]), CARD
            )
        )
        options = [ResponseOption(key=k, text=k) for k in ("a", "b", "c")]

        def choice(response: ResponseItem) -> QuestionCard:
            question = CardQuestion(key="q", prompt="选择", responses=[response])
            return QuestionCard(question_type="choice", stem="", questions=[question])

        single = ResponseItem(key="r", kind="single", options=options)
        multiple = ResponseItem(key="r", kind="multiple", options=options)
        self.assertFalse(matches_format(request, choice(single), choice(multiple)))
        basis = Basis(
            scope_id=SCOPE,
            trigger_event_id=REQ,
            requested=request,
            task=None,
            methods=[],
            existing=[],
            remaining=1,
            task_text={},
            method_text=[],
            seen_statements=[],
            similar_source=CARD,
        )
        context = basis.question_context()
        self.assertIn("similar_source", context)
        self.assertNotIn("entry_id", str(context))


class Preparation(IsolatedAsyncioTestCase):
    async def test_notebook_supply_overrides_proposed_example_and_task(self) -> None:
        body = notebook_question(verified_content(CONTENT, ANSWERS, REVIEW))
        supplied = SuppliedTask(
            task_instance_ref=INPUT,
            content_ref=INPUT,
            reference_solution_refs=[],
            matched_method_refs=[],
            use_check_ref=INPUT,
            source="existing",
        )
        service = Mock()
        service.engine.connect.return_value = AsyncMock()
        read_supply = AsyncMock(return_value=(body, supplied, REQ, True))
        run = Mock(execution_id=REQ)
        proposal = Mock()
        proposal.question.purpose = "example"
        proposal.question.redo = False

        class Reader(StudentActivities):
            def __init__(self) -> None:
                self.service = service
                self.question = read_supply

            async def read(self) -> TeachingCard | None:
                return await self._read_card(run, SCOPE, proposal)

        activities = Reader()
        for task in (None, INPUT):
            proposal.question.task = task
            card = await activities.read()
            assert card
            self.assertEqual(card.part.purpose, "practice")
            self.assertIsNone(card.part.worked_solution)
            self.assertEqual(card.assessment_conditions["assessment_targets"], [])
        read_supply.return_value = (body, supplied, REQ, False)
        self.assertIsNone(await activities.read())
        proposal.question.task = None
        example = await activities.read()
        assert example
        self.assertIsNotNone(example.part.worked_solution)

    async def test_existing_and_pending_never_launch_duplicate_jobs(self) -> None:
        config = AsyncMock()
        proofs = NotebookProofs(Mock(), "queue", config)
        db = AsyncMock()
        fixed = FixedQuestion(CONTENT, None, False)
        current = verified_content(CONTENT, ANSWERS, REVIEW)
        complete = FixedQuestion(CONTENT, current, False)
        name = "deermind.spaces.domain.item_bank.proof.fixed_question"
        for snapshot, replies, expected in (
            (None, [1], BLOCKED),
            (complete, [1], READY),
            (fixed, [1, "running"], PENDING),
            (fixed, [1, "rejected"], BLOCKED),
            (fixed, [1, None, REQ], PENDING),
        ):
            with patch(name, return_value=snapshot):
                db.scalar.side_effect = replies
                self.assertEqual(await proofs.prepare(db, COURSE, ITEM_VIEW, REQ), expected)
        config.assert_not_awaited()

    async def test_live_scope_and_immutable_card_are_both_required(self) -> None:
        db = AsyncMock()
        result = Mock()
        result.one_or_none.return_value = SimpleNamespace(
            content=CONTENT.model_dump(mode="json"),
            selected_version=None,
            answers=None,
            approved=None,
        )
        db.execute.return_value = result
        service = TaskSupply(Mock(), Mock(), authorize_notebook=AsyncMock(return_value=False))
        batch = SimpleNamespace(items=[Mock()], input_artifact_id=REQ)
        db.scalar.return_value = {
            "notebook": TARGET.model_dump(mode="json"),
            "course_id": str(COURSE),
        }
        with patch.object(TaskSupply, "read_batch", return_value=batch):
            self.assertIsNone(await service.read_supplied_question(db, SCOPE, REQ))
        db.execute.assert_not_awaited()
        self.assertIsNone(await fixed_question(db, COURSE, ITEM, 1, "0" * 64))
        fixed = await fixed_question(db, COURSE, ITEM, 1, KEY)
        self.assertEqual(fixed, FixedQuestion(CONTENT, None, False))
        result.one_or_none.return_value = None
        self.assertIsNone(await fixed_question(db, COURSE, ITEM, 1, KEY))

    async def test_same_face_new_approved_answer_blocks_conflicting_proof(self) -> None:
        db, result = AsyncMock(), Mock()
        db.execute.return_value = result
        current = verified_content(CONTENT, ANSWERS, REVIEW)
        corrected = current.units[0].model_copy(update={"answer_key": {"r": True}})
        official = current.model_copy(update={"units": [corrected]})
        proof = VerifiedAnswers(solved=ANSWERS, reviewed=REVIEW).model_dump(mode="json")
        row = SimpleNamespace(
            content=CONTENT.model_dump(mode="json"),
            selected_version=2,
            approved=official.model_dump(mode="json"),
            answers=proof,
        )
        result.one_or_none.return_value = row
        conflict = await fixed_question(db, COURSE, ITEM, 1, KEY)
        assert conflict is not None
        self.assertTrue(conflict.conflict)
        self.assertIsNone(conflict.ready)
        row.answers = None
        unverified = await fixed_question(db, COURSE, ITEM, 1, KEY)
        assert unverified is not None
        self.assertIsNone(unverified.ready)
        with self.assertRaisesRegex(ValueError, "冲突"):
            verified_content(unverified.content, ANSWERS, REVIEW, unverified.approved)
        row.answers = proof
        row.approved = current.model_dump(mode="json")
        matching = await fixed_question(db, COURSE, ITEM, 1, KEY)
        assert matching is not None
        self.assertEqual(matching.ready, current)
        row.approved = official.model_copy(update={"statement": "另一个题面"}).model_dump(
            mode="json"
        )
        different = await fixed_question(db, COURSE, ITEM, 1, KEY)
        assert different is not None
        self.assertEqual(different.ready, current)

    async def test_ordinary_delivery_rejects_personal_redo_proof(self) -> None:
        content = verified_content(CONTENT, ANSWERS, REVIEW)
        supplied, artifact = redo_question(REQUEST, REQ, INPUT, content, datetime.now(UTC))
        db = AsyncMock()
        db.scalar.return_value = artifact.payload
        self.assertIsNone(await available_snapshot(db, supplied.task_instance_ref))
