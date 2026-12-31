"""认证安全配置；本机HTTP例外必须显式启用且仅限回环域名。"""

import os
from dataclasses import dataclass
from ipaddress import IPv4Network, IPv6Network, ip_network
from urllib.parse import urlsplit


def local_test_logins() -> dict[str, str]:
    """仅在显式启用本机 HTTP 的测试部署映射两个预置账号，角色仍由数据库决定。"""
    if os.environ.get("M1_AUTH_LOCAL_HTTP") != "true":
        return {}
    return {
        alias: login
        for alias in ("admin", "student")
        if (login := os.environ.get(f"M1_LOCAL_{alias.upper()}_LOGIN"))
    }


def minimum_password_length(login: str) -> int:
    """短密码只适用于配置中指定的测试身份。"""
    return 6 if login in local_test_logins().values() else 15


@dataclass(frozen=True)
class AuthConfig:
    """限定浏览器登录来源、回环 HTTP 例外及可采信转发信息的代理。"""

    origins: frozenset[str]
    local_http: bool
    trusted_proxies: tuple[IPv4Network | IPv6Network, ...] = ()

    def __post_init__(self) -> None:
        if not self.origins:
            # 来源白名单必须显式配置，不允许默认放开。
            raise ValueError("Authentication requires explicit origins")
        # 逐条解析并校验每个允许来源。
        for origin in self.origins:
            url = urlsplit(origin)
            scheme = "http" if self.local_http else "https"
            if (
                url.scheme != scheme
                or not url.hostname
                or url.username
                or url.password
                or url.path
                or url.query
                or url.fragment
                or (self.local_http and url.hostname not in {"localhost", "127.0.0.1"})
            ):
                # 方案、主机、内嵌凭据、路径片段及本地回环限制任一不符即非法。
                raise ValueError("Invalid authentication origin")

    @property
    def cookie_name(self) -> str:
        """本机 HTTP 模式使用专用 Cookie 名，正常部署使用受主机约束的名称。"""
        return "dm_session_local" if self.local_http else "__Host-dm_session"

    @classmethod
    def from_environment(cls) -> "AuthConfig":
        """读取来源白名单、可信代理及回环例外，非法配置阻止启动。"""
        mode = os.environ.get("M1_AUTH_LOCAL_HTTP", "false")
        if mode not in {"true", "false"}:
            # 本地 HTTP 开关只接受布尔字面量，避免宽松解析。
            raise ValueError("M1_AUTH_LOCAL_HTTP must be true or false")
        return cls(
            frozenset(filter(None, os.environ["M1_AUTH_ORIGINS"].split(","))),
            mode == "true",
            tuple(
                ip_network(value)
                for value in os.environ.get("M1_AUTH_TRUSTED_PROXIES", "").split(",")
                if value
            ),
        )
