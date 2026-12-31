"""学生回看只投影本次题卡的本人作答，不改变原始消息或参考答案。"""

from datetime import UTC, datetime
from functools import partial
from unittest import IsolatedAsyncioTestCase
from unittest.mock import AsyncMock, MagicMock, patch
from uuid import uuid4

from deermind.abstractions.events import Ref
from deermind.bootstrap.courses import configure_conversation
from deermind.foundation.system.public.errors import RequestError
from deermind.product.learning.course_spaces import CourseSpaces
from deermind.product.public.authentication import AccountView
from deermind.spaces.domain.rich_content import paragraph
from deermind.spaces.interaction.history import attach_submitted_answers
from deermind.spaces.interaction.public import (
    MessagePage,
    MessageView,
    QuestionPart,
    StudentQuestionPart,
)
from pydantic import ValidationError


class StudentSubmissionHistoryTests(IsolatedAsyncioTestCase):
    async def test_answers_belong_to_presented_message_and_task_use(self) -> None:
        scope, message_id, use = uuid4(), uuid4(), uuid4()
        now = datetime.now(UTC)
        question = QuestionPart(
            type="question",
            part_id="a",
            title="求全长",
            purpose="detection",
            task_use_ref=Ref(owner="interaction", type="task_use", id=str(use)),
            statement=paragraph("求全长。", "statement"),
        )
        message = MessageView(
            message_id=message_id,
            message_seq=1,
            role="assistant",
            parts=[StudentQuestionPart(**question.model_dump())],
            activity_ref=None,
            committed_at=now,
        )
        db = AsyncMock()
        parts: list[dict[str, object]] = [
            {
                "unit_key": "whole",
                "image_ids": [],
                "image_targets": {},
                "responses": [{"key": "r1", "value": [{"type": "text", "value": "12米"}]}],
            }
        ]
        db.execute.return_value = [
            (uuid4(), use, "另一张题卡", parts, now, None, None, False),
            (message_id, uuid4(), "同一消息里的其他题", parts, now, None, None, False),
            (message_id, use, "12米", parts, now, None, None, True),
        ]
        await attach_submitted_answers(db, scope, [message])
        self.assertEqual(db.execute.await_args.args[1], {"scope": scope, "messages": [message_id]})
        answer_card = message.parts[0]
        assert isinstance(answer_card, StudentQuestionPart)
        self.assertEqual(
            [entry.model_dump() for entry in answer_card.submitted_answers],
            [
                {
                    "text": "12米",
                    "parts": parts,
                    "submitted_at": now,
                    "grading_state": None,
                    "unit_results": [],
                }
            ],
        )
        answer_card.submitted_answers.clear()
        db.execute.return_value = [(message_id, use, "12米", parts, now, None, [], True)]
        await attach_submitted_answers(db, scope, [message])
        result = answer_card.submitted_answers[0].unit_results[0]
        self.assertEqual((result.unit_key, result.status), ("whole", "unknown"))
        for state in ("invalid", "failed", "pending"):
            answer_card.submitted_answers.clear()
            db.execute.return_value = [
                (message_id, use, "12米", parts, now, state, [result.model_dump()], True)
            ]
            await attach_submitted_answers(db, scope, [message])
            entry = answer_card.submitted_answers[0]
            self.assertEqual((entry.grading_state, entry.unit_results), (state, []))
        self.assertNotIn("submitted_answers", question.model_dump())
        with self.assertRaises(ValidationError):
            QuestionPart.model_validate(answer_card.model_dump())

    async def test_student_space_ownership_checked_before_reading_answers(self) -> None:
        scope, owner = uuid4(), uuid4()
        spaces = MagicMock(spec=CourseSpaces)
        spaces.materials = MagicMock()
        spaces.row.return_value.student_id = owner
        spaces.authorize.side_effect = partial(CourseSpaces.authorize, spaces)
        spaces.engine = MagicMock()
        spaces.engine.connect.return_value = AsyncMock()
        service = configure_conversation(spaces, MagicMock())

        async def read(account: AccountView) -> None:
            await service.read(
                account,
                scope,
                "messages",
                activity=None,
                anchor=None,
                after=0,
                cursor=None,
                limit=20,
            )

        with (
            patch("deermind.spaces.interaction.history.messages") as messages,
            patch(
                "deermind.spaces.interaction.history.current",
                return_value=MagicMock(current_activity=None),
            ),
            patch("deermind.spaces.interaction.history.attach_submitted_answers") as answers,
        ):
            messages.return_value = MessagePage(items=[], last_seq=0, upper_seq=0, next_cursor=None)
            other = AccountView(
                account_id=uuid4(), role="student", display_name="乙", usage_gaps=[]
            )
            with self.assertRaises(RequestError):
                await read(other)
            messages.assert_not_awaited()
            answers.assert_not_awaited()
            admin = AccountView(
                account_id=uuid4(), role="admin", display_name="管理员", usage_gaps=[]
            )
            await read(admin)
            answers.assert_not_awaited()
            student = AccountView(
                account_id=owner, role="student", display_name="甲", usage_gaps=[]
            )
            await read(student)
            answers.assert_awaited_once()
