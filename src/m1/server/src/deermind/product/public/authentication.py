"""登录HTTP及内部身份合同；凭据不能进入业务收据、事件或普通日志。"""

from dataclasses import dataclass, field
from datetime import datetime
from typing import Literal, Protocol
from uuid import UUID

from deermind.foundation.system.public.errors import RequestError
from deermind.product.public.auth_config import local_test_logins
from pydantic import BaseModel, ConfigDict, Field, SecretStr


class AuthModel(BaseModel):
    """认证入口拒绝未声明字段，不从客户端接受角色或权限。"""

    model_config = ConfigDict(extra="forbid", hide_input_in_errors=True)


class SignInRequest(AuthModel):
    """长度及限额由已确认的部署配置校验；不截断密码。"""

    login_identifier: str = Field(min_length=1, max_length=256)
    password: SecretStr = Field(min_length=6 if local_test_logins() else 15, max_length=128)
    return_to: str | None = None


class UsageGap(AuthModel):
    """未满足的使用条件；本轮不推定监护和使用确认已完成。"""

    code: str
    path: str
    message: str


# 会话对外只返回账号与使用缺口，登录秘密通过 Cookie 传递。
class AccountView(AuthModel):
    account_id: UUID
    display_name: str
    role: Literal["student", "admin"]
    usage_gaps: list[UsageGap]


class SignInResponse(AuthModel):
    account: AccountView
    expires_at: datetime
    return_to: str | None


class SessionView(AuthModel):
    """session_id是诊断身份；浏览器登录秘密只通过HttpOnly Cookie传递。"""

    account: AccountView
    session_id: UUID
    csrf_token: str
    expires_at: datetime


class SignOutResponse(AuthModel):
    signed_out: Literal[True] = True


class AuthError(RequestError):
    """认证使用统一可展示错误，保留业务调用名称。"""


@dataclass(frozen=True)
class LoginResult:
    """供入口拆分会话响应与 Cookie 令牌；令牌不进入对象的调试表示。"""

    view: SessionView
    token: str = field(repr=False)


class Authentication(Protocol):
    """入口经端口使用认证，不直接读取Product表。"""

    async def sign_in(
        self, login: str, password: str, source: str, old_token: str | None
    ) -> LoginResult:
        """登录成功时返回供浏览器设置的秘密令牌，换号时撤销此浏览器原有的有效会话。"""
        ...

    async def session(self, token: str | None, expected: str | None = None) -> SessionView:
        """读取当前有效会话，传入 expected 时同时检查会话是否已被替换。"""
        ...

    async def sign_out(self, token: str | None, expected: str | None, csrf: str | None) -> None:
        """核对会话和 CSRF 后撤销登录，已无有效登录时视为退出完成。"""
        ...
