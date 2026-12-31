"""错题本固定实际题版，课程目录只授予该版本允许的管理操作。"""

from datetime import UTC, datetime
from types import SimpleNamespace
from unittest import IsolatedAsyncioTestCase, TestCase
from unittest.mock import AsyncMock, Mock, patch
from uuid import UUID

from deermind.abstractions.events import Ref
from deermind.abstractions.question import ResponseItem, ResponseOption
from deermind.foundation.system.public.errors import RequestError
from deermind.product.materials.question_jobs import enqueue
from deermind.spaces.domain.bank_queries import read_item
from deermind.spaces.domain.item_bank.public import (
    BankCommand,
    BankItemContent,
    BankItemView,
    BankUnit,
    NotebookItem,
    TextbookOrigin,
    WorkedSolution,
)
from deermind.spaces.domain.item_bank.service import CourseItemBank, plan_change
from deermind.spaces.domain.public import CardPicture, CardQuestion, QuestionCard
from deermind.spaces.domain.question_matching.public import card_keys
from pydantic import ValidationError

COURSE, DOMAIN, ITEM, CHECK, REQUEST = (UUID(int=n) for n in range(1, 6))
ACTOR = Ref(owner="product", type="account", id="teacher")
FIXED = Ref(owner="domain", type="bank_item", id=str(ITEM), version=1, path=f"/supply/{CHECK}")
UNIT = BankUnit(
    key="q",
    prompt="一共有几份？",
    responses=[ResponseItem(key="r1", kind="free")],
)
CONTENT = BankItemContent(
    title="分组",
    statement="15 个球，每份 3 个。",
    structured=True,
    units=[UNIT],
    source=TextbookOrigin(kind="textbook", tree_id=CHECK, node_ids=[ITEM], page_ids=[CHECK]),
)
DRAFT = BankItemView(
    course_id=COURSE,
    item_id=ITEM,
    revision=1,
    version=1,
    selected_version=None,
    status="draft",
    edit_mode="full",
    can_approve=True,
    can_reparse=True,
    content=CONTENT,
    links=[],
    at_risk_tasks=[],
)


class Permissions(TestCase):
    def test_locked_face_allows_only_answer_fields_even_on_same_digest(self) -> None:
        before = DRAFT.model_copy(update={"edit_mode": "answers", "can_reparse": False})
        answer = UNIT.model_copy(
            update={
                "answer": "5 份",
                "answer_origin": "teacher",
                "answer_basis": "写明 5 份。",
                "solutions": [WorkedSolution(content="15 ÷ 3 = 5（份）", origin="teacher")],
            }
        )
        content = CONTENT.model_copy(update={"units": [answer]})
        cmd = BankCommand(
            request_id="revise",
            item_id=ITEM,
            expected_revision=1,
            action="revise",
            content=content,
            change_note="补齐判据",
        )
        changed = plan_change(COURSE, DOMAIN, ITEM, ACTOR, cmd, before)
        self.assertEqual((changed.version, changed.status), (2, "draft"))
        renamed = UNIT.model_copy(update={"responses": [ResponseItem(key="another", kind="free")]})
        for other in (
            CONTENT.model_copy(update={"title": "新标题"}),
            CONTENT.model_copy(update={"statement": "15个球，每份3个。"}),
            CONTENT.model_copy(update={"units": [UNIT.model_copy(update={"key": "another"})]}),
            CONTENT.model_copy(update={"units": [renamed]}),
        ):
            self.assertEqual(card_keys(other.card()), card_keys(CONTENT.card()))
            with self.assertRaisesRegex(RequestError, "题面已锁定"):
                plan_change(
                    COURSE, DOMAIN, ITEM, ACTOR, cmd.model_copy(update={"content": other}), before
                )
        with self.assertRaises(ValidationError):
            BankCommand.model_validate({**cmd.model_dump(), "action": "lock_face"})

    def test_retired_is_terminal_including_approval(self) -> None:
        retired = DRAFT.model_copy(update={"status": "retired"})
        for action in ("approve", "retire", "revise"):
            cmd = BankCommand(
                request_id=action,
                item_id=ITEM,
                expected_revision=1,
                action=action,
                content=CONTENT if action == "revise" else None,
                change_note="重试",
                retirement_reason="ordinary" if action == "retire" else None,
            )
            with self.assertRaisesRegex(RequestError, "已停用"):
                plan_change(COURSE, DOMAIN, ITEM, ACTOR, cmd, retired)

    def test_strict_vs_seen_option_order_numbers_slots_and_materials(self) -> None:
        options = [ResponseOption(key=f"o{n}", text=str(n)) for n in (3, 5)]
        choice = ResponseItem(key="r", kind="single", options=options)
        question = CardQuestion(key="q", prompt="商是几？", responses=[choice])
        card = QuestionCard(question_type="choice", stem="1 1/2 ÷ 3", questions=[question])
        strict, seen = card_keys(card)
        self.assertNotEqual(card_keys(card.model_copy(update={"stem": "11/2 ÷ 3"}))[0], strict)
        reverse = choice.model_copy(update={"options": list(reversed(options))})
        q = question.model_copy(update={"responses": [reverse]})
        other, similar = card_keys(card.model_copy(update={"questions": [q]}))
        self.assertNotEqual(strict, other)
        self.assertEqual(seen, similar)
        blanks = [ResponseItem(key=k, kind="blank") for k in ("first", "last")]
        q = CardQuestion(key="q", prompt="{{first}} + {{last}}", responses=blanks)
        fill = QuestionCard(question_type="fill", stem="", questions=[q])
        swapped = q.model_copy(update={"responses": list(reversed(blanks))})
        other_fill = fill.model_copy(update={"questions": [swapped]})
        self.assertNotEqual(card_keys(fill), card_keys(other_fill))
        image = CardPicture(jpeg="/9j/" + "A" * 16, usage="required")
        other_image = image.model_copy(update={"jpeg": "/9j/" + "B" * 16})
        base = CONTENT.card()
        unit = base.questions[0]
        illustrated = unit.model_copy(update={"pictures": [image, other_image]})
        variants = [
            base,
            base.model_copy(update={"pictures": [image, other_image]}),
            base.model_copy(update={"pictures": [other_image, image]}),
            base.model_copy(update={"questions": [illustrated]}),
            base.model_copy(update={"questions": [unit.model_copy(update={"draw": True})]}),
        ]
        self.assertEqual(len({card_keys(c)[0] for c in variants}), len(variants))


