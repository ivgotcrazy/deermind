"""从固定题版与本人有效来源读取错题。列表、详情和移出共用同一展示规则。"""

import re
from dataclasses import dataclass
from datetime import datetime
from hashlib import sha256
from typing import TYPE_CHECKING, Literal
from uuid import UUID, uuid5

from deermind.abstractions.encoding import canonical_json
from deermind.abstractions.question import QuestionType
from deermind.foundation.system.public.errors import RequestError
from deermind.product.public.authentication import AccountView
from deermind.spaces.domain.item_bank.public import NotebookItem
from deermind.spaces.interaction import mistake_facts
from deermind.spaces.interaction.detection_mistakes import detection_busy, detection_link
from deermind.spaces.interaction.public import (
    MistakeCounts,
    MistakeDetail,
    MistakeOrigin,
    MistakePage,
    MistakeRemovedReceipt,
    MistakeSource,
    MistakeSummary,
    RemoveMistake,
)
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncConnection

if TYPE_CHECKING:
    from deermind.abstractions.task_supply import NotebookTarget
    from deermind.spaces.interaction.conversation import Conversation


async def admit_detection(
    db: AsyncConnection,
    *,
    scope: UUID,
    submission_id: UUID,
    origin_seq: int,
    item_id: UUID,
    version: int,
    strict_key: str,
) -> bool:
    """只在新增来源时返回真。迟到反馈使用原提交顺序。"""
    inserted = await db.scalar(
        text("""
            INSERT INTO interaction.mistake_sources
                (scope_id,source_kind,source_id,item_id,version,strict_key,origin_seq)
            SELECT :scope,'detection',:submission,:item,:version,:key,:seq
            WHERE NOT EXISTS (
                SELECT 1 FROM interaction.mistake_removals
                WHERE scope_id=:scope AND strict_key=:key AND removed_seq>=:seq
            )
            ON CONFLICT (scope_id,source_kind,source_id) DO NOTHING
            RETURNING source_id
        """),
        {
            "scope": scope,
            "submission": submission_id,
            "item": item_id,
            "version": version,
            "key": strict_key,
            "seq": origin_seq,
        },
    )
    return inserted is not None


@dataclass(frozen=True)
class Source:
    source_id: UUID
    source_kind: MistakeSource
    item_id: UUID
    version: int
    strict_key: str
    admitted_at: datetime
    boundary: int
    changes_display: bool = False

    @property
    def fixed(self) -> tuple[UUID, int]:
        return self.item_id, self.version


async def sources(db: AsyncConnection, scope: UUID) -> list[Source]:
    rows = await db.execute(
        text("""
            WITH boundaries AS (
                SELECT strict_key, max(removed_seq) AS boundary
                  FROM interaction.mistake_removals WHERE scope_id=:scope GROUP BY strict_key
            )
            SELECT m.source_id,m.source_kind,m.item_id,m.version,m.strict_key,m.admitted_at,
                   coalesce(b.boundary,0) AS boundary,m.changes_display
              FROM interaction.mistake_sources m LEFT JOIN boundaries b USING(strict_key)
             WHERE m.scope_id=:scope AND m.origin_seq>coalesce(b.boundary,0)
               AND (m.source_kind='upload' OR EXISTS (
                    SELECT FROM interaction.submissions s
                    JOIN interaction.activity_heads h ON h.activity_id=s.activity_id
                    JOIN interaction.activity_revisions v
                      ON v.activity_id=h.activity_id AND v.revision=h.revision
                    WHERE s.scope_id=m.scope_id AND s.submission_id=m.source_id
                      AND v.run_state IN ('completed','cancelled')
               ))
             ORDER BY m.admission_order
        """),
        {"scope": scope},
    )
    return [Source(**row) for row in rows.mappings()]


@dataclass(frozen=True)
class Entry:
    item: NotebookItem
    summary: MistakeSummary
    origins: list[Source]
    searchable: str


