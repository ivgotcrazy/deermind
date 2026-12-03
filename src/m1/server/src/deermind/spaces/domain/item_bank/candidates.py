"""从已固定的教材节点和本次用题核验记录构造待管理员核对的题目。"""

from collections import defaultdict
from re import match, search
from uuid import UUID

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncConnection

from deermind.product.public.material_editions import ContentNode
from deermind.spaces.domain.item_bank.public import (
    BankItemContent,
    BankUnit,
    GeneratedOrigin,
    TextbookOrigin,
    WorkedSolution,
)


def textbook_items(tree: UUID, nodes: list[ContentNode]) -> list[BankItemContent]:
    """每道例题或习题独立提取，题解子树不进入学生题面，图表缺失留给审核。"""
    children: dict[UUID, list[ContentNode]] = defaultdict(list[ContentNode])
    for node in nodes:
        if node.parent_id:
            children[node.parent_id].append(node)

    # 目录中的「练一练」可能包含多道独立编号题，普通自然段也可能是附有多解的例题。
    index = {node.node_id: node for node in nodes}
    groups: set[UUID] = set()
    roots: set[UUID] = set()
    for node in nodes:
        nested = children.get(node.node_id, [])
        label = str((node.content or {}).get("text", "")).strip()
        questions = [n for n in nested if n.node_kind == "subquestion"]
        if (
            node.node_kind in {"exercise", "group"}
            and match(r"^(练一练|练习(?:题|[一二三四五六七八九十0-9]+)?|巩固练习|随堂练习)$", label)
            and questions
            and all(
                match(r"^\s*\d+[.．、]", str((q.content or {}).get("text", ""))) for q in questions
            )
        ):
            groups.add(node.node_id)
            roots.update(q.node_id for q in questions)
        elif node.node_kind in {"exercise", "example"} or (
            node.node_kind == "paragraph" and any(n.node_kind == "solution" for n in nested)
        ):
            roots.add(node.node_id)
        elif (
            node.node_kind == "subquestion"
            and node.parent_id
            and index[node.parent_id].node_kind in {"book", "chapter", "section", "unit"}
        ):
            roots.add(node.node_id)

    result: list[BankItemContent] = []
    for question in nodes:
        if question.node_id not in roots:
            continue
        statements: list[str] = []
        prompts: dict[str, list[str]] = {}
        solutions: dict[UUID, tuple[str | None, list[str]]] = {}
        used: list[ContentNode] = []
        gaps: list[str] = []
        work: list[tuple[ContentNode, str | None, UUID | None]] = [(question, None, None)]
        if question.parent_id in groups:
            assert question.parent_id is not None
            used.append(index[question.parent_id])
            # 同一题组的公共材料按原序放在本题前，只选共享输入，不卷入兄弟题的解法。
            work.extend(
                (node, None, None)
                for node in reversed(children[question.parent_id])
                if node.node_kind
                in {"paragraph", "formula", "table", "chart", "diagram", "image", "caption"}
            )
        while work:
            node, unit, solution = work.pop()
            used.append(node)
            if node.node_kind == "subquestion" and node.node_id != question.node_id:
                unit = str(node.node_id)
                prompts[unit] = []
            if node.node_kind == "solution":
                solution = node.node_id
                solutions[solution] = (unit, [])
            value = (node.content or {}).get("text")
            if isinstance(value, str) and value.strip():
                dest = solutions[solution][1] if solution else prompts[unit] if unit else statements
                dest.append(value.strip())
            if node.node_kind in {"image", "diagram", "table", "chart"}:
                gaps.append(f"请核对并补全原件中的图表内容（节点 {node.node_id}）。")
            for child in reversed(children.get(node.node_id, [])):
                if child.node_id not in roots and child.node_id not in groups:
                    work.append((child, unit, solution))
        pages = list(dict.fromkeys(page for node in used for page in node.covered_page_ids))
        if not pages:
            continue
        if not statements and not prompts:
            gaps.append("请从原页补全题干。")
        if any(search("如图|图中|根据图|看图|右图|下表|上表", line) for line in statements):
            gaps.append("请核对题面提到的图表已完整呈现。")
        label = "教材例题" if question.node_kind == "example" else "教材习题"
        units: list[BankUnit] = []
        for key, parts in prompts.items():
            if not parts:
                gaps.append("请从原页补全小问的文字或作品要求。")
            units.append(BankUnit(key=key, prompt="\n".join(parts) or "待补全设问"))
        result.append(
            BankItemContent(
                title=str((question.content or {}).get("text") or label)[:100],
                statement="\n".join(statements) or label,
                units=units or [BankUnit()],
                solutions=[
                    WorkedSolution(
                        content="\n".join(parts), origin="textbook", unit_keys=[key] if key else []
                    )
                    for key, parts in solutions.values()
                    if parts
                ],
                missing_materials=gaps,
                source=TextbookOrigin(
                    kind="textbook",
                    tree_id=tree,
                    node_ids=[n.node_id for n in used],
                    page_ids=pages,
                ),
            )
        )
    return result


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
        result.append(
            BankItemContent(
                title=p["title"],
                statement=p["prompt"],
                units=[BankUnit(key=p["unit_key"], answer_basis=p["answer_basis"])],
                solutions=[WorkedSolution(content=p["solution"], origin="system")]
                if p["solution"]
                else [],
                source=GeneratedOrigin(
                    kind="generated", generated_id=UUID(p["item_id"]), check_id=row.artifact_id
                ),
            )
        )
    return result
