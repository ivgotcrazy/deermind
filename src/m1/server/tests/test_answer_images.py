"""提交图片的真实格式和像素边界。"""

from io import BytesIO
from unittest import TestCase

from deermind.infrastructure.files.answer_pictures import for_model, inspect_photo
from PIL import Image


class PictureTests(TestCase):
    def test_validate(self) -> None:
        buf = BytesIO()
        Image.new("RGB", (120, 80)).save(buf, "PNG")
        original = buf.getvalue()
        inspect_photo(original, "image/png")
        for invalid, media in (
            (original, "image/jpeg"),
            (b"invalid", "image/png"),
            (original[:44], "image/png"),
        ):
            with self.assertRaises(ValueError):
                inspect_photo(invalid, media)
        picture = for_model(original)
        self.assertTrue(picture.startswith(b"\xff\xd8"))
        self.assertLessEqual(len(picture), 150000)

    def test_reject_oversize(self) -> None:
        buf = BytesIO()
        Image.new("1", (6000, 4001)).save(buf, "PNG")
        with self.assertRaises(ValueError):
            inspect_photo(buf.getvalue(), "image/png")
