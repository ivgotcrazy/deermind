"""课程题库的教材分题、审核切版、用途资格和课程发布覆盖回归。"""

from unittest import IsolatedAsyncioTestCase, TestCase
from unittest.mock import AsyncMock, Mock, patch
from uuid import UUID

from deermind.abstractions.events import Ref
from deermind.foundation.system.public.errors import RequestError
from deermind.product.public.material_editions import ContentNode, NodeKind
from deermind.spaces.domain.bank_queries import BankSupplyUnit, require_course_member
from deermind.spaces.domain.item_bank.candidates import textbook_items
from deermind.spaces.domain.item_bank.public import (
    BankCommand,
    BankItemContent,
    BankItemView,
    BankLink,
    BankUnit,
    ManualOrigin,
)
from deermind.spaces.domain.item_bank.service import CourseItemBank, check_link, plan_change
from deermind.spaces.domain.public import BankTaskAssignment, TaskRef
from pydantic import ValidationError

COURSE, DOMAIN, ITEM, TREE, PAGE = (UUID(int=n) for n in range(1, 6))
TASK = TaskRef(kind="task", object_id=UUID(int=6), version=1)
ACTOR = Ref(owner="product", type="account", id="teacher")
CONTENT = BankItemContent(
    title="排成几组",
    statement="十五个物品，每组三个。",
    source=ManualOrigin(kind="manual"),
    units=[BankUnit(key="count", prompt="有几组？", answer_basis="共五组。")],
)
APPROVED = BankItemView(
    course_id=COURSE,
    item_id=ITEM,
    version=1,
    revision=2,
    status="approved",
    selected_version=1,
    content=CONTENT,
    links=[],
    at_risk_tasks=[],
)
LINK = BankLink(item_version=1, unit_key="count", task_ref=TASK, can_assess=True)


def node(key: int, parent: int | None, kind: NodeKind, value: str) -> ContentNode:
    return ContentNode(
        node_id=UUID(int=key),
        parent_id=UUID(int=parent) if parent else None,
        node_kind=kind,
        sibling_order=key,
        content={"text": value},
        covered_page_ids=[PAGE],
    )


