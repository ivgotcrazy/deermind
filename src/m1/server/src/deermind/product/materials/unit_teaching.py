"""按教学单元取证、提炼和复核。仅复核后的版本参与领域模型组装。"""

from collections.abc import Sequence
from dataclasses import dataclass, field
from typing import Annotated, Literal
from uuid import UUID

from deermind.abstractions.events import FactModel
from deermind.product.materials.edition_proposals import PairedTeachingBatch, teaching_batches
from deermind.product.materials.legacy_teaching import TeachingDependency
from deermind.product.public.material_editions import (
    ContentNode,
    DraftAssessment,
    ModelKnowledge,
)
from deermind.product.public.materials import Name
from pydantic import Field, JsonValue, model_validator

type NodeLabel = Annotated[str, Field(pattern=r"^n[1-9][0-9]*$")]


def node_labels(nodes: list[ContentNode]) -> dict[UUID, str]:
    """依据本轮已冻结的节点顺序建立一一对应表，重试或回读时可重建。"""
    return {n.node_id: f"n{i}" for i, n in enumerate(nodes, 1)}


class TeachingObservation(FactModel):
    chapter_id: NodeLabel
    taught: str = Field(min_length=1)
    student_action: str = Field(min_length=1)
    role: Literal["instruction", "worked_example", "practice", "review"]
    source_nodes: list[NodeLabel] = Field(min_length=1)


class TeachingEvidence(FactModel):
    observations: list[TeachingObservation]


class TeachingAim(FactModel):
    ability: str = Field(min_length=1)
    knowledge: str | None
    observable: str = Field(min_length=1)
    source_nodes: list[NodeLabel] = Field(min_length=1)


class UnitOutline(FactModel):
    """先决定有独立教学意义的能力，再为这些能力填写草稿。"""

    aims: list[TeachingAim]


class UnitTask(FactModel):
    key: str
    name: str
    knowledge: ModelKnowledge | None
    chapter_id: NodeLabel
    source_nodes: list[NodeLabel] = Field(min_length=1)
    description: str
    expected_output: str
    completion_conditions: str
    assessment_requirements: DraftAssessment
    insufficient_example: str
    prerequisites: list[TeachingDependency]


class UnitPrerequisite(TeachingDependency):
    """前置依据与任务出处分别核对。"""

    source_nodes: list[NodeLabel] = Field(min_length=1)


class UnitKnowledgeLink(FactModel):
    """教学中预期运用的知识，不能替代直接考查。"""

    knowledge_key: Name
    reason: Name
    source_nodes: list[NodeLabel] = Field(min_length=1)


class KeyedUnitTask(FactModel):
    """新合同只引用核心知识键，正文由单元知识表持有。"""

    key: Name
    name: Name
    knowledge_key: Name | None
    chapter_id: NodeLabel
    source_nodes: list[NodeLabel] = Field(min_length=1)
    description: str
    expected_output: str
    completion_conditions: str
    assessment_requirements: DraftAssessment
    insufficient_example: str
    prerequisites: list[UnitPrerequisite]
    related_knowledge: list[UnitKnowledgeLink]

    @model_validator(mode="after")
    def check_links(self) -> "KeyedUnitTask":
        related = [k.knowledge_key for k in self.related_knowledge]
        prior = [t.task_key for t in self.prerequisites]
        if self.knowledge_key in related or len(set(related)) != len(related):
            raise ValueError(f"任务 {self.key} 关联知识重复或与核心重合 {related}。")
        if self.key in prior or len(set(prior)) != len(prior):
            raise ValueError(f"任务 {self.key} 前置任务重复或自指 {prior}。")
        for link in [*self.prerequisites, *self.related_knowledge]:
            if not link.reason.strip() or len(set(link.source_nodes)) != len(link.source_nodes):
                raise ValueError(f"任务 {self.key} 的关系缺少理由或重复引用原文。")
        return self


class ResolvedUnitTask(UnitTask):
    """裁决沿用带知识正文的任务，新增教学关系仅在新稿中出现。"""

    related_knowledge: list[UnitKnowledgeLink]

    def judgment_input(self) -> dict[str, JsonValue]:
        return {
            **self.model_dump(mode="json"),
            "prerequisites": [p.model_dump(mode="json") for p in self.prerequisites],
        }


