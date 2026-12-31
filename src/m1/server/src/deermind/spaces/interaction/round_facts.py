"""正式检测轮及其结束原因沿事件追加。"""

from datetime import datetime
from typing import Literal
from uuid import UUID

from deermind.abstractions.encoding import canonical_json
from deermind.abstractions.events import (
    EventDraft,
    EventPayload,
    EventRegistration,
    FactModel,
    InlineContent,
    Ref,
    StoredEvent,
)
from deermind.foundation.system.projections.receipts import application
from deermind.spaces.interaction.conversation_facts import (
    ActivityFact,
    RoundRevision,
)
from deermind.spaces.interaction.conversation_facts import record as fact_record
from deermind.spaces.interaction.detection_plans import PROGRESS, PlanProgress
from deermind.spaces.interaction.public import DetectionPlanRef, DetectionRoundView
from pydantic import JsonValue
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncConnection

STARTED = "DetectionRoundStarted"
CLOSED = "DetectionRoundClosed"
ROUND = "interaction.detection_rounds"
REVISION = "interaction.round_revisions"


# 轮次固定题单、题目使用与活动，开闭状态另由有序修订维护。
class Round(FactModel):
    round_id: UUID
    activity_id: UUID
    plan_id: UUID
    plan_revision: int
    item_id: str
    task_use_ref: UUID
    opened_at: datetime


class RoundStarted(EventPayload):
    round_ref: Ref
    activity_ref: Ref
    plan_ref: DetectionPlanRef
    task_use_ref: Ref
    source_input_ref: Ref


class RoundClosed(EventPayload):
    round_ref: Ref
    revision_ref: Ref
    reason: Literal["submitted", "help_requested", "finished", "skipped"]
    submission_ref: Ref | None


def validate(draft: EventDraft, payload: EventPayload) -> None:
    """核对开轮事件、题目使用、轮次修订与题单进度一致。"""
    # 开轮事件须为固定三记录顺序，且所有者与轮次引用一致。
    if (
        not isinstance(payload, RoundStarted)
        or [row.record_type for row in payload.records]
        != [
            ROUND,
            REVISION,
            PROGRESS,
        ]
        or draft.owner_ref != payload.round_ref
    ):
        raise ValueError("A started round must identify its fixed plan and opening record")
    for row in payload.records:
        if not isinstance(row.content, InlineContent):
            raise ValueError("Round data must be decoded")
    identity, revision, progress = [
        row.content.value for row in payload.records if isinstance(row.content, InlineContent)
    ]
    # 轮次、活动、任务使用、题单版本及修订状态、进度引用须与开轮事件吻合。
    if (
        identity["round_id"] != payload.round_ref.id
        or identity["activity_id"] != payload.activity_ref.id
        or identity["task_use_ref"] != payload.task_use_ref.id
        or identity["plan_id"] != str(payload.plan_ref.plan_id)
        or identity["plan_revision"] != payload.plan_ref.revision
        or revision["round_id"] != payload.round_ref.id
        or revision["state"] != "open"
        or progress["current_round_ref"] != payload.round_ref.id
        or progress["status"] != "confirmed"
        or progress["detection_id"] != identity["activity_id"]
    ):
        raise ValueError("Round records conflict with opening event")


START_REGISTRATION = EventRegistration(
    STARTED,
    1,
    "interaction",
    "learning_space",
    RoundStarted,
    validate,
    {(ROUND, 1): Round, (REVISION, 1): RoundRevision, (PROGRESS, 1): PlanProgress},
)


def validate_close(draft: EventDraft, payload: EventPayload) -> None:
    """核对关闭原因及作答引用，并确认剩余题单进度随该轮收束。"""
    # 闭轮事件须为两记录顺序；提交原因才允许带提交引用，其余原因不得带。
    if (
        not isinstance(payload, RoundClosed)
        or draft.owner_ref != payload.revision_ref
        or [row.record_type for row in payload.records] != [REVISION, PROGRESS]
        or (payload.submission_ref is None) != (payload.reason != "submitted")
    ):
        raise ValueError("A closed round requires a reason and updated progress")
    revision, progress = (row.content for row in payload.records)
    if not isinstance(revision, InlineContent) or not isinstance(progress, InlineContent):
        raise ValueError("A round close requires decoded records")
    # 修订身份、版本、关闭状态、原因、提交引用及进度轮次须与闭轮事件一致。
    if (
        revision.value["round_id"] != payload.round_ref.id
        or revision.value["revision"] != payload.revision_ref.revision
        or revision.value["state"] != "closed"
        or revision.value["reason"] != payload.reason
        or revision.value["submission_ref"]
        != (payload.submission_ref.id if payload.submission_ref else None)
        or progress.value["current_round_ref"] is not None
    ):
        raise ValueError("Round close records conflict with the event")


