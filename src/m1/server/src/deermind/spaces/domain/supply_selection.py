"""Domain 对已保存的题目执行固定任务、方法和接触条件筛选。"""

from collections.abc import Iterable
from dataclasses import dataclass

from deermind.abstractions.encoding import canonical_json
from deermind.abstractions.task_supply import TaskSupplyRequested, UnfilledSupply
from deermind.spaces.domain.public import InstanceView, ReferenceSolution


@dataclass(frozen=True)
class EligibleInstance:
    """将通过筛选的题目版本和该次供题允许使用的题内参考一起返回。"""

    instance: InstanceView
    references: tuple[ReferenceSolution, ...]


def select_instances(
    requested: TaskSupplyRequested, instances: Iterable[InstanceView]
) -> tuple[list[EligibleInstance], UnfilledSupply | None]:
    """只交付条件已能判定的题。自然语言范围尚未核实时保留缺口。"""
    if not requested.task_ref:
        raise ValueError("按解法选题需要任务")
    if requested.exposed_instances is None:
        # 既往接触不可考，无法筛题，记不可重试缺口。
        return [], UnfilledSupply(
            count=requested.count,
            condition=requested.assessment_constraints,
            reason="exposure_unknown",
            retryable=False,
        )
    if requested.assessment_constraints and requested.assessment_constraints.strip():
        # 条件含自然语言描述，需语义核对，本轮不交付。
        return [], UnfilledSupply(
            count=requested.count,
            condition=requested.assessment_constraints,
            reason="requires_semantic_check",
            retryable=True,
        )
    exposed = {value.id for value in requested.exposed_instances}
    allowed = set((reference.id, reference.version) for reference in requested.allowed_method_refs)
    seen: set[str] = set()
    chosen: list[EligibleInstance] = []
    for instance in instances:
        reference, body = instance.instance_ref, instance.content
        if (
            instance.is_deleted
            or str(reference.object_id) in exposed
            or str(body.task_ref.object_id) != requested.task_ref.id
            or body.task_ref.version != requested.task_ref.version
        ):
            # 已删除、已接触或任务/版本不符，跳过。
            continue
        matches = tuple(
            item
            for item in body.reference_solutions
            if (str(item.solution_ref.object_id), item.solution_ref.version) in allowed
        )
        if not matches or (requested.purpose == "assessment" and body.answer_basis is None):
            # 无授权解法，或检测用途缺答案依据，跳过。
            continue
        statement = canonical_json(body.statement.model_dump(mode="json"))
        if statement in seen:
            # 题面重复，去重。
            continue
        seen.add(statement)
        chosen.append(EligibleInstance(instance, matches))
        if len(chosen) == requested.count:
            # 凑满数量即返回，无缺口。
            return chosen, None
    return chosen, UnfilledSupply(
        count=requested.count - len(chosen),
        condition=requested.assessment_constraints,
        reason="no_eligible_instance",
        retryable=True,
    )