class FixedVersion(IsolatedAsyncioTestCase):
    def setUp(self) -> None:
        self.sources = AsyncMock()
        self.sources.domain.return_value = DOMAIN
        self.bank = CourseItemBank(Mock(), Mock(), Mock(), self.sources)
        self.row = SimpleNamespace(
            item_id=ITEM,
            status="draft",
            revision=1,
            face_locked=False,
            version=1,
            domain_id=DOMAIN,
            head_version=1,
            content=CONTENT.model_dump(mode="json"),
            newer=None,
            selected_version=None,
            created_at=datetime(2026, 1, 1, tzinfo=UTC),
            change_note="新题",
            author=None,
            purpose=None,
            task_name=None,
            aspect=None,
            review=None,
        )
        self.db = AsyncMock()
        self.db.scalar.return_value = {
            "result": "passed",
            "course_id": str(COURSE),
            "question": {"card": CONTENT.card().model_dump(mode="json")},
        }
        self.result = Mock()
        self.result.one_or_none.return_value = self.row
        self.db.execute.return_value = self.result
        self.admit = AsyncMock(return_value=True)

    async def collect(self, course: UUID = COURSE, fixed: Ref = FIXED) -> NotebookItem | None:
        return await self.bank.lock_presented(self.db, course, fixed, REQUEST, admit=self.admit)

    async def test_retirement_rejects_a_new_answer_only(self) -> None:
        """同一课程与题目在停用后拒收，待核验的系统生成题仍按原轮次提交。"""
        for status in ("approved", "draft"):
            self.db.scalar.return_value = status
            with patch(
                "deermind.spaces.domain.item_bank.service.read_use_payload", return_value=None
            ):
                await self.bank.require_answerable(self.db, COURSE, FIXED)
        self.db.scalar.return_value = "retired"
        with self.assertRaisesRegex(RequestError, "本题已停用"):
            with patch(
                "deermind.spaces.domain.item_bank.service.read_use_payload", return_value=None
            ):
                await self.bank.require_answerable(self.db, COURSE, FIXED)
        self.assertEqual(self.db.scalar.await_args.args[1], {"course": COURSE, "item": ITEM})

    async def test_skipped_admission_does_not_lock_a_restored_draft(self) -> None:
        """旧版客观错答已收录，迟到反馈重遇同题面新草稿，不能再次锁定。"""
        self.row.head_version = 3
        self.row.newer = self.row.content
        self.admit.return_value = False
        with patch.object(self.bank, "append", new_callable=AsyncMock) as append:
            self.assertIsNone(await self.collect())
            self.admit.assert_awaited_once()
            append.assert_not_awaited()

    async def test_first_lock_changes_only_directory_and_repeat_is_a_noop(self) -> None:
        await self.bank.protect_course(self.db, COURSE)
        self.sources.domain.assert_awaited_once_with(self.db, COURSE, lock=True)
        with patch.object(self.bank, "append", new_callable=AsyncMock) as append:
            first = await self.collect()
            assert first and append.await_args
            self.admit.assert_awaited_once_with(first)
            decision = append.await_args.args[-1]
            self.assertEqual(
                (decision.action, decision.version, decision.revision), ("lock_face", 1, 2)
            )
            self.assertIsNone(decision.content)
            self.assertNotIn(str(REQUEST), decision.model_dump_json())
            self.row.face_locked = True
            self.assertEqual(first, await self.collect())
            self.row.status = "approved"
            self.row.face_locked = False
            await self.collect()
            self.assertEqual(self.admit.await_count, 3)
            append.assert_awaited_once()

    async def test_immutable_history_is_not_replaced_by_a_changed_head(self) -> None:
        self.row.head_version = 2
        self.row.newer = {**self.row.content, "statement": "20 个球，每份 4 个。"}
        with patch.object(self.bank, "append", new_callable=AsyncMock) as append:
            item = await self.collect()
            assert item
            self.admit.assert_awaited_once_with(item)
            self.assertEqual((item.version, item.card), (1, CONTENT.card()))
            self.assertNotIn("answer", item.model_dump_json())
            self.row.status = "retired"
            self.db.execute.return_value = [self.row]
            result = await self.bank.notebook_items(self.db, COURSE, {(ITEM, 1)})
            self.assertEqual(result[ITEM, 1].status, "retired")
            self.assertEqual(result[ITEM, 1].card, item.card)
            append.assert_not_awaited()

    async def test_only_the_selected_approved_version_can_be_cited(self) -> None:
        self.row.face_locked = True
        self.row.head_version = 2
        self.row.selected_version = 2
        self.db.execute.return_value = [self.row]
        for status, version, allowed in (
            ("approved", 1, False),
            ("approved", 2, True),
            ("draft", 2, False),
            ("retired", 2, False),
        ):
            self.row.status = status
            self.row.version = version
            result = await self.bank.notebook_items(self.db, COURSE, {(ITEM, version)})
            item = result[ITEM, version]
            self.assertEqual(item.can_reference, allowed)
            self.assertEqual(item.status, status)
            self.assertEqual(item.card, CONTENT.card())
            self.assertNotIn("can_reference", item.model_dump())

    async def test_invalid_reference_or_changed_public_card_cannot_lock(self) -> None:
        with patch.object(self.bank, "append", new_callable=AsyncMock) as append:
            for field in ({"path": None}, {"type": "other"}, {"version": None}):
                fixed = FIXED.model_copy(update=field)
                self.assertIsNone(await self.collect(fixed=fixed))
            self.assertIsNone(await self.collect(course=DOMAIN))
            self.db.scalar.return_value["question"]["card"]["stem"] = "题面被替换"
            self.assertIsNone(await self.collect())
            self.admit.assert_not_awaited()
            append.assert_not_awaited()

    async def test_read_only_after_approval_or_retirement_and_on_history(self) -> None:
        for status, locked, head, mode in (
            ("draft", False, 1, "full"),
            ("draft", True, 1, "answers"),
            ("draft", False, 2, "none"),
            ("approved", False, 1, "none"),
            ("retired", False, 1, "none"),
        ):
            self.row.status, self.row.face_locked, self.row.head_version = status, locked, head
            self.db.execute.side_effect = [self.result, [], []]
            view = await read_item(self.db, COURSE, ITEM, 1)
            self.assertEqual(view.edit_mode, mode)
            self.assertEqual(view.can_approve, mode != "none")
            self.assertEqual(view.can_reparse, mode == "full")

    async def test_reparse_checks_before_enqueue_and_rereads_when_saving(self) -> None:
        locked = DRAFT.model_copy(update={"edit_mode": "answers", "can_reparse": False})
        with (
            patch("deermind.product.materials.question_jobs.lock_course"),
            patch.object(self.bank, "read_for_parse", return_value=locked),
            self.assertRaisesRegex(RequestError, "不允许重新解析"),
        ):
            await enqueue(self.db, self.bank, Mock(), Mock(), COURSE, ITEM, 1, ACTOR)
        for current in (locked, DRAFT.model_copy(update={"revision": 2})):
            with (
                patch("deermind.spaces.domain.item_bank.service.read_item", return_value=current),
                patch.object(self.bank, "append", new_callable=AsyncMock) as append,
                self.assertRaisesRegex(RequestError, "未覆盖"),
            ):
                await self.bank.save_parsed(self.db, DRAFT, ACTOR, REQUEST, CONTENT)
            append.assert_not_awaited()
