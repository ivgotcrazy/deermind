"""把教材业务步骤、模型适配与 Temporal 持久执行接到同一 Operation。"""

import asyncio
import base64
import os
from collections.abc import Callable, Mapping
from datetime import timedelta
from typing import Any, ClassVar, TypedDict
from uuid import UUID

from deermind.abstractions.ai.contracts import (
    FLASH_REQUEST_SECONDS,
    Budget,
    CallHandle,
    ExecutionConfig,
    ModelProfile,
    PromptCallInput,
    PurposeBinding,
)
from deermind.abstractions.encoding import canonical_json
from deermind.abstractions.events import FactModel, Ref
from deermind.abstractions.executions import RunInput
from deermind.abstractions.file_records import FileObject
from deermind.bootstrap.book_operation import (
    ANCHORS,
    ASSESS_V8,
    CHECK_QUESTION,
    EXTRACTION_LIMITS,
    EXTRACTION_PURPOSES,
    ITEM_MATCH,
    ITEM_MATCH_CHECK,
    KC_CATALOG,
    KC_JUDGE,
    LEGACY_KC_CATALOG,
    LEGACY_SOURCE_COMPARE,
    LEGACY_UNIT_PURPOSES,
    OUTLINE,
    PAGE_PROOF,
    PAGE_REVIEW,
    READ_QUESTION,
    SOURCE_COMPARE,
    SOURCE_CROPS,
    SOURCE_INVENTORY,
    TASK_JUDGE,
    TEACHING,
    UNIT_AMEND,
    UNIT_COVERAGE,
    UNIT_DRAFT,
    UNIT_EVIDENCE,
    UNIT_OUTLINE,
    UNIT_REVIEW,
    EditionActivities,
    EditionInput,
    anchor_parts,
    corrected_outline,
    read_source_page,
)
from deermind.bootstrap.model_config import model_credential, model_profile
from deermind.bootstrap.question_operation import QuestionActivities
from deermind.foundation.ai.execution import Calls
from deermind.foundation.ai.tools import Tools
from deermind.foundation.system.files.uploads import MAX_BYTES
from deermind.foundation.system.public.errors import Issue
from deermind.infrastructure.ai.agent import Purpose, build_agent
from deermind.infrastructure.ai.execution import Activities as AIActivities
from deermind.infrastructure.ai.execution import execute_ai_task
from deermind.infrastructure.files.originals import (
    page_detail_views,
    render_original_page,
    with_page_rulers,
)
from deermind.infrastructure.files.page_ink import (
    figure_contact_sheet,
    numbered_sheets,
    page_ink_boxes,
)
from deermind.product.materials.assistant import WORKFLOW, MaterialAssistant
from deermind.product.materials.edition_proposals import PageOutline
from deermind.product.materials.page_reading import PageProof, PageReading, reconcile_page_readings
from deermind.product.materials.proposals import (
    MaterialProposal,
    OriginalCoverage,
    ProposedChapter,
    ProposedContent,
)
from deermind.product.public.material_assistant import TurnOutcome
from deermind.spaces.domain.public import SourceRef
from pydantic import BaseModel
from pydantic_ai import Agent
from pydantic_ai.durable_exec.temporal import PydanticAIWorkflow
from pydantic_ai.messages import BinaryContent, UserContent
from temporalio import activity, workflow
from temporalio.common import RetryPolicy
from temporalio.exceptions import ActivityError, ApplicationError, is_cancelled_exception

PURPOSE = Purpose(
    "material_extraction",
    Ref(owner="product", type="ai_purpose", id="material_extraction", version=1),
    Ref(owner="product", type="prompt", id="material_extraction", version=7),
    Ref(owner="product", type="ai_schema", id="MaterialProposal", version=1),
    MaterialProposal,
)
_PAGE_BATCH = 4
_CONTEXT_PAGES = 2
# 这些用途只读已发布的教材内容。原页图像和学生交互沿用支持图像的模型。
_RECOVERY_UNIT_PURPOSES = (
    *EXTRACTION_PURPOSES,
    TEACHING,
    UNIT_EVIDENCE,
    UNIT_OUTLINE,
    UNIT_DRAFT,
    UNIT_AMEND,
    UNIT_REVIEW,
    KC_CATALOG,
    KC_JUDGE,
    TASK_JUDGE,
    UNIT_COVERAGE,
)


def anchor_input(run: RunInput, purpose: str, role: str, prompt: str, seq: str) -> PromptCallInput:
    """按建题步骤的真实角色选片，盲解不向模型提供角色。"""
    return PromptCallInput(
        run=run,
        step_key="anchor",
        call_key=f"anchor-{seq}",
        purpose=purpose,
        prompt_parts=anchor_parts(purpose, role),
        prompt=prompt,
        material_refs=[],
        tool_grants=[],
    )


def material_defaults() -> tuple[ModelProfile, Budget] | None:
    """教材和供题共用的模型与预算，不依赖任何业务用途。"""
    if os.environ.get("M1_MATERIAL_MODEL_ENABLED") != "true":
        return None
    return model_profile("material"), Budget(
        max_model_requests=8,
        max_tool_attempts=0,
        max_repairs=1,
        max_input_tokens=64_000,
        max_output_tokens=8192,
        max_total_tokens=320_000,
        max_input_bytes=8 * 1024**2,
        max_result_bytes=1024**2,
        finalize_reserve_seconds=15,
    )


