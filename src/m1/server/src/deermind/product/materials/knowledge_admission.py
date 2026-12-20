"""用冻结的教材出处逐条评定知识候选；两轮独立判断一致后才自动收录。"""

import re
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
    TeachingDependency,
    TeachingKnowledge,
    TeachingModel,
    TeachingReview,
)
from pydantic import Field, JsonValue, PrivateAttr


def criterion(code: str, title: str, question: str) -> AdmissionCriterion:
    return AdmissionCriterion(
        code=code,
        group="定义" if code.startswith("D") else "范围" if code.startswith("S") else "规则",
        title=title,
        question=question,
    )


CRITERIA = [
    criterion(
        "D1", "知识命题", "学生要理解什么概念、关系、规则或原理？只有题名、数值或答案不通过。"
    ),
    criterion("D2", "知识与任务", "指出可独立说明的知识。只列动作、作品或某题的操作过程不通过。"),
    criterion(
        "D3",
        "成立条件",
        "核对对象、条件和例外。若原命题允许反例，须指出失效处，不能替它补条件后通过。",
    ),
    criterion(
        "D4",
        "例题不自动产生知识",
        "指出例题专门教了什么。仅换数字或情境重用已有知识时，不产生新知识。",
    ),
    criterion(
        "S1",
        "本单元新授",
        "定位首次专门讲授、示范或引导归纳的内容。仅被使用不通过，纯深化可记不适用。",
    ),
    criterion(
        "S2",
        "已有知识的深化",
        "对照原有认识和新教的范围、关系或原理，指出深化的出处。只换例子不通过，纯新授可记不适用。",
    ),
    criterion(
        "S3",
        "前提知识边界",
        "区分教学对象和解题前提。纯前提不通过，新旧混合时指明新增认识，无法划清则不确定。",
    ),
    criterion(
        "S4",
        "教学意图的出处",
        "指出教材通过何种活动引导学生理解什么。只引用标题、题设或答案不能证明教学意图。",
    ),
    criterion("R1", "能跨题成立", "另举适用范围内的例子，指出不变的关系。只对原题取值成立不通过。"),
    criterion(
        "R2", "同义和多种表示", "比较对象、条件和关系。同一命题仅换说法、图示或算式时保留一项。"
    ),
    criterion(
        "R3",
        "特例与通则",
        "通则涵盖此特例时，说明单独讲授的新增认识。没有增量则合并，无包含关系可记不适用。",
    ),
    criterion(
        "R4",
        "与近邻知识的区别",
        "写出最近候选及只学其中一项还缺什么。无近邻须说明比较范围，材料不足则不确定。",
    ),
    criterion(
        "R5", "入选依据充分", "核对结论和教材证据是否一致。实质争议未解决时指出要核对的具体问题。"
    ),
]
VERSION = 2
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

    _focus_by_key: dict[str, str] | None = PrivateAttr(default=None)

    @classmethod
    def read(cls, data: dict[str, JsonValue]) -> "BoundaryCatalog":
        """旧执行按原格式回读。新版只传递有唯一且相同教学目的的配对。"""
        if "objectives" not in data:
            return cls.model_validate(data)
        report = FocusedCatalog.model_validate(data)
        counts = Counter(row.key for row in report.objectives)
        focuses: dict[str, str] = {
            row.key: row.focus
            for row in report.objectives
            if counts[row.key] == 1 and row.focus != "other" and row.question.strip()
        }
        catalog = cls(candidates=report.candidates)
        catalog._focus_by_key = focuses
        return catalog.model_copy(
            update={
                "comparisons": [
                    pair
                    for pair in report.comparisons
                    if catalog.permits_pair(pair.duplicate, pair.representative)
                ]
            }
        )

    def permits_pair(self, first: str, second: str) -> bool:
        """旧版没有教学目的记录。新版要求双方各有一种明确且相同的教学目的。"""
        focuses = self._focus_by_key
        return focuses is None or (first in focuses and focuses[first] == focuses.get(second))


class TeachingObjective(FactModel):
    """对读前独立记录每个候选的教学问题，供核查归并意见。"""

    key: str
    question: str = Field(min_length=1)
    focus: Literal[
        "calculation_rule", "justification", "meaning", "relationship", "synthesis", "other"
    ]


