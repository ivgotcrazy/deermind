"""学生作答照片的原件检查及模型副本。"""

from io import BytesIO

from PIL import Image, ImageOps


def inspect_photo(data: bytes, media: str) -> None:
    try:
        with Image.open(BytesIO(data), formats=["JPEG", "PNG"]) as image:
            if (
                Image.MIME.get(image.format or "") != media
                or image.width * image.height > 24_000_000
                or getattr(image, "n_frames", 1) != 1
            ):
                raise ValueError("照片格式或尺寸不符合要求。")
            image.verify()
        with Image.open(BytesIO(data), formats=["JPEG", "PNG"]) as image:
            image.load()
    except (OSError, SyntaxError, Image.DecompressionBombError) as exc:
        raise ValueError("照片损坏或不能识别。") from exc


def for_model(data: bytes, box: list[int] | None = None) -> bytes:
    """控制六张照片随活动发送的大小，保留原件供学生回看。"""
    with Image.open(BytesIO(data), formats=["JPEG", "PNG"]) as original:
        image = ImageOps.exif_transpose(original).convert("RGB")
    if box is not None:
        x, y, r, b = box
        if not 0 <= x < r <= 1000 or not 0 <= y < b <= 1000:
            raise ValueError("教材选区无效。")
        w, h = image.size
        image = image.crop(
            (x * w // 1000, y * h // 1000, (r * w + 999) // 1000, (b * h + 999) // 1000)
        )
    for size in (1536, 1200, 960, 720, 480, 320):
        image.thumbnail((size, size))
        output = BytesIO()
        image.save(output, "JPEG", quality=80)
        if output.tell() <= 150000:
            return output.getvalue()
    raise ValueError("无法生成照片预览。")
