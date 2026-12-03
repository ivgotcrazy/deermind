"""按课程读取题库、正式关联与固定单元，供题不受后来修订追溯影响。"""

from uuid import UUID

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncConnection

from deermind.abstractions.encoding import canonical_json
from deermind.abstractions.events import FactModel
from deermind.foundation.system.public.errors import RequestError
from deermind.product.public.item_bank_sources import CourseBankSources
from deermind.spaces.domain.item_bank.public import BankItemContent, BankItemView, BankLink
from deermind.spaces.domain.public import KnowledgeRef, TaskRef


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
        SELECT e.revision,e.status,e.selected_version,v.version,v.content
        FROM domain.bank_entry e JOIN domain.object_identity i ON i.object_id=e.item_id
        JOIN domain.object_version v ON v.object_id=i.object_id
            AND v.version=COALESCE(CAST(:version AS bigint),i.head_version)
        WHERE e.course_id=:course AND e.item_id=:item
    """),
            args,
        )
    ).one_or_none()
    if row is None:
        raise RequestError(404, "item_not_found", "本课程找不到该题目版本。")
    links = await db.execute(
        text("""
        SELECT unit_key,task_id,task_version,can_assess FROM domain.item_task_link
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

    item_id: UUID
    item_version: int
    unit_key: str
    title: str
    solution: str | None
    statement: str
    prompt: str
    answer_basis: str | None
    can_assess: bool
    task_ref: TaskRef
    link_event_id: UUID
    generated_from: UUID | None

    def question_text(self) -> str:
        return "\n".join(part for part in (self.statement, self.prompt.strip()) if part)


async def select_bank_units(
    db: AsyncConnection,
    course_id: UUID,
    task: TaskRef,
    *,
    can_assess: bool,
    excluded_ids: set[UUID],
) -> list[BankSupplyUnit]:
    """按课程、固定任务和审核版读取。已接触的老修订或临时题均排除整题。"""
    rows = await db.execute(
        text("""
        SELECT l.item_id,l.item_version,l.unit_key,l.can_assess,l.source_event_id,
               e.generated_from,v.content->>'title' AS title,v.content->>'statement' AS statement,
               u->>'prompt' AS prompt,u->>'answer_basis' AS basis,(
                   SELECT sol->>'content' FROM jsonb_array_elements(v.content->'solutions')
                     WITH ORDINALITY AS s(sol,n)
                   WHERE COALESCE(jsonb_array_length(sol->'unit_keys'),0)=0
                      OR sol->'unit_keys' ? l.unit_key
                   ORDER BY n LIMIT 1
               ) AS solution
        FROM domain.item_task_link l JOIN domain.bank_entry e
            ON (e.course_id,e.item_id,e.selected_version)=(l.course_id,l.item_id,l.item_version)
        JOIN domain.object_version v ON (v.object_id,v.version)=(l.item_id,l.item_version)
        CROSS JOIN LATERAL jsonb_array_elements(v.content->'units') u
        WHERE l.course_id=:course AND l.task_id=:task AND l.task_version=:version AND l.active
          AND u->>'key'=l.unit_key AND (NOT :assess OR l.can_assess)
          AND NOT (l.item_id=ANY(CAST(:excluded AS uuid[])))
          AND (e.generated_from IS NULL OR NOT (e.generated_from=ANY(CAST(:excluded AS uuid[]))))
        ORDER BY l.can_assess DESC,l.item_id,l.unit_key
    """),
        {
            "course": course_id,
            "task": task.object_id,
            "version": task.version,
            "assess": can_assess,
            "excluded": list(excluded_ids),
        },
    )
    return [
        BankSupplyUnit(
            item_id=row.item_id,
            item_version=row.item_version,
            unit_key=row.unit_key,
            title=row.title,
            solution=row.solution,
            statement=row.statement,
            prompt=row.prompt,
            answer_basis=row.basis,
            can_assess=row.can_assess,
            task_ref=task,
            link_event_id=row.source_event_id,
            generated_from=row.generated_from,
        )
        for row in rows
    ]
