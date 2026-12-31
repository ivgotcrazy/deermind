"""校验领域定义中的固定关系，并从同一事实生成查询索引。"""

from collections.abc import Sequence
from typing import NamedTuple
from uuid import UUID

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncConnection

from deermind.foundation.system.public.errors import Issue, RequestError
from deermind.spaces.domain.public import (
    DefinitionContent,
    KnowledgeRef,
    KnowledgeSources,
    KnowledgeUse,
    MemberRef,
    SolutionDefinition,
    SolutionRef,
    TaskDefinition,
)

_RELATION_INSERT = text(
    "INSERT INTO domain.object_reference "
    "(owner_id,owner_version,path,relation_kind,target_id,target_version) "
    "VALUES (:owner,:owner_version,:path,:relation_kind,:target,:target_version)"
)
_EXACT_REFS = (
    "SELECT * FROM unnest(CAST(:ids AS uuid[]),CAST(:versions AS bigint[])) "
    "AS selected(object_id,version)"
)


# path 指向定义中的来源字段，错误报告与关系索引共用固定对象引用。
class Relationship(NamedTuple):
    path: str
    kind: str
    ref: MemberRef


def references(content: DefinitionContent) -> list[Relationship]:
    """将定义中的方法、先导任务及知识依赖还原为有向版本引用。"""
    if isinstance(content, SolutionDefinition):
        # 方法→知识成分关系。
        return [
            Relationship(f"/kc_refs/{index}", "solution_kc", ref)
            for index, ref in enumerate(content.kc_refs)
        ] + [
            Relationship(f"/dependencies/{i}/task_ref", "method_prerequisite", dep.task_ref)
            for i, dep in enumerate(content.dependencies or [])
        ]
    if not isinstance(content, TaskDefinition):
        # 其他定义类型无可提取关系。
        return []
    entries = [
        Relationship(f"/method_refs/{index}", "task_method", ref)
        for index, ref in enumerate(content.method_refs)
    ]
    if content.knowledge_ref:
        entries.append(Relationship("/knowledge_ref", "task_knowledge", content.knowledge_ref))
    entries.extend(
        Relationship(
            f"/related_knowledge/{i}/knowledge_ref", "task_related_knowledge", row.knowledge_ref
        )
        for i, row in enumerate(content.related_knowledge)
    )
    for index, link in enumerate(content.prerequisites):
        path = f"/prerequisites/{index}"
        entries.append(Relationship(f"{path}/task_ref", "task_prerequisite", link.task_ref))
        entries.extend(
            Relationship(f"{path}/method_refs/{position}", "prerequisite_method_scope", ref)
            for position, ref in enumerate(link.method_refs)
        )
    return entries


def validate_teaching_members(members: list[tuple[MemberRef, DefinitionContent]]) -> None:
    """按发布次序检查教材成员的精确版本，教学关联不能替代直接考查。"""
    tasks = [c for _, c in members if isinstance(c, TaskDefinition)]
    if tasks and all(t.assessment_basis == "methods" and not t.task_type for t in tasks):
        return  # 保留旧版方法任务的发布路径。
    known: set[MemberRef] = set()
    direct: set[KnowledgeRef] = set()
    for ref, content in members:
        if ref in known:
            raise relationship_error("/members", "本次发布的成员重复。")
        if isinstance(content, TaskDefinition):
            if not content.task_type:
                raise relationship_error("/task_type", "教材任务缺少任务类别。")
            if (content.task_type == "knowledge_understanding") != bool(content.knowledge_ref):
                raise relationship_error("/knowledge_ref", "知识任务须直接考查一个本版知识。")
            if content.knowledge_ref:
                if content.knowledge_ref in direct:
                    raise relationship_error("/knowledge_ref", "本版不能重复直接考查同一知识。")
                direct.add(content.knowledge_ref)
            dependencies = [edge.task_ref for edge in content.prerequisites]
            if len(dependencies) != len(set(dependencies)):
                raise relationship_error("/prerequisites", "前置任务不能重复。")
            related = [k.knowledge_ref for k in content.related_knowledge]
            if len(set(related)) != len(related) or content.knowledge_ref in related:
                raise relationship_error("/related_knowledge", "关联知识不能与核心或其他关联重复。")
            # 组装端按拓扑顺序发布，前向引用意味着跨版、漏成员或形成环。
            for edge in references(content):
                if edge.ref not in known:
                    raise relationship_error(edge.path, "引用须指向本版已经列出的知识或任务。")
        known.add(ref)
    if any(r.kind == "kc" and r not in direct for r in known):
        raise relationship_error("/members", "本版每个知识须有且仅有一个知识任务直接考查。")


def relationship_error(path: str, message: str, code: str = "invalid_reference") -> RequestError:
    """将关系错误定位到声明依赖的字段，供编辑端找到需修正的引用。"""
    return RequestError(400, code, message, issues=[Issue(code=code, path=path, message=message)])


def _keys(refs: Sequence[MemberRef]) -> dict[str, list[UUID] | list[int]]:
    return {
        "ids": [ref.object_id for ref in refs],
        "versions": [ref.version for ref in refs],
    }


def _check_task_shape(content: TaskDefinition) -> None:
    methods = {(ref.object_id, ref.version) for ref in content.method_refs}
    for index, link in enumerate(content.prerequisites):
        path = f"/prerequisites/{index}/method_refs"
        if (link.applies_to == "specified") != bool(link.method_refs):
            # 指定适用范围必须带方法，反之不得带方法。
            raise relationship_error(path, "请按先导适用范围设置方法。")
        targets = [(ref.object_id, ref.version) for ref in link.method_refs]
        if len(set(targets)) != len(targets) or any(ref not in methods for ref in targets):
            raise relationship_error(path, "指定方法须为本任务直接采用的同一版本，且不可重复。")


