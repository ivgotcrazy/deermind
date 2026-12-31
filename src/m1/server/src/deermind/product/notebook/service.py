"""本人的识别批次与照片。图像 I/O 在空间事务外完成，登记时和落盘后均复查身份。"""

import asyncio
from collections.abc import AsyncIterator, Awaitable, Callable
from hashlib import sha256
from io import BytesIO
from uuid import UUID, uuid4

from deermind.foundation.system.public.errors import RequestError
from deermind.product.notebook import positions
from deermind.product.notebook.operation import RecognitionOperation
from deermind.product.notebook.public import (
    RecognitionBatch,
    RecognitionCandidate,
    RecognitionCandidateRef,
    RecognitionImage,
    RecognitionJob,
    RecognitionRequest,
    RecognizeImage,
    RegisterRecognitionImage,
)
from deermind.product.public.authentication import AccountView
from deermind.product.public.courses import AdoptionView
from sqlalchemy import text
from sqlalchemy.engine import RowMapping
from sqlalchemy.ext.asyncio import AsyncConnection

LIMIT = 8 * 1024 * 1024
type Authorize = Callable[[AsyncConnection, AccountView, UUID], Awaitable[AdoptionView]]


async def lock_candidate(
    db: AsyncConnection,
    *,
    account: AccountView,
    scope: UUID,
    course: UUID,
    adoption: UUID,
    batch_id: UUID,
    candidate: RecognitionCandidateRef,
) -> RecognitionCandidate:
    """确认事务已经锁定课程与空间，再核对本批当前题面。"""
    await positions.batch(db, account.account_id, scope, course, adoption, batch_id)
    position = await positions.locate(db, batch_id, candidate)
    if position.view.state != "ready":
        raise positions.conflict()
    return position.view


async def mark_confirmed(
    db: AsyncConnection, batch_id: UUID, candidate: RecognitionCandidateRef
) -> None:
    """只在本次确认或待审核回执能够同事务落库时消费该修订。"""
    changed = await db.scalar(
        text("""
            UPDATE product.recognition_candidates
            SET content=content||'{"state":"confirmed"}'::jsonb
            WHERE batch_id=:b AND candidate_id=:c AND content->>'state'='ready'
                AND CAST(content->>'revision' AS int)=:r RETURNING candidate_id
        """),
        dict(b=batch_id, c=candidate.candidate_id, r=candidate.revision),
    )
    if not changed:
        raise positions.conflict()


async def collect(
    row: RowMapping, media: str, chunks: AsyncIterator[bytes], declared: int | None
) -> bytes:
    """大小和摘要都须匹配，不能依赖可省略的 Content-Length。"""
    if row.media != media:
        raise RequestError(415, "invalid_image", "照片格式与登记不符。")
    if declared is not None and declared > row.size:
        raise RequestError(413, "payload_too_large", "照片超过登记大小。")
    body = bytearray()
    async for chunk in chunks:
        if len(body) + len(chunk) > row.size:
            raise RequestError(413, "payload_too_large", "照片超过登记大小。")
        body.extend(chunk)
    if (
        (declared is not None and len(body) != declared)
        or len(body) != row.size
        or (sha256(body).hexdigest() != row.digest)
    ):
        raise RequestError(409, "image_conflict", "照片与登记不符，请重新选图。")
    return bytes(body)


async def _release(db: AsyncConnection, batch_id: UUID, request: UUID) -> list[UUID]:
    """保留本人批次回执，清除候选与上传登记。"""
    args = dict(b=batch_id, r=request)
    await db.execute(
        text("UPDATE product.recognition_batches SET close_request=:r WHERE batch_id=:b"), args
    )
    await db.execute(text("DELETE FROM product.recognition_candidates WHERE batch_id=:b"), args)
    await db.execute(text("DELETE FROM product.recognition_jobs WHERE batch_id=:b"), args)
    files = await db.scalars(
        text("DELETE FROM product.recognition_images WHERE batch_id=:b RETURNING staged_key"), args
    )
    return [key for key in files if key]


