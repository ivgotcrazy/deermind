"""从本课程的题库获得设问，冻结当次题面和私有判据供事后回看。"""

from datetime import datetime
from uuid import UUID, uuid5

from pydantic import JsonValue, TypeAdapter
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncConnection

from deermind.abstractions.encoding import canonical_json
from deermind.abstractions.events import Ref
from deermind.abstractions.task_supply import SuppliedTask, TaskSupplyRequested
from deermind.spaces.domain.analysis_facts import AnalysisArtifact
from deermind.spaces.domain.public import TaskInstance, TaskRef
from deermind.spaces.domain.rich_content import paragraph

USE_PAYLOAD = TypeAdapter(dict[str, JsonValue])


def question_snapshot(task: TaskRef, title: str, prompt: str, answer: str | None) -> TaskInstance:
    return TaskInstance(
        title=title,
        task_ref=task,
        statement=paragraph(prompt, "statement"),
        answer_basis=paragraph(answer, "reference") if answer else None,
        reference_solutions=[],
        source_refs=[],
    )


def use_check_id(trigger: UUID, item_id: UUID, version: int, unit_key: str) -> UUID:
    """生成题与当次供题记录共用同一核验身份。"""
    return uuid5(trigger, f"question:{item_id}:{version}:{unit_key}")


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
    reviewed_by: UUID | None = None,
    review: dict[str, JsonValue] | None = None,
    solution: str | None = None,
) -> tuple[SuppliedTask, AnalysisArtifact]:
    """历史读取绑定当次设问及 Task，收录、换版或停用不会改变这份依据。"""
    generated = generated_by is not None
    if requested.purpose == "example" and solution:
        task = task.model_copy(update={"answer_basis": paragraph(solution, "reference")})
    identity = use_check_id(trigger, item_id, version, unit_key)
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
        "claim_aspects": [a.model_dump(mode="json") for a in requested.claim_aspects],
        "review": review,
        "review_candidate_ref": str(reviewed_by) if reviewed_by else None,
    }
    artifact = AnalysisArtifact(
        artifact_id=identity,
        domain_id=requested.domain_id,
        kind="use_check",
        input_ref=input_ref,
        definition_refs=[requested.task_ref, *requested.claim_aspects],
        payload=payload,
        rule_ref=Ref(owner="domain", type="rule", id="course_item_supply", version=1),
        model_call_ref=Ref(owner="runtime", type="ai_candidate", id=str(reviewed_by))
        if reviewed_by
        else None,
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
        verified_aspect=requested.claim_aspects[0].path
        if can_assess and reviewed_by and len(requested.claim_aspects) == 1
        else None,
    )
    return item, artifact


async def read_use_review(db: AsyncConnection, fixed: Ref) -> dict[str, JsonValue] | None:
    """只从实际用题的不可变引用读取管理员可回看的选题理由。"""
    if fixed.owner != "domain" or fixed.type not in {"generated_item", "bank_item"}:
        return None
    if not fixed.path or not fixed.path.startswith("/supply/"):
        return None
    try:
        identity = UUID(fixed.path.removeprefix("/supply/"))
    except ValueError:
        return None
    row = (
        await db.execute(
            text("""
        SELECT payload->>'title' AS title, payload->>'prompt' AS prompt,
               payload->'review'->>'reason' AS reason,
               payload->'review'->'coverage' AS coverage,
               payload->'review'->'coverage_labels' AS labels
          FROM domain.artifact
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
    ).one_or_none()
    if row is None or not row.reason:
        return None
    labels: dict[str, str] = row.labels or {}
    coverage: dict[str, str] = row.coverage or {}
    return {
        "title": row.title,
        "prompt": row.prompt,
        "reason": row.reason,
        "coverage": {labels.get(key, key): quote for key, quote in coverage.items()},
        "generated": fixed.type == "generated_item",
    }


async def read_use_payload(db: AsyncConnection, fixed: Ref) -> dict[str, JsonValue] | None:
    if fixed.owner != "domain" or fixed.type not in {"generated_item", "bank_item"}:
        return None
    if not fixed.path or not fixed.path.startswith("/supply/"):
        return None
    try:
        identity = UUID(fixed.path.removeprefix("/supply/"))
    except ValueError:
        return None
    body = await db.scalar(
        text("""
        SELECT payload FROM domain.artifact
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
    return USE_PAYLOAD.validate_python(body, strict=True) if body else None


async def read_snapshot(db: AsyncConnection, fixed: Ref) -> TaskInstance | None:
    payload = await read_use_payload(db, fixed)
    body = payload.get("question") if payload else None
    return TaskInstance.model_validate_json(canonical_json(body)) if body else None


async def seen_questions(db: AsyncConnection, exposed: list[Ref]) -> list[str]:
    """用学生实际见过的题面去重，供迁移候选与此前练习对照。"""
    statements: list[str] = []
    for old in exposed:
        if old.type in {"bank_item", "generated_item"} and (
            previous := await read_snapshot(db, old)
        ):
            statements.append(canonical_json(previous.statement.model_dump(mode="json")))
    return statements
