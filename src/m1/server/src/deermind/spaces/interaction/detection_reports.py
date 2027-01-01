"""从完成事件和题单固定身份批读检测讲评。只在学生已通过空间授权后调用。"""

from typing import Any, NamedTuple
from uuid import UUID

from deermind.abstractions.events import Ref
from deermind.foundation.system.public.errors import RequestError
from deermind.spaces.interaction.public import DetectionResult, MessageView, UnitResult
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncConnection

_RESULTS = text("""
SELECT m.message_id, slot.n, u.task_use_id, u.instance_ref,slot.item->'requirement' AS requirement,
       submitted.source_event_id AS trigger, u.adoption_ref,
       rr.reason, rr.submission_ref, f.verdict, c.outcome, f.feedback#>>'{grading,state}'
           AS grade_state, f.feedback#>>'{grading,judgement}' AS judgement,
       f.feedback->'unit_results' AS results,
       f.feedback #>> '{blocks,0,payload,spans,0,text}' AS response
FROM interaction.messages m
JOIN interaction.message_assignments s USING(message_id)
JOIN interaction.activity_heads h USING(activity_id)
JOIN interaction.activity_revisions a USING(activity_id,revision)
JOIN interaction.plan_progress p ON p.detection_id=a.activity_id
JOIN interaction.plan_revisions v ON (v.plan_id,v.revision)=(p.plan_id,p.plan_revision)
CROSS JOIN LATERAL jsonb_array_elements(v.items) WITH ORDINALITY AS slot(item,n)
LEFT JOIN interaction.detection_rounds r ON (r.plan_id,r.plan_revision)=(p.plan_id,p.plan_revision)
    AND r.item_id=slot.item->>'item_id' AND r.activity_id=p.detection_id
LEFT JOIN interaction.task_uses u ON u.task_use_id=r.task_use_ref AND u.scope_id=m.scope_id
LEFT JOIN interaction.round_revisions rr ON rr.round_id=r.round_id AND rr.state='closed'
LEFT JOIN interaction.submissions submitted ON submitted.submission_id=rr.submission_ref
    AND submitted.scope_id=m.scope_id AND submitted.task_use_ref=u.task_use_id
LEFT JOIN evaluation.answer_completion c ON c.submission_id=rr.submission_ref
    AND c.scope_id=m.scope_id
LEFT JOIN LATERAL (
    SELECT verdict,feedback FROM interaction.answer_feedback WHERE submission_id=rr.submission_ref
    ORDER BY created_at DESC,feedback_id DESC LIMIT 1
) f ON true
WHERE m.scope_id=:scope AND m.message_id=ANY(CAST(:ids AS uuid[]))
    AND a.run_state='completed' AND a.source_input_ref=m.source_input_ref
    AND ((a.reason='detection_completed' AND m.role='assistant')
      OR (a.reason IN ('skip_question','continue_detection','start_detection') AND m.role='system'))
ORDER BY m.message_id,slot.n
""")


class Completed(NamedTuple):
    message: UUID
    activity: UUID
    parent: UUID | None


async def completed(
    db: AsyncConnection, scope: UUID, adoption: UUID, selected: UUID | None = None
) -> list[Completed]:
    """只按整场完成消息排序。回看时以选中消息为上界，发布迟到不影响顺序。"""
    rows = await db.execute(
        text("""
        SELECT m.message_id, a.activity_id, a.parent_id
        FROM interaction.activities a JOIN interaction.activity_heads h USING(activity_id)
        JOIN interaction.activity_revisions v USING(activity_id,revision)
        JOIN interaction.message_assignments ma USING(activity_id)
        JOIN interaction.messages m ON m.message_id=ma.message_id AND m.scope_id=a.scope_id
        JOIN interaction.plan_progress p ON p.detection_id=a.activity_id
        JOIN interaction.plan_revisions r ON (r.plan_id,r.revision)=(p.plan_id,p.plan_revision)
        WHERE a.scope_id=:scope AND a.adoption_ref=:adoption AND r.adoption_ref=:adoption
          AND a.type='detection' AND v.run_state='completed'
          AND v.source_input_ref=m.source_input_ref
          AND ((v.reason='detection_completed' AND m.role='assistant')
           OR (v.reason IN ('skip_question','continue_detection','start_detection')
             AND m.role='system'))
          AND (CAST(:selected AS uuid) IS NULL OR m.message_seq <=
            (SELECT message_seq FROM interaction.messages
             WHERE scope_id=:scope AND message_id=:selected))
        ORDER BY m.message_seq DESC LIMIT 2
    """),
        dict(scope=scope, adoption=adoption, selected=selected),
    )
    found = [Completed(*row) for row in rows]
    if selected and (not found or found[0].message != selected):
        return []
    return found


