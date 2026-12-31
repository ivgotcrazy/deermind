"""活动和正式消息的事实合同。交互模块拥有投影与当前行更新。"""

from datetime import date, datetime
from typing import Literal
from uuid import UUID

from deermind.abstractions.encoding import canonical_json
from deermind.abstractions.events import (
    EventDraft,
    EventPayload,
    EventRegistration,
    FactModel,
    FactRecord,
    InlineContent,
    Ref,
    StoredEvent,
)
from deermind.foundation.system.projections.receipts import application
from deermind.spaces.interaction.public import (
    ActivityControlResult,
    ActivityRef,
    ActivityType,
    LearningInputAcceptance,
    LearningTurnResult,
    LessonProgress,
    MessagePart,
    RunState,
)
from pydantic import JsonValue
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncConnection

INPUT = "interaction.inputs"
RESULT = "interaction.input_results"
MESSAGE = "interaction.messages"
ACTIVITY = "interaction.activities"
REVISION = "interaction.activity_revisions"
ROUND_REVISION = "interaction.round_revisions"
ASSIGNMENT = "interaction.message_assignments"
CONTEXT = "interaction.context_bundles"
DECISION = "interaction.decision_records"

DAILY = "DailyChallengeArranged"
ACCEPTED = "InteractionInputAccepted"
COMPLETED = "InteractionInputCompleted"
RECORDED = "ChatMessageRecorded"
CHANGED = "ActivityChanged"
ASSIGNED = "MessageAssigned"
CONTEXT_PREPARED = "InteractionContextPrepared"
DECISION_RECORDED = "InteractionDecisionRecorded"


def ref(kind: str, identity: UUID, revision: int | None = None) -> Ref:
    """返回不会随头修订变化的业务引用。"""
    return Ref(owner="interaction", type=kind, id=str(identity), revision=revision)


# 受理输入与完成结果各自留事实，恢复时仍可追溯原请求。
class InputFact(FactModel):
    input_id: UUID
    scope_id: UUID
    request_id: str
    kind: Literal["message", "answer", "activity_control", "stop"]
    input: dict[str, JsonValue]
    turn_epoch: int
    accepted_at: datetime


class InputResultFact(FactModel):
    result_id: UUID
    input_id: UUID
    step_key: str
    outcome: Literal["completed", "needs_input", "blocked", "failed", "cancelled"]
    message_refs: list[Ref]
    activity_revision_refs: list[Ref]
    error_ref: Ref | None
    created_at: datetime


class MessageFact(FactModel):
    message_id: UUID
    scope_id: UUID
    message_seq: int
    role: Literal["student", "assistant", "system"]
    parts: list[MessagePart]
    source_input_ref: UUID | None
    source_trigger_ref: UUID | None
    committed_at: datetime


# 活动须在旧配置包和课程固定的活动指引中择一，回读时沿相应依据。
class ActivitySettings(FactModel):
    config_ref: UUID | None
    guide_ref: UUID | None = None

    @property
    def settings_id(self) -> UUID:
        """解析活动的固定配置身份，旧配置与课程指引必须恰好选一。"""
        if (self.config_ref is None) == (self.guide_ref is None):
            raise ValueError("Expected exactly one fixed activity configuration")
        if self.guide_ref is not None:
            return self.guide_ref
        assert self.config_ref is not None
        return self.config_ref


class ActivityFact(ActivitySettings):
    activity_id: UUID
    scope_id: UUID
    root_id: UUID
    parent_id: UUID | None
    type: ActivityType
    name: str
    adoption_ref: UUID
    started_at: datetime
    first_message_ref: UUID


# 子活动保留父活动引用与原节点，收束时据此恢复。
class ReturnPoint(FactModel):
    parent: ActivityRef
    node_id: str


class RevisionFact(FactModel):
    lesson: LessonProgress | None = None
    activity_id: UUID
    revision: int
    node_id: str
    run_state: RunState
    return_point: ReturnPoint | None
    related_round_ref: Ref | None
    reason: str
    source_input_ref: UUID | None
    source_trigger_ref: UUID | None
    created_at: datetime


class RoundRevision(FactModel):
    round_id: UUID
    revision: int
    state: Literal["open", "paused", "closed"]
    reason: str
    source_input_ref: UUID | None
    source_trigger_ref: UUID | None
    submission_ref: UUID | None
    created_at: datetime


# 正式消息的活动归属单独记录，允许按活动回看同一空间的消息。
class AssignmentFact(FactModel):
    message_id: UUID
    activity_id: UUID
    assigned_by_input_ref: UUID | None
    source_trigger_ref: UUID | None
    created_at: datetime


class ContextFact(ActivitySettings):
    bundle_id: UUID
    scope_id: UUID
    run_ref: UUID
    source_ref: Ref
    purpose: Literal["explanation", "question_answer"]
    activity_revision_ref: Ref | None
    adoption_ref: UUID
    materials: list[dict[str, JsonValue]]
    memory_refs: list[Ref]
    publication_refs: list[Ref]
    omissions: list[str]
    created_at: datetime


