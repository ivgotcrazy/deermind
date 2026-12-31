"""正式呈现、作答和判题各自保存原始事实。"""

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
from deermind.abstractions.task_supply import SuppliedTask
from deermind.foundation.system.projections.receipts import application
from deermind.spaces.domain.public import QuestionContent, TaskRef
from deermind.spaces.evaluation.public import ClaimRef
from deermind.spaces.interaction.public import AssessmentTarget
from pydantic import JsonValue
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncConnection

PRESENTED = "TaskUseCreated"
SUBMITTED = "AnswerSubmitted"
FEEDBACK = "AnswerFeedbackPrepared"
TASK_USE = "interaction.task_uses"
SUBMISSION = "interaction.submissions"
ANSWER_FEEDBACK = "interaction.answer_feedback"


# 同一题目版本的每次实际使用有独立身份，作答按该次使用定位题面。
class TaskUseFact(FactModel):
    task_use_id: UUID
    scope_id: UUID
    activity_id: UUID
    round_id: UUID | None
    plan_item_ref: Ref | None
    instance_ref: Ref | None
    statement: dict[str, JsonValue]
    adoption_ref: UUID
    purpose: Literal["example", "practice", "detection", "student_question"]
    method_conditions: dict[str, JsonValue]
    prepared_at: datetime
    provided_message_ref: UUID


async def last_transfer(db: AsyncConnection, scope: UUID, task: TaskRef) -> str | None:
    """只看已出示并实际指定为迁移评价的题目，准备、讲例和仅反馈练习不推进。"""
    return await db.scalar(
        text("""
    SELECT method_conditions->>'transfer_role' FROM interaction.task_uses
    WHERE scope_id=:scope AND method_conditions->'task_ref'=CAST(:task AS jsonb)
      AND method_conditions->>'transfer_role' IN ('A','B','C')
    ORDER BY prepared_at DESC,task_use_id DESC LIMIT 1
    """),
        {"scope": scope, "task": task.model_dump_json()},
    )


def assessment_conditions(
    task: TaskRef | None,
    supplied: SuppliedTask,
    answer_basis: JsonValue,
    question: QuestionContent | None = None,
) -> dict[str, JsonValue]:
    """固定本次真正能评价的方面与判据，练习相关题只保存空评价范围。"""
    private = (
        question.model_dump(mode="json", include={"answer_key", "unit_bases"}) if question else {}
    )
    if not task:
        if supplied.can_assess or supplied.claim_aspects:
            raise ValueError("无任务题不得产生评价证据")
        return {
            **private,
            "assessment_targets": [],
            "answer_basis": answer_basis,
            "use_check_ref": supplied.use_check_ref.model_dump(mode="json"),
        }
    if supplied.can_assess is None:
        return private
    claims: dict[ClaimRef, set[str]] = {}
    for ref in supplied.claim_aspects:
        if supplied.can_assess and ref.revision and ref.path:
            claim = ClaimRef(claim_id=UUID(ref.id), revision=ref.revision)
            claims.setdefault(claim, set()).add(ref.path)
    return {
        **private,
        "task_ref": task.model_dump(mode="json"),
        "transfer_role": supplied.transfer_role
        if supplied.can_assess and supplied.verified_aspect == "transfer"
        else None,
        "assessment_targets": [
            AssessmentTarget(task_ref=task, claim_ref=claim, aspect_codes=sorted(codes)).model_dump(
                mode="json"
            )
            for claim, codes in claims.items()
        ],
        "answer_basis": answer_basis,
        "use_check_ref": supplied.use_check_ref.model_dump(mode="json"),
        "verified_aspect": supplied.verified_aspect,
    }


class SubmissionFact(FactModel):
    submission_id: UUID
    scope_id: UUID
    source_input_ref: UUID
    task_use_ref: UUID
    activity_id: UUID
    round_id: UUID | None
    answer: dict[str, JsonValue]
    help_basis: dict[str, JsonValue]
    adoption_ref: UUID
    accepted_at: datetime
    event_ref: UUID


# 反馈关联原提交与所用题目，供回查当时的判断及限制。
class AnswerFeedbackFact(FactModel):
    feedback_id: UUID
    submission_id: UUID
    verdict: Literal["correct", "incorrect", "partial", "uncertain"]
    basis_refs: list[Ref]
    feedback: dict[str, JsonValue]
    limitations: list[str]
    run_ref: UUID
    created_at: datetime


