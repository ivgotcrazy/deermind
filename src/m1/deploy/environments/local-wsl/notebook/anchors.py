"""仅供错题本隔离重建使用。保留正式类型裁决，用原服务生成、核验和整组绑定。

先 inspect，再 seed。管理员通过原 API 生成并核实独立题后执行 restore，
再通过原 API 生成和核实迁移题。replace 后及清理后分别 verify。
"""

import argparse
import asyncio
import json
from collections import Counter
from dataclasses import dataclass
from datetime import UTC, datetime
from uuid import UUID, uuid5

from deermind.abstractions.encoding import canonical_json
from deermind.abstractions.events import Ref
from deermind.bootstrap.database import DatabaseSettings
from deermind.infrastructure.database.connection import application_engine
from deermind.product.materials import anchor_jobs, anchor_release
from deermind.product.materials.anchors import confirmed, next_step, reconcile, signature, visible
from deermind.product.materials.teaching_model import published_task_id
from deermind.product.public.anchors import ROLES, Anchor
from deermind.product.public.material_editions import ContentNode, TeachingModel
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncConnection, AsyncEngine

DATABASE = "deermind_nb_01"
WRITES = {"seed", "restore", "replace"}
type Key = tuple[str, str]


def require(ok: object, message: str) -> None:
    """维护检查遇错立即中止当前事务，不能被解释器优化开关关闭。"""
    if not ok:
        raise RuntimeError(message)


def freeze(results: list[dict[str, object]], tasks: list[str]) -> dict[Key, Anchor]:
    """只读原始判定，不解析旧题卡，也不把旧审核、旧签名转给新卡。"""
    frozen: dict[Key, Anchor] = {}
    for raw in results:
        row = Anchor.model_validate_json(
            canonical_json(
                {k: v for k, v in raw.items() if k not in {"card", "blind", "audit", "approval"}}
            )
        )
        key = row.task, row.role
        require(key not in frozen, f"重复的原判定 {key}")
        if row.role == "independent":
            require(row.status == "accepted", f"原独立基准未通过 {key}")
        else:
            require(row.initial and row.initial.role == row.role, f"缺原判定 {key}")
            require(not row.counter or row.counter.role == row.role, f"原反向核查错位 {key}")
            if row.status == "excluded":
                require(
                    row.reason.strip()
                    and (
                        row.reviewer
                        or (
                            row.initial
                            and row.initial.decision == "exclude"
                            and row.counter
                            and row.counter.decision == "exclude"
                        )
                    ),
                    f"原排除依据不足 {key}",
                )
            else:
                require(
                    row.status == "accepted"
                    and row.initial
                    and (row.initial.decision != "exclude" or row.counter),
                    f"原启用依据不足 {key}",
                )
        frozen[key] = row
    require(set(frozen) == {(t, r) for t in tasks for r in ROLES}, "原判定与发布任务不一致")
    return frozen


@dataclass
class Batch:
    """固定发布上下文及本轮处理之前的正式引用。"""

    course: UUID
    domain: UUID
    model: TeachingModel
    nodes: list[ContentNode]
    frozen: dict[Key, Anchor]
    stamp: str
    seeded: bool
    generation: int
    phase: str


