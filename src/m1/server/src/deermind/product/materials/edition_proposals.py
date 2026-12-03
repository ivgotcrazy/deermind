"""将模型的局部节点编号绑定到教材和原页，组装可校验的内容树。"""

import json
from uuid import UUID, uuid5

from deermind.abstractions.events import FactModel
from deermind.abstractions.material_intake import JsonUUID
from deermind.product.materials.content_tree import validate_tree
from deermind.product.materials.teaching_model import belongs_to_chapter, invalid, validate_model
from deermind.product.materials.teaching_reviews import legacy_finding, pending_review
from deermind.product.public.material_editions import (
    BookPage,
    CapabilityTask,
    ContentNode,
    ModelKnowledge,
    ModelTask,
    NodeKind,
    ReviewFinding,
    TeachingDependency,
    TeachingModel,
    TeachingReview,
)
from pydantic import Field, JsonValue

TEACHING_BATCH_SIZE = 4


# 模型用局部键及输入中的页序号指代内容，正式节点身份由程序生成。
class OutlineItem(FactModel):
    key: str
    parent: str
    kind: NodeKind
    text: str
    structured_json: str | None = None
    pages: list[int]
    order: int = Field(ge=1)


# 同批修正允许移除已有节点或更新印刷页标，根和实际原件页由程序掌管。
class OutlineBatch(FactModel):
    nodes: list[OutlineItem]
    remove: list[str] = Field(default_factory=list)
    printed_pages: dict[str, str] = Field(default_factory=dict)


class TeachingReuse(FactModel):
    task_key: str
    source_nodes: list[JsonUUID] = Field(min_length=1)


class TeachingModelBatch(FactModel):
    knowledge: list[ModelKnowledge]
    tasks: list[CapabilityTask]
    reuse: list[TeachingReuse] = Field(default_factory=list[TeachingReuse])
    gaps: list[ReviewFinding]

    @classmethod
    def from_saved(cls, value: dict[str, JsonValue]) -> "TeachingModelBatch":
        """恢复生成中已保存的候选，兼容旧用途产生的纯文本缺口。"""
        gaps = value.get("gaps")
        if isinstance(gaps, list):
            value = {
                **value,
                "gaps": [
                    legacy_finding(gap).model_dump(mode="json") if isinstance(gap, str) else gap
                    for gap in gaps
                ],
            }
        return cls.model_validate(value)


