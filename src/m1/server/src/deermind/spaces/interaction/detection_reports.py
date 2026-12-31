"""从完成事件和题单固定身份批读检测讲评。只在学生已通过空间授权后调用。"""

from uuid import UUID

from deermind.abstractions.events import Ref
from deermind.spaces.interaction.public import DetectionResult, MessageView, UnitResult
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncConnection

_RESULTS = text("""
SELECT m.message_id, slot.n, u.task_use_id, u.instance_ref,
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