async def load(db: AsyncConnection, args: argparse.Namespace) -> Batch:
    """读写均核对库名和冻结清单。写入期间锁住课程和题批，禁止并行改题。"""
    writing = args.action in WRITES
    if args.action == "verify":
        await db.execute(text("SET TRANSACTION ISOLATION LEVEL REPEATABLE READ"))
    elif not writing:
        await db.execute(text("SET TRANSACTION ISOLATION LEVEL REPEATABLE READ, READ ONLY"))
    require(await db.scalar(text("SELECT current_database()")) == DATABASE, "拒绝非隔离库")
    phase = await db.scalar(
        text("SELECT phase FROM notebook_rebuild.run WHERE batch_id=:batch AND manifest=:manifest"),
        {"batch": args.batch, "manifest": args.manifest},
    )
    require(phase in {"staged", "verified", "cleaned"}, "批号、清单或重建阶段不匹配")
    if writing:
        require(phase == "staged", "重建已封存，禁止写入")
        require(
            await db.scalar(
                text(
                    "SELECT 1 FROM product.accounts WHERE account_id=:actor "
                    "AND role='admin' AND status='active'"
                ),
                {"actor": args.actor},
            ),
            "不是有效的验收管理员",
        )
    params = {"edition": args.edition, "batch": str(args.batch)}
    lock = " FOR UPDATE OF c,b" if writing else ""
    data = (
        await db.execute(
            text(
                """
            SELECT e.textbook_id, c.course_id, c.domain_id, b.generation, b.state,
                   o.results, o.generation AS before, b.results=o.results AS untouched
            FROM product.material_edition e JOIN product.textbook t USING(textbook_id)
            JOIN product.course c USING(course_id) JOIN product.anchor_batch b USING(edition_id)
            JOIN notebook_rebuild.old_batch o USING(edition_id)
            WHERE e.edition_id=:edition AND e.status='published' AND NOT c.deleted
            """
                + lock
            ),
            params,
        )
    ).one()
    require(not writing or data.state not in {"running", "stopping"}, "请等待上一轮结束")
    model, nodes, revision, published = await anchor_jobs.inputs(
        db, data.textbook_id, args.edition, require_ready=True
    )
    require(published, "只允许原发布版")
    frozen = freeze(data.results, [t.key for t in model.tasks])
    old = (
        await db.execute(
            text("""
            SELECT DISTINCT ON (r.task_key,r.role) r.task_key,r.role,r.task_id,r.task_version,
                   r.item_id,r.item_version,r.revision,r.proof,v.content
            FROM notebook_rebuild.old_references r
            JOIN notebook_rebuild.old_items i USING(item_id)
            JOIN domain.object_version v ON v.object_id=r.task_id AND v.version=r.task_version
            WHERE r.edition_id=:edition AND NOT v.is_deleted
            ORDER BY r.task_key,r.role,r.revision DESC
            """),
            params,
        )
    ).all()
    expected = {k for k, a in frozen.items() if a.status == "accepted"}
    require({(r.task_key, r.role) for r in old} == expected, "迁移类型与原正式引用不一致")
    for r in old:
        a = frozen[r.task_key, r.role]
        require(
            (a.item_id, a.item_version, a.ref_revision) == (r.item_id, r.item_version, r.revision)
            and r.task_id == published_task_id(args.edition, a.task)
            and r.task_version == 1,
            f"原正式引用不一致 {a.task}/{a.role}",
        )
        if a.role == "independent":
            enabled = any((a.task, role) in expected for role in ROLES[1:])
            require(
                r.content["assessment_requirements"]["transfer"]["enabled"] is enabled,
                f"迁移开关与正式引用不一致 {a.task}",
            )
    stamp = signature(
        [
            revision,
            model.model_dump(mode="json", include={"tasks", "knowledge"}),
            [r.content for r in old if r.role == "independent"],
            [a.fingerprint for a in reconcile(model, nodes, [])],
            data.results,
        ]
    )
    prior = await db.scalar(
        text("""
        SELECT details->>'stamp' FROM product.anchor_history
        WHERE edition_id=:edition AND operation='notebook_seed' AND details->>'batch'=:batch
        ORDER BY id LIMIT 1
        """),
        params,
    )
    if prior:
        require(prior == stamp, "教学定义、正式任务、教学依据或原判定已变化")
    else:
        require(data.untouched and data.before == data.generation, "已有变更，禁止覆盖")
        require(args.action in {"seed", "inspect"}, "尚未初始化")
    require(
        not await db.scalar(
            text("""
            SELECT 1 FROM product.anchor_history h
            WHERE h.edition_id=:edition AND h.operation IN ('anchor_types','anchor_counter')
              AND NOT EXISTS (SELECT 1 FROM notebook_rebuild.old_anchor_history o WHERE o.id=h.id)
            LIMIT 1
            """),
            params,
        ),
        "本批出现了新的类型判断，停止处理",
    )
    return Batch(
        data.course_id,
        data.domain_id,
        model,
        nodes,
        frozen,
        stamp,
        bool(prior),
        data.generation,
        phase,
    )


