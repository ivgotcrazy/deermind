"""只由 Domain 按固定要求供题，库存判断与批次结果共用一次事务。"""

from collections.abc import Awaitable, Callable
from datetime import UTC, datetime
from typing import Literal
from uuid import UUID, uuid4, uuid5

from pydantic import JsonValue
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncConnection

from deermind.abstractions.delivery import Acceptance, EventNotice
from deermind.abstractions.encoding import canonical_json
from deermind.abstractions.event_reading import EventPartRef
from deermind.abstractions.events import (
    EventDraft,
    FactModel,
    FactRecord,
    InlineContent,
    ProducerAccess,
    Ref,
)
from deermind.abstractions.task_supply import (
    COMPLETED,
    REQUESTED,
    DomainTaskSupplyCompleted,
    SuppliedTask,
    TaskSupplyRequested,
    UnfilledSupply,
)
from deermind.abstractions.waits import Match
from deermind.foundation.system.events.query import EventReader
from deermind.foundation.system.events.store import EventStore, lock_scope_sequence
from deermind.product.public.item_bank_sources import CourseBankSources
from deermind.spaces.domain import analysis_facts, supply_facts
from deermind.spaces.domain.bank_queries import require_course_member, select_bank_units
from deermind.spaces.domain.course_supply import read_snapshot, seen_questions
from deermind.spaces.domain.instances import chapter_methods, require_definition
from deermind.spaces.domain.public import (
    InstanceRef,
    InstanceView,
    SolutionDefinition,
    SolutionRef,
    TaskDefinition,
    TaskInstance,
    TaskRef,
)
from deermind.spaces.domain.supply_generation import Basis, GenerateSupply
from deermind.spaces.domain.supply_selection import select_instances

SCOPE = "learning_space"


def _ref(kind: str, value: UUID, version: int | None = None) -> Ref:
    return Ref(owner="domain", type=kind, id=str(value), version=version)


def _record(kind: str, identity: UUID, body: FactModel) -> FactRecord:
    return FactRecord(
        record_id=str(identity),
        record_type=kind,
        schema_version=1,
        content=InlineContent(storage="inline", value=body.model_dump(mode="json")),
    )


def _artifact(
    requested: TaskSupplyRequested,
    identity: UUID,
    kind: Literal["input", "use_check"],
    payload: dict[str, JsonValue],
    now: datetime,
) -> analysis_facts.AnalysisArtifact:
    return analysis_facts.AnalysisArtifact(
        artifact_id=identity,
        domain_id=requested.domain_id,
        kind=kind,
        input_ref=requested.supply_input_ref,
        definition_refs=[requested.task_ref, *requested.allowed_method_refs],
        payload=payload,
        rule_ref=Ref(owner="domain", type="rule", id="existing_task_supply", version=1),
        model_call_ref=None,
        command_ref=requested.request_ref,
        created_at=now,
    )