def assemble_teaching_draft(
    edition: UUID, batches: list[TeachingModelBatch], nodes: list[ContentNode]
) -> tuple[TeachingModel, list[TeachingReview]]:
    """按已发布原文校对生成稿。隔离错误引用，保留任务并留下必须核对的说明。"""
    index = {node.node_id: node for node in nodes}
    sections = {node.node_id for node in nodes if node.node_kind in {"unit", "chapter", "section"}}
    reviews: dict[str, TeachingReview] = {}
    keys = {t.key for batch in batches for t in batch.tasks}
    parents = {n.node_id: n.parent_id for n in nodes}
    tasks: list[ModelTask] = []
    reused: dict[str, list[UUID]] = {}

    def add(finding: ReviewFinding) -> None:
        review = pending_review(edition, finding)
        reviews[review.key] = review

    def problem(title: str, detail: str, sources: list[UUID], related: list[str]) -> None:
        add(
            ReviewFinding(
                title=title,
                detail=detail,
                kind="model",
                node_ids=list(dict.fromkeys(s for s in sources if s in index)),
                task_keys=list(dict.fromkeys(k for k in related if k in keys)),
            )
        )

    # 模型候选的出处只能来自送入本批的原文，任务键可指本批或已见批次。
    chapters = list(teaching_chapters(nodes).values())
    available_keys: set[str] = set()
    for i, batch in enumerate(batches):
        available_keys.update(t.key for t in batch.tasks)
        start = i * TEACHING_BATCH_SIZE
        supplied = {
            n.node_id for group in chapters[start : start + TEACHING_BATCH_SIZE] for n in group
        }
        for gap in batch.gaps:
            verified_nodes = list(dict.fromkeys(n for n in gap.node_ids if n in supplied))
            verified_keys = list(dict.fromkeys(k for k in gap.task_keys if k in available_keys))
            if (
                set(verified_nodes) != set(gap.node_ids)
                or set(verified_keys) != set(gap.task_keys)
                or (gap.kind != "model" and not verified_nodes)
            ):
                problem(
                    gap.title,
                    gap.detail + " 本项原文或任务引用不完整，请核对。",
                    verified_nodes,
                    verified_keys,
                )
            else:
                add(gap.model_copy(update={"node_ids": verified_nodes, "task_keys": verified_keys}))
        for occurrence in batch.reuse:
            if occurrence.task_key not in keys:
                problem(
                    "复用出处缺少对应任务",
                    f"复用出处未找到任务 {occurrence.task_key}，请核对原文。",
                    occurrence.source_nodes,
                    [],
                )
                continue
            reused.setdefault(occurrence.task_key, []).extend(occurrence.source_nodes)
        for task in batch.tasks:
            if task.chapter_id not in sections:
                raise invalid(f"《{task.name}》选择的章节不在当前教材内容版本内。")
            verified: list[UUID] = []
            excluded: list[str] = []
            for source_id in dict.fromkeys(task.source_nodes):
                if belongs_to_chapter(source_id, task.chapter_id, parents):
                    verified.append(source_id)
                else:
                    other = index.get(source_id)
                    label = (
                        str((other.content or {}).get("text") or source_id)
                        if other
                        else str(source_id)
                    )
                    excluded.append(label[:100])
            if excluded or not verified:
                details = "、".join(excluded) or "未提供原文"
                problem(
                    "核对任务的教材依据",
                    f"《{task.name}》保留了 {len(verified)} 条本章原文。待核对：{details}。"
                    "请核对任务说明和例题，必要时修改任务或重新选择来源。",
                    [*task.source_nodes, task.chapter_id],
                    [task.key],
                )
            valid: list[TeachingDependency] = []
            seen: set[str] = set()
            for dep in task.prerequisites:
                if dep.task_key not in keys or dep.task_key == task.key or dep.task_key in seen:
                    problem(
                        "核对任务先修",
                        f"《{task.name}》需核对前置任务 {dep.task_key}：{dep.reason}",
                        verified or [task.chapter_id],
                        [task.key, dep.task_key],
                    )
                else:
                    seen.add(dep.task_key)
                    valid.append(dep)
            draft = ModelTask.model_validate(task.model_dump())
            tasks.append(
                draft.model_copy(update={"source_nodes": verified, "prerequisites": valid})
            )
    if not tasks:
        raise invalid("本次未提炼出教学任务，请核对所选教材内容。")
    for task in tasks:
        sources = dict.fromkeys([*task.reuse_nodes, *reused.get(task.key, [])])
        task.reuse_nodes[:] = [s for s in sources if s in index and s not in task.source_nodes]
        if any(s not in index for s in sources):
            problem(
                "复用出处缺失",
                f"《{task.name}》的复用出处未在教材中找到，请核对。",
                task.source_nodes or [task.chapter_id],
                [task.key],
            )
    concepts = [k for batch in batches for k in batch.knowledge]
    knowledge_names = {k.key: k.name for k in concepts}
    for label in ("知识", "任务"):
        by_name: dict[str, list[ModelTask]] = {}
        for task in tasks:
            name = knowledge_names.get(task.knowledge_key or "") if label == "知识" else task.name
            if name:
                by_name.setdefault(name, []).append(task)
        for name, matches in by_name.items():
            if len(matches) > 1:
                problem(
                    f"核对同名{label}《{name}》",
                    f"全书有同名{label}《{name}》，请核对含义、要求及复用出处。",
                    [s for t in matches for s in (t.source_nodes or [t.chapter_id])],
                    [t.key for t in matches],
                )
    model = TeachingModel(knowledge=concepts, tasks=tasks)
    validate_model(model, nodes)
    return model, list(reviews.values())


def teaching_chapters(nodes: list[ContentNode]) -> dict[UUID, list[ContentNode]]:
    """按阅读顺序归入最近章节，用于生成取材及回查该批真实可见的节点。"""
    children: dict[UUID | None, list[ContentNode]] = {}
    for node in nodes:
        children.setdefault(node.parent_id, []).append(node)
    grouped: dict[UUID, list[ContentNode]] = {}
    pending: list[tuple[ContentNode, UUID | None]] = [
        (n, None) for n in reversed(children.get(None, []))
    ]
    while pending:
        node, owner = pending.pop()
        if node.node_kind in {"chapter", "section", "unit"}:
            owner = node.node_id
            grouped[owner] = []
        if owner is not None:
            grouped[owner].append(node)
        ordered = sorted(children.get(node.node_id, []), key=lambda n: n.sibling_order)
        pending.extend((child, owner) for child in reversed(ordered))
    return grouped


