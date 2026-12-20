"""按目标顺序归集直接考查任务。复用、前置和关联知识不参与评价或生成证据。"""

from collections import Counter, defaultdict
from decimal import Decimal
from typing import Literal
from uuid import UUID

from deermind.foundation.system.public.errors import RequestError
from deermind.product.learning.targets import ClaimReader
from deermind.product.public.courses import KnowledgeProgress
from deermind.product.public.learning_targets import GoalItem
from deermind.product.public.material_editions import MapTask
from deermind.spaces.domain.public import KnowledgeRef, TaskRef
from deermind.spaces.evaluation.public import ItemDecision

type Processing = Literal["pending", "failed"] | None


async def invalid_claims(items: list[GoalItem], domain: UUID, read: ClaimReader) -> set[UUID]:
    """只核对固定修订，旧版按方法评价的目标不参与知识汇总。"""
    invalid: set[UUID] = set()
    for item in items:
        if not item.task_ref:
            continue
        ref = item.claim_ref
        try:
            claim = (await read(ref.claim_id, ref.revision)).claim
        except RequestError as error:
            if error.status != 404:
                raise
            invalid.add(item.item_id)
            continue
        definition = claim.definition
        codes = [r.aspect_code for r in definition.aspect_rules]
        if (
            claim.claim_ref != ref
            or definition.domain_id != domain
            or definition.task_ref != item.task_ref
            or definition.methods
            or len(codes) != len(set(codes))
            or set(codes) != {a.aspect_ref.aspect_code for a in item.aspects}
            or any(not rule.criterion_ids for rule in definition.aspect_rules)
        ):
            invalid.add(item.item_id)
    return invalid


def _matches(item: GoalItem, rows: list[MapTask], result: ItemDecision | None) -> bool:
    expected = rows[0].assessment_requirements
    if not expected or any(
        row.assessment_basis != "task_requirements"
        or row.assessment_requirements != expected
        or row.knowledge_names != rows[0].knowledge_names
        for row in rows
    ):
        return False
    codes = expected.assessed_aspects()
    if (
        len(item.aspects) != len(codes)
        or {a.aspect_ref.aspect_code for a in item.aspects} != codes
        or any(a.aspect_ref.claim_ref != item.claim_ref for a in item.aspects)
    ):
        return False
    return result is None or (
        result.claim_ref == item.claim_ref
        and result.readiness == "ready"
        and result.attainment is not None
        and len(result.aspects) == len(codes)
        and {a.aspect_code for a in result.aspects} == codes
        and all(a.readiness == "ready" for a in result.aspects)
        and (result.attainment == "unknown" or result.current_probability is not None)
    )


def _group(
    core: KnowledgeRef,
    name: str,
    ids: list[UUID],
    results: dict[UUID, ItemDecision],
    invalid: set[UUID],
    processing: Processing,
    incomplete: bool,
) -> KnowledgeProgress:
    # 只用已经按资格判断的任务结果。未知方面的初始估计不能使整项变为已测。
    valid = [results[i] for i in ids if i not in invalid and i in results]
    measured = [r for r in valid if r.attainment in ("met", "needs_strengthening")]
    met = sum(r.attainment == "met" for r in measured)
    mean = None
    if incomplete or invalid.intersection(ids):
        status = "unavailable"
    elif processing:
        status = processing
    elif not measured:
        status = "untested"
    elif len(measured) != len(ids):
        status = "partial"
    else:
        mean = sum(
            (r.current_probability for r in measured if r.current_probability is not None),
            Decimal(0),
        ) / len(ids)
        status = "met" if met == len(ids) else "needs_strengthening"
    return KnowledgeProgress(
        knowledge_ref=core,
        name=name,
        item_ids=ids,
        selected_count=len(ids),
        met_count=met,
        mean=mean,
        status=status,
        retest_item_ids=[r.item_id for r in valid if any(a.retest_due for a in r.aspects)],
    )


def summarize(
    items: list[GoalItem],
    entries: list[MapTask],
    decisions: list[ItemDecision] | None,
    unavailable: set[UUID],
    processing: Processing,
) -> tuple[list[KnowledgeProgress], list[UUID], list[UUID]]:
    """精确匹配版本并保留缺项。若核心归属无法还原，所有分母都可能不完整。"""
    by_task: dict[TaskRef, list[MapTask]] = defaultdict(list)
    for entry in entries:
        by_task[entry.task_ref].append(entry)
    task_counts = Counter(i.task_ref for i in items)
    counts = Counter(r.item_id for r in decisions or [])
    results = {r.item_id: r for r in decisions or []}
    groups: dict[KnowledgeRef, list[UUID]] = defaultdict(list)
    names: dict[KnowledgeRef, str] = {}
    composite: list[UUID] = []
    invalid = unavailable.copy()
    incomplete = False
    for item in items:
        if item.task_ref is None and item.methods:
            continue
        rows = by_task.get(item.task_ref, []) if item.task_ref else []
        key = item.item_id
        if (
            not rows
            or len(rows[0].knowledge) > 1
            or any(r.knowledge != rows[0].knowledge for r in rows)
        ):
            invalid.add(key)
            incomplete = True
            continue
        if (
            task_counts[item.task_ref] > 1
            or (decisions is not None and counts[key] != 1)
            or not _matches(item, rows, results.get(key))
        ):
            invalid.add(key)
        if not rows[0].knowledge:
            composite.append(key)
            continue
        core = rows[0].knowledge[0]
        labels = rows[0].knowledge_names
        name = labels[0] if len(labels) == 1 else ""
        if not name or names.setdefault(core, name) != name:
            invalid.add(key)
        groups[core].append(key)
    return (
        [
            _group(
                core,
                names.get(core, "知识名称缺失"),
                ids,
                results,
                invalid,
                processing or ("pending" if decisions is None else None),
                incomplete,
            )
            for core, ids in groups.items()
        ],
        composite,
        [i.item_id for i in items if i.item_id in invalid],
    )
