"""保存学生作答及其反馈，并记录对应题目与活动。"""

from dataclasses import dataclass, replace
from datetime import UTC, datetime
from uuid import UUID, uuid5

from deermind.abstractions.encoding import canonical_json
from deermind.abstractions.events import EventDraft, Ref
from deermind.abstractions.executions import Execution
from deermind.abstractions.file_records import FileObject
from deermind.foundation.system.executions import store
from deermind.foundation.system.public.errors import RequestError
from deermind.spaces.domain.item_bank.public import NotebookItem
from deermind.spaces.domain.public import QuestionCard
from deermind.spaces.interaction import conversation_facts as facts
from deermind.spaces.interaction import (
    detection_mistakes,
    help_facts,
    history,
    notebook,
    round_facts,
    task_facts,
    teaching_opportunities,
)
from deermind.spaces.interaction.answer_images import bind
from deermind.spaces.interaction.conversation import Conversation, draft, ref
from deermind.spaces.interaction.grading import grade_items, grade_saved
from deermind.spaces.interaction.public import (
    AnswerCommand,
    AnswerPart,
    CurrentConversation,
    LearningInputAcceptance,
    UnitResult,
)
from deermind.spaces.interaction.reply_candidate import ReplyCandidate
from pydantic import JsonValue
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncConnection


@dataclass(frozen=True)
class AnswerContext:
    """把已经提交的学生答案与实际使用的题面、轮次及活动关联起来。"""

    submission_id: UUID
    task_use_ref: UUID
    instance_ref: Ref
    answer: dict[str, JsonValue]
    conditions: dict[str, JsonValue]
    request_id: str
    round_id: UUID | None


async def read_answer_context(db: AsyncConnection, source: UUID) -> AnswerContext | None:
    """按本轮输入读取已经保存的作答及对应题面，供回复核对。"""
    row = (
        await db.execute(
            text(
                "SELECT s.submission_id,s.answer,s.task_use_ref,t.instance_ref, "
                "i.request_id,s.round_id,t.method_conditions "
                "FROM interaction.submissions s "
                "JOIN interaction.task_uses t ON t.task_use_id=s.task_use_ref "
                "AND t.scope_id=s.scope_id AND t.activity_id=s.activity_id "
                "AND t.round_id IS NOT DISTINCT FROM s.round_id "
                "JOIN interaction.inputs i ON i.input_id=s.source_input_ref "
                "WHERE s.source_input_ref=:id AND t.purpose IN ('practice','detection')"
            ),
            {"id": source},
        )
    ).one_or_none()
    # 命中作答上下文则组装对象，无记录返回空。
    return (
        AnswerContext(
            row.submission_id,
            row.task_use_ref,
            Ref.model_validate(row.instance_ref),
            row.answer,
            row.method_conditions,
            row.request_id,
            row.round_id,
        )
        if row
        else None
    )


async def record_mistake(
    conversation: Conversation,
    db: AsyncConnection,
    scope: UUID,
    submission: UUID,
    results: list[UnitResult],
    protected: detection_mistakes.ProtectedUse | None,
) -> None:
    """只用原判题器已经校验的逐问结果。整题结论、评价和后续活动不参与判断。"""
    if not any(r.status == "incorrect" and r.incorrect_keys for r in results):
        return
    seq = await detection_mistakes.submission_sequence(db, scope, submission, protected)
    if seq is None or protected is None:
        return

    async def admit(item: NotebookItem) -> bool:
        return await notebook.admit_detection(
            db,
            scope=scope,
            submission_id=submission,
            origin_seq=seq,
            item_id=item.item_id,
            version=item.version,
            strict_key=item.strict_key,
        )

    await conversation.bank.lock_presented(
        db, protected.course, protected.fixed, submission, admit=admit
    )


