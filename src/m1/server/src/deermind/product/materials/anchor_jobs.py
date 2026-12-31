"""管理员显式启动建题。每一步独立提交；工作流只带步骤号及模型候选引用。"""

import re
from typing import TYPE_CHECKING
from uuid import UUID

from deermind.abstractions.encoding import canonical_json
from deermind.abstractions.events import Ref
from deermind.abstractions.executions import Authorization, Execution, RunInput, State
from deermind.foundation.ai import store as ai_store
from deermind.foundation.system.executions import commands, store
from deermind.foundation.system.executions.contracts import Caller, Entry
from deermind.foundation.system.public.errors import RequestError
from deermind.product.materials import anchor_release
from deermind.product.materials.anchors import (
    apply_step,
    approval_key,
    card_blocker,
    next_step,
    reconcile,
    visible,
)
from deermind.product.materials.editions import read_edition
from deermind.product.materials.teaching_model import validate_model
from deermind.product.persistence.receipts import claim_request, complete_request
from deermind.product.public.anchors import Anchor, AnchorBoard, AnchorCommand
from deermind.product.public.authentication import SessionView
from deermind.product.public.material_editions import ContentNode, TeachingModel
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncConnection

if TYPE_CHECKING:
    from deermind.product.materials.assistant import MaterialAssistant

BUILD = "product.build_anchors"


async def lock(db: AsyncConnection, kind: str, key: UUID) -> None:
    if kind != "anchor_batch" or not await db.scalar(
        text("SELECT edition_id FROM product.anchor_batch WHERE edition_id=:id FOR UPDATE"),
        {"id": key},
    ):
        raise PermissionError("找不到建题批次。")


async def check(db: AsyncConnection, work: Execution, grant: Authorization, action: str) -> None:
    if work.input_ref.id != str(work.scope_id) or grant.initiator_ref.type != "account":
        raise PermissionError("基准题授权范围不匹配。")


async def finalize(db: AsyncConnection, work: Execution, state: State, result: Ref | None) -> None:
    if state != "completed":
        await db.execute(
            text(
                """
                UPDATE product.anchor_batch SET state='failed',ended=now(),
                failure='模型调用失败或执行中断，请检查执行记录后继续。'
                WHERE execution_id=:x AND state IN ('running','stopping')
                """
            ),
            {"x": work.execution_id},
        )


def anchor_entry(workflow: str, queue: str) -> Entry:
    return Entry(
        "product",
        BUILD,
        "ai_operation",
        Ref(owner="product", type="operation", id=BUILD, version=1),
        workflow,
        queue,
        lock,
        check,
        finalize,
    )


async def inputs(
    db: AsyncConnection, book: UUID, key: UUID, *, require_ready: bool = False
) -> tuple[TeachingModel, list[ContentNode], int, bool]:
    value = await read_edition(db, book, key)
    if (
        value.kind != "extraction"
        or not value.tree_id
        or not isinstance(value.teaching, TeachingModel)
        or value.status not in {"draft", "published"}
    ):
        raise RequestError(409, "invalid_edition", "请先完成领域模型提炼。")
    tree = await read_edition(db, book, value.tree_id)
    if tree.status != "published":
        raise RequestError(409, "invalid_tree", "请先发布教材内容。")
    if require_ready:
        if (
            value.pending is not None
            or any(r.kind == "model" and r.resolution is None for r in value.reviews)
            or not value.teaching.tasks
            or any(t.assessment_requirements is None for t in value.teaching.tasks)
        ):
            raise RequestError(409, "incomplete", "请先处理待核对内容并补全教学任务。")
        validate_model(value.teaching, tree.nodes)
    return value.teaching, tree.nodes, value.revision, value.status == "published"


def confirmation_block(row: Anchor) -> str:
    """审核界面和确认写入使用同一个缺项检查。"""
    if row.status != "confirmation" or not row.requires_confirmation:
        return "当前候选无需确认。"
    if not row.card or not row.audit:
        return "题卡或复核记录缺失，请重新核对。"
    if not row.blind or len(row.blind.answers) != len(row.card.parts):
        return "独立试答未覆盖每个小问，请重新核对。"
    return card_blocker(row.card)


