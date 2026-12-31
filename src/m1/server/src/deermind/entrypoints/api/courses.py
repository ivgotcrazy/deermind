"""为管理员提供课程核验与确认，为获授权账号提供学习空间查询。"""

from datetime import UTC, date, datetime, time, timedelta, timezone
from secrets import compare_digest
from typing import Annotated
from uuid import UUID

from deermind.abstractions.event_reading import EventFilter
from deermind.entrypoints.api.auth import access
from deermind.entrypoints.api.errors import ERRORS
from deermind.entrypoints.api.evaluation import CsrfToken, ExpectedSession, admin_session
from deermind.foundation.system.public.errors import RequestError
from deermind.product.public.authentication import AccountView
from deermind.product.public.courses import (
    AdoptionView,
    ApplicationHead,
    BadgeReceipt,
    CourseApplyReceipt,
    CourseApplyService,
    CourseCheckCommand,
    CourseCheckReceipt,
    CourseCheckService,
    CourseConfirmCommand,
    CourseOptions,
    DeferredRetest,
    DeferRetest,
    LearningGrowth,
    LearningSpaceService,
    ShowBadges,
    SpaceChapterContent,
    SpaceCommand,
    SpaceGoalView,
    SpaceList,
    SpaceReceipt,
    SpaceWorkspace,
)
from fastapi import APIRouter, Query, Request, Response
from pydantic import JsonValue

router = APIRouter(prefix="/api/m1", tags=["courses-and-spaces"])
Page = Annotated[int, Query(ge=1, le=100)]
Cursor = Annotated[str | None, Query(max_length=128)]


async def reader(
    request: Request,
    response: Response,
    expected: str | None,
    csrf: str | None = None,
    *,
    writing: bool = False,
    student_only: bool = False,
) -> AccountView:
    """核对预期会话、写入 CSRF 和可选的学生角色，返回获准账号。"""
    auth, settings = access(request, writing=writing)
    session = await auth.session(request.cookies.get(settings.cookie_name), expected)
    if expected is None or (
        writing and (csrf is None or not compare_digest(csrf.encode(), session.csrf_token.encode()))
    ):
        # 缺会话标识，或写操作缺/不符 CSRF，拒绝访问。
        raise RequestError(403, "forbidden", "请刷新登录后再试。")
    account = session.account
    if student_only and account.role != "student":
        # 仅限学生的入口拒绝管理员。
        raise RequestError(403, "forbidden", "请使用学生账号。")
    if account.role == "student" and account.usage_gaps:
        # 学生存在未通过的使用缺口，暂不可进入学习。
        raise RequestError(403, "usage_not_ready", "请先完成使用确认。")
    response.headers["Cache-Control"] = "no-store"
    return account


# 管理员读取指定教材与目标对应的当前课程。
@router.get(
    "/course-applications/current",
    response_model=ApplicationHead,
    responses=ERRORS,
    operation_id="product_course_head",
)
async def current_course(
    request: Request,
    response: Response,
    textbook_id: UUID,
    target_id: UUID,
    expected: ExpectedSession = None,
) -> ApplicationHead:
    await admin_session(request, response, expected)
    checks: CourseCheckService = request.app.state.course_checks
    return await checks.head(textbook_id, target_id)


# 将当前管理员身份绑定到课程检查请求。
@router.post(
    "/course-applications/checks",
    response_model=CourseCheckReceipt,
    responses=ERRORS,
    operation_id="product_check_course",
)
async def check_course(
    request: Request,
    response: Response,
    body: CourseCheckCommand,
    expected: ExpectedSession = None,
    csrf: CsrfToken = None,
) -> CourseCheckReceipt:
    session = await admin_session(request, response, expected, csrf, writing=True)
    service: CourseCheckService = request.app.state.course_checks
    return await service.check(session.account.account_id, body)


# 管理员依据命令引用确认课程采用。
@router.post(
    "/course-applications/confirmations",
    response_model=CourseApplyReceipt,
    responses=ERRORS,
    operation_id="product_confirm_course",
)
async def confirm_course(
    request: Request,
    response: Response,
    body: CourseConfirmCommand,
    expected: ExpectedSession = None,
    csrf: CsrfToken = None,
) -> CourseApplyReceipt:
    session = await admin_session(request, response, expected, csrf, writing=True)
    service: CourseApplyService = request.app.state.course_applications
    return await service.confirm(session.account.account_id, body)


