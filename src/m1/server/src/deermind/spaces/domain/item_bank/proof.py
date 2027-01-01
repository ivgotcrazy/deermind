"""原题判据准备。按固定题版合并并发请求，独立求解和复核在事务外执行。"""

from collections.abc import Awaitable, Callable
from uuid import UUID, uuid4

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncConnection, AsyncEngine

from deermind.abstractions.ai.contracts import ExecutionConfig
from deermind.abstractions.events import Ref
from deermind.abstractions.executions import Authorization, Execution, RunInput, State
from deermind.foundation.ai import store as ai_store
from deermind.foundation.system.executions import commands, store
from deermind.foundation.system.executions.contracts import Caller, Entry, Registry
from deermind.spaces.domain.item_bank.proof_answers import (
    FixedQuestion,
    VerifiedAnswers,
    fixed_question,
    solve_blocker,
    verified_content,
)
from deermind.spaces.domain.item_bank.public import (
    MistakePreparation,
    NotebookItem,
    ProofAnswers,
    ProofReview,
)
from deermind.spaces.domain.public import QuestionCard

WORKFLOW = "domain.notebook_proof"
ACTOR = Ref(owner="domain", type="service", id="notebook_proof")
PENDING = MistakePreparation(status="pending", message="正在核对原题的答案和解法。")
READY = MistakePreparation(status="ready", message="原题已准备好。")
BLOCKED = MistakePreparation(status="blocked", message="暂时无法核实这道题，可以先查看原题或提问。")


