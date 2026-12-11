"""按教学单元取证、提炼和复核。仅复核后的版本参与领域模型组装。"""

from dataclasses import dataclass, field
from typing import Annotated, Literal
from uuid import UUID

from deermind.abstractions.events import FactModel
from deermind.product.materials.edition_proposals import PairedTeachingBatch, teaching_batches
from deermind.product.public.material_editions import (
    ContentNode,
    ModelKnowledge,
    TeachingDependency,
)
from deermind.spaces.domain.public import TaskAssessmentRequirements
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
    assessment_requirements: TaskAssessmentRequirements
    insufficient_example: str
    prerequisites: list[TeachingDependency]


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

    def resolve(self, original: dict[str, UUID]) -> PairedTeachingBatch:
        def ref(label: str) -> UUID:
            if label not in original:
                raise ValueError(f"单元草稿引用了当前教材中不存在的原文位置 {label}。")
            return original[label]

        return PairedTeachingBatch.model_validate(
            {
                "knowledge": [t.knowledge for t in self.tasks if t.knowledge],
                "tasks": [
                    {
                        **t.model_dump(exclude={"knowledge"}),
                        "chapter_id": ref(t.chapter_id),
                        "source_nodes": [ref(n) for n in t.source_nodes],
                        "task_type": "knowledge" if t.knowledge else "composite",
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


def reviewed_draft(first: dict[str, JsonValue], reviewed: dict[str, JsonValue]) -> UnitDraft:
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
