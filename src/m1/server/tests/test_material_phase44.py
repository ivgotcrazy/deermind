"""教材原题的用途分流和整题核验提示。"""

from io import BytesIO
from unittest import TestCase
from unittest.mock import patch
from uuid import uuid4

from deermind.infrastructure.files.originals import touches_crop_edge
from deermind.infrastructure.files.page_ink import numbered_sheets
from deermind.product.materials.question_reading import (
    QuestionOutcome,
    QuestionReading,
    lecture_only,
    review_changes,
)
from deermind.spaces.domain.item_bank.public import BankItemContent, TextbookOrigin
from PIL import Image


class ReadingTests(TestCase):
    def test_canvas_edge_hint(self) -> None:
        with Image.new("L", (32, 20), 255) as im:
            for x, expected in [(6, False), (0, True), (31, True)]:
                for y in (5, 6, 7):
                    im.putpixel((x, y), 90)
                data = BytesIO()
                im.save(data, "PNG")
                self.assertEqual(touches_crop_edge(data.getvalue()), expected)
                for y in (5, 6, 7):
                    im.putpixel((x, y), 255)

    def test_discussion_needs_both_reads_and_whole_source(self) -> None:
        root = uuid4()
        source = TextbookOrigin(
            kind="textbook",
            tree_id=uuid4(),
            page_ids=[uuid4()],
            node_ids=[root],
            question_node_id=root,
        )
        for text, expected in [
            ("与同伴交流。", True),
            ("说一说。", True),
            ("解释为什么。", False),
            ("算一算，说一说。", False),
            ("看看这道题。", False),
        ]:
            item = BankItemContent(source=source, title="练一练", statement=text)
            row = QuestionOutcome(question=None, discussion_node=str(root), discussion_quote=text)
            self.assertEqual(lecture_only(item, row, row), expected)
            self.assertFalse(
                lecture_only(item, row, row.model_copy(update={"discussion_node": "n2"}))
            )
            self.assertFalse(
                lecture_only(item.model_copy(update={"statement": text + "4/5÷2"}), row, row)
            )
        with self.assertRaises(ValueError):
            QuestionOutcome(question=None, discussion_node=None, discussion_quote=None)

    def test_only_meaningful_changes_warn(self) -> None:
        unit = dict(
            prompt="4/5 的一半？",
            responses=[dict(key="r1", kind="free")],
            answer_key={},
            answer="2/5",
            draw=True,
            needs_picture=True,
            basis="均分",
            solutions=["画图"],
            from_book=False,
        )
        pic = dict(page=1, unit=1, usage="canvas", description="纸", box=[20, 20, 120, 220])
        first = QuestionReading.model_validate(
            dict(units=[unit, unit], stem="", pictures=[pic], issues=[])
        )
        edit = first.units[0].model_copy(update={"prompt": "润色", "solutions": ["另一解法"]})
        self.assertFalse(review_changes(first, first.model_copy(update={"units": [edit, edit]})))
        self.assertIn("小问", review_changes(first, first.model_copy(update={"units": [edit]})))
        for changes in [{"unit": 2}, {"box": [20, 20, 125, 220]}]:
            change = first.pictures[0].model_copy(update=changes)
            self.assertIn(
                "配图", review_changes(first, first.model_copy(update={"pictures": [change]}))
            )

        def keys(value: bool | list[str]) -> QuestionReading:
            return first.model_copy(
                update={"units": [edit.model_copy(update={"answer_key": {"r1": value}})]}
            )

        self.assertFalse(review_changes(keys(["A", "B"]), keys(["B", "A"])))
        self.assertIn("客观答案", review_changes(keys(True), keys(False)))

    def test_numbered_sheets_cover_dense_page_once(self) -> None:
        with patch(
            "deermind.infrastructure.files.page_ink.figure_contact_sheet", return_value=b"jpg"
        ) as make:
            entries = [(f"n{i}", [1, 2, 3, 4]) for i in range(41)]
            self.assertEqual(len(numbered_sheets(b"source", entries)), 3)
            self.assertEqual(
                [n for call in make.call_args_list for n in call.args[2]], [k for k, _ in entries]
            )