def material_config() -> ExecutionConfig | None:
    """固定本次教材处理各用途的合同、模型与预算。"""
    defaults = material_defaults()
    if defaults is None:
        return None
    profile, budget = defaults
    teaching = model_profile("unit_teaching")
    return ExecutionConfig(
        revision="material-section-extraction-3-flash",
        purpose_bindings={
            p.name: PurposeBinding(
                contract_ref=p.contract_ref,
                prompt_ref=p.prompt_ref,
                schema_ref=p.schema_ref,
                tool_refs=[],
                profile=teaching if p in EXTRACTION_PURPOSES else profile,
                max_output_tokens=EXTRACTION_LIMITS.get(p.name, 65_536)
                if p in EXTRACTION_PURPOSES
                else None,
            )
            for p in (
                OUTLINE,
                PAGE_REVIEW,
                PAGE_PROOF,
                SOURCE_INVENTORY,
                SOURCE_COMPARE,
                SOURCE_CROPS,
                *EXTRACTION_PURPOSES,
                *ANCHORS,
                READ_QUESTION,
                CHECK_QUESTION,
            )
        },
        budget=budget,
    )


# 供模型读取的单页图像及其原件定位。
class ImagePage(FactModel):
    source: SourceRef
    name: str
    data: str
    zooms: list[str] = []
    ink: list[list[int]] = []
    figures: str | None = None


# 一批可读页、缺口和下一次取材位置，由工作流决定是否送模。
class PreparedRange(FactModel):
    pages: list[ImagePage]
    prompt: str
    gaps: list[str]
    next_offset: int | None


class _ActivityOptions(TypedDict):
    start_to_close_timeout: timedelta
    schedule_to_close_timeout: timedelta
    retry_policy: RetryPolicy


STEP_OPTIONS: _ActivityOptions = {
    "start_to_close_timeout": timedelta(seconds=40),
    "schedule_to_close_timeout": timedelta(seconds=85),
    "retry_policy": RetryPolicy(maximum_attempts=2),
}


