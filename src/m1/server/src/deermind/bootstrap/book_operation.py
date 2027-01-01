"""把教材目录、教学提炼和评估标准分批送模，校验后保存到对应的草稿版本。"""

import asyncio
from dataclasses import replace
from datetime import UTC, datetime
from functools import lru_cache
from uuid import UUID, uuid5

from deermind.abstractions.ai.contracts import CallHandle
from deermind.abstractions.encoding import canonical_json
from deermind.abstractions.events import FactModel, Ref
from deermind.abstractions.executions import RunInput
from deermind.bootstrap.retrieval import local_encoder
from deermind.foundation.ai.execution import Calls
from deermind.foundation.system.files.uploads import MAX_BYTES
from deermind.foundation.system.public.errors import RequestError
from deermind.infrastructure.ai.agent import Purpose
from deermind.infrastructure.files.originals import render_original_page
from deermind.infrastructure.files.page_ink import include_margin_labels, include_side_captions
from deermind.product.materials import extraction
from deermind.product.materials import extraction_contracts as outputs
from deermind.product.materials import knowledge_admission as admission
from deermind.product.materials import task_admission as task_rules
from deermind.product.materials import teaching_coverage as coverage
from deermind.product.materials.anchors import validate_result
from deermind.product.materials.assistant import MaterialAssistant
from deermind.product.materials.edition_proposals import (
    InitialPageOutline,
    OutlineBatch,
    PageOutline,
    TeachingModelBatch,
    assemble,
    assemble_teaching_draft,
    join_outline_pages,
    teaching_batches,
    teaching_source,
)
from deermind.product.materials.editions import read_edition
from deermind.product.materials.item_match_check import TargetCheckBatch
from deermind.product.materials.item_matching import ItemMatchBatch
from deermind.product.materials.legacy_teaching import PairedTeachingBatch
from deermind.product.materials.page_reading import PageProof, PageReading, reconcile_page_readings
from deermind.product.materials.question_reading import QuestionOutcome
from deermind.product.materials.source_checks import (
    CropReadings,
    LegacyPageComparison,
    PageComparison,
    PageInventory,
    compare_page,
)
from deermind.product.materials.teaching_model import published_task_id
from deermind.product.materials.unit_teaching import (
    KeyedUnitAmendments,
    KeyedUnitDraft,
    KeyedUnitReview,
    ResolvedUnitTask,
    TeachingEvidence,
    UnitAmendments,
    UnitDraft,
    UnitOutline,
    UnitPlan,
    UnitReview,
    node_labels,
    reviewed_draft,
    unit_plans,
)
from deermind.product.public import anchors
from deermind.product.public.material_editions import (
    BookPage,
    ContentNode,
    Edition,
    EditionJob,
    KnowledgeAdmission,
    ModelTask,
    SourceCheck,
    TaskAdmission,
    TeachingModel,
    TeachingReview,
)
from deermind.spaces.domain.public import TaskAssessmentRequirements, TaskRef
from deermind.spaces.evaluation.assessment_models import store_model, task_standards
from deermind.spaces.evaluation.public import (
    AssessmentBatch,
    AssessmentModel,
    EvidenceRule,
    PerformanceStandard,
    TaskStandard,
)
from pydantic import BaseModel, JsonValue
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncConnection
from temporalio import activity


def check_anchor(handle: CallHandle, value: BaseModel) -> None:
    if not isinstance(
        value, (anchors.Assessment, anchors.Solve, anchors.AnchorAudit, anchors.Card)
    ):
        raise ValueError("基准题回执类型错误")
    validate_result(handle.input.prompt, value)


def purpose(
    name: str, output: type[BaseModel], prompt_version: int = 1, schema_version: int = 1
) -> Purpose:
    """为教材用途固定提示词版本、候选模型类型和所有者。"""
    return Purpose(
        name,
        Ref(owner="product", type="ai_purpose", id=name, version=1),
        Ref(owner="product", type="prompt", id=name, version=prompt_version),
        Ref(owner="product", type="ai_schema", id=output.__name__, version=schema_version),
        output,
        check_output=check_anchor if name.startswith("anchor_") else None,
    )


# 初识沿用原有传输结构，已受理执行可以继续使用它固定的提示词和候选。
OUTLINE = replace(
    purpose("book_outline", PageOutline, prompt_version=10, schema_version=5),
    output=InitialPageOutline,
)
PAGE_REVIEW = purpose("book_page_review", PageReading, prompt_version=12, schema_version=5)
PAGE_PROOF = purpose("book_page_proof", PageProof, prompt_version=8, schema_version=3)
SOURCE_INVENTORY = purpose(
    "book_source_inventory", PageInventory, prompt_version=7, schema_version=2
)
LEGACY_SOURCE_COMPARE = replace(
    purpose("book_source_compare", PageComparison, prompt_version=4, schema_version=2),
    output=LegacyPageComparison,
)
SOURCE_COMPARE = purpose("book_source_compare", PageComparison, prompt_version=7, schema_version=3)
SOURCE_CROPS = purpose("book_source_crops", CropReadings, prompt_version=4)
TEACHING = purpose("book_teaching", PairedTeachingBatch, prompt_version=14, schema_version=6)
UNIT_EVIDENCE = purpose("book_unit_evidence", TeachingEvidence, prompt_version=2)
UNIT_OUTLINE = purpose("book_unit_outline", UnitOutline, prompt_version=5)
UNIT_DRAFT = purpose("book_unit_draft", KeyedUnitDraft, prompt_version=12, schema_version=5)
UNIT_REVIEW = purpose("book_unit_review", KeyedUnitReview, prompt_version=7, schema_version=5)
UNIT_AMEND = purpose("book_unit_amend", KeyedUnitAmendments, prompt_version=9, schema_version=5)
LEGACY_UNIT_PURPOSES = (
    purpose("book_unit_draft", UnitDraft, prompt_version=9, schema_version=2),
    purpose("book_unit_review", UnitReview, prompt_version=4, schema_version=2),
    purpose("book_unit_amend", UnitAmendments, prompt_version=6, schema_version=2),
)
LEGACY_KC_CATALOG = purpose(
    "book_kc_catalog", admission.BoundaryCatalog, prompt_version=6, schema_version=2
)
KC_CATALOG = purpose(
    "book_kc_catalog", admission.FocusedCatalog, prompt_version=8, schema_version=3
)
KC_JUDGE = purpose("book_kc_judge", admission.JudgmentBatch, prompt_version=7)
TASK_JUDGE = purpose("book_task_judge", task_rules.TaskJudgments, prompt_version=11)
UNIT_COVERAGE = purpose("book_unit_coverage", coverage.Audit, prompt_version=6)
READ_QUESTION = purpose("book_question_read", QuestionOutcome, prompt_version=4, schema_version=3)
CHECK_QUESTION = purpose("book_question_check", QuestionOutcome, prompt_version=4, schema_version=3)
# 第一节候选的平均分适用条件未通过对照，上游三步沿用已确认的定义。
EXTRACTION_PURPOSES = (
    purpose("book_section_intent", outputs.SectionIntents),
    purpose("book_section_kc", outputs.SectionKnowledge),
    purpose("book_section_application", outputs.SectionApplications),
    purpose("book_kc_pair", outputs.KnowledgeComparison, prompt_version=2),
    purpose(
        "book_application_pair", outputs.ApplicationComparison, prompt_version=2, schema_version=2
    ),
    purpose("book_kc_understanding", outputs.UnderstandingBatch, prompt_version=2),
    purpose("book_teaching_use", outputs.TeachingUses, prompt_version=2),
    purpose("book_prerequisite", outputs.Dependencies, prompt_version=2),
    purpose(
        "book_understanding_overlap", outputs.OverlapChecks, prompt_version=2, schema_version=2
    ),
)
EXTRACTION_LIMITS = {
    "book_kc_pair": 4096,
    "book_application_pair": 2048,
    "book_teaching_use": 4096,
    "book_prerequisite": 4096,
    "book_understanding_overlap": 4096,
}


