"""只读本人有效展示版。偏好检索失败时保留常规选题，不干预已见或授权检查。"""

import logging
from collections.abc import Awaitable, Callable
from uuid import UUID

from deermind.foundation.retrieval.ranking import terms
from deermind.foundation.system.public.errors import RequestError
from deermind.spaces.domain.item_bank.public import NotebookItem
from deermind.spaces.domain.question_matching.public import card_terms, similarity
from deermind.spaces.interaction.notebook import entries, sources
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.ext.asyncio import AsyncConnection

type ReadItems = Callable[
    [AsyncConnection, UUID, set[tuple[UUID, int]]], Awaitable[dict[tuple[UUID, int], NotebookItem]]
]


async def recent_items(
    db: AsyncConnection, scope: UUID, course: UUID, read: ReadItems
) -> list[tuple[NotebookItem, set[str]]]:
    try:
        async with db.begin_nested():
            records = await sources(db, scope)
            if not records:
                return []
            items = await read(db, course, {r.fixed for r in records})
            return [
                (entry.item, card_terms(entry.item.card, entry.item.picture_descriptions))
                for entry in entries(scope, records, items)
                if entry.item.status != "retired"
            ]
    except (RequestError, ValueError, SQLAlchemyError):
        logging.getLogger(__name__).warning("错题偏好暂不可用，按常规顺序选题。")
        return []


async def mistake_sets(
    db: AsyncConnection, scope: UUID, course: UUID, read: ReadItems
) -> list[set[str]]:
    return [tokens for _, tokens in await recent_items(db, scope, course, read) if tokens]


async def teaching_hints(
    db: AsyncConnection, scope: UUID, course: UUID, read: ReadItems, topic: str
) -> list[dict[str, str]]:
    query = terms(topic)
    if not query:
        return []
    rows = await recent_items(db, scope, course, read)
    ranked = sorted(
        ((item, similarity(tokens, [query])) for item, tokens in rows),
        key=lambda pair: pair[1],
        reverse=True,
    )
    hints: list[dict[str, str]] = []
    for item, score in ranked[:3]:
        if not score:
            break
        if item.can_reference:
            hints.append(
                {"topic": item.title, "item": str(item.item_id), "version": str(item.version)}
            )
        else:
            hints.append({"topic": item.title})
    return hints
