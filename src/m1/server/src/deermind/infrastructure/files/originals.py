"""验证教材原件的格式与页数，调用者在有限的文件检查任务内运行。"""

from collections.abc import Callable
from contextlib import closing
from io import BytesIO
from math import isfinite
from threading import Lock
from typing import BinaryIO, cast

# 该发布包含原生运行库，尚未提供类型标记。此文件是窄适配边界。
import pypdfium2 as pdfium  # pyright: ignore[reportMissingTypeStubs]
from PIL import Image, ImageDraw, ImageFont

# PDFium 的进程内调用不能并发。图像解码也共用一个槽位，限制峰值内存。
_DECODER = Lock()
MAX_PAGES = 600
MAX_PIXELS = 40_000_000


def with_page_rulers(data: bytes) -> bytes:
    """在送模副本的页外标注原页千分坐标，题图选区可直接映回未加标记的原件。"""
    with Image.open(BytesIO(data)) as original, BytesIO() as output:
        width, height = original.size
        margin = 48
        canvas = Image.new("RGB", (width + 2 * margin, height + 2 * margin), "#eef3f7")
        canvas.paste(original, (margin, margin))
        draw = ImageDraw.Draw(canvas)
        font = ImageFont.load_default(size=15)
        # 稀疏的十字把页外刻度投到页内，四张无标记的放大图仍保留原始笔画。
        for xx in range(50, 1000, 50):
            for yy in range(50, 1000, 50):
                x = margin + round(xx * width / 1000)
                y = margin + round(yy * height / 1000)
                draw.line((x - 3, y, x + 3, y), fill="#879fb6")
                draw.line((x, y - 3, x, y + 3), fill="#879fb6")
        for value in range(0, 1001, 25):
            x = margin + round(value * width / 1000)
            y = margin + round(value * height / 1000)
            for edge, sign in ((margin, -1), (margin + height, 1)):
                draw.line((x, edge, x, edge + sign * 6), fill="black")
                if value % 50 == 0:
                    draw.text(
                        (x, edge + sign * 19), str(value), font=font, anchor="mm", fill="black"
                    )
            for edge, sign in ((margin, -1), (margin + width, 1)):
                draw.line((edge, y, edge + sign * 6, y), fill="black")
                if value % 50 == 0:
                    draw.text(
                        (edge + sign * 25, y), str(value), font=font, anchor="mm", fill="black"
                    )
        canvas.save(output, "JPEG", quality=94)
        return output.getvalue()