class TaskUseCreated(EventPayload):
    task_use_ref: Ref
    activity_ref: Ref
    round_ref: Ref | None
    plan_ref: Ref | None
    adoption_ref: Ref


class AnswerSubmitted(EventPayload):
    submission_ref: Ref
    task_use_ref: Ref
    activity_ref: Ref
    round_ref: Ref | None
    plan_ref: Ref | None
    adoption_ref: Ref
    help_basis_ref: Ref


class AnswerFeedbackPrepared(EventPayload):
    feedback_ref: Ref
    submission_ref: Ref
    source_input_ref: Ref


def validate(draft: EventDraft, payload: EventPayload) -> None:
    """核对题目呈现、学生提交与反馈的各自记录身份及空间归属。"""
    # 任务事件只携带一条已解码的内联记录。
    if len(payload.records) != 1 or not isinstance(payload.records[0].content, InlineContent):
        raise ValueError("A task event requires one decoded record")
    body = payload.records[0].content.value
    if isinstance(payload, TaskUseCreated):
        expected = {
            "task_use_id": payload.task_use_ref.id,
            "scope_id": str(draft.scope_id),
            "activity_id": payload.activity_ref.id,
            "adoption_ref": payload.adoption_ref.id,
            "round_id": payload.round_ref.id if payload.round_ref else None,
        }
        subject = payload.task_use_ref
    elif isinstance(payload, AnswerSubmitted):
        expected = {
            "submission_id": payload.submission_ref.id,
            "scope_id": str(draft.scope_id),
            "task_use_ref": payload.task_use_ref.id,
            "activity_id": payload.activity_ref.id,
            "round_id": payload.round_ref.id if payload.round_ref else None,
            "adoption_ref": payload.adoption_ref.id,
            "event_ref": str(draft.event_id),
        }
        subject = payload.submission_ref
    elif isinstance(payload, AnswerFeedbackPrepared):
        expected = {
            "feedback_id": payload.feedback_ref.id,
            "submission_id": payload.submission_ref.id,
        }
        subject = payload.feedback_ref
    else:
        raise ValueError("Unregistered interaction task fact")
    # 草稿所有者、记录标识与正文各身份字段须与事件引用逐项一致。
    if (
        draft.owner_ref != subject
        or payload.records[0].record_id != subject.id
        or any(body[key] != value for key, value in expected.items())
    ):
        raise ValueError("Task fact does not match its event")


REGISTRATIONS = [
    EventRegistration(
        kind, 1, "interaction", "learning_space", payload, validate, {(table, 1): body}
    )
    for kind, payload, table, body in (
        (PRESENTED, TaskUseCreated, TASK_USE, TaskUseFact),
        (SUBMITTED, AnswerSubmitted, SUBMISSION, SubmissionFact),
        (FEEDBACK, AnswerFeedbackPrepared, ANSWER_FEEDBACK, AnswerFeedbackFact),
    )
]


async def project(db: AsyncConnection, event: StoredEvent) -> None:
    """依事实类型分别保存题目使用、正式作答或反馈记录。"""
    async with application(db, "interaction.task_uses", 1, event.draft.event_id) as needed:
        # 事件已投影过，重复应用直接返回。
        if not needed:
            return
        record = event.payload.records[0]
        table = record.record_type
        # 表类型须在三类任务事实内，且正文为已解码内联内容。
        if table not in {TASK_USE, SUBMISSION, ANSWER_FEEDBACK} or not isinstance(
            record.content, InlineContent
        ):
            raise ValueError("Unexpected task projection")
        await db.execute(
            text(
                f"INSERT INTO {table} SELECT * FROM "
                f"jsonb_populate_record(NULL::{table}, CAST(:body AS jsonb))"
            ),
            {
                "body": canonical_json(
                    {**record.content.value, "source_event_id": str(event.draft.event_id)}
                )
            },
        )
        if table == SUBMISSION:
            await db.execute(
                text("SELECT product.record_participation(NULL,NULL,:id)"),
                {"id": UUID(str(record.content.value["submission_id"]))},
            )
        elif table == ANSWER_FEEDBACK:
            await db.execute(
                text("SELECT product.record_success(:id)"), {"id": event.draft.event_id}
            )
