"""面向管理员提供教材版本编辑，并向学生展示其学习空间已采用的教材。"""

from uuid import UUID

from deermind.entrypoints.api.courses import reader
from deermind.entrypoints.api.errors import ERRORS
from deermind.entrypoints.api.materials import material_admin
from deermind.foundation.system.public.errors import RequestError
from deermind.product.public.anchors import AnchorBoard, AnchorCommand
from deermind.product.public.catalog import CourseRow, SaveCourse
from deermind.product.public.material_editions import (
    BookPage,
    Edition,
    EditionCommand,
    EditionInfo,
    EditionListItem,
    EditionUsage,
    MapTask,
    StudentBook,
)
from fastapi import APIRouter, Request, Response

router = APIRouter(prefix="/api/m1", tags=["book-editions"], responses=ERRORS)
BOOK = "/textbooks/{book}/editions"
SPACE = "/learning-spaces/{space_id}/book"


# 按领域查询管理员可选的课程目录。
@router.get("/course-catalog", operation_id="list_course_catalog")
async def courses(
    request: Request, response: Response, domain: UUID | None = None
) -> list[CourseRow]:
    await material_admin(request, response)
    return await request.app.state.course_catalog.courses(domain)


# 以已验证写会话保存课程目录条目。
@router.post("/course-catalog", operation_id="save_catalog_course")
async def save_course(request: Request, response: Response, body: SaveCourse) -> None:
    session = await material_admin(request, response, writing=True)
    await request.app.state.course_catalog.save(session, body)


# 读取指定教材的版本列表。
@router.get(BOOK, operation_id="list_material_editions")
async def listing(
    request: Request, response: Response, book: UUID, include_generation: bool = False
) -> list[EditionListItem]:
    await material_admin(request, response)
    return await request.app.state.material_editions.listing(book, include_generation)


# 管理员按教材读取原页目录。
@router.get(BOOK + "/pages", operation_id="material_edition_pages")
async def pages(request: Request, response: Response, book: UUID) -> list[BookPage]:
    await material_admin(request, response)
    return await request.app.state.material_editions.pages(book)


# 先核对管理员可访问该教材，再返回所选版本的目录。
@router.get(BOOK + "/catalog", operation_id="material_task_catalog")
async def catalog(
    request: Request, response: Response, book: UUID, edition: UUID | None = None
) -> list[MapTask]:
    session = await material_admin(request, response)
    await request.app.state.materials.detail(session, book, None, 1)
    return await request.app.state.material_editions.catalog(book, edition)


# 在所选教材的页集合中定位要渲染的原页。
@router.get(BOOK + "/pages/{page_id}", operation_id="material_page_image", response_class=Response)
async def image(request: Request, response: Response, book: UUID, page_id: UUID) -> Response:
    await material_admin(request, response)
    service = request.app.state.material_editions
    return await page_image(request, await service.pages(book), page_id)


# 读取教材版本的详情，可限定到所选原页。
@router.get(BOOK + "/{edition}", operation_id="read_material_edition")
async def detail(
    request: Request,
    response: Response,
    book: UUID,
    edition: UUID,
    page_id: UUID | None = None,
    original: bool = False,
) -> Edition:
    await material_admin(request, response)
    if original:
        return await request.app.state.material_editions.original(book, edition)
    return await request.app.state.material_editions.detail(book, edition, page_id)


# 核对管理员身份后查询教材版本的采用情况。
@router.get(BOOK + "/{edition}/usage", operation_id="material_edition_usage")
async def usage(
    request: Request, response: Response, book: UUID, edition: UUID
) -> list[EditionUsage]:
    await material_admin(request, response)
    return await request.app.state.material_editions.usage(book, edition)


# 把当前管理员会话交给版本命令以校验并保存变更。
@router.post(BOOK + "/{edition}", operation_id="edit_material_edition")
async def edit(
    request: Request, response: Response, book: UUID, edition: UUID, body: EditionCommand
) -> EditionInfo:
    session = await material_admin(request, response, writing=True)
    return await request.app.state.material_editions.command(
        session,
        book,
        edition,
        body,
        retry=request.app.state.material_assistant.retry_extraction
        if body.action == "retry_extraction"
        else None,
    )


async def reading_material(
    request: Request, response: Response, space_id: UUID
) -> tuple[StudentBook, list[BookPage]]:
    """页面与原图共用空间鉴权及版本核验，完整文件引用只留在服务端。"""
    account = await reader(
        request, response, request.headers.get("x-expected-session"), student_only=True
    )
    work = await request.app.state.course_spaces.workspace(account, space_id)
    snapshot = work.adoption.snapshot
    if snapshot.extraction_id is None:
        raise RequestError(404, "not_found", "该学习空间没有已采用的领域模型。")
    value = await request.app.state.material_editions.for_target(
        work.space.textbook_id,
        work.space.target_id,
        work.space.target_revision,
        snapshot.extraction_id,
        {
            (i.task_ref.object_id, i.task_ref.version)
            for i in snapshot.items
            if i.task_ref is not None
        },
    )
    if value is None:
        raise RequestError(404, "not_found", "该学习空间采用的课程版本没有已发布的教材内容。")
    return value


@router.get(SPACE, operation_id="student_book_edition")
async def student_book(request: Request, response: Response, space_id: UUID) -> StudentBook:
    book, _ = await reading_material(request, response, space_id)
    return book


async def page_image(request: Request, pages: list[BookPage], page_id: UUID) -> Response:
    """按可见页集合查找原页并渲染图片，范围之外返回 404。"""
    page = next((p for p in pages if p.page_id == page_id), None)
    if page is None:
        raise RequestError(404, "not_found", "该页不属于选定教材。")
    data = await request.app.state.render_book_page(page)
    return Response(data, media_type="image/jpeg", headers={"Cache-Control": "private, no-store"})


# 仅允许渲染当前学生固定教材版本的页面。
@router.get(
    SPACE + "/pages/{page_id}", operation_id="student_book_page_image", response_class=Response
)
async def student_page(
    request: Request, response: Response, space_id: UUID, page_id: UUID
) -> Response:
    _, pages = await reading_material(request, response, space_id)
    return await page_image(request, pages, page_id)


@router.get(BOOK + "/{edition}/anchors", operation_id="anchor_board")
async def anchor_board(
    request: Request, response: Response, book: UUID, edition: UUID
) -> AnchorBoard:
    session = await material_admin(request, response)
    return await request.app.state.material_assistant.anchors.board(session, book, edition)


@router.post(BOOK + "/{edition}/anchors", operation_id="manage_anchors")
async def manage_anchors(
    request: Request, response: Response, book: UUID, edition: UUID, body: AnchorCommand
) -> None:
    session = await material_admin(request, response, writing=True)
    await request.app.state.material_assistant.anchors.command(session, book, edition, body)