def page_detail_views(data: bytes) -> list[bytes]:
    """四个相互重叠的局部视图供辨读小字和分数，坐标引用仍以完整原页为准。"""
    views: list[bytes] = []
    with Image.open(BytesIO(data)) as page:
        width, height = page.size
        for y in (0, 2):
            for x in (0, 2):
                box = (
                    width * x // 5,
                    height * y // 5,
                    max(1, width * (x + 3) // 5),
                    max(1, height * (y + 3) // 5),
                )
                with page.crop(box) as detail, BytesIO() as output:
                    detail.save(output, "JPEG", quality=95)
                    views.append(output.getvalue())
    return views


def inspect_original(source: BinaryIO, media_type: str) -> int:
    """按真实解析结果返回文件内页数；非法或无法解码的文件拒绝。"""
    source.seek(0)
    try:
        with _DECODER:
            if media_type == "application/pdf":
                # PDF 按页数校验，页数即对外记录的文件页号。
                with pdfium.PdfDocument(source, autoclose=False) as document:
                    count = len(document)
                    if not 1 <= count <= MAX_PAGES:
                        # 页数超出支持上限，拒绝收录。
                        raise ValueError("PDF page count exceeds the supported range")
                    return count
            with Image.open(
                source, formats=["PNG" if media_type == "image/png" else "JPEG"]
            ) as image:
                if image.width * image.height > MAX_PIXELS or getattr(image, "is_animated", False):
                    # 像素总量超限或为动图，不纳入教材原件。
                    raise ValueError("Image dimensions or frame count is not supported")
                image.verify()
            source.seek(0)
            with Image.open(source) as image:
                image.load()
            return 1
    except (OSError, SyntaxError, Image.DecompressionBombError, pdfium.PdfiumError) as error:
        # 解码异常统一收敛为"无法按声明格式解析"。
        raise ValueError("Original cannot be decoded as the declared format") from error
    finally:
        # 校验结束后指针复位，便于后续复用同一流。
        source.seek(0)


def render_original_page(source: BinaryIO, media_type: str, file_page: int) -> bytes:
    """按文件内页号制作有界模型用页图，原件留在不可变存储中。"""
    if not 1 <= file_page <= MAX_PAGES:
        # 页号越界，拒绝渲染。
        raise ValueError("Unknown original page")
    limit = 1800
    source.seek(0)
    with _DECODER, BytesIO() as output:
        if media_type == "application/pdf":
            with pdfium.PdfDocument(source, autoclose=False) as document:
                if file_page > len(document):
                    # 请求页号超出 PDF 实际页数。
                    raise ValueError("Unknown PDF page")
                with closing(document[file_page - 1]) as page:
                    longest = max(page.get_size())
                    if not isfinite(longest) or longest <= 0:
                        # 页面尺寸非有限正值，无法按比例缩放渲染。
                        raise ValueError("Invalid PDF page dimensions")
                    # PDFium 的 Python 包装没有 render/to_pil 的返回类型标记。
                    scale = min(3.0, limit / longest)
                    render = cast(
                        Callable[..., pdfium.PdfBitmap],
                        page.render,  # pyright: ignore[reportUnknownMemberType]
                    )
                    bitmap = render(scale=scale)
                    with closing(bitmap):
                        image = bitmap.to_pil()
                        image.convert("RGB").save(output, "JPEG", quality=92)
        else:
            if file_page != 1 or media_type not in {"image/jpeg", "image/png"}:
                # 静态图只有第 1 页，且类型必须在白名单内。
                raise ValueError("Unknown image page")
            with Image.open(source) as image:
                if image.width * image.height > MAX_PIXELS:
                    # 像素总量超限，缩图前先拦截。
                    raise ValueError("Image dimensions exceed the resource limit")
                image.thumbnail((limit, limit))
                image.convert("RGB").save(output, "JPEG", quality=92)
        return output.getvalue()


def question_crop(data: bytes, box: list[int]) -> bytes:
    """只重新编码题图像素，不能把带答案的整页交给浏览器裁切。"""
    with Image.open(BytesIO(data)) as page:
        x, y, r, b = box
        if not (0 <= x < r <= 1000 and 0 <= y < b <= 1000) or (r - x) * (b - y) > 800000:
            return b""
        w, h = page.size
        with page.crop(
            (x * w // 1000, y * h // 1000, (r * w + 999) // 1000, (b * h + 999) // 1000)
        ) as part:
            for size in (960, 640, 400):
                part.thumbnail((size, size))
                with BytesIO() as out:
                    part.convert("RGB").save(out, "JPEG", quality=93)
                    if out.tell() <= 110000:
                        return out.getvalue()
    return b""


def touches_crop_edge(data: bytes) -> bool:
    """只提示管理员检查贴边墨迹，不据此推断图形残缺。"""
    with Image.open(BytesIO(data)) as image:
        w, h = image.size
        for box in [(0, 0, 1, h), (w - 1, 0, w, h), (0, 0, w, 1), (0, h - 1, w, h)]:
            if sum(image.crop(box).convert("L").histogram()[:200]) >= 2:
                return True
    return False


def marked_question(base: bytes, strokes: str) -> bytes:
    """按题卡归一坐标还原笔迹，模型直接核对作答后的底图。"""
    if base:
        with Image.open(BytesIO(base)) as source:
            canvas = source.convert("RGB")
    else:
        canvas = Image.new("RGB", (800, 400), "white")
    with canvas, BytesIO() as out:
        w, h = canvas.size
        draw = ImageDraw.Draw(canvas)
        for stroke in strokes.split(";"):
            points: list[tuple[float, float]] = []
            for pair in stroke.split():
                x, y = map(int, pair.split(","))
                if not (0 <= x <= 999 and 0 <= y <= 999):
                    raise ValueError("作图坐标越界")
                points.append((x * (w - 1) / 999, y * (h - 1) / 999))
            if len(points) >= 2:
                draw.line(points, fill="#087360", width=max(2, w // 220))
        canvas.save(out, "JPEG", quality=94)
        return out.getvalue()
