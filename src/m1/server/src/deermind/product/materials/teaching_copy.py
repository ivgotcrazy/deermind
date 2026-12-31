"""从旧版已发布教学快照构造可编辑草稿，保留历史事实。"""

from uuid import NAMESPACE_URL, uuid4, uuid5

from deermind.abstractions.encoding import canonical_json
from deermind.foundation.system.public.errors import RequestError
from deermind.product.materials.item_matching import completion_requirements, prepare_tasks
from deermind.product.public.material_editions import (
    CapabilityModel,
    ModelKnowledge,
    ModelTask,
    TeachingDependency,
    TeachingModel,
    TeachingTask,
)
from deermind.spaces.domain.public import BankTaskAssignment


def _same_assessment(old: ModelTask, new: ModelTask) -> bool:
    """编号和要求文字共同识别覆盖依据，单纯调整展示顺序不触发失效。"""
    fields = {
        "name",
        "description",
        "expected_output",
        "insufficient_example",
        "task_type",
        "knowledge_key",
        "assessment_requirements",
    }
    return old.model_dump(include=fields) == new.model_dump(include=fields) and {
        r.id: r.text for r in old.capability_requirements
    } == {r.id: r.text for r in new.capability_requirements}


def edited_model(
    previous: TeachingModel | list[TeachingTask] | None, incoming: CapabilityModel
) -> TeachingModel:
    """合并完整草稿提交，保留固定要求身份，清除仍指向旧任务含义的配题。"""
    model = TeachingModel.model_validate(incoming.model_dump())
    before = (
        {t.key: t for t in prepare_tasks(previous.tasks)}
        if isinstance(previous, TeachingModel)
        else {}
    )
    retired: dict[str, list[str]] = {}
    if isinstance(previous, TeachingModel):
        if previous.intents != model.intents:
            raise RequestError(422, "invalid_teaching", "不能通过编辑任务更改教学意图。")
        model = model.model_copy(update={"merged_keys": previous.merged_keys})
        retired = dict(previous.retired_requirements)
        for key, prior in before.items():
            kept = {r.id for t in model.tasks if t.key == key for r in t.capability_requirements}
            removed = {r.id for r in prior.capability_requirements} - kept
            if previous.intents and removed:
                retired[key] = sorted(removed.union(retired.get(key, [])))
    tasks: list[ModelTask] = []
    changed: set[str] = set()
    for task, submitted in zip(model.tasks, incoming.tasks, strict=True):
        old = before.get(task.key)
        if any(r.id in retired.get(task.key, []) for r in task.capability_requirements):
            raise RequestError(
                422, "invalid_teaching", f"《{task.name}》不能复用已删除的能力要求编号。"
            )
        if not model.intents and not task.capability_requirements:
            if (
                old
                and "capability_requirements" in submitted.model_fields_set
                and old.capability_requirements
                and task.completion_conditions == old.completion_conditions
            ):
                # 新编辑器显式清空全部条目，不能在下次读取时用旧文本重新生成。
                task = task.model_copy(update={"completion_conditions": ""})
            elif old and task.completion_conditions == old.completion_conditions:
                task = task.model_copy(
                    update={"capability_requirements": old.capability_requirements}
                )
            else:
                rows = completion_requirements(task.completion_conditions)
                if old:
                    # 旧客户端只提交一段文字。移动未改的条目时复用编号，新含义获得新编号。
                    available = old.capability_requirements.copy()
                    for i, row in enumerate(rows):
                        match = next((r for r in available if r.text == row.text), None)
                        if match:
                            rows[i] = match
                            available.remove(match)
                        else:
                            rows[i] = row.model_copy(update={"id": str(uuid4())})
                task = task.model_copy(update={"capability_requirements": rows})
        if old and not _same_assessment(old, task):
            changed.add(task.key)
        tasks.append(task)
    old_links = previous.item_links if isinstance(previous, TeachingModel) else []
    supplied = model.item_links if "item_links" in incoming.model_fields_set else old_links
    task_keys = {t.key for t in tasks}
    links: list[BankTaskAssignment] = []
    for link in supplied:
        if link in old_links:
            if link.task_key in changed or link.task_key not in task_keys:
                continue
            if not link.requirement_ids and not link.rationale:
                link = link.model_copy(update={"can_assess": False})
        elif link.origin == "automatic":
            raise RequestError(422, "invalid_link_origin", "人工修改的配题须登记为人工核对。")
        links.append(link)
    return model.model_copy(
        update={"tasks": tasks, "item_links": links, "retired_requirements": retired}
    )


def local_key(kind: str, name: str) -> str:
    """按旧版对象类别和名称生成可重复的局部键，重建草稿依赖可据此互引。"""
    return str(uuid5(NAMESPACE_URL, f"deermind:{kind}:{name}"))


def copy_legacy(tasks: list[TeachingTask]) -> TeachingModel:
    """按旧任务的直接知识和先导依赖重建教学图，用稳定局部编号连接新草稿。"""
    knowledge: list[ModelKnowledge] = []
    paired: dict[tuple[str, str, str], ModelTask] = {}
    composites: list[ModelTask] = []
    for task in tasks:
        common = task.model_dump(
            include={
                "chapter_id",
                "source_nodes",
                "description",
                "expected_output",
                "completion_conditions",
            }
        )
        for concept in task.direct_knowledge:
            signature = (concept.name, concept.meaning, concept.applicability)
            if matching := paired.get(signature):
                origins = (
                    matching.source_nodes
                    if task.chapter_id == matching.chapter_id
                    else matching.reuse_nodes
                )
                origins.extend(s for s in task.source_nodes if s not in origins)
                continue
            identity = canonical_json(signature)
            key = local_key("knowledge", identity)
            knowledge.append(
                ModelKnowledge(
                    key=key,
                    name=concept.name,
                    meaning=concept.meaning,
                    applicability=concept.applicability,
                )
            )
            paired[signature] = ModelTask(
                chapter_id=task.chapter_id,
                source_nodes=task.source_nodes,
                description=task.description,
                expected_output=concept.observable_behavior,
                completion_conditions=task.completion_conditions,
                key=local_key("master", identity),
                name="掌握" + concept.name,
                task_type="knowledge_understanding",
                knowledge_key=key,
                insufficient_example=concept.insufficient_example,
            )
        composites.append(
            ModelTask(
                **common,
                key=local_key("task", task.name),
                name=task.name,
                task_type="knowledge_application",
                knowledge_key=None,
                prerequisites=[
                    TeachingDependency(task_key=local_key("task", n), reason="原版任务先导")
                    for n in dict.fromkeys(task.prerequisites)
                ],
            )
        )
    return TeachingModel(knowledge=knowledge, tasks=[*paired.values(), *composites])


def editable_copy(model: TeachingModel | list[TeachingTask] | None) -> TeachingModel | None:
    """复制旧定义时，仅保留明确的任务级先修；题内解法与方法级依赖由管理员另核。"""
    if isinstance(model, list):
        return copy_legacy(model)
    if model is None:
        return None
    return model.model_copy(
        update={"tasks": [task.model_copy(update={"methods": []}) for task in model.tasks]}
    )


def legacy_review(model: TeachingModel | list[TeachingTask] | None) -> list[str]:
    """旧版的解法和依赖继续可从原始版本或事实回看，转成课程草稿时须重新核对。"""
    if isinstance(model, list) or (model and any(task.methods for task in model.tasks)):
        return ["请核对原版任务的必备先修、作品要求和教材正文依据，并在课程题库中核对解法、配题。"]
    return []