def anchor_parts(purpose: str, role: str, version: int | None = None) -> list[str]:
    """按建题角色读取命题、质量复核片段。旧版命题只有通用指令。"""
    if purpose == "anchor_review" or (purpose == "anchor_generate" and version != 1):
        return ["instructions", role]
    return ["instructions"]


ANCHORS = (
    purpose("anchor_generate", anchors.Card, prompt_version=7, schema_version=3),
    purpose("anchor_solve", anchors.Solve, prompt_version=4, schema_version=3),
    purpose("anchor_review", anchors.AnchorAudit, prompt_version=8, schema_version=2),
    purpose("anchor_types", anchors.Assessment, prompt_version=4, schema_version=2),
    purpose("anchor_counter", anchors.Assessment, prompt_version=3, schema_version=2),
)
ITEM_MATCH = purpose("book_item_match", ItemMatchBatch, prompt_version=5)
ITEM_MATCH_CHECK = purpose(
    "book_item_match_check", TargetCheckBatch, prompt_version=6, schema_version=3
)


ASSESS = purpose("book_assessment", AssessmentBatch, prompt_version=5, schema_version=2)
ASSESS_V8 = purpose("book_assessment", AssessmentBatch, prompt_version=8, schema_version=2)


async def read_source_page(assistant: MaterialAssistant, page: dict[str, JsonValue]) -> bytes:
    """为校样与最终裁图读取本次受理时固定的原件。"""
    file = await assistant.materials.uploads.registry.by_id(UUID(str(page["file_id"])))
    if file is None or file.sha256 != page["sha256"]:
        raise ValueError("校样原件与本次来源不一致。")

    def render() -> bytes:
        with assistant.materials.open_file(file.bytes_ref(), MAX_BYTES[file.media_type]) as source:
            return render_original_page(source, file.media_type, int(str(page["file_page"])))

    return await asyncio.to_thread(render)


async def corrected_outline(
    assistant: MaterialAssistant,
    page: dict[str, JsonValue],
    outline: PageOutline,
    proof: PageProof,
    ink: list[list[int]],
    unresolved: dict[str, str] | None = None,
) -> PageOutline:
    """核对和入库共用最终文字及裁图；两步均从本次固定原件取图。"""
    outline = proof.apply(outline, ink, unresolved if unresolved is not None else {})
    if not any(n.source_box for n in outline.nodes):
        return outline
    data = await read_source_page(assistant, page)
    return await asyncio.to_thread(correct_crops, outline, data)


def correct_crops(outline: PageOutline, data: bytes) -> PageOutline:
    """正式入库和离线回放使用同一份页图校正边缘标注。"""
    parts = [
        (n.key, n.source_box)
        for n in outline.nodes
        if n.source_box and n.kind in {"diagram", "solution", "table", "chart"}
    ]
    captions = [
        (n.key, n.source_box)
        for n in outline.nodes
        if n.source_box
        and n.kind in {"example", "exercise", "subquestion", "diagram"}
        and any(word in n.text for word in ("气泡", "对话框", "说：“"))
    ]
    if not (parts or captions):
        return outline
    by_key: dict[str, list[int]] = {}
    if parts:
        boxes = include_margin_labels(data, [b for _, b in parts])
        by_key.update(zip((k for k, _ in parts), boxes, strict=True))
    if captions:
        boxes = include_side_captions(data, [by_key.get(k, b) for k, b in captions])
        by_key.update(zip((k for k, _ in captions), boxes, strict=True))
    return outline.model_copy(
        update={
            "nodes": [
                n.model_copy(update={"source_box": by_key[n.key]}) if n.key in by_key else n
                for n in outline.nodes
            ]
        }
    )


def unresolved_checks(
    request_ref: UUID, i: int, page_id: UUID, outline: PageOutline, unresolved: dict[str, str]
) -> list[SourceCheck]:
    source_checks: list[SourceCheck] = []
    if unresolved:
        by_key = {n.key: n for n in outline.nodes}
        for key, reason in unresolved.items():
            row = by_key.get(key)
            source_checks.append(
                SourceCheck(
                    key=f"{i}-proof-{key}",
                    page_id=page_id,
                    subject=(row.short_title or row.text[:40]) if row else "本页题目和配图",
                    location=row.text[:80] if row else "本页",
                    fact=row.text if row else "本页自动校对有一条未能定位的修订建议。",
                    evidence=reason,
                    state="unchecked",
                    node_id=uuid5(request_ref, f"page{i}:{key}") if row else None,
                    instruction="请对照原页，确认这段内容及配图属于哪道题或小问。",
                )
            )
    return source_checks


