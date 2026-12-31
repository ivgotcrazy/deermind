"""同一学习空间、同一自然日最多一张挑战练习卡。"""

from collections.abc import Awaitable, Callable
from datetime import UTC, datetime, timedelta
from uuid import UUID, uuid4
from zoneinfo import ZoneInfo

from deermind.abstractions.encoding import canonical_json
from deermind.abstractions.events import EventDraft, Ref
from deermind.abstractions.task_supply import SuppliedTask
from deermind.foundation.system.public.errors import RequestError
from deermind.product.public.authentication import AccountView
from deermind.product.public.courses import AdoptionView
from deermind.spaces.domain.public import PresentedQuestion
from deermind.spaces.evaluation.public import GoalEvaluation
from deermind.spaces.interaction import conversation_facts as facts
from deermind.spaces.interaction import history, task_facts
from deermind.spaces.interaction.conversation import (
    Conversation,
    activity_change,
    assign_message,
    draft,
    lock_position,
    message_event,
    next_position,
    ref,
    revise,
    store_position,
)
from deermind.spaces.interaction.guide_flow import guide_config
from deermind.spaces.interaction.notebook import sources
from deermind.spaces.interaction.public import (
    CurrentConversation,
    DailyCommand,
    DailyReceipt,
    QuestionPart,
)
from deermind.spaces.interaction.teaching_questions import TeachingCard, presented_card
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncConnection

type Selection = tuple[str, PresentedQuestion, SuppliedTask]
type Stock = Callable[
    [AsyncConnection, UUID, list[str], list[UUID], Ref | None], Awaitable[Selection | None]
]
type Goal = Callable[[AsyncConnection, UUID, UUID, datetime], Awaitable[GoalEvaluation | None]]
ZONE = ZoneInfo("Asia/Shanghai")


async def choose(
    db: AsyncConnection,
    scope: UUID,
    adoption: AdoptionView,
    now: datetime,
    goal: Goal,
    stock: Stock,
    existing: facts.DailyChallenge | None,
) -> tuple[facts.DailyChallenge, Selection | None]:
    day = now.astimezone(ZONE).date()
    course = adoption.snapshot.course_id
    new = facts.DailyChallenge(
        day=day,
        checked_at=now,
        challenge_ref=uuid4(),
        adoption_ref=UUID(adoption.adoption_ref.id),
        records=[],
    )
    if not course:
        return existing or new, None
    uses = (
        await db.execute(
            text("""
        SELECT u.instance_ref->>'id' AS id,u.method_conditions->'task_ref' AS task,
               f.verdict,c.day AS challenge_day
        FROM interaction.task_uses u
        LEFT JOIN interaction.submissions s ON s.task_use_ref=u.task_use_id
        LEFT JOIN interaction.answer_feedback f USING(submission_id)
        LEFT JOIN interaction.daily_challenge c ON c.activity_id=u.activity_id
        WHERE u.scope_id=:scope ORDER BY u.prepared_at DESC,u.task_use_id
    """),
            {"scope": scope},
        )
    ).all()
    seen = {UUID(u.id) for u in uses if u.id}
    seen.update(
        await db.scalars(
            text("""
        SELECT DISTINCT item_id FROM interaction.mistake_sources WHERE scope_id=:scope
    """),
            {"scope": scope},
        )
    )
    mistakes = await sources(db, scope)
    topics = {
        f"{i.task_ref.object_id}/{i.task_ref.version}": i.title
        for i in adoption.snapshot.items
        if i.task_ref
    }
    wrong = {"mistake/" + m.strict_key: "错题再练" for m in mistakes}
    if existing and existing.fixed:
        key = existing.content_key
        if not key or key not in topics | wrong or existing.adoption_ref != new.adoption_ref:
            return existing, None
        return existing, await stock(db, course, [key], list(seen), existing.fixed)
    previous = (
        await db.execute(
            text("""
        SELECT day,source_kind,content_key FROM interaction.daily_challenge
        WHERE scope_id=:scope AND day<:day AND fixed IS NOT NULL ORDER BY day DESC LIMIT 2
    """),
            {"scope": scope, "day": day},
        )
    ).all()
    exclude = {r.content_key for r in previous if r.day >= day - timedelta(days=2)}
    recent: dict[str, str] = {}
    success: set[str] = set()
    for u in uses:
        if u.task:
            key = f"{u.task.get('object_id')}/{u.task.get('version')}"
            if key in topics:
                recent[key] = topics[key]
                if u.verdict == "correct":
                    success.add(key)
    latest = await goal(db, scope, UUID(adoption.target_basis_ref.id), now)
    weak_ids: set[UUID] = (
        {r.item_id for r in latest.result.items if r.attainment == "needs_strengthening"}
        if latest
        else set()
    )
    weak = {
        f"{i.task_ref.object_id}/{i.task_ref.version}": i.title
        for i in adoption.snapshot.items
        if i.task_ref and i.item_id in weak_ids
    }
    pools = [("recent", recent), ("weak", weak), ("mistake", wrong)]
    if previous:
        start = ["recent", "weak", "mistake"].index(previous[0].source_kind) + 1
        pools = pools[start:] + pools[:start]
    ordered: dict[str, str] = {}
    for category, pool in pools:
        for key in pool:
            if key not in exclude:
                ordered.setdefault(key, category)
    keys = list(ordered)
    if next((u.verdict for u in uses if u.challenge_day), None) == "incorrect":
        keys.sort(key=lambda k: k not in success)
    selected = await stock(db, course, keys, list(seen), None)
    if not selected:
        return new, None
    key, _, supply = selected
    return new.model_copy(
        update={
            "source_kind": ordered[key],
            "content_key": key,
            "topic": (topics | wrong)[key],
            "fixed": supply.task_instance_ref,
        }
    ), selected


