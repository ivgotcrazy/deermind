"""按实际出示的不可变版本取得公开题卡，在首次收录时锁定待核验题面。"""

from uuid import UUID, uuid4

from pydantic import JsonValue
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncConnection

from deermind.abstractions.encoding import canonical_json
from deermind.abstractions.events import Ref
from deermind.foundation.system.public.errors import RequestError
from deermind.spaces.domain.item_bank.facts import BankChange, strict_key
from deermind.spaces.domain.item_bank.public import (
    BankItemContent,
    BankStatus,
    CleanQuestion,
    NotebookItem,
)
from deermind.spaces.domain.question_matching.public import card_fingerprint, card_keys


def face(content: BankItemContent) -> dict[str, object]:
    """锁定后逐字段比较，不能靠忽略空白和随机键的查重摘要判断修订权限。"""
    answers = {"answer", "answer_origin", "answer_key", "solutions", "answer_basis"}
    return content.model_dump(mode="json", exclude={"units": {"__all__": answers}})


def _snapshot(
    item_id: UUID,
    version: int,
    status: BankStatus,
    content: BankItemContent,
    selected_version: int | None = None,
) -> NotebookItem:
    card = content.card()
    strict, seen = card_keys(card)
    return NotebookItem(
        item_id=item_id,
        version=version,
        title=content.title,
        status=status,
        card=card,
        strict_key=strict,
        seen_key=seen,
        picture_descriptions=[p.description for p in content.pictures],
        can_reference=status == "approved" and selected_version == version,
    )


async def notebook_items(
    db: AsyncConnection, course: UUID, versions: set[tuple[UUID, int]]
) -> dict[tuple[UUID, int], NotebookItem]:
    if not versions:
        return {}
    pairs = sorted(versions)
    rows = await db.execute(
        text("""
        SELECT e.item_id,e.status,e.selected_version,v.version,v.content
        FROM unnest(CAST(:items AS uuid[]),CAST(:versions AS bigint[])) x(id,version)
        JOIN domain.bank_entry e ON e.item_id=x.id AND e.course_id=:course
        JOIN domain.object_version v ON v.object_id=x.id AND v.version=x.version
        WHERE NOT v.is_deleted
    """),
        {
            "course": course,
            "items": [item for item, _ in pairs],
            "versions": [version for _, version in pairs],
        },
    )
    result: dict[tuple[UUID, int], NotebookItem] = {}
    for row in rows:
        content = BankItemContent.model_validate_json(canonical_json(row.content))
        if content.text_presentable():
            result[row.item_id, row.version] = _snapshot(
                row.item_id, row.version, row.status, content, row.selected_version
            )
    return result


async def presented(
    db: AsyncConnection, course: UUID, fixed: Ref, payload: dict[str, JsonValue] | None
) -> tuple[NotebookItem | None, BankChange | None]:
    """调用方已按课程、空间顺序持锁。迟到反馈不得锁住题面已不同的新草稿。"""
    if fixed.version is None:
        return None, None
    try:
        item_id = UUID(fixed.id)
    except ValueError:
        return None, None
    if not payload or payload.get("course_id") != str(course) or payload.get("result") != "passed":
        return None, None
    question = payload.get("question")
    review = payload.get("review")
    if not isinstance(question, dict) or (
        isinstance(review, dict) and "anchor_role" in review and not payload.get("signed_anchor")
    ):
        return None, None
    row = (
        await db.execute(
            text("""
            SELECT e.status,e.revision,e.face_locked,i.domain_id,i.head_version,
                   v.content,h.content AS newer
            FROM domain.bank_entry e JOIN domain.object_identity i ON i.object_id=e.item_id
            JOIN domain.object_version v ON v.object_id=e.item_id AND v.version=:version
            LEFT JOIN domain.object_version h ON h.object_id=e.item_id AND h.version=i.head_version
                AND h.version<>v.version AND e.status='draft' AND NOT e.face_locked
            WHERE e.course_id=:course AND e.item_id=:item AND NOT v.is_deleted
        """),
            {"course": course, "item": item_id, "version": fixed.version},
        )
    ).one_or_none()
    if row is None:
        return None, None
    content = BankItemContent.model_validate_json(canonical_json(row.content))
    if not content.text_presentable():
        return None, None
    item = _snapshot(item_id, fixed.version, row.status, content)
    if item.card.model_dump(mode="json") != question.get("card"):
        return None, None
    if row.status != "draft" or row.face_locked:
        return item, None
    if row.head_version != fixed.version:
        head = BankItemContent.model_validate_json(canonical_json(row.newer))
        if face(head) != face(content):
            return item, None
    return item, _lock(course, row.domain_id, item_id, row.head_version, row.revision)


