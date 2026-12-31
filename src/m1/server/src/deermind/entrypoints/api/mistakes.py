"""当前学生错题本。客户端只能传入本人列表返回的入口与修订号。"""

from typing import Annotated
from uuid import UUID

from deermind.abstractions.question import QuestionType
from deermind.entrypoints.api.conversation import bind_page
from deermind.entrypoints.api.courses import reader
from deermind.entrypoints.api.errors import ERRORS
from deermind.entrypoints.api.evaluation import CsrfToken, ExpectedSession
from deermind.spaces.interaction.public import (
    MistakeDetail,
    MistakePage,
    MistakeRemovedReceipt,
    MistakeService,
    MistakeSource,
    RemoveMistake,
)
from fastapi import APIRouter, Depends, Query, Request, Response

router = APIRouter(
    prefix="/api/m1/learning-spaces/{scope_id}/mistakes",
    tags=["interaction"],
    dependencies=[Depends(bind_page)],
)


@router.get("", responses=ERRORS, operation_id="interaction_list_mistakes")
async def list_mistakes(
    request: Request,
    response: Response,
    scope_id: UUID,
    q: Annotated[str, Query(max_length=200)] = "",
    source: MistakeSource | None = None,
    question_type: QuestionType | None = None,
    cursor: UUID | None = None,
    limit: Annotated[int, Query(ge=1, le=100)] = 20,
    expected: ExpectedSession = None,
) -> MistakePage:
    account = await reader(request, response, expected, student_only=True)
    service: MistakeService = request.app.state.notebook
    return await service.page(account, scope_id, q, source, question_type, cursor, limit)


@router.get("/entries/{entry_id}", responses=ERRORS, operation_id="interaction_read_mistake")
async def read_mistake(
    request: Request,
    response: Response,
    scope_id: UUID,
    entry_id: UUID,
    expected: ExpectedSession = None,
) -> MistakeDetail:
    account = await reader(request, response, expected, student_only=True)
    service: MistakeService = request.app.state.notebook
    return await service.detail(account, scope_id, entry_id)


@router.post(
    "/entries/{entry_id}/remove", responses=ERRORS, operation_id="interaction_remove_mistake"
)
async def remove_mistake(
    request: Request,
    response: Response,
    scope_id: UUID,
    entry_id: UUID,
    command: RemoveMistake,
    expected: ExpectedSession = None,
    csrf: CsrfToken = None,
) -> MistakeRemovedReceipt:
    account = await reader(request, response, expected, csrf, writing=True, student_only=True)
    service: MistakeService = request.app.state.notebook
    return await service.remove(account, scope_id, entry_id, command)
