"""逐项核对独立读图清单；缺少读者可定位的证据时保留疑点。"""

import re
import unicodedata
from datetime import datetime
from typing import Literal, cast
from uuid import UUID, uuid5

from deermind.abstractions.events import FactModel
from deermind.foundation.system.public.errors import RequestError
from deermind.product.materials.edition_proposals import OutlineItem, PageOutline, notebook_heading
from deermind.product.public.material_editions import (
    CheckState,
    ContentNode,
    ReviewDecision,
    SourceCheck,
)
from pydantic import Field, ValidationError, field_validator


class SourceObservation(FactModel):
    subject: str = Field(min_length=1, max_length=100)
    location: str = Field(min_length=1, max_length=120)
    fact: str = Field(min_length=1, max_length=500)
    form: Literal["text", "figure", "unclear"]
    literals: list[str] = Field(max_length=12)
    figure_box: list[int] | None = Field(default=None, min_length=4, max_length=4)


class PageInventory(FactModel):
    items: list[SourceObservation] = Field(min_length=1, max_length=100)


class NodeProof(FactModel):
    node: str
    quote: str = Field(min_length=1, max_length=400)


class Match(FactModel):
    item: int = Field(ge=1)
    state: Literal[
        "text", "figure", "missing", "conflict", "unclear", "inventory_error", "layout", "folio"
    ]
    node: str | None
    evidence: str = Field(max_length=600)
    proofs: list[NodeProof] = Field(default_factory=list[NodeProof], max_length=8)
    corrected_fact: str = Field(default="", max_length=500)
    instruction: str = Field(default="", max_length=240)
    figure_node: str | None = None
    crop_reading: str = Field(default="", max_length=400)


class LegacyPageComparison(FactModel):
    matches: list[Match] = Field(max_length=120)


class FigureAdjustment(FactModel):
    """仅当原页清单误含装饰时，复核才可提议缩小参考范围。"""

    item: int = Field(ge=1)
    node: str
    box: list[int] = Field(min_length=4, max_length=4)
    omitted: str = Field(max_length=100)
    reason: str = Field(max_length=240)
    quote: str = Field(max_length=500)


class PageComparison(LegacyPageComparison):
    adjustments: list[FigureAdjustment] = Field(
        default_factory=list[FigureAdjustment], max_length=100
    )


class ClipReading(FactModel):
    node: str
    visible: str = Field(min_length=1, max_length=500)
    cut_off: str = Field(max_length=240)


class CropReadings(FactModel):
    items: list[ClipReading] = Field(max_length=100)

    @field_validator("items", mode="before")
    @classmethod
    def isolate_invalid_readings(cls, items: object) -> object:
        if not isinstance(items, list):
            return items
        parsed: list[ClipReading] = []
        for item in cast(list[object], items):
            try:
                parsed.append(ClipReading.model_validate(item))
            except ValidationError:
                # 仍保留可定位的坏行，不能让同号另一行冒充唯一读数。
                key = cast(dict[str, object], item).get("node") if isinstance(item, dict) else None
                if isinstance(key, str):
                    parsed.append(
                        ClipReading(node=key, visible="无法辨认", cut_off="裁图读数不完整")
                    )
        return parsed


def compact(text: str) -> str:
    value = unicodedata.normalize("NFKC", text).translate(
        str.maketrans({"“": '"', "”": '"', "‘": '"', "’": '"'})
    )
    return re.sub(r"\s+", "", re.sub(r"\.{3,}", "…", value))


def question_family(node: OutlineItem, indexed: dict[str, OutlineItem]) -> set[str]:
    """可以合看同一道题及直接题头的证据，禁止借用同页其他题或并列小问。"""
    keys = {node.key}
    current = node
    while (parent := indexed.get(current.parent)) and parent.key not in keys:
        keys.add(parent.key)
        if parent.kind in {"section", "chapter", "unit", "group", "book"}:
            break
        current = parent
    pending = [node.key] if node.kind not in {"section", "chapter", "unit", "group", "book"} else []
    while pending:
        key = pending.pop()
        for child in indexed.values():
            if (
                child.parent == key
                and child.key not in keys
                and child.kind not in {"example", "exercise"}
            ):
                keys.add(child.key)
                pending.append(child.key)
    return keys


