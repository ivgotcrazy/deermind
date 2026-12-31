"""按已出示的小问暂存图片，随原答事务绑定文件。"""

import asyncio
from collections.abc import AsyncIterator, Callable
from datetime import UTC, datetime
from hashlib import sha256
from io import BytesIO
from uuid import UUID, uuid4

from deermind.abstractions.encoding import canonical_json
from deermind.abstractions.events import Ref
from deermind.abstractions.file_records import FileObject
from deermind.abstractions.files import FileBytes
from deermind.foundation.system.public.errors import RequestError
from deermind.product.public.authentication import AccountView
from deermind.spaces.domain.public import QuestionCard
from deermind.spaces.interaction import detection_page, history
from deermind.spaces.interaction.conversation import Conversation
from deermind.spaces.interaction.public import AnswerCommand, ImageStatus, RegisterImage
from pydantic import JsonValue
from sqlalchemy import text
from sqlalchemy.engine import RowMapping
from sqlalchemy.ext.asyncio import AsyncConnection


def state(row: RowMapping) -> ImageStatus:
    if row.expires_at and row.expires_at <= datetime.now(UTC):
        return ImageStatus(image_id=row.image_id, status="expired", expires_at=None)
    return ImageStatus(image_id=row.image_id, status=row.status, expires_at=row.expires_at)


def stored(row: RowMapping) -> FileBytes:
    if state(row).status not in {"ready", "bound"}:
        raise RequestError(409, "image_unavailable", "图片还没有上传完成或已过期。")
    return FileBytes(row.staged_key, f"{row.staged_key.hex}.blob", row.byte_count, row.sha256)


async def fetch(
    db: AsyncConnection, account: UUID, scope: UUID, image: UUID, lock: bool = False
) -> RowMapping:
    row = (
        (
            await db.execute(
                text(
                    "SELECT * FROM interaction.answer_images WHERE account_id=:a AND scope_id=:s "
                    "AND image_id=:i" + (" FOR UPDATE" if lock else "")
                ),
                dict(a=account, s=scope, i=image),
            )
        )
        .mappings()
        .one_or_none()
    )
    if row is None:
        raise RequestError(404, "not_found", "找不到作答照片。")
    return row


async def available(
    db: AsyncConnection, scope: UUID, use: UUID, key: str, round_ref: Ref | None = None
) -> None:
    current = await history.current(db, scope)
    activity = current.current_activity
    if not activity or activity.run_state != "active" or current.active_input_id:
        raise RequestError(409, "revision_conflict", "当前没有可以作答的题卡。")
    opened = current.current_round
    if opened and opened.state == "open":
        if opened.task_use_ref.id != str(use) or (round_ref and round_ref != opened.round_ref):
            raise RequestError(409, "round_closed", "本轮已经变更。")
    elif round_ref:
        raise RequestError(409, "round_closed", "本轮已经结束。")
    raw = await db.scalar(
        text("""
        SELECT method_conditions->'question_card' FROM interaction.task_uses t
        WHERE t.scope_id=:s AND task_use_id=:u AND t.activity_id=:a
        AND (purpose='practice' OR (purpose='detection' AND round_id=:r))
        AND NOT EXISTS(SELECT 1 FROM interaction.submissions WHERE task_use_ref=:u)
    """),
        dict(
            s=scope,
            u=use,
            a=activity.activity_ref.activity_id,
            r=UUID(opened.round_ref.id) if opened and opened.state == "open" else None,
        ),
    )
    if not raw or key not in {
        q.key for q in QuestionCard.model_validate_json(canonical_json(raw)).questions
    }:
        raise RequestError(409, "invalid_question", "请在当前未提交的题卡中选择小问。")


