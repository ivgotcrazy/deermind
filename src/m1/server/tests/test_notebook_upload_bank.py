"""同课按完整题面复用，个人上传记录不能冒充公开供题证明。"""

from base64 import b64encode
from io import BytesIO
from types import SimpleNamespace
from unittest import IsolatedAsyncioTestCase, TestCase
from unittest.mock import AsyncMock, Mock, patch
from uuid import UUID

from deermind.abstractions.question import ResponseItem
from deermind.foundation.system.public.errors import RequestError
from deermind.spaces.domain.course_supply import read_use_payload, seen_questions
from deermind.spaces.domain.item_bank.public import (
    BankItemContent,
    CleanQuestion,
    ExternalPicture,
    TextbookOrigin,
    uploaded_ref,
)
from deermind.spaces.domain.item_bank.service import CourseItemBank
from deermind.spaces.domain.public import CardPicture, CardQuestion, QuestionCard
from deermind.spaces.domain.question_matching.public import card_keys, duplicate_keys
from PIL import Image
from pydantic import ValidationError

COURSE, DOMAIN, ITEM, REQUEST = (UUID(int=i) for i in range(1, 5))
PROMPT = CardQuestion(
    key="q",
    prompt="平均分成 2 份，每份有几个？",
    responses=[ResponseItem(key="a", kind="free")],
)
CARD = QuestionCard(question_type="solution", stem="有 6 个苹果。", questions=[PROMPT])
UPLOAD = CleanQuestion(title="平均分", card=CARD)


def picture(comment: bytes = b"") -> CardPicture:
    output = BytesIO()
    Image.new("RGB", (4, 4), "white").save(output, format="JPEG", comment=comment)
    return CardPicture(jpeg=b64encode(output.getvalue()).decode(), usage="required")


class CleanCards(TestCase):
    def test_public_face_is_complete_without_private_answers(self) -> None:
        content = UPLOAD.content()
        self.assertTrue(content.text_presentable())
        self.assertEqual(content.card(), CARD)
        self.assertEqual(content.source.model_dump(), {"kind": "external"})
        with self.assertRaises(ValueError):
            content.check_ready()
        with self.assertRaises(ValidationError):
            CleanQuestion.model_validate({**UPLOAD.model_dump(), "student": "张三"})
        with self.assertRaisesRegex(ValidationError, "重复包含设问"):
            CleanQuestion(title="重复", card=CARD.model_copy(update={"stem": PROMPT.prompt}))

    def test_clean_picture_description_grouping_and_canvas(self) -> None:
        image = picture()
        canvas = image.model_copy(update={"usage": "canvas"})
        draw = PROMPT.model_copy(update={"draw": True, "pictures": [canvas]})
        card = QuestionCard(question_type="solution", stem="", pictures=[image], questions=[draw])
        content = CleanQuestion(
            title="画图", card=card, picture_descriptions=["苹果", "空格"]
        ).content()
        self.assertEqual(content.card(), card)
        self.assertEqual([p.unit_key for p in content.pictures], [None, "q"])
        self.assertTrue(all(isinstance(p, ExternalPicture) for p in content.pictures))
        with self.assertRaises(ValidationError):
            CleanQuestion(title="少说明", card=card, picture_descriptions=["苹果"])
        with self.assertRaises(ValidationError):
            BankItemContent.model_validate(
                {
                    **content.model_dump(),
                    "source": TextbookOrigin(
                        kind="textbook", tree_id=ITEM, node_ids=[ITEM], page_ids=[ITEM]
                    ),
                }
            )
        for invalid in (canvas, picture(b"name"), image.model_copy(update={"jpeg": "/9j/" * 9})):
            with self.assertRaises(ValidationError):
                CleanQuestion(
                    title="无效图片",
                    card=CARD.model_copy(update={"pictures": [invalid]}),
                    picture_descriptions=["苹果"],
                )


