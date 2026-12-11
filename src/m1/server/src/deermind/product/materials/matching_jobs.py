"""把固定题版与本课程模型逐项比对，按版本去重，失败可单题重试。"""

from uuid import UUID, uuid4

from deermind.abstractions.ai.contracts import ExecutionConfig
from deermind.abstractions.encoding import canonical_json
from deermind.abstractions.events import FactModel, Ref
from deermind.abstractions.executions import Authorization, Execution, RunInput, State
from deermind.abstractions.hashing import digest
from deermind.foundation.ai import store as ai_store
from deermind.foundation.system.executions import commands, store
from deermind.foundation.system.executions.contracts import Caller, Entry, Registry
from deermind.foundation.system.public.errors import RequestError
from deermind.product.materials.editions import MaterialEditions, read_edition
from deermind.product.materials.item_matching import prepare_tasks, task_batches
from deermind.product.materials.teaching_model import published_task_id
from deermind.product.public.material_editions import Edition, ModelTask, TeachingModel
from deermind.spaces.domain.item_bank.public import BankItemView, MatchingBank
from deermind.spaces.domain.public import BankTaskAssignment, JsonUuid, TaskRef
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncConnection

MATCH = "product.match_course_item"


class MatchRequest(FactModel):
    model_id: JsonUuid
    item_id: JsonUuid | None = None


class MatchAcceptance(FactModel):
    queued: int


class MatchStatus(FactModel):
    pending: int
    running: int
    completed: int
    failed: int
    last_error: str | None


def signature(tasks: list[ModelTask]) -> str:
    """只在影响题目适配的任务定义改变时重新付费比对。"""
    return "v5-" + digest(
        [
            t.model_dump(
                mode="json",
                include={
                    "key",
                    "name",
                    "description",
                    "expected_output",
                    "completion_conditions",
                    "insufficient_example",
                    "requirements",
                },
            )
            for t in tasks
        ]
    )


def assessment_mode(item: BankItemView) -> str:
    """无判据题获准练习不改变评价资格，无须再次调用模型。"""
    return (
        "/approved"
        if (
            item.selected_version == item.version
            and any(unit.answer_basis for unit in item.content.units)
        )
        else "/draft"
    )


def item_links(model: TeachingModel, item: BankItemView) -> list[BankTaskAssignment]:
    return [
        a for a in model.item_links if (a.item_id, a.item_version) == (item.item_id, item.version)
    ]


