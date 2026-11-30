"""部署探针工作流只负责调度共享存储检查。"""

from datetime import timedelta

from temporalio import workflow
from temporalio.common import RetryPolicy


@workflow.defn(name="runtime.storage_probe")
class StorageProbe:
    """委托 Worker Activity 读取 API 写入的探针，并写回响应。"""

    @workflow.run
    async def run(self, token: str) -> str:
        """限时执行一次共享卷回写步骤。"""
        return await workflow.execute_activity(
            "runtime.storage_probe_reply",
            token,
            result_type=str,
            start_to_close_timeout=timedelta(seconds=15),
            retry_policy=RetryPolicy(maximum_attempts=1),
        )
