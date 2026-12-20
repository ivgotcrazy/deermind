"""只收供选题版。公共材料、必要前问和本问组成题面，答案和解法分用途保存。"""

from uuid import UUID

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncConnection

from deermind.abstractions.encoding import canonical_json
from deermind.abstractions.retrieval import Documents, Fragment, Source
from deermind.spaces.domain.item_bank.public import BankItemContent


def fragments(item: BankItemContent) -> list[Fragment]:
    result: list[Fragment] = []
    for u in item.units:
        selected = item.selection(u.key)
        required = {q.key for q in selected}
        parts = [item.title, item.statement, *(q.prompt for q in selected)]
        parts.extend(
            p.description
            for p in item.pictures
            if p.unit_key in (None, u.key) or p.unit_key in required
        )
        result.append(
            Fragment("unit:" + u.key, "question", "\n".join(x for x in parts if x), (u.key,))
        )
        answer = "\n".join(x for x in [u.answer, u.answer_basis] if x)
        if answer:
            result.append(Fragment("answer:" + u.key, "answer", answer, (u.key,), False))
    for i, solution in enumerate(item.solutions):
        result.append(
            Fragment(
                f"solution:{i}", "solution", solution.content, tuple(solution.unit_keys), False
            )
        )
    return result


async def bank_snapshot(db: AsyncConnection, course: UUID) -> Documents:
    rows = await db.execute(
        text("""
        SELECT e.item_id,e.selected_version,e.revision,v.content FROM domain.bank_entry e
        JOIN domain.object_version v ON (v.object_id,v.version)=(e.item_id,e.selected_version)
        WHERE e.course_id=:course AND e.status<>'retired' AND NOT v.is_deleted
    """),
        {"course": course},
    )
    return {
        Source("item", str(key), str(version), revision): fragments(
            BankItemContent.model_validate_json(canonical_json(content))
        )
        for key, version, revision, content in rows
    }


async def current(db: AsyncConnection, course: UUID, source: Source) -> bool:
    return bool(
        await db.scalar(
            text("""
        SELECT 1 FROM domain.bank_entry
        WHERE course_id=:course AND item_id=:key AND revision=:revision
            AND selected_version=:version AND status<>'retired'
    """),
            dict(
                course=course,
                key=UUID(source.key),
                revision=source.revision,
                version=int(source.version),
            ),
        )
    )
