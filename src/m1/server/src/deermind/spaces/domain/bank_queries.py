"""按课程读取题库、正式关联与固定单元，供题不受后来修订追溯影响。"""

import asyncio
from uuid import UUID

from pydantic import JsonValue
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncConnection

from deermind.abstractions.encoding import canonical_json
from deermind.abstractions.events import FactModel
from deermind.abstractions.retrieval import Documents, Encoder, Result, Source
from deermind.foundation.retrieval.index import search
from deermind.foundation.system.public.errors import RequestError
from deermind.product.public.item_bank_sources import CourseBankSources
from deermind.spaces.domain.item_bank.proof_answers import restored
from deermind.spaces.domain.item_bank.public import (
    BankItemContent,
    BankItemView,
    BankLink,
    ItemTrace,
)
from deermind.spaces.domain.item_bank.retrieval import fragments
from deermind.spaces.domain.public import (
    AnswerValue,
    KnowledgeRef,
    QuestionCard,
    QuestionType,
    TaskRef,
)
from deermind.spaces.domain.question_matching.public import duplicate_keys


async def require_course_member(
    db: AsyncConnection,
    sources: CourseBankSources[AsyncConnection],
    course: UUID,
    ref: TaskRef | KnowledgeRef,
    *,
    publishing: bool = False,
) -> None:
    """即使两课同属一个领域，也只接受本课模型发布的成员版本。"""
    edition = await db.scalar(
        text("""
        SELECT i.source_edition_id FROM domain.object_identity i JOIN domain.object_version v
          ON i.object_id=v.object_id WHERE i.object_id=:id AND i.kind=:kind
          AND v.version=:version AND NOT v.is_deleted
    """),
        {"id": ref.object_id, "kind": ref.kind, "version": ref.version},
    )
    if edition is None or not await sources.model_belongs(
        db, course, edition, publishing=publishing
    ):
        raise RequestError(422, "course_member_mismatch", "引用必须属于本课程的固定模型版本。")


async def read_item(
    db: AsyncConnection, course: UUID, item: UUID, version: int | None = None
) -> BankItemView:
    """版本号选择不可变正文。目录状态、停用影响和关联表示当前情况。"""
    args = {"course": course, "item": item, "version": version}
    row = (
        await db.execute(
            text("""
        SELECT e.revision,e.status,e.selected_version,e.face_locked,
            i.head_version,v.version,v.content,p.answers AS proof,
            first_v.created_at,first_v.change_note,
            CASE WHEN v.content#>>'{source,kind}'='manual'
                 THEN first_v.created_by->>'id' END AS author,
            coalesce(a.payload->>'purpose',ctx.payload#>>'{generation,requested,purpose}')
                AS purpose,
            coalesce(a.payload->>'task_name',ctx.payload#>>'{generation,task_text,name}',
                     task.content->>'name') AS task_name,
            a.payload#>>'{claim_aspects,0,path}' AS aspect,
            CASE WHEN v.content#>>'{source,kind}'='textbook'
                AND v.change_note LIKE '教材原题结构化解析与独立复核。重点核对：%'
                THEN v.change_note ELSE a.payload#>>'{review,reason}' END AS review
        FROM domain.bank_entry e JOIN domain.object_identity i ON i.object_id=e.item_id
        JOIN domain.object_version v ON v.object_id=i.object_id
            AND v.version=COALESCE(CAST(:version AS bigint),i.head_version)
        JOIN domain.object_version first_v ON first_v.object_id=i.object_id AND first_v.version=1
        LEFT JOIN domain.item_proof p ON p.item_id=e.item_id AND p.version=v.version
            AND p.state='verified'
        LEFT JOIN domain.artifact a ON a.artifact_id=(v.content#>>'{source,check_id}')::uuid
            AND a.kind='use_check' AND a.payload->>'course_id'=e.course_id::text
            AND a.payload->>'item_id'=e.generated_from::text
        LEFT JOIN domain.artifact ctx ON ctx.artifact_id=(a.input_ref->>'id')::uuid
            AND ctx.kind='input' AND ctx.domain_id=a.domain_id
        LEFT JOIN domain.object_version task ON task.object_id=
            (a.payload#>>'{question,task_ref,object_id}')::uuid
            AND task.version=(a.payload#>>'{question,task_ref,version}')::bigint
        WHERE e.course_id=:course AND e.item_id=:item AND NOT e.lecture_only
    """),
            args,
        )
    ).one_or_none()
    if row is None:
        raise RequestError(404, "item_not_found", "本课程找不到该题目版本。")
    links = await db.execute(
        text("""
        SELECT unit_key,task_id,task_version,can_assess,requirement_ids,rationale,origin
        FROM domain.item_task_link
        WHERE course_id=:course AND item_id=:item AND item_version=:version AND active
        ORDER BY unit_key,task_id,task_version
    """),
        {**args, "version": row.version},
    )
    risks = await db.execute(
        text("""
        SELECT DISTINCT l.task_id,l.task_version FROM domain.item_task_link l
        WHERE l.course_id=:course AND l.item_id=:item AND l.item_version=:version
            AND l.active AND l.can_assess AND NOT EXISTS (
            SELECT 1 FROM domain.item_task_link alt JOIN domain.bank_entry e
                ON e.course_id=alt.course_id AND e.item_id=alt.item_id
                AND e.selected_version=alt.item_version
            WHERE alt.course_id=l.course_id AND alt.item_id<>l.item_id AND alt.active
                AND alt.can_assess AND (alt.task_id,alt.task_version)=(l.task_id,l.task_version)
        ) ORDER BY l.task_id,l.task_version
    """),
        {**args, "version": row.selected_version},
    )
    content = BankItemContent.model_validate_json(canonical_json(row.content))
    draft = row.status == "draft" and row.version == row.head_version
    return BankItemView(
        course_id=course,
        item_id=item,
        trace=ItemTrace(
            created_at=row.created_at,
            note=row.change_note,
            author=row.author,
            purpose=row.purpose,
            task=row.task_name,
            aspect=row.aspect,
            review=row.review,
        ),
        revision=row.revision,
        status=row.status,
        version=row.version,
        selected_version=row.selected_version,
        content=content,
        proof_units=restored(content, row.proof).units if getattr(row, "proof", None) else [],
        edit_mode="none" if not draft else "answers" if row.face_locked else "full",
        can_reparse=draft and not row.face_locked and content.source.kind == "textbook",
        can_approve=draft,
        links=[
            BankLink(
                item_version=row.version,
                unit_key=link.unit_key,
                can_assess=link.can_assess,
                requirement_ids=link.requirement_ids,
                rationale=link.rationale,
                origin=link.origin,
                task_ref=TaskRef(kind="task", object_id=link.task_id, version=link.task_version),
            )
            for link in links
        ],
        at_risk_tasks=[
            TaskRef(kind="task", object_id=r.task_id, version=r.task_version) for r in risks
        ],
    )