CLOSE_REGISTRATION = EventRegistration(
    CLOSED,
    1,
    "interaction",
    "learning_space",
    RoundClosed,
    validate_close,
    {(REVISION, 1): RoundRevision, (PROGRESS, 1): PlanProgress},
)


async def close_payload(
    db: AsyncConnection,
    opened: DetectionRoundView,
    input_id: UUID,
    reason: Literal["submitted", "help_requested", "finished", "skipped"],
    submission: Ref | None,
    now: datetime,
) -> tuple[RoundClosed, bool]:
    """取得同一题单剩余项，在对应业务事务中保存真实关闭原因。"""
    fixed = opened.plan_ref
    state = (
        await db.execute(
            text(
                "SELECT p.confirmed_by_input,p.system_unmeasured_items, "
                "(SELECT count(*) FROM interaction.detection_rounds r "
                "WHERE (r.plan_id,r.plan_revision)=(p.plan_id,p.plan_revision)) AS used, v.items "
                "FROM interaction.plan_progress p JOIN interaction.plan_revisions v "
                "ON (v.plan_id,v.revision)=(p.plan_id,p.plan_revision) "
                "WHERE p.plan_id=:id AND p.plan_revision=:version FOR UPDATE OF p"
            ),
            {"id": fixed.plan_id, "version": fixed.revision},
        )
    ).one()
    remaining = state.items[state.used + len(state.system_unmeasured_items) :]
    advance = reason in {"submitted", "skipped"}
    continuing = bool(remaining) and advance
    cancelled = (
        [] if advance else [{"item_id": item["item_id"], "reason": reason} for item in remaining]
    )
    progress = PlanProgress(
        plan_id=fixed.plan_id,
        plan_revision=fixed.revision,
        confirmed_by_input=state.confirmed_by_input,
        system_unmeasured_items=state.system_unmeasured_items,
        # 继续为 confirmed；提交完成且无剩余为 finished；其余原因整体 cancelled。
        status="confirmed" if continuing else "finished" if advance else "cancelled",
        cancelled_items=cancelled,
        current_round_ref=None,
    )
    round_ref = opened.round_ref
    assert round_ref.revision is not None
    revision = round_ref.model_copy(update={"revision": round_ref.revision + 1})
    saved = RoundRevision(
        round_id=UUID(round_ref.id),
        revision=round_ref.revision + 1,
        state="closed",
        reason=reason,
        source_input_ref=input_id,
        source_trigger_ref=None,
        submission_ref=UUID(submission.id) if submission else None,
        created_at=now,
    )
    body = RoundClosed(
        round_ref=round_ref,
        revision_ref=revision,
        reason=reason,
        submission_ref=submission,
        records=[
            fact_record(REVISION, f"{round_ref.id}:{saved.revision}", saved),
            fact_record(PROGRESS, f"{fixed.plan_id}:{fixed.revision}", progress),
        ],
    )
    return body, continuing


UNMEASURED = "DetectionItemUnavailable"


class Unmeasured(EventPayload):
    plan_ref: Ref
    item_id: str
    reason: Literal["unavailable", "already_seen"]
    source_input_ref: Ref