def includes_literal(quote: str, literal: str) -> bool:
    value = compact(literal)
    if not value:
        return False
    left = r"(?<![0-9.])" if value[0].isdigit() else ""
    right = r"(?![0-9.])" if value[-1].isdigit() else ""
    return re.search(left + re.escape(value) + right, compact(quote)) is not None


def proof_node(match: Match, node: OutlineItem, indexed: dict[str, OutlineItem]) -> OutlineItem:
    """若模型选中栏目标题，可采用同一道题中更具体、也能覆盖所有引文的节点。"""
    if node.kind != "group" or not match.proofs:
        return node
    keys = {p.node for p in match.proofs}
    for proof in match.proofs:
        child = indexed.get(proof.node)
        if child and child.parent == node.key and keys <= question_family(child, indexed):
            return child
    return node


def verified_adjustment(
    fixes: list[FigureAdjustment],
    original: list[int],
    observation: SourceObservation,
    node: str,
    readings: CropReadings | None,
) -> FigureAdjustment | None:
    """复核不得只凭题干或自己的判断缩框，需同一节点的独立裁图读数作证。"""
    if len(fixes) != 1 or readings is None:
        return None
    fix = fixes[0]
    clips = [r for r in readings.items if r.node == node]
    if fix.node != node or len(clips) != 1 or clips[0].cut_off.strip():
        return None
    left, top, right, bottom = fix.box
    if not (
        original[0] <= left < right <= original[2]
        and original[1] <= top < bottom <= original[3]
        and fix.box != original
        and fix.reason.strip()
        and fix.omitted.strip()
        and includes_literal(clips[0].visible, fix.quote)
        and all(includes_literal(clips[0].visible, v) for v in observation.literals)
    ):
        return None
    return fix


