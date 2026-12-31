"""学习记录按根活动分页，筛选和空间不能复用其他查询的游标。"""

from unittest import IsolatedAsyncioTestCase
from unittest.mock import AsyncMock
from uuid import uuid4

from deermind.foundation.system.public.errors import RequestError
from deermind.spaces.interaction.history import search


class LearningRecordsTest(IsolatedAsyncioTestCase):
    async def test_cannot_mix_activity_and_record_filters(self) -> None:
        db = AsyncMock()
        with self.assertRaises(RequestError):
            await search(
                db,
                uuid4(),
                uuid4(),
                "detection",
                None,
                None,
                None,
                20,
                record_type="teaching",
            )
        db.execute.assert_not_awaited()

    async def test_query_cannot_use_an_unrelated_cursor(self) -> None:
        db = AsyncMock()
        with self.assertRaises(RequestError):
            await search(
                db,
                uuid4(),
                uuid4(),
                None,
                None,
                None,
                "old." + str(uuid4()),
                20,
                record_type="all",
            )
        db.execute.assert_not_awaited()