def validate_unmeasured(draft: EventDraft, payload: EventPayload) -> None:
    if (
        not isinstance(payload, Unmeasured)
        or draft.owner_ref != payload.plan_ref
        or len(payload.records) != 1
    ):
        raise ValueError("Missing plan for unmeasured item")
    row = payload.records[0]
    if row.record_type != PROGRESS or not isinstance(row.content, InlineContent):
        raise ValueError("Missing unmeasured plan progress")
    progress = PlanProgress.model_validate_json(canonical_json(row.content.value))
    omitted = progress.system_unmeasured_items
    if (
        not omitted
        or omitted[-1] != payload.item_id
        or len(set(omitted)) != len(omitted)
        or progress.status not in {"confirmed", "finished"}
        or progress.current_round_ref
        or str(progress.plan_id) != payload.plan_ref.id
        or progress.plan_revision != payload.plan_ref.revision
    ):
        raise ValueError("Unmeasured item differs from the plan")


UNMEASURED_REGISTRATION = EventRegistration(
    UNMEASURED,
    1,
    "interaction",
    "learning_space",
    Unmeasured,
    validate_unmeasured,
    {(PROGRESS, 1): PlanProgress},
)

CANCELLED_PLAN = "DetectionPlanCancelled"


class PlanCancelled(EventPayload):
    plan_ref: Ref
    activity_ref: Ref
    source_input_ref: Ref


def validate_cancel(draft: EventDraft, payload: EventPayload) -> None:
    """只接受与本次题单和修订相符的取消记录。"""
    if (
        not isinstance(payload, PlanCancelled)
        or payload.plan_ref != draft.owner_ref
        or len(payload.records) != 1
    ):
        raise ValueError("Cancellation requires one plan progress record")
    row = payload.records[0]
    if row.record_type != PROGRESS or not isinstance(row.content, InlineContent):
        raise ValueError("Missing plan progress")
    progress = PlanProgress.model_validate_json(canonical_json(row.content.value))
    if (
        str(progress.plan_id) != payload.plan_ref.id
        or progress.plan_revision != payload.plan_ref.revision
        or progress.status != "cancelled"
        or progress.current_round_ref is not None
    ):
        raise ValueError("Cancelled plan identity or state differs")


CANCEL_REGISTRATION = EventRegistration(
    CANCELLED_PLAN,
    1,
    "interaction",
    "learning_space",
    PlanCancelled,
    validate_cancel,
    {(PROGRESS, 1): PlanProgress},
)


async def cancel_remaining(
    db: AsyncConnection, activity: ActivityFact, source: Ref
) -> PlanCancelled | None:
    """在尚未开题或两题之间明确结束；已经提交的题保留原结果。"""
    row = (
        await db.execute(
            text(
                "SELECT p.plan_id,p.plan_revision,p.confirmed_by_input,v.items, "
                "p.system_unmeasured_items, "
                "ARRAY(SELECT r.item_id FROM interaction.detection_rounds r "
                "WHERE r.plan_id=p.plan_id "
                "AND r.plan_revision=p.plan_revision) AS used FROM interaction.detection_plans h "
                "JOIN interaction.plan_progress p USING(plan_id) JOIN interaction.plan_revisions v "
                "ON (v.plan_id,v.revision)=(p.plan_id,p.plan_revision) WHERE h.scope_id=:scope "
                "AND COALESCE(p.detection_id,h.activity_id)=:activity "
                "AND p.status IN ('prepared','confirmed') "
                "ORDER BY h.created_at DESC,p.plan_revision DESC LIMIT 1 FOR UPDATE OF p"
            ),
            {"scope": activity.scope_id, "activity": activity.activity_id},
        )
    ).one_or_none()
    if row is None:
        return None
    progress = PlanProgress(
        plan_id=row.plan_id,
        plan_revision=row.plan_revision,
        confirmed_by_input=row.confirmed_by_input,
        system_unmeasured_items=row.system_unmeasured_items,
        status="cancelled",
        current_round_ref=None,
        cancelled_items=[
            {"item_id": item["item_id"], "reason": "finished"}
            for item in row.items
            if item["item_id"] not in row.used
            and item["item_id"] not in row.system_unmeasured_items
        ],
    )
    return PlanCancelled(
        plan_ref=Ref(
            owner="interaction",
            type="detection_plan",
            id=str(row.plan_id),
            revision=row.plan_revision,
        ),
        activity_ref=Ref(owner="interaction", type="activity", id=str(activity.activity_id)),
        source_input_ref=source,
        records=[fact_record(PROGRESS, f"{row.plan_id}:{row.plan_revision}", progress)],
    )


