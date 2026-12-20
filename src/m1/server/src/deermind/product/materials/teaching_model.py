"""校验教材教学图，在发布时为该版本构造领域定义及直接检验路径。"""

from graphlib import CycleError, TopologicalSorter
from uuid import UUID, uuid5

from deermind.foundation.system.public.errors import RequestError
from deermind.product.public.material_editions import ContentNode, MapTask, TeachingModel
from deermind.spaces.domain.public import (
    ConfirmKCPathRequest,
    DefinitionContent,
    KnowledgeComponent,
    KnowledgeRef,
    MemberRef,
    Prerequisite,
    RelatedKnowledge,
    TaskAssessmentRequirements,
    TaskDefinition,
    TaskRef,
    TransferRequirements,
    check_requirement_coverage,
    paragraph,
)


def invalid(message: str) -> RequestError:
    """将教学图或内容校验失败映射为可展示的编辑错误。"""
    return RequestError(422, "invalid_teaching", message)


def belongs_to_chapter(source: UUID, chapter: UUID, parents: dict[UUID, UUID | None]) -> bool:
    """从原文沿父链核对章、节归属，缺失节点或损坏的父链不能作为来源。"""
    seen: set[UUID] = set()
    cursor: UUID | None = source
    while cursor is not None and cursor in parents and cursor not in seen:
        if cursor == chapter:
            return True
        seen.add(cursor)
        cursor = parents[cursor]
    return False


def validate_model(
    model: TeachingModel, nodes: list[ContentNode], *, previous: TeachingModel | None = None
) -> list[str]:
    """校验同版知识配对、章节依据和必备先修，返回先修在前的任务键。"""
    tasks = {t.key: t for t in model.tasks}
    knowledge = {k.key for k in model.knowledge}
    if len(tasks) != len(model.tasks) or len(knowledge) != len(model.knowledge):
        raise invalid("同版任务或知识标识重复。")
    prior = {t.key: t for t in previous.tasks} if previous else {}
    paired: set[str] = set()
    edges: dict[str, set[str]] = {}
    parents = {n.node_id: n.parent_id for n in nodes}
    sections = {n.node_id for n in nodes if n.node_kind in {"section", "chapter", "unit"}}
    for task in tasks.values():
        if task.methods:
            raise invalid(f"《{task.name}》含旧版任务方法，请核对任务要求并将具体解法收录到题目。")
        if len({r.id for r in task.requirements}) != len(task.requirements):
            raise invalid(f"《{task.name}》的完成要求编号重复。")
        key = task.knowledge_key
        if task.task_type == "knowledge":
            if not key or key not in knowledge:
                raise invalid(f"《{task.name}》须直接考查本版的一个知识。")
            paired.add(key)
        elif key is not None:
            raise invalid(f"应用任务《{task.name}》不能直接绑定知识。")
        if task.chapter_id not in sections:
            raise invalid(f"《{task.name}》的主教学章节不存在。")
        if any(not belongs_to_chapter(s, task.chapter_id, parents) for s in task.source_nodes):
            raise invalid(f"《{task.name}》的原文来源不属于主教学章节。")
        if any(s not in parents or s in task.source_nodes for s in task.reuse_nodes):
            raise invalid(f"《{task.name}》的复用出处缺失或已登记为主教学来源。")
        related: set[str] = set()
        for item in task.related_knowledge:
            if (
                item.knowledge_key not in knowledge
                or item.knowledge_key in related
                or item.knowledge_key == key
            ):
                raise invalid(f"《{task.name}》的关联知识缺失、重复或已是直接考查的知识。")
            related.add(item.knowledge_key)
        for link in [*task.related_knowledge, *task.prerequisites]:
            if len(set(link.source_nodes)) != len(link.source_nodes) or any(
                n not in parents for n in link.source_nodes
            ):
                raise invalid(f"《{task.name}》的关系出处重复或不属于本版教材。")
        deps: set[str] = set()
        for dep in task.prerequisites:
            # 未改动的历史先修允许没有逐条出处。新编辑的关系必须有教材依据。
            old = prior.get(task.key)
            if (
                previous is not None
                and not dep.source_nodes
                and (not old or dep not in old.prerequisites)
            ):
                raise invalid(f"请为《{task.name}》新增或修改的前置任务选择教材出处。")
            target = tasks.get(dep.task_key)
            if not target or target.key == task.key or target.key in deps:
                raise invalid(f"《{task.name}》的前置任务缺失、重复或引用自身。")
            if task.task_type == "knowledge" and target.task_type != "knowledge":
                raise invalid(f"知识任务《{task.name}》只能依赖知识任务。")
            deps.add(target.key)
        edges[task.key] = deps
    if paired != knowledge:
        raise invalid("每个知识至少需要一个直接考查它的知识任务。")
    seen_links: set[tuple[str, UUID, int, str]] = set()
    # 旧草稿在首次编辑时保留未经逐项判定的练习关系，发布仍执行全部覆盖检查。
    legacy: set[tuple[str, UUID, int, str]] = (
        {
            (prior.task_key, prior.item_id, prior.item_version, prior.unit_key)
            for prior in previous.item_links
            if not prior.requirement_ids and not prior.rationale
        }
        if previous
        else set()
    )
    for link in model.item_links:
        binding = (link.task_key, link.item_id, link.item_version, link.unit_key)
        if link.task_key not in tasks or binding in seen_links:
            raise invalid("配题引用了缺失的任务或重复的作答单元。")
        seen_links.add(binding)
        if (
            binding in legacy
            and not link.can_assess
            and not link.requirement_ids
            and not link.rationale
        ):
            continue
        if previous and link.can_assess and not tasks[link.task_key].requirements:
            raise invalid("请先填写任务完成要求，再登记可评价配题。")
        try:
            check_requirement_coverage(
                tasks[link.task_key].requirements,
                link.requirement_ids,
                link.rationale,
                link.can_assess,
            )
        except ValueError as exc:
            raise invalid(str(exc)) from exc
    try:
        return list(TopologicalSorter(edges).static_order())
    except CycleError as exc:
        chain = " → ".join(tasks[k].name for k in exc.args[1])
        raise invalid(f"前置任务形成循环：{chain}") from exc