def revise(rows: list[Anchor], cmd: AnchorCommand, principal: UUID) -> None:
    if cmd.action not in {"edit", "exclude", "reject", "regenerate", "confirm", "mark_applicable"}:
        return
    a = next((a for a in rows if a.task == cmd.task and a.role == cmd.role), None)
    if not a:
        raise RequestError(422, "missing_role", "请选择一项任务和角色。")
    if a.status == "excluded" or a.applicability == "excluded":
        raise RequestError(409, "type_locked", "该类型已排除。")
    if cmd.action == "mark_applicable":
        if a.role == "independent" or not a.initial or a.applicability == "applicable":
            raise RequestError(409, "type_locked", "只能确认已初判的未决迁移类型。")
        rows[rows.index(a)] = a.model_copy(update={"applicability": "applicable"})
        return
    if cmd.action == "confirm":
        if cmd.card != a.card or confirmation_block(a):
            raise RequestError(
                409, "anchor_changed", "当前题卡无法确认，请刷新后核对题目和复核结果。"
            )
        if a.reason.strip() and not cmd.reason.strip():
            raise RequestError(422, "reason_required", "请说明核对疑点后仍可采用的理由。")
        rows[rows.index(a)] = a.model_copy(
            update={
                "status": "accepted",
                "applicability": None if a.role == "independent" else "applicable",
                "approval": approval_key(a),
                "reviewer": str(principal),
                "approval_note": cmd.reason.strip(),
            }
        )
        return
    if a.role != "independent" and not any(
        r.task == a.task and r.role == "independent" and r.status == "accepted" for r in rows
    ):
        raise RequestError(409, "reference_missing", "请先通过独立基准核验。")
    if cmd.action in {"exclude", "reject"}:
        if not cmd.reason.strip():
            raise RequestError(422, "reason_required", "请写明裁决依据。")
        if cmd.action == "exclude":
            if a.applicability == "applicable" or a.status == "accepted":
                raise RequestError(409, "type_locked", "已确认适用，只能退题或换题。")
            last = {"A": 3, "B": 4, "C": 5}.get(a.role, 0)
            if (
                a.role == "independent"
                or not a.initial
                or not cmd.type_basis
                or not re.fullmatch(rf"(?:G[1-5]|{a.role}[1-{last}])", cmd.type_basis.criterion)
            ):
                raise RequestError(
                    422,
                    "exclusion_invalid",
                    "只有已评判的迁移类型可以排除，请写明标准编号与具体冲突。",
                )
            if (
                a.counter and a.counter.decision != "exclude" or a.initial.decision == "try"
            ) and not cmd.response.strip():
                raise RequestError(422, "counter_required", "请说明可行方案为何仍不成立。")
        changed = a.model_copy(
            update={
                "applicability": "excluded" if cmd.action == "exclude" else a.applicability,
                "type_basis": cmd.type_basis if cmd.action == "exclude" else a.type_basis,
                "status": "excluded" if cmd.action == "exclude" else "rejected",
                "approval": "",
                "approval_note": "",
                "reviewer": str(principal),
                "reason": (cmd.reason + " " + cmd.response).strip(),
            }
        )
    else:
        if cmd.action == "edit" and not cmd.card:
            raise RequestError(422, "missing_card", "请提供完整题卡。")
        new = cmd.card if cmd.action == "edit" else None
        same = bool(new and a.card and visible(new) == visible(a.card))
        changed = Anchor(
            task=a.task,
            role=a.role,
            fingerprint=a.fingerprint,
            applicability=a.applicability,
            replacement_revision=a.replacement_revision,
            requires_confirmation=a.requires_confirmation,
            initial=a.initial,
            counter=a.counter,
            attempt=a.attempt + 1,
            card=new,
            blind=a.blind if same else None,
            reason=cmd.reason,
        )
    rows[rows.index(a)] = changed


async def record(
    db: AsyncConnection,
    key: UUID,
    actor: UUID,
    op: str,
    details: str,
    candidate: UUID | None = None,
) -> None:
    await db.execute(
        text("""
        INSERT INTO product.anchor_history(edition_id,generation,operation,actor,
        execution_id,candidate,details)
        SELECT edition_id,generation,:op,:actor,execution_id,:candidate,CAST(:details AS jsonb)
        FROM product.anchor_batch WHERE edition_id=:id
    """),
        {"id": key, "actor": actor, "op": op, "candidate": candidate, "details": details},
    )


