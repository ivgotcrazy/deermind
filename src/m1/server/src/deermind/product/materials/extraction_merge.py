"""只执行有明确去向的单次归并。多个去向、矛盾或传递推断交由管理员。"""

from collections import defaultdict
from uuid import UUID

from deermind.product.materials import extraction_contracts as out
from deermind.product.materials.extraction_candidates import Encode, pairs
from deermind.product.materials.section_extraction import Extraction
from deermind.product.public.material_editions import (
    CapabilityRequirement,
    ModelKnowledge,
    ModelTask,
)


def evidence(state: Extraction, x: ModelTask | ModelKnowledge) -> dict[str, object]:
    ids = x.source_nodes + x.reuse_nodes
    info: dict[str, object] = {
        "id": x.key,
        "name": x.name,
        "source_nodes": [state.names[k] for k in ids],
        "intent_ids": [state.names[r.section_id] + "/" + r.id for r in x.intent_refs],
    }
    if isinstance(x, ModelKnowledge):
        info.update(meaning=x.meaning, conditions=x.applicability)
    else:
        info.update(
            description=x.description,
            alternatives=state.alternatives.get(x.key, "无"),
            capability_requirements=[
                dict(id=r.id, result=r.text, source_nodes=[state.names[s] for s in r.source_nodes])
                for r in x.capability_requirements
            ],
            assessment_requirements=x.assessment_requirements.model_dump()
            if x.assessment_requirements
            else None,
        )
    return info


def background(
    state: Extraction, *items: ModelTask | ModelKnowledge, solutions: bool = False
) -> tuple[list[UUID], dict[str, object]]:
    refs = [r for item in items for r in item.intent_refs]
    ids = list(dict.fromkeys(n for item in items for n in item.source_nodes + item.reuse_nodes))
    if solutions:
        parents = set(ids)
        ids.extend(
            n.node_id
            for n in state.source.nodes
            if n.node_kind == "solution" and n.parent_id in parents and n.node_id not in parents
        )
    return ids, dict(
        nodes=state.materials(ids),
        intents=[
            dict(
                id=state.names[i.section_id] + "/" + i.id, description=i.description, basis=i.basis
            )
            for i in state.intents
            if any(r.section_id == i.section_id and r.id == i.id for r in refs)
        ],
    )


def compare(
    state: Extraction, a: ModelTask | ModelKnowledge, b: ModelTask | ModelKnowledge
) -> str | None:
    ids, context = background(state, a, b)
    if isinstance(a, ModelKnowledge):
        payload = dict(
            context,
            items=[evidence(state, a), evidence(state, b)],
            pairs=[dict(id="P1", a=a.key, b=b.key)],
        )
        result = state.call("book_kc_pair", payload, out.KnowledgeComparison).results[0]
        if result.pair_id != "P1":
            raise ValueError("知识归并返回了未请求的组合。")
        left, right = result.a_nodes, result.b_nodes
        relation = result.scope
        uncertain = "不确定" in (relation, result.core, result.extra)
        merge = result.core == "一致" and (
            relation == "相同" or (relation in {"甲更窄", "乙更窄"} and result.extra == "无")
        )
        reason = result.scope_reason + result.core_reason + result.extra_reason
    else:
        assert isinstance(b, ModelTask)
        comparison = state.call(
            "book_application_pair",
            dict(context, a=evidence(state, a), b=evidence(state, b)),
            out.ApplicationComparison,
        )
        left, right = comparison.a_nodes, comparison.b_nodes
        relation = comparison.relation
        uncertain = comparison.conflict != "无" or "不确定" in (
            relation,
            comparison.dedicated,
            comparison.extension,
        )
        merge = relation == "相同" or (
            relation in {"甲更窄", "乙更窄"}
            and comparison.dedicated == "否"
            and comparison.extension == "否"
        )
        reason = comparison.issue + comparison.witness + comparison.special_reason
        if merge and a.assessment_requirements != b.assessment_requirements:
            uncertain = True
            reason += "两项评估要求不一致。"
    if (
        not left
        or not right
        or not set(left) <= {state.names[n] for n in a.source_nodes}
        or not set(right) <= {state.names[n] for n in b.source_nodes}
    ):
        uncertain = True
        reason += "双方教材依据未能逐侧核实。"
    if uncertain:
        state.flag(
            "merge",
            f"请比较《{a.name}》和《{b.name}》",
            reason,
            ids,
            [a.key, b.key] if isinstance(a, ModelTask) else [],
            kc=a.key if isinstance(a, ModelKnowledge) else None,
            related=b.key if isinstance(b, ModelKnowledge) else None,
        )
        return None
    if not merge:
        return None
    return b.key if relation == "甲更窄" else a.key


def merge_batch[T: ModelTask | ModelKnowledge](
    state: Extraction, items: list[T], encode: Encode
) -> list[T]:
    by_key = {item.key: item for item in items}
    proposed: dict[str, set[str]] = defaultdict(set)
    for left, right in pairs(items, encode):
        keep = compare(state, by_key[left], by_key[right])
        if keep:
            proposed[right if keep == left else left].add(keep)
    targets = {v for choices in proposed.values() for v in choices}
    for dropped, choices in proposed.items():
        old = by_key[dropped]
        if len(choices) != 1 or dropped in targets or any(k in proposed for k in choices):
            state.flag(
                "merge",
                "归并方向待核对",
                f"《{old.name}》涉及多项归并，暂时分别保留。",
                old.source_nodes,
                [old.key] if isinstance(old, ModelTask) else [],
                kc=old.key if isinstance(old, ModelKnowledge) else None,
            )
            continue
        key = next(iter(choices))
        keep = by_key[key]
        update: dict[str, object] = {
            "intent_refs": list(dict.fromkeys([*keep.intent_refs, *old.intent_refs]))
        }
        same = old.chapter_id == keep.chapter_id
        add = "source_nodes" if same else "reuse_nodes"
        update[add] = list(
            dict.fromkeys((keep.source_nodes if same else keep.reuse_nodes) + old.source_nodes)
        )
        if isinstance(keep, ModelTask) and isinstance(old, ModelTask):
            rows: list[CapabilityRequirement] = []
            for row in keep.capability_requirements:
                extra = [
                    node
                    for r in old.capability_requirements
                    if r.text.strip() == row.text.strip()
                    for node in r.source_nodes
                ]
                rows.append(
                    row.model_copy(
                        update={"source_nodes": list(dict.fromkeys(row.source_nodes + extra))}
                    )
                )
            update["capability_requirements"] = rows
        by_key[key] = keep.model_copy(update=update)
        state.redirects[dropped] = key
        del by_key[dropped]
    return list(by_key.values())
