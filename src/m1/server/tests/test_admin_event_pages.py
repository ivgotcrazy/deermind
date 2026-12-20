"""核对空间事件的页码查询不会改变原有游标查询的范围。"""

from unittest import IsolatedAsyncioTestCase
from unittest.mock import AsyncMock, Mock
from uuid import uuid4

from deermind.foundation.system.events.query import EventReader


class AdminEventPages(IsolatedAsyncioTestCase):
    async def test_page_uses_fixed_upper_and_filtered_total(self) -> None:
        db = AsyncMock()
        db.scalar.side_effect = [89, 26]
        db.scalars.return_value = Mock()
        db.scalars.return_value.all.return_value = [{"scope_event_seq": 5}]
        reader = EventReader(Mock(), Mock(), [])
        page = await reader.query_metadata(
            "learning_space",
            uuid4(),
            connection=db,
            descending=True,
            upper_seq=72,
            offset=20,
            limit=10,
        )
        self.assertEqual(page["total"], 26)
        self.assertEqual(page["upper_seq"], 72)
        query, args = db.scalars.call_args.args
        self.assertIn("OFFSET :offset", str(query))
        self.assertEqual(args["offset"], 20)
        self.assertEqual(args["upper"], 72)
        self.assertIn("scope_event_seq<=:upper", str(db.scalar.call_args.args[0]))

    async def test_offset_cannot_mix_with_cursor(self) -> None:
        reader = EventReader(Mock(), Mock(), [])
        for offset, cursor in [(-1, 0), (0, 3)]:
            with self.assertRaises(ValueError):
                await reader.query_metadata(
                    "learning_space",
                    uuid4(),
                    offset=offset,
                    after_seq=cursor,
                    connection=AsyncMock(),
                )
