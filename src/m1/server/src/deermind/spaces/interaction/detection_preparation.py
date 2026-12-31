"""准备固定题单，然后把控制权交还给学生。"""

from collections import Counter
from collections.abc import Awaitable, Callable
from dataclasses import replace
from datetime import UTC, datetime
from uuid import UUID, uuid5

from deermind.abstractions.encoding import canonical_json
from deermind.abstractions.events import FactModel, Ref
from deermind.abstractions.executions import RunInput
from deermind.abstractions.hashing import digest
from deermind.abstractions.task_supply import REQUESTED, SuppliedTask
from deermind.abstractions.waits import WaitCall
from deermind.foundation.system.executions import store
from deermind.foundation.system.executions.contracts import Registry
from deermind.foundation.system.waits.service import Waits
from deermind.product.public.courses import CourseSnapshot
from deermind.spaces.domain.public import PresentedQuestion, TaskRef
from deermind.spaces.domain.question_matching.public import (
    VisibleQuestion,
    card_terms,
    similarity,
    visible_card,
)
from deermind.spaces.evaluation.public import ClaimRef
from deermind.spaces.interaction import detection_plans, history, task_facts
from deermind.spaces.interaction.blueprints import entry_node
from deermind.spaces.interaction.conversation import Conversation, draft, ref
from deermind.spaces.interaction.mistake_matching import mistake_sets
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


def visible_question_key(task: PresentedQuestion) -> VisibleQuestion:
    """仅比较实际出示的题干、小问、作答方式与有序配图，忽略题库编号。"""
    if task.card:
        return visible_card(task.card)
    return VisibleQuestion(digest(task.statement.model_dump(mode="json")))


def choose_candidate(
    candidates: list[tuple[PresentedQuestion, SuppliedTask, UUID]],
    requirement: detection_plans.PlanRequirement,
    selected: set[str],
    visible: set[VisibleQuestion],
    counts: Counter[str],
) -> tuple[PresentedQuestion, SuppliedTask] | None:
    """只在本组合已通过资格核验的候选内择优，同分保留原顺序。"""
    eligible: list[tuple[PresentedQuestion, SuppliedTask]] = []
    for instance, supplied, _event in candidates:
        if instance.task_ref != requirement.task_ref or supplied.task_instance_ref.id in selected:
            continue
        if requirement.claim_aspects and (
            supplied.can_assess is not True
            or supplied.claim_aspects != requirement.claim_aspects
            or [supplied.verified_aspect] != requirement.aspects
            or (
                supplied.verified_aspect == "transfer"
                and supplied.transfer_role not in {"A", "B", "C"}
            )
        ):
            continue
        if requirement.course_id and not instance.card:
            continue
        key = visible_question_key(instance)
        if any(key.conflicts(previous) for previous in visible):
            continue
        eligible.append((instance, supplied))

    def priority(pair: tuple[PresentedQuestion, SuppliedTask]) -> tuple[bool, int]:
        card = pair[0].card
        kind = card.question_type if card else "solution"
        return (bool(requirement.question_type and kind != requirement.question_type), counts[kind])

    return min(eligible, key=priority, default=None)


type Alternative = tuple[PresentedQuestion, SuppliedTask, UUID]