# 学生按领域分页读取可选课程。
@router.get(
    "/course-options",
    response_model=CourseOptions,
    responses=ERRORS,
    operation_id="product_courses",
)
async def course_options(
    request: Request,
    response: Response,
    domain_id: UUID | None = None,
    cursor: Cursor = None,
    limit: Page = 50,
    expected: ExpectedSession = None,
) -> CourseOptions:
    account = await reader(request, response, expected, student_only=True)
    service: LearningSpaceService = request.app.state.course_spaces
    return await service.options(account, domain_id, cursor, limit)


# 使用学生自己的身份开启学习空间。
@router.post(
    "/learning-spaces/open",
    response_model=SpaceReceipt,
    responses=ERRORS,
    operation_id="product_open_space",
)
async def open_space(
    request: Request,
    response: Response,
    body: SpaceCommand,
    expected: ExpectedSession = None,
    csrf: CsrfToken = None,
) -> SpaceReceipt:
    account = await reader(request, response, expected, csrf, writing=True, student_only=True)
    service: LearningSpaceService = request.app.state.course_spaces
    return await service.open(account, body)


# 按会话身份和筛选条件查询获准空间。
@router.get(
    "/learning-spaces",
    response_model=SpaceList,
    responses=ERRORS,
    operation_id="product_list_spaces",
)
async def list_spaces(
    request: Request,
    response: Response,
    student_id: UUID | None = None,
    textbook_id: UUID | None = None,
    target_id: UUID | None = None,
    keyword: Annotated[str, Query(max_length=160)] = "",
    space_id: UUID | None = None,
    student_name: Annotated[str, Query(max_length=160)] = "",
    cursor: Cursor = None,
    limit: Page = 50,
    expected: ExpectedSession = None,
) -> SpaceList:
    account = await reader(request, response, expected)
    service: LearningSpaceService = request.app.state.course_spaces
    return await service.list_spaces(
        account,
        student_id,
        textbook_id,
        target_id,
        student_name.strip(),
        cursor,
        limit,
        keyword=keyword.strip(),
        space_id=space_id,
    )


# 在获准学习空间读取当前课程采用。
@router.get(
    "/learning-spaces/{space_id}",
    response_model=AdoptionView,
    responses=ERRORS,
    operation_id="product_space_adoption",
)
async def space_adoption(
    request: Request,
    response: Response,
    space_id: UUID,
    expected: ExpectedSession = None,
) -> AdoptionView:
    account = await reader(request, response, expected)
    service: LearningSpaceService = request.app.state.course_spaces
    return await service.current_adoption(account, space_id)


# 学生工作区使用自己的空间及采用版本。
@router.get(
    "/learning-spaces/{space_id}/workspace",
    response_model=SpaceWorkspace,
    responses=ERRORS,
    operation_id="product_read_space_workspace",
)
async def space_workspace(
    request: Request,
    response: Response,
    space_id: UUID,
    expected: ExpectedSession = None,
) -> SpaceWorkspace:
    account = await reader(request, response, expected, student_only=True)
    service: LearningSpaceService = request.app.state.course_spaces
    return await service.workspace(account, space_id)


@router.get(
    "/learning-spaces/{space_id}/growth", responses=ERRORS, operation_id="product_learning_growth"
)
async def learning_growth(
    request: Request,
    response: Response,
    space_id: UUID,
    month: Annotated[str | None, Query(pattern=r"^[0-9]{4}-(0[1-9]|1[0-2])$")] = None,
    expected: ExpectedSession = None,
) -> LearningGrowth:
    account = await reader(request, response, expected, student_only=True)
    service: LearningSpaceService = request.app.state.course_spaces
    return await service.growth(account, space_id, month)


@router.post(
    "/learning-spaces/{space_id}/badge-notices",
    responses=ERRORS,
    operation_id="product_show_badges",
)
async def show_badges(
    request: Request,
    response: Response,
    space_id: UUID,
    body: ShowBadges,
    expected: ExpectedSession = None,
    csrf: CsrfToken = None,
) -> BadgeReceipt:
    account = await reader(request, response, expected, csrf, writing=True, student_only=True)
    service: LearningSpaceService = request.app.state.course_spaces
    return await service.show_badges(account, space_id, body)