class AnswerImages:
    def __init__(
        self,
        conversation: Conversation,
        inspect: Callable[[bytes, str], None],
        discard: Callable[[UUID], None],
    ) -> None:
        self.service = conversation
        self.inspect = inspect
        self.discard = discard
        self.running = asyncio.Semaphore(2)

    async def expire(self) -> None:
        async with self.service.engine.begin() as db:
            rows = await db.execute(
                text("""
                SELECT image_id,staged_key FROM interaction.answer_images
                WHERE expires_at<=now() ORDER BY expires_at LIMIT 16 FOR UPDATE SKIP LOCKED
            """)
            )
            for row in rows:
                if row.staged_key:
                    await asyncio.to_thread(self.discard, row.staged_key)
                await db.execute(
                    text(
                        "UPDATE interaction.answer_images SET status='expired',"
                        "expires_at=NULL,staged_key=NULL WHERE image_id=:i"
                    ),
                    dict(i=row.image_id),
                )

    async def register(self, account: AccountView, scope: UUID, spec: RegisterImage) -> ImageStatus:
        try:
            use = UUID(spec.task_use_ref.id)
        except ValueError as exc:
            raise RequestError(422, "invalid_question", "题卡编号无效。") from exc
        if spec.task_use_ref != Ref(owner="interaction", type="task_use", id=str(use)):
            raise RequestError(422, "invalid_question", "需要题卡使用引用。")
        async with self.service.engine.begin() as db:
            await self.service.authorize(db, account, scope, True)
            await detection_page.check(db, scope, account.account_id)
            args = dict(
                s=scope,
                a=account.account_id,
                k=spec.request_id,
                u=use,
                unit=spec.unit_key,
                i=uuid4(),
                size=spec.byte_count,
                digest=spec.sha256,
                media=spec.media_type,
            )
            row = (
                (
                    await db.execute(
                        text(
                            "SELECT * FROM interaction.answer_images "
                            "WHERE scope_id=:s AND request_id=:k"
                        ),
                        args,
                    )
                )
                .mappings()
                .one_or_none()
            )
            if row:
                if (
                    row.account_id,
                    row.task_use_ref,
                    row.unit_key,
                    row.media_type,
                    row.byte_count,
                    row.sha256,
                ) != (
                    account.account_id,
                    use,
                    spec.unit_key,
                    spec.media_type,
                    spec.byte_count,
                    spec.sha256,
                ):
                    raise RequestError(409, "identity_conflict", "图片登记号已用于另一份内容。")
                return state(row)
            await available(db, scope, use, spec.unit_key, spec.round_ref)
            row = (
                (
                    await db.execute(
                        text("""
                INSERT INTO interaction.answer_images(image_id,request_id,account_id,scope_id,
                    task_use_ref,unit_key,media_type,byte_count,sha256,expires_at,status)
                VALUES (:i,:k,:a,:s,:u,:unit,:media,:size,:digest,
                  now()+interval '24 hours','pending')
                RETURNING *
            """),
                        args,
                    )
                )
                .mappings()
                .one()
            )
            return state(row)

    async def read(self, account: AccountView, scope: UUID, image: UUID) -> RowMapping:
        async with self.service.engine.connect() as db:
            await self.service.authorize(db, account, scope, False)
            await detection_page.check(db, scope, account.account_id)
            return await fetch(db, account.account_id, scope, image)

    async def status(self, account: AccountView, scope: UUID, image: UUID) -> ImageStatus:
        return state(await self.read(account, scope, image))

    async def content(self, account: AccountView, scope: UUID, image: UUID) -> tuple[str, bytes]:
        row = await self.read(account, scope, image)
        return row.media_type, await asyncio.to_thread(
            self.service.attachments.files.read, stored(row), max_bytes=row.byte_count
        )

    async def upload(
        self,
        account: AccountView,
        scope: UUID,
        image: UUID,
        media: str,
        chunks: AsyncIterator[bytes],
    ) -> ImageStatus:
        async with self.running:
            row = await self.read(account, scope, image)
            if state(row).status == "expired":
                raise RequestError(410, "expired", "请重新选择图片。")
            if media != row.media_type:
                raise RequestError(415, "invalid_image", "文件类型与登记信息不符。")
            buf = bytearray()
            async for chunk in chunks:
                if len(buf) + len(chunk) > row.byte_count:
                    raise RequestError(413, "payload_too_large", "照片超出登记大小。")
                buf.extend(chunk)
            if len(buf) != row.byte_count or sha256(buf).hexdigest() != row.sha256:
                raise RequestError(409, "image_conflict", "请重新选择原照片。")
            if row.status != "pending":
                return state(row)
            data = bytes(buf)
            try:
                await asyncio.to_thread(self.inspect, data, media)
            except ValueError as exc:
                raise RequestError(422, "invalid_image", str(exc)) from exc
            saved = await asyncio.to_thread(
                self.service.attachments.files.save, BytesIO(data), max_bytes=len(data)
            )
            async with self.service.engine.begin() as db:
                await self.service.authorize(db, account, scope, True)
                await detection_page.check(db, scope, account.account_id)
                row = await fetch(db, account.account_id, scope, image, True)
                if state(row).status != "pending":
                    await asyncio.to_thread(self.discard, saved.file_id)
                    return state(row)
                await available(db, scope, row.task_use_ref, row.unit_key)
                ready = (
                    (
                        await db.execute(
                            text("""
                    UPDATE interaction.answer_images SET staged_key=:k,status='ready'
                    WHERE image_id=:i RETURNING *
                """),
                            dict(k=saved.file_id, i=image),
                        )
                    )
                    .mappings()
                    .one()
                )
                return state(ready)


async def prepare_images(
    service: Conversation, db: AsyncConnection, account: UUID, scope: UUID, command: AnswerCommand
) -> list[FileObject]:
    files: list[FileObject] = []
    for image in command.answer.photos:
        row = await fetch(db, account, scope, image)
        if str(row.task_use_ref) != command.task_use_ref.id or state(row).status != "ready":
            raise RequestError(409, "image_unavailable", "照片未上传完成或不属于当前题卡。")
        saved = stored(row)
        await asyncio.to_thread(service.attachments.files.read, saved, max_bytes=row.byte_count)
        files.append(
            FileObject(
                file_id=saved.file_id,
                storage_key=saved.storage_key,
                byte_size=row.byte_count,
                sha256=row.sha256,
                media_type=row.media_type,
                backend=service.attachments.files.backend,
                category="fact",
                artifact_key=None,
                source_refs=[Ref(owner="interaction", type="answer_image", id=str(image))],
                transform_ref=None,
                created_at=datetime.now(UTC),
            )
        )
    return files


async def bind(
    service: Conversation,
    db: AsyncConnection,
    account: UUID,
    scope: UUID,
    command: AnswerCommand,
    files: list[FileObject],
) -> list[JsonValue]:
    links: list[JsonValue] = []
    for image, file in zip(command.answer.photos, files, strict=True):
        row = await fetch(db, account, scope, image, True)
        if (
            state(row).status != "ready"
            or stored(row) != file.bytes_ref()
            or str(row.task_use_ref) != command.task_use_ref.id
        ):
            raise RequestError(409, "image_unavailable", "作答照片已失效，请重新上传。")
        await service.attachments.registry.register_in(
            db,
            file,
            Ref(owner="product", type="account", id=str(account)),
            source_request_id=command.request_id,
        )
        await db.execute(
            text("""
            UPDATE interaction.answer_images SET status='bound',file_ref=:f,
              submission_id=:submission,expires_at=NULL WHERE image_id=:i
        """),
            dict(i=image, f=file.file_id, submission=command.submission_id),
        )
        links.append({"image_id": str(image), "file_ref": str(file.file_id)})
    return links
