"""Interaction 只发布已固定采用依据的供题请求。"""

from deermind.abstractions.events import EventDraft, EventPayload, EventRegistration
from deermind.abstractions.task_supply import REQUESTED, TaskSupplyRequested


def _validate(draft: EventDraft, payload: EventPayload) -> None:
    # 请求类型、所有者引用、任务归属与版本、允许解法与出处引用须齐备且匹配。
    if (
        not isinstance(payload, TaskSupplyRequested)
        or payload.request_ref != draft.owner_ref
        or payload.records
    ):
        raise ValueError("Invalid supply request")
    if payload.purpose != "assessment" and (
        payload.claim_aspects or payload.transfer_role or payload.last_transfer_role
    ):
        raise ValueError("例题和随堂练习不能绑定评价方面或迁移类型")
    if not payload.task_ref:
        # 无任务请求的课程、主题与禁止评价约束由 TaskSupplyRequested 校验。
        return
    if (
        payload.task_ref.owner != "domain"
        or payload.task_ref.type != "task"
        or payload.task_ref.version is None
        or (payload.course_id is None and not payload.allowed_method_refs)
        or not payload.method_source_refs
    ):
        raise ValueError("Supply request needs a fixed task and permitted chapter methods")
    # 允许解法引用必须属于 domain、类型为 solution 且带版本号。
    if any(
        reference.owner != "domain" or reference.type != "solution" or reference.version is None
        for reference in payload.allowed_method_refs
    ):
        raise ValueError("Supply request method versions are invalid")


REGISTRATION = EventRegistration(
    REQUESTED, 1, "interaction", "learning_space", TaskSupplyRequested, _validate, {}
)
