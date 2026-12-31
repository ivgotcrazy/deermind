"""逐问核对独立求解和复核，只为指定原题版组合私有判据。"""

from dataclasses import dataclass
from uuid import UUID

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncConnection

from deermind.abstractions.encoding import canonical_json
from deermind.abstractions.events import FactModel
from deermind.abstractions.question import AnswerValue
from deermind.spaces.domain.item_bank.facts import strict_key
from deermind.spaces.domain.item_bank.public import (
    BankItemContent,
    BankUnit,
    GeneratedOrigin,
    ProofAnswers,
    ProofReview,
    WorkedSolution,
)


class VerifiedAnswers(FactModel):
    solved: ProofAnswers
    reviewed: ProofReview


def _check_objective(content: BankItemContent, approved: BankItemContent | None) -> None:
    """同题面已核版只提供客观答案冲突检查，不能将其判据借给历史版本。"""
    if approved is None or content.card() != approved.card():
        return
    for unit, official in zip(content.units, approved.units, strict=True):
        for key, answer in unit.answer_key.items():
            expected = official.answer_key.get(key)
            if isinstance(answer, list) and isinstance(expected, list):
                if set(answer) == set(expected):
                    continue
            if answer != expected:
                raise ValueError("原题与已核验版本的客观答案冲突。")


def verified_content(
    content: BankItemContent,
    answers: ProofAnswers,
    review: ProofReview,
    approved: BankItemContent | None = None,
) -> BankItemContent:
    keys = [u.key for u in content.units]
    if (
        sorted(u.key for u in answers.units) != sorted(keys)
        or sorted(u.key for u in review.units) != sorted(keys)
        or not all(u.accepted for u in review.units)
    ):
        raise ValueError("原题每问均需独立解答并通过复核。")
    solved = {a.key: a for a in answers.units}
    units: list[BankUnit] = []
    for unit in content.units:
        result = solved[unit.key]
        if sorted(a.key for a in result.answers) != sorted(r.key for r in unit.responses):
            raise ValueError("解答未逐项对应题面。")
        by_key = {a.key: a.value for a in result.answers}
        objective: dict[str, AnswerValue] = {}
        subjective: list[str] = []
        for response in unit.responses:
            value = by_key[response.key]
            if not response.accepts(value):
                raise ValueError("原题答案不符合本项作答方式。")
            if response.kind in {"free", "blank"}:
                subjective.append(str(value))
            else:
                objective[response.key] = sorted(value) if isinstance(value, list) else value
        for key, saved in unit.answer_key.items():
            if objective.get(key) != (sorted(saved) if isinstance(saved, list) else saved):
                raise ValueError("原题客观答案冲突。")
        units.append(
            BankUnit.model_validate(
                {
                    **unit.model_dump(),
                    "answer": "\n".join(subjective) or None,
                    "answer_origin": "system",
                    "answer_key": objective,
                    "answer_basis": result.basis,
                    "solutions": [WorkedSolution(content=result.solution, origin="system")],
                }
            )
        )
    ready = content.model_copy(update={"units": units})
    ready.check_ready()
    _check_objective(ready, approved)
    return ready


def restored(content: BankItemContent, saved: object) -> BankItemContent:
    answers = VerifiedAnswers.model_validate_json(canonical_json(saved))
    return verified_content(content, answers.solved, answers.reviewed)


@dataclass(frozen=True)
class FixedQuestion:
    content: BankItemContent
    ready: BankItemContent | None
    conflict: bool
    approved: BankItemContent | None = None


async def fixed_question(
    db: AsyncConnection, course: UUID, item: UUID, version: int, key: str
) -> FixedQuestion | None:
    """历史草稿仅按个人指定的固定版读。核验或 AI 证明均不可借用其他版。"""
    row = (
        await db.execute(
            text("""
            SELECT v.content,e.selected_version,p.answers,a.content AS approved
            FROM domain.bank_entry e
            JOIN domain.object_version v ON v.object_id=e.item_id AND v.version=:version
            LEFT JOIN domain.object_version a ON a.object_id=e.item_id
                AND a.version=e.selected_version AND a.version<>v.version AND NOT a.is_deleted
            LEFT JOIN domain.item_proof p ON p.item_id=e.item_id AND p.version=v.version
                AND p.strict_key=:key AND p.state='verified'
            WHERE e.course_id=:course AND e.item_id=:item AND NOT v.is_deleted
                AND e.status<>'retired'
        """),
            {"course": course, "item": item, "version": version, "key": key},
        )
    ).one_or_none()
    if not row:
        return None
    content = BankItemContent.model_validate_json(canonical_json(row.content))
    if not key or strict_key(content) != key:
        return None
    approved = (
        BankItemContent.model_validate_json(canonical_json(row.approved)) if row.approved else None
    )
    try:
        _check_objective(content, approved)
    except ValueError:
        return FixedQuestion(content, None, True)
    if row.selected_version == version or (
        version == 1 and isinstance(content.source, GeneratedOrigin)
    ):
        try:
            content.check_ready()
        except ValueError:
            if row.selected_version == version:
                return FixedQuestion(content, None, True)
        else:
            return FixedQuestion(content, content, False)
    if row.answers:
        try:
            ready = restored(content, row.answers)
            _check_objective(ready, approved)
            return FixedQuestion(content, ready, False)
        except ValueError:
            return FixedQuestion(content, None, True)
    return FixedQuestion(content, None, False, approved)