def _lock(course: UUID, domain: UUID, item: UUID, version: int, revision: int) -> BankChange:
    return BankChange(
        course_id=course,
        domain_id=domain,
        item_id=item,
        revision=revision + 1,
        version=version,
        selected_version=None,
        status="draft",
        action="lock_face",
        change_note="固定题面，保留答案和判据补充权限",
        actor=Ref(owner="domain", type="system", id="item_bank"),
        content=None,
        link=None,
    )


async def _fill_keys(db: AsyncConnection, course: UUID) -> None:
    """持课程锁补齐旧目录的题面摘要。正文只分批读一次，不重复扫描已处理版本。"""
    while True:
        rows = await db.execute(
            text("""
            SELECT e.item_id,v.content FROM domain.bank_entry e
            JOIN domain.object_identity i ON i.object_id=e.item_id
            JOIN domain.object_version v ON v.object_id=e.item_id AND v.version=i.head_version
            WHERE e.course_id=:course AND e.strict_key IS NULL LIMIT 64
        """),
            {"course": course},
        )
        updates = [
            {
                "course": course,
                "item": row.item_id,
                "key": strict_key(BankItemContent.model_validate_json(canonical_json(row.content))),
            }
            for row in rows
        ]
        if updates:
            await db.execute(
                text("""
                UPDATE domain.bank_entry SET strict_key=:key
                WHERE course_id=:course AND item_id=:item AND strict_key IS NULL
            """),
                updates,
            )
        if len(updates) < 64:
            return


async def uploaded(
    db: AsyncConnection, course: UUID, domain: UUID, question: CleanQuestion
) -> tuple[NotebookItem, BankChange | None]:
    """课程内先查有效供选版，再查当前草稿，均无命中时才允许创建或报告停用。"""
    await _fill_keys(db, course)
    key, _ = card_keys(question.card)
    rows = await db.execute(
        text("""
        SELECT e.item_id,e.revision,e.status,e.face_locked,i.head_version,v.content
        FROM domain.bank_entry e
        JOIN domain.object_identity i ON i.object_id=e.item_id
        JOIN domain.object_version v ON v.object_id=e.item_id AND v.version=i.head_version
        WHERE e.course_id=:course AND e.strict_key=:key AND NOT v.is_deleted
          AND (e.status<>'approved' OR i.head_version=e.selected_version)
        ORDER BY CASE e.status WHEN 'approved' THEN 0 WHEN 'draft' THEN 1 ELSE 2 END,e.item_id
    """),
        {"course": course, "key": key},
    )
    expected = card_fingerprint(question.card)
    for row in rows:
        content = BankItemContent.model_validate_json(canonical_json(row.content))
        if not content.text_presentable():
            continue
        card = content.card()
        if (
            card_fingerprint(card) != expected
            or card.pictures != question.card.pictures
            or [q.pictures for q in card.questions] != [q.pictures for q in question.card.questions]
        ):
            continue
        if row.status == "retired":
            raise RequestError(409, "item_retired", "原题已停用。")
        item = _snapshot(row.item_id, row.head_version, row.status, content)
        if row.status == "draft" and not row.face_locked:
            return item, _lock(course, domain, item.item_id, item.version, row.revision)
        return item, None
    content = question.content()
    item_id = uuid4()
    return _snapshot(item_id, 1, "draft", content), BankChange(
        course_id=course,
        domain_id=domain,
        item_id=item_id,
        revision=1,
        version=1,
        selected_version=None,
        status="draft",
        action="create",
        change_note="收录外部题面，待核验",
        actor=Ref(owner="domain", type="system", id="item_bank"),
        content=content,
        link=None,
    )