async def present(
    db: AsyncConnection,
    scope: UUID,
    adoption: AdoptionView,
    current: CurrentConversation,
    record: facts.DailyChallenge,
    selected: Selection,
    command: DailyCommand,
    now: datetime,
) -> tuple[list[EventDraft], int, int]:
    identity = record.activity_id
    assert identity
    snapshot = adoption.snapshot
    guide = next(
        (
            r
            for r in snapshot.activity_config_refs
            for g in snapshot.activity_guides
            if g.activity == "explanation" and guide_config("explanation", g, r)
        ),
        None,
    )
    if not guide:
        raise RequestError(409, "challenge_unavailable", "当前课程暂时不能开启挑战。")
    seq, epoch = await next_position(db, scope)
    epoch += 1
    req = command.request_id
    input_id, message_id = uuid4(), uuid4()
    accepted = facts.InputFact(
        input_id=input_id,
        scope_id=scope,
        request_id=req,
        kind="activity_control",
        input=command.model_dump(mode="json"),
        turn_epoch=epoch,
        accepted_at=now,
    )
    events = [
        draft(
            scope,
            facts.ACCEPTED,
            ref("input", input_id),
            facts.InputAccepted(
                records=[facts.record(facts.INPUT, input_id, accepted)],
                input_ref=ref("input", input_id),
                adoption_ref=adoption.adoption_ref,
            ),
            req,
        )
    ]
    for old in reversed(current.path):
        prev = await history.activity_at(db, scope, old.activity_ref.activity_id)
        chat = old.type == "free_chat"
        change = revise(
            prev.position,
            "completed" if chat else "paused",
            "end" if chat else old.node_id,
            "daily_challenge",
            now,
            input_id=input_id,
        )
        events.append(activity_change(prev.identity, change, req))
    owner = facts.ActivityFact(
        activity_id=identity,
        scope_id=scope,
        root_id=identity,
        parent_id=None,
        type="explanation",
        name="每日挑战 · " + str(record.topic),
        config_ref=None,
        guide_ref=UUID(guide.id),
        adoption_ref=record.adoption_ref,
        started_at=now,
        first_message_ref=message_id,
    )
    position = facts.RevisionFact(
        activity_id=identity,
        revision=1,
        node_id="work",
        run_state="active",
        return_point=None,
        related_round_ref=None,
        reason="daily_challenge",
        source_input_ref=input_id,
        source_trigger_ref=None,
        created_at=now,
    )
    _, question, supplied = selected
    part = QuestionPart(
        part_id="question",
        type="question",
        title=question.title,
        purpose="practice",
        task_use_ref=ref("task_use", uuid4()),
        statement=question.statement,
        card=question.card,
    )
    message = facts.MessageFact(
        message_id=message_id,
        scope_id=scope,
        message_seq=seq,
        role="assistant",
        parts=[part],
        source_input_ref=input_id,
        source_trigger_ref=None,
        committed_at=now,
    )
    card = TeachingCard(
        part=part,
        instance_ref=supplied.task_instance_ref,
        method_refs=[],
        supply_event_id=events[0].event_id,
        assessment_conditions=task_facts.assessment_conditions(
            question.task_ref,
            supplied,
            question.answer_basis.model_dump(mode="json") if question.answer_basis else None,
            question,
        ),
    )
    saved = history.ActivityState(owner, position, False)
    events.extend(
        [
            message_event(message, identity, req),
            activity_change(owner, position, req),
            assign_message(message, identity, req),
            presented_card(scope, card, saved.view(), saved, message, req),
        ]
    )
    result_id = uuid4()
    result = facts.InputResultFact(
        result_id=result_id,
        input_id=input_id,
        step_key="daily_challenge",
        outcome="completed",
        message_refs=[ref("message", message_id)],
        activity_revision_refs=[ref("activity", identity, 1)],
        error_ref=None,
        created_at=now,
    )
    events.append(
        draft(
            scope,
            facts.COMPLETED,
            ref("input_result", result_id),
            facts.InputCompleted(
                input_ref=ref("input", input_id),
                result_ref=ref("input_result", result_id),
                records=[facts.record(facts.RESULT, result_id, result)],
            ),
            req,
        )
    )
    return events, seq, epoch


