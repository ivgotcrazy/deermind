"""当前学生原题识别批次。写入沿用会话绑定与请求防伪，图片按登记分块接收。"""

from uuid import UUID

from deermind.entrypoints.api.conversation import bind_page
from deermind.entrypoints.api.courses import reader
from deermind.entrypoints.api.errors import ERRORS
from deermind.entrypoints.api.evaluation import CsrfToken, ExpectedSession
from deermind.product.notebook.public import (
    RecognitionBatch,
    RecognitionImage,
    RecognitionJob,
    RecognitionRequest,
    RecognitionService,
    RecognizeImage,
    RegisterRecognitionImage,
)
from fastapi import APIRouter, Depends, Request, Response

router = APIRouter(
    prefix="/api/m1/learning-spaces/{scope_id}/mistakes/batches",
    tags=["interaction"],
    dependencies=[Depends(bind_page)],
)


@router.post("", responses=ERRORS, operation_id="interaction_create_batch")
async def create_batch(
    request: Request,
    response: Response,
    scope_id: UUID,
    command: RecognitionRequest,
    expected: ExpectedSession = None,
    csrf: CsrfToken = None,
) -> RecognitionBatch:
    account = await reader(request, response, expected, csrf, writing=True, student_only=True)
    service: RecognitionService = request.app.state.recognition
    return await service.create(account, scope_id, command)


@router.get("/{batch_id}", responses=ERRORS, operation_id="interaction_read_batch")
async def read_batch(
    request: Request,
    response: Response,
    scope_id: UUID,
    batch_id: UUID,
    expected: ExpectedSession = None,
) -> RecognitionBatch:
    account = await reader(request, response, expected, student_only=True)
    service: RecognitionService = request.app.state.recognition
    return await service.read(account, scope_id, batch_id)


@router.post("/{batch_id}/images", responses=ERRORS, operation_id="interaction_register_original")
async def register_original(
    request: Request,
    response: Response,
    scope_id: UUID,
    batch_id: UUID,
    command: RegisterRecognitionImage,
    expected: ExpectedSession = None,
    csrf: CsrfToken = None,
) -> RecognitionImage:
    account = await reader(request, response, expected, csrf, writing=True, student_only=True)
    service: RecognitionService = request.app.state.recognition
    return await service.register(account, scope_id, batch_id, command)


@router.put(
    "/{batch_id}/images/{image_id}",
    responses=ERRORS,
    openapi_extra={
        "requestBody": {
            "required": True,
            "content": {
                media: {"schema": {"type": "string", "format": "binary"}}
                for media in ("image/jpeg", "image/png")
            },
        }
    },
    operation_id="interaction_upload_original",
)
async def upload_original(
    request: Request,
    response: Response,
    scope_id: UUID,
    batch_id: UUID,
    image_id: UUID,
    expected: ExpectedSession = None,
    csrf: CsrfToken = None,
) -> RecognitionImage:
    account = await reader(request, response, expected, csrf, writing=True, student_only=True)
    service: RecognitionService = request.app.state.recognition
    return await service.upload(
        account,
        scope_id,
        batch_id,
        image_id,
        request.headers.get("content-type", ""),
        request.stream(),
        int(request.headers["content-length"]) if "content-length" in request.headers else None,
    )


@router.post(
    "/{batch_id}/recognitions",
    status_code=202,
    responses=ERRORS,
    operation_id="interaction_recognize_original",
)
async def recognize_original(
    request: Request,
    response: Response,
    scope_id: UUID,
    batch_id: UUID,
    command: RecognizeImage,
    expected: ExpectedSession = None,
    csrf: CsrfToken = None,
) -> RecognitionJob:
    account = await reader(request, response, expected, csrf, writing=True, student_only=True)
    service: RecognitionService = request.app.state.recognition
    return await service.recognize(account, scope_id, batch_id, command)


@router.post("/{batch_id}/close", responses=ERRORS, operation_id="interaction_close_batch")
async def close_batch(
    request: Request,
    response: Response,
    scope_id: UUID,
    batch_id: UUID,
    command: RecognitionRequest,
    expected: ExpectedSession = None,
    csrf: CsrfToken = None,
) -> RecognitionBatch:
    account = await reader(request, response, expected, csrf, writing=True, student_only=True)
    service: RecognitionService = request.app.state.recognition
    return await service.close(account, scope_id, batch_id, command)
