"""课程题库的教材分题、审核切版、用途资格和课程发布覆盖回归。"""

import sqlite3
from unittest import IsolatedAsyncioTestCase, TestCase
from unittest.mock import AsyncMock, Mock, patch
from uuid import UUID, uuid5

from deermind.abstractions.events import Ref
from deermind.abstractions.question import ResponseItem
from deermind.foundation.system.public.errors import RequestError
from deermind.product.public.material_editions import ContentNode, NodeKind
from deermind.spaces.domain.bank_queries import (
    BankSupplyUnit,
    require_course_member,
    select_bank_units,
)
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
from sqlalchemy.sql.elements import TextClause

COURSE, DOMAIN, ITEM, TREE, PAGE = (UUID(int=n) for n in range(1, 6))
TASK = TaskRef(kind="task", object_id=UUID(int=6), version=1)
ACTOR = Ref(owner="product", type="account", id="teacher")
CONTENT = BankItemContent(
    title="排成几组",
    statement="十五个物品，每组三个。",
    source=ManualOrigin(kind="manual"),
    structured=True,
    units=[
        BankUnit(
            responses=[ResponseItem(key="r1", kind="free")],
            key="count",
            prompt="有几组？",
            answer_basis="共五组。",
        )
    ],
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
    def test_external_link_cannot_claim_an_automatic_match_but_can_remove_one(self) -> None:
        """撤销核对原记录的全部字段，人工添加不得冒充系统生成。"""
        link = LINK.model_copy(update={"origin": "automatic"})
        cmd = BankCommand(
            request_id="remove",
            action="unlink",
            item_id=ITEM,
            expected_revision=1,
            link=link,
            change_note="撤销",
        )
        with self.assertRaisesRegex(ValidationError, "人工核对"):
            BankCommand.model_validate({**cmd.model_dump(), "action": "link"})

    def test_a_crop_containing_a_solution_is_kept_off_the_question(self) -> None:
        """旧教材可能把整道例题和答案同时圈入一个大框，只保留独立原解图。"""
        nodes = [node(10, None, "example", "有几组？"), node(11, 10, "solution", "")]
        for i, (current, box) in enumerate(
            zip(nodes, [[0, 0, 90, 90], [10, 10, 80, 80]], strict=True)
        ):
            nodes[i] = current.model_copy(
                update={
                    "content": {
                        **(current.content or {}),
                        "source_clip": {"page_id": str(PAGE), "box": box},
                    }
                }
            )
        (item,) = textbook_items(TREE, nodes)
        assert item.source.kind == "textbook"
        self.assertEqual([c.role for c in item.source.clips], ["solution"])
        self.assertEqual(item.units[0].solutions[0].content, "见教材原解图。")
        self.assertTrue(any("选区含有教材原解" in gap for gap in item.missing_materials))

    def test_original_clips_stay_with_their_question_unit_or_private_solution(self) -> None:
        """夹具故意倒序，确认固定版保留阅读顺序，缺少图的第二问仍需核对。"""
        nodes = [
            node(10, None, "example", "如图观察物品。"),
            node(11, 10, "subquestion", "第一问看图计算。"),
            node(12, 11, "solution", "私有答案"),
            node(13, 10, "subquestion", "第二问见下表。"),
        ]
        for i, current in enumerate(nodes[:3]):
            nodes[i] = current.model_copy(
                update={
                    "content": {
                        **(current.content or {}),
                        "source_clip": {
                            "page_id": str(PAGE),
                            "box": [0, 100 * i, 90, 100 * i + 50],
                        },
                    }
                }
            )
        (item,) = textbook_items(TREE, list(reversed(nodes)))
        self.assertEqual(item.source.kind, "textbook")
        assert item.source.kind == "textbook"
        self.assertEqual(item.source.question_node_id, nodes[0].node_id)
        self.assertEqual([u.prompt for u in item.units], ["第一问看图计算。", "第二问见下表。"])
        self.assertEqual([c.role for c in item.source.clips], ["statement", "unit", "solution"])
        self.assertEqual(item.source.clips[1].unit_key, item.units[0].key)
        self.assertEqual(item.units[0].solutions[0].content, "私有答案")
        self.assertEqual(len(item.missing_materials), 1)

    def test_exercise_directory_shares_material_without_other_questions_or_private_work(
        self,
    ) -> None:
        """新树的 group 目录与旧树的 exercise 目录均可承载多道独立题。"""
        nodes = [
            node(10, None, "group", "巩固与应用"),
            node(11, 10, "paragraph", "共用数据"),
            node(12, 10, "exercise", "1. 问甲"),
            node(13, 12, "solution", "答案甲"),
            node(14, 13, "subquestion", "解答分步"),
            node(15, 10, "exercise", "2. 问乙"),
        ]
        first, second = textbook_items(TREE, nodes)
        self.assertEqual(first.statement, "共用数据\n1. 问甲")
        self.assertEqual(second.statement, "共用数据\n2. 问乙")
        self.assertEqual([u.key for u in first.units], ["whole"])
        self.assertEqual(first.units[0].solutions[0].content, "答案甲\n解答分步")
        self.assertFalse(second.units[0].solutions)
        material = node(10, None, "group", "盒里原有 18 个物品，请看两种分法。")
        first, second = textbook_items(TREE, [material, *nodes[1:]])
        self.assertTrue(
            first.statement.startswith("盒里原有 18 个物品，请看两种分法。\n共用数据\n")
        )
        self.assertTrue(second.statement.endswith("共用数据\n2. 问乙"))

    def test_an_example_in_a_paragraph_keeps_two_solutions_off_the_face(self) -> None:
        nodes = [
            node(10, None, "chapter", "第一章"),
            node(11, 10, "paragraph", "排成几组？"),
            node(12, 11, "solution", "先分组再计数"),
            node(13, 11, "solution", "直接相除"),
        ]
        (item,) = textbook_items(TREE, nodes)
        self.assertEqual(item.statement, "排成几组？")
        self.assertEqual([s.content for s in item.units[0].solutions], ["先分组再计数", "直接相除"])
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
        self.assertTrue(item.units[0].solutions)
        with self.assertRaises(ValidationError):
            BankItemContent.model_validate(
                {**CONTENT.model_dump(), "units": [item.units[0], item.units[0]]}
            )

    def test_only_drafts_can_change_and_stale_directory_revisions_are_rejected(self) -> None:
        cmd = BankCommand(
            request_id="revision",
            action="revise",
            expected_revision=2,
            item_id=ITEM,
            content=CONTENT,
            change_note="补一问",
        )
        with self.assertRaisesRegex(RequestError, "已核验题"):
            plan_change(COURSE, DOMAIN, ITEM, ACTOR, cmd, APPROVED)
        draft = APPROVED.model_copy(
            update={"status": "draft", "selected_version": None, "edit_mode": "full"}
        )
        new = plan_change(COURSE, DOMAIN, ITEM, ACTOR, cmd, draft)
        self.assertEqual((new.version, new.revision), (2, 3))
        self.assertEqual((new.status, new.selected_version), ("draft", None))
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
            retirement_reason="ordinary",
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

    def test_review_distinguishes_reference_clips_from_required_pictures(self) -> None:
        original = node(10, None, "exercise", "算一算。5/6÷4，6/13÷3，8/5÷10，8/15÷6。")
        assert original.content is not None
        original.content["source_clip"] = {"page_id": str(PAGE), "box": [128, 573, 899, 683]}
        (extracted,) = textbook_items(TREE, [original])
        unit = extracted.units[0]
        review = BankCommand(
            request_id="review",
            action="approve",
            item_id=ITEM,
            expected_revision=2,
            change_note="核对教材原页",
        )
        pending = APPROVED.model_copy(
            update={"status": "draft", "selected_version": None, "content": extracted}
        )
        with self.assertRaisesRegex(RequestError, "修订旧题"):
            plan_change(COURSE, DOMAIN, ITEM, ACTOR, review, pending)

        text_unit = unit.model_copy(
            update={"requires_source_image": False, "prompt": "计算这些算式。"}
        )
        picture_unit = BankUnit(
            key="graph", prompt="结合给出的面积模型算一算。", requires_source_image=True
        )
        confirmed = extracted.model_copy(update={"units": [text_unit, picture_unit]})
        with self.assertRaisesRegex(RequestError, "修订旧题"):
            plan_change(
                COURSE,
                DOMAIN,
                ITEM,
                ACTOR,
                review,
                pending.model_copy(update={"content": confirmed}),
            )
        self.assertFalse(confirmed.text_presentable())
        self.assertEqual(confirmed.source, extracted.source)

        for incomplete in (
            confirmed.model_copy(update={"statement": "结合下图说一说。"}),
            confirmed.model_copy(update={"missing_materials": ["缺少第1问条件。"]}),
            confirmed.model_copy(update={"units": [picture_unit]}),
        ):
            with self.subTest(incomplete=incomplete):
                with self.assertRaises(RequestError):
                    plan_change(
                        COURSE,
                        DOMAIN,
                        ITEM,
                        ACTOR,
                        review,
                        pending.model_copy(update={"content": incomplete}),
                    )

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
            generated_from=None,
        )
        self.assertEqual(unit.question_text(), "十五个物品。\n有几组？")


