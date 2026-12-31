"""同批内存候选筛选。相似度只缩小核对范围，不能直接建立关系。"""

from collections.abc import Callable, Iterable, Sequence
from math import isfinite, sumprod

from deermind.product.public.material_editions import ModelKnowledge, ModelTask, TeachingIntent

type Encode = Callable[[str], list[float]]


def similarity(a: list[float], b: list[float]) -> float:
    if not a or len(a) != len(b):
        raise ValueError("教材提炼向量缺失或维度不一致。")
    score = float(sumprod(a, b))
    if not isfinite(score) or abs(score) > 1.00001:
        raise ValueError("教材提炼向量无效。")
    return score


def concept_text(k: ModelKnowledge) -> str:
    return "\n".join([k.name, k.meaning, k.applicability])


def top(scores: dict[str, float], count: int) -> list[str]:
    return sorted(scores, key=lambda key: (-scores[key], key))[:count]


def pairs(
    items: Sequence[ModelKnowledge | ModelTask], encode: Encode
) -> dict[tuple[str, str], float]:
    vectors = {
        x.key: encode(
            concept_text(x) if isinstance(x, ModelKnowledge) else x.name + "\n" + x.description
        )
        for x in items
    }
    candidates: dict[tuple[str, str], float] = {}
    for i, a in enumerate(items):
        same: dict[str, float] = {}
        cross: dict[str, float] = {}
        for j, b in enumerate(items):
            if i == j:
                continue
            value = similarity(vectors[a.key], vectors[b.key])
            if isinstance(a, ModelKnowledge):
                if i < j and value >= 0.85:
                    candidates[a.key, b.key] = value
            else:
                (same if a.chapter_id == b.chapter_id else cross)[b.key] = value
        for group in [same, cross]:
            for key in top(group, 1):
                first, second = sorted([key, a.key])
                candidates[first, second] = group[key]
    return dict(sorted(candidates.items()))


def related(a: ModelTask, b: ModelTask | ModelKnowledge) -> bool:
    return any(r in b.intent_refs for r in a.intent_refs) or bool(
        set(a.source_nodes + a.reuse_nodes).intersection(b.source_nodes + b.reuse_nodes)
    )


def uses(
    task: ModelTask, knowledge: list[ModelKnowledge], intents: list[TeachingIntent], encode: Encode
) -> list[ModelKnowledge]:
    keys = {k.key for k in knowledge if related(task, k)}
    for intent in intents:
        if any(r.id == intent.id and r.section_id == intent.section_id for r in task.intent_refs):
            v = encode(intent.description)
            keys.update(top({k.key: similarity(v, encode(concept_text(k))) for k in knowledge}, 3))
    return [k for k in knowledge if k.key in keys]


def concepts(task: ModelTask) -> set[str]:
    return (
        {task.knowledge_key}
        if task.knowledge_key
        else {k.knowledge_key for k in task.related_knowledge}
    )


def prerequisites(task: ModelTask, tasks: Iterable[ModelTask], encode: Encode) -> list[ModelTask]:
    others = [t for t in tasks if t.key != task.key]
    target = [encode(r.text) for r in task.capability_requirements]
    scores: dict[str, float] = {}
    for candidate in others:
        text = "\n".join([candidate.name, *(r.text for r in candidate.capability_requirements)])
        v = encode(text)
        scores[candidate.key] = max(similarity(v, r) for r in target)
    semantic = top(scores, 2)
    return [
        t
        for t in others
        if t.chapter_id == task.chapter_id or concepts(t) & concepts(task) or t.key in semantic
    ]
