"""暂存批次行锁串行化同批的识别、修订、确认与释放。"""

from uuid import UUID

from deermind.abstractions.encoding import canonical_json
from deermind.abstractions.files import FileBytes
from deermind.foundation.system.public.errors import RequestError
from deermind.product.notebook.candidates import Draft, Position
from deermind.product.notebook.public import (
    RecognitionBatch,
    RecognitionCandidate,
    RecognitionCandidateRef,
    RecognitionImage,
    RecognitionJob,
)
from sqlalchemy import text
from sqlalchemy.engine import RowMapping
from sqlalchemy.ext.asyncio import AsyncConnection


def conflict() -> RequestError:
    return RequestError(409, "revision_conflict", "请求或原题已变化，请刷新。")


async def batch(
    db: AsyncConnection,
    account: UUID,
    scope: UUID,
    course: UUID,
    adoption: UUID,
    batch_id: UUID,
    *,
    allow_closed: bool = False,
) -> RowMapping:
    row = (
        (
            await db.execute(
                text("""
                SELECT *, expires_at<=clock_timestamp() AS expired
                FROM product.recognition_batches
                WHERE batch_id=:b AND scope_id=:s AND account_id=:a FOR UPDATE
            """),
                dict(b=batch_id, s=scope, a=account),
            )
        )
        .mappings()
        .one_or_none()
    )
    if row is None:
        raise RequestError(404, "not_found", "找不到这次上传。")
    if row.expired:
        raise RequestError(410, "expired", "本次上传已过期，请重新选图。")
    if (
        row.course_id != course
        or row.adoption_id != adoption
        or (row.close_request and not allow_closed)
    ):
        raise conflict()
    return row


async def image(db: AsyncConnection, batch_id: UUID, image_id: UUID) -> RowMapping:
    row = (
        (
            await db.execute(
                text("SELECT * FROM product.recognition_images WHERE batch_id=:b AND image_id=:i"),
                dict(b=batch_id, i=image_id),
            )
        )
        .mappings()
        .one_or_none()
    )
    if row is None:
        raise RequestError(404, "not_found", "找不到本次上传的照片。")
    return row


def uploaded(row: RowMapping) -> FileBytes:
    if not row.staged_key:
        raise RequestError(409, "image_unavailable", "请先完成上传。")
    return FileBytes(row.staged_key, f"{row.staged_key.hex}.blob", row.size, row.digest)


async def locate(
    db: AsyncConnection, batch_id: UUID, ref: RecognitionCandidateRef, *, work: UUID | None = None
) -> Position:
    row = (
        (
            await db.execute(
                text(
                    "SELECT * FROM product.recognition_candidates "
                    "WHERE batch_id=:b AND candidate_id=:c"
                ),
                dict(b=batch_id, c=ref.candidate_id),
            )
        )
        .mappings()
        .one_or_none()
    )
    if row is None:
        raise RequestError(404, "not_found", "找不到本次上传的题目。")
    candidate = RecognitionCandidate.model_validate_json(canonical_json(row.content))
    if work is not None:
        if (
            row.work_id != work
            or candidate.revision != ref.revision + 1
            or candidate.state != "running"
        ):
            raise conflict()
    elif candidate.revision != ref.revision:
        raise conflict()
    return Position(view=candidate, draft=Draft.model_validate_json(canonical_json(row.draft)))


async def save_position(
    db: AsyncConnection, batch_id: UUID, work: UUID, position: Position
) -> None:
    """调用方持有批次锁并已验证当前修订，旧识别任务不得覆盖新位置。"""
    await db.execute(
        text("""
            INSERT INTO product.recognition_candidates (batch_id,candidate_id,work_id,content,draft)
            VALUES (:b,:c,:w,CAST(:v AS jsonb),CAST(:d AS jsonb))
            ON CONFLICT(candidate_id) DO UPDATE SET
                content=excluded.content, draft=excluded.draft, work_id=excluded.work_id
            WHERE product.recognition_candidates.batch_id=excluded.batch_id
        """),
        dict(
            b=batch_id,
            c=position.view.candidate_id,
            w=work,
            v=position.view.model_dump_json(),
            d=position.draft.model_dump_json(),
        ),
    )


async def read_batch(db: AsyncConnection, row: RowMapping) -> RecognitionBatch:
    args = dict(b=row.batch_id)
    images = await db.execute(
        text(
            "SELECT image_id,staged_key FROM product.recognition_images "
            "WHERE batch_id=:b ORDER BY created_at,image_id"
        ),
        args,
    )
    jobs = await db.execute(
        text(
            "SELECT work_id,image_id,state,issues FROM product.recognition_jobs "
            "WHERE batch_id=:b ORDER BY created_at,work_id"
        ),
        args,
    )
    candidates = await db.scalars(
        text(
            "SELECT content FROM product.recognition_candidates "
            "WHERE batch_id=:b ORDER BY created_at,candidate_id"
        ),
        args,
    )
    return RecognitionBatch(
        batch_id=row.batch_id,
        state="closed" if row.close_request else "open",
        expires_at=row.expires_at,
        images=[
            RecognitionImage(image_id=i.image_id, uploaded=i.staged_key is not None) for i in images
        ],
        jobs=[RecognitionJob.model_validate(j) for j in jobs.mappings()],
        candidates=[
            RecognitionCandidate.model_validate_json(canonical_json(c)) for c in candidates
        ],
    )