def restore(
    batch: Batch, rows: list[Anchor], tasks: set[str], previous: dict[str, str]
) -> tuple[list[Anchor], dict[str, str]]:
    """按新独立题重建三行指纹，仅搬运旧类型裁决。重试保留本次新建的有效题卡。"""
    independent = {a.task: a for a in rows if a.role == "independent" and a.task in tasks}
    require(set(independent) == tasks, "任务不存在")
    changes: dict[str, str] = {}
    for key, ref in independent.items():
        require(
            ref.status == "accepted" and ref.card and ref.blind and ref.audit and confirmed(ref),
            f"须先按原流程确认新独立基准 {key}",
        )
        if previous.get(key) != ref.approval:
            changes[key] = ref.approval
    # 用正式服务计算新题面与原教学定义下的指纹。旧卡及其盲解、签名一律不带入。
    fresh = reconcile(batch.model, batch.nodes, list(independent.values()))
    result: list[Anchor] = []
    for current, blank in zip(rows, fresh, strict=True):
        key = (current.task, current.role)
        require(key == (blank.task, blank.role), "题卡顺序不一致")
        if current.task not in changes or current.role == "independent":
            result.append(current)
            continue
        old = batch.frozen[key]
        updated = blank.model_copy(update={"initial": old.initial, "counter": old.counter})
        if old.status == "excluded":
            updated = updated.model_copy(
                update={"status": "excluded", "reason": old.reason, "reviewer": old.reviewer}
            )
        result.append(updated)
    for task in tasks:
        check_decisions(batch, result, task)
        step = next_step(batch.model, batch.nodes, result, task)
        require(not step or step.purpose not in {"anchor_types", "anchor_counter"}, "将重判类型")
    return result, changes


def check_decisions(batch: Batch, rows: list[Anchor], task: str) -> None:
    """逐项对照原类型初判、反向核查和排除依据。"""
    for a in rows:
        if a.task != task or a.role == "independent":
            continue
        prior = batch.frozen[a.task, a.role]
        require(
            a.initial == prior.initial and a.counter == prior.counter,
            f"{task}/{a.role} 迁移裁决不一致",
        )
        if prior.status == "excluded":
            require(
                a.status == "excluded"
                and not a.card
                and not a.item_id
                and a.reason == prior.reason
                and a.reviewer == prior.reviewer,
                f"{task}/{a.role} 原排除项发生变化",
            )
        else:
            require(a.status != "excluded", f"{task}/{a.role} 不能排除已启用角色")


async def restored(db: AsyncConnection, args: argparse.Namespace) -> dict[str, str]:
    """按任务记住最后一次应用裁决时的独立题审核摘要。"""
    values = await db.scalars(
        text("""
        SELECT details->'independent' FROM product.anchor_history
        WHERE edition_id=:edition AND operation='notebook_restore' AND details->>'batch'=:batch
        ORDER BY id
        """),
        {"edition": args.edition, "batch": str(args.batch)},
    )
    return {k: v for group in values for k, v in group.items()}


async def original_refs(db: AsyncConnection, edition: UUID, tasks: set[str]) -> None:
    """变更之前逐任务比对全部旧引用，防止覆盖已经切换的组。"""
    changed = await db.scalar(
        text("""
        WITH old AS (
            SELECT DISTINCT ON (task_key,role) task_key,role,item_id,item_version,revision,proof
            FROM notebook_rebuild.old_references
            WHERE edition_id=:edition AND task_key=ANY(:tasks)
            ORDER BY task_key,role,revision DESC
        ), live AS (
            SELECT DISTINCT ON (task_key,role) task_key,role,item_id,item_version,revision,proof
            FROM domain.anchor_reference
            WHERE edition_id=:edition AND task_key=ANY(:tasks)
            ORDER BY task_key,role,revision DESC
        )
        SELECT 1 FROM old FULL JOIN live USING(task_key,role)
        WHERE (old.item_id,old.item_version,old.revision,old.proof)
        IS DISTINCT FROM (live.item_id,live.item_version,live.revision,live.proof) LIMIT 1
        """),
        {"edition": edition, "tasks": sorted(tasks)},
    )
    require(not changed, "正式引用已变化，拒绝覆盖")


