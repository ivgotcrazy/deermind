"""单图识别操作。工作、候选修订与受理配置同事务固定，图片与模型请求在锁外读取。"""

from collections.abc import Awaitable, Callable
from dataclasses import dataclass
from uuid import UUID, uuid4

from deermind.abstractions.ai.contracts import ExecutionConfig
from deermind.abstractions.encoding import canonical_json
from deermind.abstractions.events import Ref
from deermind.abstractions.executions import Authorization, Execution, RunInput, State
from deermind.abstractions.files import FileBytes, FileStorage
from deermind.foundation.ai import store as ai_store
from deermind.foundation.system.executions import commands, store
from deermind.foundation.system.executions.contracts import Caller, Entry, Registry
from deermind.product.notebook import positions
from deermind.product.notebook.candidates import Position, input_region
from deermind.product.notebook.public import RecognitionJob, RecognizeImage
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncConnection, AsyncEngine

NAME = "product.notebook_recognize"
WORKFLOW = "product.recognize_original"


@dataclass(frozen=True)
class Source:
    batch_id: UUID
    adoption_id: UUID
    scope_id: UUID
    image: FileBytes
    command: RecognizeImage
    previous: Position | None

    @property
    def region(self) -> list[int] | None:
        return input_region(self.command, self.previous)


async def _lock(db: AsyncConnection, kind: str, scope: UUID) -> None:
    """空间优先，避免与检测和同批确认逆序取锁。"""
    if kind != "learning_space" or not await db.scalar(
        text("SELECT space_id FROM product.learning_space WHERE space_id=:s FOR UPDATE"),
        dict(s=scope),
    ):
        raise PermissionError("Unknown learning space")


async def _check(db: AsyncConnection, work: Execution, auth: Authorization, action: str) -> None:
    valid = await db.scalar(
        text("""
            SELECT TRUE FROM product.recognition_jobs j
            JOIN product.recognition_batches b USING(batch_id)
            JOIN product.learning_space s ON s.space_id=b.scope_id
            WHERE j.work_id=:w AND b.scope_id=:s AND b.account_id=:a AND s.student_id=b.account_id
                AND b.adoption_id=s.current_adoption_ref AND j.state='running'
                AND b.close_request IS NULL AND b.expires_at>clock_timestamp()
            FOR UPDATE OF b
        """),
        dict(w=work.execution_id, s=work.scope_id, a=UUID(auth.initiator_ref.id)),
    )
    if not valid or work.input_ref.id != str(work.execution_id) or action == "retry":
        raise PermissionError("Stale recognition")


async def _finalize(db: AsyncConnection, work: Execution, state: State, _: Ref | None) -> None:
    """只有意外中止或识别不到替换内容时，原位置还会停在 running。"""
    args = dict(w=work.execution_id)
    if state != "completed":
        await db.execute(
            text("""
                UPDATE product.recognition_jobs SET state='failed',
                    issues='["本次识别未完成，请重新框选或稍后重试。"]'
                WHERE work_id=:w AND state='running'
            """),
            args,
        )
    await db.execute(
        text("""
            UPDATE product.recognition_candidates SET content=content||'{"state":"failed"}'::jsonb
            WHERE work_id=:w AND content->>'state'='running'
        """),
        args,
    )


