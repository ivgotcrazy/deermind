"""用冻结的教材出处逐条评定知识候选；两轮独立判断一致后才自动收录。"""

from collections import Counter
from typing import Literal
from uuid import UUID

from deermind.abstractions.events import FactModel
from deermind.product.materials.teaching_reviews import pending_review
from deermind.product.materials.unit_teaching import NodeLabel, UnitDraft, UnitPlan
from deermind.product.public.material_editions import (
    AdmissionAnswer,
    AdmissionCriterion,
    CriterionVerdict,
    KnowledgeAdmission,
    KnowledgeDecision,
    ModelKnowledge,
    ModelTask,
    ReviewFinding,
    TeachingModel,
    TeachingReview,
)
from pydantic import Field, JsonValue


def criterion(code: str, title: str, question: str) -> AdmissionCriterion:
    return AdmissionCriterion(
        code=code,
        group="定义" if code.startswith("D") else "范围" if code.startswith("S") else "规则",
        title=title,
        question=question,
    )


CRITERIA = [
    criterion("D1", "知识命题", "具体说明学生要理解的概念、关系、规则或原理是什么。"),
    criterion("D2", "知识与任务", "指出可解释的知识内容，并与学生要完成的操作或作品区分。"),
    criterion("D3", "成立条件", "说明对象、成立条件和例外，检查缺少条件是否会产生反例。"),
    criterion(
        "D4",
        "例题不自动产生知识",
        "说明何以值得独立讲授。一道题可以只应用已有知识，产出零条新知识。",
    ),
    criterion(
        "S1",
        "本单元新授",
        "哪段教材通过讲授、示范或引导归纳，专门教这条知识？仅出现或被使用不足以通过。",
    ),
    criterion(
        "S2",
        "已有知识的深化",
        "若属于深化，分别指出原有认识、本单元新增认识及教学出处。纯新授可记不适用。",
    ),
    criterion(
        "S3", "前提知识边界", "辨明它在本单元是教学对象还是题目默认使用的背景。仅作前提判不通过。"
    ),
    criterion(
        "S4",
        "教学意图的出处",
        "指出教材具体让学生理解、比较、推导或归纳什么，给出支持该意图的节点。",
    ),
    criterion("R1", "能跨题成立", "给出更换对象或情境后仍成立的简短例子，说明保持的关系。"),
    criterion("R2", "同义和多种表示", "与其他候选比较，同一命题的不同说法、图示或算式须合并。"),
    criterion(
        "R3", "特例与通则", "若是通则的特例，指出教材单独教授的新内容；缺少独立价值时并入通则。"
    ),
    criterion(
        "R4", "与近邻知识的区别", "点明最相近的候选及两者各自教什么；没有近邻须说明检索范围。"
    ),
    criterion(
        "R5", "入选依据充分", "核实范围与独立性争议是否解决；证据不足须明确待核对的具体问题。"
    ),
]
VERSION = 1
GROUP_SIZE = 2
# 附加样本只为检验教学边界。已提名的正式候选始终全部逐项评定。
BOUNDARY_SAMPLES = 3


class BoundaryCandidate(FactModel):
    knowledge: ModelKnowledge
    source_nodes: list[NodeLabel] = Field(min_length=1)


class PeerComparison(FactModel):
    representative: str
    duplicate: str
    reason: str = Field(min_length=1)
    sources: list[NodeLabel] = Field(min_length=1)


class BoundaryCatalog(FactModel):
    candidates: list[BoundaryCandidate]
    comparisons: list[PeerComparison] = Field(default_factory=list[PeerComparison])


class CheckResponse(FactModel):
    code: str
    verdict: CriterionVerdict
    reason: str = Field(min_length=1)
    sources: list[NodeLabel]


class CandidateResponse(FactModel):
    key: str
    outcome: Literal["include", "exclude", "merge", "pending"]
    reason: str = Field(min_length=1)
    merge_key: str | None
    checks: list[CheckResponse]


class JudgmentBatch(FactModel):
    candidates: list[CandidateResponse]