class FocusedCatalog(FactModel):
    """先描述各候选的教学目的，再比较能够互相替代的内容。"""

    objectives: list[TeachingObjective]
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
        BoundaryCandidate(knowledge=kc, source_nodes=nodes)
        for kc, nodes in draft.knowledge_sources()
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


def _comparison_conflict(kc: ModelKnowledge) -> str:
    """仅核对显式的二元大小比较；多对象、别称和其他表述仍需语义复核。"""
    title = re.split(r"[时，：；。]", kc.name)[-1].strip()
    pair = re.fullmatch(r"([一-龥A-Za-z]+?)[与和]([一-龥A-Za-z]+?)(?:的)?大小关系", title)
    if not pair:
        return ""
    subject, reference = pair.groups()
    # 只读结论分句，避免把“除数大于 1”等条件当作商的比较对象。
    comparisons = re.findall(
        rf"(?:^|[，,；;：:。])\s*{re.escape(subject)}(?:大于|小于|等于)\s*([一-龥A-Za-z]+)(?=\s*[，,；;。.]|\s*$)",
        kc.meaning,
    )
    if len(comparisons) >= 2 and len(set(comparisons)) == 1 and comparisons[0] != reference:
        return (
            f"标题比较“{subject}”与“{reference}”，正文多处比较“{subject}”与“{comparisons[0]}”。"
            "请核对名称与正文指向的对象。"
        )
    return ""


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
        # 新授或深化与“仅作前提”互斥。两轮同意排除或合并也不能掩盖同轮的矛盾。
        if votes["S3"] == "fail" and "pass" in (votes["S1"], votes["S2"]):
            notes.append("S1 或 S2 认定本单元有新授或深化，S3 却判为纯前提。请核对新增认识。")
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
    if first and second and first.outcome == second.outcome == "include":
        conflict = _comparison_conflict(kc)
        if conflict:
            notes.append(conflict)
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
    owners = {r.knowledge.key: i for i, rows in enumerate(by_unit) for r in rows}
    originals: dict[str, set[str]] = {}
    verified_pairs: set[tuple[str, str]] = set()
    for i, catalog in enumerate(catalogs or []):
        unit_sources = {labels[n.node_id] for group in plans[i].chapters().values() for n in group}
        for row in by_unit[i]:
            if row.knowledge.key in paired:
                originals[row.knowledge.key] = set(row.source_nodes) & unit_sources
        for pair in catalog.comparisons:
            # 跨单元只能由本单元指向前序。两边的引用要分别属于该候选的真实来源。
            if owners.get(pair.duplicate) != i or pair.duplicate == pair.representative:
                continue
            first = originals.get(pair.representative, set())
            second = originals.get(pair.duplicate, set())
            cited = set(pair.sources)
            if not (cited & first and cited & second and cited <= first | second):
                continue
            verified_pairs.add((pair.duplicate, pair.representative))
            kept, other = by_key[pair.representative], by_key[pair.duplicate]
            if kept.outcome == other.outcome == "include":
                by_key[other.knowledge.key] = other.model_copy(
                    update={
                        "outcome": "pending",
                        "reason": (
                            f"对读发现可能与《{kept.knowledge.name}》重复：{pair.reason}"
                            f"（教材出处：{'、'.join(pair.sources)}）。"
                            "两轮单项判断均主张独立入选，需核对教学差异。"
                        ),
                    }
                )
    # 即使两轮都建议合并，也不能拿另一单元的名称或单方引用作证。
    for key, result in by_key.items():
        target = result.merge_key
        if target and catalogs and not catalogs[owners[key]].permits_pair(key, target):
            by_key[key] = result.model_copy(
                update={
                    "outcome": "pending",
                    "merge_key": None,
                    "reason": "两项缺少相同教学目的的依据，请核对各自要回答的教学问题。",
                }
            )
        elif target and owners.get(target) != owners[key] and (key, target) not in verified_pairs:
            by_key[key] = result.model_copy(
                update={
                    "outcome": "pending",
                    "merge_key": None,
                    "reason": "跨单元合并缺少双方的教材依据，请对照前后两处的成立条件和新增认识。",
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
    tasks, retained_reviews = _reconcile(edition, model, reviews, included, decisions)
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


def _reconcile(
    edition: UUID,
    model: TeachingModel,
    reviews: list[TeachingReview],
    included: set[str],
    decisions: list[KnowledgeDecision],
) -> tuple[list[ModelTask], list[TeachingReview]]:
    """只重定向同义知识。除非能力定义和教学关系完全等价，否则保留原任务身份。"""
    merged = {r.knowledge.key: r.merge_key for r in decisions if r.merge_key}
    direct: dict[str, list[ModelTask]] = {}
    for task in model.tasks:
        if task.knowledge_key in included:
            direct.setdefault(task.knowledge_key, []).append(task)

    aliases: dict[str, str] = {}
    origins: dict[str, list[UUID]] = {}
    keep: dict[str, ModelTask] = {}
    for task in model.tasks:
        core = task.knowledge_key
        if core is None or core in included:
            keep[task.key] = task
        elif core in merged:
            target = merged[core]
            # 双轮合并只裁决知识。多种可能的承接任务仍须逐个核对。
            matches = [t for t in direct.get(target, []) if _same_performance(t, task)]
            if len(matches) == 1:
                winner = matches[0].key
                aliases[task.key] = winner
                origins.setdefault(winner, []).extend([*task.source_nodes, *task.reuse_nodes])
            else:
                keep[task.key] = task.model_copy(update={"knowledge_key": target})

    retained: list[TeachingReview] = []
    for review in reviews:
        keys = list(dict.fromkeys(aliases.get(k, k) for k in review.task_keys))
        keys = [k for k in keys if k in keep]
        if keys or not review.task_keys:
            retained.append(review.model_copy(update={"task_keys": keys}))

    result: list[ModelTask] = []
    for task in keep.values():
        issues: list[str] = []
        related: dict[str, TeachingKnowledge] = {}
        for link in task.related_knowledge:
            key = merged.get(link.knowledge_key, link.knowledge_key)
            if key not in included or key == task.knowledge_key or key in related:
                issues.append(
                    f"原关联知识 {link.knowledge_key} 已移出、重复或变为核心知识。"
                    f"原依据为“{link.reason}”。"
                )
                continue
            related[key] = link.model_copy(update={"knowledge_key": key})
        dependencies: dict[str, TeachingDependency] = {}
        for dep in task.prerequisites:
            key = aliases.get(dep.task_key, dep.task_key)
            if key not in keep or key == task.key or key in dependencies:
                issues.append(
                    f"前置任务 {dep.task_key} 已移出、重复或指向当前任务。原依据为“{dep.reason}”。"
                )
                continue
            dependencies[key] = dep.model_copy(update={"task_key": key})
        sources = list(
            dict.fromkeys(
                n
                for n in [*task.reuse_nodes, *origins.get(task.key, [])]
                if n not in task.source_nodes
            )
        )
        result.append(
            task.model_copy(
                update={
                    "related_knowledge": list(related.values()),
                    "prerequisites": list(dependencies.values()),
                    "reuse_nodes": sources,
                }
            )
        )
        if issues:
            retained.append(
                pending_review(
                    edition,
                    ReviewFinding(
                        title=f"核对《{task.name}》的教学关系",
                        detail="".join(issues) + "请对照教材确认修订后的关联知识和前置任务。",
                        kind="model",
                        node_ids=list(
                            dict.fromkeys(
                                [
                                    *task.source_nodes,
                                    *sources,
                                    *(
                                        n
                                        for link in [*task.related_knowledge, *task.prerequisites]
                                        for n in link.source_nodes
                                    ),
                                ]
                            )
                        ),
                        task_keys=[task.key],
                    ),
                )
            )
    return result, retained


def _same_performance(first: ModelTask, second: ModelTask) -> bool:
    """只有定义和要求完全相同的单项表现可自动复用。保留不同的评估和教学意图。"""
    ignored = {"key", "knowledge_key", "name", "chapter_id", "source_nodes", "reuse_nodes"}
    return (
        bool(first.description.strip())
        and (
            first.name == second.name
            or first.assessment_requirements is None
            and second.assessment_requirements is None
        )
        and first.model_dump(exclude=ignored) == second.model_dump(exclude=ignored)
    )