async def save(
    db: AsyncConnection,
    args: argparse.Namespace,
    batch: Batch,
    rows: list[Anchor],
    changes: dict[str, str] | None = None,
) -> None:
    """维护结果与检查点同事务，保存后必须通过管理端使用的原回读逻辑。"""
    await db.execute(
        text("""
        UPDATE product.anchor_batch SET generation=generation+1,results=CAST(:data AS jsonb),
            state='idle',execution_id=NULL,task_key=NULL,role=NULL,seq=0,repair='',failure='',
            started=NULL,ended=NULL,target_revision=NULL WHERE edition_id=:edition
        """),
        {"edition": args.edition, "data": anchor_jobs.encode(rows)},
    )
    await anchor_jobs.record(
        db,
        args.edition,
        args.actor,
        "notebook_" + args.action,
        canonical_json(
            {
                "batch": str(args.batch),
                "stamp": batch.stamp,
                "task": args.task,
                "independent": changes or {},
            }
        ),
    )
    reread = await anchor_release.load_cards(db, args.edition, batch.model, batch.nodes)
    require(rows == reread, "正式回读改变了待处理题卡或裁决，已回滚")


async def execute(engine: AsyncEngine, args: argparse.Namespace) -> dict[str, object]:
    """优先核对原始数据，重复执行同一初始化不复位任何已完成的题。"""
    async with engine.begin() as db:
        batch = await load(db, args)
        result: dict[str, object] = {
            "edition": str(args.edition),
            "phase": batch.phase,
            "generation": batch.generation,
            "seeded": batch.seeded,
            "tasks": len(batch.model.tasks),
            "accepted": Counter(a.role for a in batch.frozen.values() if a.status == "accepted"),
            "stamp": batch.stamp,
        }
        if args.action == "seed" and not batch.seeded:
            await original_refs(db, args.edition, {task.key for task in batch.model.tasks})
            rows = reconcile(batch.model, batch.nodes, [])
            require(all(a.status == "waiting" and not a.card for a in rows), "建题前提不满足")
            step = next_step(batch.model, batch.nodes, rows)
            require(
                step and step.role == "independent" and step.purpose == "anchor_generate",
                "首轮不符合只出独立题的要求",
            )
            await save(db, args, batch, rows)
            result.update(seeded=True, generation=batch.generation + 1)
        if args.action == "restore":
            tasks = {args.task} if args.task else {task.key for task in batch.model.tasks}
            rows = await anchor_release.load_cards(db, args.edition, batch.model, batch.nodes)
            fixed, changes = restore(batch, rows, tasks, await restored(db, args))
            if changes:
                await original_refs(db, args.edition, set(changes))
                await save(db, args, batch, fixed, changes)
                result.update(generation=batch.generation + 1)
            result.update(restored=sorted(changes), statuses=Counter(a.status for a in fixed))
        return result


def validate_group(batch: Batch, rows: list[Anchor], task: str, approvals: dict[str, str]) -> None:
    """原流程核验整组，另要求同一新独立题签名和原角色集合。"""
    group = [a for a in rows if a.task == task]
    expected = {a.role for a in batch.frozen.values() if a.task == task and a.status == "accepted"}
    require(
        expected and {r.role for r in group if r.status == "accepted"} == expected,
        f"{task} 尚未逐题确认或角色发生变化",
    )
    ref = next(a for a in group if a.role == "independent")
    require(ref.approval and approvals.get(task) == ref.approval, f"{task} 独立题已变，请重新恢复")
    check_decisions(batch, rows, task)
    model = batch.model.model_copy(
        update={"tasks": [t for t in batch.model.tasks if t.key == task]}
    )
    anchor_release.verify(model, group)


