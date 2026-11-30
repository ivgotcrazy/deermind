"""装配业务等待的固定条件。"""

from deermind.bootstrap.executions import registry
from deermind.foundation.system.executions.contracts import Registry
from deermind.foundation.system.waits.contracts import Policies
from deermind.foundation.system.waits.service import Waits
from deermind.spaces.domain.supply import TaskSupply
from deermind.spaces.evaluation.publication import find_result
from deermind.spaces.interaction.mastery_wait import policy as mastery_policy
from deermind.spaces.interaction.supply_wait import policy


def policies() -> Policies:
    """登记供题和掌握度两类等待，分别绑定其结果读取入口。"""
    return Policies([policy(TaskSupply.find_batch_result), mastery_policy(find_result)])


def waits(entries: Registry | None = None) -> Waits:
    """为已登记执行装配等待策略与等待时长上限。"""
    return Waits(entries or registry(), policies(), maximum_seconds=300)