def candidates(
    draft: UnitDraft, catalog: BoundaryCatalog, unit: int, sample_limit: int | None = None
) -> list[BoundaryCandidate]:
    rows = [
        BoundaryCandidate(knowledge=t.knowledge, source_nodes=t.source_nodes)
        for t in draft.tasks
        if t.knowledge
    ]
    names = {row.knowledge.name for row in rows}
    keys = {row.knowledge.key for row in rows}
    for i, row in enumerate(catalog.candidates[:sample_limit]):
        if row.knowledge.name not in names:
            key = f"boundary_{unit}_{i}"
            while key in keys:
                key += "_"
            keys.add(key)
            names.add(row.knowledge.name)
            rows.append(
                row.model_copy(update={"knowledge": row.knowledge.model_copy(update={"key": key})})
            )
    return rows


def _normalize(row: CandidateResponse | None, available: dict[str, UUID]) -> list[AdmissionAnswer]:
    checks = row.checks if row else []
    counts = Counter(c.code for c in checks)
    by_code = {c.code: c for c in checks}
    result: list[AdmissionAnswer] = []
    for rule in CRITERIA:
        c = by_code.get(rule.code)
        ids = list(dict.fromkeys(available[s] for s in c.sources if s in available)) if c else []
        reason = c.reason.strip() if c else ""
        valid = bool(
            c
            and counts[rule.code] == 1
            and ids
            and reason
            and all(s in available for s in c.sources)
        )
        if c and c.verdict == "na" and rule.code not in {"S1", "S2", "R3"}:
            valid = False
        result.append(
            AdmissionAnswer(
                code=rule.code,
                verdict=c.verdict if c and valid else "uncertain",
                reason=reason if valid else f"应答缺失、重复或缺少有效教材出处。{reason}",
                node_ids=ids,
            )
        )
    return result


def decide(
    kc: ModelKnowledge,
    first: CandidateResponse | None,
    second: CandidateResponse | None,
    available: dict[str, UUID],
    paired: bool,
) -> KnowledgeDecision:
    """任何一轮缺项、出处越界或入选条件不成立，均不能因另一轮同意而放行。"""
    rounds = [_normalize(row, available) for row in (first, second)]
    summaries = {"include": "入选", "exclude": "排除", "merge": "合并", "pending": "待核对"}
    notes: list[str] = []
    for row, results in zip((first, second), rounds, strict=True):
        if not row or set(c.code for c in row.checks) != {c.code for c in CRITERIA}:
            notes.append("判断标准未完整对应。")
            continue
        votes = {c.code: c.verdict for c in results}
        # 两轮均确认“只作前提”时，是否还有同义表述不影响排除。
        # 正式入选仍要求所有适用项都有可靠证据。
        scope_excludes = (
            row.outcome == "exclude"
            and votes["S3"] == "fail"
            and votes["S1"] in {"fail", "na"}
            and votes["S2"] in {"fail", "na"}
            and votes["S4"] == "fail"
        )
        if any(v == "uncertain" for v in votes.values()) and not scope_excludes:
            notes.append("有标准缺少可核实的判断或出处。")
        if row.outcome == "include" and (
            any(v == "fail" for code, v in votes.items() if code not in {"S1", "S2"})
            or "pass" not in (votes["S1"], votes["S2"])
        ):
            notes.append("入选结论与定义、范围或去重判据矛盾。")
        if row.outcome == "exclude" and "fail" not in votes.values():
            notes.append("未指出排除所依据的不通过项。")
        if row.outcome == "merge" and not (
            row.merge_key
            and row.merge_key != kc.key
            and "fail" in (votes["R2"], votes["R3"], votes["R4"])
        ):
            notes.append("缺少可核实的合并依据。")
    if (
        first
        and second
        and (first.outcome != second.outcome or first.merge_key != second.merge_key)
    ):
        notes.append("提炼与复核对是否入选意见不同。")
    if second and second.outcome == "include" and not paired:
        notes.append("复核发现可能漏提的知识，尚缺对应知识任务。")
    return KnowledgeDecision(
        knowledge=kc,
        outcome="pending" if notes or not second else second.outcome,
        reason=" ".join(dict.fromkeys(notes)) or (second.reason if second else "缺少复核。"),
        merge_key=second.merge_key if second and not notes and second.outcome == "merge" else None,
        extraction=rounds[0],
        review=rounds[1],
        first_summary=f"{summaries[first.outcome]}。{first.reason}"
        if first
        else "缺少唯一首轮结果。",
        review_summary=f"{summaries[second.outcome]}。{second.reason}"
        if second
        else "缺少唯一复核结果。",
    )