class DecisionFact(FactModel):
    decision_id: UUID
    scope_id: UUID
    input_ref: UUID
    source_trigger_ref: UUID | None
    activity_revision_ref: Ref | None
    context_bundle_id: UUID
    ai_candidate_ref: Ref
    proposal: dict[str, JsonValue]
    validation: dict[str, JsonValue]
    accepted_action: dict[str, JsonValue]
    created_at: datetime


class ContextPrepared(EventPayload):
    subject_ref: Ref
    outcome: Literal["recorded"] = "recorded"
    reason_code: None = None


class DecisionRecorded(EventPayload):
    subject_ref: Ref
    outcome: Literal["allowed", "denied", "clarify"]
    reason_code: str | None


class DailyChallenge(EventPayload):
    day: date
    challenge_ref: UUID
    checked_at: datetime
    adoption_ref: UUID
    source_kind: Literal["recent", "weak", "mistake"] | None = None
    content_key: str | None = None
    topic: str | None = None
    fixed: Ref | None = None
    activity_id: UUID | None = None
    invalid: bool = False


class InputAccepted(EventPayload):
    input_ref: Ref
    adoption_ref: Ref
    acceptance: LearningInputAcceptance | None = None


class InputCompleted(EventPayload):
    input_ref: Ref
    result_ref: Ref
    control_result: ActivityControlResult | None = None
    turn_result: LearningTurnResult | None = None


class MessageRecorded(EventPayload):
    message_ref: Ref
    activity_ref: Ref | None
    source_input_ref: Ref | None
    source_trigger_ref: Ref | None
    role: Literal["student", "assistant", "system"]


class ActivityChanged(EventPayload):
    round_revision_ref: Ref | None = None
    activity_ref: Ref
    revision_ref: Ref
    parent_ref: Ref | None
    node_id: str
    reason: str
    source_input_ref: Ref | None
    source_trigger_ref: Ref | None


class MessageAssigned(EventPayload):
    message_ref: Ref
    activity_ref: Ref


MODELS: dict[str, type[FactModel]] = {
    INPUT: InputFact,
    RESULT: InputResultFact,
    MESSAGE: MessageFact,
    ACTIVITY: ActivityFact,
    REVISION: RevisionFact,
    ROUND_REVISION: RoundRevision,
    ASSIGNMENT: AssignmentFact,
    CONTEXT: ContextFact,
    DECISION: DecisionFact,
}


def record(table: str, key: UUID | str, value: FactModel) -> FactRecord:
    """生成固定记录，保留业务身份。"""
    return FactRecord(
        record_id=str(key),
        record_type=table,
        schema_version=1,
        content=InlineContent(storage="inline", value=value.model_dump(mode="json")),
    )


def validate(draft: EventDraft, payload: EventPayload) -> None:
    """验明每条记录的空间、业务身份以及本事件携带的记录组合。"""
    expected: dict[str, tuple[Ref, str]] = {}
    if isinstance(payload, DailyChallenge):
        if draft.owner_ref != ref("daily_challenge", payload.challenge_ref) or payload.records:
            raise ValueError("Invalid challenge reference")
        return
    if isinstance(payload, InputAccepted):
        # 输入受理：记录输入事实。
        expected[INPUT] = (payload.input_ref, "input_id")
    elif isinstance(payload, InputCompleted):
        # 输入完成：记录结果事实。
        expected[RESULT] = (payload.result_ref, "result_id")
    elif isinstance(payload, MessageRecorded):
        # 消息落库：记录消息事实。
        expected[MESSAGE] = (payload.message_ref, "message_id")
    elif isinstance(payload, ActivityChanged):
        # 活动变更：记录修订；首版同时落活动主记录。
        expected[REVISION] = (payload.revision_ref, "activity_id")
        if payload.round_revision_ref:
            expected[ROUND_REVISION] = (payload.round_revision_ref, "round_id")
        if payload.revision_ref.revision == 1:
            expected[ACTIVITY] = (payload.activity_ref, "activity_id")
    elif isinstance(payload, MessageAssigned):
        # 消息归属活动：记录分配事实。
        expected[ASSIGNMENT] = (payload.message_ref, "message_id")
    elif isinstance(payload, ContextPrepared) and payload.subject_ref == draft.owner_ref:
        # 上下文准备：主体引用须与所有者一致，再落上下文包。
        expected[CONTEXT] = (payload.subject_ref, "bundle_id")
    elif isinstance(payload, DecisionRecorded) and payload.subject_ref == draft.owner_ref:
        # 决策记录：主体引用须与所有者一致，再落决策事实。
        expected[DECISION] = (payload.subject_ref, "decision_id")
    else:
        raise ValueError("Unexpected interaction event")
    # 实际记录类型集合与条数须与预期组合完全吻合。
    if {item.record_type for item in payload.records} != expected.keys() or len(
        payload.records
    ) != len(expected):
        raise ValueError("Unexpected interaction records")
    for item in payload.records:
        content = item.content
        identity, column = expected[item.record_type]
        # 内联正文须保留业务身份与范围一致；修订记录另校验版本与节点。
        if not isinstance(content, InlineContent) or (
            content.value[column] != identity.id
            or content.value.get("scope_id", str(draft.scope_id)) != str(draft.scope_id)
            or (
                item.record_type == REVISION
                and isinstance(payload, ActivityChanged)
                and (
                    content.value["revision"] != payload.revision_ref.revision
                    or content.value["node_id"] != payload.node_id
                )
            )
        ):
            raise ValueError("Interaction record identity differs from payload")
        if item.record_type == ROUND_REVISION and isinstance(payload, ActivityChanged):
            revision = RoundRevision.model_validate_json(canonical_json(content.value))
            expected_state = "paused" if revision.reason == "pause" else "open"
            if (
                revision.revision != identity.revision
                or revision.reason not in {"pause", "resume"}
                or revision.state != expected_state
                or not payload.source_input_ref
                or str(revision.source_input_ref) != payload.source_input_ref.id
                or revision.submission_ref is not None
            ):
                raise ValueError("Round change differs from activity input or position")


