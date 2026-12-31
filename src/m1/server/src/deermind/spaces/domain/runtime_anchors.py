"""从本课程已签署的任务基准中取得完整题卡，旧题版和停用版不得回退。"""

from datetime import datetime
from uuid import UUID

from pydantic import JsonValue
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncConnection

from deermind.abstractions.encoding import canonical_json
from deermind.abstractions.events import Ref
from deermind.abstractions.task_supply import SuppliedTask, TaskSupplyRequested
from deermind.spaces.domain.analysis_facts import AnalysisArtifact
from deermind.spaces.domain.course_supply import anchor_chain, freeze_question, question_snapshot
from deermind.spaces.domain.item_bank.public import BankItemContent
from deermind.spaces.domain.public import TaskRef
from deermind.spaces.domain.question_matching.public import compact, duplicate_keys


def roles(aspect: str | None) -> tuple[str, ...]:
    if aspect == "independent":
        return ("independent",)
    return ("A", "B", "C") if aspect == "transfer" else ()


def transfer_role(
    available: set[str], trigger: UUID, last: str | None, preferred: str | None
) -> str | None:
    """首次用本次随机请求的固定编号选取，重放不重抽。此后按上次实际出示轮换。"""
    cycle = roles("transfer")
    if preferred:
        return preferred if preferred in available and preferred in cycle else None
    if last in cycle:
        start = cycle.index(last) + 1
        return next((r for r in cycle[start:] + cycle[:start] if r in available), None)
    choices = [r for r in cycle if r in available]
    return choices[trigger.int % len(choices)] if choices else None


def normalized(statement: str) -> str:
    return compact(statement)


async def approved_anchors(
    db: AsyncConnection,
    requested: TaskSupplyRequested,
    task: TaskRef,
    trigger: UUID,
    source: Ref,
    when: datetime,
    seen: list[str],
) -> tuple[list[tuple[SuppliedTask, AnalysisArtifact]], dict[str, JsonValue]]:
    """独立和迁移分别取参照。已见卡仍可作参照，不再发给同一学生。"""
    if requested.exposed_instances is None or len(requested.claim_aspects) != 1:
        return [], {}
    selected = roles(requested.claim_aspects[0].path)
    if not selected:
        return [], {}
    rows = await db.execute(
        text("""
        WITH latest AS (
            SELECT DISTINCT ON (r.role) r.* FROM domain.anchor_reference r
            JOIN domain.object_identity i
              ON i.object_id=r.task_id AND i.source_edition_id=r.edition_id
            WHERE r.task_id=:task AND r.task_version=:version
            ORDER BY r.role,r.revision DESC
        )
        SELECT r.role,r.item_id,r.item_version,r.revision,r.proof->>'approval' AS approval,
               v.content
        FROM latest r JOIN domain.bank_entry e ON e.item_id=r.item_id
        JOIN domain.object_version v ON v.object_id=r.item_id AND v.version=r.item_version
        WHERE e.course_id=:course AND e.status='approved' AND NOT v.is_deleted
          AND e.selected_version=r.item_version AND r.proof->>'status'='accepted'
          AND r.proof->>'approval' <> ''
        ORDER BY r.role FOR SHARE OF e
    """),
        {"course": requested.course_id, "task": task.object_id, "version": task.version},
    )
    used = {r.id for r in requested.exposed_instances}
    history = {normalized(s) for s in seen}
    result: list[tuple[SuppliedTask, AnalysisArtifact]] = []
    references: dict[str, JsonValue] = {}
    valid = [
        (row, BankItemContent.model_validate_json(canonical_json(row.content)))
        for row in rows
        if row.role in selected or row.role == "independent"
    ]
    valid = [
        (r, t)
        for r, t in valid
        if t.structured
        and t.text_presentable()
        and all(u.prompt and u.answer_basis for u in t.units)
    ]
    if not any(row.role == "independent" for row, _ in valid):
        return [], {}
    if selected == roles("transfer"):
        role = transfer_role(
            {r.role for r, _ in valid},
            trigger,
            requested.last_transfer_role,
            requested.transfer_role,
        )
        if role is None:
            return [], {}
        selected = (role,)
    for row, item in sorted(valid, key=lambda pair: pair[0].role != "independent"):
        if row.role not in selected and row.role != "independent":
            continue
        prompt = "\n".join(filter(None, [item.statement, *(u.prompt for u in item.units)]))
        answer = "\n".join(" ".join(filter(None, [u.answer, u.answer_basis])) for u in item.units)
        card = item.card()
        references[row.role] = {
            "item_id": str(row.item_id),
            "version": row.item_version,
            "revision": row.revision,
            "stem": card.stem,
            "questions": [q.model_dump(mode="json", exclude={"pictures"}) for q in card.questions],
        }
        if row.role not in selected or str(row.item_id) in used or len(result) >= requested.count:
            continue
        snapshot = question_snapshot(task, item.title, prompt, answer).model_copy(
            update={
                "card": card,
                "answer_key": {u.key: u.answer_key for u in item.units},
                "unit_bases": {u.key: u.answer_basis for u in item.units},
            }
        )
        keys = duplicate_keys(card)
        if keys & history:
            continue
        history.update(keys)
        result.append(
            freeze_question(
                requested,
                trigger,
                source,
                row.item_id,
                row.item_version,
                "whole",
                snapshot,
                prompt,
                answer,
                True,
                when,
                signed_anchor=True,
                review={
                    "reason": "管理员已确认本任务完整基准题。",
                    "anchor_chain": anchor_chain(references),
                    "anchor_role": row.role,
                    "transfer_role": row.role if row.role in roles("transfer") else None,
                    "reference_revision": row.revision,
                    "approval": row.approval,
                },
                solution="\n".join(s.content for u in item.units for s in u.solutions),
            )
        )
    if "independent" not in references or not set(selected).intersection(references):
        return [], {}
    return result, references


async def active_roles(
    db: AsyncConnection, course: UUID, tasks: list[UUID]
) -> set[tuple[UUID, int, str]]:
    rows = await db.execute(
        text("""
        WITH latest AS (
            SELECT DISTINCT ON (r.task_id,r.task_version,r.role) r.*
            FROM domain.anchor_reference r JOIN domain.object_identity i
              ON i.object_id=r.task_id AND i.source_edition_id=r.edition_id
            WHERE r.task_id=ANY(CAST(:tasks AS uuid[]))
            ORDER BY r.task_id,r.task_version,r.role,r.revision DESC
        )
        SELECT r.task_id,r.task_version,r.role FROM latest r
        JOIN domain.bank_entry e ON e.item_id=r.item_id AND e.selected_version=r.item_version
        JOIN domain.object_version v ON v.object_id=r.item_id AND v.version=r.item_version
        WHERE e.course_id=:course AND e.status='approved' AND NOT v.is_deleted
          AND r.proof->>'status'='accepted' AND r.proof->>'approval'<>''
    """),
        {"course": course, "tasks": tasks},
    )
    return {(r.task_id, r.task_version, r.role) for r in rows}
