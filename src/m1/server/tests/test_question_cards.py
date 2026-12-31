"""整题不能漏问、复制设问或把私有资料传给学生。"""

import unittest
from uuid import uuid4

from deermind.abstractions.encoding import canonical_json
from deermind.bootstrap.evaluation_operation import question_images
from deermind.bootstrap.question_images import feedback_material, unpack_feedback
from deermind.entrypoints.api.course_items import PictureRegion
from deermind.product.materials.question_reading import QuestionReading, normalized
from deermind.spaces.domain.item_bank.public import BankItemContent
from pydantic import ValidationError


def ink_answer() -> dict[str, object]:
    return {
        "parts": [
            {
                "unit_key": "q",
                "responses": [
                    {
                        "key": "r1",
                        "value": [
                            {"type": "ink", "picture_index": 0, "strokes": [[[2, 2], [3, 5]]]}
                        ],
                    }
                ],
            }
        ]
    }


class QuestionCardTests(unittest.TestCase):
    def item(self, **patch: object) -> BankItemContent:
        raw = {
            "title": "身高",
            "source": {"kind": "manual"},
            "statement": "聪聪身高150厘米。",
            "units": [
                {
                    "key": "a",
                    "prompt": "妈妈身高？",
                    "responses": [{"key": "r1", "kind": "free"}],
                    "answer_basis": "160厘米",
                },
                {
                    "key": "b",
                    "prompt": "爸爸身高？",
                    "responses": [{"key": "r1", "kind": "free"}],
                    "answer_basis": "180厘米",
                },
            ],
            **patch,
        }

        return BankItemContent.model_validate(raw)

    def test_whole_card_and_private_fields(self) -> None:
        item = self.item()
        card = item.card()
        self.assertEqual([u.key for u in card.questions], ["a", "b"])
        self.assertEqual(card.model_dump_json().count("爸爸身高"), 1)
        self.assertNotIn("180厘米", card.model_dump_json())

    def test_unavailable_picture_and_duplicate_text(self) -> None:
        self.assertFalse(self.item(statement="下图所示。").text_presentable())
        with self.assertRaises(ValidationError):
            self.item(statement="聪聪身高150厘米。妈妈身高？爸爸身高？", structured=True)

    def test_circular_or_dangling_questions(self) -> None:
        for target in ["a", "b", "missing"]:
            with self.assertRaises(ValidationError):
                self.item(
                    units=[
                        {"key": "a", "prompt": "甲", "depends_on": [target]},
                        {"key": "b", "prompt": "乙", "depends_on": ["a"]},
                    ]
                )

    def test_submission_uses_ink_without_base64_in_prompt(self) -> None:
        card = self.item(
            units=[
                {
                    "key": "q",
                    "draw": True,
                    "responses": [{"key": "r1", "kind": "free"}],
                    "prompt": "请画图",
                }
            ]
        ).card()
        data = {
            "materials": [
                {"role": "answer", "content": ink_answer()},
                {
                    "role": "question",
                    "content": {
                        "method_conditions": {"question_card": card.model_dump(mode="json")}
                    },
                },
            ]
        }
        prompt, pictures = question_images(canonical_json(data))
        self.assertEqual(len(pictures), 1)
        self.assertTrue(pictures[0][1].startswith("/9j/"))
        self.assertNotIn(pictures[0][1], prompt)

    def test_ink_keeps_words_and_material_number_when_answer_follows_question(self) -> None:
        card = self.item(
            units=[
                {
                    "key": "q",
                    "draw": True,
                    "responses": [{"key": "r1", "kind": "free"}],
                    "prompt": "画一画",
                }
            ]
        ).card()
        data = {
            "materials": [
                {
                    "role": "question",
                    "content": {
                        "method_conditions": {"question_card": card.model_dump(mode="json")}
                    },
                },
                {"role": "answer", "content": {"text": "56÷0.8=70元", **ink_answer()}},
            ]
        }
        prompt, pictures = question_images(canonical_json(data))
        self.assertEqual(len(pictures), 1)
        self.assertNotIn("60,400", prompt)
        self.assertIn("56÷0.8=70元", prompt)
        self.assertIn("【作图】1", prompt)
        self.assertIn('"material_number":2', prompt)

    def test_feedback_receives_large_image_separately_from_student_words(self) -> None:
        card = self.item().card().model_dump(mode="json")
        jpeg = "/9j/" + "A" * 100000
        card["pictures"] = [{"jpeg": jpeg, "usage": "required"}]
        header = canonical_json({"mode": "answer_feedback", "question": {"card": card}})
        tail = "\n本轮输入（JSON）\n" + canonical_json({"text": "160厘米"})
        context, images = unpack_feedback(feedback_material(header + tail))
        self.assertEqual(images, [("公共材料", jpeg)])
        self.assertNotIn(jpeg, context)
        self.assertTrue(context.endswith(tail))
        self.assertIn("妈妈身高", context)
        self.assertEqual(unpack_feedback(header + tail), (header + tail, []))

    def test_crop_accepts_json_uuid_and_rejects_foreign_formats(self) -> None:
        data = {"tree_id": str(uuid4()), "page_id": str(uuid4()), "box": [0, 0, 100, 300]}
        self.assertEqual(PictureRegion.model_validate(data).box, data["box"])
        with self.assertRaises(ValidationError):
            PictureRegion.model_validate({**data, "page_id": "wrong"})

    def test_drawing_and_calculation_can_be_one_goal(self) -> None:
        common: dict[str, object] = {
            "needs_picture": True,
            "responses": [{"key": "r1", "kind": "free"}],
            "answer_key": {},
            "solutions": ["解法"],
            "basis": "判据",
            "from_book": False,
            "answer": "结果",
        }
        reading = QuestionReading.model_validate(
            {
                "stem": "求原价是多少？",
                "units": [
                    {**common, "prompt": "画一画，想一想。", "draw": True},
                    {**common, "prompt": "列式计算。", "draw": False},
                ],
                "pictures": [],
                "issues": [],
            }
        )
        self.assertEqual(len(normalized(reading).units), 1)
        self.assertTrue(normalized(reading).units[0].draw)
