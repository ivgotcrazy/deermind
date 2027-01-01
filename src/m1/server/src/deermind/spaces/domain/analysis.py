"""旧资料分析回执、历史产物及已受理执行恢复。"""

from datetime import UTC, datetime
from uuid import UUID, uuid4, uuid5

from pydantic import JsonValue
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncConnection

from deermind.abstractions.encoding import canonical_json
from deermind.abstractions.events import EventDraft, FactRecord, InlineContent, ProducerAccess, Ref
from deermind.abstractions.executions import Authorization, Execution, RunInput, State
from deermind.abstractions.hashing import digest
from deermind.foundation.system.events.attachments import FactAttachments
from deermind.foundation.system.events.store import lock_scope_sequence
from deermind.foundation.system.executions import commands, store
from deermind.foundation.system.executions.contracts import Entry, Registry
from deermind.foundation.system.public.errors import ErrorDetail, RequestError
from deermind.foundation.system.public.receipts import ReceiptQuery, ReceiptView
from deermind.spaces.domain import analysis_facts as facts
from deermind.spaces.domain.intake import DomainIntake
from deermind.spaces.domain.public import (
    CLASSIFY,
    EXTRACT,
    AnalysisAcceptance,
    AnalysisArtifactView,
    AnalysisOutput,
    AnalysisReceipt,
    CheckClassification,
    CheckManualInstance,
    DraftDefinition,
    ExtractDefinition,
    SolutionDefinition,
    TaskDefinition,
)

WORKFLOW = "domain.ContentAnalysis"
type Command = ExtractDefinition | CheckClassification | CheckManualInstance


def artifact_ref(identity: UUID) -> Ref:
    """构造领域分析产物引用，供执行输入或输出固定到同一个产物。"""
    return Ref(owner="domain", type="artifact", id=str(identity))


def _structured(value: str | None) -> dict[str, JsonValue] | None:
    if value is None:
        return None
    return {
        "schema_version": "1",
        "role": "definition",
        "data_tables": [],
        "source_refs": [],
        "blocks": [
            {
                "block_id": "text",
                "type": "paragraph",
                "provenance": {"source_refs": [], "transformation": "generated"},
                "payload": {"spans": [{"type": "text", "text": value}]},
            }
        ],
    }


def location_tables(data: dict[str, JsonValue]) -> tuple[dict[str, str], dict[str, dict[str, str]]]:
    """为模型提供可选短编号，位置由已固定的材料生成。"""
    materials: dict[str, str] = {}
    for key in ("candidate", "parent"):
        source = data[key]
        if not isinstance(source, dict):
            # 来源缺失时跳过，不生成位置编号。
            continue
        body = source.get("body")
        content = body.get("content") if isinstance(body, dict) else None
        blocks = content.get("blocks") if isinstance(content, dict) else None
        if isinstance(blocks, list):
            # 正文块逐条编号为材料位置。
            for index, _block in enumerate(blocks):
                materials[f"M{len(materials) + 1}"] = f"/{key}/body/content/blocks/{index}"
        references = body.get("references") if isinstance(body, dict) else None
        if isinstance(references, list):
            # 参考条目同样纳入材料位置表。
            for index, reference in enumerate(references):
                if isinstance(reference, dict):
                    materials[f"M{len(materials) + 1}"] = f"/{key}/body/references/{index}"
    definitions: dict[str, dict[str, str]] = {}
    next_location = 1
    candidates = data["definitions"]
    assert isinstance(candidates, dict)
    for key in sorted(candidates, key=lambda key: key != "task"):
        value = candidates[key]
        assert isinstance(value, dict)
        available = [field for field, content in sorted(value.items()) if content not in (None, [])]
        definitions[key] = {
            f"D{index}": f"/{field}" for index, field in enumerate(available, next_location)
        }
        next_location += len(available)
    return materials, definitions


