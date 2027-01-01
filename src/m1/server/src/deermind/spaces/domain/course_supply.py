"""从本课程的题库获得设问，冻结当次题面和私有判据供事后回看。"""

from collections.abc import Awaitable, Callable
from datetime import datetime
from uuid import UUID, uuid5

from pydantic import JsonValue, TypeAdapter
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncConnection

from deermind.abstractions.encoding import canonical_json
from deermind.abstractions.events import Ref
from deermind.abstractions.task_supply import (
    NotebookTarget,
    SuppliedTask,
    TaskSupplyRequested,
    review_digest,
)
from deermind.spaces.domain.analysis_facts import AnalysisArtifact
from deermind.spaces.domain.item_bank.notebook import notebook_items
from deermind.spaces.domain.item_bank.proof_answers import FixedQuestion, fixed_question
from deermind.spaces.domain.item_bank.public import BankItemContent
from deermind.spaces.domain.public import PresentedQuestion, TaskInstance, TaskRef, TopicQuestion
from deermind.spaces.domain.question_matching.public import duplicate_keys
from deermind.spaces.domain.rich_content import paragraph

USE_PAYLOAD = TypeAdapter(dict[str, JsonValue])
type NotebookAuthorization = Callable[
    [AsyncConnection, UUID, UUID, NotebookTarget], Awaitable[bool]
]


async def authorized_original(
    db: AsyncConnection,
    scope: UUID,
    course: UUID,
    target: NotebookTarget,
    authorize: NotebookAuthorization | None,
) -> FixedQuestion | None:
    """供题、落库和出示均须核对个人有效来源和同课固定题版。"""
    if authorize is None or not await authorize(db, scope, course, target):
        return None
    return await fixed_question(db, course, target.item_id, target.version, target.strict_key)


def question_snapshot(
    task: TaskRef | None, title: str, prompt: str, answer: str | None
) -> PresentedQuestion:
    if task is None:
        return TopicQuestion(
            title=title,
            statement=paragraph(prompt, "statement"),
            answer_basis=paragraph(answer, "reference") if answer else None,
            reference_solutions=[],
            source_refs=[],
        )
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


def anchor_chain(refs: dict[str, JsonValue]) -> dict[str, JsonValue]:
    return {
        role: {k: ref[k] for k in ("item_id", "version", "revision")}
        for role, ref in refs.items()
        if isinstance(ref, dict)
    }


async def valid_chain(
    db: AsyncConnection,
    course: UUID,
    task: TaskRef,
    refs: dict[str, JsonValue],
    *,
    issued: bool = False,
) -> bool:
    """已出示的题只追溯题错停用。未出示的题必须仍属于当前套。"""
    for role, ref in sorted(refs.items()):
        if not isinstance(ref, dict) or not await db.scalar(
            text("""
            SELECT 1 FROM domain.anchor_reference r JOIN domain.bank_entry e USING(item_id)
            WHERE r.task_id=:task AND r.task_version=:version AND e.course_id=:course
              AND r.role=:role AND r.revision=:revision AND r.item_id=:item
              AND r.item_version=:v AND r.proof->>'status'='accepted' AND r.proof->>'approval'<>''
              AND e.retirement_reason IS DISTINCT FROM 'item_error'
              AND (:issued OR (e.status='approved' AND e.selected_version=r.item_version
                  AND NOT EXISTS (
                  SELECT FROM domain.anchor_reference n WHERE n.task_id=r.task_id
                      AND n.task_version=r.task_version
                    AND n.role=r.role AND n.revision>r.revision)))
              FOR SHARE OF e
        """),
            {
                "course": course,
                "task": task.object_id,
                "version": task.version,
                "role": role,
                "revision": ref["revision"],
                "item": UUID(str(ref["item_id"])),
                "v": ref["version"],
                "issued": issued,
            },
        ):
            return False
    return True


