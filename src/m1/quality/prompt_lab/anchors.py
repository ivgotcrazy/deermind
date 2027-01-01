"""独立基准题适配。只处理本地导出的教材，所有判断保留在实验目录。"""

import json
from pathlib import Path
from typing import Any

from deermind.abstractions.encoding import canonical_json
from deermind.abstractions.events import FactModel
from deermind.product.materials.anchors import Step, apply_step, next_step, reconcile
from deermind.product.materials.retrieval import passage
from deermind.product.public.anchors import Card, Detail, Part, Solve
from deermind.product.public.material_editions import ContentNode, TeachingModel
from pydantic import Field, model_validator


class DraftPart(Part):
    materials: list[Detail]
    response: list[Detail] = Field(min_length=1)


class DraftCard(FactModel):
    title: Detail
    stem: str = Field(max_length=4096)
    materials: list[Detail]
    parts: list[DraftPart] = Field(min_length=1, max_length=8)


class Evidence(FactModel):
    part: int
    evidence: dict[str, Detail]
    necessity: Detail


class Design(FactModel):
    target: Detail
    sources: list[Detail]
    parts: list[Evidence]
    error_checks: list[Detail] = Field(min_length=1)


class Draft(FactModel):
    card: DraftCard | None
    design: Design | None
    blocker: Detail | None

    @model_validator(mode="after")
    def complete(self) -> "Draft":
        if (self.card is None) != (self.design is None) or (self.card is None) == (
            self.blocker is None
        ):
            raise ValueError("只返回完整题卡与依据，或单独的阻断原因")
        return self


class Sample(FactModel):
    model: TeachingModel
    nodes: list[ContentNode]
    course: dict[str, str]
    responses: list[Detail]
    card: Card | None = None
    blind: Solve | None = None

    def packet(self) -> dict[str, Any]:
        task = self.model.tasks[0]
        return dict(
            course=self.course,
            task=task.model_dump(mode="json", exclude={"completion_conditions"}),
            knowledge=[
                dict(
                    relation="直接考查" if k.key == task.knowledge_key else "预期关联",
                    **k.model_dump(),
                )
                for k in self.model.knowledge
            ],
            sources=[
                dict(id=str(n.node_id), role=n.node_kind, text=passage(n)) for n in self.nodes
            ],
            environment=dict(display=["文字", "算式"], responses=self.responses, materials=[]),
            avoid=[],
            feedback=None,
        )

    def step(self) -> Step:
        rows = reconcile(self.model, self.nodes, [])
        rows[0] = rows[0].model_copy(update={"card": self.card, "blind": self.blind})
        step = next_step(self.model, self.nodes, rows, role="independent")
        if not step:
            raise ValueError(rows[0].reason or "样本缺少必要的任务资料")
        return step

    def check(self, output: dict[str, Any], draft: bool) -> tuple[str, str]:
        task = self.model.tasks[0]
        if draft:
            result = Draft.model_validate_json(canonical_json(output))
            if result.blocker:
                return "blocked", result.blocker
            assert result.design and result.card
            design = result.design
            if result.card.materials or any(p.materials for p in result.card.parts):
                return "invalid", "引用了未提供的底图或素材"
            if any(not set(p.response) <= set(self.responses) for p in result.card.parts):
                return "invalid", "作答渠道不可用"
            ids = [str(n.node_id) for n in self.nodes]
            if not design.sources or not set(design.sources) <= set(ids):
                return "invalid", "教材依据缺失或引用了未提供的节点"
            if [p.part for p in design.parts] != list(range(1, len(result.card.parts) + 1)):
                return "invalid", "小问和命题依据未一一对应"
            if any(not p.evidence for p in design.parts) or {
                k for p in design.parts for k in p.evidence
            } != {r.id for r in task.capability_requirements}:
                return "invalid", "未逐问覆盖原任务要求编号，或含未知编号"
            output = plain_card(output).model_dump(mode="json")
        rows = reconcile(self.model, self.nodes, [])
        rows[0] = rows[0].model_copy(update={"card": self.card, "blind": self.blind})
        try:
            value = apply_step(self.model, rows, self.step(), canonical_json(output))[0]
        except ValueError as exc:
            return "invalid", str(exc).splitlines()[0][:180]
        if value.reason:
            return ("blocked" if self.card and not self.blind else "review"), value.reason
        if value.blind and value.blind.issue:
            return "review", value.blind.issue
        return "checked", ""


def plain_card(output: dict[str, Any]) -> Card:
    if "design" in output:
        card = Draft.model_validate_json(canonical_json(output)).card
        if not card or card.materials or any(p.materials for p in card.parts):
            raise ValueError("无法还原学生端完整题面")
        return Card.model_validate(
            card.model_dump(
                exclude={"materials": True, "parts": {"__all__": {"response", "materials"}}}
            )
        )
    return Card.model_validate_json(canonical_json(output))


def samples(path: Path, course: dict[str, str]) -> dict[str, Sample]:
    model = json.loads((path / "published-model.json").read_text("utf-8-sig"))
    book = json.loads((path / "published.json").read_text("utf-8-sig"))
    if (
        not model["tree_id"]
        or model["tree_id"] != book["edition_id"]
        or model["textbook_id"] != book["textbook_id"]
    ):
        raise ValueError("教学任务与教材原文不属于同一内容版本")
    teaching = model["teaching"]
    for raw in teaching["tasks"]:
        a = raw.get("assessment_requirements")
        if a and "transfer" in a:
            transfer = a.pop("transfer")
            a["transfer_constraint"] = transfer.get("constraint") if transfer else None
    full = TeachingModel.model_validate_json(canonical_json(teaching))
    nodes = [ContentNode.model_validate_json(canonical_json(n)) for n in book["nodes"]]
    result: dict[str, Sample] = {}
    for i, t in enumerate(full.tasks, 1):
        refs = set(t.source_nodes + t.reuse_nodes)
        sources = [n for n in nodes if n.node_id in refs]
        keys = {k.knowledge_key for k in t.related_knowledge}
        if t.knowledge_key:
            keys.add(t.knowledge_key)
        knowledge = [k for k in full.knowledge if k.key in keys]
        if len(knowledge) != len(keys) or len(sources) != len(refs):
            raise ValueError("教材或 KC 引用不完整")
        result[f"task-{i:02}"] = Sample(
            model=TeachingModel(tasks=[t], knowledge=knowledge),
            nodes=sources,
            course=course,
            responses=["文字", "照片"],
        )
    return result