def _definition(proposed: DraftDefinition) -> dict[str, JsonValue]:
    fields = (
        (
            "responsibility",
            "expected_output",
            "completion_conditions",
            "applicability",
            "boundaries",
        )
        if proposed.kind == "task"
        else ("approach", "rationale", "applicability", "key_process")
    )
    values = {
        "name": proposed.name,
        **{field: _structured(getattr(proposed, field)) for field in fields},
    }
    schema = TaskDefinition if proposed.kind == "task" else SolutionDefinition
    return schema.model_validate(values).model_dump(mode="json")


def accepted_output(
    data: dict[str, JsonValue], output: AnalysisOutput
) -> dict[str, JsonValue] | None:
    """检查模型引用只落在本次材料和固定候选上。"""
    materials, candidates = location_tables(data)
    keyed = {entry.candidate_key: entry for entry in output.results}
    if len(keyed) != len(output.results) or set(keyed) != set(candidates):
        # 模型结果必须覆盖全部候选，且每个候选恰好一次。
        raise ValueError("Model results must cover the provided candidates exactly once")
    for key, entry in keyed.items():
        if entry.result == "matched" and not any(
            item.material_locations and item.definition_locations for item in entry.findings
        ):
            # 判定匹配必须同时给出材料与定义双侧证据。
            raise ValueError("A match needs material and definition evidence")
        if entry.result != "matched" and not (entry.findings or entry.issues):
            # 不匹配必须给出具体理由。
            raise ValueError("A nonmatch needs a concrete reason")
        for finding in entry.findings:
            if not set(finding.material_locations) <= materials.keys():
                raise ValueError("Evidence is outside the supplied material")
            if not set(finding.definition_locations) <= candidates[key].keys():
                raise ValueError("Evidence is outside the supplied definition")
    if output.draft is None:
        if data["action"] == EXTRACT and not output.unresolved:
            # 抽取动作要么给草稿，要么显式标注缺口。
            raise ValueError("Missing extraction proposal or explicit gap")
        return None
    if data["action"] != EXTRACT or output.draft.kind != data["subject_kind"]:
        raise ValueError("Model returned a different proposal type")
    if not output.draft.evidence:
        raise ValueError("A definition proposal needs source evidence")
    if not set(output.draft.evidence) <= materials.keys():
        raise ValueError("Definition evidence is outside the supplied material")
    return _definition(output.draft)