def freeze_question(
    requested: TaskSupplyRequested,
    trigger: UUID,
    input_ref: Ref,
    item_id: UUID,
    version: int,
    unit_key: str,
    task: PresentedQuestion,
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
    signed_anchor: bool = False,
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
    if can_assess and requested.claim_aspects and review is not None:
        payload["assessment_rule"] = 2
        payload["trigger"] = str(trigger)
        if reviewed_by:
            payload["review_digest"] = review_digest(check, payload)
    artifact = AnalysisArtifact(
        artifact_id=identity,
        domain_id=requested.domain_id,
        kind="use_check",
        input_ref=input_ref,
        definition_refs=[requested.target, *requested.claim_aspects],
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
        practice_request=requested.practice_request,
        can_assess=can_assess,
        transfer_role=str(review["transfer_role"])
        if review and review.get("transfer_role")
        else None,
        claim_aspects=requested.claim_aspects if can_assess else [],
        verified_aspect=requested.claim_aspects[0].path
        if can_assess and (reviewed_by or signed_anchor) and len(requested.claim_aspects) == 1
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
    if not body:
        return None
    payload = USE_PAYLOAD.validate_python(body, strict=True)
    review = payload.get("review")
    question = payload.get("question")
    if isinstance(review, dict) and "anchor_role" in review and isinstance(question, dict):
        # 只复核发题时锁定的签署修订，后续停用、替换均不改写历史。
        payload.pop("signed_anchor", None)
        task = question.get("task_ref")
        if not isinstance(task, dict):
            return payload
        saved = await db.scalar(
            text("""
            SELECT v.content FROM domain.anchor_reference r
            JOIN domain.object_version v ON v.object_id=r.item_id AND v.version=r.item_version
            JOIN domain.bank_entry e ON e.item_id=r.item_id
            WHERE r.item_id=:item AND r.item_version=:version AND r.revision=:rev
              AND r.role=:role AND r.task_id=:task AND r.task_version=:task_version
              AND r.proof->>'approval'=:approval AND r.proof->>'status'='accepted'
              AND e.course_id=:course
        """),
            {
                "item": UUID(fixed.id),
                "version": fixed.version,
                "rev": review.get("reference_revision"),
                "role": review["anchor_role"],
                "task": UUID(str(task["object_id"])),
                "task_version": task["version"],
                "approval": review.get("approval"),
                "course": UUID(str(payload["course_id"])),
            },
        )
        if saved:
            item = BankItemContent.model_validate_json(canonical_json(saved))
            payload["signed_anchor"] = item.card().model_dump(mode="json") == question.get("card")
    return payload


async def valid_issued(
    db: AsyncConnection,
    fixed: Ref,
    *,
    protect: Callable[[AsyncConnection, UUID], Awaitable[None]] | None = None,
) -> bool:
    payload = await read_use_payload(db, fixed)
    if not payload or payload.get("assessment_rule") != 2:
        return False
    review = payload.get("review")
    question = payload.get("question")
    if not isinstance(review, dict) or not isinstance(question, dict):
        return False
    refs = review.get("anchor_chain")
    task = TaskRef.model_validate_json(canonical_json(question.get("task_ref")))
    course = UUID(str(payload["course_id"]))
    if protect:
        await protect(db, course)
    if not isinstance(refs, dict) or not await valid_chain(db, course, task, refs, issued=True):
        return False
    return bool(
        await db.scalar(
            text("""
        SELECT 1 FROM domain.bank_entry WHERE item_id=:item AND course_id=:course
        AND retirement_reason IS DISTINCT FROM 'item_error' FOR SHARE
    """),
            {"item": UUID(fixed.id), "course": course},
        )
    )


async def available_snapshot(db: AsyncConnection, fixed: Ref) -> PresentedQuestion | None:
    """仅在出示前重查供选资格，历史回看仍读原快照。"""
    payload = await read_use_payload(db, fixed)
    if not payload or not fixed.version:
        return None
    body = payload.get("question")
    if not body:
        return None
    question = TypeAdapter(PresentedQuestion).validate_json(canonical_json(body))
    review = payload.get("review")
    if isinstance(review, dict) and review.get("notebook_redo"):
        # 个人点名仅按原空间、原触发交付，不可借普通历史重做再次调用。
        return None
    if payload.get("can_assess"):
        if (
            not question.task_ref
            or not isinstance(review, dict)
            or payload.get("assessment_rule") != 2
        ):
            return None
        refs = review.get("anchor_chain")
        if not isinstance(refs, dict) or not await valid_chain(
            db, UUID(str(payload["course_id"])), question.task_ref, refs
        ):
            return None
    anchor = review.get("anchor_role") if isinstance(review, dict) else None
    if anchor and not payload.get("signed_anchor"):
        return None
    params = {
        "id": UUID(fixed.id),
        "version": fixed.version,
        "course": UUID(str(payload["course_id"])),
        "temporary": fixed.type == "generated_item",
        "task": question.task_ref.object_id if question.task_ref else None,
        "task_version": question.task_ref.version if question.task_ref else None,
        "role": anchor,
        "revision": review.get("reference_revision") if isinstance(review, dict) else None,
    }
    active = await db.scalar(
        text("""
        SELECT 1 FROM domain.bank_entry e
        JOIN domain.object_identity i ON i.object_id=e.item_id
        JOIN domain.object_version v ON v.object_id=i.object_id AND v.version=i.head_version
        WHERE e.item_id=:id AND e.course_id=:course AND NOT v.is_deleted AND v.version=:version
          AND ((e.status='approved' AND e.selected_version=v.version)
            OR (:temporary AND e.status='draft' AND e.revision=1))
          AND NOT EXISTS (
            SELECT 1 FROM domain.anchor_reference r WHERE r.task_id=:task
              AND r.task_version=:task_version AND r.role=:role AND r.revision>:revision
          ) FOR SHARE OF e
    """),
        params,
    )
    return question if active else None


async def read_snapshot(db: AsyncConnection, fixed: Ref) -> PresentedQuestion | None:
    payload = await read_use_payload(db, fixed)
    body = payload.get("question") if payload else None
    return TypeAdapter(PresentedQuestion).validate_json(canonical_json(body)) if body else None


def notebook_question(content: BankItemContent) -> PresentedQuestion:
    """整题保留客观键与逐问判据，随堂练习不绑定评价任务。"""
    prompt = "\n".join([content.statement, *(u.prompt for u in content.units)]).strip()
    bases = {u.key: u.basis() for u in content.units}
    return question_snapshot(None, content.title, prompt, "\n".join(bases.values())).model_copy(
        update={
            "card": content.card(),
            "answer_key": {u.key: u.answer_key for u in content.units},
            "unit_bases": bases,
        }
    )


def redo_question(
    requested: TaskSupplyRequested,
    trigger: UUID,
    input_ref: Ref,
    content: BankItemContent,
    now: datetime,
) -> tuple[SuppliedTask, AnalysisArtifact]:
    target = requested.notebook
    assert target and target.action == "redo"
    content.check_ready()
    return freeze_question(
        requested,
        trigger,
        input_ref,
        target.item_id,
        target.version,
        "whole",
        notebook_question(content),
        "\n".join([content.statement, *(u.prompt for u in content.units)]).strip(),
        "\n".join(u.basis() for u in content.units),
        False,
        now,
        solution="\n".join(s.content for u in content.units for s in u.solutions),
        review={"notebook_redo": True},
    )


async def repeat_question(
    db: AsyncConnection,
    requested: TaskSupplyRequested,
    trigger: UUID,
    input_ref: Ref,
    now: datetime,
) -> tuple[SuppliedTask, AnalysisArtifact] | None:
    """沿已见版本确认仍可供选，待核验临时题的首次例外不能延续到重做。"""
    fixed = requested.repeat_ref
    if not fixed or not fixed.version or not requested.course_id:
        return None
    question = await available_snapshot(db, fixed)
    if not question or not question.card:
        return None
    eligible = await db.scalar(
        text("""
        SELECT 1 FROM domain.bank_entry
        WHERE course_id=:course AND item_id=:item AND selected_version=:version
          AND status='approved' FOR SHARE
    """),
        {"course": requested.course_id, "item": UUID(fixed.id), "version": fixed.version},
    )
    if not eligible:
        return None
    saved = await read_use_payload(db, fixed)
    if not saved or str(requested.course_id) != saved.get("course_id"):
        return None
    return freeze_question(
        requested,
        trigger,
        input_ref,
        UUID(fixed.id),
        fixed.version,
        "whole",
        question,
        str(saved["prompt"]),
        str(saved["answer_basis"]) if saved.get("answer_basis") else None,
        False,
        now,
        solution=str(saved["solution"]) if saved.get("solution") else None,
        review={"repeat_ref": fixed.model_dump(mode="json")},
    )


async def seen_questions(
    db: AsyncConnection,
    exposed: list[Ref],
    *,
    course: UUID | None = None,
    require_complete: bool = False,
) -> list[str] | None:
    """用学生实际见过的题面去重，供迁移候选与此前练习对照。"""
    statements: list[str] = []
    uploads: set[tuple[UUID, int]] = set()
    for old in exposed:
        if old.path == "/upload":
            if old.owner != "domain" or old.type != "bank_item" or not old.version:
                if require_complete:
                    return None
                continue
            try:
                uploads.add((UUID(old.id), old.version))
            except ValueError:
                if require_complete:
                    return None
            continue
        if old.type not in {"bank_item", "generated_item"}:
            continue
        previous = await read_snapshot(db, old)
        if previous and previous.card:
            statements.extend(sorted(duplicate_keys(previous.card)))
        elif require_complete:
            return None
        elif previous:
            statements.append(canonical_json(previous.statement.model_dump(mode="json")))
    if uploads:
        items = await notebook_items(db, course, uploads) if course else {}
        if require_complete and items.keys() != uploads:
            return None
        for key in sorted(items):
            statements.extend(sorted(duplicate_keys(items[key].card)))
    return statements
