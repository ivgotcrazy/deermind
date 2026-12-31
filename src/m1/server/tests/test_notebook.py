"""同题归并、来源去重、陈旧入口和移出边界。"""

from datetime import UTC, datetime
from unittest import IsolatedAsyncioTestCase, TestCase
from unittest.mock import AsyncMock, MagicMock, Mock, patch
from uuid import uuid4

from deermind.abstractions.question import ResponseItem, ResponseOption
from deermind.foundation.retrieval.ranking import terms
from deermind.foundation.system.public.errors import RequestError
from deermind.spaces.domain.item_bank.public import NotebookItem
from deermind.spaces.domain.public import CardQuestion, QuestionCard
from deermind.spaces.interaction import mistake_facts
from deermind.spaces.interaction.mistake_matching import teaching_hints
from deermind.spaces.interaction.notebook import Source, admit_detection, entries, paginate
from deermind.spaces.interaction.student_context import planning_topic
from sqlalchemy.ext.asyncio import AsyncConnection


def fixed(title: str, key: str) -> NotebookItem:
    return NotebookItem(
        item_id=uuid4(),
        version=2,
        title=title,
        status="approved",
        strict_key=key * 64,
        seen_key=key * 64,
        card=QuestionCard(
            question_type="solution",
            stem="把纸条平均分。",
            questions=[
                CardQuestion(
                    key="q1",
                    prompt=title,
                    responses=[ResponseItem(kind="free", key="r1")],
                )
            ],
        ),
    )


def attempt(item: NotebookItem) -> Source:
    return Source(
        uuid4(), "detection", item.item_id, item.version, item.strict_key, datetime.now(UTC), 0
    )


class NotebookTests(TestCase):
    def test_plan_lookup_skips_follow_ups_and_uses_current_lesson_on_replan(self) -> None:
        chat = Mock(type="free_chat", lesson=None)
        lesson = Mock(type="explanation", lesson=Mock(purpose="分数除法"))
        self.assertEqual(planning_topic(chat, "分数除法", has_history=False), "分数除法")
        self.assertIsNone(planning_topic(chat, "为什么？", has_history=True))
        self.assertIsNone(planning_topic(lesson, "再解释一下", has_history=True))
        for text in ("调整计划", "换个计划", "重新安排"):
            self.assertEqual(planning_topic(lesson, text, has_history=True), "分数除法")
        self.assertEqual(planning_topic(lesson, "换个主题：平均数", has_history=True), "平均数")

    def test_option_text_is_searchable_without_changing_excerpt(self) -> None:
        choice = ResponseItem(
            key="r1",
            kind="single",
            options=[ResponseOption(key="a", text="等分"), ResponseOption(key="b", text="包含")],
        )
        item = fixed("选择除法的意义", "a")
        card = QuestionCard(
            question_type="choice",
            stem="",
            questions=[CardQuestion(key="q1", prompt=item.title, responses=[choice])],
        )
        item = item.model_copy(update={"card": card})
        origin = attempt(item)
        values = entries(uuid4(), [origin], {origin.fixed: item})
        page = paginate(values, "包含", None, "choice", None, 5)
        self.assertEqual(page.counts.all, 1)
        self.assertEqual(page.items[0].excerpt, item.title)

    def test_retired_display_needs_explicit_switch(self) -> None:
        old = fixed("原题", "a").model_copy(update={"status": "retired"})
        replacement = fixed("原题", "a")
        scope = uuid4()
        first = attempt(old)
        later = attempt(replacement)
        items = {first.fixed: old, later.fixed: replacement}
        existing = entries(scope, [first, later], items)[0]
        self.assertEqual(existing.item, old)
        upload = Source(
            uuid4(),
            "upload",
            replacement.item_id,
            2,
            replacement.strict_key,
            datetime.now(UTC),
            0,
            True,
        )
        changed = entries(scope, [first, upload, later], items)[0]
        self.assertEqual(changed.item, replacement)
        self.assertNotEqual(existing.summary.entry_id, changed.summary.entry_id)
        self.assertEqual(len(changed.origins), 3)

    def test_groups_and_revisions(self) -> None:
        scope = uuid4()
        original, copy = fixed("求每份长度", "a"), fixed("求每份长度", "a")
        first, later = attempt(original), attempt(copy)
        versions = {first.fixed: original, later.fixed: copy}
        (initial,) = entries(scope, [first], versions)
        (second,) = entries(scope, [first, later], versions)
        self.assertEqual(second.item, original)
        self.assertEqual(initial.summary.entry_id, second.summary.entry_id)
        self.assertNotEqual(initial.summary.revision, second.summary.revision)
        self.assertEqual(second.summary.sources, ["detection"])
        self.assertEqual(len(second.origins), 2)
        (readded,) = entries(scope, [later], versions)
        self.assertNotEqual(initial.summary.entry_id, readded.summary.entry_id)
        self.assertNotEqual(entries(uuid4(), [first], versions)[0].summary, initial.summary)
        with self.assertRaises(RequestError):
            entries(scope, [first], {})

    def test_page_search_and_stale_cursor(self) -> None:
        a, b = fixed("求每份长度", "a"), fixed("画图", "b")
        first, second = attempt(a), attempt(b)
        values = entries(uuid4(), [first, second], {first.fixed: a, second.fixed: b})
        start = paginate(values, "纸条", None, None, None, 1)
        self.assertEqual((start.counts.all, start.counts.detection), (2, 2))
        self.assertEqual(start.next_cursor, values[0].summary.entry_id)
        page = paginate(values, "", "detection", "solution", start.next_cursor, 1)
        self.assertIsNone(page.next_cursor)
        self.assertEqual(page.items, [values[1].summary])
        self.assertEqual(paginate(values, "画图", None, None, None, 5).counts.all, 1)
        self.assertEqual(paginate(values, "", None, "judge", None, 5).counts.all, 0)
        with self.assertRaises(RequestError):
            paginate(values, "", None, None, uuid4(), 1)

    def test_removal_scope_binding(self) -> None:
        removed = mistake_facts.Removal(
            scope_id=uuid4(),
            entry_id=uuid4(),
            request_id=uuid4(),
            revision="b" * 64,
            strict_key="c" * 64,
        )
        draft = mistake_facts.removed(removed)
        self.assertEqual(mistake_facts.removal(draft, mistake_facts.payload(removed)), removed)
        foreign = removed.model_copy(update={"scope_id": uuid4()})
        with self.assertRaises(ValueError):
            mistake_facts.removal(draft, mistake_facts.payload(foreign))