class NotebookProofs:
    def __init__(
        self,
        engine: AsyncEngine,
        queue: str,
        config: Callable[[AsyncConnection], Awaitable[ExecutionConfig]],
    ) -> None:
        self.engine = engine
        self.config = config
        self.registry = Registry(
            [
                Entry(
                    "domain",
                    WORKFLOW,
                    "ai_operation",
                    Ref(owner="domain", type="operation", id=WORKFLOW, version=1),
                    WORKFLOW,
                    queue,
                    self._lock,
                    self._check,
                    self._finalize,
                )
            ]
        )

    @staticmethod
    async def _lock(db: AsyncConnection, kind: str, item: UUID) -> None:
        if kind != "bank_item" or not await db.scalar(
            text("SELECT 1 FROM domain.bank_entry WHERE item_id=:item FOR UPDATE"),
            {"item": item},
        ):
            raise PermissionError("未找到原题。")

    @staticmethod
    async def _check(
        db: AsyncConnection, work: Execution, _grant: Authorization, action: str
    ) -> None:
        if action in {"read", "cancel"}:
            return
        if not await db.scalar(
            text("""
            SELECT 1 FROM domain.item_proof p JOIN domain.bank_entry e ON e.item_id=p.item_id
            WHERE p.proof_ref=:id AND p.item_id=:item AND p.version=:version
              AND p.state='running' AND e.status<>'retired'
        """),
            {"id": work.execution_id, "item": work.scope_id, "version": work.input_ref.version},
        ):
            raise PermissionError("原题已停用或核对已结束。")

    @staticmethod
    async def _finalize(
        db: AsyncConnection, work: Execution, state: State, _result: Ref | None
    ) -> None:
        if state != "completed":
            await db.execute(
                text("""
                UPDATE domain.item_proof SET state='rejected',
                    blocked_reason='本次核对未完成，请稍后再试。'
                WHERE proof_ref=:id AND state='running'
            """),
                {"id": work.execution_id},
            )

    async def prepare(
        self, db: AsyncConnection, course: UUID, item: NotebookItem, request: UUID
    ) -> MistakePreparation:
        """调用方按课程、空间顺序取得锁并核本人来源。轮询同一请求永不重启工作。"""
        await self._lock(db, "bank_item", item.item_id)
        fixed = await fixed_question(db, course, item.item_id, item.version, item.strict_key)
        if not fixed or fixed.conflict or fixed.content.card() != item.card:
            return BLOCKED
        if fixed.ready:
            return READY
        params = {
            "course": course,
            "item": item.item_id,
            "version": item.version,
            "key": item.strict_key,
            "request": request,
        }
        prior = await db.scalar(
            text("""
            SELECT COALESCE(blocked_reason,state) FROM domain.item_proof
            WHERE item_id=:item AND version=:version AND strict_key=:key AND :request=ANY(requests)
        """),
            params,
        )
        if prior:
            if prior == "running":
                return PENDING
            return (
                BLOCKED
                if prior == "rejected"
                else MistakePreparation(status="blocked", message=prior)
            )
        if await db.scalar(
            text("""
            UPDATE domain.item_proof SET requests=array_append(requests,:request)
            WHERE item_id=:item AND version=:version AND strict_key=:key AND state='running'
            RETURNING proof_ref
        """),
            params,
        ):
            return PENDING
        config = await self.config(db)
        identity = uuid4()
        await db.execute(
            text("""
            INSERT INTO domain.item_proof
                (proof_ref,course_id,item_id,version,strict_key,requests,state)
            VALUES (:id,:course,:item,:version,:key,ARRAY[CAST(:request AS uuid)],'running')
        """),
            {**params, "id": identity},
        )
        source = Ref(owner="domain", type="bank_item", id=str(item.item_id), version=item.version)
        seconds = sum(c.profile.timeout_seconds or 180 for c in config.purpose_bindings.values())
        execution = await store.accept(
            db,
            self.registry,
            Caller(
                ACTOR, "domain", frozenset({("bank_item", item.item_id)}), frozenset({"accept"})
            ),
            entry_name=WORKFLOW,
            scope_kind="bank_item",
            scope_id=item.item_id,
            acceptance_key=str(identity),
            input_ref=source,
            basis_refs=[source],
            seconds=seconds + 90,
            ai_config_ref=identity,
        )
        await ai_store.pin(db, execution, config)
        return PENDING

    @staticmethod
    async def _fixed(db: AsyncConnection, work: Execution) -> FixedQuestion:
        row = (
            await db.execute(
                text("""
                SELECT course_id,item_id,version,strict_key FROM domain.item_proof
                WHERE proof_ref=:id AND state='running'
            """),
                {"id": work.execution_id},
            )
        ).one()
        fixed = await fixed_question(db, row.course_id, row.item_id, row.version, row.strict_key)
        if not fixed or fixed.conflict:
            raise PermissionError("原题不可用。")
        return fixed

    async def question(
        self, run: RunInput, solved: ProofAnswers | None = None
    ) -> QuestionCard | None:
        async with self.engine.begin() as db:
            work = await store.active(db, self.registry, run, "step")
            fixed = await self._fixed(db, work)
            if solved is not None and solve_blocker(fixed, solved):
                return None
            return fixed.content.card()

    async def save(
        self,
        run: RunInput,
        solved: ProofAnswers,
        reviewed: ProofReview | None,
        solve_candidate: UUID,
        review_candidate: UUID | None,
    ) -> None:
        async with self.engine.begin() as db:
            work = await store.lock_owned(db, self.registry, run.execution_id)
            if work.state == "completed":
                return
            await store.active(db, self.registry, run, "finish")
            fixed = await self._fixed(db, work)
            if (reviewed is None) != (review_candidate is None):
                raise ValueError("核验记录不完整")
            reason = solve_blocker(fixed, solved)
            body = None
            if not reason:
                if reviewed is None:
                    raise ValueError("可作答的原题缺少核验回执")
                try:
                    verified_content(fixed.content, solved, reviewed, fixed.approved)
                except ValueError:
                    reason = "答案、解法或判据未能通过核验，暂时不能重做，可以先查看原题或提问。"
                else:
                    body = VerifiedAnswers(solved=solved, reviewed=reviewed).model_dump_json()
            await commands.complete(
                db,
                self.registry,
                run,
                Ref(owner="domain", type="item_proof", id=str(work.execution_id)),
            )
            await db.execute(
                text("""
                UPDATE domain.item_proof SET solve_candidate=:solve,review_candidate=:review,
                    answers=CAST(:answers AS jsonb),state=:state,blocked_reason=:reason,
                    verified_at=CASE WHEN :ok THEN clock_timestamp() END
                WHERE proof_ref=:id AND state='running'
            """),
                {
                    "id": work.execution_id,
                    "solve": solve_candidate,
                    "review": review_candidate,
                    "state": "verified" if body else "rejected",
                    "answers": body,
                    "reason": reason,
                    "ok": bool(body),
                },
            )
