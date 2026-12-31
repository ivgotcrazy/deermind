"""管理员按业务步骤分配模型。所有测试与写入都绑定管理员会话和 CSRF。"""

from uuid import UUID

from deermind.bootstrap.model_catalog import ModelCommand
from deermind.bootstrap.model_management import ModelView, read_models, save_models, test_connection
from deermind.entrypoints.api.errors import ERRORS
from deermind.entrypoints.api.evaluation import CsrfToken, ExpectedSession, admin_session
from fastapi import APIRouter, Request, Response

router = APIRouter(prefix="/api/m1/model-settings", tags=["models"])


@router.get("", responses=ERRORS, operation_id="read_model_settings")
async def settings(
    request: Request, response: Response, expected: ExpectedSession = None
) -> ModelView:
    """读取去除凭据的当前分配、模型、供应商和审计记录。"""
    await admin_session(request, response, expected)
    return await read_models(request.app.state.database)


@router.post("/probe", responses=ERRORS, operation_id="probe_model_connection")
async def test(
    request: Request,
    response: Response,
    body: ModelCommand,
    expected: ExpectedSession = None,
    csrf: CsrfToken = None,
) -> UUID:
    """验证连接或具体模型的结构化输出。"""
    session = await admin_session(request, response, expected, csrf, writing=True)
    return await test_connection(request.app.state.database, session.account.account_id, body)


@router.post("", responses=ERRORS, operation_id="save_model_settings")
async def save(
    request: Request,
    response: Response,
    body: ModelCommand,
    expected: ExpectedSession = None,
    csrf: CsrfToken = None,
) -> ModelView:
    """保存一项资源或整批分配并返回最新状态。"""
    session = await admin_session(request, response, expected, csrf, writing=True)
    await save_models(request.app.state.database, session.account.account_id, body)
    return await read_models(request.app.state.database)