def is_report(ref: Ref) -> bool:
    return ref.owner == "interaction" and ref.type == "detection_report"


async def check_reference(db: AsyncConnection, scope: UUID, adoption: UUID, ref: Ref) -> None:
    try:
        message = UUID(ref.id)
    except ValueError:
        raise RequestError(400, "invalid_reference", "检测引用无效。") from None
    if ref != Ref(owner="interaction", type="detection_report", id=str(message)) or not (
        await completed(db, scope, adoption, message)
    ):
        raise RequestError(404, "not_found", "找不到本学习空间的已完成检测。")


async def discussed(db: AsyncConnection, scope: UUID, activity: UUID) -> UUID | None:
    """沿用本活动最近一次学生明确引用的场次。工具读取和教师回复不改变参照。"""
    value = await db.scalar(
        text("""
        SELECT i.input#>>'{reference,source,id}'
        FROM interaction.messages m JOIN interaction.message_assignments a USING(message_id)
        JOIN interaction.inputs i ON i.scope_id=m.scope_id AND i.input_id=m.source_input_ref
        WHERE m.scope_id=:scope AND a.activity_id=:activity AND m.role='student'
          AND i.input#>>'{reference,source,owner}'='interaction'
          AND i.input#>>'{reference,source,type}'='detection_report'
        ORDER BY m.message_seq DESC LIMIT 1
    """),
        dict(scope=scope, activity=activity),
    )
    return UUID(value) if value else None


def references(
    rows: list[Completed], current: UUID | None, explicit: bool
) -> list[tuple[str, Ref]]:
    """新对话仅有上次。当前讨论的完成记录决定上次的参照，工具调用不移动参照。"""
    if not rows:
        return []
    anchored = explicit or current is not None and current in (rows[0].activity, rows[0].parent)
    labels = ["这次检测", "上次检测"] if anchored else ["上次检测"]
    return [
        (label, Ref(owner="interaction", type="detection_report", id=str(row.message)))
        for label, row in zip(labels, rows, strict=False)
    ]


async def questions(db: AsyncConnection, scope: UUID, adoption: UUID, message: UUID) -> list[Any]:
    """工具补读时再确认该完成消息、采用版本和实际出题范围。"""
    if not await completed(db, scope, adoption, message):
        return []
    rows = (await db.execute(_RESULTS, {"scope": scope, "ids": [message]})).all()
    if any(row.task_use_id and row.adoption_ref != adoption for row in rows):
        return []
    return list(rows)


async def attach(db: AsyncConnection, scope: UUID, items: list[MessageView]) -> None:
    targets = {
        m.message_id: m
        for m in items
        if m.role != "student"
        and m.activity_ref
        and any(p.type in ("activity_notice", "text") for p in m.parts)
    }
    if not targets:
        return
    rows = (await db.execute(_RESULTS, {"scope": scope, "ids": list(targets)})).all()
    if not rows:
        return
    # 错题模块的出示保护依赖会话查询，直到有讲评才读个人来源。
    from deermind.spaces.interaction import notebook

    receipts = (
        notebook.detection_receipts(scope, await notebook.sources(db, scope))
        if any(row.submission_ref for row in rows)
        else {}
    )
    for row in rows:
        invalid = row.outcome == "invalid"
        pending = row.grade_state == "ready" and not row.outcome
        results: list[object] = [] if invalid or pending else row.results or []
        units = [UnitResult.model_validate(value) for value in results]
        receipt = receipts.get(row.submission_ref)
        wrong = any(unit.status == "incorrect" and unit.incorrect_keys for unit in units)
        outcome = (
            "unmeasured"
            if row.task_use_id is None
            else "skipped"
            if row.reason == "skipped"
            else "failed"
            if row.grade_state == "failed"
            else "invalid"
            if invalid
            else "pending"
            if pending
            else "insufficient"
            if row.judgement == "unknown"
            else row.verdict or "pending"
        )
        targets[row.message_id].detection_results.append(
            DetectionResult(
                ordinal=row.n,
                task_use_id=row.task_use_id,
                instance_ref=Ref.model_validate(row.instance_ref) if row.instance_ref else None,
                submission_id=row.submission_ref,
                status=outcome,
                feedback="题目有误，本次不计入评价。"
                if invalid
                else "正在完成评价。"
                if pending
                else row.response or "",
                unit_results=units,
                collection=receipt[0] if receipt else "unconfirmed" if wrong else "not_applicable",
                entry_id=receipt[1] if receipt else None,
            )
        )
