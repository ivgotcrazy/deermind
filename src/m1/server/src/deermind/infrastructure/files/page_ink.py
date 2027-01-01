"""从原页前景连通区域找出实际边界，供模型定位题图、表格、板书。"""

import re
from io import BytesIO

from PIL import Image, ImageChops, ImageDraw, ImageFont


def include_margin_labels(data: bytes, boxes: list[list[int]]) -> list[list[int]]:
    """沿原件的留白收边，保留图框外紧邻的分子、分母及单位标注。"""
    with Image.open(BytesIO(data)) as source:
        source.thumbnail((1000, 1500))
        red, green, blue = source.convert("RGB").split()
        channel = ImageChops.darker(red, ImageChops.darker(green, blue))
        mask = channel.tobytes().translate(bytes([255] * 188 + [0] * 68))
        foreground = Image.frombytes("L", channel.size, mask)
    w, h = foreground.size
    gap = max(5, round(h * 0.009))
    limit = max(gap, round(h * 0.055))
    result: list[list[int]] = []
    for a, b, c, d in boxes:
        left, top, right, bottom = (
            a * w // 1000,
            b * h // 1000,
            min(w, (c * w + 999) // 1000),
            min(h, (d * h + 999) // 1000),
        )
        if right <= left or bottom <= top:
            result.append([a, b, c, d])
            continue
        _, rows = foreground.crop((left, 0, right, h)).getprojection()

        def reach(edge: int, direction: int, rows: list[int]) -> int:
            blank = 0
            last = edge
            for step in range(1, limit + 1):
                pos = edge + direction * step
                if not 0 <= pos < h:
                    break
                if rows[pos]:
                    last = pos
                    blank = 0
                else:
                    blank += 1
                    if blank >= gap:
                        break
            return last

        y0 = max(0, reach(top, -1, rows) - 2)
        y1 = min(h, reach(bottom - 1, 1, rows) + 3)
        result.append([a, min(b, y0 * 1000 // h), c, max(d, (y1 * 1000 + h - 1) // h)])
    return result


def include_side_captions(data: bytes, boxes: list[list[int]]) -> list[list[int]]:
    """有气泡条件的题图沿左右边缘延至同一行的留白，保持上下边界以免串入下一题。"""
    with Image.open(BytesIO(data)) as image:
        image.thumbnail((1000, 1500))
        pixels = image.convert("L").tobytes().translate(bytes([255] * 205 + [0] * 51))
        mask = Image.frombytes("L", image.size, pixels)
    w, h = mask.size
    result: list[list[int]] = []
    gap = max(5, round(w * 0.012))
    for left, top, right, bottom in boxes:
        # 取框的内部横带，排除题号、下一行文字或贴边的表格线。
        inset = (bottom - top) // 10
        columns, _ = mask.crop(
            (
                0,
                (top + inset) * h // 1000,
                w,
                max((top + inset) * h // 1000 + 1, (bottom - inset) * h // 1000),
            )
        ).getprojection()

        def edge(x: int, direction: int, projection: list[int]) -> int:
            blanks = 0
            last = x
            for pos in range(x, -1 if direction < 0 else w, direction):
                if projection[pos]:
                    last, blanks = pos, 0
                else:
                    blanks += 1
                    if blanks >= gap:
                        break
            return last

        x0 = min(w - 1, left * w // 1000)
        x1 = min(w - 1, right * w // 1000)
        a, b = edge(x0, -1, columns), edge(x1, 1, columns)
        result.append(
            [
                max(0, a * 1000 // w - 4) if a < x0 else left,
                top,
                min(1000, (b + 1) * 1000 // w + 5) if b > x1 else right,
                bottom,
            ]
        )
    return result


def page_ink_boxes(data: bytes) -> list[list[int]]:
    """在有界缩略图逐行连接相邻笔画，返回有一定跨度的图形边界，忽略零散小字。"""
    with Image.open(BytesIO(data)) as source:
        source.thumbnail((760, 1000))
        red, green, blue = source.convert("RGB").split()
        darkest = ImageChops.darker(red, ImageChops.darker(green, blue))
        width, height = darkest.size
        pixels = darkest.tobytes().translate(bytes([255] * 213 + [0] * 43))
    parents: list[int] = []
    bounds: list[list[int]] = []

    def root(i: int) -> int:
        while parents[i] != i:
            parents[i] = parents[parents[i]]
            i = parents[i]
        return i

    previous: list[tuple[int, int, int]] = []
    for y in range(height):
        current: list[tuple[int, int, int]] = []
        start = 0
        for match in re.finditer(b"\xff+", pixels[y * width : (y + 1) * width]):
            left, right = match.span()
            while start < len(previous) and previous[start][1] < left:
                start += 1
            i = len(parents)
            parents.append(i)
            bounds.append([left, y, right, y + 1])
            for j in range(start, len(previous)):
                x, _, key = previous[j]
                if x > right:
                    break
                leader = root(key)
                if leader != i:
                    parents[leader] = i
                    a, b, c, _ = bounds[leader]
                    box = bounds[i]
                    box[0], box[1], box[2] = min(a, box[0]), min(b, box[1]), max(c, box[2])
            current.append((left, right, i))
        previous = current
    boxes = [
        [
            a * 1000 // width,
            b * 1000 // height,
            (c * 1000 + width - 1) // width,
            (d * 1000 + height - 1) // height,
        ]
        for i, (a, b, c, d) in enumerate(bounds)
        if parents[i] == i
        and d - b >= height * 0.012
        and (c - a >= width * 0.035 or (c - a >= width * 0.013 and d - b >= height * 0.021))
    ]
    # 噪声扫描件也只向工作流和模型传递有限的候选区。
    strips: list[list[int]] = []
    used: set[int] = set()
    ordered = sorted(enumerate(boxes), key=lambda pair: pair[1][0])
    for i, (a, b, c, d) in ordered:
        if i in used or d - b < 21 or c - a > 2.8 * (d - b):
            continue
        end = c
        members = [i]
        for j, (x, y, xx, yy) in ordered:
            if x > end + 12:
                break
            if j not in used and 0 <= x - end <= 12 and abs(y - b) <= 4 and abs(yy - d) <= 5:
                if 0.4 * (c - a) <= xx - x <= 2.5 * (c - a):
                    members.append(j)
                    end = xx
        if len(members) > 1:
            strips.append(
                [a, min(boxes[j][1] for j in members), end, max(boxes[j][3] for j in members)]
            )
            used.update(members)
    boxes.extend(strips)
    boxes.sort(key=lambda box: (box[2] - box[0]) * (box[3] - box[1]), reverse=True)
    return sorted(boxes[:150], key=lambda box: (box[1], box[0]))


def figure_contact_sheet(
    data: bytes, boxes: list[list[int]], node_keys: list[str] | None = None
) -> bytes | None:
    """展示可直接引用的真实选区，以同页编号消除模型估算全页坐标的误差。"""
    choices = [
        (i, box)
        for i, box in enumerate(boxes, 1)
        if node_keys or (box[2] - box[0] >= 90 and box[3] - box[1] >= 21)
    ]
    if not choices:
        return None
    choices = sorted(
        choices,
        key=lambda pair: (pair[1][2] - pair[1][0]) * (pair[1][3] - pair[1][1]),
        reverse=True,
    )[:24]
    choices.sort()
    # 核对已保存的裁图时，气泡小字和图形填色需能辨读。选框预览仍用紧凑尺寸。
    cell_w, cell_h = (480, 270) if node_keys else (340, 193)
    with Image.open(BytesIO(data)) as source, BytesIO() as output:
        sheet = Image.new("RGB", (cell_w * 3, cell_h * ((len(choices) + 2) // 3)), "white")
        draw = ImageDraw.Draw(sheet)
        font = ImageFont.load_default(size=17)
        for pos, (index, (a, b, c, d)) in enumerate(choices):
            x, y = (pos % 3) * cell_w, (pos // 3) * cell_h
            width, height = source.size
            padding = 0 if node_keys else 5
            bounds = (
                max(0, (a - padding) * width // 1000),
                max(0, (b - padding) * height // 1000),
                min(width, (c + padding) * width // 1000 + 1),
                min(height, (d + padding) * height // 1000 + 1),
            )
            with source.crop(bounds) as diagram:
                diagram.thumbnail((cell_w - 8, cell_h - 27))
                sheet.paste(diagram, (x + 4, y + 24))
            label = node_keys[index - 1] if node_keys else f"V{index}"
            draw.text((x + 4, y + 2), f"{label}   ({a},{b})-({c},{d})", font=font, fill="black")
        sheet.save(output, "JPEG", quality=89)
        return output.getvalue()


def numbered_sheets(image: bytes, selected: list[tuple[str, list[int]]]) -> list[bytes]:
    """校对与最终复读共用分组上限，避免密集页被普通预览的 24 张上限截断。"""
    result: list[bytes] = []
    for start in range(0, len(selected), 18):
        batch = selected[start : start + 18]
        sheet = figure_contact_sheet(image, [box for _, box in batch], [key for key, _ in batch])
        if not sheet:
            raise ValueError("无法生成已选节点的编号裁图")
        result.append(sheet)
    return result
