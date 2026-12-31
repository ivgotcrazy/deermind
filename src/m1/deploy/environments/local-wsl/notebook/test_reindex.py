"""隔离索引维护命令的纯本地验证，不使用数据库、网络或模型文件。"""

import json
from argparse import Namespace
from unittest import IsolatedAsyncioTestCase, TestCase
from unittest.mock import AsyncMock, MagicMock, patch
from uuid import UUID, uuid4

from deermind.abstractions.retrieval import Fragment, Source
from deermind.foundation.retrieval.index import fingerprint
from reindex import DATABASE, compare, rebuild, target, verify


class Encoder:
    model_key = "offline-test"

    def encode(self, value: str, *, query: bool) -> list[float]:
        if query or not value:
            raise ValueError("必须用正文编码")
        return [1.0] + [0.0] * 511


class ManifestTests(TestCase):
    """片段键一致之外还要检查正文、用途和对应向量。"""

    def setUp(self) -> None:
        self.encoder = Encoder()
        self.docs = {
            Source("item", "k", "3", 7): [
                Fragment("unit:1", "question", "12÷3", ("1",)),
                Fragment("answer:1", "answer", "4", ("1",), False),
            ]
        }
        self.question: dict[str, object] = dict(
            object_kind="item",
            source_key="k",
            version_key="3",
            part_key="unit:1",
            source_revision=7,
            source_refs=["1"],
            usage="question",
            search_text="12÷3",
            content_hash=fingerprint("12÷3"),
            expressions=["12÷3"],
            status="ready",
            model_key=self.encoder.model_key,
            error_kind=None,
            embedding=json.dumps(self.encoder.encode("12÷3", query=False)),
        )
        self.answer = dict(
            self.question,
            part_key="answer:1",
            usage="answer",
            search_text="4",
            expressions=[],
            content_hash=fingerprint("4"),
            status="text_only",
            model_key=None,
            embedding=None,
        )

    def test_exact_and_text_only(self) -> None:
        report = compare(self.docs, [self.answer, self.question], self.encoder)
        self.assertEqual(report["fragments"], {"ready": 1, "text_only": 1})
        with self.assertRaisesRegex(RuntimeError, "仅文本"):
            compare(self.docs, [dict(self.answer, embedding="[]"), self.question], self.encoder)

    def test_stale_or_swapped(self) -> None:
        for key, bad in dict(
            source_key="old",
            version_key="1",
            source_revision=8,
            source_refs=[],
            search_text="12÷4",
            usage="answer",
            status="pending",
            model_key="wrong",
            embedding=json.dumps([0.0, 1.0] + [0.0] * 510),
        ).items():
            with self.subTest(key=key), self.assertRaises(RuntimeError):
                compare(self.docs, [self.question | {key: bad}, self.answer], self.encoder)
        with self.assertRaisesRegex(RuntimeError, "缺少"):
            compare(self.docs, [self.question], self.encoder)
        with self.assertRaisesRegex(RuntimeError, "重复"):
            compare(self.docs, [self.question] * 2, self.encoder)


class RebuildTests(IsolatedAsyncioTestCase):
    """错误批次或跨课程工作不能进入正式的重建、领取逻辑。"""

    def setUp(self) -> None:
        self.args = Namespace(batch=uuid4(), book=uuid4(), manifest="a" * 64)
        self.course: UUID = uuid4()

    async def test_guard(self) -> None:
        for values in (["production"], [DATABASE, None], [DATABASE, self.course, 1]):
            db = AsyncMock()
            db.scalar.side_effect = values
            with self.assertRaises(RuntimeError):
                await target(db, self.args)

    async def test_old_id_rejected_before_counting_fragments(self) -> None:
        db, engine = AsyncMock(), MagicMock()
        engine.begin.return_value.__aenter__.return_value = db
        db.scalar.side_effect = [DATABASE, self.course, None, 1]
        db.execute.side_effect = [None, [("item", 1, 2)]]
        with (
            patch(
                "reindex.book_snapshot",
                return_value=(
                    self.course,
                    {
                        Source("material", "node", "1", 1): [],
                        Source("kc", "kc", "1", 1): [],
                        Source("task", "task", "1", 1): [],
                    },
                ),
            ),
            patch("reindex.bank_snapshot", return_value={Source("item", "item", "1", 2): []}),
            self.assertRaisesRegex(RuntimeError, "旧题 ID"),
        ):
            await verify(engine, self.args, Encoder())

    async def test_formal_entry_and_exact_jobs(self) -> None:
        db, engine = AsyncMock(), MagicMock()
        engine.begin.return_value.__aenter__.return_value = db
        db.scalar.side_effect = [DATABASE, self.course, None] * 2 + [None, 2]
        with (
            patch("reindex.worker.consume", return_value=False),
            patch("reindex.retrieval.rebuild_course") as formal,
            patch("reindex.worker.encode_one", return_value=True) as encode,
        ):
            encoder = Encoder()
            await rebuild(engine, self.args, encoder)
            formal.assert_awaited_once_with(db, self.args.book, encoder.model_key)
            self.assertEqual(encode.await_count, 2)
