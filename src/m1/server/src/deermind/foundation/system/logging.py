"""单行 JSON 应用日志；默认不记录消息正文或凭据。"""

import json
import logging
import sys
import traceback
from datetime import UTC, datetime


class JsonFormatter(logging.Formatter):
    """输出公共运行字段和安全错误上下文的单行 JSON。"""

    def format(self, record: logging.LogRecord) -> str:
        """把日志记录格式化为单行 JSON，附加约定字段与异常类型/堆栈。"""
        result: dict[str, object] = {
            "timestamp": datetime.fromtimestamp(record.created, UTC)
            .isoformat(timespec="milliseconds")
            .replace("+00:00", "Z"),
            "level": record.levelname,
            "component": record.name,
            "action": getattr(record, "action", "service_log"),
            "outcome": getattr(
                record, "outcome", "failed" if record.levelno >= logging.ERROR else "pending"
            ),
            "message": record.getMessage(),
        }
        for key in (
            "error_code",
            "request_id",
            "execution_id",
            "duration_ms",
            "event_id",
            "scope_id",
            "subscriber_id",
            "handoff_id",
            "wait_id",
        ):
            if hasattr(record, key):
                result[key] = getattr(record, key)
        # ERROR 级未带错误码时补默认服务错误码，避免日志缺定位信息。
        if record.levelno >= logging.ERROR and "error_code" not in result:
            result["error_code"] = "SERVICE_ERROR"
        if record.exc_info and record.exc_info[0]:
            result["error_type"] = record.exc_info[0].__name__
            # 使用调用方的日志文案；原始异常可能含请求参数，只另记类型和栈位置。
            result["error_message"] = record.getMessage()
            result["stack_trace"] = "".join(traceback.format_tb(record.exc_info[2]))
        return json.dumps(result, ensure_ascii=False)


def configure_logging() -> None:
    """由进程入口调用；模块导入本身不改变全局日志配置。"""
    handler = logging.StreamHandler(sys.stdout)
    handler.setFormatter(JsonFormatter())
    logging.basicConfig(level=logging.INFO, handlers=[handler], force=True)
    for name in ("uvicorn", "uvicorn.error", "uvicorn.access"):
        logger = logging.getLogger(name)
        logger.handlers.clear()
        logger.propagate = True
