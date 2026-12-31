"""按小问索引公共材料、设问和选项，命中后按题版供选。答案和解法只进私有用途。"""

from uuid import UUID

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncConnection

from deermind.abstractions.encoding import canonical_json
from deermind.abstractions.retrieval import Documents, Fragment, Source
from deermind.spaces.domain.item_bank.public import BankItemContent


def fragments(item: BankItemContent) -> list[Fragment]:
    result: list[Fragment] = []
    for u in item.units:
        parts = [item.title, item.statement, u.prompt]
        parts.extend(option.text for r in u.responses for option in r.options)
        parts.extend(p.description for p in item.pictures if p.unit_key in (None, u.key))
        result.append(
            Fragment("unit:" + u.key, "question", "\n".join(x for x in parts if x), (u.key,))
        )
        answer = "\n".join(x for x in [u.answer, u.answer_basis] if x)
        if answer:
            result.append(Fragment("answer:" + u.key, "answer", answer, (u.key,), False))
        for i, solution in enumerate(u.solutions):
            result.append(
                Fragment(f"solution:{u.key}:{i}", "solution", solution.content, (u.key,), False)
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
