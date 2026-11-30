"""首次使用确认：校验本人身份、保存原始决定，再保存确定性条件快照。"""

from uuid import UUID, uuid4

from deermind.abstractions.encoding import canonical_json
from deermind.abstractions.event_reading import EventPartRef
from deermind.abstractions.events import Ref
from deermind.foundation.system.events.query import EventReader
from deermind.foundation.system.events.store import EventStore
from deermind.foundation.system.public.receipts import ReceiptQuery, ReceiptView
from deermind.product.accounts.conditions import derive_conditions
from deermind.product.accounts.save import canonical_actor
from deermind.product.accounts.transactions import (
    append_account_event,
    authorize,
    database_time,
    lock_accounts,
)
from deermind.product.accounts.usage_events import UsageConfirmed, record
from deermind.product.accounts.usage_facts import ConditionsFact, ConfirmationFact
from deermind.product.persistence.receipts import Receipt, claim_request, complete_request
from deermind.product.public.authentication import AuthError, SessionView
from deermind.product.public.notice import TEST_NOTICE, TEST_NOTICE_TEXT, assent_source
from deermind.product.public.usage import (
    ConfirmationResult,
    ConfirmUsageRequest,
    ConfirmUsageResponse,
    UsageView,
)
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncConnection, AsyncEngine


async def current_conditions(connection: AsyncConnection, student: UUID) -> ConditionsFact:
    """读取指定学生已保存的条件修订，供确认或查看时复核基线。"""
    row = (
        (
            await connection.execute(
                text(
                    "SELECT student_id,revision,confirmation_refs,eligibility,"
                    "reasons,updated_at FROM product.usage_conditions WHERE student_id=:id"
                ),
                {"id": student},
            )
        )
        .mappings()
        .one_or_none()
    )
    if row is None:
        # 学生尚无使用条件记录。
        raise AuthError(404, "not_found", "使用确认记录不存在。")
    # PG JSONB中的UUID等由正式DTO解码，不能靠隐式Python类型转换。
    return ConditionsFact.model_validate(dict(row))