def locate_checks(source_checks: list[SourceCheck], nodes: list[ContentNode]) -> list[SourceCheck]:
    if source_checks:
        page_ids = {n.node_id: n.covered_page_ids for n in nodes}
        source_checks = [
            c
            if c.node_id is None or c.page_id in page_ids.get(c.node_id, [])
            else c.model_copy(
                update={
                    "state": "unchecked",
                    "node_id": None,
                    "evidence": "合并章节后需重新定位，请对照原页。",
                }
            )
            for c in source_checks
        ]
    return source_checks


def bind_completion(claim: TaskStandard, task: ModelTask) -> TaskStandard:
    """新草稿的共同判据直接使用发布要求，防止把理解专问混入普通题的得分条件。"""
    if not claim.performance:
        return claim
    common = PerformanceStandard(
        pass_description="；".join(r.text for r in task.capability_requirements)
        or task.completion_conditions,
        fail_description="题面明确要求且能作答，学生提交后仍有必备要求未完成或结果错误。",
        unknown_description="题面未提供展示机会，或缺少可读取的作答记录。",
        aspects=[
            EvidenceRule(aspect="independent", evidence="无实质帮助，满足全部完成要求。")
            if a.aspect == "independent"
            else a
            for a in claim.performance.aspects
        ],
    )
    return TaskStandard(
        task_id=claim.task_id, title=task.name, description=task.description, performance=common
    )


class ClaimCheck(FactModel):
    """用发布时的任务约束逐份校验，不能因共用核心知识而串用判据。"""

    task: TaskRef
    requirements: TaskAssessmentRequirements

    def accepts(self, candidate: str) -> bool:
        batch = AssessmentBatch.model_validate_json(candidate)
        try:
            task_standards(batch.claims, dict.fromkeys([self.task], self.requirements))
        except RequestError:
            return False
        return True

    def instruction(self) -> str:
        aspects = "、".join(sorted(self.requirements.assessed_aspects()))
        return (
            f"只提交任务 {self.task.object_id} 的一项 Claim。"
            f"performance.aspects 必须且只能逐项包含 {aspects}，不得遗漏或重复。"
        )


# 单批教材输入及下批偏移；偏移单位由目录、教学或评估用途决定。
class EditionInput(FactModel):
    purpose: str
    prompt: str
    next_offset: int | None
    outline_path: dict[str, str] | None = None
    review_page: bool = False
    proof_page: bool = False
    check_page: bool = False
    finish_only: bool = False
    claim_check: ClaimCheck | None = None


