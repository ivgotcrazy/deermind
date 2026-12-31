"""待处理汇总不能用零掩盖单类别失败。"""

from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager
from unittest import IsolatedAsyncioTestCase
from unittest.mock import MagicMock
from uuid import uuid4

from deermind.product.materials.pending import pending
from sqlalchemy.exc import SQLAlchemyError


class PendingTest(IsolatedAsyncioTestCase):
    async def test_partial(self) -> None:
        db = MagicMock()

        @asynccontextmanager
        async def connect() -> AsyncGenerator[MagicMock]:
            yield db

        async def execute(_sql: object, params: dict[str, str] | None = None) -> MagicMock:
            kind = params and params["kind"]
            if kind == "tree":
                raise SQLAlchemyError("unavailable")
            result = MagicMock()
            result.mappings.return_value = (
                [
                    dict(
                        course_id=uuid4(),
                        course_name="课程",
                        textbook_id=uuid4(),
                        edition_id=None,
                        number=None,
                        source="bank",
                        count=n,
                    )
                    for n in [1, 3]
                ]
                if kind == "bank"
                else []
            )
            return result

        db.execute = execute
        db.begin_nested = connect
        engine = MagicMock()
        engine.connect = connect
        with self.assertLogs("deermind.product.materials.pending", level="WARNING"):
            items = await pending(engine)
        self.assertEqual([i.count for i in items], [None, 0, 0, 4, 0, 0])
