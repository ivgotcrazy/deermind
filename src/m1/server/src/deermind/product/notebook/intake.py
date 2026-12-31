"""逐题确认、归属审批与撤回。各题单独提交，重发不重复收录。"""

from hashlib import sha256
from typing import Any, Literal, Protocol
from uuid import UUID, uuid5

from deermind.abstractions.encoding import canonical_json
from deermind.foundation.system.public.errors import RequestError
from deermind.product.learning.course_spaces import CourseSpaces
from deermind.product.notebook.public import RecognitionCandidateRef
from deermind.product.notebook.service import lock_candidate, mark_confirmed
from deermind.product.public.authentication import AccountView
from deermind.product.public.mistake_reviews import (
    ConfirmationReceipt,
    ConfirmQuestions,
    MistakeConfirmationResult,
    ReviewPage,
    ReviewStatus,
    ScopeReview,
    ScopeReviewDecision,
    ScopeReviewDetail,
    WithdrawReview,
)
from deermind.spaces.domain.item_bank.public import CleanQuestion, NotebookBank, NotebookItem
from sqlalchemy import Row, text
from sqlalchemy.ext.asyncio import AsyncConnection


class UploadPort(Protocol):
    async def available(self, db: AsyncConnection, scope: UUID) -> None: ...
    async def sequence(self, db: AsyncConnection, scope: UUID) -> int: ...
    async def record(
        self,
        db: AsyncConnection,
        scope: UUID,
        actor: UUID,
        request: UUID,
        source: UUID,
        seq: int,
        state: Literal["pending", "rejected", "withdrawn", "expired"],
    ) -> None: ...
    async def admit(
        self,
        db: AsyncConnection,
        scope: UUID,
        course: UUID,
        actor: UUID,
        request: UUID,
        source: UUID,
        seq: int,
        item: NotebookItem,
        approved: bool,
    ) -> tuple[UUID, bool, bool] | None: ...


def conflict() -> RequestError:
    return RequestError(409, "revision_conflict", "内容或审核状态已变化，请刷新后重试。")


def digest(value: str) -> str:
    return sha256(value.encode()).hexdigest()


def summary(row: Row[Any], admin: bool) -> ScopeReview:
    return ScopeReview(
        review_id=row.review_id,
        revision=1 if row.status == "pending" else 2,
        status=row.status,
        title=row.title,
        created_at=row.created_at,
        reason=row.reason,
        entry_id=None if admin else row.entry_id,
        display_changed=row.display_changed,
        item_id=row.item_id if admin else None,
    )


async def review(
    db: AsyncConnection, course: UUID, identity: UUID, *, lock: bool = False
) -> Row[Any]:
    row = (
        await db.execute(
            text(
                "SELECT * FROM product.mistake_reviews WHERE course_id=:course AND review_id=:id"
                + (" FOR UPDATE" if lock else "")
            ),
            {"course": course, "id": identity},
        )
    ).one_or_none()
    if row is None:
        raise RequestError(404, "not_found", "找不到这条审核申请。")
    return row


async def receipt(db: AsyncConnection, scope: UUID, request: UUID, key: str) -> str | None:
    params = {"scope": scope, "id": request, "key": key}
    await db.execute(
        text("""
        INSERT INTO product.mistake_receipts(scope_id,request_id,digest)
        VALUES (:scope,:id,:key) ON CONFLICT DO NOTHING
    """),
        params,
    )
    row = (
        await db.execute(
            text("""
        SELECT digest,response FROM product.mistake_receipts
        WHERE scope_id=:scope AND request_id=:id FOR UPDATE
    """),
            params,
        )
    ).one()
    if row.digest != key:
        raise conflict()
    return canonical_json(row.response) if row.response else None


async def save(db: AsyncConnection, scope: UUID, request: UUID, response: str) -> None:
    await db.execute(
        text("""
        UPDATE product.mistake_receipts SET response=CAST(:response AS jsonb)
        WHERE scope_id=:scope AND request_id=:id AND response IS NULL
    """),
        {"scope": scope, "id": request, "response": response},
    )


