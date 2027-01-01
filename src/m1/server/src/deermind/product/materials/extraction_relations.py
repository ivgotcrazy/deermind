"""根据逐条行为证据建立教学关系，隔离有争议的建议和环内边。"""

from deermind.product.materials import (
    extraction_candidates as candidates,
)
from deermind.product.materials import (
    extraction_contracts as out,
)
from deermind.product.materials.extraction_merge import background, evidence
from deermind.product.materials.section_extraction import Extraction, unique
from deermind.product.materials.teaching_model import is_teaching_text
from deermind.product.public.material_editions import (
    CapabilityRequirement,
    DraftAssessment,
    ModelTask,
    TeachingDependency,
    TeachingKnowledge,
)


def complete(actual: list[str], expected: list[str]) -> bool:
    if not actual:
        raise ValueError("判断结果缺少候选编号。")
    return sorted(actual) == sorted(expected)


def understanding(state: Extraction) -> None:
    if not state.knowledge:
        return
    _, context = background(state, *state.knowledge)
    result = state.call(
        "book_kc_understanding",
        dict(context, items=[evidence(state, k) for k in state.knowledge]),
        out.UnderstandingBatch,
    )
    answers = {r.kc_id: r for r in result.items}
    if not complete([r.kc_id for r in result.items], [k.key for k in state.knowledge]):
        raise ValueError("理解任务和请求的候选编号不一致。")
    for k in state.knowledge:
        response = answers[k.key]
        if response.correction.strip() or not response.capability_requirements:
            state.flag(
                "missing_understanding",
                "缺少知识理解任务",
                response.correction.strip() or "没有返回可用的能力要求。",
                k.source_nodes,
                kc=k.key,
            )
            continue
        if k.chapter_id is None:
            raise ValueError("知识未指定主节。")
        rows = [
            CapabilityRequirement(
                id=f"R{i}",
                text=r.result,
                source_nodes=state.cite(r.source_nodes, k.source_nodes + k.reuse_nodes),
            )
            for i, r in enumerate(response.capability_requirements, 1)
        ]
        state.tasks.append(
            ModelTask(
                key="understand." + k.key,
                chapter_id=k.chapter_id,
                source_nodes=k.source_nodes,
                reuse_nodes=k.reuse_nodes,
                intent_refs=k.intent_refs,
                task_type="knowledge_understanding",
                name="理解" + k.name,
                description=k.meaning + "\n适用条件：" + k.applicability,
                knowledge_key=k.key,
                capability_requirements=rows,
                assessment_requirements=DraftAssessment(
                    understanding=None, transfer_constraint=None
                ),
            )
        )


def uses(state: Extraction, task: ModelTask, encode: candidates.Encode) -> ModelTask:
    ids, context = background(state, task, solutions=True)
    group = candidates.uses(task, state.knowledge, state.intents, encode)
    group = [
        k
        for k in state.knowledge
        if k in group or set(ids).intersection(k.source_nodes + k.reuse_nodes)
    ]
    if not group:
        return task
    demonstrations = {k.key: background(state, k, solutions=True)[0] for k in group}
    extra = list(
        dict.fromkeys(
            n
            for nodes in demonstrations.values()
            for n in nodes
            if n not in ids and is_teaching_text(state.nodes[n])
        )
    )
    result = state.call(
        "book_teaching_use",
        dict(
            context,
            task=evidence(state, task),
            demonstrations=state.materials(extra),
            candidates=[
                dict(
                    id=k.key,
                    name=k.name,
                    meaning=k.meaning,
                    conditions=k.applicability,
                    allowed_demo=[state.names[n] for n in demonstrations[k.key] if n in extra],
                )
                for k in group
            ],
        ),
        out.TeachingUses,
    )
    if not complete([r.kc_id for r in result.decisions], [k.key for k in group]):
        state.flag(
            "knowledge_use",
            "请核对预期运用的知识",
            "返回的编号与候选清单不一致，本组关系未采用。请对照教材确认预期运用的知识，需要时编辑任务。",
            ids,
            [task.key],
        )
        return task
    unique([a.id for a in result.actions], "行为")
    actions = {a.id: a for a in result.actions}
    body = {state.names[x] for x in ids if is_teaching_text(state.nodes[x])}
    links: list[TeachingKnowledge] = []
    for r in result.decisions:
        if r.decision == "不关联":
            continue
        subset = [actions[key] for key in r.action_ids if key in actions]
        allowed = ids + [n for n in demonstrations[r.kc_id] if n in extra]
        valid = all(
            a.requirement_ids
            and set(a.requirement_ids) <= {row.id for row in task.capability_requirements}
            and state.valid_citations(a.source_nodes, ids if a.basis == "任务指定" else allowed)
            and any(state.names[n] in body for n in state.cite(a.source_nodes, allowed))
            for a in subset
        )
        if (
            r.decision != "关联"
            or not subset
            or not valid
            or len(subset) != len(set(r.action_ids))
            or len(set(r.action_ids)) != len(r.action_ids)
            or not 0 < len(r.reason.strip()) <= 512
        ):
            state.flag(
                "knowledge_use",
                "知识运用依据待核对",
                r.reason or "未给出可追溯的行为与教材依据。",
                ids,
                [task.key],
                kc=r.kc_id,
            )
            continue
        sources = list(
            dict.fromkeys(
                x
                for a in subset
                for x in state.cite(a.source_nodes, allowed)
                if is_teaching_text(state.nodes[x])
            )
        )
        links.append(
            TeachingKnowledge(knowledge_key=r.kc_id, reason=r.reason, source_nodes=sources)
        )
    return task.model_copy(update={"related_knowledge": links})


