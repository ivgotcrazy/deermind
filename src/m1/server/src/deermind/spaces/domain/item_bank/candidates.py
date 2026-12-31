"""从已固定的教材节点和本次用题核验记录构造待管理员核对的题目。"""

import re
from collections import defaultdict
from uuid import UUID

from pydantic import ValidationError
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncConnection

from deermind.product.public.material_editions import ContentNode
from deermind.spaces.domain.item_bank.public import (
    BankItemContent,
    BankUnit,
    GeneratedOrigin,
    TextbookClip,
    TextbookOrigin,
    WorkedSolution,
)

_VISUAL = {"image", "diagram", "table", "chart"}
_MATERIAL = _VISUAL | {"paragraph", "formula", "caption"}
_DIRECTORY_TITLE = re.compile(
    r"(?:练一练|练习(?:题|[一二三四五六七八九十0-9]+)?|巩固练习|巩固与应用|随堂练习|试一试)"
)


def _text(node: ContentNode, key: str = "text") -> str:
    value = (node.content or {}).get(key)
    return value.strip() if isinstance(value, str) else ""


def _clip(node: ContentNode, unit: str | None, solution: UUID | None) -> TextbookClip | None:
    raw = (node.content or {}).get("source_clip")
    if not isinstance(raw, dict):
        return None
    try:
        clip = TextbookClip.model_validate(
            {
                "node_id": node.node_id,
                "page_id": raw.get("page_id"),
                "box": raw.get("box"),
                "role": "solution" if solution else "unit" if unit else "statement",
                "unit_key": unit,
                "solution_node_id": solution,
            }
        )
    except ValidationError:
        return None
    return clip if clip.page_id in node.covered_page_ids else None


def _overlaps(left: TextbookClip, right: TextbookClip) -> bool:
    a, b, c, d = left.box
    x0, y0, x1, y1 = right.box
    return left.page_id == right.page_id and max(a, x0) < min(c, x1) and max(b, y0) < min(d, y1)


def textbook_items(tree: UUID, nodes: list[ContentNode]) -> list[BankItemContent]:
    """每道例题或习题独立提取，题解子树不进入学生题面，图表缺失留给审核。"""
    children: dict[UUID | None, list[ContentNode]] = defaultdict(list[ContentNode])
    for node in nodes:
        children[node.parent_id].append(node)
    for siblings in children.values():
        siblings.sort(key=lambda n: n.sibling_order)

    # 目录中的「练一练」可能包含多道独立编号题，普通自然段也可能是附有多解的例题。
    index = {node.node_id: node for node in nodes}
    groups: set[UUID] = set()
    roots: set[UUID] = set()
    inside_question: set[UUID] = set()
    # 输入可按任意数据库顺序返回；章、题和同题各部分均沿原树的阅读次序处理。
    ordered: list[ContentNode] = []
    queue = list(reversed(children[None]))
    while queue:
        node = queue.pop()
        ordered.append(node)
        if node.node_kind != "solution":
            queue.extend(reversed(children[node.node_id]))
    for node in ordered:
        nested = children.get(node.node_id, [])
        label = _text(node)
        questions = [n for n in nested if n.node_kind == "subquestion"]
        if node.parent_id in roots or node.parent_id in inside_question:
            inside_question.add(node.node_id)
        directory = node.node_kind == "group" or (
            node.node_kind == "exercise" and _DIRECTORY_TITLE.fullmatch(label)
        )
        if directory and (
            any(n.node_kind in {"exercise", "example"} for n in nested)
            or (questions and all(re.match(r"^\s*\d+[.．、]", _text(q)) for q in questions))
        ):
            groups.add(node.node_id)
            roots.update(q.node_id for q in questions)
        elif (
            node.node_kind in {"exercise", "example"}
            or (node.node_kind == "group" and questions)
            or (
                node.node_kind == "paragraph"
                and node.node_id not in inside_question
                and any(n.node_kind == "solution" for n in nested)
            )
        ):
            roots.add(node.node_id)
        elif (
            node.node_kind == "subquestion"
            and node.parent_id
            and index[node.parent_id].node_kind in {"book", "chapter", "section", "unit"}
        ):
            roots.add(node.node_id)

    result: list[BankItemContent] = []
    boundaries = roots | groups
    for question in ordered:
        if question.node_id not in roots:
            continue
        shared: list[ContentNode] = []
        if question.parent_id in groups:
            assert question.parent_id is not None
            # 第一题前的共用材料适用于全组，题间材料不可据此归给其他题。
            for sibling in children[question.parent_id]:
                if sibling.node_id in roots:
                    break
                if sibling.node_kind in _MATERIAL:
                    shared.append(sibling)
            group = index[question.parent_id]
            group_text = _text(group)
            if (
                (group.content or {}).get("teaching_role") != "open_question"
                and not _DIRECTORY_TITLE.fullmatch(group_text)
                and (
                    re.search(r"[。；：，、\d]", group_text)
                    or (group.content or {}).get("source_clip")
                )
            ):
                shared.insert(0, group)
        item = _assemble_item(tree, question, shared, children, boundaries)
        if item:
            result.append(item)
    return result