def prefer_related(
    items: list[detection_plans.PlanItem],
    originals: list[PresentedQuestion],
    batches: list[list[Alternative]],
    groups: list[set[str]],
) -> list[detection_plans.PlanItem]:
    """只替换原位置，按当前整卷复查占用、题型、迁移类型和双向泄题。"""
    if not groups:
        return items
    chosen = list(items)
    visible = [visible_question_key(q) for q in originals]

    def score(question: PresentedQuestion) -> float:
        return similarity(card_terms(question.card), groups) if question.card else 0.0

    for index, (item, original, batch) in enumerate(zip(items, originals, batches, strict=True)):
        if len(batch) < 2 or not original.card:
            continue
        current = score(original)
        options = [
            option
            for option in batch
            if option[0].card
            and option[0].card.question_type == original.card.question_type
            and option[1].transfer_role == item.supplied.transfer_role
            and score(option[0]) > current
        ]
        options.sort(key=lambda option: score(option[0]), reverse=True)
        if not options:
            continue
        replacement = choose_candidate(
            options,
            item.requirement,
            {i.supplied.task_instance_ref.id for n, i in enumerate(chosen) if n != index},
            {q for n, q in enumerate(visible) if n != index},
            Counter(),
        )
        if replacement:
            question, supplied = replacement
            chosen[index] = item.model_copy(update={"title": question.title, "supplied": supplied})
            visible[index] = visible_question_key(question)
    return chosen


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
            [AsyncConnection, UUID, UUID],
            Awaitable[list[tuple[PresentedQuestion, SuppliedTask, UUID]]],
        ],
    ) -> None:
        self.preflight: (
            Callable[
                [UUID, UUID, UUID, list[UUID]],
                Awaitable[tuple[set[tuple[UUID, int, str]], set[tuple[str, int, str]]]],
            ]
            | None
        ) = None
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
        targets = {
            ref.id: ref.path for ref in basis if ref.type in ("retest_goal_item", "test_goal_item")
        }
        if targets:
            chosen = [
                item
                for item in required.items
                if item.key.partition(":")[0] in targets
                and targets[item.key.partition(":")[0]] in (None, item.key.partition(":")[2])
            ]
            if {item.key.partition(":")[0] for item in chosen} != set(targets):
                return detection_plans.PlanRequirements([], ["所选能力暂时没有完整的检测依据。"])
            return detection_plans.scoped_requirements(
                course,
                detection_plans.PlanRequirements(chosen, []),
                detection_plans.DetectionScope(whole=True),
            )
        return required

    async def restore(self, run: RunInput) -> PlanWork | None:
        """从原执行已登记的供题等待恢复，只接续由本输入开启的当前检测。"""
        async with self.conversation.engine.connect() as db:
            rows = (
                await db.execute(
                    text("""
                SELECT p.scope_id, a.activity_id, h.revision, w.step_key, w.wait_id,
                       f.fixed_keys, f.selection,
                       w.owner_ref->>'id' AS trigger
                FROM runtime.waits w
                JOIN interaction.space_runtime p ON p.active_input_id=:input
                JOIN interaction.activities a ON a.activity_id=p.current_leaf_ref
                    AND a.scope_id=p.scope_id
                JOIN interaction.activity_heads h USING(activity_id)
                JOIN interaction.detection_preparations f ON f.input_id=p.active_input_id
                WHERE w.execution_id=:work AND starts_with(w.step_key,'detection_supply:')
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
        if first.selection:
            required = detection_plans.scoped_requirements(
                course, required, detection_plans.DetectionScope.model_validate(first.selection)
            )
        waits = {row.step_key.removeprefix("detection_supply:"): row for row in rows}
        by_key = {item.key: item for item in required.items}
        if (
            len(set(first.fixed_keys)) != len(first.fixed_keys)
            or not set(first.fixed_keys) <= by_key.keys()
        ):
            raise ValueError("Changed detection groups")
        required.items[:] = [by_key[k] for k in first.fixed_keys]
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

    async def prepare(
        self, run: RunInput, selection: detection_plans.DetectionScope | None = None
    ) -> PlanWork:
        """在来源活动内准备题单，只有学生确认并能打开首题时才进入检测。"""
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
        if not parent or parent.identity.type == "detection":
            return failed
        if parent and not (parent.identity.type == "free_chat" and parent.identity.guide_ref):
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
        if selection is not None:
            required = detection_plans.scoped_requirements(course, required, selection)
        if required.items and self.preflight and course.course_id:
            active, met = await self.preflight(
                work.scope_id,
                adoption,
                course.course_id,
                [r.task_ref.object_id for r in required.items],
            )
            async with service.engine.connect() as db:
                request = await db.scalar(
                    text("SELECT request_id FROM interaction.inputs WHERE input_id=:id"),
                    {"id": UUID(work.input_ref.id)},
                )
            required = detection_plans.allocate(
                required,
                request,
                selection.question_limit if selection else None,
                selection.transfer_role if selection else None,
                active,
                met,
            )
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
            activity = ref("activity", parent.identity.activity_id, parent.position.revision)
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
            from deermind.spaces.interaction.uploads import exposures

            exposed.extend(await exposures(db, work.scope_id))
            now = datetime.now(UTC)
            await db.execute(
                text("""
                INSERT INTO interaction.detection_preparations(input_id,selection,fixed_keys)
                VALUES(:input, CAST(:selection AS jsonb),CAST(:keys AS jsonb))
            """),
                {
                    "input": UUID(work.input_ref.id),
                    "selection": selection.model_dump_json() if selection else "{}",
                    "keys": canonical_json([item.key for item in required.items]),
                },
            )
            groups: list[detection_plans.PlanWait] = []
            for requirement in required.items:
                identity, payload = detection_plans.supply_request(
                    work, activity, domain, requirement, known, exposed
                )
                if requirement.aspects == ["transfer"]:
                    payload = payload.model_copy(
                        update={
                            "transfer_role": selection.transfer_role if selection else None,
                            "last_transfer_role": await task_facts.last_transfer(
                                db, work.scope_id, requirement.task_ref
                            ),
                        }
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
            originals: list[PresentedQuestion] = []
            batches: list[list[Alternative]] = []
            gaps = list(prepared.gaps)
            selected: set[str] = set()
            visible: set[VisibleQuestion] = set()
            counts: Counter[str] = Counter()
            preference_missed = False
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
                candidates = (
                    await self.supplied(db, work.scope_id, entry.trigger)
                    if entry.trigger in available
                    else []
                )
                chosen = choose_candidate(candidates, entry.requirement, selected, visible, counts)
                if chosen is None:
                    reason = (
                        "候选题重复或不符合本任务要求。"
                        if candidates
                        else "暂未找到符合要求的新题。"
                    )
                    gaps.append(entry.requirement.gap(reason, show_task=show_task))
                    continue
                instance, supplied = chosen
                kind = instance.card.question_type if instance.card else "solution"
                if entry.requirement.question_type and entry.requirement.question_type != kind:
                    preference_missed = True
                counts[kind] += 1
                visible.add(visible_question_key(instance))
                selected.add(supplied.task_instance_ref.id)
                originals.append(instance)
                batches.append(candidates)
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
                course_id = items[0].requirement.course_id
                if course_id and any(len(batch) > 1 for batch in batches):
                    groups = await mistake_sets(
                        db, work.scope_id, course_id, service.bank.notebook_items
                    )
                    items = prefer_related(items, originals, batches, groups)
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
                    topics=list(
                        dict.fromkeys(
                            item.requirement.task_title
                            for item in items
                            if item.requirement.task_title
                        )
                    ),
                    gaps=gaps,
                )
            # 有题单部件时提示确认开始，否则告知暂无可用题目。
            wording = "题单已准备好，确认后开始。" if part else "暂时没有可用的检测题。"
            if preference_missed:
                wording += "有些内容没有符合检测要求的指定题型，已用其他题型。"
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
