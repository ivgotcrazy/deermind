"""练习清单按原输入修订，首次出题前可没有教学活动。只有正式出示才消耗题量。"""

import re
from uuid import UUID

from deermind.abstractions.events import FactModel, Ref
from deermind.abstractions.question import QuestionType
from pydantic import Field, TypeAdapter
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncConnection


class PracticeRequest(FactModel):
    question_type: QuestionType | None = None
    count: int = Field(default=1, ge=1)


REQUESTS = TypeAdapter(list[PracticeRequest])


_KINDS: dict[str, QuestionType] = {
    "填空": "fill",
    "选择": "choice",
    "单选": "choice",
    "多选": "choice",
    "单项选择": "choice",
    "多项选择": "choice",
    "判断": "judge",
    "解答": "solution",
}
_AMOUNTS = {word: i for i, word in enumerate("零一二三四五六七八九十")} | {"两": 2}


def explicit_requests(message: str) -> list[PracticeRequest]:
    """仅补足已确认索题但模型漏填清单的直述请求，不把题内动词当成题型。"""
    if re.search(r"不想|不要|别[给出]|除了|或者|还是|不做|不出|不需要.{0,5}题", message):
        return []
    requests: list[PracticeRequest] = []
    for match in re.finditer(
        r"(?:(\d{1,4}|[一二两三四五六七八九十])\s*[道个]?\s*)?"
        r"(填空|单项选择|多项选择|选择|单选|多选|判断|解答)(题)?",
        message,
    ):
        number, name, suffix = match.groups()
        if not suffix and not number:
            continue
        count = int(number) if number and number.isdigit() else _AMOUNTS.get(number or "", 1)
        if not count:
            return []
        requests.append(PracticeRequest(question_type=_KINDS[name], count=count))
    if (
        len(requests) == 1
        and not re.search(r"(不用|无需|不必|不需要).{0,6}(说明|解释|理由)", message)
        and re.search(r"(判断|选择|选出).{0,20}(说明|解释|理由)", message)
    ):
        requests[0] = requests[0].model_copy(update={"question_type": "solution"})
    return requests


def notebook_type(message: str) -> QuestionType | None:
    """点名练习只依据学生原话改变题型。改题型时优先取目标而非母题描述。"""
    if re.search(r"不要|不想|不用|不改|不换|别|或者|还是", message):
        return None
    if message.strip() in _KINDS:
        return _KINDS[message.strip()]
    change = re.search(
        r"(?:改|换)(?:成|为)?\s*(填空|单项选择|多项选择|单选|多选|选择|判断|解答)", message
    )
    if change:
        return _KINDS[change[1]]
    requests = explicit_requests(message)
    return requests[0].question_type if len(requests) == 1 else None


async def revise(
    db: AsyncConnection,
    scope: UUID,
    activity: UUID | None,
    source: UUID,
    requests: list[PracticeRequest],
) -> None:
    """改口新建一版，取消写空清单。同一输入重试不创建新版本。"""
    await db.execute(
        text("""
        INSERT INTO interaction.practice_requests(scope_id,activity_id,input_id,requirements)
        VALUES(:scope,:activity,:source,CAST(:requests AS jsonb))
        ON CONFLICT (input_id) DO NOTHING
        """),
        {
            "scope": scope,
            "activity": activity,
            "source": source,
            "requests": REQUESTS.dump_json(requests).decode(),
        },
    )


def remaining(
    requests: list[PracticeRequest], delivered: dict[str, int]
) -> tuple[int, PracticeRequest] | None:
    for n, item in enumerate(requests):
        left = item.count - delivered.get(str(n), 0)
        if left > 0:
            return n, item.model_copy(update={"count": left})
    return None


async def next_request(
    db: AsyncConnection, scope: UUID, activity: UUID | None
) -> tuple[Ref, PracticeRequest] | None:
    """首张题卡把首轮请求带到新建的活动中，其他活动不能借用该清单。"""
    saved = (
        await db.execute(
            text("""
        SELECT r.input_id, r.revision, r.requirements
        FROM interaction.practice_requests r
        WHERE r.scope_id=:scope AND (
            r.activity_id IS NOT DISTINCT FROM CAST(:activity AS uuid)
            OR EXISTS (
                SELECT 1 FROM interaction.task_uses t
                WHERE t.scope_id=r.scope_id AND t.activity_id=:activity
                AND t.method_conditions->'practice_request'->>'id'=r.input_id::text
            )
        ) ORDER BY r.revision DESC LIMIT 1
    """),
            {"scope": scope, "activity": activity},
        )
    ).one_or_none()
    if saved is None or not saved.requirements:
        return None
    delivered = (
        await db.execute(
            text("""
        SELECT method_conditions->'practice_request'->>'path' AS slot,
               count(DISTINCT task_use_id) AS used
        FROM interaction.task_uses WHERE scope_id=:scope AND purpose='practice'
        AND method_conditions->'practice_request'->>'id'=:source
        GROUP BY 1
    """),
            {"scope": scope, "source": str(saved.input_id)},
        )
    ).all()
    # 首题出示后，清单随题卡归入教学活动。首页不能再接续它或绕过活动内的取消。
    if activity is None and delivered:
        return None
    pending = remaining(
        REQUESTS.validate_python(saved.requirements), {row.slot: row.used for row in delivered}
    )
    if pending is None:
        return None
    n, request = pending
    return Ref(
        owner="interaction",
        type="practice_request",
        id=str(saved.input_id),
        version=saved.revision,
        path=str(n),
    ), request