@router.post(
    "/learning-spaces/{space_id}/retest-deferrals",
    response_model=DeferredRetest,
    responses=ERRORS,
    operation_id="product_defer_retest",
)
async def defer_retest(
    request: Request,
    response: Response,
    space_id: UUID,
    body: DeferRetest,
    expected: ExpectedSession = None,
    csrf: CsrfToken = None,
) -> DeferredRetest:
    account = await reader(request, response, expected, csrf, writing=True, student_only=True)
    service: LearningSpaceService = request.app.state.course_spaces
    return await service.defer_retest(account, space_id, body)


@router.get(
    "/learning-spaces/{space_id}/goal",
    response_model=SpaceGoalView,
    responses=ERRORS,
    operation_id="product_space_goal",
)
async def space_goal(
    request: Request,
    response: Response,
    space_id: UUID,
    expected: ExpectedSession = None,
) -> SpaceGoalView:
    account = await reader(request, response, expected)
    service: LearningSpaceService = request.app.state.course_spaces
    return await service.current_goal(account, space_id)


# 章节内容限定在当前空间的采用范围内。
@router.get(
    "/learning-spaces/{space_id}/chapters/{chapter_id}",
    response_model=SpaceChapterContent,
    responses=ERRORS,
    operation_id="product_space_chapter",
)
async def space_chapter(
    request: Request,
    response: Response,
    space_id: UUID,
    chapter_id: UUID,
    expected: ExpectedSession = None,
) -> SpaceChapterContent:
    account = await reader(request, response, expected)
    service: LearningSpaceService = request.app.state.course_spaces
    return SpaceChapterContent(items=await service.chapter_content(account, space_id, chapter_id))


# 管理员按东八区自然日筛选事件，实际查询时间转换为 UTC。
@router.get(
    "/learning-spaces/{space_id}/events",
    response_model=dict[str, JsonValue],
    responses=ERRORS,
    operation_id="product_space_events",
)
async def space_events(
    request: Request,
    response: Response,
    space_id: UUID,
    event_type: Annotated[list[str] | None, Query(max_length=10)] = None,
    newest_first: bool = False,
    day: date | None = None,
    activity_id: UUID | None = None,
    event_id: UUID | None = None,
    sequence: Annotated[int | None, Query(ge=1)] = None,
    after_seq: Annotated[int, Query(ge=0)] = 0,
    upper_seq: Annotated[int | None, Query(ge=0)] = None,
    offset: Annotated[int | None, Query(ge=0, le=2**31 - 1)] = None,
    limit: Page = 50,
    expected: ExpectedSession = None,
) -> dict[str, JsonValue]:
    await admin_session(request, response, expected)
    service: LearningSpaceService = request.app.state.course_spaces
    start = (
        datetime.combine(day, time.min, tzinfo=timezone(timedelta(hours=8))).astimezone(UTC)
        if day
        else None
    )
    filters = EventFilter(
        event_types=tuple(event_type or []),
        activity_id=activity_id,
        event_id=event_id,
        sequence=sequence,
        occurred_from=start,
        occurred_to=start + timedelta(days=1) if start else None,
    )
    page = await service.list_events(
        space_id,
        filters.event_types,
        after_seq,
        upper_seq,
        limit,
        filters=filters,
        descending=newest_first,
        offset=offset,
    )
    items = page["items"]
    if isinstance(items, list):
        rows = [row for row in items if isinstance(row, dict)]
        counts = await request.app.state.evaluation_basis.reference_counts(
            space_id, [UUID(str(row["event_id"])) for row in rows]
        )
        for row in rows:
            row["evidence_count"] = counts.get(str(row["event_id"]), 0)
    return page


# 按空间和事件编号读取管理员可见的事实详情。
@router.get(
    "/learning-spaces/{space_id}/events/{event_id}",
    responses=ERRORS,
    operation_id="product_space_event_detail",
)
async def event_detail(
    request: Request,
    response: Response,
    space_id: UUID,
    event_id: UUID,
    expected: ExpectedSession = None,
) -> dict[str, JsonValue]:
    await admin_session(request, response, expected)
    service: LearningSpaceService = request.app.state.course_spaces
    data = await service.event_detail(space_id, event_id)
    basis = request.app.state.evaluation_basis
    counts = await basis.reference_counts(space_id, [event_id])
    data["evidence_count"] = counts.get(str(event_id), 0)
    data["changes"] = await basis.update_details(space_id, event_id)
    return data