class UnitReuse(FactModel):
    task_key: str
    source_nodes: list[NodeLabel] = Field(min_length=1)


class UnitGap(FactModel):
    title: str
    detail: str
    kind: Literal["model", "item", "note"]
    node_ids: list[NodeLabel]
    task_keys: list[str]


class UnitDraft(FactModel):
    """仅在本次提炼内使用短编号。正式草稿沿用已发布内容版本的真实节点。"""

    tasks: list[UnitTask]
    reuse: list[UnitReuse]
    gaps: list[UnitGap]

    def knowledge_sources(self) -> list[tuple[ModelKnowledge, list[str]]]:
        """直接任务主出处和复用出处按知识键收集，关联不会自动成为新授依据。"""
        # 旧执行的判断输入仅含每项当时的主出处，不能用新口径改变重试正文。
        if not any(isinstance(task, ResolvedUnitTask) for task in self.tasks):
            return [(t.knowledge, t.source_nodes) for t in self.tasks if t.knowledge]
        rows: dict[str, tuple[ModelKnowledge, list[str]]] = {}
        reused: dict[str, list[str]] = {}
        for reuse in self.reuse:
            reused.setdefault(reuse.task_key, []).extend(reuse.source_nodes)
        for task in self.tasks:
            if knowledge := task.knowledge:
                candidate, sources = rows.setdefault(knowledge.key, (knowledge, []))
                if candidate != knowledge:
                    raise ValueError(f"知识 {knowledge.key} 有不同正文。")
                sources.extend(task.source_nodes)
                sources.extend(reused.get(task.key, []))
        return [(k, list(dict.fromkeys(nodes))) for k, nodes in rows.values()]

    def resolve(self, original: dict[str, UUID]) -> PairedTeachingBatch:
        def ref(label: str) -> UUID:
            if label not in original:
                raise ValueError(f"单元草稿引用了当前教材中不存在的原文位置 {label}。")
            return original[label]

        def links(task: UnitTask) -> dict[str, object]:
            if not isinstance(task, ResolvedUnitTask):
                return {}
            prerequisites: list[dict[str, object]] = []
            for dependency in task.prerequisites:
                if not isinstance(dependency, UnitPrerequisite):
                    raise ValueError(f"任务 {task.key} 前置依据缺失。")
                prerequisites.append(
                    {
                        **dependency.model_dump(),
                        "source_nodes": [ref(n) for n in dependency.source_nodes],
                    }
                )
            return {
                "related_knowledge": [
                    {**k.model_dump(), "source_nodes": [ref(n) for n in k.source_nodes]}
                    for k in task.related_knowledge
                ],
                "prerequisites": prerequisites,
            }

        return PairedTeachingBatch.model_validate(
            {
                "knowledge": [k for k, _ in self.knowledge_sources()],
                "tasks": [
                    {
                        **t.model_dump(exclude={"knowledge"}),
                        **links(t),
                        "chapter_id": ref(t.chapter_id),
                        "source_nodes": [ref(n) for n in t.source_nodes],
                        "task_type": "knowledge_understanding"
                        if t.knowledge
                        else "knowledge_application",
                        "knowledge_key": t.knowledge.key if t.knowledge else None,
                    }
                    for t in self.tasks
                ],
                "reuse": [
                    {**r.model_dump(), "source_nodes": [ref(n) for n in r.source_nodes]}
                    for r in self.reuse
                ],
                "gaps": [
                    {**g.model_dump(), "node_ids": [ref(n) for n in g.node_ids]} for g in self.gaps
                ],
            }
        )


class UnitReview(FactModel):
    """无实质修改时引用原草稿，避免重抄或无意改变已经核对的定义。"""

    decision: Literal["accept", "revise"]
    reasons: list[str]
    replacement: UnitDraft | None

    @model_validator(mode="after")
    def validate_decision(self) -> "UnitReview":
        if (self.decision == "revise") != (self.replacement is not None):
            raise ValueError("修订必须给出完整替代稿，通过必须保留原草稿。")
        if self.decision == "revise" and not self.reasons:
            raise ValueError("请说明改变了哪项知识或任务以及依据。")
        return self


