"""把按教学对象校读的单页结果展开为内容树；小问、原解和题图随所属对象保存。"""

import re
from difflib import SequenceMatcher
from typing import Literal

from deermind.abstractions.events import FactModel
from deermind.product.materials.edition_proposals import OutlineItem, PageOutline
from deermind.product.public.material_editions import NodeKind
from pydantic import Field, field_validator


class Speech(FactModel):
    speaker: str = Field(min_length=1)
    words: str = Field(min_length=1)


class CountingLabel(FactModel):
    count: int = Field(gt=0)
    unit_value: str = Field(pattern=r"^(?:[0-9]+(?:\.[0-9]+)?|[0-9]+/[1-9][0-9]*)$")


def numeric_count_units(text: str) -> str:
    """图示的数学描述统一使用数字记位值，避免同一计数单位在检索时分裂成两种写法。"""
    units = {"十": "10", "百": "100", "千": "1000", "万": "10000", "亿": "100000000"}
    return re.sub(
        r"(\d+\s*个\s*)([十百千万亿])(?=[。，；、：！？）)\s]|为一组|$)",
        lambda match: match[1] + units[match[2]],
        text,
    )


class Excerpt(FactModel):
    text: str = Field(min_length=1)
    short_title: str | None = Field(default=None, max_length=40)
    source_box: list[int] | None = Field(default=None, min_length=4, max_length=4)
    labels: list[str] = Field(default_factory=list[str])
    speech: list[Speech] = Field(default_factory=list[Speech])
    counted_labels: list[CountingLabel] = Field(default_factory=list[CountingLabel])
    figure_ref: int | None = Field(default=None, ge=1, le=150)

    @field_validator("source_box")
    @classmethod
    def valid_region(cls, box: list[int] | None) -> list[int] | None:
        if box and not (0 <= box[0] < box[2] <= 1000 and 0 <= box[1] < box[3] <= 1000):
            raise ValueError("图像选区必须在当前原页内且有正面积。")
        return box

    def region(self, ink: list[list[int]]) -> list[int] | None:
        if self.figure_ref and self.figure_ref <= len(ink):
            measured = ink[self.figure_ref - 1]
            box = self.source_box
            if box:
                # 局部连通笔画可能只是图内的一格，保留模型实际圈出的整组或整行。
                if measured[2] - measured[0] < 0.65 * (box[2] - box[0]) or measured[3] - measured[
                    1
                ] < 0.65 * (box[3] - box[1]):
                    return box
            return measured
        return self.source_box


class Detail(Excerpt):
    kind: Literal["paragraph", "caption", "formula", "table", "chart", "image", "diagram"]


class WorkedSolution(Excerpt):
    role: Literal["worked_method", "preparatory_explanation"] = "worked_method"


class ReadingBlock(Excerpt):
    teaching_role: Literal["principle", "open_question"] | None = None
    kind: Literal[
        "unit",
        "chapter",
        "section",
        "group",
        "example",
        "exercise",
        "paragraph",
        "heading",
        "table",
        "chart",
        "diagram",
        "image",
        "formula",
        "caption",
    ]
    continues: Literal["previous_group", "previous_question"] | None = None
    subquestions: list[Excerpt] = Field(default_factory=list[Excerpt])
    solutions: list[WorkedSolution] = Field(default_factory=list[WorkedSolution])
    details: list[Detail] = Field(default_factory=list[Detail])