async def check_runtime(
    db: AsyncConnection, args: argparse.Namespace, batch: Batch, a: Anchor
) -> None:
    """以零接触史探测正式供题，检查实际可发题卡和审核证明，不提交任何用题事件。"""
    from deermind.abstractions.task_supply import TaskSupplyRequested
    from deermind.spaces.domain.public import TaskRef
    from deermind.spaces.domain.runtime_anchors import approved_anchors

    task = TaskRef(kind="task", object_id=published_task_id(args.edition, a.task), version=1)
    trigger = uuid5(args.batch, f"readback:{args.edition}:{a.task}:{a.role}")
    source = Ref(owner="interaction", type="input", id=str(trigger))
    aspect = "independent" if a.role == "independent" else "transfer"
    request = TaskSupplyRequested(
        request_ref=source,
        supply_input_ref=source,
        domain_id=batch.domain,
        course_id=batch.course,
        purpose="assessment",
        activity_ref=None,
        task_ref=Ref(owner="domain", type="task", id=str(task.object_id), version=1),
        claim_aspects=[Ref(owner="evaluation", type="claim", id=str(trigger), path=aspect)],
        transfer_role=None if a.role == "independent" else a.role,
        allowed_method_refs=[],
        method_source_refs=[],
        assessment_constraints_ref=source,
        assessment_constraints=None,
        exposure_refs=[],
        exposed_instances=[],
        count=1,
        records=[],
    )
    chosen, refs = await approved_anchors(db, request, task, trigger, source, datetime.now(UTC), [])
    require(len(chosen) == 1 and a.role in refs, f"{a.task}/{a.role} 运行时无法供题")
    item, artifact = chosen[0]
    body = artifact.payload
    review, question = body["review"], body["question"]
    require(
        item.task_instance_ref.id == str(a.item_id)
        and item.task_instance_ref.version == a.item_version
        and item.verified_aspect == aspect
        and isinstance(review, dict)
        and review.get("approval") == a.approval
        and review.get("reference_revision") == a.ref_revision
        and isinstance(question, dict)
        and a.card
        and question.get("card") == visible(a.card),
        f"{a.task}/{a.role} 实际出示题版或证据不一致",
    )


async def read_group(
    db: AsyncConnection, args: argparse.Namespace, batch: Batch, rows: list[Anchor], task: str
) -> list[dict[str, object]]:
    """逐项列出管理端与正式供题对照，清单不含题干、解答和个人信息。"""
    current = {
        r.role: r
        for r in await db.execute(
            text("""
            SELECT DISTINCT ON (r.role) r.*, o.item_id IS NOT NULL AS reused, v.content
            FROM domain.anchor_reference r
            LEFT JOIN notebook_rebuild.old_items o ON o.item_id=r.item_id
            LEFT JOIN domain.object_version v
              ON v.object_id=r.item_id AND v.version=r.item_version AND NOT v.is_deleted
            WHERE r.edition_id=:edition AND r.task_key=:task
            ORDER BY r.role,r.revision DESC
            """),
            {"edition": args.edition, "task": task},
        )
    }
    group = [a for a in rows if a.task == task]
    require(
        set(current) == {a.role for a in group if a.status == "accepted"},
        f"{task} 当前引用角色不符",
    )
    report: list[dict[str, object]] = []
    for a in group:
        old = batch.frozen[a.task, a.role]
        evidence = None
        if a.status == "accepted":
            live = current[a.role]
            require(
                not live.reused
                and live.revision == old.ref_revision + 1 == a.ref_revision
                and live.task_id == published_task_id(args.edition, task)
                and live.task_version == 1
                and (live.item_id, live.item_version) == (a.item_id, a.item_version),
                f"{task}/{a.role} 命中旧题或引用修订不符，拒绝切换",
            )
            proof = Anchor.model_validate_json(canonical_json(live.proof))
            require(
                confirmed(proof) and proof.approval == a.approval, f"{task}/{a.role} 审核证据不一致"
            )
            await check_runtime(db, args, batch, a)
            evidence = signature([live.proof, live.content])
        report.append(
            {
                "task": task,
                "role": a.role,
                "status": a.status,
                "old_item": str(old.item_id) if old.item_id else None,
                "old_version": old.item_version,
                "old_revision": old.ref_revision,
                "old_fingerprint": old.fingerprint,
                "item": str(a.item_id) if a.item_id else None,
                "version": a.item_version,
                "revision": a.ref_revision,
                "fingerprint": a.fingerprint,
                "decision": signature(a.model_dump(mode="json", include={"initial", "counter"})),
                "excluded_reason": signature(a.reason) if a.status == "excluded" else None,
                "runtime": "passed" if a.status == "accepted" else "absent",
                "evidence": evidence,
                "row": signature(a.model_dump(mode="json")),
                "approval": a.approval,
            }
        )
    return report


