"""正式检测仅根据原提交的有效逐问错误收录，与检测状态和回看权限分开验证。"""

from types import SimpleNamespace
from unittest import IsolatedAsyncioTestCase, TestCase
from unittest.mock import ANY, AsyncMock, MagicMock, patch
from uuid import UUID, uuid4

from deermind.abstractions.events import Ref
from deermind.foundation.system.public.errors import RequestError
from deermind.spaces.interaction import answer_feedback, detection_mistakes, history
from deermind.spaces.interaction.grading import grade
from deermind.spaces.interaction.public import AnswerPart, UnitResult
from deermind.spaces.interaction.reply_candidate import UnitFeedback
from pydantic import JsonValue
from test_answer_parts import card, part


class WrongAnswerTests(TestCase):
    """客观选项与解释共同判读，错误必须落在实际错误项上。"""

    def test_contradictory_objective_feedback_and_non_answers(self) -> None:
        """明确放弃、漏答与本来就正确的选择，均不能依靠模型的错项判定入本。"""
        for choice, why, target, valid in (
            (False, None, "r1", False),
            (False, None, "r2", False),
            (False, "我不会做。", "r2", False),
            (False, "因为分母相加。", "r2", True),
            (True, None, "r1", True),
            (True, None, "wrong", False),
        ):
            reason = [{"type": "text", "value": why}] if why else None
            answer = AnswerPart.model_validate(part("q1", choice, reason))
            candidate = UnitFeedback(
                unit_key="q1", status="incorrect", incorrect_keys=[target], reason="请再检查。"
            )
            conditions: dict[str, JsonValue] = {
                "answer_key": {"q1": {"r1": False}},
                "unit_bases": {"q1": "先判断再解释。"},
            }
            checked = grade(card(["boolean", "free"]), conditions, [answer], [candidate])
            self.assertEqual(checked.results[0].status, "incorrect" if valid else "unknown")
            self.assertEqual(checked.results[0].incorrect_keys, [target] if valid else [])

    def test_partial_submission_preserves_independent_errors(self) -> None:
        """漏答不变成错项，无效的第二问不抹去第一问明确的程序错答。"""
        frozen = card(["boolean", "boolean"], ["blank"])
        basis: dict[str, JsonValue] = {
            "answer_key": {"q1": {"r1": True, "r2": False}},
            "unit_bases": {"q2": "填写数值。"},
        }
        candidate = UnitFeedback(
            unit_key="q2", status="incorrect", incorrect_keys=["r1"], reason="请再检查。"
        )
        cases: list[tuple[bool, str, list[list[str]]]] = [
            (True, "不会", [[], []]),
            (False, "不会", [["r1"], []]),
            (True, "0", [[], ["r1"]]),
        ]
        for choice, blank, errors in cases:
            parts = [
                AnswerPart.model_validate(part("q1", choice, None)),
                AnswerPart.model_validate(part("q2", blank)),
            ]
            checked = grade(frozen, basis, parts, [candidate])
            self.assertEqual([unit.incorrect_keys for unit in checked.results], errors)
            self.assertEqual(checked.results[0].missing_keys, ["r2"])