class PageReading(FactModel):
    printed_page: str | None
    blocks: list[ReadingBlock] = Field(min_length=1)

    def outline(
        self, page: int, ink: list[list[int]] | None = None, prior_unit: str | None = None
    ) -> PageOutline:
        """标题和栏目延续至下一个同级标题；题内材料只归所属题。"""
        rows: list[OutlineItem] = []
        group: str | None = None
        last_question: str | None = None
        review_section = False

        def append(part: Excerpt, kind: NodeKind, parent: str) -> str:
            key = f"n{len(rows) + 1}"
            box = part.region(ink or [])
            description = part.text
            if kind in {"diagram", "chart", "table"}:
                description = numeric_count_units(description)
            labels = [label for label in part.labels if label.strip() and label not in description]
            if labels:
                description += "\n图中标注：" + numeric_count_units("；".join(labels))
            for mark in part.counted_labels:
                value = f"{mark.count}个{mark.unit_value}"
                if value not in description:
                    description += "\n图中局部所指：" + value
            for bubble in part.speech:
                quote = f"{bubble.speaker}说：“{bubble.words}”"
                if quote not in description:
                    description += "\n" + quote
            keep_box = box and kind not in {"unit", "chapter", "section", "group", "heading"}
            rows.append(
                OutlineItem(
                    key=key,
                    parent=parent,
                    kind=kind,
                    text=description,
                    short_title=part.short_title,
                    teaching_role=part.teaching_role if isinstance(part, ReadingBlock) else None,
                    source_box=complete_figure(box, ink or []) if keep_box and box else None,
                    pages=[page],
                    order=len(rows) + 1,
                )
            )
            return key

        for block in self.blocks:
            if block.kind in {"unit", "chapter", "section"}:
                if (
                    prior_unit
                    and re.search(r"第\s*[一二三四五六七八九十百\d]+\s*单元", prior_unit)
                    and re.fullmatch(
                        r"(?:整理与|整理和|单元|本章|章节|阶段|综合)?(?:复习|回顾|小结|总结)",
                        block.text.strip(),
                    )
                ):
                    review_section = True
                    block = block.model_copy(update={"kind": "section"})
                elif review_section and block.kind == "section":
                    block = block.model_copy(update={"kind": "group"})
                else:
                    review_section = False
            if (
                block.kind in {"exercise", "example"}
                and not block.subquestions
                and not block.details
                and not block.solutions
                and re.fullmatch(r"\s*\d+\s*[.．、]?\s*", block.text)
            ):
                continue
            if block.kind in {"unit", "chapter", "section", "group"}:
                group = None
                last_question = None
            if block.subquestions and ink:
                shared = preceding_symbols(block, ink)
                if shared:
                    block = block.model_copy(update={"source_box": shared, "figure_ref": None})
            # 保留题头的材料；整题粗框中的解答图片只随各自的原解提供。
            parent_box = block.region(ink or [])
            if parent_box and block.kind == "example":
                answer_tops = [
                    answer[1]
                    for solution in block.solutions
                    if (answer := solution.region(ink or []))
                    and parent_box[0] <= (answer[0] + answer[2]) / 2 <= parent_box[2]
                    and parent_box[1] <= answer[1] < parent_box[3]
                ]
                if answer_tops:
                    top = min(answer_tops)
                    prefix = [*parent_box[:3], top - 6] if top - parent_box[1] >= 30 else None
                    block = block.model_copy(update={"source_box": prefix, "figure_ref": None})
            # 无新条件的列式指令承接同页上一道例题，不能拆断题干与原解。
            continuation = block.kind in {"exercise", "example"} and re.fullmatch(
                r"(?:请|再)?(?:列式|用方程|画图)(?:解决(?:这个)?问题|计算|解答)[。！!？?\s]*",
                block.text.strip(),
            )
            if last_question and continuation:
                key = last_question
                append(block, "subquestion", key)
            else:
                parent = (
                    "book"
                    if block.kind in {"unit", "chapter", "section", "group"}
                    else block.continues or group or "book"
                )
                lead = None
                if rows and block.kind in {"example", "exercise"}:
                    prev = rows[-1]
                    if (
                        prev.parent == parent
                        and prev.kind == "paragraph"
                        and not re.search(r"[？?=]", prev.text)
                    ):
                        # 图旁的已知条件归入下一行引用它的题干。
                        phrases = set(re.findall(r"(?=([\u3400-\u9fff]{3}))", prev.text))
                        if re.search(r"\d", prev.text) and any(p in block.text for p in phrases):
                            lead = prev
                            if prev.text not in block.text:
                                block = block.model_copy(
                                    update={"text": prev.text + "\n" + block.text}
                                )
                key = append(block, block.kind, parent)
                if lead is not None:
                    rows[-2] = lead.model_copy(update={"parent": key})
                    if (
                        len(rows) >= 3
                        and rows[-3].kind in {"image", "diagram"}
                        and rows[-3].parent == parent
                    ):
                        rows[-3] = rows[-3].model_copy(update={"parent": key})
                if block.kind in {"exercise", "example"}:
                    last_question = key
            if block.kind == "group":
                group = key
            for question in block.subquestions:
                append(question, "subquestion", key)
            worked = [s.text.replace(" ", "") for s in block.solutions if s.role == "worked_method"]
            for solution in block.solutions:
                # 同一行若已独立列式并求出结果，应归于原解；前置说明复述已有算式时仍保留为说明。
                calculation = re.search(
                    r"[\d.]+(?:[/÷×+*−-][\d.]+)+=[\d.]+", solution.text.replace(" ", "")
                )
                unique_calculation = calculation and not any(
                    calculation[0] in text for text in worked
                )
                # 留给学生填写的答句仍属该题，不应增加教材解法数。
                blank_answer = re.fullmatch(
                    r"\s*(?:答(?:案)?\s*[:：]\s*)?[_＿…□\s（）()。．.]+", solution.text
                )
                append(
                    solution,
                    "solution"
                    if (solution.role == "worked_method" or unique_calculation) and not blank_answer
                    else "paragraph",
                    key,
                )
            for detail in block.details:
                append(detail, detail.kind, key)
        return PageOutline(
            nodes=rows, printed_pages={str(page): self.printed_page} if self.printed_page else {}
        )