def schedule(by_unit: list[list[BoundaryCandidate]]) -> list[tuple[int, list[BoundaryCandidate]]]:
    """冻结每批的候选次序，首轮与复核针对同一组对象。"""
    return [
        (unit, rows[i : i + GROUP_SIZE])
        for unit, rows in enumerate(by_unit)
        for i in range(0, len(rows), GROUP_SIZE)
    ] or [(0, [])]


def unit_text(plan: UnitPlan, labels: dict[UUID, str]) -> dict[str, JsonValue]:
    """复核可独立查阅整单元上下文，包括首次提炼未引用的练习、例题与总结。"""
    return {
        labels[n.node_id]: {
            "type": n.node_kind,
            "parent": labels.get(n.parent_id) if n.parent_id else None,
            "text": (n.content or {}).get("text") or (n.content or {}).get("short_title") or "",
            "structure": (n.content or {}).get("structure"),
        }
        for ns in plan.chapters().values()
        for n in ns
    }


def finalize(
    edition: UUID,
    model: TeachingModel,
    reviews: list[TeachingReview],
    by_unit: list[list[BoundaryCandidate]],
    plans: list[UnitPlan],
    labels: dict[UUID, str],
    rounds: list[JudgmentBatch],
    catalogs: list[BoundaryCatalog] | None = None,
) -> tuple[TeachingModel, list[TeachingReview], KnowledgeAdmission]:
    """只把通过双轮判断的知识及对应任务放回模型，其他判断保留为可回查的记录。"""
    batches = schedule(by_unit)
    if len(rounds) != 2 * len(batches):
        raise ValueError("知识提炼和独立复核未完成。")
    paired = {k.key for k in model.knowledge}
    decisions: list[KnowledgeDecision] = []
    for i, (unit, batch) in enumerate(batches):
        sources = {
            labels[n.node_id]: n.node_id for ns in plans[unit].chapters().values() for n in ns
        }
        pair = rounds[2 * i : 2 * i + 2]
        for row in batch:
            key = row.knowledge.key
            answers = [[a for a in r.candidates if a.key == key] for r in pair]
            decisions.append(
                decide(
                    row.knowledge,
                    answers[0][0] if len(answers[0]) == 1 else None,
                    answers[1][0] if len(answers[1]) == 1 else None,
                    sources,
                    key in paired,
                )
            )
    # 全单元对读指出同义，而两个单项复核都主张独立收录时，留下实质分歧。
    # 单次对读没有足够权限自动合并，两条同时通过才需暂缓重复项。
    by_key = {r.knowledge.key: r for r in decisions}
    for i, catalog in enumerate(catalogs or []):
        originals = {r.knowledge.key: set(r.source_nodes) for r in by_unit[i]}
        unit_sources = {labels[n.node_id] for group in plans[i].chapters().values() for n in group}
        for pair in catalog.comparisons:
            keys = {pair.representative, pair.duplicate}
            cited = set(pair.sources)
            if len(keys) != 2 or not keys <= originals.keys() or not cited <= unit_sources:
                continue
            # 同一道题可用多种知识。只引用一方的教材，不能证明另一方也在教同一命题。
            if any(cited.isdisjoint(originals[key]) for key in keys):
                continue
            kept, other = by_key[pair.representative], by_key[pair.duplicate]
            if kept.outcome == other.outcome == "include":
                by_key[other.knowledge.key] = other.model_copy(
                    update={
                        "outcome": "pending",
                        "reason": (
                            f"全单元对读发现可能与《{kept.knowledge.name}》重复：{pair.reason}"
                            f"（教材出处：{'、'.join(pair.sources)}）。"
                            "两轮单项判断均主张独立入选，需核对教学差异。"
                        ),
                    }
                )
    decisions = list(by_key.values())
    included = {r.knowledge.key for r in decisions if r.outcome == "include"}
    decisions = [
        r.model_copy(
            update={
                "outcome": "pending",
                "merge_key": None,
                "reason": "指定的合并目标没有独立通过入选标准。",
            }
        )
        if r.outcome == "merge" and r.merge_key not in included
        else r
        for r in decisions
    ]
    kept_tasks = {
        t.key for t in model.tasks if t.knowledge_key is None or t.knowledge_key in included
    }
    by_kc = {t.knowledge_key: t for t in model.tasks if t.knowledge_key}
    # 合并保留两处教学出处，原先指向同义知识任务的先修也须一同迁移。
    reused: dict[str, list[UUID]] = {}
    aliases: dict[str, str] = {}
    for r in decisions:
        old = by_kc.get(r.knowledge.key)
        if r.merge_key and old:
            reused.setdefault(r.merge_key, []).extend([*old.source_nodes, *old.reuse_nodes])
            aliases[old.key] = by_kc[r.merge_key].key
    tasks = [
        t.model_copy(
            update={
                "prerequisites": [d for d in t.prerequisites if d.task_key in kept_tasks],
                "reuse_nodes": list(
                    dict.fromkeys(
                        n
                        for n in [*t.reuse_nodes, *reused.get(t.knowledge_key or "", [])]
                        if n not in t.source_nodes
                    )
                ),
            }
        )
        for t in model.tasks
        if t.key in kept_tasks
    ]
    retained_reviews = [
        r.model_copy(update={"task_keys": [k for k in r.task_keys if k in kept_tasks]})
        for r in reviews
        if not r.task_keys or any(k in kept_tasks for k in r.task_keys)
    ]
    task_index = {t.key: t for t in tasks}
    for original in model.tasks:
        current = task_index.get(original.key)
        if current is None:
            continue
        for dep in original.prerequisites:
            target = aliases.get(dep.task_key)
            if (
                not target
                or target == current.key
                or any(d.task_key == target for d in current.prerequisites)
            ):
                continue
            if _needs(task_index, target, current.key):
                retained_reviews.append(
                    pending_review(
                        edition,
                        ReviewFinding(
                            title="核对合并后的先修",
                            detail=f"《{current.name}》原先引用了已合并的知识。改指《{task_index[target].name}》会形成循环，请核对依赖方向。",
                            kind="model",
                            node_ids=current.source_nodes,
                            task_keys=[current.key, target],
                        ),
                    )
                )
                continue
            current.prerequisites.append(dep.model_copy(update={"task_key": target}))
    for r in decisions:
        if r.outcome == "pending":
            retained_reviews.append(
                pending_review(
                    edition,
                    ReviewFinding(
                        title=f"核对知识候选《{r.knowledge.name}》",
                        detail=r.reason
                        + " 本次未自动纳入。请对照知识候选的逐项依据，再决定是否手工补入。",
                        kind="model",
                        node_ids=list(
                            dict.fromkeys(n for c in r.review + r.extraction for n in c.node_ids)
                        ),
                        task_keys=[],
                    ),
                ).model_copy(update={"candidate_key": r.knowledge.key})
            )
    return (
        model.model_copy(
            update={"knowledge": [k for k in model.knowledge if k.key in included], "tasks": tasks}
        ),
        retained_reviews,
        KnowledgeAdmission(version=VERSION, criteria=CRITERIA, decisions=decisions),
    )


def _needs(tasks: dict[str, ModelTask], start: str, sought: str) -> bool:
    """逐条迁移合并关系时，已接入的关系也参与环路检查。"""
    todo = [start]
    seen: set[str] = set()
    while todo:
        key = todo.pop()
        if key == sought:
            return True
        if key not in seen:
            seen.add(key)
            todo.extend(d.task_key for d in tasks[key].prerequisites)
    return False