def compare_page(
    edition: UUID,
    position: int,
    page_id: UUID,
    page: PageOutline,
    inventory: PageInventory,
    comparison: PageComparison,
    readings: CropReadings | None = None,
) -> list[SourceCheck]:
    """按原页清单遍历，防止核对模型漏答、重复回答或引用别题冒充通过。"""
    indexed = {n.key: n for n in page.nodes}
    grouped: dict[str, list[ClipReading]] = {}
    for r in readings.items if readings else []:
        grouped.setdefault(r.node, []).append(r)
    clips = {
        key: group[0]
        for key, group in grouped.items()
        if len(group) == 1 and group[0].visible.strip()
    }
    checks: list[SourceCheck] = []
    for idx, observation in enumerate(inventory.items, 1):
        matches = [m for m in comparison.matches if m.item == idx]
        match = matches[0] if len(matches) == 1 else None
        node = indexed.get(match.node) if match and match.node else None
        status: CheckState = "unchecked"
        evidence = "未找到能对应这条原页内容的教材节点。"
        instruction = f"请在{observation.location}找到「{observation.subject}」，对照草稿查看。"
        support: list[UUID] = []
        fact = observation.fact
        original = observation.figure_box
        if original and not (
            0 <= original[0] < original[2] <= 1000 and 0 <= original[1] < original[3] <= 1000
        ):
            original = None
        folio = page.printed_pages.get(str(position))
        headings = re.split(r"[·：:]", observation.subject)
        heading_only = (
            len(observation.literals) == 1
            and notebook_heading(observation.literals[0])
            and "标题" in observation.subject
            and re.fullmatch(
                r"[^。！？?]{0,12}标题(?:写着?|为|是)[“「]?"
                + re.escape(observation.literals[0])
                + r"[”」]?[。.]?",
                fact,
            )
        )
        if (
            (
                heading_only
                or (
                    re.search(r"空白|留白|空框", fact)
                    and (
                        any(notebook_heading(heading) for heading in headings)
                        or (
                            re.search(r"记录[栏区框].*外框", observation.subject)
                            and "未印具体内容" in fact
                        )
                    )
                )
            )
            and not re.search(r"[？?=\d]|列式|画图|作图|提[一两二三]个", fact)
            and all(notebook_heading(lit) for lit in observation.literals)
            and (
                not node
                or (
                    notebook_heading(node.text)
                    and not any(n.parent == node.key for n in page.nodes)
                )
            )
        ):
            status, evidence, node = "not_required", "通用记录空栏可在原页查看。", None
        elif (
            folio
            and re.fullmatch(r"(?:本页|印刷)?页码(?:[·：:\s]+\d+)?", observation.subject.strip())
            and re.findall(r"\d+", compact(observation.fact)) == [folio]
        ):
            status, evidence, node = "text", f"该原页登记的印刷页码为 {folio}。", None
        elif observation.form == "unclear":
            status, evidence = "unclear", "从原件读取时未能辨清，请对照原页。"
        elif match:
            if match.instruction.strip():
                instruction = match.instruction
            if (
                match.state in {"figure", "text"}
                and observation.form == "figure"
                and node
                and re.fullmatch(r"答[:：][_＿\s]+[。.]?", node.text.strip())
                and re.search(r"答语|答句|答[:：]", observation.fact)
                and not re.search(r"画|图|表格|刻度", observation.fact)
            ):
                status, evidence = "text", "草稿保留了“答：”和填写答案的空位。"
            elif match.state in {"text", "inventory_error"} and node:
                node = proof_node(match, node, indexed)
                quote = compact(match.evidence)
                excerpts = [quote] if quote and quote in compact(node.text) else []
                if match.proofs:
                    family = question_family(node, indexed)
                    excerpts = [
                        compact(p.quote)
                        for p in match.proofs
                        if p.node in family
                        and compact(p.quote)
                        and compact(p.quote) in compact(indexed[p.node].text)
                    ]
                    if len(excerpts) != len(match.proofs) or not any(
                        p.node == node.key for p in match.proofs
                    ):
                        excerpts = []
                matched = bool(excerpts) and all(
                    any(includes_literal(q, value) for q in excerpts)
                    for value in observation.literals
                )
                if match.state == "inventory_error":
                    # 清单也可能颠倒关系；须用实际节点的原话承载纠正后的事实。
                    if (
                        match.corrected_fact.strip()
                        and match.proofs
                        and compact(match.corrected_fact) in excerpts
                    ):
                        status, evidence, fact = "text", match.evidence, match.corrected_fact
                elif matched and (
                    observation.form != "figure"
                    or (
                        node.kind == "subquestion"
                        and re.search(r"[_＿]{2,}", node.text)
                        and re.search(r"答语|答句|答[:：]", observation.fact)
                        and not re.search(r"画|图|表|格", observation.fact)
                    )
                ):
                    status, evidence = "text", match.evidence
                needs_crop = bool(
                    re.search(r"图示|底图|配图|插图", observation.fact + observation.location)
                )
                checked_text = status == "text"
                if checked_text and (match.figure_node or needs_crop):
                    visual = indexed.get(match.figure_node or node.key)
                    clip = clips.get(visual.key) if visual else None
                    visible = (
                        clip.visible
                        if clip
                        else ("" if readings is not None else match.crop_reading)
                    )
                    if (
                        not visual
                        or not visual.source_box
                        or visual.key not in question_family(node, indexed)
                        or not visible.strip()
                    ):
                        status = "unchecked"
                    elif clip and clip.cut_off.strip():
                        status = "unchecked"
                    elif "气泡" in observation.location and any(
                        not includes_literal(visible, value) for value in observation.literals
                    ):
                        status = "unchecked"
                    if status == "unchecked":
                        evidence = "题目文字已对上，当前配图中的条件还未核实。"
                        if clip and clip.cut_off:
                            evidence = re.sub(r"\bn\d+\s*", "", clip.cut_off)
                        values = "、".join(observation.literals)
                        instruction = (
                            f"请打开「{observation.subject}」的配图，"
                            f"检查{values or '题目所用的图示'}是否完整可见。"
                            "如被截断，请调整截取范围。"
                        )
                if status == "text":
                    support = list(
                        dict.fromkeys(
                            uuid5(edition, f"page{position}:{p.node}")
                            for p in match.proofs
                            if p.node != node.key
                        )
                    )
                    if match.figure_node and match.figure_node != node.key:
                        support.append(uuid5(edition, f"page{position}:{match.figure_node}"))
                elif not checked_text:
                    missing = [
                        value
                        for value in observation.literals
                        if not includes_literal(node.text, value)
                    ]
                    if missing:
                        evidence = "正文里未找到原页上的「" + "、".join(missing) + "」。"
                        clip = clips.get(node.key)
                        if clip and all(includes_literal(clip.visible, v) for v in missing):
                            status = "image_only"
                            evidence = (
                                "裁图里能读到「" + "、".join(missing) + "」，正文漏了这一处。"
                            )
                        instruction = (
                            "请对照" + observation.location + "，把原页有、正文缺少的内容补到本题。"
                        )
                    elif observation.form == "figure":
                        evidence = "正文有相关文字，还需确认原页图示表达的内容是否保留。"
                        if node.kind == "group" and not any(
                            n.parent == node.key for n in page.nodes
                        ):
                            evidence = (
                                f"草稿只保留了栏目「{node.text}」。原页还有学生要完成的活动。"
                            )
                            instruction = "请对照原页，把学生在这个栏目要做什么补在栏目下。"
                    else:
                        evidence = "这段草稿与原页的对应关系还未核实。"
            elif (
                (match.state == "folio" or "印刷页码" in match.corrected_fact)
                and folio
                and observation.literals == [folio]
                and re.search(r"页脚|页底|底部|页码", observation.location)
                and re.search(r"页码|题号", observation.subject)
                and match.node is None
            ):
                status, evidence, node = "not_required", f"原页底部的 {folio} 是印刷页码。", None
                fact = evidence
            elif (
                match.state == "layout"
                and node
                and match.proofs
                and all(
                    p.node == node.key
                    and compact(p.quote)
                    and compact(p.quote) in compact(node.text)
                    for p in match.proofs
                )
                and node.kind not in {"group", "section", "chapter", "unit", "book"}
                and re.search(r"空白|留白|边框|横线|装饰", observation.fact)
            ):
                status, evidence = "not_required", match.evidence
            elif match.state == "figure" and node and node.source_box and match.evidence.strip():
                status = "figure" if observation.form == "figure" else "image_only"
                evidence = match.evidence
                if observation.form == "figure":
                    if not original:
                        status, evidence = (
                            "unchecked",
                            "原图范围未定位，请对照原页确认裁图是否完整。",
                        )
                    else:
                        fixes = [f for f in comparison.adjustments if f.item == idx]
                        fix = verified_adjustment(fixes, original, observation, node.key, readings)
                        if fix:
                            original = fix.box
                            reason = fix.reason.rstrip("。")
                            evidence = f"排除{fix.omitted}。{reason}。裁图可见「{fix.quote}」。"
                        elif fixes:
                            status, evidence = "unchecked", "参考范围的修正缺少可靠的裁图依据。"
                        left, top, right, bottom = node.source_box
                        # 留出原页定位的轻微偏差；明显少一段的连续图必须提示管理员。
                        if (
                            left > original[0] + 12
                            or top > original[1] + 12
                            or right < original[2] - 12
                            or bottom < original[3] - 12
                        ):
                            status, evidence = (
                                "unchecked",
                                "现有裁图可能截断原图，请对照所标位置核对图的边缘及标注。",
                            )
                        clip = clips.get(node.key)
                        if clip and clip.cut_off.strip():
                            status, evidence = "unchecked", clip.cut_off
                        if status == "unchecked":
                            instruction = (
                                "对照虚线范围，检查蓝框内的教学信息是否完整。"
                                "仅缺装饰时可保留原内容。"
                            )
                coloring = re.search(
                    r"(?:其中|只有|仅)[\d一二两三四五六七八九十]+份(?:涂色|着色)", node.text
                )
                if (
                    coloring
                    and node.key in clips
                    and re.search(
                        r"(?<!不)同色|未见涂色差异|没有颜色差异|无颜色区分",
                        match.crop_reading + clips[node.key].visible,
                    )
                ):
                    status = "conflict"
                    evidence = f"图中各份同色，草稿却写了「{coloring.group()}」。"
                    instruction = (
                        "请比较图中每一份的颜色，保留图上的等分关系，删去原图没有的着色说明。"
                    )
            elif match.state in ("missing", "conflict", "unclear"):
                status, evidence = match.state, match.evidence
        checks.append(
            SourceCheck(
                key=f"{position}-{idx}",
                page_id=page_id,
                subject=observation.subject,
                location=observation.location,
                fact=fact,
                state=status,
                figure_box=original,
                node_id=uuid5(edition, f"page{position}:{node.key}") if node else None,
                evidence=evidence,
                instruction=instruction if status not in {"text", "figure", "not_required"} else "",
                support_node_ids=support,
            )
        )
    if readings is not None:
        for item in page.nodes:
            if not item.source_box:
                continue
            reading = clips.get(item.key)
            if reading and not reading.cut_off.strip():
                continue
            identity = uuid5(edition, f"page{position}:{item.key}")
            reason = (
                reading.cut_off
                if reading
                else (
                    "同一裁图有多个读数。"
                    if len(grouped.get(item.key, [])) > 1
                    else "缺少可用的裁图读数。"
                )
            )
            if any(
                c.node_id == identity and c.state == "unchecked" and c.evidence == reason
                for c in checks
            ):
                continue
            instruction = "请核对这张裁图，确认教学信息完整，或调整选区。"
            existing = next((k for k, c in enumerate(checks) if c.node_id == identity), None)
            if existing is None:
                checks.append(
                    SourceCheck(
                        key=f"{position}-crop-{item.key}",
                        page_id=page_id,
                        subject=item.short_title or item.text[:80] or "教材配图",
                        location=f"第 {position} 页",
                        fact="核对配图完整性",
                        state="unchecked",
                        figure_box=item.source_box,
                        node_id=identity,
                        evidence=reason,
                        instruction=instruction,
                    )
                )
            elif checks[existing].state in {"text", "figure", "not_required"}:
                checks[existing] = checks[existing].model_copy(
                    update={"state": "unchecked", "evidence": reason, "instruction": instruction}
                )
    return checks


