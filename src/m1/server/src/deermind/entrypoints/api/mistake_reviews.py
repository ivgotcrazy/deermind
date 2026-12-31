"""本人确认与收录进度、课程归属审核。"""

from typing import Annotated
from uuid import UUID

from deermind.entrypoints.api.conversation import bind_page
from deermind.entrypoints.api.courses import reader
from deermind.entrypoints.api.errors import ERRORS
from deermind.entrypoints.api.evaluation import CsrfToken, ExpectedSession, admin_session
from deermind.product.public.mistake_reviews import (
    ConfirmationReceipt,
    ConfirmQuestions,
    ReviewPage,
    ReviewStatus,
    ScopeReview,
    ScopeReviewDecision,
    ScopeReviewDetail,
    WithdrawReview,
)
from fastapi import APIRouter, Depends, Query, Request, Response

student = APIRouter(
    prefix="/api/m1/learning-spaces/{scope_id}/mistakes",
    tags=["interaction"],
    dependencies=[Depends(bind_page)],
)
admin = APIRouter(
    prefix="/api/m1/courses/{course_id}/items/scope-reviews", tags=["course-item-bank"]
)


@student.post("/batches/{batch_id}/confirm", responses=ERRORS, operation_id="mistakes_confirm")
async def confirm(
    request: Request,
    response: Response,
    scope_id: UUID,
    batch_id: UUID,
    command: ConfirmQuestions,
    expected: ExpectedSession = None,
    csrf: CsrfToken = None,
) -> ConfirmationReceipt:
    account = await reader(request, response, expected, csrf, writing=True, student_only=True)
    return await request.app.state.intake.confirm(account, scope_id, batch_id, command)


@student.get("/reviews", responses=ERRORS, operation_id="mistakes_progress")
async def progress(
    request: Request,
    response: Response,
    scope_id: UUID,
    review_id: Annotated[list[UUID] | None, Query(max_length=100)] = None,
    status: ReviewStatus | None = None,
    cursor: UUID | None = None,
    limit: Annotated[int, Query(ge=1, le=100)] = 20,
    expected: ExpectedSession = None,
) -> ReviewPage:
    account = await reader(request, response, expected, student_only=True)
    return await request.app.state.intake.page(
        account, scope_id, status, cursor, 0, limit, review_id
    )


@student.post("/reviews/{review_id}/withdraw", responses=ERRORS, operation_id="mistakes_withdraw")
async def withdraw(
    request: Request,
    response: Response,
    scope_id: UUID,
    review_id: UUID,
    command: WithdrawReview,
    expected: ExpectedSession = None,
    csrf: CsrfToken = None,
) -> ScopeReview:
    account = await reader(request, response, expected, csrf, writing=True, student_only=True)
    return await request.app.state.intake.decide(account, scope_id, review_id, command)


@admin.get("", responses=ERRORS, operation_id="course_list_scope_reviews")
async def reviews(
    request: Request,
    response: Response,
    course_id: UUID,
    status: ReviewStatus | None = None,
    cursor: UUID | None = None,
    offset: Annotated[int, Query(ge=0)] = 0,
    limit: Annotated[int, Query(ge=1, le=100)] = 20,
    expected: ExpectedSession = None,
) -> ReviewPage:
    session = await admin_session(request, response, expected)
    return await request.app.state.intake.page(
        session.account, course_id, status, cursor, offset, limit
    )


@admin.get("/{review_id}", responses=ERRORS, operation_id="course_read_scope_review")
async def detail(
    request: Request,
    response: Response,
    course_id: UUID,
    review_id: UUID,
    expected: ExpectedSession = None,
) -> ScopeReviewDetail:
    await admin_session(request, response, expected)
    return await request.app.state.intake.detail(course_id, review_id)


@admin.post("/{review_id}/decision", responses=ERRORS, operation_id="course_decide_scope_review")
async def decide(
    request: Request,
    response: Response,
    course_id: UUID,
    review_id: UUID,
    command: ScopeReviewDecision,
    expected: ExpectedSession = None,
    csrf: CsrfToken = None,
) -> ScopeReview:
    session = await admin_session(request, response, expected, csrf, writing=True)
    return await request.app.state.intake.decide(session.account, course_id, review_id, command)