def assemble(
    identity: UUID,
    pages: list[BookPage],
    batches: list[OutlineBatch],
    original: list[ContentNode] | None = None,
) -> tuple[list[ContentNode], list[BookPage]]:
    """将多批提案的局部键合并到同一内容树并校验实际原页覆盖，支持修订已有树。"""
    existing = {str(n.node_id): n for n in original or []}
    root = next(
        (n.node_id for n in existing.values() if n.parent_id is None), uuid5(identity, "book")
    )

    def identify(key: str) -> UUID:
        if key == "book":
            return root
        return existing[key].node_id if key in existing else uuid5(identity, key)

    nodes = {n.node_id: n for n in existing.values()}
    nodes[root] = ContentNode(
        node_id=root,
        parent_id=None,
        node_kind="book",
        sibling_order=1,
        content=None,
        covered_page_ids=[p.page_id for p in pages],
    )
    labels: dict[str, str] = {}
    valid_pages = {p.page_id for p in pages}
    for batch in batches:
        labels.update(batch.printed_pages)
        for key in batch.remove:
            if key not in existing or identify(key) == root:
                raise ValueError("修正引用了不存在或不可移除的节点。")
            nodes.pop(identify(key), None)
        for item in batch.nodes:
            if item.kind == "book" and item.key == "book" and not item.parent:
                # 根节点绑定整本教材的原页，由程序生成。
                continue
            if item.kind == "book" or not item.parent or not item.key or item.key == "book":
                raise ValueError("原文节点的类型或父节点无效。")
            content: dict[str, JsonValue] = {"text": item.text} if item.text else {}
            if item.structured_json:
                structured = json.loads(item.structured_json)
                if not isinstance(structured, dict):
                    raise ValueError("图表或公式正文必须是对象。")
                content["structure"] = structured
            identifier = identify(item.key)
            if any(p < 1 or p > len(pages) for p in item.pages):
                raise ValueError("原页序号不属于本版教材。")
            node = ContentNode(
                node_id=identifier,
                parent_id=identify(item.parent),
                node_kind=item.kind,
                sibling_order=item.order,
                content=content or None,
                covered_page_ids=[pages[p - 1].page_id for p in item.pages],
            )
            if not set(node.covered_page_ids) <= valid_pages:
                raise ValueError("原页引用超出教材范围。")
            nodes[identifier] = node
    # 沿父链向上合并原页，遇到重复祖先即拒绝成环的提案。
    coverage = {key: set(node.covered_page_ids) for key, node in nodes.items()}
    for key, node in nodes.items():
        parent = node.parent_id
        seen = {key}
        while parent is not None:
            if parent in seen or parent not in nodes:
                raise ValueError("教材内容有环或缺少父节点。")
            coverage[parent].update(node.covered_page_ids)
            seen.add(parent)
            parent = nodes[parent].parent_id
    ranked = {p.page_id: i for i, p in enumerate(pages)}
    rows = [
        node.model_copy(update={"covered_page_ids": sorted(coverage[key], key=ranked.__getitem__)})
        for key, node in nodes.items()
    ]
    if len(rows) <= 1 or not valid_pages <= {
        p for n in rows if n.parent_id for p in n.covered_page_ids
    }:
        raise ValueError("模型未完整处理给定教材页。")
    if original is None and len(batches) > 1:
        # 模型给出批内阅读顺序。整书重排以节点覆盖的首张原页优先，同页沿用批内顺序。
        siblings: dict[UUID | None, list[ContentNode]] = {}
        for node in rows:
            if node.parent_id is not None and node.covered_page_ids:
                siblings.setdefault(node.parent_id, []).append(node)
        orders: dict[UUID, int] = {}
        for group in siblings.values():
            group.sort(key=lambda n: (ranked[n.covered_page_ids[0]], n.sibling_order))
            for position, node in enumerate(group, 1):
                orders[node.node_id] = position
        rows = [
            n.model_copy(update={"sibling_order": orders.get(n.node_id, n.sibling_order)})
            for n in rows
        ]
    validate_tree(rows, pages)
    return rows, [
        p.model_copy(update={"printed": labels.get(str(i), p.printed)})
        for i, p in enumerate(pages, 1)
    ]
