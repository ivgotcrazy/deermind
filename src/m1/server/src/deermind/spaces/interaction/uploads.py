"""在课程和空间锁内按本人确认顺序接收上传，保留已移出题的已见依据。"""

from typing import Literal
from uuid import UUID, uuid5

from deermind.abstractions.events import Ref
from deermind.foundation.system.events.store import lock_scope_sequence
from deermind.foundation.system.public.errors import RequestError
from deermind.spaces.domain.item_bank.public import NotebookItem, uploaded_ref
from deermind.spaces.domain.public import QuestionCard
from deermind.spaces.domain.question_matching.public import card_keys
from deermind.spaces.interaction import upload_facts
from deermind.spaces.interaction.detection_mistakes import detection_busy
from deermind.spaces.interaction.notebook import Notebook
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncConnection


async def exposures(db: AsyncConnection, scope: UUID) -> list[Ref]:
    rows = await db.execute(
        text("""
        SELECT DISTINCT item_id,version FROM interaction.mistake_sources
        WHERE scope_id=:scope AND source_kind='upload' ORDER BY item_id,version
    """),
        {"scope": scope},
    )
    return [uploaded_ref(r.item_id, r.version) for r in rows]


async def seen_at_open(db: AsyncConnection, scope: UUID, card: QuestionCard) -> bool:
    """开轮时再查已见。移出不能消除接触史，待审和未出示不会被计入。"""
    key = card_keys(card)[1]
    rows = await db.execute(
        text("""
        SELECT method_conditions->'question_card' AS card
        FROM interaction.task_uses
        WHERE scope_id=:scope AND method_conditions->'question_card' IS NOT NULL
    """),
        {"scope": scope},
    )
    for raw in rows.scalars():
        if raw and card_keys(QuestionCard.model_validate(raw))[1] == key:
            return True
    return bool(
        await db.scalar(
            text("""
        SELECT 1 FROM interaction.mistake_sources
         WHERE scope_id=:scope AND source_kind='upload' AND seen_key=:key LIMIT 1
    """),
            {"scope": scope, "key": key},
        )
    )


class UploadNotebook:
    def __init__(self, notebook: Notebook) -> None:
        self.notebook = notebook

    async def available(self, db: AsyncConnection, scope: UUID) -> None:
        if await detection_busy(db, scope):
            raise RequestError(409, "interaction_busy", "暂不能处理，请稍后重试。")

    async def sequence(self, db: AsyncConnection, scope: UUID) -> int:
        return 1 + await lock_scope_sequence(db, "learning_space", scope)

    async def record(
        self,
        db: AsyncConnection,
        scope: UUID,
        actor: UUID,
        request: UUID,
        source: UUID,
        seq: int,
        state: Literal["pending", "rejected", "withdrawn", "expired"],
    ) -> None:
        data = upload_facts.Upload(scope_id=scope, source_id=source, origin_seq=seq, state=state)
        await self.notebook.conversation.append(
            db, scope, actor, request, [upload_facts.draft(data, request)]
        )

    async def admit(
        self,
        db: AsyncConnection,
        scope: UUID,
        course: UUID,
        actor: UUID,
        request: UUID,
        source: UUID,
        seq: int,
        item: NotebookItem,
        approved: bool,
    ) -> tuple[UUID, bool, bool] | None:
        if await db.scalar(
            text("""
            SELECT 1 FROM interaction.mistake_removals
            WHERE scope_id=:scope AND strict_key=:key AND removed_seq>=:seq
        """),
            {"scope": scope, "key": item.strict_key, "seq": seq},
        ):
            return None
        found = next(
            (
                e
                for e in await self.notebook.current_entries(db, course, scope)
                if e.item.strict_key == item.strict_key
            ),
            None,
        )
        changed = found is not None and found.item.status == "retired"
        entry = (
            uuid5(scope, "upload" + str(source)) if not found or changed else found.summary.entry_id
        )
        data = upload_facts.Upload(
            scope_id=scope,
            source_id=source,
            origin_seq=seq,
            item_id=item.item_id,
            version=item.version,
            strict_key=item.strict_key,
            seen_key=item.seen_key,
            changes_display=changed,
            state="approved" if approved else "added",
        )
        await self.notebook.conversation.append(
            db, scope, actor, request, [upload_facts.draft(data, request)]
        )
        return entry, found is None, changed
