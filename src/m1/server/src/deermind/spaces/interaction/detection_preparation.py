"""准备固定题单，然后把控制权交还给学生。"""

from collections.abc import Awaitable, Callable
from dataclasses import replace
from datetime import UTC, datetime
from uuid import UUID, uuid5

from deermind.abstractions.events import FactModel, Ref
from deermind.abstractions.executions import RunInput
from deermind.abstractions.hashing import digest
from deermind.abstractions.task_supply import REQUESTED, SuppliedTask
from deermind.abstractions.waits import WaitCall
from deermind.foundation.system.executions import store
from deermind.foundation.system.executions.contracts import Registry
from deermind.foundation.system.waits.service import Waits
from deermind.product.public.courses import CourseSnapshot
from deermind.spaces.domain.public import TaskInstance, TaskRef
from deermind.spaces.evaluation.public import ClaimRef
from deermind.spaces.interaction import detection_plans, history
from deermind.spaces.interaction.blueprints import entry_node
from deermind.spaces.interaction.conversation import Conversation, draft, ref
from deermind.spaces.interaction.public import DetectionPlanPart
from deermind.spaces.interaction.student_context import ActivityConfig
from deermind.spaces.interaction.turn_result import Reply, complete_turn
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncConnection


# 把单次准备执行与其供题要求及等待身份关联，完成时由这些引用复原结果。
class PlanWork(FactModel):
    activity_ref: Ref | None
    adoption: UUID
    groups: list[detection_plans.PlanWait]
    gaps: list[str]


def visible_question_key(task: TaskInstance) -> str:
    """仅比较实际出示的题干、小问、作答方式与有序配图，忽略题库编号。"""
    if task.card:
        return digest(
            task.card.model_dump(mode="json", exclude={"questions": {"__all__": {"key"}}})
        )
    return digest(task.statement.model_dump(mode="json"))