class Intake:
    def __init__(
        self, spaces: CourseSpaces, bank: NotebookBank[AsyncConnection], uploads: UploadPort
    ) -> None:
        self.spaces = spaces
        self.bank = bank
        self.uploads = uploads

    async def student(
        self, db: AsyncConnection, account: AccountView, scope: UUID, *, lock: bool = True
    ) -> tuple[UUID, UUID]:
        space = await self.spaces.row(db, scope, lock=lock)
        self.spaces.authorize(account, space)
        adopted = await self.spaces.fixed_adoption(db, scope, space.current_adoption_ref)
        course = adopted.snapshot.course_id
        if account.role != "student" or course is None:
            raise RequestError(404, "not_found", "找不到学习空间。")
        await self.uploads.available(db, scope)
        return course, space.current_adoption_ref

    async def confirm(
        self, account: AccountView, scope: UUID, batch: UUID, command: ConfirmQuestions
    ) -> ConfirmationReceipt:
        key = digest(str(batch) + command.model_dump_json())
        async with self.spaces.engine.begin() as db:
            course, adoption = await self.student(db, account, scope)
            saved = await receipt(db, scope, command.request_id, key)
            if saved:
                return ConfirmationReceipt.model_validate_json(saved)
        results: list[MistakeConfirmationResult] = []
        for candidate in command.selected:
            try:
                async with self.spaces.engine.begin() as db:
                    await self.bank.protect_course(db, course)
                    if (course, adoption) != await self.student(db, account, scope):
                        raise conflict()
                    result = await self.one(db, account, scope, course, adoption, batch, candidate)
            except RequestError as exc:
                if exc.status not in {409, 422} or exc.code == "interaction_busy":
                    raise
                result = MistakeConfirmationResult(
                    **candidate.model_dump(), status="failed", reason=exc.message
                )
            results.append(result)
        response = ConfirmationReceipt(request_id=command.request_id, results=results)
        async with self.spaces.engine.begin() as db:
            await self.student(db, account, scope)
            saved = await receipt(db, scope, command.request_id, key)
            if saved:
                return ConfirmationReceipt.model_validate_json(saved)
            await save(db, scope, command.request_id, response.model_dump_json())
        return response

    async def one(
        self,
        db: AsyncConnection,
        account: AccountView,
        scope: UUID,
        course: UUID,
        adoption: UUID,
        batch: UUID,
        candidate: RecognitionCandidateRef,
    ) -> MistakeConfirmationResult:
        actor = account.account_id
        key = digest(str(actor) + str(batch) + candidate.model_dump_json())
        source = uuid5(scope, key)
        saved = await receipt(db, scope, source, key)
        if saved:
            return MistakeConfirmationResult.model_validate_json(saved)
        candidate_data = await lock_candidate(
            db,
            account=account,
            scope=scope,
            course=course,
            adoption=adoption,
            batch_id=batch,
            candidate=candidate,
        )
        if candidate_data.scope_decision == "outside":
            raise RequestError(422, "outside_course", "这道题超出当前课程范围。")
        try:
            question = candidate_data.clean()
        except ValueError as exc:
            raise RequestError(
                422, "incomplete_question", "题面不完整，请先补充或重新框选。"
            ) from exc
        seq = await self.uploads.sequence(db, scope)
        if candidate_data.scope_decision == "uncertain":
            await self.uploads.record(db, scope, actor, source, source, seq, "pending")
            await db.execute(
                text("""
                INSERT INTO product.mistake_reviews
                    (review_id,course_id,scope_id,adoption_id,origin_seq,title,question,basis)
                VALUES (:id,:course,:scope,:adoption,:seq,:title,CAST(:question AS jsonb),:basis)
            """),
                {
                    "id": source,
                    "course": course,
                    "scope": scope,
                    "adoption": adoption,
                    "seq": seq,
                    "title": question.title,
                    "question": question.model_dump_json(),
                    "basis": candidate_data.reason,
                },
            )
            result = MistakeConfirmationResult(
                **candidate.model_dump(),
                status="pending",
                review_id=source,
                reason="已提交课程归属审核。",
            )
        else:
            accepted = await self.collect(
                db, scope, course, actor, source, source, seq, question, False
            )
            if not accepted:
                raise conflict()
            _, entry, added, changed = accepted
            result = MistakeConfirmationResult(
                **candidate.model_dump(),
                status="added" if added else "existing",
                entry_id=entry,
                display_changed=changed,
            )
        await mark_confirmed(db, batch, candidate)
        await save(db, scope, source, result.model_dump_json())
        return result

    async def collect(
        self,
        db: AsyncConnection,
        scope: UUID,
        course: UUID,
        actor: UUID,
        request: UUID,
        source: UUID,
        seq: int,
        question: CleanQuestion,
        approved: bool,
    ) -> tuple[UUID, UUID, bool, bool] | None:
        result = None

        async def admit(item: NotebookItem) -> bool:
            nonlocal result
            saved = await self.uploads.admit(
                db, scope, course, actor, request, source, seq, item, approved
            )
            if saved is None:
                return False
            result = (item.item_id, *saved)
            return True

        await self.bank.admit_upload(db, course, question, source, admit=admit)
        return result

    async def page(
        self,
        account: AccountView,
        identity: UUID,
        status: ReviewStatus | None,
        cursor: UUID | None,
        offset: int,
        limit: int,
        review_ids: list[UUID] | None = None,
    ) -> ReviewPage:
        admin = account.role == "admin"
        async with self.spaces.engine.begin() as db:
            if not admin:
                await self.student(db, account, identity)
            column = "course_id" if admin else "scope_id"
            params: dict[str, object] = {
                "id": identity,
                "status": status,
                "offset": offset,
                "limit": limit + 1,
            }
            where = f" FROM product.mistake_reviews WHERE {column}=:id"
            if review_ids is not None:
                where += " AND review_id=ANY(CAST(:reviews AS uuid[]))"
                params["reviews"] = review_ids
            selected = where + " AND (CAST(:status AS text) IS NULL OR status=:status)"
            if cursor:
                position = await db.scalar(
                    text(
                        "SELECT n FROM (SELECT review_id,row_number() OVER "
                        "(ORDER BY created_at DESC,review_id) AS n"
                        + selected
                        + ") AS page WHERE review_id=:cursor"
                    ),
                    {**params, "cursor": cursor},
                )
                if position is None:
                    raise conflict()
                params["offset"] = position
            rows = (
                await db.execute(
                    text(
                        "SELECT review_id,title,status,created_at,reason,"
                        "entry_id,item_id,display_changed"
                        + selected
                        + " ORDER BY created_at DESC,review_id OFFSET :offset LIMIT :limit"
                    ),
                    params,
                )
            ).all()
            counts = (
                await db.execute(
                    text(
                        "SELECT count(*) FILTER (WHERE status='pending') AS pending,"
                        "count(*) FILTER (WHERE CAST(:status AS text) IS NULL "
                        "OR status=:status) AS total" + where
                    ),
                    params,
                )
            ).one()
            return ReviewPage(
                items=[summary(r, admin) for r in rows[:limit]],
                next_cursor=rows[limit - 1].review_id if len(rows) > limit else None,
                pending_count=counts.pending,
                total=counts.total,
            )

    async def detail(self, course: UUID, identity: UUID) -> ScopeReviewDetail:
        async with self.spaces.engine.connect() as db:
            row = await review(db, course, identity)
            question = (
                CleanQuestion.model_validate_json(canonical_json(row.question))
                if row.question
                else None
            )
            return ScopeReviewDetail(
                **summary(row, True).model_dump(),
                card=question.card if question else None,
                basis=row.basis,
            )

    async def decide(
        self, account: AccountView, owner: UUID, identity: UUID, command: WithdrawReview
    ) -> ScopeReview:
        admin = isinstance(command, ScopeReviewDecision)
        if admin != (account.role == "admin"):
            raise RequestError(403, "forbidden", "当前身份无法处理该申请。")
        actor = account.account_id
        request = command.request_id
        key = digest(str(actor) + command.model_dump_json())
        async with self.spaces.engine.begin() as db:
            course = owner if admin else (await self.student(db, account, owner, lock=False))[0]
            before = await review(db, course, identity)
            scope = before.scope_id
            if not admin and scope != owner:
                raise RequestError(404, "not_found", "找不到这条审核申请。")
            await self.bank.protect_course(db, course)
            current = await db.scalar(
                text(
                    "SELECT current_adoption_ref FROM product.learning_space "
                    "WHERE space_id=:scope FOR UPDATE"
                ),
                {"scope": scope},
            )
            row = await review(db, course, identity, lock=True)
            if row.request_id == request and row.decision_digest == key:
                return summary(row, admin)
            if row.status != "pending" or command.revision != 1:
                raise conflict()
            reason = ""
            entry = item = None
            changed = False
            state: ReviewStatus
            if current != row.adoption_id:
                state, reason = "expired", "课程已变化，请重新上传。"
            elif isinstance(command, ScopeReviewDecision):
                if command.decision == "reject":
                    state, reason = "rejected", command.reason.strip()
                else:
                    await self.uploads.available(db, scope)
                    question = CleanQuestion.model_validate_json(canonical_json(row.question))
                    saved = await self.collect(
                        db, scope, course, actor, request, identity, row.origin_seq, question, True
                    )
                    if saved:
                        item, entry, _, changed = saved
                        state = "approved"
                    else:
                        state, reason = "expired", "原题已移出，请重新上传。"
            else:
                await self.uploads.available(db, scope)
                state = "withdrawn"
            if state != "approved" and current:
                await self.uploads.record(
                    db, scope, actor, request, identity, row.origin_seq, state
                )
            updated = (
                await db.execute(
                    text("""
                UPDATE product.mistake_reviews SET status=:state,reason=:reason,question=NULL,
                    request_id=:request,decision_digest=:key,item_id=:item,entry_id=:entry,
                    display_changed=:changed WHERE review_id=:id RETURNING *
            """),
                    {
                        "state": state,
                        "reason": reason,
                        "request": request,
                        "key": key,
                        "item": item,
                        "entry": entry,
                        "changed": changed,
                        "id": identity,
                    },
                )
            ).one()
            return summary(updated, admin)
