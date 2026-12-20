"""按课程题目修订受理解析。与其他教材工作共用权限、模型预算和执行回执。"""

from uuid import UUID, uuid4

from deermind.abstractions.ai.contracts import ExecutionConfig
from deermind.abstractions.events import Ref
from deermind.abstractions.executions import Authorization, Execution, State
from deermind.foundation.ai import store as ai_store
from deermind.foundation.system.executions import store
from deermind.foundation.system.executions.contracts import Caller, Entry, Registry
from deermind.foundation.system.public.errors import RequestError
from deermind.spaces.domain.item_bank.public import ParsingBank, TextbookOrigin
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncConnection

PARSE = "product.parse_textbook_item"


async def lock_course(db: AsyncConnection, kind: str, key: UUID) -> None:
    if kind != "question_course" or not await db.scalar(
        text("select course_id from product.course where course_id=:id for update"), {"id": key}
    ):
        raise PermissionError("课程不存在。")


async def check(db: AsyncConnection, work: Execution, grant: Authorization, action: str) -> None:
    if work.input_ref.path != str(work.scope_id) or grant.initiator_ref.type != "account":
        raise PermissionError("解析授权范围不匹配。")
    if action not in {"cancel", "read"} and not await db.scalar(
        text("select course_id from product.course where course_id=:id and not deleted"),
        {"id": work.scope_id},
    ):
        raise PermissionError("课程已删除。")


async def finalize(db: AsyncConnection, work: Execution, state: State, result: Ref | None) -> None:
    """没有单独的任务状态表。失败时原题及原供选版均不变。"""


def parsing_entry(workflow: str, queue: str) -> Entry:
    return Entry(
        "product",
        PARSE,
        "ai_operation",
        Ref(owner="product", type="operation", id=PARSE, version=1),
        workflow,
        queue,
        lock_course,
        check,
        finalize,
    )


async def enqueue(
    db: AsyncConnection,
    bank: ParsingBank[AsyncConnection],
    registry: Registry,
    config: ExecutionConfig | None,
    course: UUID,
    item: UUID,
    revision: int,
    actor: Ref,
) -> UUID:
    if not config:
        raise RequestError(422, "model_disabled", "教材解析服务未启用。")
    await lock_course(db, "question_course", course)
    current = await bank.read_for_parse(db, course, item)
    if (
        not isinstance(current.content.source, TextbookOrigin)
        or current.status == "retired"
        or current.revision != revision
    ):
        raise RequestError(409, "item_changed", "请刷新后选择未停用的教材原题。")
    # 只在失败或取消后生成新的受理键。并发重复点击不会产生额外费用。
    previous = (
        await db.execute(
            text("""
        SELECT execution_id,state FROM runtime.executions
        WHERE entry_ref=:entry AND scope_id=:course
        AND input_ref->>'id'=:item AND input_ref->>'revision'=:revision
        ORDER BY created_at DESC LIMIT 1
    """),
            {"entry": PARSE, "course": course, "item": str(item), "revision": str(revision)},
        )
    ).first()
    if previous and previous.state not in ("cancelled", "failed"):
        return UUID(str(previous.execution_id))
    source = Ref(
        owner="domain", type="bank_item", id=str(item), revision=revision, path=str(course)
    )
    task = await store.accept(
        db,
        registry,
        Caller(actor, "product", frozenset({("question_course", course)}), frozenset({"accept"})),
        entry_name=PARSE,
        scope_kind="question_course",
        scope_id=course,
        acceptance_key=f"{item}:{revision}:{previous.execution_id if previous else 0}",
        input_ref=source,
        seconds=1800,
        basis_refs=[source],
        ai_config_ref=uuid4(),
    )
    await ai_store.pin(db, task, config)
    return task.execution_id
