"""管理员在课程内核对题目内容、来源和用途关联。"""

from asyncio import to_thread
from base64 import b64encode
from typing import Annotated
from uuid import UUID

from deermind.abstractions.events import FactModel, Ref
from deermind.entrypoints.api.errors import ERRORS
from deermind.entrypoints.api.evaluation import CsrfToken, ExpectedSession, admin_session
from deermind.foundation.system.public.errors import RequestError
from deermind.infrastructure.files.originals import question_crop
from deermind.spaces.domain.item_bank.public import (
    BankCandidates,
    BankCommand,
    BankItemList,
    BankItemView,
    BankReceipt,
    BankStatus,
    CourseBankService,
    ItemPicture,
    OriginKind,
    TextbookIntakeResult,
    TextbookOrigin,
)
from deermind.spaces.domain.public import JsonUuid, QuestionType
from fastapi import APIRouter, Query, Request, Response
from pydantic import Field
from sqlalchemy import text

router = APIRouter(prefix="/api/m1/courses/{course_id}/items", tags=["course-item-bank"])


@router.get("", responses=ERRORS, operation_id="domain_list_course_items")
async def list_items(
    request: Request,
    response: Response,
    course_id: UUID,
    expected: ExpectedSession = None,
    status: BankStatus | None = None,
    source: OriginKind | None = None,
    question_type: QuestionType | None = None,
    task_id: UUID | None = None,
    cursor: UUID | None = None,
    limit: Annotated[int, Query(ge=1, le=100)] = 40,
) -> BankItemList:
    await admin_session(request, response, expected)
    bank: CourseBankService = request.app.state.course_bank
    return await bank.list_items(course_id, status, source, task_id, cursor, limit, question_type)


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


class PictureRegion(FactModel):
    tree_id: JsonUuid
    page_id: JsonUuid
    box: list[Annotated[int, Field(ge=0, le=1000)]] = Field(min_length=4, max_length=4)


async def crop_from_book(request: Request, course_id: UUID, region: PictureRegion) -> str:
    async with request.app.state.database.connect() as db:
        book = await db.scalar(
            text("""
        SELECT e.textbook_id FROM product.material_edition e
        JOIN product.textbook t USING(textbook_id)
        WHERE e.edition_id=:tree AND e.status='published' AND e.kind='tree' AND t.course_id=:course
        """),
            {"tree": region.tree_id, "course": course_id},
        )
    if book:
        pages = await request.app.state.material_editions.pages(book)
        page = next((v for v in pages if v.page_id == region.page_id), None)
        if page:
            raw = await request.app.state.render_book_page(page)
            data = await to_thread(question_crop, raw, region.box)
            if data:
                return b64encode(data).decode()
    raise RequestError(422, "invalid_clip", "请从本课程教材原页选择有效区域。")


@router.post("/crop", responses=ERRORS, operation_id="domain_preview_question_crop")
async def preview_crop(
    request: Request,
    response: Response,
    course_id: UUID,
    body: PictureRegion,
    expected: ExpectedSession = None,
    csrf: CsrfToken = None,
) -> str:
    await admin_session(request, response, expected, csrf, writing=True)
    return await crop_from_book(request, course_id, body)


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
    if body.content and isinstance(body.content.source, TextbookOrigin):
        for pic in body.content.pictures:
            if not isinstance(pic, ItemPicture):
                raise RequestError(422, "invalid_clip", "教材配图必须标明原页和选区。")
            region = PictureRegion(
                tree_id=body.content.source.tree_id, page_id=pic.page_id, box=pic.box
            )
            if pic.jpeg != await crop_from_book(request, course_id, region):
                raise RequestError(422, "invalid_clip", "配图与原件不符，请重新选取。")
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


@router.post("/{item_id}/parse", responses=ERRORS, operation_id="domain_parse_textbook_item")
async def parse_item(
    request: Request,
    response: Response,
    course_id: UUID,
    item_id: UUID,
    revision: Annotated[int, Query(ge=1)],
    expected: ExpectedSession = None,
    csrf: CsrfToken = None,
) -> UUID:
    """只按当前课程与修订发起，返回可追踪的后台执行编号。"""
    session = await admin_session(request, response, expected, csrf, writing=True)
    async with request.app.state.database.begin() as db:
        return UUID(
            str(
                await request.app.state.material_assistant.queue_question(
                    db,
                    course_id,
                    item_id,
                    revision,
                    Ref(owner="product", type="account", id=str(session.account.account_id)),
                )
            )
        )


@router.get("/{item_id}/parse", responses=ERRORS, operation_id="domain_parse_textbook_status")
async def parse_status(
    request: Request,
    response: Response,
    course_id: UUID,
    item_id: UUID,
    expected: ExpectedSession = None,
) -> str:
    await admin_session(request, response, expected)
    return str(await request.app.state.material_assistant.question_status(course_id, item_id))