class PublishedMatchReplacementTests(IsolatedAsyncioTestCase):
    def setUp(self) -> None:
        self.db = AsyncMock()
        self.db.scalar.return_value = None
        sources = AsyncMock()
        sources.domain.return_value = DOMAIN
        self.bank = CourseItemBank(Mock(), Mock(), Mock(), sources)

    async def test_replacement_cannot_write_to_another_item_version(self) -> None:
        """一批结果只属于调用时固定的题版，不能清掉本题关联后把建议写给别题。"""
        wrong = BankTaskAssignment(
            item_id=UUID(int=19),
            item_version=1,
            unit_key="count",
            task_key="count",
            can_assess=False,
            requirement_ids=["R1"],
            rationale="部分符合",
            origin="automatic",
        )
        with (
            patch("deermind.spaces.domain.item_bank.service.read_item", return_value=APPROVED),
            patch.object(self.bank, "append", new_callable=AsyncMock) as append,
        ):
            for invalid in (wrong, wrong.model_copy(update={"item_id": ITEM, "item_version": 2})):
                with self.subTest(assignment=invalid), self.assertRaises(RequestError):
                    await self.bank.add_published_matches(
                        self.db, COURSE, ACTOR, UUID(int=8), APPROVED, {"count": TASK}, [invalid]
                    )
        append.assert_not_awaited()

    async def test_replacement_removes_only_obsolete_automatic_links_in_the_target_model(
        self,
    ) -> None:
        """空结果移除当前任务版本的旧关联；同一任务其他版本及人工决定仍保留。"""
        old = LINK.model_copy(update={"origin": "automatic"})
        other_version = old.model_copy(update={"task_ref": TASK.model_copy(update={"version": 2})})
        manual = LINK.model_copy(
            update={"task_ref": TASK.model_copy(update={"object_id": UUID(int=9)})}
        )
        item = APPROVED.model_copy(update={"links": [old, other_version, manual]})
        with (
            patch("deermind.spaces.domain.item_bank.service.read_item", return_value=item),
            patch.object(self.bank, "append", new_callable=AsyncMock) as append,
        ):
            await self.bank.add_published_matches(
                self.db,
                COURSE,
                ACTOR,
                UUID(int=8),
                item,
                {"count": TASK, "manual": manual.task_ref},
                [],
            )
        append.assert_awaited_once()
        call = append.await_args
        assert call is not None
        self.assertEqual((call.args[-1].action, call.args[-1].link), ("unlink", old))

    async def test_repeating_the_same_automatic_result_does_not_advance_the_bank_revision(
        self,
    ) -> None:
        """逐项覆盖与理由仍相同时不写事件；改动理由后写一次替换事件。"""
        old = LINK.model_copy(
            update={"origin": "automatic", "requirement_ids": ["R1"], "rationale": "可判定分组。"}
        )
        item = APPROVED.model_copy(update={"links": [old]})
        assignment = BankTaskAssignment(
            item_id=ITEM,
            item_version=1,
            unit_key="count",
            task_key="count",
            can_assess=True,
            requirement_ids=["R1"],
            rationale=old.rationale,
            origin="automatic",
        )
        with (
            patch("deermind.spaces.domain.item_bank.service.read_item", return_value=item),
            patch.object(self.bank, "append", new_callable=AsyncMock) as append,
        ):
            await self.bank.add_published_matches(
                self.db, COURSE, ACTOR, UUID(int=8), item, {"count": TASK}, [assignment]
            )
            append.assert_not_awaited()
            changed = assignment.model_copy(update={"rationale": "能独立判断分组结果。"})
            await self.bank.add_published_matches(
                self.db, COURSE, ACTOR, UUID(int=9), item, {"count": TASK}, [changed]
            )
        append.assert_awaited_once()
        call = append.await_args
        assert call is not None
        self.assertEqual(
            (call.args[-1].action, call.args[-1].link.rationale), ("link", changed.rationale)
        )

    async def test_matching_preserves_manual_changes_and_inactive_manual_decisions(self) -> None:
        """按真实筛选语句回读人工决定，包含当前视图看不到的撤销记录。"""
        table = sqlite3.connect(":memory:")
        self.addCleanup(table.close)
        table.execute("ATTACH ':memory:' AS domain")
        table.execute("""CREATE TABLE domain.item_task_link (
            item_id TEXT, item_version INTEGER, unit_key TEXT, task_id TEXT, task_version INTEGER,
            origin TEXT, active INTEGER)""")
        changed = LINK.model_copy(update={"rationale": "管理员核对过的理由"})
        removed = TASK.model_copy(update={"object_id": UUID(int=18)})
        table.executemany(
            "INSERT INTO domain.item_task_link VALUES (?,1,'count',?,1,'manual',?)",
            [(str(ITEM), str(TASK.object_id), 1), (str(ITEM), str(removed.object_id), 0)],
        )

        def manual_decision(query: TextClause, params: dict[str, object]) -> object:
            return table.execute(str(query), {k: str(v) for k, v in params.items()}).fetchone()

        self.db.scalar.side_effect = manual_decision
        item = APPROVED.model_copy(update={"links": [changed]})
        refs = {"active": TASK, "removed": removed}
        suggestions = [
            BankTaskAssignment(
                item_id=ITEM,
                item_version=1,
                unit_key="count",
                task_key=key,
                can_assess=False,
                requirement_ids=["R1"],
                rationale="自动建议。",
                origin="automatic",
            )
            for key in refs
        ]
        with (
            patch("deermind.spaces.domain.item_bank.service.read_item", return_value=item),
            patch.object(self.bank, "append", new_callable=AsyncMock) as append,
        ):
            await self.bank.add_published_matches(
                self.db, COURSE, ACTOR, UUID(int=8), item, refs, suggestions
            )
        append.assert_not_awaited()


