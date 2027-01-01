"""校验独立原页观察在草稿中的逐项覆盖、原图证据及人工处理边界。"""

import unittest
from datetime import UTC, datetime
from io import BytesIO
from uuid import uuid4

from deermind.foundation.system.public.errors import RequestError
from deermind.infrastructure.files.page_ink import include_side_captions
from deermind.product.materials.edition_proposals import (
    OutlineItem,
    PageOutline,
    join_outline_pages,
)
from deermind.product.materials.source_checks import (
    CropReadings,
    Match,
    PageComparison,
    PageInventory,
    SourceObservation,
    after_node_edit,
    compare_page,
    decide_check,
    includes_literal,
    require_source_review,
)
from deermind.product.public.material_editions import ContentNode, SourceCheck
from PIL import Image, ImageDraw


class SourceChecksTest(unittest.TestCase):
    def test_publication_requires_resolving_every_open_observation(self) -> None:
        check = SourceCheck(
            key="page-2",
            page_id=uuid4(),
            subject="图示",
            location="右下",
            fact="边缘有标注",
            state="unchecked",
            node_id=None,
            evidence="未核实",
        )
        require_source_review(None)
        for state in ("text", "figure", "not_required"):
            require_source_review([check.model_copy(update={"state": state})])
        for state in ("unchecked", "conflict", "missing", "unclear", "image_only"):
            pending = check.model_copy(update={"state": state})
            with self.assertRaises(RequestError):
                require_source_review([pending])
            for resolution in ("kept", "resolved"):
                done = pending.model_copy(update={"resolution": resolution})
                require_source_review([done])
                with self.assertRaises(RequestError):
                    require_source_review([done, pending])

    def test_blank_notebook_and_real_prompt_are_distinct(self) -> None:
        heading = self.node.model_copy(update={"kind": "group", "text": "问题银行"})
        question = self.node.model_copy(update={"key": "q", "text": "小数除法也能这样计算吗？"})
        page = PageOutline(nodes=[heading, question])
        obs = SourceObservation(
            subject="问题银行 · 空白记录框",
            location="右侧",
            fact="虚线空白框，供学生记录问题。",
            form="figure",
            literals=[],
        )
        result = compare_page(
            uuid4(), 1, self.page_id, page, PageInventory(items=[obs]), PageComparison(matches=[])
        )
        self.assertEqual(result[0].state, "not_required")
        # 原页清单可能分别描述空栏标题和边框，同一位置的数学提问仍需独立核对。
        separated = [
            obs.model_copy(
                update={
                    "subject": "相邻记录栏 · 记录区标题",
                    "literals": ["问题银行"],
                    "fact": "记录区标题写“问题银行”。",
                }
            ),
            obs.model_copy(
                update={
                    "subject": "相邻记录栏 · 外框",
                    "fact": "有一个虚线边框的大空白记录栏，内部未印具体内容。",
                }
            ),
            obs.model_copy(update={"subject": "记录栏 · 提问", "fact": "在空白处列式说明4÷2。"}),
        ]
        results = compare_page(
            uuid4(),
            1,
            self.page_id,
            page,
            PageInventory(items=separated),
            PageComparison(matches=[]),
        )
        self.assertEqual([c.state for c in results], ["not_required", "not_required", "unchecked"])
        self.assertEqual([x.text for x in join_outline_pages([page])[0].nodes], [question.text])
        # 下一页如果包含该栏目中的真实提问，不能把它的父栏目一起删掉。
        following = PageOutline(nodes=[question.model_copy(update={"parent": "previous_group"})])
        first, second = join_outline_pages([PageOutline(nodes=[heading]), following])
        self.assertEqual(second.nodes[0].parent, first.nodes[0].key)

    def test_crop_includes_side_captions_and_stops_at_neighbor(self) -> None:
        image = Image.new("L", (1000, 1000), 255)
        draw = ImageDraw.Draw(image)
        draw.rectangle((100, 220, 720, 320), fill=80)
        draw.rectangle((760, 220, 920, 320), fill=80)
        draw.rectangle((60, 365, 980, 420), fill=80)
        data = BytesIO()
        image.save(data, "PNG")
        [box] = include_side_captions(data.getvalue(), [[250, 190, 650, 345]])
        self.assertLess(box[0], 100)
        self.assertTrue(720 < box[2] < 760)
        self.assertEqual(box[1::2], [190, 345])
        self.assertEqual(include_side_captions(data.getvalue(), [box]), [box])

    def test_semantic_evidence_must_belong_to_one_question(self) -> None:
        obs = self.original.model_copy(update={"literals": ["看图填空", "四根木条"]})
        heading = self.node.model_copy(update={"key": "g", "kind": "group", "text": "看图填空"})
        question = self.node.model_copy(update={"key": "q", "parent": "g", "text": "四根木条"})
        other = question.model_copy(update={"key": "other", "text": "四根木条"})

        def assess(second: str, anchor: str) -> str:
            report = PageComparison.model_validate(
                {
                    "matches": [
                        {
                            "item": 1,
                            "state": "text",
                            "node": anchor,
                            "evidence": "题头与题目共同给出条件",
                            "proofs": [
                                {
                                    "node": "g" if anchor == "q" else "q",
                                    "quote": "看图填空" if anchor == "q" else "四根木条",
                                },
                                {"node": second, "quote": "四根木条"},
                            ],
                        }
                    ]
                }
            )
            return compare_page(
                uuid4(),
                1,
                self.page_id,
                PageOutline(nodes=[heading, question, other]),
                PageInventory(items=[obs]),
                report,
            )[0].state

        self.assertEqual(assess("q", "q"), "text")
        self.assertEqual(assess("other", "q"), "unchecked")

    def test_wrong_checklist_needs_original_evidence_and_draft_quote(self) -> None:
        page = PageOutline(nodes=[self.node], printed_pages={"1": "8"})
        obs = self.original.model_copy(update={"fact": "净重24克", "literals": ["24"]})
        raw = {
            "item": 1,
            "state": "inventory_error",
            "node": "n1",
            "evidence": "原图标明净重42克。",
            "corrected_fact": "净重42克",
            "proofs": [{"node": "n1", "quote": "净重42克"}],
        }

        def state(quote: str) -> str:
            raw["proofs"] = [{"node": "n1", "quote": quote}]
            return compare_page(
                uuid4(),
                1,
                self.page_id,
                page,
                PageInventory(items=[obs]),
                PageComparison.model_validate({"matches": [raw]}),
            )[0].state

        self.assertEqual(state("净重42克"), "text")
        self.assertEqual(state("净重24克"), "unchecked")

    def test_quote_punctuation_and_ellipsis_do_not_change_a_math_fact(self) -> None:
        self.assertTrue(includes_literal("再计算……6÷2", "6÷2"))
        quote = self.node.model_copy(update={"text": "小明说：“可以用‘先约分’的方法。”"})
        obs = self.original.model_copy(update={"literals": ["先约分"]})
        match = Match(item=1, state="text", node="n1", evidence="可以用“先约分”的方法。")
        check = compare_page(
            uuid4(),
            1,
            self.page_id,
            PageOutline(nodes=[quote]),
            PageInventory(items=[obs]),
            PageComparison(matches=[match]),
        )[0]
        self.assertEqual(check.state, "text")

    def test_numeric_evidence_cannot_match_part_of_another_quantity(self) -> None:
        self.assertTrue(includes_literal("现价56元", "56"))
        self.assertFalse(includes_literal("现价56元", "6"))
        self.assertFalse(includes_literal("净重4.2克", "2"))

    def test_transcribed_caption_does_not_prove_that_the_crop_contains_it(self) -> None:
        obs = self.original.model_copy(update={"location": "题干及插图气泡"})
        base = Match(item=1, state="text", node="n1", evidence="净重42克", figure_node="n1")

        def result(reading: str) -> str:
            return compare_page(
                uuid4(),
                1,
                self.page_id,
                PageOutline(nodes=[self.node]),
                PageInventory(items=[obs]),
                PageComparison(matches=[base.model_copy(update={"crop_reading": reading})]),
            )[0].state

        self.assertEqual(result("气泡里只能读到净重"), "unchecked")
        self.assertEqual(result("净重42克"), "text")

    def test_a_heading_does_not_prove_an_open_response_requirement(self) -> None:
        obs = self.original.model_copy(
            update={"form": "figure", "fact": "提出自己的问题，空白框用来记录。"}
        )
        heading = self.node.model_copy(update={"kind": "group", "text": "我的提问"})
        report = PageComparison.model_validate(
            {
                "matches": [
                    {
                        "item": 1,
                        "state": "layout",
                        "node": "n1",
                        "evidence": "有标题",
                        "proofs": [{"node": "n1", "quote": "我的提问"}],
                    }
                ]
            }
        )
        self.assertEqual(
            compare_page(
                uuid4(),
                1,
                self.page_id,
                PageOutline(nodes=[heading]),
                PageInventory(items=[obs]),
                report,
            )[0].state,
            "unchecked",
        )

    def test_editing_the_child_invalidates_a_shared_proof(self) -> None:
        node = ContentNode(
            node_id=uuid4(),
            parent_id=None,
            node_kind="exercise",
            sibling_order=1,
            content={"text": "画路线"},
            covered_page_ids=[self.page_id],
        )
        child = node.model_copy(update={"node_id": uuid4(), "parent_id": node.node_id})
        check = compare_page(
            uuid4(),
            1,
            self.page_id,
            PageOutline(nodes=[self.node]),
            PageInventory(items=[self.original]),
            PageComparison(matches=[]),
        )[0]
        check = check.model_copy(
            update={"state": "text", "node_id": node.node_id, "support_node_ids": [child.node_id]}
        )
        updated = after_node_edit([check], [node, child], [node])
        assert updated
        self.assertEqual(updated[0].state, "unchecked")

    def setUp(self) -> None:
        self.page_id = uuid4()
        self.original = SourceObservation(
            subject="第 1 题", location="右侧标注", fact="净重 42 克", form="text", literals=["42"]
        )
        self.node = OutlineItem(
            key="n1",
            parent="book",
            kind="exercise",
            text="净重42克",
            pages=[1],
            order=1,
            source_box=[10, 20, 400, 300],
        )

    def test_every_source_item_survives_missing_and_unsupported_matches(self) -> None:
        original = PageInventory(
            items=[self.original] * 7
            + [
                self.original.model_copy(
                    update={"form": "figure", "figure_box": [10, 20, 400, 300]}
                )
            ]
        )

        def match(i: int, state: str, evidence: str, node: str | None = "n1") -> Match:
            return Match.model_validate(dict(item=i, state=state, node=node, evidence=evidence))

        comparison = PageComparison(
            matches=[
                match(1, "text", "净重42克"),
                match(2, "figure", "价签可读"),
                match(3, "text", "图中有42"),
                match(4, "missing", "整题未找到", None),
                match(5, "text", "净重42克", "other"),
                match(6, "text", "净重42克"),
                match(6, "figure", "标注可见"),
                match(8, "figure", "可见完整分组图"),
            ]
        )
        values = compare_page(
            uuid4(), 1, self.page_id, PageOutline(nodes=[self.node]), original, comparison
        )
        self.assertEqual(
            [v.state for v in values],
            [
                "text",
                "image_only",
                "unchecked",
                "missing",
                "unchecked",
                "unchecked",
                "unchecked",
                "figure",
            ],
        )
        self.assertIsNone(values[3].node_id)
        self.assertTrue(all(v.page_id == self.page_id for v in values))

    def test_decoration_requires_independent_visible_evidence(self) -> None:
        # 第 5 页：原页清单连同展示者一起框选，实际节点仅保留板书。
        board = "4÷2=4×1/2"
        obs = SourceObservation(
            subject="板书和男孩",
            location="左下",
            fact=board,
            form="figure",
            literals=[board],
            figure_box=[170, 760, 530, 930],
        )
        page = PageOutline(
            nodes=[self.node.model_copy(update={"source_box": [249, 748, 535, 927]})]
        )
        adjustment = dict(
            item=1,
            node="n1",
            box=[248, 760, 529, 927],
            omitted="左侧展示者",
            reason="遮住展示者不影响板书推导",
            quote=board,
        )

        def check(
            fixes: list[object], visible: str = board, cut: str = ""
        ) -> tuple[str, list[int] | None]:
            report = PageComparison.model_validate(
                dict(
                    matches=[dict(item=1, node="n1", state="figure", evidence="板书完整")],
                    adjustments=fixes,
                )
            )
            readings = CropReadings.model_validate(
                dict(items=[dict(node="n1", visible=visible, cut_off=cut)])
            )
            row = compare_page(
                uuid4(), 1, self.page_id, page, PageInventory(items=[obs]), report, readings
            )[0]
            return row.state, row.figure_box

        pending = ("unchecked", obs.figure_box)
        self.assertEqual(check([]), pending)
        self.assertEqual(check([adjustment]), ("figure", [248, 760, 529, 927]))
        self.assertEqual(check([adjustment], cut="气泡被截断"), pending)
        self.assertEqual(check([adjustment], visible="空白"), pending)
        self.assertEqual(check([adjustment, adjustment]), pending)
        for change in [
            dict(node="n2"),
            dict(box=[180, 760, 530, 927]),
            dict(box=[400, 760, 390, 927]),
            dict(box=[249, 760, 540, 927]),
            dict(reason=" "),
        ]:
            self.assertEqual(check([{**adjustment, **change}])[0], "unchecked")
        obs.literals.append("5.2 km")
        self.assertEqual(check([adjustment]), pending)

    def test_isolate_one_bad_reading_even_if_comparison_passes(self) -> None:
        nodes = [self.node.model_copy(update={"key": f"n{i}", "order": i}) for i in range(1, 6)]
        page = PageOutline(nodes=nodes)
        obs = self.original.model_copy(
            update={"form": "figure", "figure_box": self.node.source_box}
        )
        inventory = PageInventory(items=[obs] * 5)
        report = PageComparison(
            matches=[
                Match(item=i, state="figure", node=n.key, evidence="完整")
                for i, n in enumerate(nodes, 1)
            ]
        )
        good = [dict(node=n.key, visible="净重42克", cut_off="") for n in nodes]
        for bad in [
            [],
            [good[2], good[2]],
            [good[2], dict(good[2], visible="99")],
            [{"node": "n3"}],
            [dict(good[2], cut_off="标注不全")],
            [dict(good[2], visible=" ")],
        ]:
            readings = CropReadings.model_validate(
                dict(items=list(reversed(good[:2] + bad + good[3:])))
            )
            checks = compare_page(uuid4(), 1, self.page_id, page, inventory, report, readings)
            self.assertEqual(
                [c.state for c in checks], ["figure", "figure", "unchecked", "figure", "figure"]
            )
            with self.assertRaises(RequestError):
                require_source_review(checks)

    def test_crop_tolerance_does_not_override_truncation(self) -> None:
        obs = self.original.model_copy(
            update={"form": "figure", "figure_box": self.node.source_box}
        )
        report = PageComparison(matches=[Match(item=1, state="figure", node="n1", evidence="完整")])
        for delta, cut, state in [
            (11, "", "figure"),
            (12, "", "figure"),
            (13, "", "unchecked"),
            (1, "标注", "unchecked"),
        ]:
            node = self.node.model_copy(update={"source_box": [10 + delta, 20, 400, 300]})
            readings = CropReadings.model_validate(
                dict(items=[dict(node="n1", visible="净重42克", cut_off=cut)])
            )
            checks = compare_page(
                uuid4(),
                1,
                self.page_id,
                PageOutline(nodes=[node]),
                PageInventory(items=[obs]),
                report,
                readings,
            )
            self.assertEqual(checks[0].state, state)

    def test_right_hand_fragment_cannot_confirm_a_whole_series(self) -> None:
        inventory = PageInventory(
            items=[
                self.original.model_copy(
                    update={"form": "figure", "figure_box": [10, 20, 400, 300]}
                )
            ]
        )

        page = PageOutline(nodes=[self.node.model_copy(update={"source_box": [180, 20, 400, 300]})])
        report = PageComparison(
            matches=[Match(item=1, state="figure", node="n1", evidence="三幅图")]
        )
        self.assertEqual(
            compare_page(uuid4(), 1, self.page_id, page, inventory, report)[0].state, "unchecked"
        )

    def test_a_complete_diagram_can_have_a_wrong_caption(self) -> None:
        node = self.node.model_copy(update={"text": "矩形已有五个格，其中两份涂色。"})
        obs = self.original.model_copy(update={"form": "figure", "figure_box": node.source_box})
        report = PageComparison(
            matches=[
                Match(
                    item=1,
                    node=node.key,
                    state="figure",
                    evidence="矩形完整。",
                    crop_reading="格子同色",
                )
            ]
        )
        clips = CropReadings.model_validate(
            {"items": [{"node": node.key, "visible": "五格同色", "cut_off": ""}]}
        )
        check = compare_page(
            uuid4(),
            1,
            self.page_id,
            PageOutline(nodes=[node]),
            PageInventory(items=[obs]),
            report,
            clips,
        )[0]
        self.assertEqual(check.state, "conflict")
        self.assertIn("两份涂色", check.evidence)

    def test_blank_answer_line_does_not_require_a_picture_but_drawing_grid_does(self) -> None:
        node = self.node.model_copy(update={"kind": "subquestion", "text": "答：________。"})
        obs = self.original.model_copy(update={"form": "figure", "fact": "答：及一条横线。"})
        report = PageComparison(
            matches=[Match(item=1, node=node.key, state="figure", evidence="有作答处。")]
        )
        checked = compare_page(
            uuid4(), 1, self.page_id, PageOutline(nodes=[node]), PageInventory(items=[obs]), report
        )[0]
        self.assertEqual(checked.state, "text")
        obs = obs.model_copy(update={"fact": "答：需要在方格底图画出路线。"})
        self.assertEqual(
            compare_page(
                uuid4(),
                1,
                self.page_id,
                PageOutline(nodes=[node]),
                PageInventory(items=[obs]),
                report,
            )[0].state,
            "unchecked",
        )

    def test_printed_folio_uses_page_metadata_and_unrelated_questions_stay_unchecked(self) -> None:
        folio = self.original.model_copy(update={"subject": "页码 · 7", "fact": "本页页码为7。"})
        question = folio.model_copy(update={"subject": "第2题 · 页码"})
        page = PageOutline(nodes=[self.node], printed_pages={"1": "7"})
        values = compare_page(
            uuid4(),
            1,
            self.page_id,
            page,
            PageInventory(items=[folio, question]),
            PageComparison(matches=[]),
        )
        self.assertEqual([c.state for c in values], ["text", "unchecked"])

    def test_edit_invalidates_evidence_and_correction_must_belong_to_page(self) -> None:
        check = compare_page(
            uuid4(),
            1,
            self.page_id,
            PageOutline(nodes=[self.node]),
            PageInventory(items=[self.original]),
            PageComparison(matches=[]),
        )[0]
        node = ContentNode(
            node_id=uuid4(),
            parent_id=None,
            node_kind="exercise",
            sibling_order=1,
            content={"text": "净重42克"},
            covered_page_ids=[self.page_id],
        )
        now = datetime.now(UTC)
        with self.assertRaises(RequestError):
            decide_check([check], check.key, "resolved", uuid4(), [node], "admin", now)
        done = decide_check([check], check.key, "resolved", node.node_id, [node], "admin", now)
        self.assertEqual(done[0].resolution, "resolved")
        deleted = after_node_edit(done, [node], [])
        assert deleted
        self.assertIsNone(deleted[0].node_id)
        self.assertIsNone(deleted[0].resolution)
        self.assertIsNone(after_node_edit(None, [node], []))
