"""在JSON解析前限制HTTP正文；同时检查声明长度与实际分块字节。"""

import re

from deermind.entrypoints.api.errors import safe_error
from deermind.product.public.authentication import AuthError
from starlette.types import ASGIApp, Message, Receive, Scope, Send

HTTP_BODY_LIMIT = 2 * 1024 * 1024
UPLOAD_PATH = re.compile(
    r"/api/m1/(?:file-uploads/[0-9a-fA-F-]{36}/content|"
    r"learning-spaces/[0-9a-fA-F-]{36}/(?:answer-images|"
    r"mistakes/batches/[0-9a-fA-F-]{36}/images)/[0-9a-fA-F-]{36})"
)


class RequestBodyLimit:
    """为普通 HTTP 请求在解析前限制正文的累计字节数，原件上传由专用接收器核验。"""

    def __init__(self, app: ASGIApp) -> None:
        self.app = app

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return
        # 长度头可以缺省；实际接收的分块仍受累计字节上限约束。
        lengths = [value for key, value in scope["headers"] if key.lower() == b"content-length"]
        try:
            declared = int(lengths[0]) if len(lengths) == 1 else 0
            if len(lengths) > 1 or declared < 0:
                raise ValueError("Invalid content length")
        except ValueError:
            await safe_error(AuthError(400, "invalid_request", "请求长度不正确。"))(
                scope, receive, send
            )
            return
        # 此入口先认证登记，再按声明大小流式检查；其他路径仍执行统一的小正文限制。
        if scope["method"] == "PUT" and UPLOAD_PATH.fullmatch(scope["path"]):
            await self.app(scope, receive, send)
            return
        if declared > HTTP_BODY_LIMIT:
            await self.reject(scope, receive, send)
            return

        body = bytearray()
        while True:
            message = await receive()
            if message["type"] == "http.disconnect":
                return
            part = message.get("body", b"")
            if len(body) + len(part) > HTTP_BODY_LIMIT:
                await self.reject(scope, receive, send)
                return
            body.extend(part)
            if not message.get("more_body", False):
                break

        replayed = False

        async def replay() -> Message:
            nonlocal replayed
            if replayed:
                # 正文已重放一次，后续块交回原始 receive。
                return await receive()
            replayed = True
            return {"type": "http.request", "body": bytes(body), "more_body": False}

        await self.app(scope, replay, send)

    @staticmethod
    async def reject(scope: Scope, receive: Receive, send: Send) -> None:
        """用统一错误外壳返回正文超限。"""
        await safe_error(AuthError(413, "payload_too_large", "请求正文超过2MiB上限。"))(
            scope, receive, send
        )