class SourceFix(FactModel):
    node: str = Field(pattern=r"^n[1-9][0-9]*$")
    missing_source_text: str | None = None
    corrected_text: str | None = None
    parent_node: str | None = Field(default=None, pattern=r"^n[1-9][0-9]*$")
    content_kind: Literal["example", "exercise", "solution", "subquestion", "paragraph"] | None = (
        None
    )
    teaching_role: Literal["principle", "open_question"] | None = None
    complete_box: list[int] | None = Field(default=None, min_length=4, max_length=4)

    @field_validator("complete_box")
    @classmethod
    def valid_region(cls, box: list[int] | None) -> list[int] | None:
        return Excerpt.valid_region(box)


class PageProof(FactModel):
    fixes: list[SourceFix] = Field(max_length=100)

    def apply(
        self, page: PageOutline, ink: list[list[int]], unresolved: dict[str, str] | None = None
    ) -> PageOutline:
        """逐条落实有原图依据的勘误。不能凭校读生成新题、删题或改动其他书页。"""
        by_key = {row.key: row for row in page.nodes}
        directories = {"book", "unit", "chapter", "section", "group", "heading"}

        def branch(key: str, moving: str) -> str:
            # 只允许同一栏目内移动；沿父链同时避免直接、间接自环。
            seen = {moving}
            while key in by_key and by_key[key].kind not in directories:
                if key in seen:
                    raise ValueError("校样的题内归属形成循环。")
                seen.add(key)
                key = by_key[key].parent
            return key

        for fix in self.fixes:
            if fix.node not in by_key:
                if unresolved is None:
                    raise ValueError("勘误指向本页不存在的节点。")
                unresolved[fix.node] = "校对时未能找到建议修订的内容，请核对此页的题目和配图。"
                continue
            row = by_key[fix.node]
            update: dict[str, object] = {}
            # 整书组装时按栏目顺序归并目录；页内校样只调整教学对象的类型和归属。
            if row.kind not in directories:
                parent = by_key.get(fix.parent_node) if fix.parent_node else None
                if fix.parent_node and (parent is None or parent.kind not in directories):
                    try:
                        if parent is None or parent.kind not in {
                            "exercise",
                            "example",
                            "subquestion",
                            "paragraph",
                            "solution",
                        }:
                            raise ValueError("建议归入的题目或小问无法定位。")
                        if branch(row.parent, row.key) != branch(parent.key, row.key):
                            raise ValueError("题内归属不能跨目录。")
                        update["parent"] = parent.key
                    except ValueError as exc:
                        if unresolved is None:
                            raise
                        unresolved[row.key] = str(exc)
                if fix.content_kind:
                    update["kind"] = fix.content_kind
                if fix.teaching_role:
                    update["teaching_role"] = fix.teaching_role
            text = fix.corrected_text or row.text
            # 两次读图可能以换行或分号分隔同一组标签，不能重复写入题干。
            separators = r"[\s，。；：“”‘’、]"
            if fix.missing_source_text and re.sub(
                separators, "", fix.missing_source_text
            ) not in re.sub(separators, "", text):
                text += "\n" + fix.missing_source_text
            if row.kind in {"diagram", "chart", "table"}:
                text = numeric_count_units(text)
            by_key[row.key] = row.model_copy(
                update={
                    **update,
                    "text": text,
                    "source_box": complete_figure(fix.complete_box, ink)
                    if fix.complete_box
                    else row.source_box,
                }
            )
        for row in by_key.values():
            if row.kind not in {"subquestion", "formula"} or not row.source_box:
                continue
            parent = by_key.get(row.parent)
            if not parent or not re.match(
                r"^\s*(?:\d+\s*[.．、]\s*)?(?:算一算|计算|先计算|在[○〇◯]里填)",
                parent.text,
            ):
                continue
            # 纯计算小问已用完整算式表达，可回原页。保留有画图、作答格等视觉要求的裁图。
            if not re.search(r"图|画|涂|格|竖式|连线|箭头", parent.text) and re.fullmatch(
                r"\s*\d[\d\s./÷×+−\-○◯〇=<>＜＞]*[÷×+−\-][\d\s./÷×+−\-○◯〇=<>＜＞]*\d\s*",
                row.text,
            ):
                by_key[row.key] = row.model_copy(update={"source_box": None})
        return PageOutline(nodes=list(by_key.values()), printed_pages=page.printed_pages)