async def project(db: AsyncConnection, event: StoredEvent) -> None:
    """把开轮和闭轮事实投影为轮次记录、修订和题单进度。"""
    async with application(db, "interaction.detection_rounds", 1, event.draft.event_id) as needed:
        # 事件已投影过，重复应用直接返回。
        if not needed:
            return
        for record in event.payload.records:
            if not isinstance(record.content, InlineContent):
                raise ValueError("Round projection requires decoded records")
            table = record.record_type
            body = {**record.content.value, "source_event_id": str(event.draft.event_id)}
            if table == PROGRESS:
                # 进度为更新既有行，走专门的进度投影。
                await project_progress(db, body)
            elif table in {ROUND, REVISION}:
                # 轮次与修订为追加事实行。
                await db.execute(
                    text(
                        f"INSERT INTO {table} SELECT * FROM "
                        f"jsonb_populate_record(NULL::{table}, CAST(:body AS jsonb))"
                    ),
                    {"body": canonical_json(body)},
                )
            else:
                # 其余表类型不在本轮投影范围，拒绝落表。
                raise ValueError("Unknown round projection record")


async def project_progress(db: AsyncConnection, body: dict[str, JsonValue]) -> None:
    """更新固定题单的当前进度，使用调用方的事务连接。"""
    await db.execute(
        text(
            "UPDATE interaction.plan_progress p SET status=x.status, "
            "confirmed_by_input=x.confirmed_by_input, "
            "detection_id=COALESCE(p.detection_id,x.detection_id), "
            "current_round_ref=x.current_round_ref, "
            "system_unmeasured_items=x.system_unmeasured_items, "
            "source_event_id=x.source_event_id, cancelled_items=x.cancelled_items "
            "FROM jsonb_populate_record(NULL::interaction.plan_progress, "
            "CAST(:body AS jsonb)) x "
            "WHERE (p.plan_id,p.plan_revision)=(x.plan_id,x.plan_revision)"
        ),
        {"body": canonical_json(body)},
    )


async def overview(db: AsyncConnection, activity: UUID) -> str:
    """按实际出示顺序汇总已保存反馈。跳过、缺少反馈和未提交不得视为答错。"""
    rows = (
        await db.execute(
            text("""
    SELECT rr.reason, r.round_id, f.verdict,
           f.feedback #>> '{blocks,0,payload,spans,0,text}' AS response
    FROM interaction.plan_progress p
    JOIN interaction.plan_revisions v ON (v.plan_id,v.revision)=(p.plan_id,p.plan_revision)
    CROSS JOIN LATERAL jsonb_array_elements(v.items) WITH ORDINALITY AS slot(item,n)
    LEFT JOIN interaction.detection_rounds r
        ON (r.plan_id,r.plan_revision)=(p.plan_id,p.plan_revision)
        AND r.item_id=slot.item->>'item_id'
    LEFT JOIN interaction.round_revisions rr ON rr.round_id=r.round_id AND rr.state='closed'
    LEFT JOIN LATERAL (
        SELECT verdict, feedback FROM interaction.answer_feedback
        WHERE submission_id=rr.submission_ref ORDER BY created_at DESC, feedback_id DESC LIMIT 1
    ) f ON true
    WHERE p.detection_id=:a ORDER BY slot.n
    """),
            {"a": activity},
        )
    ).all()
    lines = ["检测已完成。以下是逐题反馈，能力评价以学习记录为准。"]
    for n, row in enumerate(rows, 1):
        if row.round_id is None:
            detail = "题目无法出示，系统未测。"
        elif row.reason == "skipped" or row.reason is None:
            # 最后一题直接跳过时，关闭事件与汇总同事务写入。
            detail = "已跳过，未评价。"
        else:
            # 这里只展示该次作答的核对结果，不能替代能力达标判定。
            label = {"correct": "正确", "incorrect": "有误", "partial": "部分正确"}.get(
                row.verdict, "待确认"
            )
            detail = (
                f"【{label}】{row.response}" if row.response else "已提交，请在原题卡中查看反馈。"
            )
        lines.append(f"第 {n} 题 · {detail}")
    return "\n\n".join(lines)
