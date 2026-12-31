"""按节独立提炼，再按单元归并。消费候选前缀后只给出下一次请求或完整草稿。"""

from collections.abc import Sequence
from dataclasses import dataclass
from uuid import UUID

from deermind.product.materials.extraction_candidates import Encode
from deermind.product.materials.extraction_merge import merge_batch
from deermind.product.materials.extraction_relations import (
    dependencies,
    isolate_cycles,
    overlap,
    understanding,
    uses,
)
from deermind.product.materials.section_extraction import Extraction, NextRequest, Request
from deermind.product.materials.teaching_model import validate_model
from deermind.product.materials.teaching_reviews import recheck, unpaired
from deermind.product.public.material_editions import (
    Edition,
    ModelKnowledge,
    ModelTask,
    TeachingModel,
    TeachingReview,
)
from pydantic import JsonValue


@dataclass(frozen=True)
class Draft:
    model: TeachingModel
    reviews: list[TeachingReview]


def advance(
    identity: UUID, source: Edition, values: Sequence[dict[str, JsonValue]], encode: Encode
) -> Request | Draft:
    state = Extraction(identity, source, values)
    units: dict[UUID, set[UUID]] = {}
    try:
        for section, group in state.sections().items():
            state.section(section, group)
            parent = group[0].parent_id
            owner = source.edition_id
            seen: set[UUID] = set()
            while parent and parent not in seen:
                seen.add(parent)
                node = state.nodes[parent]
                if node.node_kind == "unit":
                    owner = parent
                    break
                if node.node_kind == "chapter":
                    owner = parent
                parent = node.parent_id
            units.setdefault(owner, set()).add(section)
        knowledge: list[ModelKnowledge] = []
        applications: list[ModelTask] = []
        for sections in units.values():
            ks = [k for k in state.knowledge if k.chapter_id in sections]
            ts = [t for t in state.tasks if t.chapter_id in sections]
            knowledge.extend(merge_batch(state, ks, encode))
            applications.extend(merge_batch(state, ts, encode))
        state.tasks = []
        for sections in units.values():
            state.knowledge = [k for k in knowledge if k.chapter_id in sections]
            understanding(state)
        state.knowledge = knowledge
        for task in applications:
            if task.key in state.alternatives:
                task = task.model_copy(
                    update={
                        "description": task.description
                        + "\n允许的做法："
                        + state.alternatives[task.key]
                    }
                )
            state.tasks.append(uses(state, task, encode))
        state.tasks = [dependencies(state, t, encode) for t in state.tasks]
        isolate_cycles(state)
        state.tasks = [overlap(state, t) for t in state.tasks]
    except NextRequest as next_step:
        return next_step.request
    if state.position != len(values):
        raise ValueError("提炼结果超出已固定的步骤范围。")
    if not state.intents or not (state.knowledge or state.tasks):
        raise ValueError("教材未形成可用的知识或任务，不能保存空模型。")
    model = TeachingModel(
        intents=state.intents,
        knowledge=state.knowledge,
        tasks=state.tasks,
        merged_keys=state.redirects,
    )
    validate_model(model, source.nodes, pending=unpaired(model, state.reviews))
    return Draft(model, recheck(state.reviews, model))
