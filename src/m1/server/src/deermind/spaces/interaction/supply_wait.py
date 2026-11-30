"""学习助手等待 Domain 对本次供题请求保存的批次。"""

from collections.abc import Awaitable, Callable
from uuid import UUID

from deermind.abstractions.events import Ref
from deermind.abstractions.executions import Execution
from deermind.abstractions.task_supply import COMPLETED
from deermind.abstractions.waits import Condition, Match, Wait
from deermind.foundation.system.waits.contracts import Policy
from sqlalchemy.ext.asyncio import AsyncConnection

PROBE = Ref(owner="interaction", type="wait_policy", id="task_supply", revision=1)


def policy(find: Callable[[AsyncConnection, UUID, UUID], Awaitable[Match | None]]) -> Policy:
    """只接受 Domain 发布的本次供题结果，超时另返回等待引用。"""

    async def probe(db: AsyncConnection, work: Execution, condition: Condition) -> Match | None:
        # 等待条件必须显式指定由 domain 作为生产方。
        if condition.equals.get("producer") != "domain":
            raise ValueError("Supply wait must identify its producer")
        return await find(db, work.scope_id, UUID(condition.equals["correlation_id"]))

    async def handle(_db: AsyncConnection, _work: Execution, wait: Wait) -> Ref:
        # 已有结果引用则直接回传；无结果说明等待超时。
        if wait.result_ref:
            return wait.result_ref
        return Ref(owner="interaction", type="task_supply_timeout", id=str(wait.wait_id))

    return Policy(
        PROBE,
        frozenset({COMPLETED}),
        frozenset({"learning_space"}),
        "interaction.use_supplied_task",
        "interaction.supply_timed_out",
        probe,
        handle,
    )