def dependencies(state: Extraction, task: ModelTask, encode: candidates.Encode) -> ModelTask:
    group = candidates.prerequisites(task, state.tasks, encode)
    if not group:
        return task
    ids, context = background(state, task, solutions=True)
    payload = dict(
        context,
        task=evidence(state, task),
        candidates=[
            {
                "id": t.key,
                "name": t.name,
                "description": t.description,
                "requirements": [r.text for r in t.capability_requirements],
            }
            for t in group
        ],
    )
    result = state.call("book_prerequisite", payload, out.Dependencies)
    if not complete([r.candidate_id for r in result.checks], [t.key for t in group]):
        state.flag(
            "prerequisite",
            "请核对前置任务",
            "返回的编号与候选清单不一致，本组关系未采用。请对照教材确认前置任务，需要时编辑任务。",
            ids,
            [task.key],
        )
        return task
    unique([s.id for s in result.steps], "步骤")
    steps = {s.id: s for s in result.steps}
    body = {state.names[x] for x in ids if is_teaching_text(state.nodes[x])}
    links: list[TeachingDependency] = []
    for check in result.checks:
        if check.match != "一致":
            continue
        if not set(check.step_ids) <= steps.keys() or len(set(check.step_ids)) != len(
            check.step_ids
        ):
            state.flag(
                "prerequisite", "前置步骤引用无效", check.why, ids, [task.key, check.candidate_id]
            )
            continue
        used = [steps[k] for k in check.step_ids if steps[k].used and not steps[k].taught]
        if not used:
            continue
        if (
            not all(
                state.valid_citations(s.node_ids, ids)
                and any(state.names[n] in body for n in state.cite(s.node_ids, ids))
                for s in used
            )
            or not 0 < len(check.why.strip()) <= 512
        ):
            state.flag(
                "prerequisite", "前置任务缺少依据", check.why, ids, [task.key, check.candidate_id]
            )
            continue
        sources = list(
            dict.fromkeys(
                n for s in used for n in state.cite(s.node_ids, ids) if state.names[n] in body
            )
        )
        links.append(
            TeachingDependency(task_key=check.candidate_id, reason=check.why, source_nodes=sources)
        )
    return task.model_copy(update={"prerequisites": links})


def isolate_cycles(state: Extraction) -> None:
    edges = {t.key: {p.task_key for p in t.prerequisites} for t in state.tasks}

    def reachable(start: str, goal: str) -> bool:
        queue = [start]
        seen: set[str] = set()
        while queue:
            key = queue.pop()
            if key == goal:
                return True
            if key not in seen:
                seen.add(key)
                queue.extend(edges[key] - seen)
        return False

    for i, t in enumerate(state.tasks):
        keep: list[TeachingDependency] = []
        for p in t.prerequisites:
            if reachable(p.task_key, t.key):
                state.flag(
                    "cycle", "前置任务形成循环", p.reason, p.source_nodes, [p.task_key, t.key]
                )
            else:
                keep.append(p)
        state.tasks[i] = t.model_copy(update={"prerequisites": keep})


def overlap(state: Extraction, task: ModelTask) -> ModelTask:
    assessment = task.assessment_requirements
    if not assessment or not assessment.understanding:
        return task
    group = [t for t in state.tasks if t.knowledge_key and candidates.related(task, t)]
    if not group:
        return task
    result = state.call(
        "book_understanding_overlap",
        dict(
            task=assessment.understanding.model_dump(),
            candidates=[
                dict(
                    id=t.key,
                    requirements=[dict(id=r.id, text=r.text) for r in t.capability_requirements],
                )
                for t in group
            ],
        ),
        out.OverlapChecks,
    )
    keys = {t.key: {r.id for r in t.capability_requirements} for t in group}
    required = {r.id for r in assessment.understanding.requirements}
    if sorted(r.candidate_id for r in result.checks) == sorted(keys) and any(
        required
        and not row.uncovered
        and sorted(row.covered) == sorted(required)
        and sorted(p.requirement_id for p in row.proofs) == sorted(required)
        and all(
            not p.contradicted
            and p.basis.strip()
            and p.candidate_requirement_id in keys[row.candidate_id]
            for p in row.proofs
        )
        and row.reason.strip()
        for row in result.checks
    ):
        return task.model_copy(
            update={
                "assessment_requirements": assessment.model_copy(update={"understanding": None})
            }
        )
    return task