class AccountUsage:
    """根据当前会话区分学生和代为确认的管理员，在账号事务内保存决定。"""

    def __init__(self, engine: AsyncEngine, store: EventStore, reader: EventReader) -> None:
        self.engine, self.store, self.reader = engine, store, reader

    async def view(self, session: SessionView) -> UsageView:
        """读取当前学生的告知版本、资格缺口及可提交的决定。"""
        if session.account.role != "student":
            # 学生视角入口，非学生无权查看。
            raise AuthError(403, "forbidden", "此入口只显示本人的使用确认。")
        async with self.engine.connect() as connection:
            condition = await current_conditions(connection, session.account.account_id)
        return UsageView.model_validate(
            {
                "student_id": condition.student_id,
                "revision": condition.revision,
                "notice_ref": TEST_NOTICE,
                "notice_text": TEST_NOTICE_TEXT,
                "source_ref": assent_source(str(condition.student_id), condition.revision),
                "allowed": condition.eligibility == "allowed",
                "gaps": [r.model_dump() for r in condition.reasons],
                "can_confirm": any(r.path == "student_assent" for r in condition.reasons),
            }
        )

    async def confirm(
        self, session: SessionView, body: ConfirmUsageRequest
    ) -> ConfirmUsageResponse:
        """在会话允许的范围内提交确认，保存原始决定及其条件推导结果。"""
        decision = body.confirmation
        student = decision.student_id
        actor = Ref(owner="product", type="account", id=str(session.account.account_id))
        is_student = session.account.role == "student"
        if is_student and (
            student != session.account.account_id or decision.kind != "student_assent"
        ):
            # 学生只能为本人提交本人同意。
            raise AuthError(403, "forbidden", "只能确认本人的使用意愿。")
        if decision.notice_ref != TEST_NOTICE:
            # 告知文案版本已变，需重新查看后再确认。
            raise AuthError(409, "notice_changed", "告知内容已变化，请重新查看。")
        if is_student and (
            decision.source_ref != assent_source(str(student), body.expected_revision)
            or decision.occurred_at is not None
            or decision.decision == "pending"
        ):
            # 学生确认必须来自本人页面，且不能自带时间或保持待定。
            raise AuthError(400, "invalid_request", "请通过本人的确认页面提交。")
        async with self.engine.begin() as connection:
            receipt = await claim_request(
                connection,
                principal_id=canonical_actor(actor),
                action="record_usage_confirmation",
                scope_id=str(student),
                request_id=str(body.request_id),
                normalized_input=body.model_dump(mode="json"),
            )
            await lock_accounts(connection, {student, session.account.account_id})
            await authorize(connection, session, admin=not is_student)
            if receipt.result_ref is None:
                # 回执未落结果，才进入本次写入；已落结果走幂等重放。
                condition = await current_conditions(connection, student)
                if condition.revision != body.expected_revision:
                    # 条件版本与请求期望不符，乐观锁冲突。
                    raise AuthError(409, "revision_conflict", "确认条件已变化，请刷新后重试。")
                now = await database_time(connection)
                if decision.occurred_at is not None and (
                    decision.occurred_at.tzinfo is None or decision.occurred_at > now
                ):
                    # 自带时间须带时区且不得晚于当前库时间。
                    raise AuthError(400, "invalid_request", "核实时间必须明确且不能晚于现在。")
                confirmations: list[ConfirmationFact] = []
                rows = (
                    await connection.execute(
                        text(
                            "SELECT DISTINCT ON (kind) confirmation_id,student_id,kind, "
                            "notice_ref,decision,"
                            "source_ref,actor_ref,occurred_at,created_at "
                            "FROM product.usage_confirmations "
                            "WHERE student_id=:id AND notice_ref=CAST(:notice AS jsonb) "
                            "ORDER BY kind,created_at DESC,confirmation_id DESC"
                        ),
                        {"id": student, "notice": TEST_NOTICE.model_dump_json()},
                    )
                ).mappings()
                for row in rows:
                    fact = ConfirmationFact.model_validate(dict(row))
                    if fact.kind == decision.kind and fact.decision == "accepted":
                        # 同类同意已存在，重复确认被拒绝。
                        raise AuthError(
                            409, "already_confirmed", "此项已确认；本轮不提供撤回流程。"
                        )
                    if fact.kind != decision.kind:
                        # 保留其他类型的历史确认，供条件推导汇总。
                        confirmations.append(fact)
                confirmation = ConfirmationFact(
                    confirmation_id=uuid4(),
                    student_id=student,
                    kind=decision.kind,
                    notice_ref=TEST_NOTICE,
                    decision=decision.decision,
                    source_ref=decision.source_ref,
                    actor_ref=actor,
                    occurred_at=now if is_student else decision.occurred_at,
                    created_at=now,
                )
                confirmations.append(confirmation)
                verified = bool(
                    await connection.scalar(
                        text(
                            "SELECT EXISTS(SELECT 1 FROM product.student_guardian_relations r "
                            "WHERE student_id=:id AND relation_state='active' AND NOT EXISTS "
                            "(SELECT 1 FROM product.student_guardian_relations n "
                            "WHERE n.previous_relation_id=r.relation_id))"
                        ),
                        {"id": student},
                    )
                )
                updated = derive_conditions(
                    student_id=student,
                    revision=condition.revision + 1,
                    now=now,
                    notice_ref=TEST_NOTICE,
                    guardian_verified=verified,
                    confirmations=confirmations,
                )
                payload = UsageConfirmed(
                    student_id=student,
                    confirmation_ref=Ref(
                        owner="product",
                        type="usage_confirmation",
                        id=str(confirmation.confirmation_id),
                    ),
                    usage_conditions_ref=Ref(
                        owner="product",
                        type="usage_conditions",
                        id=str(student),
                        revision=updated.revision,
                    ),
                    notice_text=TEST_NOTICE_TEXT,
                    records=[
                        record("confirmation", "product.usage_confirmations", confirmation),
                        record("conditions", "product.usage_conditions", updated),
                    ],
                )
                event_id = await append_account_event(
                    connection,
                    self.store,
                    actor=actor,
                    account=student,
                    event_type="UsageConfirmationRecorded",
                    schema_version=2,
                    payload=payload,
                    request_id=str(body.request_id),
                    receipt_id=receipt.request_ref,
                )
                receipt = await complete_request(
                    connection, receipt, Ref(owner="runtime", type="event", id=str(event_id))
                )
        return await self._saved_result(student, receipt)

    async def read_receipt(
        self, principal: UUID, session: UUID, query: ReceiptQuery
    ) -> ReceiptView[ConfirmationResult]:
        """仅本人原请求；每次重新授权，不读取当前条件冒充原请求结果。"""
        if query.resource_id != principal:
            # 只能读取本人账号下的请求。
            raise AuthError(404, "not_found", "没有可读取的请求。")
        try:
            request_id = str(UUID(query.request_id))
        except ValueError as error:
            raise AuthError(400, "invalid_request", "请求编号不正确。") from error
        async with self.engine.connect() as connection:
            role = await connection.scalar(
                text(
                    "SELECT a.role FROM product.auth_sessions s "
                    "JOIN product.accounts a USING(account_id) "
                    "JOIN product.credentials c USING(account_id) "
                    "WHERE s.session_id=:session AND a.account_id=:account "
                    "AND a.status='active' AND s.revoked_at IS NULL "
                    "AND s.expires_at>clock_timestamp() "
                    "AND s.credential_revision=c.credential_revision"
                ),
                {"session": session, "account": principal},
            )
            if role != "student":
                # 会话对应账号非学生，不暴露该请求。
                raise AuthError(404, "not_found", "没有可读取的请求。")
            row = (
                (
                    await connection.execute(
                        text(
                            "SELECT request_ref,state,result_ref FROM product.command_receipt "
                            "WHERE principal_id=:principal AND action='record_usage_confirmation' "
                            "AND scope_id=:scope AND request_id=:request"
                        ),
                        {
                            "principal": canonical_actor(
                                Ref(owner="product", type="account", id=str(principal))
                            ),
                            "scope": str(query.resource_id),
                            "request": request_id,
                        },
                    )
                )
                .mappings()
                .one_or_none()
            )
        if row is None:
            return ReceiptView(receipt_state="not_found")
        if row["state"] != "completed" or row["result_ref"] is None:
            # 同步确认回执必须已提交并带结果引用。
            raise RuntimeError("Incomplete synchronous confirmation receipt")
        receipt = Receipt(row["request_ref"], Ref.model_validate(row["result_ref"]))
        original = await self._saved_result(query.resource_id, receipt)
        return ReceiptView(
            receipt_state="completed",
            receipt_ref=receipt.request_ref,
            business_state="completed",
            result=original.result,
            result_refs=[original.result.confirmation_ref],
        )

    async def _saved_result(self, student: UUID, receipt: Receipt) -> ConfirmUsageResponse:
        if receipt.result_ref is None:
            raise RuntimeError("Confirmation receipt has no result")
        # 重复提交读取原事件的快照，不把后来变化的条件伪装为原请求结果。
        identity = UUID(receipt.result_ref.id)
        try:
            facts = await self.reader.read_facts(
                "account",
                student,
                identity,
                refs=[
                    EventPartRef(event_id=identity, record_id=key, path="")
                    for key in ("conditions", "confirmation")
                ],
                expected_event_type="UsageConfirmationRecorded",
                schema_version=2,
                correlation_id=receipt.request_ref,
            )
        except LookupError as error:
            # 原事件或事实记录已不可读。
            raise AuthError(404, "not_found", "没有可读取的请求结果。") from error
        items = facts["items"]
        if not isinstance(items, list) or len(items) != 2:
            raise RuntimeError("Invalid confirmation fact result")
        first, second = items
        if not isinstance(first, dict) or not isinstance(second, dict):
            raise RuntimeError("Invalid confirmation fact shape")
        saved = ConditionsFact.model_validate_json(canonical_json(first["content"]))
        original = ConfirmationFact.model_validate_json(canonical_json(second["content"]))
        return ConfirmUsageResponse(
            request_ref=receipt.request_ref,
            result=ConfirmationResult.model_validate(
                {
                    "confirmation_ref": Ref(
                        owner="product", type="usage_confirmation", id=str(original.confirmation_id)
                    ),
                    "conditions_revision": saved.revision,
                    "allowed": saved.eligibility == "allowed",
                    "gaps": [r.model_dump() for r in saved.reasons],
                }
            ),
        )