def reconcile_page_readings(page: PageOutline, first: PageOutline) -> PageOutline:
    """将同一题两次读到的图示和数值一起交给校样，保留精读拆出的题内归属。"""
    rows = list(page.nodes)
    for source in first.nodes:
        region = source.source_box
        if source.kind == "solution" and region and "图" in source.text:
            for i, row in enumerate(rows):
                box = row.source_box
                formula = "".join(row.text.split())
                if not (
                    row.kind == "solution"
                    and box
                    and "=" in formula
                    and formula in "".join(source.text.split())
                    and max(region[0], box[0]) < min(region[2], box[2])
                    and region[1] <= (box[1] + box[3]) / 2 <= region[3]
                    and region[3] - region[1] <= 2.5 * (box[3] - box[1])
                ):
                    continue
                # 同一横行上，人物说明与算式之间可能还有一幅方法图。原图范围止于相邻说明的边缘。
                edges = [
                    b[2]
                    for caption in rows
                    if caption.parent == row.parent
                    and caption.kind == "paragraph"
                    and (b := caption.source_box)
                    and b[1] < (box[1] + box[3]) / 2 < b[3]
                    and region[0] <= b[2] < box[0]
                ]
                if edges:
                    rows[i] = row.model_copy(
                        update={
                            "source_box": [
                                max(edges),
                                min(region[1], box[1]),
                                box[2],
                                max(region[3], box[3]),
                            ]
                        }
                    )
            continue
        if source.kind not in {"example", "exercise", "subquestion"}:
            continue
        labels = [
            m[0].strip()
            for m in re.finditer(
                r"(?:图中|图上|图内|图示|标注|标签|价签)[^。\n]{1,100}", source.text
            )
            if re.search(r"\d", m[0]) and not re.search(r"所以|因此|可算出|解得|=", m[0])
        ]
        if not labels:
            continue
        stem = "".join(source.text.split())
        matches: list[tuple[int, int]] = []
        for i, row in enumerate(rows):
            if row.kind != source.kind:
                continue
            common = (
                SequenceMatcher(None, stem, "".join(row.text.split()), autojunk=False)
                .find_longest_match()
                .size
            )
            if common >= 12:
                matches.append((common, i))
        matches.sort(reverse=True)
        if not matches or (len(matches) > 1 and matches[0][0] == matches[1][0]):
            continue
        i = matches[0][1]
        text = rows[i].text
        for label in labels:
            if set(re.findall(r"\d+(?:[./]\d+)?", label)) - set(
                re.findall(r"\d+(?:[./]\d+)?", text)
            ):
                text += "\n" + label
        rows[i] = rows[i].model_copy(update={"text": text})
    return PageOutline(nodes=rows, printed_pages=page.printed_pages)


def complete_figure(region: list[int], ink: list[list[int]]) -> list[int]:
    """补回粗框切到的连通笔画；覆盖多问的大外框不能扩大单个小问。"""
    left, top, right, bottom = region
    result = list(region)
    for a, b, c, d in ink:
        overlap_x = min(c, right) - max(a, left)
        overlap_y = min(d, bottom) - max(b, top)
        if overlap_x < (c - a) * 0.68 or overlap_y < (d - b) * 0.68:
            continue
        if max(left - a, c - right, top - b, d - bottom) > 60:
            continue
        result = [min(result[0], a), min(result[1], b), max(result[2], c), max(result[3], d)]
    return (
        [
            max(0, result[0] - 5),
            max(0, result[1] - 5),
            min(1000, result[2] + 5),
            min(1000, result[3] + 5),
        ]
        if ink
        else result
    )


def preceding_symbols(block: ReadingBlock, ink: list[list[int]]) -> list[int] | None:
    """多幅作答图共用题首的一行图例时，分开共用图例与下方各问专用图。"""
    parts = [q.region(ink) for q in block.subquestions]
    boxes = [v for v in parts if v]
    if len(boxes) < 2:
        return None
    parent = block.region(ink)
    if (
        parent
        and sum(
            parent[0] <= (a + c) / 2 <= parent[2] and parent[1] <= (b + d) / 2 <= parent[3]
            for a, b, c, d in boxes
        )
        < 2
    ):
        return None
    top = min(v[1] for v in boxes)
    left, right = min(v[0] for v in boxes), max(v[2] for v in boxes)
    strips: list[list[int]] = []
    for a, b, c, d in ink:
        if not (
            left <= a < c <= right
            and 0 <= top - d <= 55
            and 21 <= d - b <= 55
            and c - a >= 3.5 * (d - b)
        ):
            continue
        end = a - 1
        members = 0
        for x, y, xx, yy in sorted(ink):
            if (
                a <= x < xx <= c
                and x >= end - 1
                and abs(y - b) <= 4
                and abs(yy - d) <= 5
                and 0.35 * (d - b) <= xx - x <= 1.8 * (d - b)
            ):
                end = xx
                members += 1
        if members >= 3 and c - end <= 5:
            strips.append([a, b, c, d])
    return max(strips, key=lambda v: (v[3], v[2] - v[0]), default=None)
