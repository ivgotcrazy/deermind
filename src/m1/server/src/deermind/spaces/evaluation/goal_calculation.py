"""按固定目标与已有作答观测派生达成状态，保留每项依据。"""

from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal
from typing import Literal
from uuid import UUID

from deermind.abstractions.encoding import canonical_json
from deermind.abstractions.events import Ref
from deermind.product.public.learning_targets import GoalItem, TargetAspect
from deermind.spaces.domain.public import SolutionRef
from deermind.spaces.evaluation import belief
from deermind.spaces.evaluation.public import (
    AspectDecision,
    Attainment,
    ClaimRef,
    Decision,
    GoalDecision,
    ItemDecision,
    MethodDecision,
)
from pydantic import JsonValue

THRESHOLD = Decimal("0.90")

type GoalKey = tuple[UUID, SolutionRef | None, str]
type BeliefKey = tuple[ClaimRef, SolutionRef | None, str]


@dataclass(frozen=True)
class CoveredAnswer:
    """保留同一证据的资格、已知条件与题面核实范围，供目标条件匹配。"""

    evidence_ref: Ref
    qualification: Literal["eligible", "ineligible", "unknown"]
    condition_values: Mapping[str, JsonValue]
    verified_scope: str | None = None


@dataclass(frozen=True)
class Observation:
    """仅收集同一份不可变掌握快照所引用的作答证据。"""

    p_obs: Decimal | None
    covered_answers: Sequence[CoveredAnswer]
    last_observed_at: datetime | None = None


def _covers(required: Mapping[str, JsonValue], actual: Mapping[str, JsonValue]) -> bool:
    # 逐项核对要求条件：键须存在，且规范序列化后取值一致；任一不满足即不覆盖。
    return all(
        key in actual and canonical_json(actual[key]) == canonical_json(value)
        for key, value in required.items()
    )


def _aspect(
    item: GoalItem,
    method: SolutionRef | None,
    aspect: TargetAspect,
    gaps: Mapping[GoalKey, Sequence[str]],
    snapshot: Mapping[BeliefKey, Observation],
) -> AspectDecision:
    code = aspect.aspect_ref.aspect_code
    gap = gaps.get((item.item_id, method, code), ())
    # 该方面仍有未补的差距，直接判未准备，不再看观测概率。
    if gap:
        return AspectDecision(
            readiness="unprepared",
            attainment=None,
            reasons=list(gap),
            aspect_code=code,
            p_obs=None,
            evidence_refs=[],
        )
    observed = snapshot.get((item.claim_ref, method, code))
    # 无观测记录或观测概率缺失，达成状态记未知，仍算就绪待补证。
    if observed is None or observed.p_obs is None:
        return AspectDecision(
            readiness="ready",
            attainment="unknown",
            reasons=["no_observation"],
            aspect_code=code,
            p_obs=None,
            evidence_refs=list(
                dict.fromkeys(answer.evidence_ref for answer in observed.covered_answers)
            )
            if observed
            else [],
        )
    probability = observed.p_obs
    # 观测概率必须是有限值且落在 [0,1]，否则判记录非法。
    if not probability.is_finite() or not 0 <= probability <= 1:
        raise ValueError("Invalid observation probability")
    # 概率来自整份快照。另查是否有合资格的作答覆盖目标条件，覆盖情况决定能否使用该概率。
    covered = [
        answer.evidence_ref
        for answer in observed.covered_answers
        if (
            answer.qualification == "eligible"
            and _covers(aspect.condition_values, answer.condition_values)
            and (
                not item.task_conditions.description
                or item.task_conditions.description == answer.verified_scope
            )
        )
    ]
    attainment: Attainment = (
        "unknown" if not covered else ("met" if probability >= THRESHOLD else "needs_strengthening")
    )
    # 按达成状态映射原因码；未知时再区分是有答案但条件未知，还是完全无观测。
    reason = {
        "unknown": "condition_unknown" if observed.covered_answers else "no_observation",
        "met": "threshold_met",
        "needs_strengthening": "below_threshold",
    }[attainment]
    return AspectDecision(
        readiness="ready",
        attainment=attainment,
        reasons=[reason],
        aspect_code=code,
        p_obs=probability,
        last_observed_at=observed.last_observed_at,
        evidence_refs=list(
            dict.fromkeys(answer.evidence_ref for answer in observed.covered_answers)
        ),
    )


