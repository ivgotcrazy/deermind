"""日期在 HTTP 请求体中按 YYYY-MM-DD 传入，严格模式不能将它当作时间戳。"""

from datetime import date
from unittest import TestCase
from uuid import uuid4

from deermind.product.public.courses import DeferRetest
from deermind.spaces.interaction.public import DailyCommand
from pydantic import ValidationError


class LearningDayTest(TestCase):
    def test_request_dates(self) -> None:
        for command, fields in (
            (DailyCommand, {"action": "prepare", "challenge_ref": None}),
            (DailyCommand, {"action": "start", "challenge_ref": str(uuid4())}),
            (DeferRetest, {"reminder_id": str(uuid4())}),
        ):
            with self.subTest(command=command, fields=fields):
                body = {"request_id": str(uuid4()), **fields}
                self.assertEqual(
                    command.model_validate({**body, "day": "2026-12-31"}).day,
                    date(2026, 12, 31),
                )
                for invalid in ("2026-02-29", "20261231", "2026-12-31T00:00:00", 0, None):
                    with self.assertRaises(ValidationError):
                        command.model_validate({**body, "day": invalid})