async def arrange(
    service: Conversation,
    account: AccountView,
    scope: UUID,
    command: DailyCommand,
    goal: Goal,
    stock: Stock,
) -> DailyReceipt:
    async with service.engine.begin() as db:
        adoption = await service.authorize(db, account, scope, True)
        await lock_position(db, scope)
        now = datetime.now(UTC)
        day = now.astimezone(ZONE).date()
        if day != command.day:
            raise RequestError(409, "day_changed", "日期已变化，请查看今天的挑战。")
        raw = await db.scalar(
            text("""
          SELECT to_jsonb(c)-'scope_id'-'source_event_id'||jsonb_build_object('records','[]'::jsonb)
          FROM interaction.daily_challenge c WHERE c.scope_id=:scope AND day=:day
        """),
            {"scope": scope, "day": day},
        )
        record = facts.DailyChallenge.model_validate_json(canonical_json(raw)) if raw else None
        if command.action == "start" and (
            not record or record.challenge_ref != command.challenge_ref or not record.fixed
        ):
            raise RequestError(409, "changed", "挑战已变化，请重新查看。")
        if record and (
            record.activity_id or record.invalid or (record.fixed and command.action == "prepare")
        ):
            return DailyReceipt(
                challenge_ref=record.challenge_ref,
                activity_id=record.activity_id,
                invalid=record.invalid,
            )
        current = await history.current(db, scope)
        if current.active_input_id or current.current_round or current.prepared_plan:
            raise RequestError(409, "interaction_busy", "请先完成当前操作。")
        if command.action == "prepare":
            eligible = await db.scalar(
                text("""
                SELECT EXISTS (SELECT 1 FROM product.participation
                  WHERE space_id=:scope AND credited_at IS NOT NULL
                    AND (CAST(:last AS timestamptz) IS NULL OR last_at>:last))
            """),
                {"scope": scope, "last": record.checked_at if record else None},
            )
            if not eligible:
                if record:
                    return DailyReceipt(
                        challenge_ref=record.challenge_ref, activity_id=None, invalid=False
                    )
                raise RequestError(409, "no_learning", "有学习记录后再来挑战。")
        receipt = await service.receipts.claim_request(
            db,
            principal_id=str(account.account_id),
            action="interaction.daily_challenge",
            scope_id=str(scope),
            request_id=command.request_id,
            normalized_input=command.model_dump(mode="json", exclude={"request_id"}),
        )
        if receipt.result_ref and record:
            return DailyReceipt(
                challenge_ref=record.challenge_ref,
                activity_id=record.activity_id,
                invalid=record.invalid,
            )
        record, selected = await choose(db, scope, adoption, now, goal, stock, record)
        seq = epoch = 0
        events: list[EventDraft] = []
        if command.action == "start":
            if selected:
                record = record.model_copy(update={"activity_id": uuid4()})
                events, seq, epoch = await present(
                    db, scope, adoption, current, record, selected, command, now
                )

            else:
                record = record.model_copy(update={"invalid": True})
        if datetime.now(ZONE).date() != day:
            raise RequestError(409, "day_changed", "日期已变化，请查看今天的挑战。")
        arranged = draft(
            scope,
            facts.DAILY,
            ref("daily_challenge", record.challenge_ref),
            record,
            command.request_id,
        )
        await service.append(
            db, scope, account.account_id, receipt.request_ref, [*events, arranged]
        )
        if events:
            await store_position(db, scope, record.activity_id, seq, epoch)
        await service.receipts.complete_request(db, receipt, ref("event", arranged.event_id))
        return DailyReceipt(
            challenge_ref=record.challenge_ref,
            activity_id=record.activity_id,
            invalid=record.invalid,
        )
