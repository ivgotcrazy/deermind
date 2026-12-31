"""课程题库按作答单元与本版任务逐批比较，校验题面引文并计算评价资格。"""

import re
from collections.abc import Sequence

from deermind.abstractions.encoding import canonical_json
from deermind.abstractions.events import FactModel
from deermind.product.materials.item_quotes import quote_error, source_quote
from deermind.product.public.material_editions import CapabilityRequirement, ModelTask
from deermind.spaces.domain.item_bank.public import BankItemContent, BankItemView
from deermind.spaces.domain.public import BankTaskAssignment, NonBlank
from pydantic import Field

# 标点仅在括号、引号之外分段。小数点和算式中的数字不表示列表编号。
_BOUNDARY = re.compile(
    r"[；;\n]+|[①-⑳]|(?:^|(?<=[；;\n。：:\s]))"
    r"(?:[一二三四五六七八九十]+、|[0-9]+[、．)]|[0-9]+\.(?!\d)|[（(]\d+[)）])"
    r"|[（）()【】“”「」]"
)
_PAIRS = {"（": "）", "(": ")", "【": "】", "“": "”", "「": "」"}
_ALTERNATIVES = re.compile(
    r"(?:下列|以下|如下).{0,16}(?:任选|任一|之一)|(?:任选|任择).{0,8}[：:]"
    r"|[二三四五多2-9]选一|(?:任选|选择)(?:一项|一种)(?:即可|均可)?[。！]?$"
)
_ALTERNATIVE_START = re.compile(r"^(?:或|亦可)")
_ALTERNATIVE_END = re.compile(r"(?:或(?:者|是)?|亦可)$")


def completion_requirements(conditions: str) -> list[CapabilityRequirement]:
    """给旧版明列的完成条件编号；一项内的且、或、适用条件及未枚举的自然语言原样保留。"""
    value = conditions.strip()
    if not value:
        return []
    start = 0
    parts: list[str] = []
    closing: list[str] = []
    # 跨列表的「任选其一」共用一个编号，避免把每个选项升级成必交。
    if not _ALTERNATIVES.search(value):
        for marker in _BOUNDARY.finditer(value):
            token = marker.group()
            if token in _PAIRS:
                closing.append(_PAIRS[token])
            elif closing and token == closing[-1]:
                closing.pop()
            elif not closing and token not in _PAIRS.values():
                part = value[start : marker.start()].strip()
                if part:
                    parts.append(part)
                start = marker.end()
    last = value[start:].strip()
    if last:
        parts.append(last)
    # 列表冒号前的通用说明已在原始完成条件中随任务送审，不额外列为必交作品。
    if len(parts) > 1 and parts[0].endswith(("：", ":")):
        parts.pop(0)
    requirements: list[str] = []
    for part in parts:
        if requirements and (
            _ALTERNATIVE_START.search(part) or _ALTERNATIVE_END.search(requirements[-1])
        ):
            requirements[-1] += "；" + part
        else:
            requirements.append(part)
    return [
        CapabilityRequirement(id=f"R{i}", text=part)
        for i, part in enumerate(requirements or [value], 1)
    ]


def prepare_tasks(tasks: Sequence[ModelTask]) -> list[ModelTask]:
    """历史草稿只派生缺失的要求；已固定的编号供后续重配题复用。"""
    return [
        task
        if task.intent_refs or task.capability_requirements
        else task.model_copy(
            update={"capability_requirements": completion_requirements(task.completion_conditions)}
        )
        for task in tasks
    ]


def task_batches(tasks: Sequence[ModelTask]) -> list[list[ModelTask]]:
    """覆盖整版任务；一批比较的任务数有界，按课程原序，任何章节均不会被预筛掉。"""
    if len({task.key for task in tasks}) != len(tasks):
        raise ValueError("配题需要同版任务键唯一。")
    if any(
        len({r.id for r in t.capability_requirements}) != len(t.capability_requirements)
        for t in tasks
    ):
        raise ValueError("配题需要同一任务的完成要求编号唯一。")
    return [list(tasks[i : i + 8]) for i in range(0, len(tasks), 8)]


class RequirementEvidence(FactModel):
    requirement_id: NonBlank
    quote: NonBlank
    reason: NonBlank


class UnitTaskMatch(FactModel):
    unit_key: NonBlank
    task_key: NonBlank
    covered_requirements: list[RequirementEvidence] = Field(min_length=1)
    judgeable: bool
    judgment_reason: NonBlank


class UnmatchedTasks(FactModel):
    unit_key: NonBlank
    task_keys: list[NonBlank]


class ItemMatchBatch(FactModel):
    matches: list[UnitTaskMatch]
    unmatched: list[UnmatchedTasks]


def match_prompt(
    content: BankItemContent, tasks: Sequence[ModelTask], *, review: bool = False
) -> str:
    """只发送该题与本批任务；私有答案依据单列供判断可判定性，教材解法不参与匹配。"""
    return canonical_json(
        {
            "mode": "counterfactual_review" if review else "find_direct_coverage",
            "statement": content.statement,
            "units": [{"key": unit.key, "prompt": unit.prompt} for unit in content.units],
            "answer_bases": {unit.key: unit.answer_basis for unit in content.units},
            "missing_materials": content.missing_materials,
            "tasks": [
                {
                    "key": task.key,
                    "name": task.name,
                    "goal": task.description,
                    "expected_output": task.expected_output,
                    "completion_conditions": task.completion_conditions,
                    "requirements": [r.model_dump() for r in task.published_requirements()],
                    "insufficient_example": task.insufficient_example,
                }
                for task in (reversed(tasks) if review else tasks)
            ],
        }
    )