def encode(rows: list[Anchor]) -> str:
    return canonical_json([a.model_dump(mode="json") for a in rows])


class AnchorJobs:
    def __init__(self, assistant: MaterialAssistant) -> None:
        self.service = assistant

    async def board(self, session: SessionView, book: UUID, key: UUID) -> AnchorBoard:
        self.service.materials.administrator(session)
        async with self.service.engine.begin() as db:
            await db.execute(text("SET TRANSACTION ISOLATION LEVEL REPEATABLE READ"))
            model, nodes, revision, published = await inputs(db, book, key)
            rows = await anchor_release.load_cards(db, key, model, nodes)
            batch = (
                await db.execute(
                    text("""
                SELECT b.generation,b.state,b.failure,u.request_count,
                u.known_input_tokens+u.known_output_tokens AS tokens,
                extract(epoch FROM coalesce(b.ended,now())-b.started) AS seconds
                FROM product.anchor_batch b LEFT JOIN ai.execution_usage u USING(execution_id)
                WHERE edition_id=:id
            """),
                    {"id": key},
                )
            ).first()
            blocks = {
                f"{row.task}/{row.role}": issue
                for row in rows
                if row.status == "confirmation" and (issue := confirmation_block(row))
            }
            if not batch:
                return AnchorBoard(
                    revision=revision,
                    generation=0,
                    state="idle",
                    rows=rows,
                    confirmation_blocks=blocks,
                )
            refs = (
                await self.service.materials.domain.bank.current_anchors(db, key)
                if published
                else {}
            )
            history = await db.execute(
                text("""
                SELECT generation,operation,details->>'task' AS task,details->>'role' AS role,
                details->>'reason' AS reason FROM product.anchor_history WHERE edition_id=:id
                ORDER BY id DESC LIMIT 80
            """),
                {"id": key},
            )
            names = {t.key: t.name for t in model.tasks}
            actions = {
                "confirm": "确认通过",
                "prepare": "开始生成",
                "edit": "修订",
                "replace": "替换",
                "stop": "请求停止",
                "regenerate": "重出",
                "exclude": "排除",
                "mark_applicable": "确认适用",
                "reject": "否决",
                "anchor_generate": "建题",
                "anchor_types": "类型初判",
                "anchor_solve": "盲解",
                "anchor_review": "质量复核",
                "anchor_counter": "反向复核",
            }
            return AnchorBoard(
                revision=revision,
                generation=batch.generation,
                confirmation_blocks=blocks,
                state=batch.state,
                rows=rows,
                requests=batch.request_count or 0,
                tokens=batch.tokens or 0,
                seconds=int(batch.seconds or 0),
                error=batch.failure,
                inactive=[f"{k}/{r}" for (k, r), v in refs.items() if not v[3]],
                history=[
                    f"#{h.generation} {names.get(h.task, '')} "
                    f"{'独立' if h.role == 'independent' else h.role or ''} "
                    f"{actions.get(h.operation, '')} {h.reason or ''}"
                    for h in history
                ],
            )

    async def command(
        self, session: SessionView, book: UUID, key: UUID, cmd: AnchorCommand
    ) -> None:
        svc = self.service
        principal = svc.materials.administrator(session)
        actor = Ref(owner="product", type="account", id=str(principal))
        async with svc.engine.begin() as db:
            receipt = await claim_request(
                db,
                principal_id=str(principal),
                action=BUILD,
                scope_id=str(key),
                request_id=str(cmd.request_id),
                normalized_input={"book": str(book), **cmd.model_dump(mode="json")},
            )
            if receipt.result_ref:
                return
            source = (
                await db.execute(
                    text("SELECT import_id,course_id FROM product.textbook WHERE textbook_id=:id"),
                    {"id": book},
                )
            ).one_or_none()
            if not source:
                raise RequestError(404, "book_missing", "教材不存在。")
            await svc.materials.read_import(db, source.import_id, lock=True)
            model, nodes, revision, published = await inputs(
                db, book, key, require_ready=cmd.action != "stop"
            )
            args = {"id": key}
            await db.execute(
                text(
                    """
                    INSERT INTO product.anchor_batch(edition_id) VALUES (:id)
                    ON CONFLICT DO NOTHING
                    """
                ),
                args,
            )
            batch = (
                await db.execute(
                    text("SELECT * FROM product.anchor_batch WHERE edition_id=:id FOR UPDATE"), args
                )
            ).one()
            if revision != cmd.revision or batch.generation != cmd.generation:
                raise RequestError(409, "anchor_conflict", "任务或基准题已更新，请刷新后再操作。")
            rows = await anchor_release.load_cards(db, key, model, nodes)
            scope = Ref(
                owner="product", type="anchor_batch", id=str(key), path=str(book), revision=revision
            )
            if cmd.action == "stop":
                await db.execute(
                    text(
                        """
                        UPDATE product.anchor_batch SET state='stopping'
                        WHERE edition_id=:id AND state='running'
                        """
                    ),
                    args,
                )
            elif batch.state in {"running", "stopping"}:
                if cmd.action != "prepare":
                    raise RequestError(409, "anchor_work_active", "请等待本批完成或停止。")
            elif cmd.action in {"confirm", "mark_applicable"}:
                if published and cmd.action == "mark_applicable":
                    raise RequestError(409, "published", "已发布的类型不可修改。")
                # 单卡确认不发起模型请求，保留上一批用量和时间，连续审核不会被后台建题打断。
                revise(rows, cmd, principal)
                await db.execute(
                    text("""
                    UPDATE product.anchor_batch SET results=CAST(:data AS jsonb),
                    generation=generation+1 WHERE edition_id=:id
                    """),
                    {**args, "data": encode(rows)},
                )
            elif cmd.action == "replace":
                if not published or not cmd.task:
                    raise RequestError(422, "invalid_replacement", "只能替换已发布任务的基准。")
                anchor_release.verify(
                    model.model_copy(
                        update={"tasks": [t for t in model.tasks if t.key == cmd.task]}
                    ),
                    [a for a in rows if a.task == cmd.task],
                )
                await anchor_release.bind(
                    db,
                    svc.materials.domain.bank,
                    key,
                    source.course_id,
                    actor,
                    receipt.request_ref,
                    rows,
                    cmd.task,
                )
            else:
                if published and not await svc.materials.domain.bank.current_anchors(db, key):
                    raise RequestError(
                        409, "no_reference", "该版本没有正式基准引用，请先复制为新草稿。"
                    )
                if published and cmd.action in {"reject", "exclude"}:
                    raise RequestError(409, "published", "不能直接修改正式任务的迁移裁决。")
                if published and cmd.action in {"edit", "regenerate"}:
                    refs = await svc.materials.domain.bank.current_anchors(db, key)
                    if (cmd.task, cmd.role) not in refs:
                        raise RequestError(409, "published", "不能增加已发布任务的迁移类型。")
                    current = next(r for r in rows if r.task == cmd.task and r.role == cmd.role)
                    if current.replacement_revision is None:
                        if cmd.action != "regenerate":
                            raise RequestError(409, "replace_set", "请先重新生成整套基准题。")
                        # 旧卡和裁决仍由正式引用保存，批次表仅承载新候选。
                        for pos, row in enumerate(rows):
                            if row.task != cmd.task:
                                continue
                            ref = refs.get((row.task, row.role))
                            rows[pos] = row.model_copy(
                                update={
                                    "replacement_revision": ref[2] if ref else 0,
                                    "applicability": None
                                    if row.role == "independent"
                                    else "applicable"
                                    if ref
                                    else "excluded",
                                    "item_id": None,
                                    "item_version": None,
                                    "card": None,
                                    "approval": "",
                                    "audit": None,
                                    "blind": None,
                                    "status": "waiting" if ref else "excluded",
                                }
                            )
                        cmd = cmd.model_copy(update={"role": "independent"})
                revise(rows, cmd, principal)
                rows = reconcile(model, nodes, rows)
                role = cmd.role if cmd.role != "independent" else None
                step = (
                    next_step(model, nodes, rows, cmd.task, role)
                    if cmd.action in {"prepare", "regenerate", "edit"}
                    else None
                )
                execution = None
                if step:
                    if not svc.config:
                        raise RequestError(503, "model_disabled", "未启用教材模型。")
                    limit = 52 * (1 if cmd.task else len(model.tasks))
                    cfg = svc.config
                    budget = cfg.budget.model_copy(
                        update={
                            "max_model_requests": limit,
                            "max_total_tokens": max(cfg.budget.max_total_tokens, limit * 12000),
                        }
                    )
                    work = await store.accept(
                        db,
                        svc.registry,
                        Caller(
                            actor,
                            "product",
                            frozenset({("anchor_batch", key)}),
                            frozenset({"accept"}),
                        ),
                        entry_name=BUILD,
                        scope_kind="anchor_batch",
                        scope_id=key,
                        acceptance_key=str(receipt.request_ref),
                        input_ref=scope,
                        seconds=limit * 180,
                        basis_refs=[scope],
                        ai_config_ref=receipt.request_ref,
                    )
                    await ai_store.pin(db, work, cfg.model_copy(update={"budget": budget}))
                    execution = work.execution_id
                await db.execute(
                    text("""
                    UPDATE product.anchor_batch SET results=CAST(:data AS jsonb),
                    generation=generation+1,
                    state=:state,execution_id=:x,seq=0,repair='',failure='',started=now(),
                    ended=CASE WHEN :state='running' THEN NULL ELSE now() END,
                    task_key=:task,role=:role,target_revision=:revision WHERE edition_id=:id
                """),
                    {
                        **args,
                        "data": encode(rows),
                        "state": "running" if step else "finished",
                        "x": execution,
                        "task": cmd.task,
                        "role": role,
                        "revision": revision,
                    },
                )
            await record(db, key, principal, cmd.action, cmd.model_dump_json())
            await complete_request(db, receipt, scope)

    async def advance(self, run: RunInput, candidate: str, raw: str) -> list[str]:
        svc = self.service
        key = UUID(run.input_ref.id)
        async with svc.engine.begin() as db:
            work = await store.lock_owned(db, svc.registry, run.execution_id)
            if work.state == "completed":
                return []
            await store.active(db, svc.registry, run, "step")
            batch = (
                await db.execute(
                    text("SELECT * FROM product.anchor_batch WHERE edition_id=:id"), {"id": key}
                )
            ).one()
            if batch.execution_id != run.execution_id:
                raise PermissionError("建题批次已失效。")
            model, nodes, revision, _ = await inputs(
                db, UUID(str(work.input_ref.path)), key, require_ready=True
            )
            if revision != batch.target_revision:
                raise ValueError("版本已变更。")
            rows = await anchor_release.load_cards(db, key, model, nodes)
            step = next_step(model, nodes, rows, batch.task_key, batch.role)
            seq = int(batch.seq)
            repair = str(batch.repair)
            if (
                candidate
                and step
                and not await db.scalar(
                    text("SELECT 1 FROM product.anchor_history WHERE candidate=:id"),
                    {"id": UUID(candidate)},
                )
            ):
                actor = (await store.authorization(db, work.execution_id)).initiator_ref
                seq += 1
                try:
                    rows = apply_step(model, rows, step, raw)
                    repair = ""
                except ValueError as error:
                    if repair:
                        rows = [
                            a.model_copy(
                                update={
                                    "status": "review",
                                    "reason": "复核响应格式不完整，请重试。",
                                }
                            )
                            if (a.task, a.role) == (step.task, step.role)
                            else a
                            for a in rows
                        ]
                        repair = ""
                    else:
                        repair = "请修正格式后重新作答。" + str(error).split(" [type=")[0][:320]
                a = next(a for a in rows if a.task == step.task and a.role == step.role)
                await record(
                    db, key, UUID(actor.id), step.purpose, a.model_dump_json(), UUID(candidate)
                )
                rows = reconcile(model, nodes, rows)
                step = next_step(model, nodes, rows, batch.task_key, batch.role)
            done = not step or batch.state == "stopping"
            await db.execute(
                text("""
                UPDATE product.anchor_batch SET results=CAST(:data AS jsonb),seq=:seq,
                repair=:repair,
                state=:state,ended=CASE WHEN :done THEN now() ELSE NULL END WHERE edition_id=:id
            """),
                {
                    "data": encode(rows),
                    "id": key,
                    "seq": seq,
                    "repair": repair,
                    "done": done,
                    "state": "stopped"
                    if batch.state == "stopping"
                    else "finished"
                    if done
                    else "running",
                },
            )
            if done or not step:
                await commands.complete(db, svc.registry, run, work.input_ref)
                return []
            return [
                step.purpose,
                step.role,
                step.prompt + ("\n" + repair if repair else ""),
                str(seq),
            ]