class DetectionSourceTests(IsolatedAsyncioTestCase):
    """空间锁外预保护课程，锁内收录时只取原事件序号。"""

    async def test_retirement_guard_only_before_acceptance(self) -> None:
        """新提交检查停用状态，已接收的原答回看与迟到反馈不再检查。"""
        scope, course, use = uuid4(), uuid4(), uuid4()
        fixed = Ref(owner="domain", type="bank_item", id=str(uuid4()), version=1)
        service = MagicMock()
        service.fixed_adoption = AsyncMock(
            return_value=SimpleNamespace(snapshot=SimpleNamespace(course_id=course))
        )
        service.bank.protect_course = AsyncMock()
        service.bank.require_answerable = AsyncMock(
            side_effect=RequestError(409, "item_retired", "本题已停用。")
        )
        db = AsyncMock()
        result = MagicMock()
        result.one_or_none.return_value = SimpleNamespace(
            adoption_ref=uuid4(), instance_ref=fixed.model_dump(mode="json")
        )
        db.execute.return_value = result
        command = MagicMock(round_ref=uuid4(), task_use_ref=SimpleNamespace(id=str(use)))
        with self.assertRaisesRegex(RequestError, "本题已停用"):
            await detection_mistakes.protect_submission(service, db, scope, command)
        service.bank.protect_course.assert_awaited_once_with(db, course)
        service.bank.require_answerable.assert_awaited_once_with(db, course, fixed)
        command.round_ref = None
        self.assertIsNone(await detection_mistakes.protect_submission(service, db, scope, command))
        service.bank.require_answerable.assert_awaited_once()

    async def test_guard_and_origin(self) -> None:
        """迟到反馈沿用原提交和当时出示版，题版串换则拒绝写入。"""
        scope, adoption, use, course, submission = (uuid4() for _ in range(5))
        fixed = Ref(owner="domain", type="generated_item", id=str(uuid4()), version=2)
        service = MagicMock()
        service.fixed_adoption = AsyncMock(
            return_value=SimpleNamespace(snapshot=SimpleNamespace(course_id=course))
        )
        service.bank.protect_course = AsyncMock()
        item = SimpleNamespace(item_id=UUID(fixed.id), version=2, strict_key="key")
        service.bank.lock_presented = AsyncMock()
        source = SimpleNamespace(
            scope_id=scope,
            adoption_ref=adoption,
            task_use_ref=use,
            instance_ref=fixed.model_dump(mode="json"),
            scope_event_seq=10,
        )
        db = AsyncMock()
        result = MagicMock()
        result.one_or_none.return_value = source
        db.execute.return_value = result
        guard = await detection_mistakes.protect_feedback(service, db, uuid4())
        self.assertIsNotNone(guard)
        service.bank.require_answerable.assert_not_called()
        service.fixed_adoption.assert_awaited_once_with(db, scope, adoption)
        service.bank.protect_course.assert_awaited_once_with(db, course)
        error = UnitResult(
            unit_key="q1",
            status="incorrect",
            incorrect_keys=["r1"],
            missing_keys=["r2"],
            reason="第一空有误。",
        )
        with patch.object(answer_feedback.notebook, "admit_detection", return_value=True) as admit:
            record = answer_feedback.record_mistake
            await record(service, db, scope, submission, [error], guard)
            service.bank.lock_presented.assert_awaited_once_with(
                db, course, fixed, submission, admit=ANY
            )
            invocation = service.bank.lock_presented.await_args
            assert invocation is not None
            self.assertTrue(await invocation.kwargs["admit"](item))
            admit.assert_awaited_once_with(
                db,
                scope=scope,
                submission_id=submission,
                origin_seq=10,
                item_id=item.item_id,
                version=2,
                strict_key="key",
            )
            source.instance_ref = {**source.instance_ref, "version": 3}
            with self.assertRaises(RequestError):
                await record(service, db, scope, submission, [error], guard)
            result.one_or_none.return_value = None
            await record(service, db, scope, submission, [error], guard)
            admit.assert_awaited_once()

    async def test_preparation_and_activity_block_until_terminal(self) -> None:
        """当前窗口和其他窗口应共用准备、待确认及检测中的占用状态。"""
        db = AsyncMock()
        state = MagicMock(current_activity=None, prepared_plan=None, active_input_id=None)
        scope = uuid4()
        with patch.object(history, "current", return_value=state):
            self.assertFalse(await detection_mistakes.detection_busy(db, scope))
            state.active_input_id = uuid4()
            db.scalar.return_value = None
            self.assertFalse(await detection_mistakes.detection_busy(db, scope))
            db.scalar.return_value = 1
            self.assertTrue(await detection_mistakes.detection_busy(db, scope))
            state.active_input_id = None
            state.prepared_plan = MagicMock()
            self.assertTrue(await detection_mistakes.detection_busy(db, scope))
            state.prepared_plan = None
            state.current_activity = MagicMock(type="detection")
            self.assertTrue(await detection_mistakes.detection_busy(db, scope))
            state.current_activity = MagicMock(type="teaching")
            self.assertFalse(await detection_mistakes.detection_busy(db, scope))