async def save_answer_feedback(
    conversation: Conversation,
    db: AsyncConnection,
    work: Execution,
    candidate: ReplyCandidate | None,
    candidate_id: UUID | None,
    practice: AnswerContext,
    protected: detection_mistakes.ProtectedUse | None,
    *,
    failed: str | None = None,
) -> tuple[Ref, str]:
    """按提交当时的判据合并已验结果。模型的措辞与整题结论不能覆盖程序判定。"""
    grading: dict[str, JsonValue] = {}
    if failed:
        from deermind.spaces.interaction.grading import Grading

        checked = Grading([], [])
        grading = {
            "version": 2,
            "state": "failed",
            "reason": failed,
            "execution": str(work.execution_id),
            "attempt": str(work.active_attempt_id),
            "attempt_no": await db.scalar(
                text("SELECT attempt_no FROM runtime.execution_attempts WHERE attempt_id=:id"),
                {"id": work.active_attempt_id},
            ),
        }
    elif practice.answer.get("grading_version") == 2:
        original = practice.answer["parts"]
        assert isinstance(original, list)
        parts = [AnswerPart.model_validate_json(canonical_json(v)) for v in original]
        expected = practice.answer["review_targets"]
        if expected and (
            not candidate
            or candidate.intent != "feedback"
            or "external_help" not in candidate.model_fields_set
        ):
            raise ValueError("缺少有效的逐项判题回执。")
        card = QuestionCard.model_validate_json(
            canonical_json(practice.conditions["question_card"])
        )
        initial = grade_items(card, practice.conditions, parts)
        if [r.model_dump(mode="json") for r in initial.results] != practice.answer.get(
            "program_results"
        ):
            raise ValueError("客观初判与原始作答不一致。")
        checked = grade_items(
            card,
            practice.conditions,
            parts,
            candidate.response_results if candidate else [],
        )
        if checked.targets != expected:
            raise ValueError("待判项与已保存的题面不符。")
        help_ref = candidate.external_help if candidate else None
        declared = bool(
            help_ref
            and any(
                p.unit_key == help_ref.unit_key
                and any(
                    r.key == help_ref.response_key and help_ref.quote in r.text for r in p.responses
                )
                for p in parts
            )
        )
        grading = {
            "version": 2,
            "state": "ready",
            "judgement": checked.judgement,
            "items": [dict(v) for v in checked.items],
            "external_help": help_ref.model_dump(mode="json") if help_ref else None,
            "help_status": "declared" if declared else "unknown" if help_ref else "none",
            "basis": practice.instance_ref.model_dump(mode="json"),
        }
    else:
        checked = grade_saved(
            practice.conditions,
            practice.answer,
            candidate.unit_results if candidate and candidate.intent == "feedback" else [],
        )
    identity = uuid5(work.execution_id, "answer-feedback")
    owner, submission = (
        ref("answer_feedback", identity),
        ref("submission", practice.submission_id),
    )
    facts_used = [ref("task_use", practice.task_use_ref), practice.instance_ref, submission]
    record = task_facts.AnswerFeedbackFact(
        feedback_id=identity,
        submission_id=practice.submission_id,
        verdict="uncertain" if failed else checked.verdict,
        basis_refs=facts_used,
        feedback={
            **({"grading": grading} if grading else {}),
            "schema_version": "1",
            "unit_results": [result.model_dump(mode="json") for result in checked.results],
            "role": "reference",
            "source_refs": [],
            "data_tables": [],
            "blocks": [
                {
                    "block_id": "feedback",
                    "type": "paragraph",
                    "provenance": {"source_refs": [], "transformation": "generated"},
                    "payload": {
                        "spans": [
                            {
                                "type": "text",
                                "text": "作答已保存，系统未能完成判题。本题不计入评价。"
                                if failed
                                else checked.feedback,
                            }
                        ]
                    },
                }
            ],
        },
        # 判定为不确定时标注证据局限，其余不留限制项。
        limitations=["uncertain"] if checked.verdict == "uncertain" else [],
        run_ref=work.execution_id,
        created_at=datetime.now(UTC),
    )
    principal = UUID((await store.authorization(db, work.execution_id)).initiator_ref.id)
    event = draft(
        work.scope_id,
        task_facts.FEEDBACK,
        owner,
        task_facts.AnswerFeedbackPrepared(
            feedback_ref=owner,
            submission_ref=submission,
            source_input_ref=work.input_ref,
            records=[facts.record(task_facts.ANSWER_FEEDBACK, identity, record)],
        ),
        practice.request_id,
    )
    await conversation.append(
        db,
        work.scope_id,
        principal,
        UUID(work.acceptance_key),
        [
            replace(event, subject_refs=(Ref(owner="ai", type="candidate", id=str(candidate_id)),))
            if candidate_id
            else event
        ],
    )
    if practice.round_id and not grading:
        await record_mistake(
            conversation, db, work.scope_id, practice.submission_id, checked.results, protected
        )
    return owner, checked.feedback


