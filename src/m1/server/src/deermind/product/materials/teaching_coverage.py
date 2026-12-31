"""按原教学提纲复核筛选后的模型。复核只提出问题，不代替管理员修改领域定义。"""

from collections import Counter
from typing import Literal
from uuid import UUID

from deermind.abstractions.events import FactModel
from deermind.product.materials.knowledge_admission import unit_text
from deermind.product.materials.teaching_reviews import pending_review
from deermind.product.materials.unit_teaching import (
    NodeLabel,
    TeachingAim,
    UnitDraft,
    UnitOutline,
    UnitPlan,
)
from deermind.product.public.material_editions import ReviewFinding, TeachingModel, TeachingReview
from pydantic import JsonValue


class Check(FactModel):
    """提纲外新发现使用空 target，同一次复核内的其他编号由程序指定。"""

    target: str | None
    outcome: Literal["covered", "merged", "excluded", "missing", "uncertain"]
    task_key: str | None
    sources: list[NodeLabel]
    reason: str


class Audit(FactModel):
    checks: list[Check]


def targets(outline: UnitOutline, draft: UnitDraft, model: TeachingModel) -> dict[str, TeachingAim]:
    """优先覆盖独立的教学提纲。旧任务随知识撤下时，另核对原来的达标表现。"""
    result = {f"a{i}": aim for i, aim in enumerate(outline.aims, 1)}
    kept = {t.key for t in model.tasks}
    for i, task in enumerate(draft.tasks, 1):
        if task.key not in kept:
            result[f"r{i}"] = TeachingAim(
                ability=task.description.strip() or task.name,
                knowledge=task.knowledge.meaning if task.knowledge else None,
                observable=task.completion_conditions.strip()
                or task.expected_output.strip()
                or task.name,
                source_nodes=task.source_nodes,
            )
            # 合并计算类任务，不能连带取消原任务单独要求的原理解释或情境迁移。
            assessment = task.assessment_requirements
            for aspect, title, requirement in (
                ("understanding", "理解", assessment.understanding_text()),
                ("transfer", "迁移约束", assessment.transfer_constraint),
            ):
                if requirement:
                    result[f"r{i}.{aspect}"] = TeachingAim(
                        ability=f"{task.name}（单独评估{title}）",
                        knowledge=result[f"r{i}"].knowledge,
                        observable=requirement,
                        source_nodes=task.source_nodes,
                    )
    return result


def payload(
    points: dict[str, TeachingAim],
    model: TeachingModel,
    plan: UnitPlan,
    labels: dict[UUID, str],
    *,
    keyed: bool = False,
) -> dict[str, JsonValue]:
    """本单元的主教学和复用任务均可承接，避免把整册所有细节送入每一个请求。"""
    chapters = plan.chapters()
    nodes = {n.node_id for members in chapters.values() for n in members}
    tasks = [
        t for t in model.tasks if t.chapter_id in chapters or not nodes.isdisjoint(t.reuse_nodes)
    ]
    knowledge = {t.knowledge_key for t in tasks}
    if keyed:
        knowledge.update(k.knowledge_key for t in tasks for k in t.related_knowledge)
    return {
        "source_text": unit_text(plan, labels),
        "targets": {k: p.model_dump(mode="json") for k, p in points.items()},
        "final_knowledge": [
            k.model_dump(mode="json") for k in model.knowledge if k.key in knowledge
        ],
        "final_tasks": [
            t.model_dump(
                mode="json",
                include={
                    "key",
                    "name",
                    "knowledge_key",
                    "description",
                    "completion_conditions",
                    "assessment_requirements",
                    *({"related_knowledge", "prerequisites"} if keyed else set()),
                },
            )
            for t in tasks
        ],
    }


def reviews(
    edition: UUID,
    points: dict[str, TeachingAim],
    sources: dict[str, UUID],
    model: TeachingModel,
    audit: Audit,
) -> list[TeachingReview]:
    """有效回应保留在本轮调用记录中。无依据的通过、失效引用与缺答均不可静默放行。"""
    nodes = set(sources.values())
    kept = {
        t.key: t.assessment_requirements
        for t in model.tasks
        if t.chapter_id in nodes or not nodes.isdisjoint(t.reuse_nodes)
    }
    counts = Counter(row.target for row in audit.checks)
    findings: dict[str, TeachingReview] = {}

    def issue(aim: TeachingAim | None, detail: str, nodes: list[str], task: str | None) -> None:
        item = pending_review(
            edition,
            ReviewFinding(
                category="coverage",
                title="核对教学覆盖" + (f" · {aim.ability}" if aim else " · 教材中的其他教学内容"),
                detail=detail,
                kind="model",
                node_ids=list(dict.fromkeys(sources[n] for n in nodes if n in sources)),
                task_keys=[task] if task in kept else [],
            ),
        )
        findings[item.key] = item

    for key, aim in points.items():
        if counts[key] != 1:
            issue(
                aim,
                "覆盖复核缺答或重复。请对照原文，确认有任务要求学生展示以下表现：" + aim.observable,
                aim.source_nodes,
                None,
            )
    for row in audit.checks:
        aim = points.get(row.target) if row.target is not None else None
        if aim and counts[row.target] != 1:
            continue
        valid = (
            bool(row.reason.strip())
            and bool(row.sources)
            and set(row.sources) <= sources.keys()
            and (row.task_key is None or row.task_key in kept)
        )
        if aim:
            valid = valid and not set(row.sources).isdisjoint(aim.source_nodes)
        else:
            valid = valid and row.target is None and row.outcome in {"missing", "uncertain"}
        if row.outcome in {"covered", "merged"}:
            valid = valid and row.task_key in kept
            if valid and row.target and "." in row.target and row.task_key:
                aspect = row.target.split(".", 1)[1]
                profile = kept[row.task_key]
                valid = profile is not None and (
                    (aspect == "understanding" and profile.understanding is not None)
                    or (aspect == "transfer" and profile.transfer_constraint is not None)
                )
        if row.outcome == "excluded":
            valid = valid and row.task_key is None
        if not valid:
            issue(
                aim,
                "无法从本单元原文或保留的任务核实本条判断。请确认是否有任务明确要求学生展示："
                + aim.observable
                if aim
                else "无法核实本条判断。请对照原文确认教学内容和任务要求是否对应。",
                aim.source_nodes if aim else row.sources,
                None,
            )
        elif row.outcome in {"missing", "uncertain"}:
            issue(aim, row.reason.strip(), row.sources, row.task_key)
    return list(findings.values())
