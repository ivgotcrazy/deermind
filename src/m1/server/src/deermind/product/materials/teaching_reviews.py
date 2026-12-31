"""为领域模型草稿登记逐项核对依据，保留原文和每次决定所在的版本事件。"""

from collections import Counter
from datetime import datetime
from uuid import UUID, uuid5

from deermind.abstractions.encoding import canonical_json
from deermind.foundation.system.public.errors import RequestError
from deermind.product.public.material_editions import (
    ReviewDecision,
    ReviewFinding,
    TeachingModel,
    TeachingReview,
)


def pending_review(edition: UUID, finding: ReviewFinding, occurrence: int = 0) -> TeachingReview:
    """在本版内派生稳定身份；同一来源的候选重试仍指向同一核对项。"""
    data = finding.model_dump(include=set(ReviewFinding.model_fields), mode="json")
    identity = uuid5(edition, canonical_json(["teaching-review", data, occurrence]))
    return TeachingReview.model_validate({**data, "key": str(identity)})


def legacy_finding(message: str) -> ReviewFinding:
    """保留历史说明全文；无可核实的来源和影响范围时按模型问题处理。"""
    return ReviewFinding(
        title=message[:36] or "历史提炼说明",
        detail=message,
        kind="model",
        node_ids=[],
        task_keys=[],
    )


def legacy_reviews(edition: UUID, issues: list[str]) -> list[TeachingReview]:
    """即使历史版本有重复说明，也可独立处理每次登记的事项。"""
    occurrences: Counter[str] = Counter()
    result: list[TeachingReview] = []
    for message in issues:
        result.append(pending_review(edition, legacy_finding(message), occurrences[message]))
        occurrences[message] += 1
    return result


def decide_review(
    reviews: list[TeachingReview],
    key: str | None,
    decision: ReviewDecision | None,
    reason: str,
    actor: str,
    now: datetime,
) -> list[TeachingReview]:
    """只更改本版指定的一项，重开或关闭前须确认其现态并记录理由。"""
    if key is None or decision is None or not reason.strip():
        raise RequestError(422, "invalid_review", "请选择核对项和决定，并填写处理理由。")
    selected = next((review for review in reviews if review.key == key), None)
    if not selected:
        raise RequestError(422, "invalid_review", "该核对项不属于此版草稿。")
    if (decision == "reopen") != (selected.resolution is not None):
        raise RequestError(409, "review_state_conflict", "核对状态已变化，请刷新后重试。")
    updated = selected.model_copy(
        update={
            "resolution": None if decision == "reopen" else decision,
            "reason": reason.strip(),
            "reviewed_by": actor,
            "reviewed_at": now,
        }
    )
    return [updated if review.key == key else review for review in reviews]


def unpaired(model: TeachingModel, reviews: list[TeachingReview]) -> set[str]:
    """只容许原来就有未决配对问题的对象等待补建。"""
    direct = {t.knowledge_key for t in model.tasks}
    return {
        r.candidate_key
        for r in reviews
        if r.category == "missing_understanding"
        and r.resolution is None
        and r.candidate_key
        and r.candidate_key not in direct
    }


def review_actions(review: TeachingReview, model: TeachingModel) -> list[ReviewDecision]:
    if review.kind == "note":
        return []
    if review.resolution:
        return ["reopen"]
    if review.category == "missing_understanding":
        retained = any(k.key == review.candidate_key for k in model.knowledge)
        if retained and not any(t.knowledge_key == review.candidate_key for t in model.tasks):
            return []
        return ["resolved"]
    return ["resolved", "kept"]


def recheck(
    reviews: list[TeachingReview], model: TeachingModel, previous: TeachingModel | None = None
) -> list[TeachingReview]:
    """变更触及已签署的对象时重新核对，保留原决定所在的历史事实。"""

    def affected(r: TeachingReview, data: TeachingModel) -> list[object]:
        keys = set(r.knowledge_keys)
        intents = {(ref.section_id, ref.id) for ref in r.intent_refs}
        return [
            *[k for k in data.knowledge if k.key in keys],
            *[t for t in data.tasks if t.key in r.task_keys or t.knowledge_key in keys],
            *[
                obj
                for obj in [*data.knowledge, *data.tasks]
                if any((ref.section_id, ref.id) in intents for ref in obj.intent_refs)
            ],
        ]

    result: list[TeachingReview] = []
    for r in reviews:
        if previous and r.resolution and affected(r, model) != affected(r, previous):
            r = r.model_copy(
                update={"resolution": None, "reason": "", "reviewed_by": None, "reviewed_at": None}
            )
        result.append(r.model_copy(update={"allowed_actions": review_actions(r, model)}))
    return result
