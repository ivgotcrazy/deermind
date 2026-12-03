"""从本课程的题库获得设问，冻结当次题面和私有判据供事后回看。"""

from datetime import datetime
from uuid import UUID, uuid5

from pydantic import JsonValue
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncConnection

from deermind.abstractions.encoding import canonical_json
from deermind.abstractions.events import Ref
from deermind.abstractions.task_supply import SuppliedTask, TaskSupplyRequested, UnfilledSupply
from deermind.spaces.domain.analysis_facts import AnalysisArtifact
from deermind.spaces.domain.bank_queries import select_bank_units
from deermind.spaces.domain.public import TaskInstance, TaskRef
from deermind.spaces.domain.rich_content import paragraph


def question_snapshot(task: TaskRef, title: str, prompt: str, answer: str | None) -> TaskInstance:
    return TaskInstance(
        title=title,
        task_ref=task,
        statement=paragraph(prompt, "statement"),
        answer_basis=paragraph(answer, "reference") if answer else None,
        reference_solutions=[],
        source_refs=[],
    )


def freeze_question(
    requested: TaskSupplyRequested,
    trigger: UUID,
    input_ref: Ref,
    item_id: UUID,
    version: int,
    unit_key: str,
    task: TaskInstance,
    prompt: str,
    answer: str | None,
    can_assess: bool,
    now: datetime,
    *,
    link_event: UUID | None = None,
    generated_by: UUID | None = None,
    solution: str | None = None,
) -> tuple[SuppliedTask, AnalysisArtifact]:
    """历史读取绑定当次设问及 Task，收录、换版或停用不会改变这份依据。"""
    generated = generated_by is not None
    if requested.purpose == "example" and solution:
        task = task.model_copy(update={"answer_basis": paragraph(solution, "reference")})
    identity = uuid5(trigger, f"question:{item_id}:{version}:{unit_key}")
    check = Ref(owner="domain", type="use_check", id=str(identity))
    fixed = Ref(
        owner="domain",
        type="generated_item" if generated else "bank_item",
        id=str(item_id),
        version=version,
        path=f"/supply/{identity}",
    )
    payload: dict[str, JsonValue] = {
        "item_id": str(item_id),
        "item_version": version,
        "unit_key": unit_key,
        "course_id": str(requested.course_id),
        "question": task.model_dump(mode="json"),
        "can_assess": can_assess,
        "generated": generated,
        "title": task.title,
        "prompt": prompt,
        "answer_basis": answer,
        "solution": solution,
        "link_event_id": str(link_event) if link_event else None,
        "ai_candidate_ref": str(generated_by) if generated_by else None,
        "result": "passed",
    }
    artifact = AnalysisArtifact(
        artifact_id=identity,
        domain_id=requested.domain_id,
        kind="use_check",
        input_ref=input_ref,
        definition_refs=[requested.task_ref],
        payload=payload,
        rule_ref=Ref(owner="domain", type="rule", id="course_item_supply", version=1),
        model_call_ref=None,
        command_ref=requested.request_ref,
        created_at=now,
    )
    item = SuppliedTask(
        task_instance_ref=fixed,
        content_ref=fixed,
        reference_solution_refs=[],
        matched_method_refs=[],
        use_check_ref=check,
        source="generated" if generated else "existing",
        can_assess=can_assess,
        claim_aspects=requested.claim_aspects if can_assess else [],
    )
    return item, artifact


async def read_snapshot(db: AsyncConnection, fixed: Ref) -> TaskInstance | None:
    if not fixed.path or not fixed.path.startswith("/supply/"):
        return None
    try:
        identity = UUID(fixed.path.removeprefix("/supply/"))
    except ValueError:
        return None
    body = await db.scalar(
        text("""
        SELECT payload->'question' FROM domain.artifact
        WHERE artifact_id=:id AND kind='use_check' AND payload->>'item_id'=:item
          AND payload->>'item_version'=:version AND payload->>'generated'=:generated
    """),
        {
            "id": identity,
            "item": fixed.id,
            "version": str(fixed.version),
            "generated": "true" if fixed.type == "generated_item" else "false",
        },
    )
    return TaskInstance.model_validate_json(canonical_json(body)) if body else None


async def course_stock(
    db: AsyncConnection,
    req: TaskSupplyRequested,
    task: TaskRef,
    trigger: UUID,
    input_ref: Ref,
    now: datetime,
) -> tuple[list[SuppliedTask], list[AnalysisArtifact], UnfilledSupply | None, list[str]]:
    assert req.course_id is not None
    items: list[SuppliedTask] = []
    artifacts: list[AnalysisArtifact] = []
    seen: list[str] = []
    if req.exposed_instances is None:
        return (
            [],
            [],
            UnfilledSupply(
                count=req.count,
                condition=req.assessment_constraints,
                reason="exposure_unknown",
                retryable=False,
            ),
            [],
        )
    candidates = await select_bank_units(
        db,
        req.course_id,
        task,
        can_assess=req.purpose == "assessment",
        excluded_ids={UUID(item.id) for item in req.exposed_instances},
    )
    for old in req.exposed_instances:
        if old.type in {"bank_item", "generated_item"} and (
            previous := await read_snapshot(db, old)
        ):
            seen.append(canonical_json(previous.statement.model_dump(mode="json")))
    for unit in candidates:
        prompt = unit.question_text()
        question = question_snapshot(task, unit.title, prompt, unit.answer_basis)
        key = canonical_json(question.statement.model_dump(mode="json"))
        if key in seen:
            continue
        seen.append(key)
        if req.assessment_constraints or len(items) >= req.count:
            continue
        chosen, check = freeze_question(
            req,
            trigger,
            input_ref,
            unit.item_id,
            unit.item_version,
            unit.unit_key,
            question,
            prompt,
            unit.answer_basis,
            unit.can_assess,
            now,
            link_event=unit.link_event_id,
            solution=unit.solution,
        )
        items.append(chosen)
        artifacts.append(check)
    missing = req.count - len(items)
    return (
        items,
        artifacts,
        (
            UnfilledSupply(
                count=missing,
                condition=req.assessment_constraints,
                reason="requires_semantic_check"
                if req.assessment_constraints
                else "no_eligible_instance",
                retryable=True,
            )
            if missing
            else None
        ),
        seen,
    )