async def process_task(
    engine: AsyncEngine, args: argparse.Namespace, task: str
) -> list[dict[str, object]]:
    """每个任务独立提交。旧题命中、证据缺失或回读不一致，整组回滚。"""
    async with engine.begin() as db:
        batch = await load(db, args)
        rows = await anchor_release.load_cards(db, args.edition, batch.model, batch.nodes)
        approvals = await restored(db, args)
        validate_group(batch, rows, task, approvals)
        ref = next(a for a in rows if a.task == task and a.role == "independent")
        # 已替换的组仅执行完整回读，不能因为命令重试再发布一次。
        if args.action == "replace" and not ref.item_id:
            from deermind.bootstrap.domain import configure_domain
            from deermind.bootstrap.settings import Settings

            await original_refs(db, args.edition, {task})
            require(
                not any(a.task == task and a.item_id for a in rows), f"{task} 待替换组存在残留引用"
            )
            settings = Settings.from_environment()
            bank = configure_domain(
                engine, settings.files_root, backend=settings.files_backend
            ).bank
            actor = Ref(owner="product", type="account", id=str(args.actor))
            request = uuid5(args.batch, f"replace:{args.edition}:{task}")
            await anchor_release.bind(
                db, bank, args.edition, batch.course, actor, request, rows, task
            )
            await anchor_jobs.record(
                db,
                args.edition,
                args.actor,
                "notebook_replace",
                canonical_json({"task": task, "batch": str(args.batch), "request": str(request)}),
            )
            reread = await anchor_release.load_cards(db, args.edition, batch.model, batch.nodes)
            require(reread == rows, f"{task} 管理端回读不一致，拒绝切换")
            validate_group(batch, reread, task, approvals)
        report = await read_group(db, args, batch, rows, task)
        if args.action == "verify":
            # gate.py 只接受同阶段、同代次的显式回读，不能把替换时的局部输出拼成凭证。
            for entry in report:
                entry.update(
                    batch=str(args.batch),
                    edition=str(args.edition),
                    manifest=args.manifest,
                    phase=batch.phase,
                    generation=batch.generation,
                    stamp=batch.stamp,
                )
            # approved_anchors 需要 FOR SHARE，核验事务结束时主动回滚。
            await db.rollback()
        return report


async def main() -> None:
    """默认只读。限定隔离库，批号、清单摘要和教材提炼版必须同时匹配。"""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "action",
        nargs="?",
        default="inspect",
        choices=["inspect", "seed", "restore", "replace", "verify"],
    )
    parser.add_argument("--edition", type=UUID, required=True)
    parser.add_argument("--batch", type=UUID, required=True)
    parser.add_argument("--manifest", required=True)
    parser.add_argument("--actor", type=UUID)
    parser.add_argument("--task")
    args = parser.parse_args()
    if args.action in WRITES and not args.actor:
        parser.error("写入须传入验收管理员 --actor")
    if args.action == "seed" and args.task:
        parser.error("初始化只能针对完整提炼版")
    settings = DatabaseSettings.from_environment()
    require(settings.name == DATABASE and settings.user == "deermind_app", "目标配置不符")
    engine = application_engine(settings.url())
    try:
        if args.action in {"replace", "verify"}:
            async with engine.begin() as db:
                batch = await load(db, args)
                tasks = [t.key for t in batch.model.tasks if not args.task or t.key == args.task]
            require(tasks, "未找到要核对的正式任务")
            for task in tasks:
                report = await process_task(engine, args, task)
                print(json.dumps(report, ensure_ascii=False), flush=True)
        else:
            print(json.dumps(await execute(engine, args), ensure_ascii=False))
    finally:
        await engine.dispose()


if __name__ == "__main__":
    asyncio.run(main())