class UnitAmendments(FactModel):
    """单元复核只返回发生变化的任务，避免复制整稿耗尽输出额度。"""

    tasks: list[UnitTask]
    remove: list[str]
    reuse: list[UnitReuse] | None
    gaps: list[UnitGap] | None

    @model_validator(mode="after")
    def unique_edits(self) -> "UnitAmendments":
        keys = [t.key for t in self.tasks]
        if len(set(keys)) != len(keys) or set(keys).intersection(self.remove):
            raise ValueError("同一任务不能重复替换或同时移除。")
        return self


class KeyedUnitDraft(FactModel):
    """每个知识键只有一份正文，多个任务按键引用。"""

    knowledge: list[ModelKnowledge]
    tasks: list[KeyedUnitTask]
    reuse: list[UnitReuse]
    gaps: list[UnitGap]

    @model_validator(mode="after")
    def check_coverage(self) -> "KeyedUnitDraft":
        _check_edits([k.key for k in self.knowledge], [])
        _check_edits([t.key for t in self.tasks], [])
        defined = {k.key for k in self.knowledge}
        direct = {t.knowledge_key for t in self.tasks if t.knowledge_key is not None}
        if direct != defined:
            raise ValueError(
                f"核心知识键不存在 {sorted(direct - defined)}，"
                f"缺少直接考查任务 {sorted(defined - direct)}。"
            )
        return self

    def normalize(self, previous: Sequence[UnitDraft]) -> UnitDraft:
        """只为旧裁决接口展开核心键，所有同核心任务共享一份正文。"""
        index = {k.key: k for k in self.knowledge}
        earlier = {t.key: t.knowledge for d in previous for t in d.tasks}
        known = {k.key for k in earlier.values() if k}
        repeated = known.intersection(index) | {t.key for t in self.tasks if t.key in earlier}
        if repeated:
            raise ValueError(f"本单元重复定义前序键 {sorted(repeated)}。")
        available = {**earlier, **{t.key: index.get(t.knowledge_key or "") for t in self.tasks}}
        for reuse in self.reuse:
            if reuse.task_key not in available:
                raise ValueError(f"复用任务 {reuse.task_key} 不在本批或前序任务中。")
        tasks: list[UnitTask] = []
        for task in self.tasks:
            for link in task.related_knowledge:
                if link.knowledge_key not in index and link.knowledge_key not in known:
                    raise ValueError(f"任务 {task.key} 的关联知识 {link.knowledge_key} 不存在。")
            for prerequisite in task.prerequisites:
                key = prerequisite.task_key
                if key not in available:
                    raise ValueError(f"任务 {task.key} 的前置任务 {key} 不存在。")
            tasks.append(
                ResolvedUnitTask(
                    **task.model_dump(exclude={"knowledge_key", "prerequisites"}),
                    knowledge=index[task.knowledge_key] if task.knowledge_key else None,
                    prerequisites=[*task.prerequisites],
                )
            )
        return UnitDraft(tasks=tasks, reuse=self.reuse, gaps=self.gaps)


class KeyedUnitReview(FactModel):
    """完整替换与差量修订均按相同的知识表检查。"""

    decision: Literal["accept", "revise"]
    reasons: list[str]
    replacement: KeyedUnitDraft | None

    @model_validator(mode="after")
    def validate_decision(self) -> "KeyedUnitReview":
        if (self.decision == "revise") != (self.replacement is not None):
            raise ValueError("修订必须给出完整替代稿，通过必须保留原草稿。")
        if self.decision == "revise" and not self.reasons:
            raise ValueError("请说明改变了哪项知识或任务以及依据。")
        return self


def _check_edits(keys: list[str], remove: list[str]) -> None:
    seen: set[str] = set()
    for key in [*keys, *remove]:
        if key in seen:
            raise ValueError(f"键 {key} 重复或同时被替换和移除。")
        seen.add(key)


