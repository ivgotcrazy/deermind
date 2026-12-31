"""本机隔离端口的验收会话。凭据和会话只在当前进程中处理。"""

import http.cookiejar
import json
from pathlib import Path
from typing import Any, Literal, NoReturn, cast
from urllib.error import HTTPError
from urllib.request import (
    HTTPCookieProcessor,
    HTTPRedirectHandler,
    ProxyHandler,
    Request,
    build_opener,
)

type Response = dict[str, object] | list[object] | str | int | None
type Record = dict[str, Any]

PORT = "http://127.0.0.1:15887"
ORIGIN = "http://127.0.0.1:5184"
CONFIG = Path.home() / ".config/deermind-review-e02"


def record(value: object) -> Record:
    """业务字段由各步校验。先排除空值、列表和标量，避免误作对象读取。"""
    if not isinstance(value, dict):
        raise RuntimeError("接口未按预期返回 JSON 对象")
    return cast(Record, value)


class NoRedirect(HTTPRedirectHandler):
    """只允许直接访问本地隔离端口。"""

    def redirect_request(self, *args: object, **kwargs: object) -> NoReturn:
        raise RuntimeError("验收端口不应重定向")


class Session:
    """原始 JSON 用于各步骤按正式接口独立核对，禁止写出认证信息。"""

    def __init__(self, role: Literal["admin", "student"], config: Path) -> None:
        self.open = build_opener(
            ProxyHandler({}), NoRedirect(), HTTPCookieProcessor(http.cookiejar.CookieJar())
        )
        self.headers = {"Origin": ORIGIN, "Host": "127.0.0.1:5184"}
        data = json.loads(config.read_text(encoding="utf-8"))
        self.post(
            "/auth/sign-in",
            {
                "login_identifier": data[f"{role}_login"],
                "password": data[f"{role}_password"],
                "return_to": "/admin/" if role == "admin" else "/student/",
            },
        )
        session = self.get_record("/auth/session")
        account = record(session.get("account"))
        if account["role"] != role or (role == "student" and account["usage_gaps"]):
            raise RuntimeError("验收账号角色或使用资格不符")
        self.actor: str = account["account_id"]
        self.headers.update(
            {"X-Expected-Session": session["session_id"], "X-CSRF-Token": session["csrf_token"]}
        )

    def _call(self, method: str, path: str, body: object = None) -> Response:
        if not path.startswith("/") or path.startswith("//") or ".." in path:
            raise ValueError("仅支持本地业务路径")
        req = Request(
            PORT + "/api/m1" + path,
            data=None if body is None else json.dumps(body).encode(),
            headers=self.headers,
            method=method,
        )
        if body is not None:
            req.add_header("Content-Type", "application/json")
        try:
            with self.open.open(req, timeout=150) as res:
                raw = res.read()
                return json.loads(raw) if raw else None
        except HTTPError as exc:
            info: Record
            try:
                info = record(json.loads(exc.read()))
            except (RuntimeError, ValueError):
                info = {}
            error = info.get("error")
            code = info.get("code") or (
                cast(Record, error).get("code", "") if isinstance(error, dict) else ""
            )
            raise RuntimeError(f"{method} {path} HTTP {exc.code} {code}") from None

    def get(self, path: str) -> Response:
        return self._call("GET", path)

    def post(self, path: str, body: object = None) -> Response:
        return self._call("POST", path, body)

    def get_record(self, path: str) -> Record:
        return record(self.get(path))

    def get_records(self, path: str) -> list[Record]:
        data = self.get(path)
        if not isinstance(data, list):
            raise RuntimeError("接口未按预期返回 JSON 数组")
        return [record(item) for item in data]

    def post_record(self, path: str, body: object = None) -> Record:
        return record(self.post(path, body))


class Admin(Session):
    """原有基准题、教材题维护入口只接受验收管理员。"""

    def __init__(self) -> None:
        super().__init__("admin", CONFIG / "accounts.json")