class EditionActivities:
    """装配整本教材的取材与草稿保存步骤，供 Temporal 单独重试。"""

    def __init__(self, assistant: MaterialAssistant, calls: Calls) -> None:
        self.assistant = assistant
        self.calls = calls
        encoder = local_encoder()

        @lru_cache(maxsize=1024)
        def encode(text: str) -> list[float]:
            return encoder.encode(text, query=False)

        self.encode = encode

    @activity.defn(name="material.outline_candidate")
    async def outline_candidate(self, body: str, candidate: str) -> str:
        """取回当前执行的单页初识候选，作为下一次对照原图的材料。"""
        run = RunInput.model_validate_json(body)
        return canonical_json(await self.calls.candidate_content(run, UUID(candidate)))

    async def unit_input(
        self,
        run: RunInput,
        source: Edition,
        focus: JsonValue,
        offset: int,
        prior: str | None,
        *,
        with_outline: bool,
        check_knowledge: bool = False,
        check_tasks: bool = False,
        sample_limit: int | None = None,
        compact_review: bool = False,
        check_coverage: bool = False,
        keyed: bool = False,
    ) -> str:
        """按冻结的调用顺序恢复证据、初稿和复核结果，避免重跑已完成的章节。"""
        plans = unit_plans(source.nodes, with_outline=with_outline)
        if not plans:
            raise ValueError("教材内容缺少可提炼的教学章节。")
        if check_knowledge and offset > plans[-1].review:
            return await self.admission_input(
                run,
                source,
                plans,
                offset,
                prior or "",
                sample_limit,
                check_tasks,
                check_coverage,
                keyed,
            )
        position, plan = next((i, p) for i, p in enumerate(plans) if p.start <= offset <= p.review)
        labels = node_labels(source.nodes)
        original_ids = {label: node for node, label in labels.items()}
        keys = prior.split(",") if prior else []
        payload: dict[str, JsonValue] = {"focus": focus, "key_prefix": f"u{position}_"}
        if check_tasks:
            payload["task_criteria"] = [r.model_dump(mode="json") for r in task_rules.CRITERIA]
            payload["task_method"] = (
                "拟定和修订每项任务时逐条应用 task_criteria，仅保留教材直接支持的必备要求。"
                "交叉检查名称、能力目标、作答和完成条件。比较对象和强制的表达方式应一致。"
            )
        if check_knowledge:
            payload["knowledge_criteria"] = [r.model_dump(mode="json") for r in admission.CRITERIA]
            if sample_limit is not None:
                payload["knowledge_method"] = (
                    "先通读单元并写清独立讲授的命题，再确定学生可以展示的能力。"
                    "特别区分可分别讲授的不同概念关系；仅把不同关系并排写进一个名称会掩盖其各自含义。"
                    "逐组看例题中给定的量、要求的量以及教材怎样解释它们的关系；同一运算可表达不同含义。"
                    "若教材用图或语言专门建立了某种关系，先把关系写成命题，不要只给出一个操作任务或计算公式。"
                    "同一法则先举特例再推广，特例出处可支持理解法则；单列章节、数的类型或不同教具本身不足以另建一条法则。"
                    "若特例引入了新的数量关系，保留新关系，并明确与计算通则的区别。"
                    "仅在练习中用到的背景概念允许产出零条知识。"
                    "数量命题的 meaning 和 applicability 必须明确教材支持的范围。"
                    "有大小、单调性判断时，对所有允许的符号分别取负数、零、正分数与正整数检验，写出至少一个反例再收窄。"
                    "教材只比较正量且负量会使结论反向，须在命题与适用条件都写明只比较正量。"
                )
        if offset < plan.evidence_end:
            purpose_name = UNIT_EVIDENCE.name
            payload["chapters"] = [
                {
                    "chapter_id": labels[k],
                    "nodes": [
                        {
                            **teaching_source(n),
                            "node_id": labels[n.node_id],
                            "parent_id": labels.get(n.parent_id) if n.parent_id else None,
                        }
                        for n in nodes
                    ],
                }
                for k, nodes in plan.groups[offset - plan.start].items()
            ]
        else:
            purpose_name = UNIT_DRAFT.name if offset == plan.draft else UNIT_REVIEW.name
            outline = None
            if with_outline:
                if offset == plan.evidence_end:
                    purpose_name = UNIT_OUTLINE.name
                else:
                    outline = UnitOutline.model_validate(
                        await self.calls.candidate_content(run, UUID(keys[plan.evidence_end]))
                    )
                    payload["aims"] = [a.model_dump(mode="json") for a in outline.aims]
            target_nodes: set[str] = (
                {n for a in outline.aims for n in a.source_nodes} if outline else set()
            )
            chapters = plan.chapters()
            payload["chapters"] = [
                {"chapter_id": labels[k], "title": str((ns[0].content or {}).get("text") or "")}
                for k, ns in chapters.items()
            ]
            observations: list[JsonValue] = []
            excerpts: dict[str, JsonValue] = {}
            for i, group in enumerate(plan.groups, plan.start):
                saved = await self.calls.candidate_content(run, UUID(keys[i]))
                cited: set[str] = set()
                for row in TeachingEvidence.model_validate(saved).observations:
                    owner = original_ids.get(row.chapter_id)
                    available = (
                        {labels[n.node_id] for n in group.get(owner, [])} if owner else set[str]()
                    )
                    verified = [s for s in row.source_nodes if s in available]
                    if not verified:
                        continue
                    cited.update(verified)
                    observations.append(
                        row.model_copy(update={"source_nodes": verified}).model_dump(mode="json")
                    )
                # 拟稿围绕教学证据，复核独立查看全部原文，以便找回首轮漏掉的要求。
                for chapter, members in group.items():
                    original: dict[str, JsonValue] = {}
                    for node in members:
                        if offset == plan.draft and labels[node.node_id] not in (
                            target_nodes or cited
                        ):
                            continue
                        content = node.content or {}
                        if content.get("text") or content.get("short_title"):
                            original[labels[node.node_id]] = {
                                "kind": node.node_kind,
                                "parent": labels.get(node.parent_id) if node.parent_id else None,
                                "text": content.get("text") or content.get("short_title"),
                            }
                    excerpts[labels[chapter]] = original
            if offset != plan.draft or not with_outline:
                payload["observations"] = observations
            payload["source_text"] = excerpts
            previous_tasks: list[JsonValue] = []
            previous_knowledge: list[JsonValue] = []
            previous: list[UnitDraft] = []
            for earlier in plans[:position]:
                prior_draft = reviewed_draft(
                    await self.calls.candidate_content(run, UUID(keys[earlier.draft])),
                    await self.calls.candidate_content(run, UUID(keys[earlier.review])),
                    keyed=keyed,
                    previous=previous,
                )
                previous.append(prior_draft)
                prior_model = prior_draft.resolve(original_ids)
                previous_tasks.extend(
                    t.model_dump(
                        mode="json",
                        include={
                            "key",
                            "name",
                            "completion_conditions",
                            *(
                                {"knowledge_key", "assessment_requirements", "task_type"}
                                if keyed
                                else set()
                            ),
                        },
                    )
                    for t in prior_model.tasks
                )
                previous_knowledge.extend(k.model_dump(mode="json") for k in prior_model.knowledge)
            payload["previous_tasks"] = previous_tasks
            payload["previous_knowledge"] = previous_knowledge
            if offset == plan.review:
                if compact_review:
                    purpose_name = UNIT_AMEND.name
                payload["draft"] = await self.calls.candidate_content(run, UUID(keys[plan.draft]))
        return EditionInput(
            purpose=purpose_name,
            prompt=canonical_json(payload),
            next_offset=offset + 1 if check_knowledge or offset < plans[-1].review else None,
        ).model_dump_json()

    async def admission_input(
        self,
        run: RunInput,
        source: Edition,
        plans: list[UnitPlan],
        offset: int,
        prior: str,
        sample_limit: int | None,
        check_tasks: bool = False,
        check_coverage: bool = False,
        keyed: bool = False,
    ) -> str:
        """前序结果已经留存。两轮判断各自读取教材，不向复核者披露首轮结论。"""
        keys = prior.split(",")
        base = plans[-1].review + 1
        labels = node_labels(source.nodes)

        async def saved(i: int) -> dict[str, JsonValue]:
            return await self.calls.candidate_content(run, UUID(keys[i]))

        drafts: list[UnitDraft] = []
        for p in plans:
            draft = reviewed_draft(
                await saved(p.draft), await saved(p.review), keyed=keyed, previous=drafts
            )
            if keyed and offset == base:
                # 首次送审前只接受本单元给出的原文编号。
                draft.resolve(
                    {labels[n.node_id]: n.node_id for ns in p.chapters().values() for n in ns}
                )
            drafts.append(draft)
        payload: dict[str, JsonValue] = {
            "criteria": [r.model_dump(mode="json") for r in admission.CRITERIA]
        }
        if offset < base + len(plans):
            unit = offset - base
            name = KC_CATALOG.name
            if sample_limit is not None:
                payload["boundary_sample"] = (
                    f"仅抽查教材默认学生已经知道的背景概念，优先选教学边界最易混淆的前提，最多{sample_limit}项。"
                    "按混淆风险排序。同一个前提合为一项。已有命题的应用实例、练习题型、待完成动作均不列。"
                    "本轮正式知识候选已全部送审。没有疑似前提时 candidates 为空。"
                    "另用 comparisons 对 proposed 所有候选作整单元横向对照，"
                    "找出互换后教学命题相同的文字、符号表示或没有新增教学内容的特例。"
                    "每组指定教材证据最直接、命题完整的一条作 representative，其余各列 duplicate。"
                    "理由需点明两者的量、关系和成立条件为何等价，并列出教材节点。"
                    "名称相近但新教的关系、解释或原理各异时不配对。"
                )
            payload["proposed"] = [
                {**k.model_dump(mode="json"), "source_nodes": list(nodes)}
                for k, nodes in drafts[unit].knowledge_sources()
            ]
            # 只比较同一轮已复核的前序草稿。前序原文单列，不能当作本单元的新授依据。
            earlier: list[JsonValue] = []
            for i, previous in enumerate(drafts[:unit]):
                excerpts = admission.unit_text(plans[i], labels)
                for knowledge, nodes in previous.knowledge_sources():
                    cited = [n for n in nodes if n in excerpts]
                    if not keyed:
                        cited = cited[:2]
                    peer: dict[str, JsonValue] = knowledge.model_dump(mode="json")
                    peer["source_nodes"] = [*cited]
                    peer["excerpts"] = {n: excerpts[n] for n in cited}
                    earlier.append(peer)
            payload["earlier"] = earlier
            following = offset + 1
        else:
            catalogs = [
                admission.BoundaryCatalog.read(await saved(base + i)) for i in range(len(plans))
            ]
            by_unit = [
                admission.candidates(
                    d,
                    catalogs[i],
                    i,
                    sample_limit,
                )
                for i, d in enumerate(drafts)
            ]
            ordered = admission.schedule(by_unit)
            step = offset - base - len(plans)
            task_batches = task_rules.schedule(drafts) if check_tasks else []
            # 两轮任务判断只产生核对项，不更改任务定义。按落库时相同的知识裁决计算保留集。
            task_start = base + len(plans) + 2 * len(ordered)
            coverage_start = task_start + 2 * len(task_batches)
            if check_coverage and offset >= coverage_start:
                unit = offset - coverage_start
                ids = {label: node for node, label in labels.items()}
                proposals: list[TeachingModelBatch] = [d.resolve(ids) for d in drafts]
                try:
                    teaching, reviews = assemble_teaching_draft(
                        run.execution_id, proposals, source.nodes, [p.chapters() for p in plans]
                    )
                except RequestError:
                    # 无法组装时跳过收费复核，由原收尾步骤回读同批候选并保存具体原因。
                    return EditionInput(
                        purpose=UNIT_COVERAGE.name, prompt="", next_offset=None, finish_only=True
                    ).model_dump_json()
                rounds = [
                    admission.JudgmentBatch.model_validate(await saved(i))
                    for i in range(base + len(plans), task_start)
                ]
                retained, _, _ = admission.finalize(
                    run.execution_id, teaching, reviews, by_unit, plans, labels, rounds, catalogs
                )
                outline = UnitOutline.model_validate(await saved(plans[unit].evidence_end))
                points = coverage.targets(outline, drafts[unit], retained)
                return EditionInput(
                    purpose=UNIT_COVERAGE.name,
                    prompt=canonical_json(
                        coverage.payload(points, retained, plans[unit], labels, keyed=keyed)
                    ),
                    next_offset=offset + 1 if unit + 1 < len(plans) else None,
                ).model_dump_json()
            if step >= 2 * len(ordered):
                task_step = step - 2 * len(ordered)
                unit, subjects = task_batches[task_step // 2]
                task_payload: dict[str, JsonValue] = {
                    "round": "独立复核" if task_step % 2 else "首轮提炼",
                    "criteria": [r.model_dump(mode="json") for r in task_rules.CRITERIA],
                    "subjects": [
                        {
                            **(
                                t.judgment_input()
                                if isinstance(t, ResolvedUnitTask)
                                else t.model_dump(mode="json")
                            ),
                            "task_type": "知识任务" if t.knowledge else "综合任务",
                            "G3适用": not bool(t.knowledge),
                        }
                        for t in subjects
                    ],
                    "G3说明": (
                        "逐题读取 G3适用。是：必须判断综合成果，"
                        "若实际只做单个步骤则 fail，不能填 na。"
                        "否：填 na 并说明配对知识。"
                    ),
                    "peers": [
                        t.model_dump(
                            include={
                                "key",
                                "name",
                                "description",
                                "completion_conditions",
                                *({"assessment_requirements", "knowledge"} if keyed else set()),
                            }
                        )
                        for d in drafts
                        for t in d.tasks
                    ],
                    "source_text": admission.unit_text(plans[unit], labels),
                }
                return EditionInput(
                    purpose=TASK_JUDGE.name,
                    prompt=canonical_json(task_payload),
                    next_offset=offset + 1
                    if task_step + 1 < 2 * len(task_batches) or check_coverage
                    else None,
                ).model_dump_json()
            unit, batch = ordered[step // 2]
            name = KC_JUDGE.name
            payload["round"] = "独立反证复核" if step % 2 else "逐项提炼判断"
            if sample_limit is not None:
                payload["scope_priority"] = (
                    "明确只作背景的候选应排除；用到本单元知识解题不等于该背景本身被讲授。"
                    "有明确范围反证时，R5可写明排除依据已充分。"
                    "同一规则在不同章节、换数字或对象再次演示，不足以把特例与通则都作为新知识。"
                    "D3 对数量比较给出实际代入的边界例及结果。若原命题只排除零，必须试一个负值。"
                    "原措辞有反例则 D3 判 fail，不能仅在理由里补条件后通过。"
                )
            payload["subjects"] = [r.model_dump(mode="json") for r in batch]
            if catalogs[unit].comparisons:
                # 仅传需要互相比较的对象。首轮和复核均需自行依据教材判断。
                comparisons = [
                    p
                    for p in catalogs[unit].comparisons
                    if {p.duplicate, p.representative}.intersection(r.knowledge.key for r in batch)
                ]
                payload["compare_these_peers"] = [
                    [p.representative, p.duplicate] for p in comparisons
                ]
                if keyed:
                    peers = {p.representative for p in comparisons}
                    earlier_text: dict[str, JsonValue] = {}
                    for i, rows in enumerate(by_unit[:unit]):
                        for row in rows:
                            if row.knowledge.key in peers:
                                original = admission.unit_text(plans[i], labels)
                                earlier_text[row.knowledge.key] = {
                                    n: original[n] for n in row.source_nodes if n in original
                                }
                    payload["earlier_excerpts"] = earlier_text
                payload["comparison_instruction"] = (
                    "每一对先看两条命题各自教什么。若同义，第一项作统一表示，"
                    "后项须判 merge 并指向第一项；若各有新意，R2/R4 写明二者的教学差异，"
                    "指出仅掌握其中一项时缺少的认识和教材证据。"
                    "字母和文字的差别、换教材例题或换计量单位本身不能算独立性。"
                )
            payload["peers"] = [
                r.knowledge.model_dump(
                    mode="json", include={"key", "name", "meaning", "applicability"}
                )
                for rows in by_unit
                for r in rows
            ]
            following = (
                offset + 1
                if step + 1 < len(ordered) * 2 or task_batches or check_coverage
                else None
            )
        payload["source_text"] = admission.unit_text(plans[unit], labels)
        return EditionInput(
            purpose=name, prompt=canonical_json(payload), next_offset=following
        ).model_dump_json()

    async def extraction_values(self, run: RunInput, keys: list[str]) -> list[dict[str, JsonValue]]:
        # 只有非必需的理解去重允许失败，空核对不会取消理解要求。
        return [
            await self.calls.candidate_content(run, UUID(k))
            if k != str(UUID(int=0))
            else {"checks": []}
            for k in keys
        ]

    @activity.defn(name="material.edition_input")
    async def prepare(
        self,
        body: str,
        offset: int,
        prior: str | None,
        outline_path: dict[str, str] | None = None,
        corrected: str | None = None,
    ) -> str:
        """按已受理的来源分批取材，普通教材对话返回空串。"""
        run = RunInput.model_validate_json(body)
        _, turn = await self.assistant.current_input(run)
        if not turn.input.get("edition_job"):
            return ""
        job = EditionJob.model_validate_json(canonical_json(turn.input["edition_job"]))
        context = turn.input["edition_context"]
        assert isinstance(context, dict)
        source = (
            Edition.model_validate_json(canonical_json(context["source"]))
            if "source" in context
            else None
        )
        if job.action == "assess":
            assert source is not None
            keyed = bool(turn.input.get("keyed_unit_knowledge"))
            tasks = list({entry.task_ref: entry for entry in source.entries}.values())
            task = tasks[offset]
            if isinstance(source.teaching, TeachingModel):
                details = next(
                    (
                        t
                        for t in source.teaching.tasks
                        if published_task_id(source.edition_id, t.key) == task.task_ref.object_id
                    ),
                    None,
                )
            else:
                details = next((t for t in source.teaching or [] if t.name == task.name), None)
            check = (
                ClaimCheck(task=task.task_ref, requirements=task.assessment_requirements)
                if turn.input.get("check_single_claim")
                and task.assessment_basis == "task_requirements"
                and task.assessment_requirements is not None
                else None
            )
            return EditionInput(
                claim_check=check,
                purpose=ASSESS_V8.name if keyed else ASSESS.name,
                prompt=canonical_json(
                    {
                        "focus": turn.input["message"],
                        **({"claim_contract": check.instruction()} if check else {}),
                        "task": task.model_dump(mode="json", exclude_unset=not keyed),
                        "definition": details.model_dump(mode="json", exclude_unset=not keyed)
                        if details
                        else None,
                    }
                ),
                next_offset=offset + 1 if offset + 1 < len(tasks) else None,
            ).model_dump_json()
        if job.action == "extract":
            assert source is not None
            if turn.input.get("section_extraction"):
                keys = prior.split(",") if prior else []
                if offset != len(keys):
                    raise ValueError("教材提炼的已存候选与步骤不一致。")
                saved = await self.extraction_values(run, keys)
                step = await asyncio.to_thread(
                    extraction.advance, turn.request_ref, source, saved, self.encode
                )
                if isinstance(step, extraction.Draft):
                    return EditionInput(
                        purpose="", prompt="", next_offset=None, finish_only=True
                    ).model_dump_json()
                return EditionInput(
                    purpose=step.purpose, prompt=step.prompt, next_offset=offset + 1
                ).model_dump_json()
            if turn.input.get("unit_teaching"):
                return await self.unit_input(
                    run,
                    source,
                    turn.input["message"],
                    offset,
                    prior,
                    with_outline=bool(turn.input.get("unit_outline")),
                    check_knowledge=bool(turn.input.get("knowledge_admission")),
                    check_tasks=bool(turn.input.get("task_admission")),
                    check_coverage=bool(turn.input.get("teaching_coverage")),
                    compact_review=bool(turn.input.get("compact_unit_review")),
                    keyed=bool(turn.input.get("keyed_unit_knowledge")),
                    sample_limit=int(str(turn.input["boundary_sample_limit"]))
                    if turn.input.get("boundary_sample_limit") is not None
                    else None,
                )
            groups = teaching_batches(source.nodes)
            if not groups:
                raise ValueError("教材内容缺少有出处的教学章节。")
            grouped = groups[offset]

            prior_keys = prior.split(",") if prior else []
            previous = [
                TeachingModelBatch.from_saved(await self.calls.candidate_content(run, UUID(key)))
                for key in prior_keys
            ]
            prompt = canonical_json(
                {
                    "focus": turn.input["message"],
                    "previous_tasks": [
                        t.model_dump(
                            include={
                                "key",
                                "name",
                                "task_type",
                                "knowledge_key",
                                "description",
                                "expected_output",
                                "completion_conditions",
                            }
                        )
                        for batch in previous
                        for t in batch.tasks
                    ],
                    "previous_knowledge": [
                        k.model_dump() for batch in previous for k in batch.knowledge
                    ],
                    "key_prefix": f"b{offset}_",
                    "chapters": [
                        {
                            "chapter_id": str(c),
                            "nodes": [teaching_source(n) for n in grouped[c]],
                        }
                        for c in grouped
                    ],
                }
            )
            return EditionInput(
                purpose=TEACHING.name,
                prompt=prompt,
                next_offset=offset + 1 if offset + 1 < len(groups) else None,
            ).model_dump_json()
        prompt = (
            str(turn.input["message"])
            + f"\n本批从全书第 {offset + 1} 页起，请使用全书页序编排同级顺序。"
        )
        path = dict(outline_path or {})
        prev: PageOutline | OutlineBatch | None = None
        if corrected:
            prev = PageOutline.model_validate_json(corrected)
        elif prior:
            value = await self.calls.candidate_content(run, UUID(prior.split(",")[-1]))
            prev = (
                PageReading.model_validate(value).outline(offset, prior_unit=path.get("unit"))
                if turn.input.get("review_outline")
                else OutlineBatch.model_validate(value)
            )
        if prev is not None:
            for row in prev.nodes:
                if row.kind in {"unit", "chapter", "section"}:
                    for level in ("section", "chapter", "unit"):
                        path.pop(level, None)
                        if level == row.kind:
                            break
                    path[row.kind] = row.text
            prompt += "\n前页结束时的目录层级：" + canonical_json(path)
            prompt += "\n前页末尾栏目和题目，仅供判断是否续页：" + canonical_json(
                [
                    (n.kind, n.short_title or n.text[:100])
                    for n in prev.nodes
                    if n.kind in {"group", "example", "exercise"}
                ][-3:]
            )
        return EditionInput(
            purpose=OUTLINE.name,
            prompt=prompt,
            next_offset=None,
            outline_path=path,
            review_page=bool(turn.input.get("review_outline")),
            proof_page=bool(turn.input.get("proof_outline")),
            check_page=bool(turn.input.get("source_inventory")),
        ).model_dump_json()

    @activity.defn(name="material.edition_finish")
    async def finish(
        self,
        body: str,
        keys: list[str],
        ink: list[list[list[int]]] | None = None,
        proofs: list[str] | None = None,
        initial_keys: list[str] | None = None,
        audits: list[list[str]] | None = None,
    ) -> None:
        """从本次调用读取各批候选，校验目录或提炼关系后保存草稿。"""
        run = RunInput.model_validate_json(body)
        _, turn = await self.assistant.current_input(run)
        job = EditionJob.model_validate_json(canonical_json(turn.input["edition_job"]))
        context = turn.input["edition_context"]
        assert isinstance(context, dict)
        source = (
            Edition.model_validate_json(canonical_json(context["source"]))
            if "source" in context
            else None
        )
        values = (
            await self.extraction_values(run, keys)
            if job.action == "extract" and turn.input.get("section_extraction")
            else [await self.calls.candidate_content(run, UUID(key)) for key in keys]
        )
        if job.action == "assess":
            assert source is not None and job.model_name is not None
            model_name = job.model_name
            claims = [
                claim
                for value in values
                for claim in AssessmentBatch.model_validate_json(canonical_json(value)).claims
            ]
            task_standards(
                claims,
                {
                    e.task_ref: e.assessment_requirements
                    if e.assessment_basis == "task_requirements"
                    else e.method_refs
                    for e in source.entries
                },
            )

            if turn.input.get("bind_completion") and isinstance(source.teaching, TeachingModel):
                originals = {
                    published_task_id(source.edition_id, t.key): t for t in source.teaching.tasks
                }
                claims = [bind_completion(c, originals[c.task_id]) for c in claims]

            async def save(db: AsyncConnection, actor: Ref) -> None:
                # 模型生成跨越事务；落库前重验来源，避免把草稿挂到已变化的提炼。
                fixed = await read_edition(db, source.textbook_id, source.edition_id)
                if fixed.status != "published" or fixed.revision != source.revision:
                    raise ValueError("生成期间来源提炼已变化")
                number = await db.scalar(
                    text(
                        "SELECT coalesce(max(number),0)+1 FROM evaluation.assessment_model WHERE "
                        "extraction_id=:id"
                    ),
                    {"id": source.edition_id},
                )
                model = AssessmentModel(
                    model_id=turn.request_ref,
                    extraction_id=source.edition_id,
                    name=model_name,
                    number=number,
                    revision=1,
                    status="draft",
                    created_at=datetime.now(UTC),
                    claims=claims,
                )
                await store_model(
                    db,
                    self.assistant.events,
                    self.assistant.attachments,
                    actor,
                    turn.request_ref,
                    model,
                )

            await self.assistant.finish(
                run,
                None,
                [],
                "评估标准草稿已生成，可按任务核对。",
                "completed",
                [],
                save_assessment=save,
            )
            return
        source_pages = turn.input["pages"]
        assert isinstance(source_pages, list)
        pages = [
            BookPage(
                page_id=UUID(str(p["page_id"])),
                source_id=UUID(str(p["source_id"])),
                file_id=UUID(str(p["file_id"])),
                name=str(p["original_name"]),
                index=int(str(p["file_page"])),
                printed=None,
            )
            for p in source_pages
            if isinstance(p, dict)
        ]
        book = UUID(str(turn.input["textbook_id"]))
        teaching: TeachingModel | None = None
        knowledge_admission: KnowledgeAdmission | None = None
        task_admission: TaskAdmission | None = None
        nodes = []
        reviews: list[TeachingReview] = []
        source_checks: list[SourceCheck] | None = [] if audits is not None else None
        if job.action == "extract" and turn.input.get("section_extraction"):
            assert source is not None
            draft = await asyncio.to_thread(
                extraction.advance, turn.request_ref, source, values, self.encode
            )
            if not isinstance(draft, extraction.Draft):
                raise ValueError("领域模型缺少必需步骤，未保存草稿。")
            teaching, reviews, pages = draft.model, draft.reviews, source.pages
        elif job.action == "extract":
            assert source is not None
            scopes = None
            plans: list[UnitPlan] = []
            drafts: list[UnitDraft] = []
            proposals: list[TeachingModelBatch]
            if turn.input.get("unit_teaching"):
                plans = unit_plans(source.nodes, with_outline=bool(turn.input.get("unit_outline")))
                if not plans or len(values) < plans[-1].review + 1:
                    raise ValueError("单元取证或复核结果缺失，无法保存领域模型。")
                scopes = [plan.chapters() for plan in plans]
                original_ids = {label: node for node, label in node_labels(source.nodes).items()}
                for p in plans:
                    drafts.append(
                        reviewed_draft(
                            values[p.draft],
                            values[p.review],
                            keyed=bool(turn.input.get("keyed_unit_knowledge")),
                            previous=drafts,
                        )
                    )
                proposals = [draft.resolve(original_ids) for draft in drafts]
            else:
                proposals = [TeachingModelBatch.from_saved(v) for v in values]
            try:
                teaching, reviews = assemble_teaching_draft(
                    turn.request_ref, proposals, source.nodes, scopes
                )
                if turn.input.get("knowledge_admission"):
                    if not plans:
                        raise ValueError("逐项知识提炼缺少单元来源。")
                    base = plans[-1].review + 1
                    catalogs = [
                        admission.BoundaryCatalog.read(values[base + i]) for i in range(len(plans))
                    ]
                    by_unit = [
                        admission.candidates(
                            d,
                            catalogs[i],
                            i,
                            int(str(turn.input["boundary_sample_limit"]))
                            if turn.input.get("boundary_sample_limit") is not None
                            else None,
                        )
                        for i, d in enumerate(drafts)
                    ]
                    task_start = base + len(plans) + 2 * len(admission.schedule(by_unit))
                    rounds = [
                        admission.JudgmentBatch.model_validate(v)
                        for v in values[base + len(plans) : task_start]
                    ]
                    teaching, reviews, knowledge_admission = admission.finalize(
                        turn.request_ref,
                        teaching,
                        reviews,
                        by_unit,
                        plans,
                        node_labels(source.nodes),
                        rounds,
                        catalogs,
                    )
                    if turn.input.get("task_admission"):
                        coverage_start = task_start + 2 * len(task_rules.schedule(drafts))
                        task_admission, findings = task_rules.finalize(
                            turn.request_ref,
                            teaching,
                            drafts,
                            plans,
                            node_labels(source.nodes),
                            [
                                task_rules.TaskJudgments.model_validate(v)
                                for v in values[task_start:coverage_start]
                            ],
                        )
                        reviews.extend(findings)
                        if turn.input.get("teaching_coverage"):
                            audits_by_unit = values[coverage_start:]
                            if len(audits_by_unit) != len(plans):
                                raise ValueError("单元覆盖复核未完成。")
                            labels = node_labels(source.nodes)
                            for plan, draft, data in zip(
                                plans, drafts, audits_by_unit, strict=True
                            ):
                                outline = UnitOutline.model_validate(values[plan.evidence_end])
                                points = coverage.targets(outline, draft, teaching)
                                sources = {
                                    labels[n.node_id]: n.node_id
                                    for ns in plan.chapters().values()
                                    for n in ns
                                }
                                reviews.extend(
                                    coverage.reviews(
                                        turn.request_ref,
                                        points,
                                        sources,
                                        teaching,
                                        coverage.Audit.model_validate(data),
                                    )
                                )
            except RequestError as exc:
                await self.assistant.finish(
                    run, None, [], f"提炼关系需重新核对：{exc.message}", "needs_input", []
                )
                return
            pages = source.pages
        else:
            try:
                batches: list[OutlineBatch]
                if turn.input.get("source_inventory") and (
                    not audits
                    or len(audits) != len(pages)
                    or len(values) != len(pages)
                    or not proofs
                    or any(len(pair) not in {2, 3} for pair in audits)
                ):
                    raise ValueError("逐页核对记录未覆盖本次原件。")
                if turn.input.get("review_outline"):
                    unit = None
                    reviewed: list[PageOutline] = []
                    if proofs and (
                        len(proofs) != len(values)
                        or initial_keys is None
                        or len(initial_keys) != len(values)
                    ):
                        raise ValueError("初识与校样没有覆盖同一组原页。")
                    for i, value in enumerate(values, 1):
                        outline = PageReading.model_validate(value).outline(
                            i, ink[i - 1] if ink else None, unit
                        )
                        if proofs:
                            assert initial_keys is not None
                            initial = PageOutline.model_validate(
                                await self.calls.candidate_content(run, UUID(initial_keys[i - 1]))
                            )
                            outline = reconcile_page_readings(outline, initial)
                            proof = PageProof.model_validate(
                                await self.calls.candidate_content(run, UUID(proofs[i - 1]))
                            )
                            raw_page = source_pages[i - 1]
                            assert isinstance(raw_page, dict)
                            unresolved: dict[str, str] = {}
                            outline = await corrected_outline(
                                self.assistant,
                                raw_page,
                                outline,
                                proof,
                                ink[i - 1] if ink else [],
                                unresolved,
                            )
                            if source_checks is not None:
                                source_checks.extend(
                                    unresolved_checks(
                                        turn.request_ref,
                                        i,
                                        pages[i - 1].page_id,
                                        outline,
                                        unresolved,
                                    )
                                )
                            if audits:
                                inv, report, *crop = audits[i - 1]
                                inventory = PageInventory.model_validate(
                                    await self.calls.candidate_content(run, UUID(inv))
                                )
                                comparison = PageComparison.model_validate(
                                    await self.calls.candidate_content(run, UUID(report))
                                )
                                assert source_checks is not None
                                source_checks.extend(
                                    compare_page(
                                        turn.request_ref,
                                        i,
                                        pages[i - 1].page_id,
                                        outline,
                                        inventory,
                                        comparison,
                                        CropReadings.model_validate(
                                            await self.calls.candidate_content(run, UUID(crop[0]))
                                        )
                                        if crop
                                        else CropReadings(items=[]),
                                    )
                                )
                        unit = next(
                            (n.text for n in reversed(outline.nodes) if n.kind == "unit"), unit
                        )
                        reviewed.append(outline)
                    batches = join_outline_pages(reviewed)
                elif turn.input.get("page_batch_size") == 1:
                    batches = join_outline_pages([PageOutline.model_validate(v) for v in values])
                else:
                    batches = [OutlineBatch.model_validate(v) for v in values]
                nodes, pages = assemble(
                    source.edition_id if source else turn.request_ref,
                    source.pages if source else pages,
                    batches,
                    source.nodes if source else None,
                )
                if source_checks:
                    source_checks = locate_checks(source_checks, nodes)
            except ValueError as exc:
                await self.assistant.finish(
                    run, None, [], f"原页校对未通过：{exc}", "needs_input", []
                )
                return
        result = Edition(
            edition_id=turn.request_ref,
            textbook_id=book,
            kind="extraction" if source else "tree",
            number=1,
            tree_id=source.edition_id if source else None,
            status="draft",
            revision=1,
            created_at=datetime.now(UTC),
            pages=pages,
            entries=[],
            teaching=teaching,
            knowledge_admission=knowledge_admission,
            task_admission=task_admission,
            nodes=nodes,
            reviews=reviews,
            source_checks=source_checks,
        )
        await self.assistant.finish(
            run,
            None,
            [],
            "整本草稿已保存。",
            "completed",
            [],
            edition=result,
        )
