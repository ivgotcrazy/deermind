"""按课程读取题库、正式关联与固定单元，供题不受后来修订追溯影响。"""

from collections import Counter
from uuid import UUID

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncConnection

from deermind.abstractions.encoding import canonical_json
from deermind.abstractions.events import FactModel
from deermind.foundation.system.public.errors import RequestError
from deermind.product.public.item_bank_sources import CourseBankSources
from deermind.spaces.domain.item_bank.public import (
    BankItemContent,
    BankItemView,
    BankLink,
    ItemTrace,
)
from deermind.spaces.domain.public import KnowledgeRef, QuestionCard, TaskRef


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
        SELECT e.revision,e.status,e.selected_version,v.version,v.content,
            first_v.created_at,first_v.change_note,
            CASE WHEN v.content#>>'{source,kind}'='manual'
                 THEN first_v.created_by->>'id' END AS author,
            coalesce(a.payload->>'purpose',ctx.payload#>>'{generation,requested,purpose}')
                AS purpose,
            coalesce(a.payload->>'task_name',ctx.payload#>>'{generation,task_text,name}',
                     task.content->>'name') AS task_name,
            a.payload#>>'{claim_aspects,0,path}' AS aspect,
            a.payload#>>'{review,reason}' AS review
        FROM domain.bank_entry e JOIN domain.object_identity i ON i.object_id=e.item_id
        JOIN domain.object_version v ON v.object_id=i.object_id
            AND v.version=COALESCE(CAST(:version AS bigint),i.head_version)
        JOIN domain.object_version first_v ON first_v.object_id=i.object_id AND first_v.version=1
        LEFT JOIN domain.artifact a ON a.artifact_id=(v.content#>>'{source,check_id}')::uuid
            AND a.kind='use_check' AND a.payload->>'course_id'=e.course_id::text
            AND a.payload->>'item_id'=e.generated_from::text
        LEFT JOIN domain.artifact ctx ON ctx.artifact_id=(a.input_ref->>'id')::uuid
            AND ctx.kind='input' AND ctx.domain_id=a.domain_id
        LEFT JOIN domain.object_version task ON task.object_id=
            (a.payload#>>'{question,task_ref,object_id}')::uuid
            AND task.version=(a.payload#>>'{question,task_ref,version}')::bigint
        WHERE e.course_id=:course AND e.item_id=:item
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
        content=BankItemContent.model_validate_json(canonical_json(row.content)),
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
            SELECT DISTINCT question FROM (
                SELECT btrim(regexp_replace(concat_ws(' ', v.content->>'statement',
                    u->>'prompt'), '[[:space:]]+', ' ', 'g')) AS question
                FROM domain.bank_entry e
                JOIN domain.object_version v ON v.object_id=e.item_id
                CROSS JOIN LATERAL jsonb_array_elements(v.content->'units') AS u
                WHERE e.course_id=:course
                UNION ALL
                SELECT btrim(regexp_replace(concat_ws(' ',v.content->>'statement',
                    (SELECT string_agg(u->>'prompt',' ' ORDER BY n)
                     FROM jsonb_array_elements(v.content->'units') WITH ORDINALITY AS q(u,n))),
                    '[[:space:]]+', ' ', 'g'))
                FROM domain.bank_entry e JOIN domain.object_version v ON v.object_id=e.item_id
                WHERE e.course_id=:course
            ) versions WHERE question=ANY(CAST(:proposals AS text[]))
        """),
        {"course": course, "proposals": sorted(proposals)},
    )
    return set(rows.all())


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
    limit: int = 8,
) -> list[BankSupplyUnit]:
    """跨本课程所有章节检索已审核的作答单元，词面相似度只影响送审顺序。"""
    rows = await db.execute(
        text("""
        SELECT e.item_id,e.selected_version AS item_version,e.generated_from,v.content
        FROM domain.bank_entry e
        JOIN domain.object_identity i ON i.object_id=e.item_id AND i.head_version=e.selected_version
        JOIN domain.object_version v ON (v.object_id,v.version)=(e.item_id,e.selected_version)
        WHERE e.course_id=:course AND e.status='approved' AND NOT v.is_deleted
          AND NOT (e.item_id=ANY(CAST(:excluded AS uuid[])))
          AND (e.generated_from IS NULL OR NOT (e.generated_from=ANY(CAST(:excluded AS uuid[]))))
        ORDER BY e.item_id
    """),
        {"course": course_id, "excluded": list(excluded_ids)},
    )
    units: list[BankSupplyUnit] = []
    for row in rows:
        content = BankItemContent.model_validate_json(canonical_json(row.content))
        if not content.structured or any(not u.prompt.strip() for u in content.units):
            continue
        for unit in content.units:
            if not content.text_presentable(unit.key) or (can_assess and not unit.answer_basis):
                continue
            selected = content.selection(unit.key)
            keys = {u.key for u in selected}
            if can_assess and not all(u.answer_basis for u in selected):
                continue
            solution = next(
                (
                    s.content
                    for s in content.solutions
                    if not s.unit_keys or unit.key in s.unit_keys
                ),
                None,
            )
            if content.structured:
                solution = (
                    "\n".join(
                        s.content
                        for s in content.solutions
                        if not s.unit_keys or set(s.unit_keys) <= keys
                    )
                    or None
                )
            units.append(
                BankSupplyUnit(
                    item_id=row.item_id,
                    item_version=row.item_version,
                    unit_key=unit.key,
                    title=content.title,
                    solution=solution,
                    statement=content.statement,
                    card=content.card(unit.key) if content.structured else None,
                    prompt="\n".join(u.prompt for u in selected),
                    answer_basis="\n".join(
                        " ".join(filter(None, [u.answer, u.answer_basis])) for u in selected
                    )
                    if all(u.answer_basis for u in selected)
                    else None,
                    generated_from=row.generated_from,
                )
            )

    # 双字片段适用于未分词的中文。按候选题中片段的稀有度赋权，减少通用题型词的干扰。
    def terms(value: str) -> set[str]:
        return {value[i : i + 2] for i in range(len(value) - 1) if value[i : i + 2].isalnum()}

    tokens = terms(query)
    documents = [terms(unit.title + " " + unit.question_text()) for unit in units]
    counts = Counter(term for document in documents for term in tokens & document)
    ranked = sorted(
        range(len(units)), key=lambda i: -sum(1 / counts[t] for t in sorted(tokens & documents[i]))
    )
    return [units[index] for index in ranked[:limit]]