async def save_submission(
    conversation: Conversation,
    db: AsyncConnection,
    scope: UUID,
    principal: UUID,
    acceptance: LearningInputAcceptance,
    practice: AnswerCommand,
    current: CurrentConversation,
    photos: list[FileObject],
    protected: detection_mistakes.ProtectedUse | None,
) -> None:
    """在调用方事务中复核当前题目与轮次，登记作答及适用的收束事件。"""
    if practice.expected_path_revision != current.latest_message_seq:
        raise RequestError(409, "revision_conflict", "页面已更新，请核对后重新提交。")
    leaf = current.current_activity
    if leaf is None or leaf.activity_ref != practice.activity_ref or leaf.run_state != "active":
        # 活动已切换或非活跃；若所引轮次已闭环，优先报轮次结束。
        if practice.round_ref and current.current_round and current.current_round.state == "closed":
            raise RequestError(409, "round_closed", "当前检测轮已经结束。")
        raise RequestError(409, "revision_conflict", "作答所属活动已变动。")
    if practice.task_use_ref.owner != "interaction" or practice.task_use_ref.type != "task_use":
        # 引用必须指向本空间内的练习使用记录。
        raise RequestError(400, "invalid_reference", "请选择本次活动中的练习。")
    try:
        use_id = UUID(practice.task_use_ref.id)
    except ValueError as error:
        # 编号非合法 UUID，转换为无效引用错误。
        raise RequestError(400, "invalid_reference", "练习编号无效。") from error
    opened = current.current_round if practice.round_ref else None
    if practice.round_ref:
        if opened is None or opened.state != "open":
            # 所引轮次不存在或已闭环，不能再提交。
            raise RequestError(409, "round_closed", "当前检测轮已经结束。")
        if (
            opened.round_ref != practice.round_ref
            or opened.round_ref.revision != practice.expected_round_revision
            or opened.task_use_ref != practice.task_use_ref
        ):
            # 轮次引用、修订与题目实例须与当前轮一致。
            raise RequestError(409, "revision_conflict", "检测题目或轮次已变化。")
    elif practice.expected_round_revision is not None:
        # 教学练习不带检测轮，却提供了轮次修订，引用非法。
        raise RequestError(400, "invalid_reference", "教学练习没有检测轮。")
    use = (
        await db.execute(
            text(
                "SELECT adoption_ref,source_event_id,method_conditions, "
                "method_conditions->'question_card' AS card "
                "FROM interaction.task_uses "
                "WHERE task_use_id=:id "
                "AND scope_id=:scope AND activity_id=:activity "
                "AND purpose=:purpose AND round_id IS NOT DISTINCT FROM CAST(:round AS uuid)"
            ),
            {
                "id": use_id,
                "scope": scope,
                "activity": leaf.activity_ref.activity_id,
                "purpose": "detection" if opened else "practice",
                "round": UUID(opened.round_ref.id) if opened else None,
            },
        )
    ).one_or_none()
    if use is None:
        # 练习使用记录在当前活动/轮次范围内不存在。
        raise RequestError(404, "not_found", "找不到此练习。")
    card = QuestionCard.model_validate_json(canonical_json(use.card)) if use.card else None
    try:
        practice.answer.check_card(practice.task_use_ref, card)
    except ValueError as err:
        raise RequestError(422, "invalid_answer", str(err)) from err
    if await db.scalar(
        text(
            "SELECT 1 FROM interaction.submissions WHERE task_use_ref=:use_id AND scope_id=:scope"
        ),
        {"use_id": use_id, "scope": scope},
    ):
        raise RequestError(409, "already_submitted", "这张题卡已提交。")
    if await db.scalar(
        text("SELECT 1 FROM interaction.submissions WHERE submission_id=:id"),
        {"id": practice.submission_id},
    ):
        # 作答编号已被占用，避免重复提交。
        raise RequestError(409, "identity_conflict", "该作答编号已经使用。")
    identity = ref("submission", practice.submission_id)
    event_id = uuid5(acceptance.input_id, "answer-submitted")
    now = datetime.now(UTC)
    assert card is not None
    initial = grade_items(card, use.method_conditions, practice.answer.parts)
    attachments = await bind(conversation, db, principal, scope, practice, photos)
    item = task_facts.SubmissionFact(
        submission_id=practice.submission_id,
        scope_id=scope,
        source_input_ref=acceptance.input_id,
        task_use_ref=use_id,
        activity_id=leaf.activity_ref.activity_id,
        round_id=UUID(opened.round_ref.id) if opened else None,
        answer={
            **practice.answer.model_dump(mode="json"),
            "text": practice.answer.text,
            "program_results": [r.model_dump(mode="json") for r in initial.results],
            "grading_version": 2,
            "review_targets": [dict(v) for v in initial.targets],
            "review_keys": [*initial.review_keys],
            "attachments": attachments,
        },
        help_basis=await help_facts.answer_basis(
            db, scope, use_id, use.source_event_id, "detection" if opened else "practice"
        ),
        adoption_ref=use.adoption_ref,
        accepted_at=now,
        event_ref=event_id,
    )
    event = draft(
        scope,
        task_facts.SUBMITTED,
        identity,
        task_facts.AnswerSubmitted(
            submission_ref=identity,
            task_use_ref=practice.task_use_ref,
            activity_ref=ref("activity", leaf.activity_ref.activity_id, leaf.activity_ref.revision),
            round_ref=opened.round_ref if opened else None,
            plan_ref=ref("detection_plan", opened.plan_ref.plan_id, opened.plan_ref.revision)
            if opened
            else None,
            adoption_ref=Ref(owner="product", type="space_adoption", id=str(use.adoption_ref)),
            help_basis_ref=identity.model_copy(update={"path": "/help_basis"}),
            records=[facts.record(task_facts.SUBMISSION, practice.submission_id, item)],
        ),
        practice.request_id,
    )
    events: list[EventDraft] = []
    position = await history.activity_at(db, scope, leaf.activity_ref.activity_id)
    closure = await teaching_opportunities.closed(
        db, scope, position, acceptance.input_id, event, "completed"
    )
    if closure:
        # 作答完成后可闭环教学机会，追加关闭事件。
        events.append(closure)
    events.append(replace(event, event_id=event_id))
    if opened:
        # 检测轮提交后，按提交原因生成闭轮事件。
        closed, _next = await round_facts.close_payload(
            db,
            opened,
            acceptance.input_id,
            "submitted",
            identity,
            now,
        )
        events.append(
            draft(scope, round_facts.CLOSED, closed.revision_ref, closed, practice.request_id)
        )
    await conversation.append(db, scope, principal, acceptance.request_ref, events)