def _assemble_item(
    tree: UUID,
    question: ContentNode,
    shared: list[ContentNode],
    children: dict[UUID | None, list[ContentNode]],
    boundaries: set[UUID],
) -> BankItemContent | None:
    """按题内层级组合题面、小问及原解，隔离其他题与包含答案的选区。"""
    statements: list[str] = []
    prompts: dict[str, list[str]] = {}
    solutions: dict[UUID, tuple[str | None, list[str]]] = {}
    used: list[ContentNode] = []
    gaps: list[str] = []
    clips: list[TextbookClip] = []
    work: list[tuple[ContentNode, str | None, UUID | None]] = [(question, None, None)]
    work.extend((node, None, None) for node in reversed(shared))
    while work:
        node, unit, solution = work.pop()
        used.append(node)
        if not solution and node.node_kind == "subquestion" and node.node_id != question.node_id:
            unit = str(node.node_id)
            prompts[unit] = []
        if node.node_kind == "solution":
            solution = node.node_id
            solutions[solution] = (unit, [])
        value = _text(node)
        if value:
            dest = solutions[solution][1] if solution else prompts[unit] if unit else statements
            dest.append(value)
            if re.search("无法辨认|无法辨识|字迹不清|待核对|数据缺失|条件缺失", value):
                gaps.append(f"原文中有待核对的内容（节点 {node.node_id}）。")
        clip = _clip(node, unit, solution)
        if clip:
            clips.append(clip)
        elif node.node_kind in _VISUAL or (node.content or {}).get("source_clip") is not None:
            gaps.append(f"原图选区缺失或无效，请从原页核对（节点 {node.node_id}）。")
        if node.node_id in boundaries and node.node_id != question.node_id:
            continue
        for child in reversed(children.get(node.node_id, [])):
            if child.node_id not in boundaries:
                work.append((child, unit, solution))
    pages = list(dict.fromkeys(page for node in used for page in node.covered_page_ids))
    if not pages:
        return None
    # 旧树可能在同一大框里圈入题干与答案。管理员仍可回原页，学生题面只保留安全的选区。
    private = [c for c in clips if c.role == "solution"]
    mixed = {
        c.node_id
        for c in clips
        if c.role != "solution" and any(_overlaps(c, answer) for answer in private)
    }
    if mixed:
        clips = [c for c in clips if c.node_id not in mixed]
        gaps.extend(f"题图选区含有教材原解，请重新分开（节点 {key}）。" for key in sorted(mixed))
    if not _text(question) and not any(c.node_id == question.node_id for c in clips):
        gaps.append("请从原页补全题干。")
    for key, lines in [(None, statements), *prompts.items()]:
        if any(re.search("如图|图中|根据图|看图|右图|下表|上表", line) for line in lines):
            if not any(c.role != "solution" and c.unit_key == key for c in clips):
                gaps.append(f"题面提到的图表缺少对应选区（节点 {key or question.node_id}）。")
    label = "教材例题" if question.node_kind == "example" else "教材习题"
    units: list[BankUnit] = []
    for key, parts in prompts.items():
        has_clip = any(c.role == "unit" and c.unit_key == key for c in clips)
        if not parts and not has_clip:
            gaps.append("请从原页补全小问的文字或作品要求。")
        units.append(
            BankUnit(
                key=key, prompt="\n".join(parts) or ("见小问原图" if has_clip else "待补全设问")
            )
        )
    for identity, (_, parts) in solutions.items():
        if not parts:
            if any(c.solution_node_id == identity for c in clips):
                parts.append("见教材原解图。")
            else:
                gaps.append(f"教材原解缺少文字和选区（节点 {identity}）。")
    if not units:
        units = [BankUnit()]
    for identity, (key, parts) in solutions.items():
        if not parts:
            continue
        if key is None and len(units) > 1:
            gaps.append(f"请核实原解所属小问（节点 {identity}）。")
            continue
        owner = next(u for u in units if key is None or u.key == key)
        owner.solutions.append(
            WorkedSolution(content="\n".join(parts), origin="textbook", source_node_id=identity)
        )
    return BankItemContent(
        title=(_text(question, "short_title") or _text(question) or label)[:100],
        statement="\n".join(statements) or label,
        units=units,
        missing_materials=gaps,
        source=TextbookOrigin(
            kind="textbook",
            tree_id=tree,
            question_node_id=question.node_id,
            node_ids=[n.node_id for n in used],
            page_ids=pages,
            clips=clips,
        ),
    )