class DetectionPreparation:
    """按目标要求发起供题并组装待确认题单，开轮须另经确认。"""

    def __init__(
        self,
        conversation: Conversation,
        registry: Registry,
        activity_config: ActivityConfig,
        waits: Waits,
        domain_for: Callable[[AsyncConnection, UUID], Awaitable[UUID]],
        read_task: Callable[[ClaimRef], Awaitable[TaskRef]],
        supplied: Callable[
            [AsyncConnection, UUID, UUID], Awaitable[tuple[TaskInstance, SuppliedTask, UUID] | None]
        ],
    ) -> None:
        self.conversation, self.registry, self.activity_config = (
            conversation,
            registry,
            activity_config,
        )
        self.waits, self.domain_for = waits, domain_for
        self.read_task, self.supplied = read_task, supplied

    async def _requirements(
        self, course: CourseSnapshot, basis: list[Ref]
    ) -> detection_plans.PlanRequirements:
        tasks = {goal.claim_ref: await self.read_task(goal.claim_ref) for goal in course.items}
        required = detection_plans.requirements(course, tasks)
        target = next((ref for ref in basis if ref.type == "retest_goal_item"), None)
        if target:
            return detection_plans.PlanRequirements(
                [item for item in required.items if item.key == f"{target.id}:{target.path}"], []
            )
        return required

    async def restore(self, run: RunInput) -> PlanWork | None:
        """从原执行已登记的供题等待恢复，只接续由本输入开启的当前检测。"""
        async with self.conversation.engine.connect() as db:
            rows = (
                await db.execute(
                    text("""
                SELECT p.scope_id, a.activity_id, h.revision, w.step_key, w.wait_id,
                       w.owner_ref->>'id' AS trigger
                FROM runtime.waits w
                JOIN interaction.space_runtime p ON p.active_input_id=:input
                JOIN interaction.activities a ON a.activity_id=p.current_leaf_ref
                    AND a.scope_id=p.scope_id AND a.type='detection'
                JOIN interaction.activity_heads h USING(activity_id)
                JOIN interaction.activity_revisions r USING(activity_id,revision)
                WHERE w.execution_id=:work AND starts_with(w.step_key,'detection_supply:')
                    AND r.source_input_ref=p.active_input_id
            """),
                    {"work": run.execution_id, "input": UUID(run.input_ref.id)},
                )
            ).all()
            if not rows:
                return None
            work = await store.active(db, self.registry, run, "step")
            grant = await store.authorization(db, work.execution_id)
        first = rows[0]
        if first.scope_id != work.scope_id:
            raise ValueError("Detection recovery belongs to a different learning space")
        adoption = UUID(grant.basis_refs[0].id)
        _, course = await self.activity_config(work.scope_id, adoption, "detection", None)
        required = await self._requirements(course, grant.basis_refs)
        waits = {row.step_key.removeprefix("detection_supply:"): row for row in rows}
        if set(waits) != {item.key for item in required.items}:
            raise ValueError("Saved detection groups differ from the adopted requirements")
        groups: list[detection_plans.PlanWait] = []
        for item in required.items:
            saved = waits[item.key]
            trigger = UUID(saved.trigger)
            if trigger != uuid5(work.execution_id, "detection-supply:" + item.key):
                raise ValueError("Saved detection supply belongs to a different request")
            groups.append(
                detection_plans.PlanWait(
                    requirement=item,
                    trigger=trigger,
                    waiting=WaitCall(run=run, wait_id=saved.wait_id),
                )
            )
        return PlanWork(
            activity_ref=ref("activity", first.activity_id, first.revision),
            adoption=adoption,
            groups=groups,
            gaps=required.gaps,
        )

    async def prepare(self, run: RunInput) -> PlanWork:
        """核对父活动蓝图及目标方法要求后准备检测活动并登记所需供题。"""
        service = self.conversation
        async with service.engine.connect() as db:
            work = await store.load(db, run.execution_id)
            auth = await store.authorization(db, run.execution_id)
            current = await history.current(db, work.scope_id)
            leaf = current.current_activity
            adoption = UUID(auth.basis_refs[0].id)
            parent = (
                await history.activity_at(db, work.scope_id, leaf.activity_ref.activity_id)
                if leaf
                else None
            )
        failed = PlanWork(
            activity_ref=None, adoption=adoption, groups=[], gaps=["当前活动无法准备检测。"]
        )
        if (
            parent
            and parent.identity.type != "detection"
            and not (parent.identity.type == "free_chat" and parent.identity.guide_ref)
        ):
            config, _course = await self.activity_config(
                work.scope_id,
                adoption,
                parent.identity.type,
                parent.identity.settings_id,
            )
            # 父活动蓝图当前节点不允许发起准备检测，直接失败返回。
            if not config or not any(
                node.node_id == parent.position.node_id
                and "prepare_detection" in node.allowed_actions
                for node in config.definition.blueprint.nodes
            ):
                return failed
        config, course = await self.activity_config(work.scope_id, adoption, "detection", None)
        if config is None or config.gaps:
            return failed
        first = entry_node(config.definition.blueprint)
        if first is None:
            # 检测蓝图缺少入口节点，无法开活动。
            return failed
        required = await self._requirements(course, auth.basis_refs)
        # 拆分后无任何可用要求，带缺口返回失败。
        if not required.items:
            return failed.model_copy(update={"gaps": required.gaps})
        async with service.engine.begin() as db:
            work = await store.active(db, self.registry, run, "step")
            source = (
                await db.execute(
                    text(
                        "SELECT request_id,source_event_id FROM interaction.inputs "
                        "WHERE input_id=:id"
                    ),
                    {"id": UUID(work.input_ref.id)},
                )
            ).one()
            principal = UUID(auth.initiator_ref.id)
            if parent and parent.identity.type == "detection":
                # 复用既有检测活动时，必须由同一输入触发，否则放弃。
                if parent.position.source_input_ref != UUID(work.input_ref.id):
                    return failed
                target = parent.identity.activity_id
                revision = parent.position.revision
            else:
                created = await service.begin(
                    db,
                    work.scope_id,
                    principal,
                    Ref(owner="product", type="space_adoption", id=str(adoption)),
                    config.config_ref,
                    config.definition,
                    "detection",
                    "准备检测",
                    source.source_event_id,
                    parent_id=parent.identity.activity_id if parent else None,
                    input_id=UUID(work.input_ref.id),
                    initial_node=first.node_id,
                    request_ref=UUID(work.acceptance_key),
                )
                target, revision = created.activity_id, created.revision
            activity = ref("activity", target, revision)
            domain = await self.domain_for(db, work.scope_id)
            rows = (
                await db.execute(
                    text(
                        "SELECT instance_ref,source_event_id FROM interaction.task_uses "
                        "WHERE scope_id=:scope AND instance_ref IS NOT NULL ORDER BY prepared_at"
                    ),
                    {"scope": work.scope_id},
                )
            ).all()
            known = [ref("task_use_event", row.source_event_id) for row in rows]
            exposed = list(dict.fromkeys(Ref.model_validate(row.instance_ref) for row in rows))
            now = datetime.now(UTC)
            groups: list[detection_plans.PlanWait] = []
            for requirement in required.items:
                identity, payload = detection_plans.supply_request(
                    work, activity, domain, requirement, known, exposed
                )
                # 供题请求事件尚未落库时才追加，避免重复登记。
                if not await db.scalar(
                    text("SELECT 1 FROM runtime.events WHERE event_id=:id"), {"id": identity}
                ):
                    event = draft(
                        work.scope_id, REQUESTED, payload.request_ref, payload, source.request_id
                    )
                    await service.append(
                        db,
                        work.scope_id,
                        principal,
                        UUID(work.acceptance_key),
                        [replace(event, event_id=identity)],
                    )
                groups.append(
                    await detection_plans.register_requirement(
                        db,
                        self.waits,
                        run,
                        work.scope_id,
                        identity,
                        payload,
                        requirement,
                        now,
                    )
                )
            return PlanWork(
                activity_ref=activity, adoption=adoption, groups=groups, gaps=required.gaps
            )

    async def finish(self, run: RunInput, prepared: PlanWork, available: set[UUID]) -> None:
        """核对等待返回的固定题目，保存可供学生确认的题单及仍缺的要求。"""
        service = self.conversation
        async with service.engine.begin() as db:
            current = await store.lock_owned(db, self.registry, run.execution_id)
            if current.state == "completed":
                # 执行已完成，避免重复收尾。
                return
            work = await store.active(db, self.registry, run, "finish")
            source = await db.scalar(
                text("SELECT request_id FROM interaction.inputs WHERE input_id=:id"),
                {"id": UUID(work.input_ref.id)},
            )
            assert isinstance(source, str)
            principal = UUID((await store.authorization(db, run.execution_id)).initiator_ref.id)
            items: list[detection_plans.PlanItem] = []
            gaps = list(prepared.gaps)
            selected: set[str] = set()
            visible: set[str] = set()
            show_task = (
                len(
                    {
                        (entry.requirement.task_ref.object_id, entry.requirement.task_ref.version)
                        for entry in prepared.groups
                    }
                )
                > 1
            )
            for entry in prepared.groups:
                # 仅等待已就绪的触发才读取供题结果。
                result = (
                    await self.supplied(db, work.scope_id, entry.trigger)
                    if entry.trigger in available
                    else None
                )
                if result is None or result[1].task_instance_ref.id in selected:
                    reason = (
                        "暂未找到符合要求的新题。" if result is None else "可用题目已用于本题单。"
                    )
                    gaps.append(entry.requirement.gap(reason, show_task=show_task))
                    continue
                instance, supplied, _event = result
                if instance.task_ref != entry.requirement.task_ref or (
                    entry.requirement.claim_aspects
                    and (
                        supplied.can_assess is not True
                        or supplied.claim_aspects != entry.requirement.claim_aspects
                        or [supplied.verified_aspect] != entry.requirement.aspects
                    )
                ):
                    # 供题任务与原要求任务不符，记入缺口并跳过。
                    gaps.append(
                        entry.requirement.gap("候选题不符合本任务要求。", show_task=show_task)
                    )
                    continue
                key = visible_question_key(instance)
                if key in visible:
                    gaps.append(
                        entry.requirement.gap("相同题面已用于本题单。", show_task=show_task)
                    )
                    continue
                visible.add(key)
                selected.add(supplied.task_instance_ref.id)
                items.append(
                    detection_plans.PlanItem(
                        item_id=str(entry.trigger),
                        title=instance.title,
                        requirement=entry.requirement,
                        supplied=supplied,
                    )
                )
            part = None
            # 存在活动且至少整理出一条题项时，落题单准备事件并生成题单部件。
            if prepared.activity_ref and items:
                owner, payload = detection_plans.prepared_plan(
                    work, prepared.activity_ref, prepared.adoption, items, gaps
                )
                await service.append(
                    db,
                    work.scope_id,
                    principal,
                    UUID(work.acceptance_key),
                    [
                        draft(work.scope_id, detection_plans.PREPARED, owner, payload, source),
                    ],
                )
                part = DetectionPlanPart(
                    part_id="detection_plan",
                    type="detection_plan",
                    plan_ref=owner,
                    question_count=len(items),
                    gaps=gaps,
                )
            # 有题单部件时提示确认开始，否则告知暂无可用题目。
            wording = "题单已准备好，确认后开始。" if part else "暂时没有可用的检测题。"
            if not part and gaps:
                wording += "\n" + "\n".join(dict.fromkeys(gaps))
            await complete_turn(
                service,
                db,
                self.registry,
                run,
                work,
                "completed" if part else "blocked",
                Reply(wording, part),
            )
