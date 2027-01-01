"""成长寄语只消费已提交的学习事实。认领和执行受理在同一个短事务内。"""

import asyncio
import logging
from uuid import UUID, uuid4

from deermind.abstractions.ai.contracts import ExecutionConfig
from deermind.abstractions.events import FactModel, Ref
from deermind.abstractions.executions import Authorization, Execution, RunInput, State
from deermind.foundation.ai import store as ai_store
from deermind.foundation.system.executions import commands, store
from deermind.foundation.system.executions.contracts import Caller, Entry, Registry
from deermind.spaces.interaction.conversation import SCOPE, ref
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncConnection, AsyncEngine

NAME = "interaction.growth_greeting"
FACTS = {
    "ability": ("你有一项能力首次达标了", "又有一项能力达标啦", "一项新能力达标了"),
    "redo": ("你把一道错题重新做对了", "这次你把错题做对了"),
    "badge": ("你获得了学习足迹徽章", "你解锁了新的学习足迹"),
    "day": ("你又留下了学习足迹", "你又完成了一次学习打卡"),
    "difficulty": ("遇到难题可以慢慢来", "遇到困难可以一起想办法"),
}


class Greeting(FactModel):
    wording: str


def supported(kind: str, wording: str) -> bool:
    return wording.removesuffix("！").removesuffix("。") in FACTS[kind]


async def lock(db: AsyncConnection, kind: str, scope: UUID) -> None:
    if kind != SCOPE:
        raise PermissionError("Invalid greeting scope")
    await db.execute(
        text("SELECT space_id FROM interaction.greeting WHERE space_id=:scope FOR UPDATE"),
        {"scope": scope},
    )


async def check(db: AsyncConnection, work: Execution, grant: Authorization, action: str) -> None:
    allowed = await db.scalar(
        text("""
        SELECT 1 FROM product.learning_space WHERE space_id=:scope
        AND student_id=:student AND current_adoption_ref=:basis
    """),
        {
            "scope": work.scope_id,
            "student": UUID(grant.initiator_ref.id),
            "basis": UUID(grant.basis_refs[0].id),
        },
    )
    if not allowed:
        raise PermissionError("Greeting scope changed")


async def finalize(db: AsyncConnection, work: Execution, state: State, result: Ref | None) -> None:
    # 失败也消耗该批，保留上次可信寄语；不重试、不占用当前对话输入。
    return


def entry(workflow: str, queue: str) -> Entry:
    return Entry(
        "interaction",
        NAME,
        "ai_operation",
        Ref(owner="interaction", type="operation", id=NAME, version=1),
        workflow,
        queue,
        lock,
        check,
        finalize,
    )


async def claim(engine: AsyncEngine, registry: Registry, config: ExecutionConfig) -> bool:
    async with engine.begin() as db:
        row = (
            await db.execute(
                text("""
           SELECT g.space_id,g.batch,g.kind,g.fact_id,s.student_id,s.current_adoption_ref
           FROM interaction.greeting g JOIN product.learning_space s USING(space_id)
           WHERE NOT claimed AND happened_at<now()-interval '10 seconds'
           ORDER BY happened_at LIMIT 1 FOR UPDATE OF g SKIP LOCKED
        """)
            )
        ).first()
        if not row:
            return False
        await db.execute(
            text("UPDATE interaction.greeting SET claimed=true WHERE space_id=:scope"),
            {"scope": row.space_id},
        )
        caller = Caller(
            Ref(owner="product", type="account", id=str(row.student_id)),
            "interaction",
            frozenset({(SCOPE, row.space_id)}),
            frozenset({"accept"}),
        )
        work = await store.accept(
            db,
            registry,
            caller,
            entry_name=NAME,
            scope_kind=SCOPE,
            scope_id=row.space_id,
            acceptance_key=str(row.batch),
            input_ref=ref("greeting_batch", row.batch),
            seconds=180,
            basis_refs=[
                Ref(owner="product", type="space_adoption", id=str(row.current_adoption_ref)),
                ref("growth_" + row.kind, row.fact_id),
            ],
            ai_config_ref=uuid4(),
        )
        await ai_store.pin(db, work, config)
        return True


async def run(
    engine: AsyncEngine, registry: Registry, config: ExecutionConfig, stopped: asyncio.Event
) -> None:
    while not stopped.is_set():
        try:
            if await claim(engine, registry, config):
                continue
        except Exception:
            logging.getLogger(__name__).exception("成长寄语暂不可用")
        try:
            await asyncio.wait_for(stopped.wait(), timeout=15)
        except TimeoutError:
            pass


async def material(engine: AsyncEngine, registry: Registry, run: RunInput) -> str:
    async with engine.begin() as db:
        work = await store.active(db, registry, run, "step")
        kind = await db.scalar(
            text("""
            SELECT kind FROM interaction.greeting WHERE space_id=:scope AND batch=:batch
        """),
            {"scope": work.scope_id, "batch": UUID(run.input_ref.id)},
        )
        return fact_prompt(kind)


def fact_prompt(kind: str | None) -> str:
    return "事实为" + FACTS[kind][0] + "。可用表达为" + "、".join(FACTS[kind]) if kind else ""


async def save(engine: AsyncEngine, registry: Registry, run: RunInput, wording: str) -> None:
    async with engine.begin() as db:
        work = await commands.complete(db, registry, run, run.input_ref)
        args = {"scope": work.scope_id, "batch": UUID(run.input_ref.id)}
        kind = await db.scalar(
            text("""
          SELECT kind FROM interaction.greeting WHERE space_id=:scope AND batch=:batch
        """),
            args,
        )
        if kind and supported(kind, wording):
            await db.execute(
                text("""
              UPDATE interaction.greeting SET message=:message,written_at=now(),written_batch=batch
              WHERE space_id=:scope AND batch=:batch AND written_batch IS DISTINCT FROM batch
            """),
                {**args, "message": wording},
            )