REGISTRATIONS = [
    EventRegistration(
        event,
        1,
        "interaction",
        "learning_space",
        model,
        validate,
        {(table, 1): MODELS[table] for table in tables},
    )
    for event, model, tables in (
        (DAILY, DailyChallenge, ()),
        (ACCEPTED, InputAccepted, (INPUT,)),
        (COMPLETED, InputCompleted, (RESULT,)),
        (RECORDED, MessageRecorded, (MESSAGE,)),
        (CHANGED, ActivityChanged, (ACTIVITY, REVISION, ROUND_REVISION)),
        (ASSIGNED, MessageAssigned, (ASSIGNMENT,)),
        (CONTEXT_PREPARED, ContextPrepared, (CONTEXT,)),
        (DECISION_RECORDED, DecisionRecorded, (DECISION,)),
    )
]


async def project(connection: AsyncConnection, saved: StoredEvent) -> None:
    """幂等地写入事实行，并更新其派生指针。"""
    async with application(
        connection, "interaction.conversation", 1, saved.draft.event_id
    ) as needed:
        # 事件已投影过，重复应用直接返回。
        if not needed:
            return
        if isinstance(saved.payload, DailyChallenge):
            await connection.execute(
                text("""
                INSERT INTO interaction.daily_challenge
                SELECT * FROM jsonb_populate_record(NULL::interaction.daily_challenge,
                    CAST(:body AS jsonb))
                ON CONFLICT(scope_id,day) DO UPDATE SET
                  challenge_ref=excluded.challenge_ref,checked_at=excluded.checked_at,
                  adoption_ref=excluded.adoption_ref,source_kind=excluded.source_kind,
                  content_key=excluded.content_key,topic=excluded.topic,fixed=excluded.fixed,
                  activity_id=excluded.activity_id,invalid=excluded.invalid,
                  source_event_id=excluded.source_event_id
            """),
                {
                    "body": canonical_json(
                        {
                            **saved.payload.model_dump(mode="json", exclude={"records"}),
                            "scope_id": str(saved.draft.scope_id),
                            "source_event_id": str(saved.draft.event_id),
                        }
                    )
                },
            )
            return
        for item in saved.payload.records:
            body = item.content
            table = item.record_type
            # 表类型须在已登记模型内，且正文为已解码内联内容。
            if table not in MODELS or not isinstance(body, InlineContent):
                raise ValueError("Unexpected interaction projection")
            await connection.execute(
                text(
                    f"INSERT INTO {table} SELECT * FROM "
                    f"jsonb_populate_record(NULL::{table},CAST(:body AS jsonb))"
                ),
                {
                    "body": canonical_json(
                        {**body.value, "source_event_id": str(saved.draft.event_id)}
                    )
                },
            )
            if table in (ASSIGNMENT, DECISION):
                await connection.execute(
                    text("SELECT product.record_participation(:msg,:decision,NULL)"),
                    {
                        "msg": UUID(str(body.value["message_id"])) if table == ASSIGNMENT else None,
                        "decision": UUID(str(body.value["input_ref"]))
                        if table == DECISION
                        else None,
                    },
                )
            # 修订记录落表后，同步推进活动头指针到当前 revision。
            if table == REVISION:
                await connection.execute(
                    text(
                        "INSERT INTO interaction.activity_heads(activity_id,revision) "
                        "VALUES (:id,:revision) ON CONFLICT(activity_id) "
                        "DO UPDATE SET revision=EXCLUDED.revision"
                    ),
                    {
                        "id": UUID(str(body.value["activity_id"])),
                        "revision": body.value["revision"],
                    },
                )