class DomainAnalysis:
    """读取已受理的分析及其凭据。"""

    def __init__(
        self,
        intake: DomainIntake,
        attachments: FactAttachments,
        queue: str,
    ) -> None:
        self.intake = intake
        self.engine = intake.engine
        self.event_store = intake.store
        self.attachments = attachments
        self.registry = Registry(
            [
                Entry(
                    "domain",
                    entry,
                    "ai_operation",
                    Ref(owner="domain", type="operation", id=entry, version=1),
                    WORKFLOW,
                    queue,
                    self.lock,
                    self.check,
                    self.finalize,
                )
                for entry in (EXTRACT, CLASSIFY)
            ]
        )

    async def lock(self, connection: AsyncConnection, scope: str, domain_id: UUID) -> None:
        """要求执行属于领域作用域，并对该领域加锁以保护分析依据。"""
        if scope != "domain":
            # 分析执行只允许落在领域作用域。
            raise PermissionError("Wrong analysis scope")
        result = await connection.scalar(
            text(
                "SELECT object_id FROM domain.object_identity "
                "WHERE object_id=:id AND kind='domain' FOR UPDATE"
            ),
            {"id": domain_id},
        )
        if result is None:
            # 此锁只核对领域身份存在，当前修订的可用性另行核验。
            raise RequestError(404, "not_found", "找不到领域。")

    async def check(
        self,
        connection: AsyncConnection,
        execution: Execution,
        _authorization: Authorization,
        action: str,
    ) -> None:
        """按执行登记的固定产物核对领域和请求归属。"""
        fixed = await self._artifact(connection, execution.scope_id, UUID(execution.input_ref.id))
        if fixed.kind != "input" or fixed.payload.get("action") != execution.entry_ref:
            # 固定输入必须属于本次分析动作，防止跨执行复用。
            raise PermissionError("The fixed input belongs to another analysis")
        if action == "accept" and fixed.command_ref is None:
            raise PermissionError("Analysis requires an accepted request")

    async def finalize(
        self, connection: AsyncConnection, work: Execution, state: State, result: Ref | None
    ) -> None:
        """执行进入终态时按分析事实及执行状态处理收尾。"""
        if state not in ("completed", "failed", "cancelled"):
            # 中间态不回写回执，等待终态再落账。
            return
        fixed = await self._artifact(connection, work.scope_id, UUID(work.input_ref.id))
        assert fixed.command_ref is not None
        error = (
            None
            if state == "completed"
            else canonical_json(
                {
                    "code": "analysis_unavailable",
                    "message": "本次分析未完成，可保留原待办后重试。",
                    "retryable": True,
                    "issues": [],
                }
            )
        )
        await connection.execute(
            text(
                "UPDATE domain.command_receipt SET state=:state,result_ref=CAST(:result AS jsonb),"
                "error=CAST(:error AS jsonb),updated_at=clock_timestamp() WHERE receipt_id=:id"
            ),
            {
                "state": "completed" if state == "completed" else "failed",
                "result": result.model_dump_json() if result else None,
                "error": error,
                "id": UUID(fixed.command_ref.id),
            },
        )

    async def _artifact(
        self, connection: AsyncConnection, domain_id: UUID, identity: UUID
    ) -> facts.AnalysisArtifact:
        row = await connection.scalar(
            text(
                "SELECT to_jsonb(a)-'source_event_id' FROM domain.artifact a "
                "WHERE artifact_id=:id AND domain_id=:domain"
            ),
            {"id": identity, "domain": domain_id},
        )
        if row is None:
            # 产物不存在或不属于本领域。
            raise RequestError(404, "not_found", "找不到此领域的产物。")
        return facts.AnalysisArtifact.model_validate_json(canonical_json(row))

    async def artifact(self, domain_id: UUID, identity: UUID) -> AnalysisArtifactView:
        """在所属领域中按不可变身份回读分析产物。"""
        async with self.engine.connect() as connection:
            value = await self._artifact(connection, domain_id, identity)
        if value.kind == "input":
            # 输入产物不直接对外展示。
            raise RequestError(404, "not_found", "找不到可查看的检查产物。")
        return AnalysisArtifactView(artifact=value.model_dump(mode="json"))

    def _prepare(
        self,
        value: facts.AnalysisArtifact,
        kind: str,
        item: Ref,
        actor: Ref,
        request: UUID,
    ) -> tuple[ProducerAccess, EventDraft]:
        reference = artifact_ref(value.artifact_id)
        payload = facts.AnalysisFact(
            records=[
                FactRecord(
                    record_id=reference.id,
                    record_type=facts.ARTIFACT,
                    schema_version=1,
                    content=InlineContent(storage="inline", value=value.model_dump(mode="json")),
                )
            ],
            domain_id=value.domain_id,
            request_ref=request,
            artifact_ref=reference,
            intake_item_ref=item,
        )
        access = ProducerAccess("domain", actor, frozenset({("domain", value.domain_id)}))
        draft = EventDraft(
            uuid4(),
            kind,
            1,
            "domain",
            value.domain_id,
            reference,
            payload.model_dump(mode="json"),
            str(request),
            subject_refs=(item,),
        )
        return access, draft

    async def accept(
        self,
        domain_id: UUID,
        principal: UUID,
        command: Command,
    ) -> AnalysisAcceptance:
        """旧请求重放原执行身份，不再受理提取定义或实例归类。"""
        action = EXTRACT if isinstance(command, ExtractDefinition) else CLASSIFY
        body = command.model_dump(mode="json")
        identity = uuid5(domain_id, f"{action}:{principal}:{command.request_id}")
        run_id = uuid5(identity, "execution")
        async with self.engine.connect() as connection:
            saved = await connection.scalar(
                text("SELECT input_hash FROM domain.command_receipt WHERE receipt_id=:id"),
                {"id": identity},
            )
        if saved is not None:
            if saved != digest(body):
                # 同编号对应不同命令内容，幂等冲突。
                raise RequestError(409, "request_conflict", "请求编号已用于另一项分析。")
            return AnalysisAcceptance(request_ref=identity, operation_run_id=run_id)
        raise RequestError(409, "retired_operation", "资料分析已停用，请使用领域模型提炼。")

    async def input(self, run: RunInput) -> facts.AnalysisArtifact:
        """按本次执行和尝试读取已经固定的分析输入。"""
        async with self.engine.begin() as connection:
            work = await store.active(connection, self.registry, run, "step")
            return await self._artifact(connection, work.scope_id, UUID(run.input_ref.id))

    async def finish(self, run: RunInput, result: AnalysisOutput, candidate_id: UUID) -> None:
        """将模型建议与固定输入核对后保存产物和执行结果。"""
        fixed = await self.input(run)
        proposal = accepted_output(fixed.payload, result)
        assert fixed.command_ref is not None
        request_id = UUID(fixed.command_ref.id)
        identity = uuid5(request_id, "analysis-result")
        reference = artifact_ref(identity)
        template = fixed.payload["action"] == EXTRACT
        receipt = AnalysisReceipt(
            candidate_ref=reference if template else None,
            check_ref=reference,
            proposed_definition=proposal,
            output=result,
        )
        value = facts.AnalysisArtifact(
            artifact_id=identity,
            domain_id=fixed.domain_id,
            kind="definition_candidate" if template else "classification_check",
            input_ref=run.input_ref,
            definition_refs=fixed.definition_refs,
            payload=receipt.model_dump(mode="json"),
            rule_ref=Ref(owner="domain", type="rules", id="intake-analysis", version=1),
            model_call_ref=Ref(owner="ai", type="candidate", id=str(candidate_id)),
            command_ref=fixed.command_ref,
            created_at=datetime.now(UTC),
        )
        actor = Ref(owner="domain", type="service", id="content-analysis")
        access, draft = self._prepare(
            value,
            facts.TEMPLATE if template else facts.CLASSIFIED,
            fixed.input_ref,
            actor,
            request_id,
        )
        prepared = await self.attachments.prepare(self.event_store, access, (draft,))
        async with self.engine.begin() as connection:
            work = await store.lock_owned(connection, self.registry, run.execution_id)
            if work.state == "completed":
                # 结果已被另一路完成，避免重复落产物。
                return
            await store.active(connection, self.registry, run, "finish")
            scope = ("domain", value.domain_id)
            sequence = await lock_scope_sequence(connection, *scope)
            (event,) = await self.event_store.append(
                connection,
                access,
                prepared,
                commit_id=uuid4(),
                correlation_id=request_id,
                expected_seq={scope: sequence},
            )
            await facts.project(connection, event, value)
            await commands.complete(connection, self.registry, run, reference)

    async def receipt(
        self,
        principal: UUID,
        _session: UUID,
        query: ReceiptQuery,
    ) -> ReceiptView[AnalysisReceipt]:
        """从请求作用域、动作及操作人派生原执行，回读受理或终态信息。"""
        identity = uuid5(query.resource_id, f"{query.action}:{principal}:{query.request_id}")
        async with self.engine.connect() as connection:
            row = (
                await connection.execute(
                    text(
                        "SELECT state,result_ref,error FROM domain.command_receipt "
                        "WHERE receipt_id=:id"
                    ),
                    {"id": identity},
                )
            ).one_or_none()
            if row is None:
                return ReceiptView[AnalysisReceipt](receipt_state="not_found")
            if row.state != "completed":
                # 未完成回执按受理中或拒绝返回，不带业务结果。
                return ReceiptView[AnalysisReceipt](
                    receipt_state="accepted" if row.state == "accepted" else "rejected",
                    receipt_ref=identity,
                    execution_ref=uuid5(identity, "execution"),
                    error=ErrorDetail.model_validate(row.error) if row.error else None,
                )
            value = await self._artifact(connection, query.resource_id, UUID(row.result_ref["id"]))
        return ReceiptView[AnalysisReceipt](
            receipt_state="completed",
            receipt_ref=identity,
            result=AnalysisReceipt.model_validate_json(canonical_json(value.payload)),
        )