async def _method_stock(
    db: AsyncConnection,
    requested: TaskSupplyRequested,
    task: TaskRef,
    trigger: UUID,
    when: datetime,
) -> tuple[list[SuppliedTask], list[FactRecord], UnfilledSupply | None, list[str]]:
    """按原空间保存的方法约束选择库存。"""
    instances = await db.execute(
        text(
            "SELECT i.object_id,v.version,v.content FROM domain.object_identity i "
            "JOIN domain.object_version v "
            "ON (v.object_id,v.version)=(i.object_id,i.head_version) "
            "WHERE i.domain_id=:domain AND i.kind='task_instance' AND NOT v.is_deleted "
            "AND v.content #>> '{task_ref,object_id}' = :task "
            "AND v.content #>> '{task_ref,version}' = :version ORDER BY i.object_id"
        ),
        {
            "domain": requested.domain_id,
            "task": str(task.object_id),
            "version": str(task.version),
        },
    )
    available = [
        InstanceView(
            instance_ref=InstanceRef(object_id=row.object_id, version=row.version),
            content=TaskInstance.model_validate_json(canonical_json(row.content)),
            is_deleted=False,
        )
        for row in instances
    ]
    chosen, unfilled = select_instances(requested, available)
    records: list[FactRecord] = []
    supplied: list[SuppliedTask] = []
    for candidate in chosen:
        # 每道入选库存题落一条使用检查产物与供题条目。
        instance = candidate.instance.instance_ref
        identity = instance.reference()
        check_id = uuid5(trigger, f"{identity.id}:{identity.version}")
        check = _ref("use_check", check_id)
        method_refs = list(
            dict.fromkeys(
                _ref("solution", method.solution_ref.object_id, method.solution_ref.version)
                for method in candidate.references
            )
        )
        check_body: dict[str, JsonValue] = {
            "instance_ref": identity.model_dump(mode="json"),
            "purpose": requested.purpose,
            "matched_method_refs": [method.model_dump(mode="json") for method in method_refs],
            "passed": True,
        }
        evidence = _artifact(requested, check_id, "use_check", check_body, when)
        records.append(_record(analysis_facts.ARTIFACT, check_id, evidence))
        supplied.append(
            SuppliedTask(
                task_instance_ref=identity,
                content_ref=identity.model_copy(update={"path": "/statement"}),
                reference_solution_refs=[
                    _ref("reference_solution", method.reference_id, instance.version)
                    for method in candidate.references
                ],
                matched_method_refs=method_refs,
                use_check_ref=check,
                source="existing",
            )
        )
    seen = [canonical_json(item.content.statement.model_dump(mode="json")) for item in available]
    return supplied, records, unfilled, seen


