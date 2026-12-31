"""管理员只读待处理事项。"""

from deermind.entrypoints.api.errors import ERRORS
from deermind.entrypoints.api.evaluation import ExpectedSession, admin_session
from deermind.product.public.pending import PendingCategory
from fastapi import APIRouter, Request, Response

router = APIRouter(prefix="/api/m1/admin", tags=["admin"])


@router.get("/pending", responses=ERRORS, operation_id="list_admin_pending")
async def list_pending(
    request: Request, response: Response, expected: ExpectedSession = None
) -> list[PendingCategory]:
    """仅授权管理员可查，单类不可用返回未知数。"""
    await admin_session(request, response, expected)
    items: list[PendingCategory] = await request.app.state.material_editions.pending()
    return items