@workflow.defn(name=WORKFLOW, sandboxed=False)
class MaterialWorkflow(PydanticAIWorkflow):
    """按页批编排教材助手和整本提炼，候选在独立步骤中保存。"""

    agent: ClassVar[Agent[CallHandle, BaseModel]]
    book_agents: ClassVar[dict[str, Agent[CallHandle, BaseModel]]]
    prior_book_agents: ClassVar[dict[str, Agent[CallHandle, BaseModel]]]

    async def parse_question(self, run: RunInput, body: str) -> None:
        key = ""
        for purpose in (READ_QUESTION, CHECK_QUESTION):
            initial = key
            parts = await workflow.execute_activity(
                "material.question_input", args=[body, key], result_type=list[str], **STEP_OPTIONS
            )
            call = PromptCallInput(
                run=run,
                step_key=purpose.name,
                call_key=purpose.name,
                purpose=purpose.name,
                prompt_parts=["instructions"],
                prompt=parts[0],
                material_refs=[run.input_ref],
                tool_grants=[],
            )
            key = str(
                await execute_ai_task(
                    self.book_agents[purpose.name],
                    call,
                    user_content=[
                        parts[0],
                        *(
                            BinaryContent(data=base64.b64decode(data), media_type="image/jpeg")
                            for data in parts[1:]
                        ),
                    ],
                )
            )
        await workflow.execute_activity(
            "material.question_finish", args=[body, key, initial], **STEP_OPTIONS
        )

    async def match_course_item(self, run: RunInput, body: str) -> None:
        prompts = await workflow.execute_activity(
            "material.item_match_prompts", body, result_type=list[str], **STEP_OPTIONS
        )
        keys: list[str] = []
        checks: list[list[str]] = []
        for index, prompt in enumerate(prompts):
            call = PromptCallInput(
                run=run,
                step_key="match",
                call_key=f"tasks-{index}",
                purpose=ITEM_MATCH.name,
                prompt_parts=["instructions"],
                prompt=prompt,
                material_refs=[],
                tool_grants=[],
            )
            key = await self.checked_match_call(
                body, call, "material.item_match_validate", [body, index]
            )
            keys.append(key)
            targets = await workflow.execute_activity(
                "material.item_target_prompts",
                args=[body, index, key],
                result_type=list[str],
                **STEP_OPTIONS,
            )
            parts: list[str] = []
            for part_no, target in enumerate(targets):
                audit = call.model_copy(
                    update={
                        "purpose": ITEM_MATCH_CHECK.name,
                        "call_key": f"outputs-{index}-{part_no}",
                        "prompt": target,
                    }
                )
                parts.append(
                    await self.checked_match_call(
                        body, audit, "material.item_target_validate", [body, index, key, part_no]
                    )
                )
            checks.append(parts)
        await workflow.execute_activity(
            "material.item_target_save", args=[body, keys, checks], **STEP_OPTIONS
        )

    async def checked_match_call(
        self, body: str, call: PromptCallInput, validator: str, args: list[Any]
    ) -> str:
        """仅修正缺失或无法定位的回执，匹配为空是可持久化的有效结果。"""
        verdict = ""
        for attempt in range(2):
            key = str(await execute_ai_task(self.book_agents[call.purpose], call))
            verdict = await workflow.execute_activity(
                validator, args=[*args, key], result_type=str, **STEP_OPTIONS
            )
            if verdict in {"matched", "empty", "valid"}:
                return key
            if attempt == 0:
                call = call.model_copy(
                    update={
                        "call_key": call.call_key + "-repair",
                        "prompt": call.prompt
                        + "\n请修正以下回执问题，并逐字引用给出的文本。"
                        + verdict,
                    }
                )
        await workflow.execute_activity(
            "material.item_match_error", args=[body, verdict], **STEP_OPTIONS
        )
        raise ApplicationError("配题核验未通过", non_retryable=True)

    @workflow.run
    async def run(self, body: str) -> str:
        """按已受理输入选择整本或按页流程，缺口交由收尾步骤处理。"""
        run = RunInput.model_validate_json(body)
        candidates: list[UUID] = []
        page_regions: list[list[list[int]]] = []
        proof_keys: list[str] = []
        initial_keys: list[str] = []
        audits: list[list[str]] = []
        shown: list[SourceRef] = []
        gaps: list[str] = []
        offset = 0
        corrected: str | None = None
        outline_path: dict[str, str] | None = None
        try:
            await workflow.execute_activity("runtime.execution_started", body, **STEP_OPTIONS)
            if run.implementation_ref.id == "product.build_anchors":
                key = ""
                while True:
                    todo = await workflow.execute_activity(
                        "material.anchor_next",
                        args=[body, key],
                        result_type=list[str],
                        **STEP_OPTIONS,
                    )
                    if not todo:
                        return run.input_ref.id
                    purpose, role, prompt, seq = todo
                    request = anchor_input(run, purpose, role, prompt, seq)
                    key = str(await execute_ai_task(self.book_agents[purpose], request))
            if run.implementation_ref.id == "product.parse_textbook_item":
                await self.parse_question(run, body)
                return run.input_ref.id
            if (
                run.implementation_ref.id == "product.match_course_item"
                and run.implementation_ref.version == 3
            ):
                await self.match_course_item(run, body)
                return run.input_ref.id
            if run.implementation_ref.id == "product.match_course_item":
                texts = await workflow.execute_activity(
                    "material.item_match_prompts", body, result_type=list[str], **STEP_OPTIONS
                )
                audit = workflow.patched("item-match-independent-review-v2")
                reviews: list[str] = []
                review_texts: list[str] = (
                    await workflow.execute_activity(
                        "material.item_match_prompts",
                        args=[body, True],
                        result_type=list[str],
                        **STEP_OPTIONS,
                    )
                    if audit
                    else []
                )
                for index, prompt in enumerate(texts):
                    call = PromptCallInput(
                        run=run,
                        step_key="match",
                        call_key=f"tasks-{index}",
                        purpose=ITEM_MATCH.name,
                        prompt_parts=["instructions"],
                        prompt=prompt,
                        material_refs=[],
                        tool_grants=[],
                    )
                    key = await execute_ai_task(self.book_agents[ITEM_MATCH.name], call)
                    candidates.append(key)
                    if audit:
                        for phase in ("extract", "review"):
                            if phase == "review":
                                call = call.model_copy(
                                    update={
                                        "call_key": f"review-{index}",
                                        "prompt": review_texts[index],
                                    }
                                )
                                key = await execute_ai_task(self.book_agents[ITEM_MATCH.name], call)
                            verdict = await workflow.execute_activity(
                                "material.item_match_validate",
                                args=[body, index, str(key)],
                                result_type=str,
                                **STEP_OPTIONS,
                            )
                            if verdict not in {"matched", "empty"}:
                                fix = call.model_copy(
                                    update={
                                        "call_key": call.call_key + "-repair",
                                        "prompt": call.prompt
                                        + "\n程序发现："
                                        + verdict
                                        + " 请逐一更正并返回完整结果。",
                                    }
                                )
                                key = await execute_ai_task(self.book_agents[ITEM_MATCH.name], fix)
                                verdict = await workflow.execute_activity(
                                    "material.item_match_validate",
                                    args=[body, index, str(key)],
                                    result_type=str,
                                    **STEP_OPTIONS,
                                )
                                if verdict not in {"matched", "empty"}:
                                    await workflow.execute_activity(
                                        "material.item_match_error",
                                        args=[body, verdict],
                                        **STEP_OPTIONS,
                                    )
                                    raise ApplicationError("配题核验未通过", non_retryable=True)
                            if phase == "extract":
                                candidates[-1] = key
                                if verdict == "empty":
                                    reviews.append("")
                                    break
                            else:
                                reviews.append(str(key))
                await workflow.execute_activity(
                    "material.item_match_save",
                    args=[body, [str(k) for k in candidates], reviews]
                    if audit
                    else [body, [str(k) for k in candidates]],
                    **STEP_OPTIONS,
                )
                return run.input_ref.id
            # 按页批逐段抽取，直到取完或出现阻断性缺失。
            while True:
                variant = ""
                if workflow.patched("material-book-editions"):
                    prior = str(candidates[-1]) if candidates else None
                    if candidates and workflow.patched("material-whole-book-task-catalog"):
                        prior = ",".join(map(str, candidates))
                    variant = await workflow.execute_activity(
                        "material.edition_input",
                        args=[body, offset, prior, outline_path, corrected]
                        if workflow.patched("material-final-outline-context")
                        else [body, offset, prior, outline_path]
                        if workflow.patched("material-outline-path")
                        else [body, offset, prior],
                        result_type=str,
                        **STEP_OPTIONS,
                    )
                mode = EditionInput.model_validate_json(variant) if variant else None
                if mode is not None:
                    if mode.finish_only:
                        break
                    outline_path = mode.outline_path
                if mode and mode.purpose in {
                    TEACHING.name,
                    ASSESS_V8.name,
                    *(p.name for p in EXTRACTION_PURPOSES),
                    UNIT_EVIDENCE.name,
                    UNIT_OUTLINE.name,
                    UNIT_DRAFT.name,
                    UNIT_AMEND.name,
                    UNIT_REVIEW.name,
                    KC_CATALOG.name,
                    KC_JUDGE.name,
                    TASK_JUDGE.name,
                    UNIT_COVERAGE.name,
                }:
                    request = PromptCallInput(
                        run=run,
                        step_key="parse",
                        call_key=f"section-{offset}",
                        purpose=mode.purpose,
                        prompt_parts=["instructions"],
                        prompt=mode.prompt,
                        material_refs=[],
                        tool_grants=[],
                    )
                    agent = self.book_agents[mode.purpose]
                    try:
                        candidate = await execute_ai_task(
                            agent, request, prior_schemas=self.prior_book_agents
                        )
                    except ActivityError as error:
                        if mode.purpose != "book_understanding_overlap" or is_cancelled_exception(
                            error
                        ):
                            raise
                        workflow.logger.warning(
                            "理解去重未完成，保留本项理解要求：%s", type(error.cause).__name__
                        )
                        candidate = UUID(int=0)
                    # 新请求附带当前任务的判据合同。旧历史无此内容，沿用原调用序列。
                    if mode.claim_check:
                        first = await workflow.execute_activity(
                            "material.outline_candidate",
                            args=[body, str(candidate)],
                            result_type=str,
                            **STEP_OPTIONS,
                        )
                        if not mode.claim_check.accepts(first):
                            # 只补问一次，沿用执行预算。最终仍须逐条通过整批发布校验。
                            retry = request.model_copy(
                                update={
                                    "call_key": f"section-{offset}-claim-repair",
                                    "prompt": mode.prompt
                                    + "\n上次输出的任务或评价方面不符。"
                                    + mode.claim_check.instruction(),
                                }
                            )
                            candidate = await execute_ai_task(agent, retry)
                    candidates.append(candidate)
                    if mode.next_offset is None:
                        break
                    offset = mode.next_offset
                    continue
                packed = await workflow.execute_activity(
                    "material.render_pages", args=[body, offset], result_type=str, **STEP_OPTIONS
                )
                selection = PreparedRange.model_validate_json(packed)
                gaps.extend(selection.gaps)
                if selection.pages and not selection.gaps:
                    # 本批有可读页面且无缺失问题，才提交模型解析。
                    prompt = mode.prompt if mode else selection.prompt
                    contents: list[UserContent] = [prompt]
                    for position, page in enumerate(selection.pages, offset + 1):
                        contents.extend(
                            [
                                (f"全书页序 {position}\n" if mode else "")
                                + f"{page.name}\n{page.source.model_dump_json()}",
                                BinaryContent(
                                    data=base64.b64decode(page.data), media_type="image/jpeg"
                                ),
                            ]
                        )
                        for label, data in zip(
                            ("左上", "右上", "左下", "右下"), page.zooms, strict=False
                        ):
                            contents.extend(
                                [
                                    f"同页{label}局部，只用于辨读细节，不是另一页。",
                                    BinaryContent(
                                        data=base64.b64decode(data), media_type="image/jpeg"
                                    ),
                                ]
                            )
                    page_call = PromptCallInput(
                        run=run,
                        step_key="parse",
                        call_key=f"pages-{offset}",
                        purpose=mode.purpose if mode else PURPOSE.name,
                        prompt_parts=["instructions"],
                        prompt=prompt,
                        material_refs=[
                            Ref(owner="product", type="material_page", id=p.source.source_id)
                            for p in selection.pages
                        ],
                        tool_grants=[],
                    )
                    inventory_id = None
                    checklist = ""
                    if mode and mode.check_page:
                        inventory_prompt = f"独立核对第 {offset + 1} 张原页。请逐项列出原页事实。"
                        inventory_id = await execute_ai_task(
                            self.book_agents[SOURCE_INVENTORY.name],
                            page_call.model_copy(
                                update={
                                    "call_key": f"inventory-{offset}",
                                    "purpose": SOURCE_INVENTORY.name,
                                    "prompt": inventory_prompt,
                                }
                            ),
                            user_content=[inventory_prompt, *contents[1:]],
                        )
                        checklist = await workflow.execute_activity(
                            "material.outline_candidate",
                            args=[body, str(inventory_id)],
                            result_type=str,
                            **STEP_OPTIONS,
                        )
                    candidate = await execute_ai_task(
                        self.book_agents[mode.purpose] if mode else self.agent,
                        page_call,
                        user_content=contents,
                    )
                    if mode and mode.review_page:
                        initial_keys.append(str(candidate))
                        draft = await workflow.execute_activity(
                            "material.outline_candidate",
                            args=[body, str(candidate)],
                            result_type=str,
                            **STEP_OPTIONS,
                        )
                        review = prompt + "\n待校对的初识候选（可能有错漏）：\n" + draft
                        regions = selection.pages[0].ink
                        page_regions.append(regions)
                        review += (
                            "\n程序实测的连通图形边界（整页千分坐标，可能含标题和边框）："
                            + canonical_json(regions)
                        )
                        review_content: list[UserContent] = [review, *contents[1:]]
                        figures = selection.pages[0].figures
                        if figures:
                            review_content.extend(
                                [
                                    "同页实测局部原图索引。V编号可直接用作 figure_ref。",
                                    BinaryContent(
                                        data=base64.b64decode(figures), media_type="image/jpeg"
                                    ),
                                ]
                            )
                        candidate = await execute_ai_task(
                            self.book_agents[PAGE_REVIEW.name],
                            page_call.model_copy(
                                update={
                                    "call_key": f"review-{offset}",
                                    "purpose": PAGE_REVIEW.name,
                                    "prompt": review,
                                }
                            ),
                            user_content=review_content,
                        )
                        if mode.proof_page:
                            resolved, *crops = await workflow.execute_activity(
                                "material.proof_sheet",
                                args=[
                                    body,
                                    offset,
                                    str(candidate),
                                    regions,
                                    (outline_path or {}).get("unit"),
                                    draft,
                                ],
                                result_type=list[str],
                                **STEP_OPTIONS,
                            )
                            proof_prompt = (
                                prompt
                                + "\n初识抄本：\n"
                                + draft
                                + "\n待验收的实际节点与裁图范围：\n"
                                + resolved
                            )
                            if checklist:
                                proof_prompt += (
                                    "\n独立原页清单。补回可确认的漏写条件。逐一比较 figure_box 和"
                                    "对应裁图，结合原页修正遗漏起始图、箭头或标注的 "
                                    "complete_box。\n" + checklist
                                )
                            proof_content: list[UserContent] = [proof_prompt, *contents[1:]]
                            if any(crops):
                                proof_content.extend(
                                    [
                                        "实际将显示给读者的各节点裁图；编号对应节点键。",
                                        *(
                                            BinaryContent(
                                                data=base64.b64decode(img), media_type="image/jpeg"
                                            )
                                            for img in crops
                                            if img
                                        ),
                                    ]
                                )
                            proof_id = await execute_ai_task(
                                self.book_agents[PAGE_PROOF.name],
                                page_call.model_copy(
                                    update={
                                        "call_key": f"proof-{offset}",
                                        "purpose": PAGE_PROOF.name,
                                        "prompt": proof_prompt,
                                    }
                                ),
                                user_content=proof_content,
                            )
                            proof_keys.append(str(proof_id))
                            if inventory_id:
                                final, *images = await workflow.execute_activity(
                                    "material.proof_sheet",
                                    args=[
                                        body,
                                        offset,
                                        str(candidate),
                                        regions,
                                        (outline_path or {}).get("unit"),
                                        draft,
                                        str(proof_id),
                                    ],
                                    result_type=list[str],
                                    **STEP_OPTIONS,
                                )
                                corrected = final
                                compare_prompt = (
                                    "原页清单（items 顺序从 1 编号）：\n"
                                    + checklist
                                    + "\n最终实际节点：\n"
                                    + final
                                )
                                crop_id = None
                                if any(images) and workflow.patched(
                                    "book-check-independent-crop-reading"
                                ):
                                    # 单页共用一次盲读，只给已保存的裁图，以免模型照抄题干补全缺图。
                                    crop_prompt = "按编号记录每张小图中实际可读的图形和文字。"
                                    crop_id = await execute_ai_task(
                                        self.book_agents[SOURCE_CROPS.name],
                                        page_call.model_copy(
                                            update={
                                                "call_key": f"crops-{offset}",
                                                "purpose": SOURCE_CROPS.name,
                                                "prompt": crop_prompt,
                                            }
                                        ),
                                        user_content=[
                                            crop_prompt,
                                            *(
                                                BinaryContent(
                                                    data=base64.b64decode(img),
                                                    media_type="image/jpeg",
                                                )
                                                for img in images
                                                if img
                                            ),
                                        ],
                                    )
                                    crop_reading = await workflow.execute_activity(
                                        "material.outline_candidate",
                                        args=[body, str(crop_id)],
                                        result_type=str,
                                        **STEP_OPTIONS,
                                    )
                                    compare_prompt += (
                                        "\n仅看编号裁图时独立读到的内容：\n" + crop_reading
                                    )
                                matches = await execute_ai_task(
                                    self.book_agents[SOURCE_COMPARE.name],
                                    page_call.model_copy(
                                        update={
                                            "call_key": f"compare-{offset}",
                                            "purpose": SOURCE_COMPARE.name,
                                            "prompt": compare_prompt,
                                        }
                                    ),
                                    prior_schemas=self.prior_book_agents,
                                    user_content=[
                                        compare_prompt,
                                        *contents[1:],
                                        "下列编号图是草稿的真实裁图。",
                                        *(
                                            BinaryContent(
                                                data=base64.b64decode(img), media_type="image/jpeg"
                                            )
                                            for img in images
                                            if img
                                        ),
                                    ],
                                )
                                audits.append(
                                    [
                                        str(inventory_id),
                                        str(matches),
                                        *([str(crop_id)] if crop_id else []),
                                    ]
                                )
                    candidates.append(candidate)
                    shown.extend(page.source for page in selection.pages)
                if selection.next_offset is None or selection.gaps:
                    # 已到末尾，或本批出现问题，停止翻页。
                    break
                offset = selection.next_offset
            if mode and not gaps:
                await workflow.execute_activity(
                    "material.edition_finish",
                    args=[
                        body,
                        [str(key) for key in candidates],
                        page_regions,
                        proof_keys,
                        initial_keys,
                        *([audits] if audits else []),
                    ]
                    if proof_keys
                    else [body, [str(key) for key in candidates], page_regions]
                    if page_regions
                    else [body, [str(key) for key in candidates]],
                    **STEP_OPTIONS,
                )
                return run.input_ref.id
            await workflow.execute_activity(
                "material.finish",
                args=[
                    body,
                    [str(candidate) for candidate in candidates],
                    canonical_json([item.model_dump(mode="json") for item in shown]),
                    gaps,
                ],
                **STEP_OPTIONS,
            )
            return run.input_ref.id
        except ActivityError:
            # 活动失败：落失败回执后转不可重试应用错误。
            await workflow.execute_activity(
                "runtime.execution_failed", args=[body, "MATERIAL_ASSISTANT_FAILED"], **STEP_OPTIONS
            )
            raise ApplicationError("Material assistant failed", non_retryable=True) from None