def published_task_id(edition: UUID, key: str) -> UUID:
    """在提炼版本的命名空间内由草稿局部键派生任务身份。"""
    return uuid5(edition, "task:" + key)


def published_method_id(task_id: UUID, key: str) -> UUID:
    """在所属任务的命名空间内由方法局部键派生正式身份。"""
    return uuid5(task_id, key)


def build_teaching(
    edition: UUID,
    model: TeachingModel,
    nodes: list[ContentNode],
    *,
    transfer_decisions: dict[str, bool] | None = None,
) -> tuple[list[MapTask], list[tuple[MemberRef, DefinitionContent]], list[ConfirmKCPathRequest]]:
    """形成同版能力、知识及其课程目录。知识任务直接引用 KC，题目和解法另行维护。"""
    order = validate_model(model, nodes)
    if not order:
        raise invalid("请先添加教学任务。")
    concepts = {(k.name, k.meaning.strip(), k.applicability.strip()) for k in model.knowledge}
    if len(concepts) != len(model.knowledge):
        raise invalid("本版有名称、含义和适用条件全部相同的知识，请合并并保留复用出处。")
    signatures = {
        (t.name, t.description.strip(), t.expected_output.strip(), t.completion_conditions.strip())
        for t in model.tasks
    }
    if len(signatures) != len(model.tasks):
        raise invalid("本版有名称、能力目标及合格要求相同的任务，请合并并保留复用出处。")
    tasks = {t.key: t for t in model.tasks}
    refs = {
        key: TaskRef(kind="task", object_id=published_task_id(edition, key), version=1)
        for key in order
    }
    members: list[tuple[MemberRef, DefinitionContent]] = []
    kcs = {
        k.key: KnowledgeRef(kind="kc", object_id=uuid5(edition, "kc:" + k.key), version=1)
        for k in model.knowledge
    }
    names = {k.key: k.name for k in model.knowledge}
    for concept in model.knowledge:
        if not concept.meaning.strip() or not concept.applicability.strip():
            raise invalid(f"请补充知识《{concept.name}》的含义和适用条件。")
        members.append(
            (
                kcs[concept.key],
                KnowledgeComponent(
                    name=concept.name,
                    definition=paragraph(concept.meaning, "definition"),
                    applicability=paragraph(concept.applicability, "definition"),
                ),
            )
        )
    entries: list[MapTask] = []
    sections = {n.node_id for n in nodes if n.node_kind in {"chapter", "section", "unit"}}
    parents = {n.node_id: n.parent_id for n in nodes}
    content = {
        n.node_id
        for n in nodes
        if n.node_kind not in {"book", "unit", "chapter", "section", "heading", "group"}
        and n.content
    }
    for key in order:
        task = tasks[key]
        if not any(s in content for s in task.source_nodes) or not all(
            x.strip() for x in (task.description, task.expected_output, task.completion_conditions)
        ):
            raise invalid(f"请补全《{task.name}》的教材正文依据、能力目标、预期作品和合格要求。")
        for edge in [*task.prerequisites, *task.related_knowledge]:
            if not set(edge.source_nodes) <= content:
                raise invalid(f"请为《{task.name}》的教学关系选择教材正文作为依据。")
        # 无正式裁决时只构造目录预览，不推断正式评估方面。
        assessment = None
        draft = task.assessment_requirements
        if transfer_decisions is not None:
            if draft is None or key not in transfer_decisions:
                raise invalid(f"《{task.name}》缺少评估要求或迁移裁决。")
            enabled = transfer_decisions[key]
            assessment = TaskAssessmentRequirements(
                understanding=draft.understanding,
                transfer=TransferRequirements(
                    enabled=enabled, constraint=draft.transfer_constraint if enabled else None
                ),
            )
        direct = kcs[task.knowledge_key] if task.knowledge_key else None
        prerequisites = [
            Prerequisite(task_ref=refs[d.task_key], reason=d.reason, applies_to="all")
            for d in task.prerequisites
        ]
        members.append(
            (
                refs[key],
                TaskDefinition(
                    name=task.name,
                    assessment_basis="task_requirements",
                    task_type=task.task_type,
                    knowledge_ref=direct,
                    related_knowledge=[
                        RelatedKnowledge(knowledge_ref=kcs[k.knowledge_key], reason=k.reason)
                        for k in task.related_knowledge
                    ],
                    responsibility=paragraph(task.description, "definition"),
                    expected_output=paragraph(task.expected_output, "definition"),
                    completion_conditions=paragraph(task.completion_conditions, "definition"),
                    requirements=task.requirements,
                    assessment_requirements=assessment,
                    prerequisites=prerequisites,
                ),
            )
        )
        sources = {task.chapter_id: task.source_nodes.copy()}
        for node in task.reuse_nodes:
            chapter: UUID | None = node
            while chapter is not None and chapter not in sections:
                chapter = parents.get(chapter)
            if chapter is None or node not in content:
                raise invalid(f"请为《{task.name}》选择有章节归属的复用正文。")
            sources.setdefault(chapter, []).append(node)
        for chapter, chapter_sources in sources.items():
            entries.append(
                MapTask(
                    task_key=key,
                    assessment_basis="task_requirements",
                    assessment_requirements=assessment,
                    chapter_id=chapter,
                    task_ref=refs[key],
                    name=task.name,
                    method_refs=[],
                    method_names=[],
                    method_knowledge=[],
                    knowledge=[direct] if direct else [],
                    related_knowledge=[kcs[k.knowledge_key] for k in task.related_knowledge],
                    knowledge_names=[names[task.knowledge_key]] if task.knowledge_key else [],
                    prerequisites=prerequisites,
                    source_nodes=chapter_sources,
                )
            )
    return entries, members, []
