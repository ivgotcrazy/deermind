"""将模型的局部节点编号绑定到教材和原页，组装可校验的内容树。"""

import json
from uuid import UUID, uuid5

from deermind.abstractions.events import FactModel
from deermind.product.materials.content_tree import validate_tree
from deermind.product.materials.teaching_model import belongs_to_chapter, invalid, validate_model
from deermind.product.public.material_editions import (
    BookPage,
    ContentNode,
    ModelMethod,
    NodeKind,
    TeachingModel,
)
from pydantic import Field, JsonValue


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


class TeachingModelBatch(TeachingModel):
    gaps: list[str]


def draft_methods(
    task_key: str, task_name: str, methods: list[ModelMethod], known: set[str], issues: list[str]
) -> list[ModelMethod]:
    """整本汇总后再核对跨批依赖。无效边保留原因供编辑核对，不代猜目标。"""
    result = []
    for method in methods:
        seen: set[str] = set()
        valid = []
        for dep in method.dependencies:
            key = dep.task_key
            if key not in known or key == task_key or key in seen:
                issues.append(
                    f"《{task_name}》的「{method.name}」需要核对前置任务 {key}。"
                    f"模型给出的依据：{dep.reason}。请确认或重新选择前置任务。"
                )
                continue
            valid.append(dep)
            seen.add(key)
        result.append(method.model_copy(update={"dependencies": valid}))
    return result


def assemble_teaching_draft(
    batches: list[TeachingModelBatch], nodes: list[ContentNode]
) -> tuple[TeachingModel, list[str]]:
    """按已发布原文校对生成稿。隔离错误引用，保留任务并留下必须核对的说明。"""
    index = {node.node_id: node for node in nodes}
    sections = {node.node_id for node in nodes if node.node_kind in {"unit", "chapter", "section"}}
    issues = [gap for batch in batches for gap in batch.gaps]
    keys = {t.key for batch in batches for t in batch.tasks}
    parents = {n.node_id: n.parent_id for n in nodes}
    tasks = []
    for batch in batches:
        for task in batch.tasks:
            if task.chapter_id not in sections:
                raise invalid(f"《{task.name}》选择的章节不在当前教材内容版本内。")
            verified = []
            excluded = []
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
                issues.append(
                    f"《{task.name}》保留了 {len(verified)} 条本章原文。待核对：{details}。"
                    "请核对任务说明和例题，必要时修改任务或重新选择来源。"
                )
            methods = draft_methods(task.key, task.name, task.methods, keys, issues)
            tasks.append(task.model_copy(update={"source_nodes": verified, "methods": methods}))
    if not tasks:
        raise invalid("本次未提炼出教学任务，请核对所选教材内容。")
    model = TeachingModel(knowledge=[k for batch in batches for k in batch.knowledge], tasks=tasks)
    validate_model(model, nodes)
    return model, list(dict.fromkeys(issues))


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