class TransactionTests(IsolatedAsyncioTestCase):
    async def test_hint_omits_reference_to_an_older_unapproved_version(self) -> None:
        old = fixed("旧题", "a")
        current = fixed("已核验题", "b").model_copy(update={"can_reference": True})
        tokens = terms("平均分")
        with patch(
            "deermind.spaces.interaction.mistake_matching.recent_items",
            return_value=[(old, tokens), (current, tokens)],
        ):
            hints = await teaching_hints(AsyncMock(), uuid4(), uuid4(), AsyncMock(), "平均分")
        self.assertEqual(hints[0], {"topic": old.title})
        self.assertEqual(hints[1]["item"], str(current.item_id))
        self.assertEqual(hints[1]["version"], str(current.version))

    async def test_uses_submission_order_under_current_lock(self) -> None:
        db = MagicMock(spec=AsyncConnection)
        submission = uuid4()
        db.scalar = AsyncMock(side_effect=[submission, None, None])
        scope, item = uuid4(), uuid4()
        for seq, expected in ((18, True), (18, False), (17, False)):
            inserted = await admit_detection(
                db,
                scope=scope,
                submission_id=submission,
                origin_seq=seq,
                item_id=item,
                version=2,
                strict_key="b" * 64,
            )
            self.assertIs(inserted, expected)
        statement, args = db.scalar.await_args_list[0].args
        self.assertEqual(args["seq"], 18)
        self.assertEqual(args["submission"], submission)
        self.assertIn("removed_seq>=:seq", str(statement))
        self.assertIn("ON CONFLICT (scope_id,source_kind,source_id)", str(statement))
        self.assertIn("RETURNING source_id", str(statement))
        db.commit.assert_not_called()