def after_node_edit(
    checks: list[SourceCheck] | None,
    before: list[ContentNode],
    after: list[ContentNode],
) -> list[SourceCheck] | None:
    """文本、配图或归属变化后，曾经观察到的证据不能继续作为当前节点的核对结果。"""
    if checks is None:
        return None
    old = {n.node_id: n for n in before}
    current = {n.node_id: n for n in after}
    result: list[SourceCheck] = []
    for check in checks:
        key = check.node_id
        if any(old.get(k) != current.get(k) for k in [*check.support_node_ids, key] if k):
            node = current.get(key) if key else None
            result.append(
                check.model_copy(
                    update={
                        "state": "unchecked",
                        "resolution": None,
                        "reviewed_by": None,
                        "reviewed_at": None,
                        "node_id": key if node and check.page_id in node.covered_page_ids else None,
                        "evidence": "关联节点已变更，请对照原页复核。",
                        "instruction": f"请重新检查「{check.subject}」涉及的文字和配图。",
                        "support_node_ids": [],
                    }
                )
            )
        else:
            result.append(check)
    return result


def require_source_review(checks: list[SourceCheck] | None) -> None:
    """发布与版本列表按同一口径统计仍待人工核对的原文意见。"""
    count = sum(
        c.resolution is None and c.state not in {"text", "figure", "not_required"}
        for c in checks or []
    )
    if count:
        raise RequestError(409, "incomplete", f"还有 {count} 处原文待核对，请先完成核对。")


def decide_check(
    checks: list[SourceCheck] | None,
    key: str | None,
    decision: ReviewDecision | None,
    target: UUID | None,
    nodes: list[ContentNode],
    actor: str,
    now: datetime,
) -> list[SourceCheck]:
    """管理员的判断与自动观察分别留存；手工补题可以将此项重新指向同页节点。"""
    found = next((c for c in checks or [] if c.key == key), None)
    if not found or decision is None:
        raise RequestError(422, "invalid_review", "请选择本版教材的核对项和处理结果。")
    if target and not any(
        n.node_id == target and found.page_id in n.covered_page_ids for n in nodes
    ):
        raise RequestError(422, "invalid_review", "所选内容节点不属于这张原页。")
    if decision == "resolved" and not (target or found.node_id):
        raise RequestError(422, "invalid_review", "请先选择补充或校正后的教材内容节点。")
    updated = found.model_copy(
        update={
            "resolution": None if decision == "reopen" else decision,
            "node_id": target or found.node_id,
            "reviewed_by": actor,
            "reviewed_at": now,
        }
    )
    return [updated if c.key == key else c for c in checks or []]
