"""点名重做前按原题版准备判据，此时尚未切换活动或向学生出题。"""

from uuid import UUID

from deermind.entrypoints.api.conversation import bind_page
from deermind.entrypoints.api.courses import reader
from deermind.entrypoints.api.errors import ERRORS
from deermind.entrypoints.api.evaluation import CsrfToken, ExpectedSession
from deermind.spaces.domain.item_bank.public import (
    MistakePreparation,
    PreparationService,
    PrepareMistake,
)
from fastapi import APIRouter, Depends, Request, Response

router = APIRouter(
    prefix="/api/m1/learning-spaces/{scope_id}/mistakes",
    tags=["interaction"],
    dependencies=[Depends(bind_page)],
)


@router.post(
    "/entries/{entry_id}/prepare", responses=ERRORS, operation_id="interaction_prepare_mistake"
)
async def prepare_mistake(
    request: Request,
    response: Response,
    scope_id: UUID,
    entry_id: UUID,
    command: PrepareMistake,
    expected: ExpectedSession = None,
    csrf: CsrfToken = None,
) -> MistakePreparation:
    account = await reader(request, response, expected, csrf, writing=True, student_only=True)
    service: PreparationService = request.app.state.notebook_proofs
    return await service.prepare(account, scope_id, entry_id, command)