class MaterialActivities:
    """把原件核验与图像渲染放在 Activity 中，供工作流按批重放。"""

    def __init__(self, service: MaterialAssistant, calls: Calls) -> None:
        self.service = service
        self.calls = calls

    @activity.defn(name="material.anchor_next")
    async def anchor_next(self, body: str, key: str) -> list[str]:
        run = RunInput.model_validate_json(body)
        raw = canonical_json(await self.calls.candidate_content(run, UUID(key))) if key else ""
        return await self.service.anchors.advance(run, key, raw)

    @activity.defn(name="material.proof_sheet")
    async def proof_sheet(
        self,
        body: str,
        offset: int,
        candidate: str,
        regions: list[list[int]],
        unit: str | None,
        initial: str,
        proof_ref: str | None = None,
    ) -> list[str]:
        """将当前候选真正会展示的裁图交给校样检查；这一步只读原件和本次候选。"""
        run = RunInput.model_validate_json(body)
        _, turn = await self.service.current_input(run)
        pages = turn.input["pages"]
        assert isinstance(pages, list)
        page = pages[offset]
        assert isinstance(page, dict)
        reading = PageReading.model_validate(
            await self.calls.candidate_content(run, UUID(candidate))
        )
        outline = reconcile_page_readings(
            reading.outline(offset + 1, regions, unit), PageOutline.model_validate_json(initial)
        )
        if proof_ref:
            proof = PageProof.model_validate(
                await self.calls.candidate_content(run, UUID(proof_ref))
            )
            outline = await corrected_outline(self.service, page, outline, proof, regions)
        selected = [(n.key, n.source_box) for n in outline.nodes if n.source_box]
        output = [outline.model_dump_json(exclude_none=True)]
        if selected:
            source = await read_source_page(self.service, page)
            sheets = await asyncio.to_thread(numbered_sheets, source, selected)
            output.extend(base64.b64encode(sheet).decode() for sheet in sheets)
        if len(output) == 1:
            output.append("")
        return output

    @activity.defn(name="material.render_pages")
    async def render(self, body: str, offset: int) -> str:
        """校验原件和选定页后渲染本批，缺失信息随页面一起返回。"""
        run = RunInput.model_validate_json(body)
        _work, turn = await self.service.current_input(run)
        pages = turn.input["pages"]
        problems = turn.input["gaps"]
        assert isinstance(pages, list) and isinstance(problems, list)
        gaps = [str(problem) for problem in problems]
        rendered: list[ImagePage] = []
        batch_size = int(str(turn.input.get("page_batch_size", _PAGE_BATCH)))
        if not gaps:
            # 尚无缺失问题时，逐页校验原件并渲染为图片。
            overlap = _CONTEXT_PAGES if turn.input.get("neighbor_pages") else 0
            start = max(0, offset - overlap)
            stop = offset + batch_size
            for position, value in enumerate(pages[start : stop + overlap], start):
                assert isinstance(value, dict)
                index = value["file_page"]
                assert isinstance(index, int)
                file = await self.service.materials.uploads.registry.by_id(
                    UUID(str(value["file_id"]))
                )
                if (
                    file is None
                    or file.category != "original"
                    or file.sha256 != value["sha256"]
                    or file.media_type not in MAX_BYTES
                ):
                    # 原件缺失、类型不符、摘要不符或格式不支持，记问题并中止本批。
                    gaps.append(f"{value['original_name']} 第 {index} 页的原件缺失。")
                    break

                try:
                    image = await asyncio.to_thread(self._render_one, file, index)
                    zooms: list[str] = []
                    regions: list[list[int]] = []
                    figures = None
                    if turn.input.get("page_batch_size") == 1:
                        if turn.input.get("review_outline"):
                            regions = await asyncio.to_thread(page_ink_boxes, image)
                            sheet = await asyncio.to_thread(figure_contact_sheet, image, regions)
                            if sheet:
                                figures = base64.b64encode(sheet).decode()
                        details = await asyncio.to_thread(page_detail_views, image)
                        zooms = [base64.b64encode(view).decode() for view in details]
                        image = await asyncio.to_thread(with_page_rulers, image)
                except (OSError, ValueError, RuntimeError):
                    # 页面渲染失败，记问题并中止本批。
                    gaps.append(f"{value['original_name']} 第 {index} 页无法读取。")
                    break
                rendered.append(
                    ImagePage(
                        ink=regions,
                        figures=figures,
                        source=SourceRef.model_validate(
                            {
                                "source_id": str(value["page_id"]),
                                "owner": "product",
                                "ref": {
                                    "type": "file",
                                    "file_id": file.file_id,
                                    "sha256": file.sha256,
                                },
                                "file_page": index,
                                "printed_page": None,
                                "region": None,
                            }
                        ),
                        name=("本批负责页 " if offset <= position < stop else "相邻对照页 ")
                        + str(value["original_name"]),
                        data=base64.b64encode(image).decode(),
                        zooms=zooms,
                    )
                )
        previous = await self.service.previous_context(turn)
        prompt = str(turn.input["message"])
        if turn.input.get("focus_candidate"):
            prompt += f"\n定点修正候选 {turn.input['focus_candidate']}。用 replaces 指定它。"
        if previous:
            state = turn.input.get("previous_batch_state")
            if turn.input.get("focus_candidate"):
                prompt += (
                    "\n只修订所选项，解法附父题。preserved_items 仅列出其他项的标题；"
                    "这些项原样保留，不复查、不报告缺失。所选原文：\n"
                )
            elif state is None:
                # v1 已受理任务恢复时沿用原输入。
                prompt += (
                    "\n以下是所引用的上一批候选，只用于核对本次请求。"
                    "请保留与这条修正无关的原有内容，交付修正后的完整候选。\n"
                )
            else:
                prompt += f"\n所引用的上一批候选（受理时 decision_state={state}）：\n"
            prompt += previous
        return PreparedRange(
            pages=rendered,
            prompt=prompt,
            gaps=gaps,
            next_offset=offset + batch_size if offset + batch_size < len(pages) else None,
        ).model_dump_json()

    def _render_one(self, file: FileObject, index: int) -> bytes:
        with self.service.materials.open_file(
            file.bytes_ref(), MAX_BYTES[file.media_type]
        ) as source:
            return render_original_page(source, file.media_type, index)

    @activity.defn(name="material.finish")
    async def finish(self, body: str, keys: list[str], sources: str, gaps: list[str]) -> None:
        """按本次执行的原页定位合并候选，保存业务回复和处理状态。"""
        run = RunInput.model_validate_json(body)
        from pydantic import TypeAdapter

        selected = TypeAdapter(list[SourceRef]).validate_json(sources)
        values = [
            MaterialProposal.model_validate(await self.calls.candidate_content(run, UUID(key)))
            for key in keys
        ]
        page_count = len(selected)
        selected = list({page.source_id: page for page in selected}.values())
        proposal = (
            merge_proposals(values, selected, neighbors=page_count != len(selected))
            if values and not gaps
            else None
        )
        # 无缺失、且提案不处于待补充状态时，本轮才可标记完成。
        can_complete = not gaps and (proposal is None or proposal.outcome != "needs_input")
        outcome: TurnOutcome = "completed" if can_complete else "needs_input"
        reply = "\n".join(
            [
                *(gaps or []),
                *([proposal.reply, *proposal.questions] if proposal else []),
            ]
        )
        await self.service.finish(
            run,
            proposal,
            selected,
            reply,
            outcome,
            [Issue(code="source_unavailable", path="/selection", message=gap) for gap in gaps],
        )