async def read_final_grade(
    db: AsyncConnection, scope: UUID, submission: UUID
) -> dict[str, JsonValue] | None:
    row = (
        await db.execute(
            text("""
        SELECT f.feedback_id,f.source_event_id,f.feedback->'grading' AS grade,
               COALESCE(f.feedback->'unit_results','[]'::jsonb) AS units
        FROM interaction.submissions s
        JOIN interaction.task_uses u ON u.task_use_id=s.task_use_ref AND u.scope_id=s.scope_id
        JOIN interaction.answer_feedback f USING (submission_id)
        JOIN runtime.executions x ON x.execution_id=f.run_ref AND x.scope_id=s.scope_id
          AND x.input_ref->>'id'=s.source_input_ref::text
              AND x.entry_ref='interaction.submit_answer'
        JOIN runtime.events ev ON ev.event_id=f.source_event_id AND ev.scope_id=s.scope_id
          AND ev.owner_ref->>'id'=f.feedback_id::text
        WHERE s.scope_id=:scope AND s.submission_id=:submission
            AND f.feedback#>>'{grading,version}'='2'

              AND (f.feedback#>>'{grading,state}'='failed'
              OR f.feedback#>'{grading,basis}'=u.instance_ref)
        """),
            {"scope": scope, "submission": submission},
        )
    ).one_or_none()
    return (
        {
            **row.grade,
            "feedback_id": str(row.feedback_id),
            "event_id": str(row.source_event_id),
            "units": [
                {"unit_key": unit["unit_key"], "status": unit["status"]} for unit in row.units
            ],
        }
        if row
        else None
    )


async def complete_mistake(
    conversation: Conversation, db: AsyncConnection, scope: UUID, submission: UUID
) -> None:
    row = (
        await db.execute(
            text("""
        SELECT s.task_use_ref,f.feedback->'unit_results' AS units FROM interaction.submissions s
        JOIN interaction.answer_feedback f USING(submission_id)
        WHERE s.scope_id=:scope AND s.submission_id=:submission AND s.round_id IS NOT NULL
          AND f.feedback#>>'{grading,state}'='ready'
        """),
            {"scope": scope, "submission": submission},
        )
    ).one_or_none()
    if row:
        results = [UnitResult.model_validate(v) for v in row.units]
        if any(r.incorrect_keys for r in results):
            protected = await detection_mistakes.protect_use(
                conversation, db, scope, row.task_use_ref
            )
            await record_mistake(conversation, db, scope, submission, results, protected)
