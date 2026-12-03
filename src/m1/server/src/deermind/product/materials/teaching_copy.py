"""从旧版已发布教学快照构造可编辑草稿，保留历史事实。"""

from uuid import NAMESPACE_URL, uuid5

from deermind.abstractions.encoding import canonical_json
from deermind.product.public.material_editions import (
    ModelKnowledge,
    ModelTask,
    TeachingDependency,
    TeachingModel,
    TeachingTask,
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
                task_type="knowledge",
                knowledge_key=key,
                insufficient_example=concept.insufficient_example,
            )
        composites.append(
            ModelTask(
                **common,
                key=local_key("task", task.name),
                name=task.name,
                task_type="composite",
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
