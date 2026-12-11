"""管理员在课程内核对题目内容、来源和用途关联。"""

from typing import Annotated
from uuid import UUID

from deermind.entrypoints.api.errors import ERRORS
from deermind.entrypoints.api.evaluation import CsrfToken, ExpectedSession, admin_session
from deermind.spaces.domain.item_bank.public import (
    BankCandidates,
    BankCommand,
    BankItemList,
    BankItemView,
    BankReceipt,
    BankStatus,
    CourseBankService,
    OriginKind,
    TextbookIntakeResult,
)
from fastapi import APIRouter, Query, Request, Response

router = APIRouter(prefix="/api/m1/courses/{course_id}/items", tags=["course-item-bank"])


@router.get("", responses=ERRORS, operation_id="domain_list_course_items")
async def list_items(
    request: Request,
    response: Response,
    course_id: UUID,
    expected: ExpectedSession = None,
    status: BankStatus | None = None,
    source: OriginKind | None = None,
    task_id: UUID | None = None,
    cursor: UUID | None = None,
    limit: Annotated[int, Query(ge=1, le=100)] = 40,
) -> BankItemList:
    await admin_session(request, response, expected)
    bank: CourseBankService = request.app.state.course_bank
    return await bank.list_items(course_id, status, source, task_id, cursor, limit)


@router.post("/textbook-intake", responses=ERRORS, operation_id="domain_collect_textbook_items")
async def collect_textbook_items(
    request: Request,
    response: Response,
    course_id: UUID,
    tree_id: UUID,
    expected: ExpectedSession = None,
    csrf: CsrfToken = None,
) -> TextbookIntakeResult:
    """补收本课程已发布教材版中的原题，重复执行保留已有题的版本及审核决定。"""
    session = await admin_session(request, response, expected, csrf, writing=True)
    bank: CourseBankService = request.app.state.course_bank
    return await bank.backfill_textbook(course_id, session.account.account_id, tree_id)


@router.get(
    "/textbook-candidates", responses=ERRORS, operation_id="domain_list_textbook_item_candidates"
)
async def textbook_candidates(
    request: Request,
    response: Response,
    course_id: UUID,
    tree_id: UUID,
    expected: ExpectedSession = None,
) -> BankCandidates:
    await admin_session(request, response, expected)
    bank: CourseBankService = request.app.state.course_bank
    return await bank.textbook_candidates(course_id, tree_id)


@router.get(
    "/generated-candidates", responses=ERRORS, operation_id="domain_list_generated_item_candidates"
)
async def generated_candidates(
    request: Request,
    response: Response,
    course_id: UUID,
    expected: ExpectedSession = None,
) -> BankCandidates:
    await admin_session(request, response, expected)
    bank: CourseBankService = request.app.state.course_bank
    return await bank.generated_candidates(course_id)


@router.post("/commands", responses=ERRORS, operation_id="domain_manage_course_item")
async def save_item(
    request: Request,
    response: Response,
    course_id: UUID,
    body: BankCommand,
    expected: ExpectedSession = None,
    csrf: CsrfToken = None,
) -> BankReceipt:
    session = await admin_session(request, response, expected, csrf, writing=True)
    bank: CourseBankService = request.app.state.course_bank
    return await bank.save(course_id, session.account.account_id, body)


@router.get("/{item_id}", responses=ERRORS, operation_id="domain_read_course_item")
async def read_item(
    request: Request,
    response: Response,
    course_id: UUID,
    item_id: UUID,
    version: Annotated[int | None, Query(ge=1)] = None,
    expected: ExpectedSession = None,
) -> BankItemView:
    await admin_session(request, response, expected)
    bank: CourseBankService = request.app.state.course_bank
    return await bank.read(course_id, item_id, version)