class TaskSupply:
    """在固定任务与方法范围内选择可用题目，为缺额登记后续生成所需的依据。"""

    def __init__(
        self,
        events: EventStore,
        reader: EventReader,
        generation: GenerateSupply | None = None,
        sources: CourseBankSources[AsyncConnection] | None = None,
        read_claim_rule: Callable[[AsyncConnection, Ref, TaskRef], Awaitable[dict[str, JsonValue]]]
        | None = None,
    ) -> None:
        self.events = events
        self.reader = reader
        self.generation = generation
        self.sources = sources
        self.read_claim_rule = read_claim_rule

    @staticmethod
    async def read_batch(
        db: AsyncConnection, scope: UUID, trigger: UUID
    ) -> supply_facts.SupplyBatch | None:
        """按原学习空间与触发身份补读保存结果。"""
        body = await db.scalar(
            text(
                "SELECT to_jsonb(b)-'source_event_id' FROM domain.supply_batch b "
                "WHERE scope_id=:scope AND trigger_event_id=:trigger"
            ),
            {"scope": scope, "trigger": trigger},
        )
        return supply_facts.SupplyBatch.model_validate_json(canonical_json(body)) if body else None

    @staticmethod
    async def find_batch_result(db: AsyncConnection, scope: UUID, trigger: UUID) -> Match | None:
        """只有指定触发已产生正式批次才返回等待匹配。"""
        batch = await TaskSupply.read_batch(db, scope, trigger)
        if batch is None:
            # 未查到该触发的供题批次。
            return None
        return Match(
            event_id=batch.completed_event_id, result_ref=_ref("supply_batch", batch.batch_id)
        )

    @staticmethod
    async def read_supplied_question(
        db: AsyncConnection, scope: UUID, trigger: UUID
    ) -> tuple[TaskInstance, SuppliedTask, UUID] | None:
        """沿本次供题批次读取已选的固定题目版本。"""
        batch = await TaskSupply.read_batch(db, scope, trigger)
        if batch is None or not batch.items:
            # 无批次或批次未交付题目。
            return None
        item = batch.items[0]
        body = await TaskSupply.read_fixed_question(db, item.task_instance_ref)
        return (body, item, batch.completed_event_id) if body else None

    @staticmethod
    async def read_fixed_question(db: AsyncConnection, fixed: Ref) -> TaskInstance | None:
        """核对题目实例引用的所有者、种类及版本后回读。"""
        if (
            fixed.owner == "domain"
            and fixed.version
            and fixed.type in {"bank_item", "generated_item"}
        ):
            return await read_snapshot(db, fixed)
        if fixed.owner != "domain" or fixed.type != "task_instance" or fixed.version is None:
            # 引用不合法或未锁定版本。
            return None
        body = await db.scalar(
            text(
                "SELECT v.content FROM domain.object_identity i "
                "JOIN domain.object_version v USING(object_id) "
                "JOIN domain.object_version h "
                "ON (h.object_id,h.version)=(i.object_id,i.head_version) "
                "WHERE i.object_id=:id AND i.kind='task_instance' AND v.version=:version "
                "AND NOT v.is_deleted AND NOT h.is_deleted"
            ),
            {"id": UUID(fixed.id), "version": fixed.version},
        )
        return TaskInstance.model_validate_json(canonical_json(body)) if body else None

    async def receive(self, db: AsyncConnection, notice: EventNotice) -> Acceptance:
        """按已登记通知读取原需求。在重投时返回同一个供题批次。"""
        if (
            notice.scope_kind != SCOPE
            or notice.event_type != REQUESTED
            or notice.producer != "interaction"
        ):
            # 非学习空间的供题请求通知，忽略。
            return Acceptance(disposition="ignored", arrangement_refs=[])
        trigger, scope = notice.event_id, notice.scope_id
        batch_id = uuid5(trigger, "task-supply-batch")
        batch = _ref("supply_batch", batch_id)
        answer = Acceptance(disposition="accepted", arrangement_refs=[batch])
        if await self._exists(db, trigger, scope):
            # 同触发批次已落库，幂等重放。
            return answer
        data = await self.reader.read_facts(
            SCOPE,
            scope,
            trigger,
            refs=[EventPartRef(event_id=trigger, record_id=None, path="")],
            expected_event_type=REQUESTED,
        )
        items = data["items"]
        assert (
            isinstance(items, list)
            and isinstance(items[0], dict)
            and isinstance(items[0]["content"], dict)
        )
        requested = TaskSupplyRequested.model_validate_json(
            canonical_json({"records": [], **items[0]["content"]})
        )
        assert requested.task_ref.version is not None
        task = TaskRef(
            kind="task", object_id=UUID(requested.task_ref.id), version=requested.task_ref.version
        )
        methods = [
            SolutionRef(kind="solution", object_id=UUID(method.id), version=method.version)
            for method in requested.allowed_method_refs
            if method.version is not None  # 未锁定版本的方法不纳入核对
        ]
        await chapter_methods(db, requested.domain_id, task, methods)
        if await self._exists(db, trigger, scope):
            # 核对期间并发已落库，再次幂等返回。
            return answer
        input_id = uuid5(trigger, "task-supply-input")
        if await db.scalar(
            text(
                "SELECT 1 FROM domain.artifact WHERE artifact_id=:id AND domain_id=:domain "
                "AND payload ? 'generation'"
            ),
            {"id": input_id, "domain": requested.domain_id},
        ):
            # 已有生成依据，重投时回到原生成执行。
            return Acceptance(
                disposition="accepted",
                arrangement_refs=[
                    Ref(
                        owner="runtime",
                        type="execution",
                        id=str(uuid5(trigger, "generate-task-supply")),
                    )
                ],
            )
        when, event_id = datetime.now(UTC), uuid4()
        if requested.course_id:
            if self.sources is None:
                raise RuntimeError("课程供题未接入课程版本查询。")
            await require_course_member(db, self.sources, requested.course_id, task)
            supplied, records = [], []
            seen = await seen_questions(db, requested.exposed_instances or [])
            unfilled = UnfilledSupply(
                count=requested.count,
                condition=requested.assessment_constraints,
                reason="exposure_unknown"
                if requested.exposed_instances is None
                else "requires_semantic_check",
                retryable=requested.exposed_instances is not None,
            )
        else:
            supplied, records, unfilled, seen = await _method_stock(
                db, requested, task, trigger, when
            )
        saved_input = requested.model_dump(mode="json", exclude={"records"})
        basis = None
        generation = self.generation
        if (
            generation
            and generation.config
            and unfilled
            and requested.exposed_instances is not None
        ):
            # 库存不足且可生成：构造生成依据供后续执行补齐。
            domain = requested.domain_id
            definition = TaskDefinition.model_validate(await require_definition(db, domain, task))
            solutions = [
                SolutionDefinition.model_validate(await require_definition(db, domain, method))
                for method in methods
            ]
            bank_units = []
            if requested.course_id and not any(
                a.path == "understanding" for a in requested.claim_aspects
            ):
                bank_units = await select_bank_units(
                    db,
                    requested.course_id,
                    can_assess=bool(requested.claim_aspects) or requested.purpose == "assessment",
                    excluded_ids={UUID(ref.id) for ref in requested.exposed_instances},
                    query=" ".join(
                        [
                            definition.name,
                            *(r.text for r in definition.requirements),
                            requested.assessment_constraints or "",
                        ]
                    ),
                    limit=max(8, 2 * requested.count),
                )
            claim_rule: dict[str, JsonValue] = {}
            if requested.course_id and requested.claim_aspects:
                if len(requested.claim_aspects) != 1 or self.read_claim_rule is None:
                    raise ValueError("正式供题须固定一个 Task 和一个 Claim 方面。")
                claim_rule = await self.read_claim_rule(db, requested.claim_aspects[0], task)
            basis = Basis(
                scope_id=scope,
                trigger_event_id=trigger,
                requested=requested,
                task=task,
                methods=methods,
                existing=supplied,
                bank_units=bank_units,
                claim_rule=claim_rule,
                remaining=unfilled.count,
                task_text=definition.model_dump(mode="json"),
                method_text=[item.model_dump(mode="json") for item in solutions],
                seen_statements=seen,
            )
            saved_input["generation"] = basis.model_dump(mode="json")
        required = _artifact(requested, input_id, "input", saved_input, when)
        records.insert(0, _record(analysis_facts.ARTIFACT, input_id, required))
        result = supply_facts.SupplyBatch(
            batch_id=batch_id,
            trigger_event_id=trigger,
            scope_id=scope,
            input_artifact_id=input_id,
            items=supplied,
            unfilled=[unfilled] if unfilled else [],  # 凑满则无缺口
            completed_event_id=event_id,
            created_at=when,
        )
        input_ref = _ref("supply_input", input_id)
        prepared = supply_facts.SupplyPrepared(
            trigger_event_id=trigger,
            input_artifact_ref=input_ref,
            use_check_refs=[item.use_check_ref for item in supplied],
            records=records,
        )
        completed = DomainTaskSupplyCompleted(
            trigger_event_id=trigger,
            supply_batch_ref=batch,
            result_ref=batch,
            records=[_record(supply_facts.BATCH, batch_id, result)],
        )
        sequence = await lock_scope_sequence(db, SCOPE, scope)
        drafts = [
            EventDraft(
                uuid4(),
                supply_facts.PREPARED,
                1,
                SCOPE,
                scope,
                input_ref,
                prepared.model_dump(mode="json"),
                source_request_id=None,
                causation_event_id=trigger,
            )
        ]
        if basis is None:
            # 无需生成时，本次直接落完成批次事件。
            drafts.append(
                EventDraft(
                    event_id,
                    COMPLETED,
                    1,
                    SCOPE,
                    scope,
                    batch,
                    completed.model_dump(mode="json"),
                    source_request_id=None,
                    causation_event_id=trigger,
                )
            )
        access = ProducerAccess(
            "domain",
            Ref(owner="domain", type="service", id="task_supply"),
            frozenset({(SCOPE, scope)}),
            frozenset({trigger}),
        )
        # 候选题的配图合计可能超过单条事实的内联上限，沿用生成结果的附件机制。
        batch_events = (
            await generation.attachments.prepare(self.events, access, tuple(drafts))
            if basis and generation
            else drafts
        )
        events = await self.events.append(
            db,
            access,
            batch_events,
            commit_id=uuid4(),
            correlation_id=trigger,
            expected_seq={(SCOPE, scope): sequence},
        )
        for event in events:
            await supply_facts.project(db, event)
        if basis and generation:
            # 有待生成缺口，启动生成执行并回其执行引用。
            work = await generation.accept(db, basis, input_ref)
            return Acceptance(disposition="accepted", arrangement_refs=[work])
        return answer

    @staticmethod
    async def _exists(db: AsyncConnection, trigger: UUID, scope: UUID) -> bool:
        return (
            await db.scalar(
                text(
                    "SELECT 1 FROM domain.supply_batch "
                    "WHERE trigger_event_id=:id AND scope_id=:scope"
                ),
                {"id": trigger, "scope": scope},
            )
            is not None
        )