class KeyedUnitAmendments(FactModel):
    """知识与任务独立增删改，最终整稿重验避免删除后出现悬空引用。"""

    knowledge: list[ModelKnowledge]
    remove_knowledge: list[str]
    tasks: list[KeyedUnitTask]
    remove: list[str]
    reuse: list[UnitReuse] | None
    gaps: list[UnitGap] | None

    @model_validator(mode="after")
    def unique_edits(self) -> "KeyedUnitAmendments":
        _check_edits([k.key for k in self.knowledge], self.remove_knowledge)
        _check_edits([t.key for t in self.tasks], self.remove)
        return self

    def apply(self, draft: KeyedUnitDraft) -> KeyedUnitDraft:
        knowledge = {k.key: k for k in draft.knowledge}
        tasks = {t.key: t for t in draft.tasks}
        for key in self.remove_knowledge:
            if knowledge.pop(key, None) is None:
                raise ValueError(f"移除的知识 {key} 不存在。")
        for key in self.remove:
            if tasks.pop(key, None) is None:
                raise ValueError(f"移除的任务 {key} 不存在。")
        knowledge.update((k.key, k) for k in self.knowledge)
        tasks.update((t.key, t) for t in self.tasks)
        return KeyedUnitDraft(
            knowledge=list(knowledge.values()),
            tasks=list(tasks.values()),
            reuse=draft.reuse if self.reuse is None else self.reuse,
            gaps=draft.gaps if self.gaps is None else self.gaps,
        )


def reviewed_draft(
    first: dict[str, JsonValue],
    reviewed: dict[str, JsonValue],
    *,
    keyed: bool = False,
    previous: Sequence[UnitDraft] = (),
) -> UnitDraft:
    """由受理时固定的输入版本选择解码合同，禁止从候选内容猜测。"""
    if keyed:
        initial = KeyedUnitDraft.model_validate(first)
        if "decision" in reviewed:
            final = KeyedUnitReview.model_validate(reviewed).replacement or initial
        else:
            final = KeyedUnitAmendments.model_validate(reviewed).apply(initial)
        return final.normalize(previous)
    draft = UnitDraft.model_validate(first)
    if "decision" in reviewed:
        return UnitReview.model_validate(reviewed).replacement or draft
    changes = UnitAmendments.model_validate(reviewed)
    rows = {t.key: t for t in draft.tasks if t.key not in changes.remove}
    rows.update((t.key, t) for t in changes.tasks)
    return UnitDraft(
        tasks=list(rows.values()),
        reuse=draft.reuse if changes.reuse is None else changes.reuse,
        gaps=draft.gaps if changes.gaps is None else changes.gaps,
    )


@dataclass
class UnitPlan:
    """每批取证各占一个调用位置，随后两个位置依次生成初稿、复核。"""

    start: int
    with_outline: bool = False
    groups: list[dict[UUID, list[ContentNode]]] = field(
        default_factory=list[dict[UUID, list[ContentNode]]]
    )

    @property
    def evidence_end(self) -> int:
        return self.start + len(self.groups)

    @property
    def draft(self) -> int:
        return self.evidence_end + int(self.with_outline)

    @property
    def review(self) -> int:
        return self.draft + 1

    def chapters(self) -> dict[UUID, list[ContentNode]]:
        return {key: nodes for group in self.groups for key, nodes in group.items()}


def unit_plans(nodes: list[ContentNode], *, with_outline: bool = False) -> list[UnitPlan]:
    """同一单元的大小批共享一次定稿。无单元标题的教材按章组织。"""
    sections = teaching_batches(nodes)
    index = {node.node_id: node for node in nodes}
    plans: list[UnitPlan] = []
    owner: UUID | None = None
    for group in sections:
        current: dict[UUID, list[ContentNode]] = {}
        for key, members in group.items():
            ancestor = members[0]
            chapter = None
            while ancestor.node_kind != "unit":
                if ancestor.node_kind == "chapter":
                    chapter = ancestor.node_id
                if ancestor.parent_id is None or ancestor.parent_id not in index:
                    break
                ancestor = index[ancestor.parent_id]
            unit = ancestor.node_id if ancestor.node_kind == "unit" else chapter
            if not plans or owner != unit:
                if current:
                    plans[-1].groups.append(current)
                    current = {}
                plans.append(UnitPlan(plans[-1].review + 1 if plans else 0, with_outline))
                owner = unit
            current[key] = members
        if current:
            plans[-1].groups.append(current)
    return plans