def _combine(children: Sequence[Decision], *, any_one: bool = False) -> Decision:
    # 无子节点可聚合，判定义缺失、未准备。
    if not children:
        return Decision(readiness="unprepared", attainment=None, reasons=["definition_missing"])
    states = [child.attainment for child in children]
    reasons = list(dict.fromkeys(reason for child in children for reason in child.reasons))
    # 任一通过模式下，只要有一个子节点达成，整体即达成。
    if any_one and "met" in states:
        return Decision(readiness="ready", attainment="met", reasons=reasons)
    # 存在未准备（None）的子节点，整体也判未准备。
    if None in states:
        return Decision(readiness="unprepared", attainment=None, reasons=reasons)
    # 任一通过：全部待加强才整体待加强；全部通过：任一待加强即整体待加强。
    if (any_one and all(state == "needs_strengthening" for state in states)) or (
        not any_one and "needs_strengthening" in states
    ):
        return Decision(readiness="ready", attainment="needs_strengthening", reasons=reasons)
    # 其余情况：仍含未知则记未知，否则整体达成。
    return Decision(
        readiness="ready", attainment="unknown" if "unknown" in states else "met", reasons=reasons
    )


def current_mastery(stored: GoalDecision, as_of: datetime | None) -> GoalDecision:
    """Task 各方面从固定作答时点推算。历史观测和证据保留，实时均值只含启用方面。"""
    items: list[ItemDecision] = []
    for item in stored.items:
        if not item.aspects or any(
            a.aspect_code not in belief.SCORED_ASPECTS for a in item.aspects
        ):
            items.append(item)
            continue
        aspects: list[AspectDecision] = []
        for aspect in item.aspects:
            if aspect.readiness != "ready":
                aspects.append(aspect)
                continue
            if aspect.p_obs is None or aspect.attainment == "unknown":
                aspects.append(
                    aspect.model_copy(
                        update={"current_probability": Decimal(str(belief.M1_PARAMETERS.p0))}
                    )
                )
                continue
            probability = (
                belief.decayed_probability(aspect.p_obs, aspect.last_observed_at, as_of)
                if as_of
                else aspect.p_obs
            )
            due = aspect.p_obs >= THRESHOLD > probability
            met = probability >= THRESHOLD
            aspects.append(
                aspect.model_copy(
                    update={
                        "current_probability": probability,
                        "retest_due": due,
                        "attainment": "met" if met else "needs_strengthening",
                        "reasons": [
                            "retest_due" if due else "threshold_met" if met else "below_threshold"
                        ],
                    }
                )
            )
        summary = _combine(aspects)
        values = [a.current_probability for a in aspects if a.current_probability is not None]
        mean = sum(values, Decimal(0)) / len(values) if len(values) == len(aspects) else None
        if mean is not None and any(a.attainment != "unknown" for a in aspects):
            summary = summary.model_copy(
                update={"attainment": "met" if mean >= THRESHOLD else "needs_strengthening"}
            )
        items.append(
            item.model_copy(
                update={**summary.model_dump(), "aspects": aspects, "current_probability": mean}
            )
        )
    return GoalDecision(**_combine(items).model_dump(), items=items)


def derive_target(
    items: Sequence[GoalItem],
    gaps: Mapping[GoalKey, Sequence[str]],
    snapshot: Mapping[BeliefKey, Observation],
    *,
    as_of: datetime | None = None,
) -> GoalDecision:
    """按已保存的判断推导目标达成情况，不重评作答或更新概率。"""
    result: list[ItemDecision] = []
    # 逐层聚合：目标项 → 解法 → 方面，先算方面决策再向上汇总。
    for item in items:
        methods: list[MethodDecision] = []
        for method in item.methods:
            aspects = [
                _aspect(item, method.method_ref, aspect, gaps, snapshot)
                for aspect in method.aspects
            ]
            summary = _combine(aspects)
            methods.append(
                MethodDecision(
                    **summary.model_dump(),
                    method_ref=method.method_ref,
                    aspects=aspects,
                )
            )
        task_aspects = [_aspect(item, None, aspect, gaps, snapshot) for aspect in item.aspects]
        result.append(
            ItemDecision(
                **_combine(
                    task_aspects or methods, any_one=item.method_mode == "any_one"
                ).model_dump(),
                item_id=item.item_id,
                claim_ref=item.claim_ref,
                method_mode=item.method_mode,
                methods=methods,
                aspects=task_aspects,
            )
        )
    return current_mastery(GoalDecision(**_combine(result).model_dump(), items=result), as_of)