def assignments(
    item: BankItemView, tasks: Sequence[ModelTask], result: ItemMatchBatch
) -> list[BankTaskAssignment]:
    """只接受当前批次和本单元能回指的匹配；无效候选整批报错，避免残缺结果覆盖旧关联。"""
    indexed = {task.key: task for task in tasks}
    units = {unit.key: unit for unit in item.content.units}
    seen: set[tuple[str, str]] = set()
    unmatched_units: set[str] = set()
    for row in result.unmatched:
        if row.unit_key not in units or row.unit_key in unmatched_units:
            raise ValueError("未对应任务清单使用了重复或未知作答单元。")
        unmatched_units.add(row.unit_key)
        if len(row.task_keys) != len(set(row.task_keys)) or set(row.task_keys) - indexed.keys():
            raise ValueError("未对应任务清单使用了重复或未知任务。")
        seen.update((key, row.unit_key) for key in row.task_keys)
    links: list[BankTaskAssignment] = []
    for match in result.matches:
        pair = (match.task_key, match.unit_key)
        task, unit = indexed.get(match.task_key), units.get(match.unit_key)
        if task is None or unit is None or pair in seen:
            raise ValueError("候选指向本批不存在的任务、作答单元，或重复了同一对应。")
        seen.add(pair)
        requirements = {r.id: r.text for r in task.capability_requirements}
        covered: dict[str, RequirementEvidence] = {}
        for evidence in match.covered_requirements:
            if evidence.requirement_id in covered:
                raise ValueError("同一要求重复给出了匹配。")
            if evidence.requirement_id not in requirements:
                raise ValueError("候选指向该任务未定义的要求。")
            student = source_quote(evidence.quote, unit.prompt, item.content.statement)
            if student is None:
                raise quote_error(
                    unit.key,
                    task.key,
                    evidence.requirement_id,
                    requirements[evidence.requirement_id],
                    unit.prompt,
                    item.content.statement,
                )
            covered[evidence.requirement_id] = evidence.model_copy(update={"quote": student})
        declared = [r.id for r in task.capability_requirements]
        ids = [key for key in declared if key in covered]
        rationale = [f"{key}「{covered[key].quote}」{covered[key].reason}" for key in ids]
        rationale.append(match.judgment_reason)
        missing = [key for key in declared if key not in covered]
        if missing:
            rationale.append("未覆盖 " + "、".join(missing) + "。")
        if not unit.answer_basis:
            rationale.append("本单元缺少答案判定依据。")
        if item.content.missing_materials:
            rationale.append("待补材料：" + "、".join(item.content.missing_materials))
        elif not item.content.text_presentable():
            rationale.append("当前学生题卡不能呈现本问的教材题图。")
        approved = item.status == "approved" and item.selected_version == item.version
        if unit.answer_basis and not approved:
            rationale.append("当前题目版本尚未获准用于评价。")
        links.append(
            BankTaskAssignment(
                task_key=task.key,
                item_id=item.item_id,
                item_version=item.version,
                unit_key=unit.key,
                requirement_ids=ids,
                rationale="\n".join(rationale),
                origin="automatic",
                can_assess=bool(
                    not missing
                    and match.judgeable
                    and unit.answer_basis
                    and item.content.text_presentable()
                    and approved
                ),
            )
        )
    if unmatched_units != units.keys() or len(seen) != len(units) * len(indexed):
        # 原样重试无法告诉模型漏掉了哪一问。修复时仍要求整批重新提交并按矩阵验收。
        gaps: list[str] = []
        for key in units:
            missing_tasks = [task for task in indexed if (task, key) not in seen]
            if missing_tasks or key not in unmatched_units:
                gaps.append(f"小问 {key} 缺任务 {missing_tasks}。")
        raise ValueError(
            "本批未逐一核对所有作答单元与候选任务。每问必须有一条 unmatched，"
            "即使 task_keys 为空。补齐遗漏的组合，返回整批完整结果。" + "".join(gaps)
        )
    return links


def verified_assignments(
    item: BankItemView,
    tasks: Sequence[ModelTask],
    first: ItemMatchBatch,
    review: ItemMatchBatch | None,
) -> list[BankTaskAssignment]:
    """两次独立判断均须覆盖整批；逐单元、任务、要求取交集，任何一轮不能单方授予评价资格。"""
    proposed = assignments(item, tasks, first)
    if review is None:
        if proposed:
            raise ValueError("正向配题必须经过独立复核。")
        return []
    assignments(item, tasks, review)
    reviewed = {(m.unit_key, m.task_key): m for m in review.matches}
    agreed: dict[tuple[str, str], UnitTaskMatch] = {}
    for match in first.matches:
        pair = (match.unit_key, match.task_key)
        other = reviewed.get(pair)
        if other is None:
            continue
        original = {r.requirement_id for r in match.covered_requirements}
        shared = [r for r in other.covered_requirements if r.requirement_id in original]
        if shared:
            agreed[pair] = other.model_copy(
                update={
                    "covered_requirements": shared,
                    "judgeable": match.judgeable and other.judgeable,
                    "judgment_reason": other.judgment_reason
                    if match.judgeable
                    else match.judgment_reason,
                }
            )
    consensus = ItemMatchBatch(
        matches=list(agreed.values()),
        unmatched=[
            UnmatchedTasks(
                unit_key=u.key, task_keys=[t.key for t in tasks if (u.key, t.key) not in agreed]
            )
            for u in item.content.units
        ],
    )
    return assignments(item, tasks, consensus)
