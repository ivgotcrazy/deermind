"""Administrator event details expose named business facts from the pinned space."""

from uuid import UUID

from deermind.abstractions.event_reading import EventFilter, EventPartRef
from deermind.foundation.system.events.query import EventReader
from deermind.foundation.system.public.errors import RequestError
from pydantic import JsonValue


async def event_detail(reader: EventReader, scope: UUID, event: UUID) -> dict[str, JsonValue]:
    page = await reader.query_metadata("learning_space", scope, filters=EventFilter(event_id=event))
    rows = page["items"]
    if not isinstance(rows, list) or not rows or not isinstance(rows[0], dict):
        raise RequestError(404, "not_found", "找不到该空间内的事件。")
    meta = rows[0]
    result = await reader.read_facts(
        "learning_space", scope, event, refs=[EventPartRef(event_id=event, record_id=None, path="")]
    )
    items = result["items"]
    assert isinstance(items, list) and isinstance(items[0], dict)
    action = items[0]["content"]
    assert isinstance(action, dict)
    # 只展示公开业务标识、动作及原因。执行上下文、私有记忆和模型材料不属于管理员事件正文。
    fields: dict[str, JsonValue] = {
        key: value
        for key, value in action.items()
        if value is not None
        and (
            key.endswith("_ref")
            and isinstance(value, dict)
            and "id" in value
            or key
            in {"reason", "reason_code", "role", "outcome", "node_id", "current_state_applied"}
        )
    }
    data: dict[str, JsonValue] = {"event": meta, "fields": fields}
    kind = meta["event_type"]
    record = {
        "AnswerSubmitted": ("submission_ref", "/answer"),
        "ChatMessageRecorded": ("message_ref", "/parts"),
        "GoalEvaluationCompleted": ("goal_evaluation_ref", "/result"),
    }.get(str(kind))
    if record:
        reference = action.get(record[0])
        if isinstance(reference, dict) and isinstance(reference.get("id"), str):
            parts = await reader.read_facts(
                "learning_space",
                scope,
                event,
                refs=[EventPartRef(event_id=event, record_id=str(reference["id"]), path=record[1])],
            )
            values = parts["items"]
            assert isinstance(values, list) and isinstance(values[0], dict)
            data["content"] = values[0]["content"]
    return data
