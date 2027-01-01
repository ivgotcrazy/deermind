"""将校验过的草稿卡绑定到同版正式任务，和发布共用事务。"""

from uuid import UUID, uuid5

from deermind.abstractions.encoding import canonical_json
from deermind.abstractions.events import Ref
from deermind.foundation.system.public.errors import RequestError
from deermind.product.materials.anchors import (
    change_error,
    checks,
    decisions,
    exclusion_valid,
    reconcile,
    scope_error,
)
from deermind.product.materials.teaching_model import published_task_id
from deermind.product.public.anchors import Anchor
from deermind.product.public.material_editions import ContentNode, TeachingModel
from deermind.spaces.domain.item_bank.public import (
    AnchorBinding,
    BankItemContent,
    BankUnit,
    GeneratedOrigin,
    ParsingBank,
    TaskRef,
    WorkedSolution,
)
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncConnection


async def load_cards(
    db: AsyncConnection, edition: UUID, model: TeachingModel, nodes: list[ContentNode]
) -> list[Anchor]:
    data = await db.scalar(
        text("SELECT results FROM product.anchor_batch WHERE edition_id=:id"), {"id": edition}
    )
    if not data:
        return reconcile(model, nodes, [])
    return reconcile(model, nodes, [Anchor.model_validate_json(canonical_json(r)) for r in data])


def verify(model: TeachingModel, rows: list[Anchor]) -> dict[str, bool]:
    result = decisions(rows, [t.key for t in model.tasks])
    tasks = {t.key: t for t in model.tasks}
    for row in rows:
        if (
            row.status == "excluded"
            and row.replacement_revision is None
            and not (row.reviewer and row.type_basis)
        ):
            task = tasks[row.task]
            for choice in (row.initial, row.counter):
                if (
                    not choice
                    or choice.role != row.role
                    or not exclusion_valid(
                        choice,
                        {
                            "goal": task.description,
                            "requirements": [r.model_dump() for r in task.published_requirements()],
                            "constraint": task.assessment_requirements.transfer_constraint
                            if task.assessment_requirements
                            else None,
                        },
                    )
                ):
                    raise RequestError(
                        409, "incomplete_anchor", "迁移排除依据缺失或与当前任务不符。"
                    )
        if row.status == "accepted" and row.card and row.audit:
            ref = next(x for x in rows if x.task == row.task and x.role == "independent")
            if (
                scope_error(model, tasks[row.task], row.card)
                or change_error(row, ref, row.audit)
                or sorted(checks(tasks[row.task], row.role, row.card))
                != sorted(f.code for f in row.audit.findings)
                or not row.blind
                or len(row.blind.answers) != len(row.card.parts)
                or (
                    row.role != "independent"
                    and row.replacement_revision is None
                    and (not row.initial or (row.initial.decision == "exclude" and not row.counter))
                )
            ):
                raise RequestError(
                    409, "incomplete_anchor", "缺少逐项复核、逐问盲解或迁移类型依据。"
                )
    return result


async def bind(
    db: AsyncConnection,
    bank: ParsingBank[AsyncConnection],
    edition: UUID,
    course: UUID,
    actor: Ref,
    request: UUID,
    rows: list[Anchor],
    only: str | None = None,
) -> None:
    current = await bank.current_anchors(db, edition)
    if only and (
        {role for key, role in current if key == only}
        != {r.role for r in rows if r.task == only and r.status == "accepted"}
    ):
        raise RequestError(409, "anchor_roles_changed", "替换不得改变已发布任务的迁移类型集合。")
    for i, a in enumerate(rows):
        if (only and a.task != only) or not a.card or a.status != "accepted":
            continue
        ref = current.get((a.task, a.role))
        if only and (not ref or a.replacement_revision != ref[2] or a.item_id):
            raise RequestError(409, "anchor_changed", "只能切换已重新生成并确认的完整基准套题。")
        root = uuid5(request, canonical_json([a.task, a.role]))
        content = BankItemContent(
            title=a.card.title,
            statement=a.card.stem,
            structured=True,
            source=GeneratedOrigin(
                kind="generated", generated_id=root, check_id=uuid5(root, "review")
            ),
            units=[
                BankUnit(
                    key=str(j),
                    prompt=p.prompt,
                    draw=p.draw,
                    answer=p.answer,
                    answer_origin="system",
                    answer_basis=p.basis,
                    responses=p.responses,
                    answer_key=p.answer_key,
                    solutions=[WorkedSolution(content=p.solution, origin="system")],
                    requires_source_image=False,
                )
                for j, p in enumerate(a.card.parts, 1)
            ],
        )
        content.check_ready()
        item, version = await bank.bind_anchor(
            db,
            course,
            actor,
            request,
            AnchorBinding(
                edition=edition,
                task=TaskRef(kind="task", object_id=published_task_id(edition, a.task), version=1),
                task_key=a.task,
                role=a.role,
                content=content,
                proof=a.model_dump_json(),
                revision=ref[2] if only and ref else 0,
            ),
        )
        rows[i] = a.model_copy(
            update={
                "replacement_revision": None,
                "item_id": item,
                "item_version": version,
                "ref_revision": (ref[2] if ref else 0) + 1,
            }
        )
    await db.execute(
        text(
            """
            UPDATE product.anchor_batch SET results=CAST(:data AS jsonb),
            generation=generation+1
            WHERE edition_id=:id
            """
        ),
        {"id": edition, "data": canonical_json([a.model_dump(mode="json") for a in rows])},
    )