async def validate_relationships(
    connection: AsyncConnection, domain_id: UUID, owner_id: UUID, content: DefinitionContent
) -> None:
    """在领域根锁内检查当前可采用性与精确先导图。"""
    if (
        isinstance(content, TaskDefinition)
        and (content.task_type or content.knowledge_ref or content.related_knowledge)
    ) or (isinstance(content, SolutionDefinition) and content.dependencies is not None):
        raise relationship_error("/content", "教材模型请在相应领域模型草稿中维护。")
    if isinstance(content, TaskDefinition):
        _check_task_shape(content)
    entries = references(content)
    if not entries:
        # 无关系引用，无需核对。
        return
    rows = await connection.execute(
        text(
            f"WITH selected AS ({_EXACT_REFS}) "
            "SELECT i.object_id,v.version,i.kind FROM selected s "
            "JOIN domain.object_identity i ON i.object_id=s.object_id "
            "JOIN domain.object_version v ON (v.object_id,v.version)=(i.object_id,s.version) "
            "JOIN domain.object_version h ON (h.object_id,h.version)=(i.object_id,i.head_version) "
            "WHERE i.domain_id=:domain AND i.source_edition_id IS NULL "
            "AND NOT v.is_deleted AND NOT h.is_deleted"
        ),
        {"domain": domain_id, **_keys([entry.ref for entry in entries])},
    )
    allowed = {(row.object_id, row.version, row.kind) for row in rows}
    seen: set[tuple[str, UUID]] = set()
    for entry in entries:
        ref = entry.ref
        if entry.kind != "prerequisite_method_scope":
            key = (entry.kind, ref.object_id)
            if key in seen:
                # 同类对象重复关联，去重校验失败。
                raise relationship_error(entry.path, "同一对象不能重复关联。")
            seen.add(key)
        if entry.kind == "task_prerequisite" and ref.object_id == owner_id:
            raise relationship_error(entry.path, "任务不能把自身作为先导。", "dependency_cycle")
        if (ref.object_id, ref.version, ref.kind) not in allowed:
            raise relationship_error(entry.path, "引用的版本不存在、已移除或不属于本领域。")

    if isinstance(content, TaskDefinition) and content.prerequisites:
        # 已提交快照各自无环；沿新边递归查是否回到本任务。
        cycle = await connection.scalar(
            text(
                "WITH RECURSIVE edges(object_id,version) AS ("
                f"{_EXACT_REFS} UNION "
                "SELECT r.target_id,r.target_version FROM edges e JOIN domain.object_reference r "
                "ON (r.owner_id,r.owner_version)=(e.object_id,e.version) "
                "WHERE r.relation_kind='task_prerequisite'"
                ") SELECT EXISTS(SELECT 1 FROM edges WHERE object_id=:owner)"
            ),
            {"owner": owner_id, **_keys([link.task_ref for link in content.prerequisites])},
        )
        if cycle:
            # 递归路径回到本任务，构成先导环。
            raise relationship_error(
                "/prerequisites", "先导路径回到了当前任务。", "dependency_cycle"
            )


async def apply_references(
    connection: AsyncConnection, owner: MemberRef, content: DefinitionContent
) -> None:
    """与领域对象的版本投影一起维护可回查的引用关系。"""
    entries = references(content)
    if entries:
        # 逐条落库对象间关系索引。
        await connection.execute(
            _RELATION_INSERT,
            [
                {
                    "owner": owner.object_id,
                    "owner_version": owner.version,
                    "path": entry.path,
                    "relation_kind": entry.kind,
                    "target": entry.ref.object_id,
                    "target_version": entry.ref.version,
                }
                for entry in entries
            ],
        )


async def method_knowledge(
    connection: AsyncConnection, methods: list[SolutionRef]
) -> tuple[list[KnowledgeRef], list[KnowledgeSources]]:
    """只按精确方法版本读取直接KC，保留每个来源的实际版本。"""
    if not methods:
        return [], []  # 无方法则无直接知识成分
    rows = await connection.execute(
        text(
            f"WITH selected AS ({_EXACT_REFS}) "
            "SELECT r.owner_id,r.owner_version,r.target_id,r.target_version FROM selected s "
            "JOIN domain.object_reference r ON "
            "(r.owner_id,r.owner_version)=(s.object_id,s.version) "
            "WHERE r.relation_kind='solution_kc' UNION "
            "SELECT s.object_id,s.version,k.target_id,k.target_version FROM selected s "
            "JOIN domain.object_reference d "
            "ON (d.owner_id,d.owner_version)=(s.object_id,s.version) "
            "AND d.relation_kind='method_prerequisite' JOIN domain.object_reference k "
            "ON (k.owner_id,k.owner_version)=(d.target_id,d.target_version) "
            "AND k.relation_kind='task_knowledge' "
            "ORDER BY 1,3"
        ),
        _keys(methods),
    )
    refs: dict[tuple[UUID, int], KnowledgeRef] = {}
    uses: dict[UUID, list[KnowledgeUse]] = {}
    for row in rows:
        # 按知识成分聚合来源方法，保留方法实际版本。
        kc = KnowledgeRef(kind="kc", object_id=row.target_id, version=row.target_version)
        method = SolutionRef(kind="solution", object_id=row.owner_id, version=row.owner_version)
        refs[(kc.object_id, kc.version)] = kc
        uses.setdefault(kc.object_id, []).append(KnowledgeUse(method_ref=method, kc_ref=kc))
    return list(refs.values()), [
        KnowledgeSources(kc_id=kc_id, uses=sources) for kc_id, sources in uses.items()
    ]