def detection_receipts(
    scope: UUID, records: list[Source]
) -> dict[UUID, tuple[Literal["added", "existing"], UUID]]:
    """按收录顺序判定当时是否已有。移出后不再发旧入口，后续展示版变化只更新入口。"""
    display: dict[str, UUID] = {}
    for record in records:
        if record.changes_display or record.strict_key not in display:
            display[record.strict_key] = entry_identity(scope, record)
    seen: set[str] = set()
    result: dict[UUID, tuple[Literal["added", "existing"], UUID]] = {}
    for record in records:
        key = record.strict_key
        if record.source_kind == "detection":
            result[record.source_id] = ("existing" if key in seen else "added", display[key])
        seen.add(key)
    return result


def entry_identity(scope: UUID, record: Source) -> UUID:
    return uuid5(scope, record.source_kind + str(record.source_id))


def entries(
    scope: UUID, records: list[Source], items: dict[tuple[UUID, int], NotebookItem]
) -> list[Entry]:
    """来源升序决定展示版。按最近新增来源倒序展示，同一来源只出现一次。"""
    groups: dict[str, list[Source]] = {}
    for origin in records:
        key = origin.strict_key
        item = items.get(origin.fixed)
        if item is None or item.strict_key != key:
            raise RequestError(503, "configuration_unavailable", "原题版本暂时不可用，请稍后再试。")
        values = groups.pop(key, [])
        values.append(origin)
        groups[key] = values
    result: list[Entry] = []
    for origins in reversed(groups.values()):
        first = next((r for r in reversed(origins) if r.changes_display), origins[0])
        current = items[first.fixed]
        revision = canonical_json(
            [
                first.boundary,
                str(current.item_id),
                current.version,
                current.status,
                [[s.source_kind, str(s.source_id)] for s in origins],
            ]
        )
        card = current.card
        prompts = [card.stem, *(part.prompt for part in card.questions)]
        body = re.sub(r"\{\{[^{}]*\}\}", "____", " ".join(prompts))
        body = " ".join(body.split()) or current.title
        summary = MistakeSummary(
            entry_id=entry_identity(scope, first),
            revision=sha256(revision.encode()).hexdigest(),
            title=current.title,
            retired=current.status == "retired",
            excerpt=body[:160],
            question_type=card.question_type,
            sources=list(dict.fromkeys(s.source_kind for s in origins)),
            collected_at=origins[-1].admitted_at,
        )
        options = (
            option.text
            for part in card.questions
            for response in part.responses
            for option in response.options
        )
        searchable = " ".join((current.title, body, *options)).casefold()
        result.append(Entry(current, summary, origins, searchable))
    return result


def paginate(
    values: list[Entry],
    query: str,
    source: MistakeSource | None,
    question_type: QuestionType | None,
    cursor: UUID | None,
    limit: int,
) -> MistakePage:
    term = query.strip().casefold()
    matches = [
        e.summary
        for e in values
        if (question_type is None or question_type == e.summary.question_type)
        and term in e.searchable
    ]
    counts = MistakeCounts(
        all=len(matches),
        detection=sum("detection" in row.sources for row in matches),
        upload=sum("upload" in row.sources for row in matches),
    )
    if source:
        matches = [m for m in matches if source in m.sources]
    if cursor:
        offset = next((i + 1 for i, m in enumerate(matches) if m.entry_id == cursor), None)
        if offset is None:
            raise RequestError(409, "revision_conflict", "错题列表已变化，请刷新。")
        matches = matches[offset:]
    return MistakePage(
        items=matches[:limit],
        counts=counts,
        next_cursor=matches[limit - 1].entry_id if len(matches) > limit else None,
    )


async def authorize_notebook(
    db: AsyncConnection, scope: UUID, course: UUID, target: NotebookTarget
) -> bool:
    """Domain 另核对课程和停用。这里按当前空间有效来源重新确定展示入口。"""
    group = [r for r in await sources(db, scope) if r.strict_key == target.strict_key]
    if not group:
        return False
    selected = next((r for r in reversed(group) if r.changes_display), group[0])
    return selected.fixed == (target.item_id, target.version) and target.entry_id == uuid5(
        scope, selected.source_kind + str(selected.source_id)
    )


