"""学生端只接收程序登记的候选结构。"""

from unittest import TestCase

from deermind.spaces.domain.generated_tasks import paragraph
from deermind.spaces.interaction.public import QuestionPart
from deermind.spaces.interaction.reply_candidate import ActivitySignal, ReplyCandidate
from pydantic import ValidationError


class StudentReplyTests(TestCase):
    def test_concrete_question_uses_the_teaching_entry(self) -> None:
        answer = dict(topic="身高", wording="第二问求爸爸的身高。")
        self.assertEqual(
            ReplyCandidate.model_validate({**answer, "intent": "explanation"}).intent, "explanation"
        )
        with self.assertRaises(ValidationError):
            ReplyCandidate.model_validate({**answer, "intent": "question_answer"})

    def test_practice_card_never_carries_worked_solution(self) -> None:
        data = {
            "part_id": "practice",
            "type": "question",
            "purpose": "practice",
            "title": "练习",
            "task_use_ref": {"owner": "interaction", "type": "task_use", "id": "task-1"},
            "statement": paragraph("求新量", "statement"),
            "worked_solution": paragraph("结果是 25", "reference"),
        }
        with self.assertRaises(ValidationError):
            QuestionPart.model_validate(data)
        self.assertIsNone(
            QuestionPart.model_validate({**data, "worked_solution": None}).worked_solution
        )

    def test_returning_to_parent_needs_no_paused_activity(self) -> None:
        quote = "结束这个讲解，回到刚才的检测。"
        self.assertIsNone(ActivitySignal(action="finish", quote=quote).resume_id)
        with self.assertRaises(ValidationError):
            ActivitySignal(action="resume", quote=quote)

    def test_candidate_cannot_request_an_unregistered_activity_action(self) -> None:
        wording = {"intent": "clarify", "wording": "你想了解哪个问题？", "topic": "补充问题"}
        self.assertEqual(ReplyCandidate.model_validate(wording).intent, "clarify")
        for change in ({"intent": "start_detection"}, {"action": "start_detection"}):
            with self.subTest(change=change), self.assertRaises(ValidationError):
                ReplyCandidate.model_validate({**wording, **change})