class ItemMatching:
    def __init__(
        self,
        editions: MaterialEditions,
        bank: MatchingBank[AsyncConnection],
        config: ExecutionConfig | None,
        queue: str,
        workflow_name: str,
    ) -> None:
        self.editions = editions
        self.bank = bank
        self.config = config
        self.registry = Registry(
            [
                Entry(
                    "product",
                    MATCH,
                    "ai_operation",
                    Ref(owner="product", type="operation", id=MATCH, version=3),
                    workflow_name,
                    queue,
                    self.lock,
                    self.check,
                    self.finalize,
                )
            ]
        )

    async def lock(self, db: AsyncConnection, kind: str, key: UUID) -> None:
        if kind != "course_item_match" or not await db.scalar(
            text("SELECT job_id FROM product.item_match_job WHERE job_id=:key FOR UPDATE"),
            {"key": key},
        ):
            raise PermissionError("配题工作不存在。")

    async def check(
        self, db: AsyncConnection, work: Execution, grant: Authorization, action: str
    ) -> None:
        if work.scope_id != UUID(work.input_ref.id) or grant.owner != "product":
            raise PermissionError("配题工作范围不符。")

    async def finalize(
        self, db: AsyncConnection, work: Execution, state: State, result: Ref | None
    ) -> None:
        if state in {"failed", "cancelled"}:
            await db.execute(
                text("""
                UPDATE product.item_match_job SET state='failed', updated_at=clock_timestamp(),
                error=CASE WHEN error='' THEN '配题运行未完成，可重新比对。' ELSE error END
                WHERE job_id=:key AND state<>'completed'
            """),
                {"key": work.scope_id},
            )

    async def model(
        self, db: AsyncConnection, course: UUID, model_id: UUID | None
    ) -> Edition | None:
        row = (
            await db.execute(
                text("""
            SELECT e.textbook_id,e.edition_id FROM product.material_edition e
            JOIN product.textbook b USING(textbook_id)
            WHERE b.course_id=:course AND e.kind='extraction' AND e.status IN ('draft','published')
            AND (CAST(:model AS uuid) IS NULL OR e.edition_id=:model)
            ORDER BY e.number DESC LIMIT 1
        """),
                {"course": course, "model": model_id},
            )
        ).one_or_none()
        if not row:
            if model_id:
                raise RequestError(422, "unknown_model", "所选模型不属于本课程或已不可用。")
            return None
        return await read_edition(db, row.textbook_id, row.edition_id)

    async def enqueue(
        self,
        db: AsyncConnection,
        course: UUID,
        actor: Ref,
        model_id: UUID | None,
        item_id: UUID | None,
    ) -> int:
        edition = await self.model(db, course, model_id)
        if not edition or not isinstance(edition.teaching, TeachingModel):
            return 0
        tasks = prepare_tasks(edition.teaching.tasks)
        if not tasks:
            return 0
        task_signature = signature(tasks)
        items = await self.bank.matching_items(db, course, item_id)
        count = 0
        for item in items:
            fingerprint = task_signature + assessment_mode(item)
            job = await db.scalar(
                text("""
                INSERT INTO product.item_match_job(job_id,course_id,model_id,item_id,item_version,
                    task_digest,existing_links,state) VALUES(:new,:course,:model,:item,:v,:digest,
                    CAST(:links AS jsonb),'pending')
                ON CONFLICT (model_id,item_id,item_version,task_digest) DO UPDATE SET
                    existing_links=excluded.existing_links,state='pending',error='',
                    updated_at=clock_timestamp() WHERE product.item_match_job.state='failed'
                RETURNING job_id
            """),
                {
                    "new": uuid4(),
                    "course": course,
                    "model": edition.edition_id,
                    "item": item.item_id,
                    "v": item.version,
                    "digest": fingerprint,
                    "links": canonical_json(
                        [a.model_dump(mode="json") for a in item_links(edition.teaching, item)]
                    ),
                },
            )
            if not job:
                continue
            if self.config is None:
                await db.execute(
                    text("""
                    UPDATE product.item_match_job SET state='failed',error='教材模型服务未配置。'
                    WHERE job_id=:job
                """),
                    {"job": job},
                )
                continue
            request = uuid4()
            ref = Ref(owner="product", type="item_match", id=str(job))
            # 运行、预算和待派发命令随题目或模型的原事务提交。
            cfg = self.config
            # 一批至多 4 个设问，正例每三组复核一次，调用预算含一次结构修复。
            batches = sum(
                1 + (min(4, len(item.content.units) - start) * len(batch) + 2) // 3
                for start in range(0, len(item.content.units), 4)
                for batch in task_batches(tasks)
            )
            budget = cfg.budget.model_copy(
                update={
                    "max_model_requests": max(cfg.budget.max_model_requests, batches * 2),
                    "max_total_tokens": max(
                        cfg.budget.max_total_tokens,
                        batches * 2 * (cfg.budget.max_input_tokens + cfg.budget.max_output_tokens),
                    ),
                }
            )
            work = await store.accept(
                db,
                self.registry,
                Caller(
                    actor, "product", frozenset({("course_item_match", job)}), frozenset({"accept"})
                ),
                entry_name=MATCH,
                scope_kind="course_item_match",
                scope_id=job,
                acceptance_key=str(request),
                input_ref=ref,
                seconds=max(1200, batches * 180),
                basis_refs=[
                    Ref(
                        owner="domain", type="bank_item", id=str(item.item_id), version=item.version
                    ),
                    Ref(owner="product", type="material_edition", id=str(edition.edition_id)),
                ],
                ai_config_ref=request,
            )
            await ai_store.pin(db, work, cfg.model_copy(update={"budget": budget}))
            count += 1
        return count

    async def status(self, course: UUID, model: UUID) -> MatchStatus:
        async with self.editions.engine.connect() as db:
            edition = await self.model(db, course, model)
            key = (
                signature(prepare_tasks(edition.teaching.tasks))
                if edition and isinstance(edition.teaching, TeachingModel)
                else ""
            )
            rows = (
                await db.execute(
                    text("""
                SELECT j.state,j.error FROM product.item_match_job j
                JOIN domain.object_identity i ON i.object_id=j.item_id
                    AND i.head_version=j.item_version
                JOIN domain.object_version v ON v.object_id=i.object_id AND v.version=i.head_version
                JOIN domain.bank_entry b ON b.item_id=j.item_id AND b.status<>'retired'
                WHERE j.course_id=:c AND j.model_id=:m AND j.task_digest=(:digest || CASE
                  WHEN b.selected_version=j.item_version AND EXISTS (
                    SELECT 1 FROM jsonb_array_elements(v.content->'units') u
                    WHERE length(trim(u->>'answer_basis'))>0)
                  THEN '/approved' ELSE '/draft' END)
                ORDER BY j.updated_at DESC
            """),
                    {"c": course, "m": model, "digest": key},
                )
            ).all()
            states = [r.state for r in rows]
            return MatchStatus(
                pending=states.count("pending"),
                running=states.count("running"),
                completed=states.count("completed"),
                failed=states.count("failed"),
                last_error=next((r.error for r in rows if r.error), None),
            )

    async def inputs(
        self, db: AsyncConnection, run: RunInput
    ) -> tuple[UUID, Edition, BankItemView]:
        work = await store.active(db, self.registry, run, "finish")
        row = (
            await db.execute(
                text("""
            UPDATE product.item_match_job SET state='running',updated_at=clock_timestamp()
            WHERE job_id=:job RETURNING *
        """),
                {"job": work.scope_id},
            )
        ).one()
        edition = await self.model(db, row.course_id, row.model_id)
        items = await self.bank.matching_items(db, row.course_id, row.item_id)
        if (
            not edition
            or not isinstance(edition.teaching, TeachingModel)
            or not items
            or (
                items[0].version != row.item_version
                or signature(prepare_tasks(edition.teaching.tasks)) + assessment_mode(items[0])
                != row.task_digest
            )
        ):
            raise ValueError("任务要求或题目版本已变化，请重新配题。")
        return row.course_id, edition, items[0]

    async def apply(
        self, db: AsyncConnection, run: RunInput, matches: list[BankTaskAssignment]
    ) -> None:
        if (await store.lock_owned(db, self.registry, run.execution_id)).state == "completed":
            return
        course, edition, item = await self.inputs(db, run)
        assert isinstance(edition.teaching, TeachingModel)
        actor = (await store.authorization(db, run.execution_id)).initiator_ref
        if edition.status == "draft":
            # 与人工编辑使用同一把教材锁，多个配题工作只替换自己负责的固定题版。
            await db.execute(
                text("""SELECT i.import_id FROM product.material_import i
                JOIN product.textbook b USING(import_id)
                WHERE b.textbook_id=:book FOR UPDATE OF i"""),
                {"book": edition.textbook_id},
            )
            _, edition, item = await self.inputs(db, run)
            assert isinstance(edition.teaching, TeachingModel)
        if edition.status == "draft":
            initial = await db.scalar(
                text("SELECT existing_links FROM product.item_match_job WHERE job_id=:j"),
                {"j": UUID(run.input_ref.id)},
            )
            current = item_links(edition.teaching, item)
            if [a.model_dump(mode="json") for a in current] != initial:
                raise ValueError("管理员已调整本题配题，请核对后重试。")
            existing = {(a.task_key, a.unit_key) for a in current if a.origin == "manual"}
            additions = [a for a in matches if (a.task_key, a.unit_key) not in existing]
            retained = [
                a
                for a in edition.teaching.item_links
                if a.item_id != item.item_id or a.origin == "manual"
            ]
            if additions or any(
                a.origin == "automatic" and a.item_id == item.item_id
                for a in edition.teaching.item_links
            ):
                teaching = edition.teaching.model_copy(
                    update={
                        "tasks": prepare_tasks(edition.teaching.tasks),
                        "item_links": [*retained, *additions],
                    }
                )
                await self.editions.persist(
                    db,
                    actor,
                    edition.model_copy(
                        update={"revision": edition.revision + 1, "teaching": teaching}
                    ),
                    run.execution_id,
                )
        else:
            refs = {
                t.key: TaskRef(
                    kind="task", object_id=published_task_id(edition.edition_id, t.key), version=1
                )
                for t in edition.teaching.tasks
            }
            await self.bank.add_published_matches(
                db, course, actor, run.execution_id, item, refs, matches
            )
        await db.execute(
            text(
                "UPDATE product.item_match_job SET state='completed',error='',"
                "updated_at=clock_timestamp() WHERE job_id=:j"
            ),
            {"j": UUID(run.input_ref.id)},
        )
        await commands.complete(db, self.registry, run, run.input_ref)