class BankRules(TestCase):
    def test_an_example_in_a_paragraph_keeps_two_solutions_off_the_face(self) -> None:
        nodes = [
            node(10, None, "chapter", "第一章"),
            node(11, 10, "paragraph", "排成几组？"),
            node(12, 11, "solution", "先分组再计数"),
            node(13, 11, "solution", "直接相除"),
        ]
        (item,) = textbook_items(TREE, nodes)
        self.assertEqual(item.statement, "排成几组？")
        self.assertEqual([s.content for s in item.solutions], ["先分组再计数", "直接相除"])
        self.assertIsNone(item.units[0].answer_basis)

    def test_heading_groups_split_numbered_questions_and_preserve_shared_material(self) -> None:
        nodes = [
            node(10, None, "section", "练习"),
            node(11, 10, "exercise", "练一练"),
            node(12, 11, "paragraph", "每组物品同样多。"),
            node(13, 11, "subquestion", "1. 问总数。"),
            node(14, 11, "subquestion", "2. 问组数。"),
            node(15, 10, "subquestion", "3. 问余数。"),
        ]
        items = textbook_items(TREE, nodes)
        self.assertEqual(
            [i.statement for i in items],
            ["每组物品同样多。\n1. 问总数。", "每组物品同样多。\n2. 问组数。", "3. 问余数。"],
        )
        self.assertNotIn(nodes[4].node_id, items[0].source.model_dump()["node_ids"])

    def test_multi_part_question_preserves_distinct_units_and_private_solution(self) -> None:
        nodes = [
            node(10, None, "example", "请观察给出的数据。"),
            node(11, 10, "subquestion", "计算差值。"),
            node(12, 11, "solution", "两数相减"),
            node(13, 10, "subquestion", "解释变化。"),
        ]
        (item,) = textbook_items(TREE, nodes)
        self.assertEqual([u.prompt for u in item.units], ["计算差值。", "解释变化。"])
        self.assertEqual(item.solutions[0].unit_keys, [item.units[0].key])
        with self.assertRaises(ValidationError):
            BankItemContent.model_validate(
                {**CONTENT.model_dump(), "units": [item.units[0], item.units[0]]}
            )

    def test_revise_preserves_selected_version_and_rejects_stale_directory_revision(self) -> None:
        cmd = BankCommand(
            request_id="revision",
            action="revise",
            expected_revision=2,
            item_id=ITEM,
            content=CONTENT,
            change_note="补一问",
        )
        new = plan_change(COURSE, DOMAIN, ITEM, ACTOR, cmd, APPROVED)
        self.assertEqual((new.version, new.revision, new.selected_version), (2, 3, 1))
        with self.assertRaisesRegex(RequestError, "已更新"):
            plan_change(
                COURSE,
                DOMAIN,
                ITEM,
                ACTOR,
                cmd.model_copy(update={"expected_revision": 1}),
                APPROVED,
            )
        retiring = BankCommand(
            request_id="retire",
            action="retire",
            expected_revision=2,
            item_id=ITEM,
            change_note="停用",
        )
        retired = plan_change(COURSE, DOMAIN, ITEM, ACTOR, retiring, APPROVED)
        self.assertEqual(
            (retired.version, retired.status, retired.selected_version), (1, "retired", None)
        )

    def test_only_reviewed_version_and_judgeable_unit_qualify(self) -> None:
        check_link(APPROVED, LINK)
        with self.assertRaisesRegex(RequestError, "尚未审核"):
            check_link(APPROVED, LINK.model_copy(update={"item_version": 2}))
        no_basis = APPROVED.model_copy(
            update={"content": CONTENT.model_copy(update={"units": [BankUnit(key="count")]})}
        )
        with self.assertRaisesRegex(RequestError, "判定依据"):
            check_link(no_basis, LINK)
        check_link(no_basis, LINK.model_copy(update={"can_assess": False}))

    def test_student_question_does_not_include_answer_or_worked_solution(self) -> None:
        unit = BankSupplyUnit(
            item_id=ITEM,
            item_version=1,
            unit_key="count",
            statement="十五个物品。",
            title="分组",
            prompt="有几组？",
            solution="私有计算",
            answer_basis="私有答案",
            can_assess=True,
            task_ref=TASK,
            link_event_id=UUID(int=7),
            generated_from=None,
        )
        self.assertEqual(unit.question_text(), "十五个物品。\n有几组？")


class PublicationTests(IsolatedAsyncioTestCase):
    async def test_published_member_of_sibling_course_cannot_be_linked(self) -> None:
        db, sources = AsyncMock(), AsyncMock()
        db.scalar.return_value = TREE
        sources.model_belongs.return_value = False
        with self.assertRaisesRegex(RequestError, "本课程"):
            await require_course_member(db, sources, COURSE, TASK)
        sources.model_belongs.assert_awaited_once_with(db, COURSE, TREE, publishing=False)

    async def test_partial_coverage_does_not_publish_any_links(self) -> None:
        sources = AsyncMock()
        sources.domain.return_value = DOMAIN
        bank = CourseItemBank(Mock(), Mock(), Mock(), sources)
        assignment = BankTaskAssignment(
            task_key="count", item_id=ITEM, item_version=1, unit_key="count", can_assess=False
        )
        with (
            patch("deermind.spaces.domain.item_bank.service.read_item", return_value=APPROVED),
            patch.object(bank, "append", new_callable=AsyncMock) as append,
            self.assertRaisesRegex(RequestError, "count"),
        ):
            await bank.publish_item_links(
                AsyncMock(), COURSE, ACTOR, UUID(int=9), {"count": TASK}, [assignment]
            )
        append.assert_not_awaited()