class Notebook:
    def __init__(self, conversation: Conversation) -> None:
        self.conversation = conversation

    async def access(self, db: AsyncConnection, account: AccountView, scope: UUID) -> UUID:
        adoption = await self.conversation.authorize(db, account, scope, True)
        if account.role != "student" or not adoption.snapshot.course_id:
            raise RequestError(404, "not_found", "找不到学习空间。")
        if await detection_busy(db, scope):
            raise RequestError(409, "interaction_busy", "请先完成或结束当前检测。")
        return adoption.snapshot.course_id

    async def selected(
        self, db: AsyncConnection, scope: UUID, course: UUID, entry: UUID, revision: str
    ) -> NotebookItem:
        value = await self.locate(db, course, scope, entry)
        if value.summary.revision != revision or value.item.status == "retired":
            raise RequestError(409, "revision_conflict", "原题已变化或停用，请刷新错题本。")
        return value.item

    async def current_entries(self, db: AsyncConnection, course: UUID, scope: UUID) -> list[Entry]:
        records = await sources(db, scope)
        if not records:
            return []
        items = await self.conversation.bank.notebook_items(db, course, {r.fixed for r in records})
        return entries(scope, records, items)

    async def locate(self, db: AsyncConnection, course: UUID, scope: UUID, entry: UUID) -> Entry:
        for value in await self.current_entries(db, course, scope):
            if value.summary.entry_id == entry:
                return value
        raise RequestError(404, "not_found", "这道题已移出或已更新，请刷新。")

    async def page(
        self,
        account: AccountView,
        scope: UUID,
        query: str,
        source: MistakeSource | None,
        question_type: QuestionType | None,
        cursor: UUID | None,
        limit: int,
    ) -> MistakePage:
        async with self.conversation.engine.begin() as db:
            course = await self.access(db, account, scope)
            rows = await self.current_entries(db, course, scope)
            return paginate(rows, query, source, question_type, cursor, limit)

    async def detail(self, account: AccountView, scope: UUID, entry: UUID) -> MistakeDetail:
        async with self.conversation.engine.begin() as db:
            course = await self.access(db, account, scope)
            value = await self.locate(db, course, scope, entry)
            origins: list[MistakeOrigin] = []
            for origin in reversed(value.origins):
                link = None
                if origin.source_kind == "detection":
                    link = await detection_link(db, scope, origin.source_id)
                origins.append(
                    MistakeOrigin(
                        source=origin.source_kind,
                        collected_at=origin.admitted_at,
                        activity_id=link[0] if link else None,
                        message_id=link[1] if link else None,
                    )
                )
            return MistakeDetail(
                **value.summary.model_dump(),
                card=value.item.card,
                origins=origins,
            )

    async def remove(
        self, account: AccountView, scope: UUID, entry: UUID, command: RemoveMistake
    ) -> MistakeRemovedReceipt:
        async with self.conversation.engine.begin() as db:
            course = await self.access(db, account, scope)
            previous = (
                await db.execute(
                    text("""
                        SELECT entry_id,revision FROM interaction.mistake_removals
                         WHERE scope_id=:scope AND request_id=:request
                    """),
                    {"scope": scope, "request": command.request_id},
                )
            ).one_or_none()
            receipt = MistakeRemovedReceipt(request_id=command.request_id, entry_id=entry)
            if previous is not None:
                if previous.entry_id != entry or previous.revision != command.revision:
                    raise RequestError(409, "revision_conflict", "请求与原操作不一致。")
                return receipt
            value = await self.locate(db, course, scope, entry)
            if value.summary.revision != command.revision:
                raise RequestError(409, "revision_conflict", "错题已变化，请刷新后重新确认。")
            saved = mistake_facts.Removal(
                scope_id=scope,
                entry_id=entry,
                request_id=command.request_id,
                revision=command.revision,
                strict_key=value.item.strict_key,
            )
            await self.conversation.append(
                db,
                scope,
                account.account_id,
                command.request_id,
                [mistake_facts.removed(saved)],
            )
            return receipt
