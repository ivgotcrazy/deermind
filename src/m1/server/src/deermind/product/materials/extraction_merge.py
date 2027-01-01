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
        for key in ids.copy():
            parent = state.nodes[key].parent_id
            if (
                parent
                and parent not in parents
                and state.nodes[parent].node_kind in {"example", "exercise"}
            ):
                ids.append(parent)
                parents.add(parent)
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


def merged_requirements(
    a: ModelTask, b: ModelTask, decision: out.ApplicationComparison
) -> list[CapabilityRequirement]:
    if not decision.accepts_original or not decision.preserves_required:
        return []
    left = {r.id: r for r in a.capability_requirements}
    right = {r.id: r for r in b.capability_requirements}
    rows: list[CapabilityRequirement] = []
    for item in decision.requirements:
        sources: list[UUID] = []
        for side, ids in ((left, item.a_ids), (right, item.b_ids)):
            for key in ids:
                original = side.pop(key, None)
                if not original:
                    return []
                sources.extend(original.source_nodes)
        if not sources or not item.result.strip():
            return []
        rows.append(
            CapabilityRequirement(
                id=f"R{len(rows) + 1}",
                text=item.result.strip(),
                source_nodes=list(dict.fromkeys(sources)),
            )
        )
    return [] if left or right else rows


def compare(
    state: Extraction, a: ModelTask | ModelKnowledge, b: ModelTask | ModelKnowledge
) -> tuple[str, list[CapabilityRequirement]] | None:
    rows: list[CapabilityRequirement] = []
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
        if (relation in {"相同", "甲更窄", "乙更窄"}) != (result.core != "不适用") or (
            relation in {"甲更窄", "乙更窄"} and result.core == "一致"
        ) != (result.extra != "不适用"):
            uncertain = True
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
            and "否" in (comparison.dedicated, comparison.extension)
        )
        reason = comparison.issue + comparison.witness + comparison.special_reason
        if relation in {"甲更窄", "乙更窄"}:
            uncertain |= (
                "不适用" in (comparison.dedicated, comparison.extension)
                or not comparison.special_reason.strip()
            )
        else:
            uncertain |= (comparison.dedicated, comparison.extension) != ("不适用", "不适用")
        if merge:
            rows = merged_requirements(a, b, comparison)
            if not rows:
                uncertain = True
                reason += "合并要求未完整承接双方或双向检查未通过。"
        if merge and a.assessment_requirements != b.assessment_requirements:
            uncertain = True
            reason += "两项评估要求不一致。"
    if (
        not left
        or not right
        or not state.valid_citations(left, a.source_nodes)
        or not state.valid_citations(right, b.source_nodes)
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
    return (b.key if relation == "甲更窄" else a.key), rows


def merge_batch[T: ModelTask | ModelKnowledge](
    state: Extraction, items: list[T], encode: Encode
) -> list[T]:
    by_key = {item.key: item for item in items}
    proposed: dict[str, set[str]] = defaultdict(set)
    plans: dict[tuple[str, str], list[CapabilityRequirement]] = {}
    for left, right in pairs(items, encode):
        plan = compare(state, by_key[left], by_key[right])
        if plan:
            keep, rows = plan
            drop = right if keep == left else left
            plans[drop, keep] = rows
            proposed[drop].add(keep)
    targets = {v for choices in proposed.values() for v in choices}
    for dropped, choices in proposed.items():
        old = by_key[dropped]
        if (
            len(choices) != 1
            or dropped in targets
            or any(k in proposed or sum(k in c for c in proposed.values()) > 1 for k in choices)
        ):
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
            update["capability_requirements"] = plans[dropped, key]
            alternatives = list(
                dict.fromkeys(
                    state.alternatives[k] for k in (key, dropped) if k in state.alternatives
                )
            )
            if alternatives:
                state.alternatives[key] = "；".join(alternatives)
        by_key[key] = keep.model_copy(update=update)
        state.redirects[dropped] = key
        del by_key[dropped]
    return list(by_key.values())