class BankSupplyUnit(FactModel):
    """供题服务内部快照；前台仅接收 question_text，不投递私有判定依据。"""

    card: QuestionCard | None = None
    item_id: UUID
    item_version: int
    unit_key: str
    original_check: UUID | None = None
    matched_keys: list[str] = []
    answer_key: dict[str, dict[str, AnswerValue]] = {}
    unit_bases: dict[str, str] = {}
    title: str
    solution: str | None
    statement: str
    prompt: str
    answer_basis: str | None
    generated_from: UUID | None

    def question_text(self) -> str:
        return "\n".join(part for part in (self.statement, self.prompt.strip()) if part)


async def previously_banked_statements(
    db: AsyncConnection, course: UUID, proposals: set[str]
) -> set[str]:
    """检查学生可见的完整题面，历史、待核验和停用题均不得借重新生成绕过核验。"""
    if not proposals:
        return set()
    rows = await db.scalars(
        text("""
            SELECT v.content FROM domain.bank_entry e
            JOIN domain.object_version v ON v.object_id=e.item_id
            WHERE e.course_id=:course AND v.content->>'question_type' IS NOT NULL
        """),
        {"course": course},
    )
    found: set[str] = set()
    for value in rows:
        item = BankItemContent.model_validate_json(canonical_json(value))
        if not item.question_type:
            continue
        found.update(duplicate_keys(item.card()) & proposals)
        if found == proposals:
            break
    return found


async def selected_bank_versions(
    db: AsyncConnection, course: UUID, items: list[UUID]
) -> dict[UUID, int]:
    """复核期间管理员可能停用或切换核验版，供题提交时按课程锁下的版本决定。"""
    rows = await db.execute(
        text("""
            SELECT e.item_id,e.selected_version FROM domain.bank_entry e
            JOIN domain.object_identity i ON i.object_id=e.item_id
              AND i.head_version=e.selected_version
            WHERE e.course_id=:course AND e.status='approved'
              AND e.item_id=ANY(CAST(:items AS uuid[]))
        """),
        {"course": course, "items": items},
    )
    return {row.item_id: row.selected_version for row in rows}