class RecognitionOperation:
    def __init__(
        self,
        engine: AsyncEngine,
        queue: str,
        files: FileStorage,
        config: Callable[[AsyncConnection], Awaitable[ExecutionConfig]],
    ) -> None:
        self.engine = engine
        self.files = files
        self.config = config
        self.registry = Registry(
            [
                Entry(
                    "product",
                    NAME,
                    "ai_operation",
                    Ref(owner="product", type="operation", id=NAME, version=1),
                    WORKFLOW,
                    queue,
                    _lock,
                    _check,
                    _finalize,
                )
            ]
        )

    async def accept(
        self, db: AsyncConnection, student: UUID, scope: UUID, batch: UUID, command: RecognizeImage
    ) -> RecognitionJob:
        """由当前学生的批次行锁保护受理幂等及原修订占用。"""
        args = dict(b=batch, r=command.request_id)
        existing = (
            (
                await db.execute(
                    text(
                        "SELECT * FROM product.recognition_jobs WHERE batch_id=:b AND request_id=:r"
                    ),
                    args,
                )
            )
            .mappings()
            .one_or_none()
        )
        if existing:
            if existing.command != command.model_dump(mode="json"):
                raise positions.conflict()
            return RecognitionJob.model_validate(existing)
        positions.uploaded(await positions.image(db, batch, command.image_id))
        pending = None
        if command.replaces:
            current = await positions.locate(db, batch, command.replaces)
            pending = current.replacement(command)
        work = uuid4()
        config = await self.config(db)
        await db.execute(
            text("""
                INSERT INTO product.recognition_jobs(work_id,batch_id,request_id,image_id,command)
                VALUES (:w,:b,:r,:image,CAST(:body AS jsonb))
            """),
            dict(**args, w=work, image=command.image_id, body=command.model_dump_json()),
        )
        if pending:
            await positions.save_position(db, batch, work, pending)
        actor = Ref(owner="product", type="account", id=str(student))
        accepted = await store.accept(
            db,
            self.registry,
            Caller(actor, "product", frozenset({("learning_space", scope)}), frozenset({"accept"})),
            entry_name=NAME,
            scope_kind="learning_space",
            scope_id=scope,
            acceptance_key=str(work),
            input_ref=Ref(owner="product", type="recognition", id=str(work)),
            seconds=(config.purpose_bindings["notebook_recognize"].profile.timeout_seconds or 160)
            + 90,
            basis_refs=[Ref(owner="product", type="recognition_image", id=str(command.image_id))],
            ai_config_ref=work,
        )
        await ai_store.pin(db, accepted, config)
        return RecognitionJob(work_id=work, image_id=command.image_id, state="running", issues=[])

    async def source(self, run: RunInput) -> Source:
        """读取本次任务绑定的图片及更正。只有该次修订仍可继续时允许读回。"""
        async with self.engine.begin() as db:
            work = await store.active(db, self.registry, run, "step")
            row = (
                await db.execute(
                    text("""
                    SELECT j.command,j.batch_id,b.adoption_id FROM product.recognition_jobs j
                    JOIN product.recognition_batches b USING(batch_id) WHERE j.work_id=:w
                """),
                    dict(w=run.execution_id),
                )
            ).one()
            command = RecognizeImage.model_validate_json(canonical_json(row.command))
            image = positions.uploaded(await positions.image(db, row.batch_id, command.image_id))
            previous = None
            if command.replaces:
                previous = await positions.locate(
                    db,
                    row.batch_id,
                    command.replaces,
                    work=run.execution_id,
                )
            return Source(row.batch_id, row.adoption_id, work.scope_id, image, command, previous)

    async def finish(
        self,
        run: RunInput,
        source: Source,
        results: list[Position],
        issues: list[str],
        candidate: UUID,
    ) -> None:
        """模型产物不直接入本。同一事务封存工作和可由学生选择的修订。"""
        async with self.engine.begin() as db:
            work = await store.lock_owned(db, self.registry, run.execution_id)
            if work.state == "completed":
                return
            await store.active(db, self.registry, run, "finish")
            if source.command.replaces:
                await positions.locate(
                    db, source.batch_id, source.command.replaces, work=run.execution_id
                )
            for result in results:
                await positions.save_position(db, source.batch_id, run.execution_id, result)
            await commands.complete(
                db,
                self.registry,
                run,
                Ref(owner="ai", type="candidate", id=str(candidate)),
            )
            await db.execute(
                text("""
                    UPDATE product.recognition_jobs
                    SET state='completed',issues=CAST(:issues AS jsonb)
                    WHERE work_id=:w
                """),
                dict(w=run.execution_id, issues=canonical_json(issues)),
            )
