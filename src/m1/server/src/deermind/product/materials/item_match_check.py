"""针对已提出的正向关系复核作答对象和要求对象，能删除原有编号，不能新增关联。"""

from collections.abc import Sequence
from typing import Literal

from deermind.abstractions.encoding import canonical_json
from deermind.abstractions.events import FactModel
from deermind.product.materials.item_quotes import quote_error, source_quote
from deermind.product.public.material_editions import ModelTask
from deermind.spaces.domain.item_bank.public import BankItemContent, BankItemView
from deermind.spaces.domain.public import BankTaskAssignment, NonBlank
from pydantic import field_validator

# 两侧都按被考查的表现选类别。比率与绝对量、关系与数值在程序上不能互证。
type TargetKind = Literal[
    "absolute_quantity",
    "ratio_or_percentage",
    "numerical_quotient",
    "count",
    "comparison",
    "expression",
    "representation",
    "explanation",
    "derivation",
    "condition",
    "other",
]


class TargetCheck(FactModel):
    unit_key: NonBlank
    task_key: NonBlank
    requirement_id: NonBlank
    question_quote: NonBlank
    actual_output: NonBlank
    actual_kind: TargetKind
    task_quote: NonBlank
    required_output: NonBlank
    required_kind: TargetKind
    elicitation: Literal["required", "given", "optional", "absent"]
    alignment: Literal["same", "different_object", "different_action", "outside_scope"]
    extent: Literal["whole_requirement", "partial", "needs_other_units", "condition_absent"]
    reason: NonBlank
    provided: NonBlank
    minimum_response: NonBlank
    production: Literal["produce", "complete", "explain", "read", "uncertain"]

    @field_validator("question_quote", "task_quote", mode="before")
    @classmethod
    def absent_quote(cls, value: object) -> object:
        # 旧用途合同以非空文字表达缺失；保留的正例仍须在业务校验中找到真实题面。
        return "无引文" if isinstance(value, str) and not value.strip() else value


class TargetCheckBatch(FactModel):
    checks: list[TargetCheck]


def target_check_prompt(
    content: BankItemContent, tasks: Sequence[ModelTask], proposals: Sequence[BankTaskAssignment]
) -> str:
    """只送正向关系，不给既有解释、题解或答案，防止审核者照抄旧结论。"""
    units = {u.key: u for u in content.units}
    selected = {a.task_key for a in proposals}
    return canonical_json(
        {
            "statement": content.statement,
            "units": {link.unit_key: units[link.unit_key].prompt for link in proposals},
            "tasks": {
                t.key: {
                    "name": t.name,
                    "goal": t.description,
                    "expected_output": t.expected_output,
                    "conditions": t.completion_conditions,
                    "requirements": {r.id: r.text for r in t.capability_requirements},
                }
                for t in tasks
                if t.key in selected
            },
            "proposals": [
                {
                    "unit_key": a.unit_key,
                    "task_key": a.task_key,
                    "requirement_ids": a.requirement_ids,
                }
                for a in proposals
            ],
        }
    )


def checked_assignments(
    item: BankItemView,
    tasks: Sequence[ModelTask],
    proposals: Sequence[BankTaskAssignment],
    result: TargetCheckBatch,
) -> list[BankTaskAssignment]:
    """逐项核对完整回执和两处引文；产物类型或对象不符即否决，重复、漏判、越界均拒收。"""
    expected = {(a.unit_key, a.task_key, key) for a in proposals for key in a.requirement_ids}
    if any(a.item_id != item.item_id or a.item_version != item.version for a in proposals):
        raise ValueError("复核对象必须来自同一道题的固定版本。")
    decisions = {(c.unit_key, c.task_key, c.requirement_id): c for c in result.checks}
    if len(decisions) != len(result.checks) or decisions.keys() != expected:
        raise ValueError("作答对象复核须对每个送审编号作出且仅作出一次判断。")
    units = {u.key: u for u in item.content.units}
    indexed = {t.key: t for t in tasks}
    retained: list[BankTaskAssignment] = []
    for link in proposals:
        unit, task = units[link.unit_key], indexed[link.task_key]
        ids: list[str] = []
        reasons: list[str] = []
        for key in link.requirement_ids:
            check = decisions[(unit.key, task.key, key)]
            # 计数可以是总体数量；对象、动作仍须一致。比率不能直接判为总量。
            same_kind = check.actual_kind == check.required_kind or {
                check.actual_kind,
                check.required_kind,
            } == {"absolute_quantity", "count"}
            if (
                check.elicitation == "required"
                and check.alignment == "same"
                and check.extent == "whole_requirement"
                and check.production in {"produce", "complete", "explain"}
                and same_kind
            ):
                official = next(r.text for r in task.capability_requirements if r.id == key)
                student = source_quote(check.question_quote, unit.prompt, item.content.statement)
                if student is None:
                    raise quote_error(
                        unit.key, task.key, key, official, unit.prompt, item.content.statement
                    )
                ids.append(key)
                # 只展示能在题面定位的原句，复核员的演算和示例答案不能充当依据。
                reason = "题面原文「" + " ".join(student.split()) + "」"
            elif check.production == "uncertain":
                reason = "题面信息不足，需人工核对。"
            elif check.elicitation == "given" or check.production == "read":
                reason = "教材已给出，未要求学生独立完成。"
            elif check.elicitation in {"optional", "absent"}:
                reason = "本问未要求学生交出这项成果。"
            elif check.extent == "needs_other_units":
                reason = "需要合并其他小问才能满足。"
            elif check.extent != "whole_requirement":
                reason = "本问未覆盖这项要求的全部条件。"
            else:
                reason = "所问对象或作答方式与要求不一致。"
            reasons.append(f"[{key}] {reason}")
        if ids:
            missing = [r.id for r in task.capability_requirements if r.id not in ids]
            retained.append(
                link.model_copy(
                    update={
                        "requirement_ids": ids,
                        "rationale": "\n".join(reasons),
                        "can_assess": bool(
                            link.can_assess
                            and not missing
                            and unit.answer_basis
                            and item.status == "approved"
                            and item.selected_version == item.version
                            and item.content.text_presentable()
                        ),
                    }
                )
            )
    return retained