async def select_bank_units(
    db: AsyncConnection,
    course_id: UUID,
    *,
    can_assess: bool,
    excluded_ids: set[UUID],
    query: str,
    encoder: Encoder | None,
    question_type: QuestionType | None = None,
    limit: int = 8,
    formal_origin: dict[str, JsonValue] | None = None,
) -> tuple[list[BankSupplyUnit], Result]:
    """按问命中、整题供选。正式检测的基准题只走已核准的任务与方面，练习仍可查。"""
    if can_assess and not formal_origin:
        return [], Result("complete", [])
    rows = await db.execute(
        text("""
        SELECT e.item_id,e.selected_version
            AS item_version,e.generated_from,e.revision,v.content,a.artifact_id AS original_check
        FROM domain.bank_entry e
        JOIN domain.object_identity i ON i.object_id=e.item_id AND i.head_version=e.selected_version
        JOIN domain.object_version v ON (v.object_id,v.version)=(e.item_id,e.selected_version)
        LEFT JOIN domain.artifact a ON a.artifact_id=(v.content#>>'{source,check_id}')::uuid
            AND a.kind='use_check' AND a.domain_id=i.domain_id
        WHERE e.course_id=:course AND e.status='approved' AND NOT v.is_deleted
          AND (NOT :can_assess OR (e.generated_from=e.item_id
              AND a.payload @> CAST(:origin AS jsonb)
            AND a.payload->>'item_id'=e.item_id::text
                AND a.payload->>'item_version'=e.selected_version::text
            AND a.payload->'bank_content'=v.content
            AND a.payload->>'ai_candidate_ref' IS NOT NULL
                AND a.payload->>'review_candidate_ref' IS NOT NULL))
          AND (CAST(:question_type AS text) IS NULL OR v.content->>'question_type'=:question_type)
          AND NOT EXISTS(SELECT 1 FROM domain.anchor_reference r
                         WHERE :can_assess AND r.item_id=e.item_id)
          AND NOT (e.item_id=ANY(CAST(:excluded AS uuid[])))
          AND (e.generated_from IS NULL OR NOT (e.generated_from=ANY(CAST(:excluded AS uuid[]))))
        ORDER BY e.item_id
    """),
        {
            "course": course_id,
            "excluded": list(excluded_ids),
            "can_assess": can_assess,
            "origin": canonical_json(formal_origin) if formal_origin else None,
            "question_type": question_type,
        },
    )
    allowed: Documents = {}
    items: dict[Source, BankSupplyUnit] = {}
    for row in rows:
        content = BankItemContent.model_validate_json(canonical_json(row.content))
        if not content.text_presentable() or (
            question_type and content.question_type != question_type
        ):
            continue
        if can_assess and not all(u.answer_basis for u in content.units):
            continue
        try:
            content.check_ready()
        except ValueError:
            continue
        source = Source("item", str(row.item_id), str(row.item_version), row.revision)
        allowed[source] = [f for f in fragments(content) if f.usage == "question"]
        bases = {u.key: u.basis() for u in content.units}
        items[source] = BankSupplyUnit(
            original_check=row.original_check if can_assess else None,
            item_id=row.item_id,
            item_version=row.item_version,
            unit_key=content.units[0].key,
            title=content.title,
            solution="\n".join(s.content for u in content.units for s in u.solutions),
            statement=content.statement,
            card=content.card(),
            prompt="\n".join(u.prompt for u in content.units),
            answer_basis="\n".join(bases.values()),
            answer_key={u.key: u.answer_key for u in content.units},
            unit_bases=bases,
            generated_from=row.generated_from,
        )
    if not allowed:
        return [], Result("complete", [])
    vector = None
    if encoder:
        try:
            async with asyncio.timeout(2):
                vector = await asyncio.to_thread(encoder.encode, query, query=True)
        except (TimeoutError, ImportError, RuntimeError, OSError, ValueError):
            vector = None
    result = await search(
        db,
        course_id,
        allowed,
        "question",
        query,
        encoder.model_key if encoder else "",
        vector,
        window=limit,
    )
    ranked: list[BankSupplyUnit] = []
    for hit in result.hits:
        keys = [part.removeprefix("unit:") for part in hit.parts]
        if hit.source in items and keys:
            ranked.append(
                items[hit.source].model_copy(update={"unit_key": keys[0], "matched_keys": keys})
            )
    return ranked[:limit], result