def merge_proposals(
    proposals: list[MaterialProposal], shown: list[SourceRef], *, neighbors: bool = False
) -> MaterialProposal:
    """各页段使用自己的局部键，程序为合并后的提案消除键冲突。"""
    changes: list[ProposedContent] = []
    retire: list[str] = []
    chapters: list[ProposedChapter] = []
    coverage: list[OriginalCoverage] = []
    issues: list[str] = []
    questions: list[str] = []
    positions = {item.source_id: index for index, item in enumerate(shown)}
    preceding_sections: dict[str, str] = {}
    # 逐段合并候选，把各段局部键改写为全局唯一编号。
    for index, proposal in enumerate(proposals, 1):
        start = (index - 1) * _PAGE_BATCH
        stop = start + _PAGE_BATCH
        overlap = _CONTEXT_PAGES if neighbors else 0
        proposal = proposal.bind_sources(shown[max(0, start - overlap) : stop + overlap])

        roots = {
            item.local_key
            for item in proposal.changes
            if not item.parent_key
            and start <= min(positions[r.source_id] for r in item.content.source_refs) < stop
        }
        included = [
            item for item in proposal.changes if (item.parent_key or item.local_key) in roots
        ]
        keys = {item.local_key: f"{index}:{order}" for order, item in enumerate(proposal.changes)}
        sections = {
            item.local_key: f"{index}:{order}"
            for order, item in enumerate(proposal.catalog_changes)
        }
        current_sections: dict[str, str] = {}
        for chapter in proposal.catalog_changes:
            if chapter.local_key not in {item.chapter_key for item in included} and not any(
                start <= positions[page] < stop for page in chapter.source_ids
            ):
                continue
            # 同名且共享原页的相邻目录项表示同一章节。仅同名不合并。
            prior_key = preceding_sections.get(chapter.name)
            prior = next((c for c in chapters if c.local_key == prior_key), None)
            if prior and set(prior.source_ids).intersection(chapter.source_ids):
                sections[chapter.local_key] = prior.local_key
                prior.source_ids.extend(p for p in chapter.source_ids if p not in prior.source_ids)
            else:
                chapters.append(
                    chapter.model_copy(deep=True, update={"local_key": sections[chapter.local_key]})
                )
            current_sections[chapter.name] = sections[chapter.local_key]
        preceding_sections = current_sections
        changes.extend(
            item.model_copy(
                update={
                    "local_key": keys[item.local_key],
                    "chapter_key": sections[item.chapter_key],
                    # 有父级编号时一并改写为全局键，无父级保持空。
                    "parent_key": keys[item.parent_key] if item.parent_key else None,
                }
            )
            for item in included
        )
        coverage.extend(
            item for item in proposal.coverage if start <= positions[item.source_id] < stop
        )
        retire.extend(proposal.retire)
        issues.extend(proposal.issues)
        questions.extend(proposal.questions)
    return MaterialProposal(
        # 有待补充问题记 needs_input；有实际改动记 proposal；否则仅回复记 reply。
        outcome="needs_input"
        if questions
        else "proposal"
        if changes or chapters or retire
        else "reply",
        reply="\n".join(item.reply for item in proposals),
        changes=changes,
        # 退役项按出现顺序去重。
        retire=list(dict.fromkeys(retire)),
        catalog_changes=chapters,
        coverage=coverage,
        issues=issues,
        questions=questions,
    )