class UploadBank(IsolatedAsyncioTestCase):
    def setUp(self) -> None:
        self.db = AsyncMock()
        sources = AsyncMock()
        sources.domain.return_value = DOMAIN
        self.bank = CourseItemBank(Mock(), Mock(), Mock(), sources)
        self.append = AsyncMock()
        self.enterContext(patch.object(self.bank, "append", self.append))
        self.admit = AsyncMock(return_value=True)
        self.row = SimpleNamespace(
            item_id=ITEM,
            revision=3,
            head_version=2,
            selected_version=None,
            version=2,
            status="draft",
            face_locked=False,
            content=UPLOAD.content().model_dump(mode="json"),
        )

    async def test_new_item_only_when_personal_source_succeeds(self) -> None:
        self.db.execute.side_effect = [[], [], [], []]
        self.admit.return_value = False
        self.assertIsNone(
            await self.bank.admit_upload(self.db, COURSE, UPLOAD, REQUEST, admit=self.admit)
        )
        self.append.assert_not_awaited()
        self.admit.return_value = True
        item = await self.bank.admit_upload(self.db, COURSE, UPLOAD, REQUEST, admit=self.admit)
        assert item is not None
        self.assertEqual((item.version, item.status, item.card), (1, "draft", CARD))
        self.assertEqual((item.strict_key, item.seen_key), card_keys(CARD))
        assert self.append.await_args is not None
        change = self.append.await_args.args[2]
        self.assertEqual((change.action, change.item_id), ("create", item.item_id))
        self.assertEqual(change.content, UPLOAD.content())
        self.assertIsNone(change.selected_version)
        with self.assertRaises(RequestError):
            await self.bank.check_content(self.db, COURSE, UPLOAD.content(), None)

    async def test_digest_needs_equal_content_and_draft_needs_lock(self) -> None:
        other = UPLOAD.content().model_copy(update={"statement": "有 16 个苹果。"})
        clash = SimpleNamespace(**{**vars(self.row), "content": other.model_dump(mode="json")})
        self.db.execute.side_effect = [[self.row], None, [clash, self.row]]
        renamed = PROMPT.model_copy(update={"key": "new"})
        question = CleanQuestion(
            title="另一标题",
            card=CARD.model_copy(update={"stem": " 有6个苹果。", "questions": [renamed]}),
        )
        selected = await self.bank.admit_upload(
            self.db, COURSE, question, REQUEST, admit=self.admit
        )
        assert selected is not None
        self.assertEqual((selected.item_id, selected.version, selected.card), (ITEM, 2, CARD))
        assert self.append.await_args is not None
        self.assertEqual(self.append.await_args.args[2].action, "lock_face")
        query = str(self.db.execute.await_args.args[0])
        self.assertIn("course_id=:course", query)
        self.assertIn("e.strict_key=:key", query)
        self.assertIn("head_version", query)
        self.assertLess(query.index("approved"), query.index("draft"))

    async def test_approved_locked_draft_and_retired(self) -> None:
        for status in ("approved", "draft", "retired"):
            self.row.status = status
            self.row.face_locked = True
            self.db.execute.side_effect = [[], [self.row]]
            if status == "retired":
                with self.assertRaisesRegex(RequestError, "停用"):
                    await self.bank.admit_upload(self.db, COURSE, UPLOAD, REQUEST, admit=self.admit)
            else:
                selected = await self.bank.admit_upload(
                    self.db, COURSE, UPLOAD, REQUEST, admit=self.admit
                )
                assert selected is not None
                self.assertEqual(selected.status, status)
        self.append.assert_not_awaited()
        self.assertEqual(self.admit.await_count, 2)

    async def test_uploaded_seen_reference_is_not_delivery_proof(self) -> None:
        ref = uploaded_ref(ITEM, 2)
        self.assertIsNone(await read_use_payload(self.db, ref))
        self.db.scalar.assert_not_awaited()
        self.row.status = "retired"
        self.db.execute.side_effect = [[self.row], []]
        self.assertEqual(
            await seen_questions(self.db, [ref], course=COURSE, require_complete=True),
            sorted(duplicate_keys(CARD)),
        )
        self.assertIsNone(
            await seen_questions(self.db, [ref], course=COURSE, require_complete=True)
        )
