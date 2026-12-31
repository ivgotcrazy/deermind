"""同一条学生消息只携带一份明确材料，选区按教材原图定位。"""

import unittest
from io import BytesIO
from uuid import uuid4

from deermind.infrastructure.files.answer_pictures import for_model
from deermind.spaces.interaction.public import (
    LearningInputCommand,
    PageReference,
    PrepareDetectionCommand,
    StudentInput,
)
from PIL import Image
from pydantic import ValidationError


class StudyReferenceTests(unittest.TestCase):
    def command(self, **values: object) -> LearningInputCommand:
        return LearningInputCommand.model_validate(
            {
                "request_id": str(uuid4()),
                "entry": "home",
                "expected_path_revision": 0,
                "input": {"text": "这一步为什么可以？", "attachment_refs": [], "explicit_refs": []},
                **values,
            }
        )

    def test_conflicting_and_detached_actions(self) -> None:
        ref = {"kind": "mistake", "entry_id": str(uuid4()), "revision": "0" * 64}
        legacy = {**ref, "action": "practice"}
        del legacy["kind"]
        with self.assertRaises(ValidationError):
            self.command(reference=ref, mistake=legacy)
        with self.assertRaises(ValidationError):
            self.command(intent="practice")
        with self.assertRaises(ValidationError):
            self.command(reference=ref, intent="detect")
        source = self.command(mistake=legacy).student_input()
        self.assertEqual(source.intent, "practice")
        self.assertIsNone(self.command(reference=ref).student_input().intent)
        self.assertEqual(source.reference, self.command(reference=ref).student_input().reference)

    def test_ability_version_and_aspect_round_trip(self) -> None:
        ref = {
            "kind": "ability",
            "item_id": str(uuid4()),
            "aspect": "understanding",
            "task_ref": {"kind": "task", "object_id": str(uuid4()), "version": 3},
        }
        source = self.command(reference=ref, intent="explain").student_input()
        self.assertEqual(StudentInput.model_validate_json(source.model_dump_json()), source)
        with self.assertRaises(ValidationError):
            self.command(reference={**ref, "aspect": "retention"})
        with self.assertRaises(ValidationError):
            self.command(reference={**ref, "aspect": None}, intent="retest")

    def test_scope_and_purpose_are_separate(self) -> None:
        task = str(uuid4())
        target = {"goal_item_id": task, "target_basis_id": str(uuid4()), "request_id": str(uuid4())}
        valid = PrepareDetectionCommand.model_validate({**target, "aspect_code": "understanding"})
        self.assertEqual(valid.purpose, "test")
        for command in [
            {**target, "chapter_ids": [str(uuid4())]},
            {**target, "goal_item_ids": [task]},
            {**target, "purpose": "retest"},
            {**target, "aspect_code": "retention"},
            {**target, "target_basis_id": None},
            {**target, "goal_item_id": None, "aspect_code": "understanding"},
        ]:
            with self.assertRaises(ValidationError):
                PrepareDetectionCommand.model_validate(command)

    def test_page_crop_boundaries(self) -> None:
        values = {"kind": "page", "tree_id": str(uuid4()), "page_id": str(uuid4())}
        for box in ([1, 1, 1, 2], [-1, 1, 2, 3], [1, 2, 3, 1001], [1, 2, 3], [0, 4, 10, 3]):
            with self.assertRaises(ValidationError):
                PageReference.model_validate({**values, "box": box})
        data = BytesIO()
        with Image.new("RGB", (200, 100), "white") as image:
            image.paste("black", (100, 0, 200, 100))
            image.save(data, "PNG")
        for box, color in (([0, 0, 500, 1000], 255), ([500, 0, 1000, 1000], 0)):
            ref = self.command(entry="reading", reference={**values, "box": box}).reference
            assert isinstance(ref, PageReference)
            with Image.open(BytesIO(for_model(data.getvalue(), ref.box))) as part:
                self.assertEqual(part.size, (100, 100))
                self.assertEqual(part.getpixel((50, 50)), (color, color, color))