class Recognition:
    def __init__(
        self,
        operation: RecognitionOperation,
        authorize: Authorize,
        inspect: Callable[[bytes, str], None],
        discard: Callable[[UUID], None],
    ) -> None:
        self.operation = operation
        self.engine = operation.engine
        self.authorize = authorize
        self.inspect = inspect
        self.discard = discard
        self.running = asyncio.Semaphore(2)

    async def _batch(
        self,
        db: AsyncConnection,
        account: AccountView,
        scope: UUID,
        batch_id: UUID,
        *,
        allow_closed: bool = False,
    ) -> RowMapping:
        adopted = await self.authorize(db, account, scope)
        course = adopted.snapshot.course_id
        if not course:
            raise positions.conflict()
        return await positions.batch(
            db,
            account.account_id,
            scope,
            course,
            UUID(adopted.adoption_ref.id),
            batch_id,
            allow_closed=allow_closed,
        )

    async def create(
        self, account: AccountView, scope: UUID, command: RecognitionRequest
    ) -> RecognitionBatch:
        """同一空间与请求号返回原批次。顺带释放少量过期暂存，不阻塞其他活跃批次。"""
        async with self.engine.begin() as db:
            adopted = await self.authorize(db, account, scope)
            if not adopted.snapshot.course_id or not adopted.snapshot.extraction_id:
                raise positions.conflict()
            args = dict(
                b=uuid4(),
                s=scope,
                a=account.account_id,
                c=adopted.snapshot.course_id,
                v=UUID(adopted.adoption_ref.id),
                r=command.request_id,
            )
            batch_id = await db.scalar(
                text("""
                    INSERT INTO product.recognition_batches
                        (batch_id,scope_id,account_id,course_id,adoption_id,request_id)
                    VALUES (:b,:s,:a,:c,:v,:r)
                    ON CONFLICT(scope_id,request_id) DO UPDATE SET request_id=excluded.request_id
                    RETURNING batch_id
                """),
                args,
            )
            row = await positions.batch(
                db,
                account.account_id,
                scope,
                adopted.snapshot.course_id,
                UUID(adopted.adoption_ref.id),
                batch_id,
                allow_closed=True,
            )
            batch = await positions.read_batch(db, row)
            keys: list[UUID] = []
            for old in await db.scalars(
                text("""
                SELECT batch_id FROM product.recognition_batches
                WHERE expires_at<=clock_timestamp() AND close_request IS NULL
                ORDER BY expires_at LIMIT 8 FOR UPDATE SKIP LOCKED
            """)
            ):
                keys.extend(await _release(db, old, uuid4()))
        for key in keys:
            await asyncio.to_thread(self.discard, key)
        return batch

    async def close(
        self, account: AccountView, scope: UUID, batch_id: UUID, command: RecognitionRequest
    ) -> RecognitionBatch:
        async with self.engine.begin() as db:
            row = await self._batch(db, account, scope, batch_id, allow_closed=True)
            if row.close_request and row.close_request != command.request_id:
                raise positions.conflict()
            keys = await _release(db, batch_id, command.request_id)
            result = RecognitionBatch(
                batch_id=batch_id,
                state="closed",
                expires_at=row.expires_at,
                jobs=[],
                images=[],
                candidates=[],
            )
        for key in keys:
            await asyncio.to_thread(self.discard, key)
        return result

    async def read(self, account: AccountView, scope: UUID, batch_id: UUID) -> RecognitionBatch:
        async with self.engine.begin() as db:
            row = await self._batch(db, account, scope, batch_id, allow_closed=True)
            return await positions.read_batch(db, row)

    async def register(
        self, account: AccountView, scope: UUID, batch_id: UUID, command: RegisterRecognitionImage
    ) -> RecognitionImage:
        if command.size > LIMIT:
            raise RequestError(413, "payload_too_large", "照片请控制在 8 MiB 以内。")
        async with self.engine.begin() as db:
            await self._batch(db, account, scope, batch_id)
            row = (
                (
                    await db.execute(
                        text("""
                    INSERT INTO product.recognition_images
                        (batch_id,image_id,request_id,media,size,digest)
                    VALUES (:b,:i,:request_id,:media,:size,:digest)
                    ON CONFLICT(batch_id,request_id) DO UPDATE SET request_id=excluded.request_id
                    RETURNING *
                """),
                        {**command.model_dump(), "b": batch_id, "i": uuid4()},
                    )
                )
                .mappings()
                .one()
            )
            if (row.media, row.size, row.digest) != (command.media, command.size, command.digest):
                raise positions.conflict()
            return RecognitionImage(image_id=row.image_id, uploaded=row.staged_key is not None)

    async def upload(
        self,
        account: AccountView,
        scope: UUID,
        batch_id: UUID,
        image_id: UUID,
        media: str,
        chunks: AsyncIterator[bytes],
        declared: int | None,
    ) -> RecognitionImage:
        async with self.running:
            async with self.engine.begin() as db:
                await self._batch(db, account, scope, batch_id)
                row = await positions.image(db, batch_id, image_id)
            data = await collect(row, media, chunks, declared)
            ready = RecognitionImage(image_id=image_id, uploaded=True)
            if row.staged_key:
                return ready
            try:
                await asyncio.to_thread(self.inspect, data, media)
            except ValueError as exc:
                raise RequestError(
                    422, "invalid_image", "请上传清晰的单张 JPEG 或 PNG 照片。"
                ) from exc
            saved = await asyncio.to_thread(
                self.operation.files.save, BytesIO(data), max_bytes=len(data)
            )
            keep = False
            try:
                async with self.engine.begin() as db:
                    await self._batch(db, account, scope, batch_id)
                    row = await positions.image(db, batch_id, image_id)
                    if row.staged_key:
                        return ready
                    await db.execute(
                        text(
                            "UPDATE product.recognition_images SET staged_key=:k WHERE image_id=:i"
                        ),
                        dict(i=image_id, k=saved.file_id),
                    )
                keep = True
                return ready
            finally:
                if not keep:
                    await asyncio.to_thread(self.discard, saved.file_id)

    async def recognize(
        self, account: AccountView, scope: UUID, batch_id: UUID, command: RecognizeImage
    ) -> RecognitionJob:
        async with self.engine.begin() as db:
            await self._batch(db, account, scope, batch_id)
            return await self.operation.accept(db, account.account_id, scope, batch_id, command)
