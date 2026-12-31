"""从教材快照按版提取公开教材文字与正式知识、任务。草稿不进入课程检索。"""

from uuid import UUID

from deermind.abstractions.retrieval import Documents, Fragment, Source
from deermind.product.materials.editions import read_edition
from deermind.product.public.material_editions import ContentNode, Edition, TeachingModel
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncConnection


def passage(node: ContentNode) -> str:
    body = node.content or {}
    return " ".join(
        dict.fromkeys(
            v.strip()
            for k in ("short_title", "title", "text", "description")
            if isinstance(v := body.get(k), str) and v.strip()
        )
    )


def chapter_nodes(tree: Edition, chapter: UUID) -> set[UUID]:
    """已知章节直接按结构取全，不依赖向量或候选窗口。"""
    if (
        tree.kind != "tree"
        or tree.status != "published"
        or not any(
            n.node_id == chapter and n.node_kind in {"book", "unit", "section"} for n in tree.nodes
        )
    ):
        raise ValueError("Unknown chapter in adopted edition")
    children: dict[UUID, list[UUID]] = {}
    for n in tree.nodes:
        if n.parent_id is not None:
            children.setdefault(n.parent_id, []).append(n.node_id)
    todo = [chapter]
    result: set[UUID] = set()
    while todo:
        node = todo.pop()
        if node in result:
            raise ValueError("Invalid chapter ancestry")
        result.add(node)
        todo.extend(children.get(node, []))
    return result


def adopted(tree: Edition, model: Edition, chapter: UUID | None = None) -> Documents:
    """传入已获准使用的两版。章节范围以主教学章节为准，复用出处不扩大范围。"""
    if (
        tree.kind != "tree"
        or model.kind != "extraction"
        or tree.status != "published"
        or model.status != "published"
        or model.textbook_id != tree.textbook_id
        or model.tree_id != tree.edition_id
        or not isinstance(model.teaching, TeachingModel)
    ):
        raise ValueError("Inconsistent course editions")
    docs = documents(tree) | documents(model)
    if chapter is None:
        return docs
    nodes = chapter_nodes(tree, chapter)
    keys = {str(n) for n in nodes}
    tasks = [t for t in model.teaching.tasks if t.chapter_id in nodes]
    allowed = {
        "material": keys,
        "task": {t.key for t in tasks},
        "kc": {
            k.key
            for k in model.teaching.knowledge
            if k.chapter_id in nodes
            or (k.chapter_id is None and any(t.knowledge_key == k.key for t in tasks))
        },
    }
    return {s: parts for s, parts in docs.items() if s.key in allowed[s.kind]}


def documents(value: Edition) -> Documents:
    """保留父级定位和原页引用。相同正文出现在不同版时仍有不同来源。"""
    docs: Documents = {}
    if value.status != "published":
        return docs
    version = str(value.edition_id)
    if value.kind == "tree":
        nodes = {n.node_id: n for n in value.nodes}
        for n in value.nodes:
            own = passage(n)
            if not own:
                continue
            chain = [own]
            refs = [str(p) for p in n.covered_page_ids]
            parent = n.parent_id
            seen = {n.node_id}
            while parent is not None:
                if parent in seen or parent not in nodes:
                    raise ValueError("Invalid textbook ancestry")
                seen.add(parent)
                ancestor = nodes[parent]
                refs.append(str(parent))
                if content := passage(ancestor):
                    chain.append(content)
                parent = ancestor.parent_id
            source = Source("material", str(n.node_id), version, value.revision)
            docs[source] = [Fragment("node", "material", "\n".join(reversed(chain)), tuple(refs))]
    elif isinstance(value.teaching, TeachingModel):
        for k in value.teaching.knowledge:
            source = Source("kc", k.key, version, value.revision)
            refs = tuple(str(n) for n in [*k.source_nodes, *k.reuse_nodes]) or tuple(
                dict.fromkeys(
                    str(n)
                    for t in value.teaching.tasks
                    if t.knowledge_key == k.key
                    for n in [*t.source_nodes, *t.reuse_nodes]
                )
            )
            docs[source] = [
                Fragment("kc", "definition", "\n".join([k.name, k.meaning, k.applicability]), refs)
            ]
        for task in value.teaching.tasks:
            source = Source("task", task.key, version, value.revision)
            refs = tuple(str(n) for n in [*task.source_nodes, *task.reuse_nodes])
            body = [task.name, task.description, *(r.text for r in task.capability_requirements)]
            formal = next(
                (e.assessment_requirements for e in value.entries if e.task_key == task.key), None
            )
            if formal:
                body.extend([formal.understanding_text() or "", formal.transfer_text() or ""])
            docs[source] = [Fragment("task", "definition", "\n".join(body), refs)]
    return docs


async def book_snapshot(db: AsyncConnection, book: UUID) -> tuple[UUID, Documents]:
    """按所属课程回读已发布的各版。只在确认归属后才允许替换。"""
    course = await db.scalar(
        text("SELECT course_id FROM product.textbook WHERE textbook_id=:id"), {"id": book}
    )
    if not isinstance(course, UUID):
        raise ValueError("Unknown textbook")
    # 不同教材通知可能同时指向同一课程。先串行，再读取整组最新快照。
    await db.execute(
        text("SELECT pg_advisory_xact_lock(hashtextextended('retrieval:' || :key,0))"),
        {"key": str(course)},
    )
    ids = await db.execute(
        text("""
        SELECT textbook_id,edition_id FROM product.material_edition
        JOIN product.textbook USING(textbook_id)
        WHERE course_id=:course AND material_edition.status='published' ORDER BY edition_id
    """),
        {"course": course},
    )
    docs: Documents = {}
    for b, e in ids:
        docs.update(documents(await read_edition(db, b, e)))
    return course, docs


async def current(db: AsyncConnection, course: UUID, source: Source) -> bool:
    return bool(
        await db.scalar(
            text("""
        SELECT 1 FROM product.material_edition e JOIN product.textbook t USING(textbook_id)
        WHERE t.course_id=:course AND e.edition_id=:version AND e.revision=:revision
              AND e.status='published' AND e.kind=:kind
    """),
            dict(
                course=course,
                version=UUID(source.version),
                revision=source.revision,
                kind="tree" if source.kind == "material" else "extraction",
            ),
        )
    )