def generated_content(
    identity: UUID,
    check: UUID,
    title: str,
    statement: str,
    unit_key: str,
    answer_basis: str | None,
    solution: str | None,
) -> BankItemContent:
    return BankItemContent(
        title=title,
        statement=statement,
        units=[
            BankUnit(
                key=unit_key,
                answer_basis=answer_basis,
                solutions=[WorkedSolution(content=solution, origin="system")] if solution else [],
            )
        ],
        source=GeneratedOrigin(kind="generated", generated_id=identity, check_id=check),
    )


async def generated_items(
    db: AsyncConnection, course: UUID, check: UUID | None = None
) -> list[BankItemContent]:
    """只读取本课程成功供出且有独立核验记录的生成题；绝不跨空间返回学生作答。"""
    rows = await db.execute(
        text("""
        SELECT a.artifact_id,a.payload
        FROM domain.artifact a JOIN domain.supply_batch b ON b.input_artifact_id::text=
            a.input_ref->>'id'
        CROSS JOIN LATERAL jsonb_array_elements(b.items) supplied
        WHERE a.kind='use_check' AND a.payload->>'course_id'=:course
            AND a.payload->>'generated'='true' AND a.payload->>'result'='passed'
            AND a.payload->>'ai_candidate_ref' IS NOT NULL
            AND supplied->>'source'='generated'
            AND supplied #>> '{use_check_ref,id}'=a.artifact_id::text
            AND supplied #>> '{task_instance_ref,id}'=a.payload->>'item_id'
            AND (CAST(:check AS uuid) IS NULL OR a.artifact_id=:check)
        ORDER BY a.created_at DESC,a.artifact_id
    """),
        {"course": str(course), "check": check},
    )
    result: list[BankItemContent] = []
    for row in rows:
        p = row.payload
        if p.get("bank_content"):
            result.append(BankItemContent.model_validate(p["bank_content"]))
            continue
        result.append(
            generated_content(
                UUID(p["item_id"]),
                row.artifact_id,
                p["title"],
                p["prompt"],
                p["unit_key"],
                p["answer_basis"],
                p["solution"],
            )
        )
    return result