class PublicationTests(IsolatedAsyncioTestCase):
    async def test_rebuilt_textbook_does_not_reuse_identifiers(self) -> None:
        """批次回滚后可按原号重试。再次清空重建不得复用旧教材题号。"""
        nodes = [node(10, None, "exercise", "一题"), node(11, None, "exercise", "另一题")]
        old = {uuid5(TREE, f"textbook-item:{row.node_id}") for row in nodes}
        db, sources = AsyncMock(), AsyncMock()
        sources.tree_nodes.return_value = nodes
        sources.domain.return_value = DOMAIN
        db.execute.return_value = []
        bank = CourseItemBank(Mock(), Mock(), Mock(), sources)
        with patch.object(bank, "append", new_callable=AsyncMock):
            first = await bank.collect_textbook_items(db, COURSE, ACTOR, UUID(int=30), TREE)
            retry = await bank.collect_textbook_items(db, COURSE, ACTOR, UUID(int=30), TREE)
            fresh = await bank.collect_textbook_items(db, COURSE, ACTOR, UUID(int=31), TREE)
        self.assertEqual(first, retry)
        self.assertEqual(len(set(first.item_ids)), 2)
        self.assertTrue(old.isdisjoint(first.item_ids))
        self.assertTrue(set(first.item_ids).isdisjoint(fresh.item_ids))

    async def test_lecture_only_not_counted_or_recreated(self) -> None:
        nodes = [node(10, None, "exercise", "与同伴交流。")]
        content = textbook_items(TREE, nodes)[0]
        db, sources = AsyncMock(), AsyncMock()
        sources.tree_nodes.return_value = nodes
        sources.domain.return_value = DOMAIN
        db.execute.return_value = [
            Mock(item_id=ITEM, lecture_only=True, source=content.source.model_dump(mode="json"))
        ]
        bank = CourseItemBank(Mock(), Mock(), Mock(), sources)
        with patch.object(bank, "append", new_callable=AsyncMock) as append:
            result = await bank.collect_textbook_items(db, COURSE, ACTOR, UUID(int=31), TREE)
            self.assertEqual((result.created, result.existing, result.item_ids), (0, 0, []))
            append.assert_not_awaited()

    async def test_collection_reuses_legacy_and_new_entries_without_revising_them(self) -> None:
        """既有人工题按唯一题根识别；重复收录新题不覆盖题版、判据或审核状态。"""
        nodes = [node(10, None, "example", "一题"), node(11, None, "exercise", "二题")]
        first, second = textbook_items(TREE, nodes)
        legacy = first.source.model_dump(mode="json", exclude={"question_node_id", "clips"})
        db, sources = AsyncMock(), AsyncMock()
        sources.tree_nodes.return_value = nodes
        sources.domain.return_value = DOMAIN
        db.execute.return_value = [Mock(item_id=ITEM, lecture_only=False, source=legacy)]
        bank = CourseItemBank(Mock(), Mock(), Mock(), sources)
        with patch.object(bank, "append", new_callable=AsyncMock) as append:
            first_run = await bank.collect_textbook_items(db, COURSE, ACTOR, UUID(int=30), TREE)
            self.assertEqual((first_run.created, first_run.existing), (1, 1))
            self.assertEqual(first_run.item_ids[0], ITEM)
            call = append.await_args
            assert call is not None
            change = call.args[-1]
            self.assertEqual(
                (change.status, change.selected_version, change.content), ("draft", None, second)
            )
            db.execute.return_value.append(
                Mock(
                    item_id=first_run.item_ids[1],
                    lecture_only=False,
                    source=second.source.model_dump(mode="json"),
                )
            )
            again = await bank.collect_textbook_items(db, COURSE, ACTOR, UUID(int=31), TREE)
            self.assertEqual((again.created, again.existing), (0, 2))
            self.assertEqual(first_run.item_ids, again.item_ids)
            append.assert_awaited_once()
        sources.domain.assert_awaited_with(db, COURSE, lock=True)
        sources.tree_nodes.assert_awaited_with(db, COURSE, TREE)

    async def test_backfill_does_not_make_verification_decisions(self) -> None:
        """管理操作和重复发布均不得使未经人工核验的原题进入复用池。"""
        nodes = [
            node(10, None, "exercise", "计算一加二。"),
            node(11, None, "exercise", "看图计算。"),
            node(12, None, "exercise", "计算三加四。"),
        ]
        items = textbook_items(TREE, nodes)
        ids = [uuid5(TREE, f"textbook-item:{n.node_id}") for n in nodes]
        db, sources = AsyncMock(), AsyncMock()
        sources.tree_nodes.return_value = nodes
        sources.domain.return_value = DOMAIN
        db.execute.return_value = [
            Mock(item_id=key, lecture_only=False, source=item.source.model_dump(mode="json"))
            for key, item in zip(ids, items, strict=True)
        ]
        bank = CourseItemBank(Mock(), Mock(), Mock(), sources)
        with patch.object(bank, "append", new_callable=AsyncMock) as append:
            result = await bank.collect_textbook_items(db, COURSE, ACTOR, TREE, TREE)
        self.assertEqual((result.created, result.upgraded, result.existing), (0, 0, 3))
        append.assert_not_awaited()

    async def test_student_supply_requires_every_unit_and_all_materials(
        self,
    ) -> None:
        """某问缺图时，即使只命中另一问也不能出题。"""
        nodes = [
            node(10, None, "exercise", "回答两个问题。"),
            node(11, 10, "subquestion", "计算三加四。"),
            node(12, 10, "subquestion", "看图填空。"),
        ]
        nodes[2] = nodes[2].model_copy(
            update={
                "content": {
                    "text": "填写标注的量。",
                    "source_clip": {"page_id": str(PAGE), "box": [0, 0, 50, 50]},
                }
            }
        )
        (item,) = textbook_items(TREE, nodes)
        db = AsyncMock()
        db.execute.return_value = [
            Mock(
                content=item.model_dump(mode="json"),
                item_id=ITEM,
                item_version=1,
                generated_from=None,
            ),
        ]
        db.execute.return_value[0].revision = 1
        practice, _ = await select_bank_units(
            db, COURSE, can_assess=False, excluded_ids=set(), query="计算", encoder=None
        )
        self.assertEqual(practice, [])  # 旧版待重新拆问，不能凭文字自动恢复供选。
        item = item.model_copy(
            update={
                "structured": True,
                "units": [
                    item.units[0],
                    item.units[1].model_copy(update={"requires_source_image": True}),
                ],
            }
        )
        db.execute.return_value[0].content = item.model_dump(mode="json")
        practice, _ = await select_bank_units(
            db, COURSE, can_assess=False, excluded_ids=set(), query="计算", encoder=None
        )
        self.assertEqual(practice, [])
        graded, _ = await select_bank_units(
            db, COURSE, can_assess=True, excluded_ids=set(), query="计算", encoder=None
        )
        self.assertEqual(graded, [])

    async def test_draft_assessment_requires_selected_version_and_unit_basis(self) -> None:
        """未审核、缺依据和停用均阻止登记评价用途，草稿题仍可作为仅练习关联。"""
        assignment = BankTaskAssignment(
            task_key="count", item_id=ITEM, item_version=1, unit_key="count", can_assess=True
        )
        bank = CourseItemBank(Mock(), Mock(), Mock(), AsyncMock())
        for view in (
            APPROVED.model_copy(update={"selected_version": None, "status": "draft"}),
            APPROVED.model_copy(
                update={"content": CONTENT.model_copy(update={"units": [BankUnit(key="count")]})}
            ),
        ):
            with patch("deermind.spaces.domain.item_bank.service.read_item", return_value=view):
                with self.assertRaises(RequestError):
                    await bank.check_draft_item_links(AsyncMock(), COURSE, [assignment])
                await bank.check_draft_item_links(
                    AsyncMock(), COURSE, [assignment.model_copy(update={"can_assess": False})]
                )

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
