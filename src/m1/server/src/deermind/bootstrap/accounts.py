"""装配账号服务，网页和管理命令复用同一事务实现。"""

from pathlib import Path

from deermind.bootstrap.events import event_reader, event_store
from deermind.infrastructure.files.local import LocalFiles
from deermind.product.accounts.auth import AuthService
from deermind.product.accounts.manage import AccountManager
from deermind.product.accounts.usage import AccountUsage
from deermind.product.public.usage import UsageService
from sqlalchemy.ext.asyncio import AsyncEngine


def configure_usage(engine: AsyncEngine, root: Path) -> UsageService:
    """为账号使用确认接入同一事件登记和可读取事实附件的查询服务。"""
    return AccountUsage(
        engine,
        event_store(),
        event_reader(engine, LocalFiles(root, backend="local")),
    )


async def configure_account_management(engine: AsyncEngine) -> tuple[AccountManager, AuthService]:
    """初始化认证服务后交给管理命令，与账号管理共用数据库引擎。"""
    auth = AuthService(engine)
    await auth.initialize()
    return AccountManager(engine, auth, event_store()), auth