def material_activities(
    service: MaterialAssistant, calls: Calls, schemas: Mapping[str, type[BaseModel]]
) -> list[Callable[..., Any]]:
    """旧 Agent 只服务已经冻结的执行。新受理的允许清单由 material_config 提供。"""
    tools = Tools(calls, [])
    MaterialWorkflow.agent = build_agent(
        PURPOSE,
        calls,
        tools,
        model_credential,
    )
    MaterialWorkflow.book_agents = {
        p.name: build_agent(
            p,
            calls,
            tools,
            model_credential,
            agent_name=f"{p.name}_v3"
            if p in (SOURCE_COMPARE, KC_CATALOG, UNIT_DRAFT, UNIT_REVIEW, UNIT_AMEND)
            else None,
            request_timeout=FLASH_REQUEST_SECONDS
            if p
            in (
                *_RECOVERY_UNIT_PURPOSES,
                *ANCHORS,
                ITEM_MATCH,
                ITEM_MATCH_CHECK,
                READ_QUESTION,
                CHECK_QUESTION,
            )
            else 90,
            allow_repeated_closers=p
            in (
                OUTLINE,
                PAGE_REVIEW,
                PAGE_PROOF,
                SOURCE_INVENTORY,
                SOURCE_COMPARE,
                SOURCE_CROPS,
                KC_CATALOG,
            ),
        )
        for p in (
            OUTLINE,
            PAGE_REVIEW,
            PAGE_PROOF,
            SOURCE_INVENTORY,
            SOURCE_COMPARE,
            SOURCE_CROPS,
            *_RECOVERY_UNIT_PURPOSES,
            *ANCHORS,
            ITEM_MATCH,
            ITEM_MATCH_CHECK,
            READ_QUESTION,
            CHECK_QUESTION,
            ASSESS_V8,
        )
    }
    prior = (LEGACY_SOURCE_COMPARE, LEGACY_KC_CATALOG, *LEGACY_UNIT_PURPOSES)
    MaterialWorkflow.prior_book_agents = {
        p.schema_ref.model_dump_json(): build_agent(
            p,
            calls,
            tools,
            model_credential,
            request_timeout=FLASH_REQUEST_SECONDS,
            allow_repeated_closers=p in (LEGACY_SOURCE_COMPARE, LEGACY_KC_CATALOG),
        )
        for p in prior
    }
    MaterialWorkflow.__pydantic_ai_agents__ = [
        MaterialWorkflow.agent,
        *MaterialWorkflow.book_agents.values(),
        *MaterialWorkflow.prior_book_agents.values(),
    ]
    ai = AIActivities(
        calls,
        {
            p.schema_ref.model_dump_json(): p.output
            for p in (
                PURPOSE,
                OUTLINE,
                PAGE_REVIEW,
                PAGE_PROOF,
                SOURCE_INVENTORY,
                SOURCE_COMPARE,
                SOURCE_CROPS,
                *_RECOVERY_UNIT_PURPOSES,
                *ANCHORS,
                ITEM_MATCH,
                ITEM_MATCH_CHECK,
                READ_QUESTION,
                CHECK_QUESTION,
                ASSESS_V8,
                *prior,
            )
        }
        | dict(schemas),
    )
    questions = QuestionActivities(service, calls)
    editions = EditionActivities(service, calls)
    activity_service = MaterialActivities(service, calls)
    return [
        ai.prepare,
        ai.save,
        ai.fail,
        questions.prepare,
        questions.finish,
        activity_service.render,
        activity_service.anchor_next,
        activity_service.proof_sheet,
        activity_service.finish,
        editions.prepare,
        editions.outline_candidate,
        editions.finish,
    ]
