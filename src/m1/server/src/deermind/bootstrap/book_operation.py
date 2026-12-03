"""把教材目录、教学提炼和评估标准分批送模，校验后保存到对应的草稿版本。"""

from datetime import UTC, datetime
from uuid import UUID, uuid5

from deermind.abstractions.encoding import canonical_json
from deermind.abstractions.events import FactModel, Ref
from deermind.abstractions.executions import RunInput
from deermind.foundation.ai.execution import Calls
from deermind.foundation.system.public.errors import RequestError
from deermind.infrastructure.ai.agent import Purpose
from deermind.product.materials.assistant import MaterialAssistant
from deermind.product.materials.edition_proposals import (
    TEACHING_BATCH_SIZE,
    OutlineBatch,
    TeachingModelBatch,
    assemble,
    assemble_teaching_draft,
    teaching_chapters,
)
from deermind.product.materials.editions import read_edition
from deermind.product.public.material_editions import (
    BookPage,
    Edition,
    EditionJob,
    TeachingModel,
    TeachingReview,
)
from deermind.spaces.evaluation.assessment_models import store_model
from deermind.spaces.evaluation.public import AssessmentBatch, AssessmentModel
from pydantic import BaseModel
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncConnection
from temporalio import activity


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
    )


OUTLINE = purpose("book_outline", OutlineBatch)
TEACHING = purpose("book_teaching", TeachingModelBatch, prompt_version=8, schema_version=3)


ASSESS = purpose("book_assessment", AssessmentBatch, prompt_version=2, schema_version=2)


# 单批教材输入及下批偏移；偏移单位由目录、教学或评估用途决定。
class EditionInput(FactModel):
    purpose: str
    prompt: str
    next_offset: int | None


class EditionActivities:
    """装配整本教材的取材与草稿保存步骤，供 Temporal 单独重试。"""

    def __init__(self, assistant: MaterialAssistant, calls: Calls) -> None:
        self.assistant = assistant
        self.calls = calls

    @activity.defn(name="material.edition_input")
    async def prepare(self, body: str, offset: int, prior: str | None) -> str:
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
            tasks = list({entry.task_ref: entry for entry in source.entries}.values())
            task = tasks[offset]
            if isinstance(source.teaching, TeachingModel):
                details = next(
                    (
                        t
                        for t in source.teaching.tasks
                        if uuid5(source.edition_id, "task:" + t.key) == task.task_ref.object_id
                    ),
                    None,
                )
            else:
                details = next((t for t in source.teaching or [] if t.name == task.name), None)
            return EditionInput(
                purpose=ASSESS.name,
                prompt=canonical_json(
                    {
                        "focus": turn.input["message"],
                        "task": task.model_dump(mode="json"),
                        "definition": details.model_dump(mode="json") if details else None,
                    }
                ),
                next_offset=offset + 1 if offset + 1 < len(tasks) else None,
            ).model_dump_json()
        if job.action == "extract":
            assert source is not None
            grouped = teaching_chapters(source.nodes)
            chapters = list(grouped)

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
                            "nodes": [n.model_dump(mode="json") for n in grouped[c]],
                        }
                        for c in chapters[offset : offset + TEACHING_BATCH_SIZE]
                    ],
                }
            )
            return EditionInput(
                purpose=TEACHING.name,
                prompt=prompt,
                next_offset=offset + TEACHING_BATCH_SIZE
                if offset + TEACHING_BATCH_SIZE < len(chapters)
                else None,
            ).model_dump_json()
        prompt = (
            str(turn.input["message"])
            + f"\n本批从全书第 {offset + 1} 页起，请使用全书页序编排同级顺序。"
        )
        if prior:
            prev = OutlineBatch.model_validate(
                await self.calls.candidate_content(run, UUID(prior.split(",")[-1]))
            )
            prompt += "\n上批目录与末尾节点，跨页续题可沿用父键：" + canonical_json(
                [
                    n.model_dump(mode="json", exclude={"structured_json"})
                    for i, n in enumerate(prev.nodes)
                    if n.kind in {"unit", "chapter", "section", "example", "exercise"}
                    or i >= len(prev.nodes) - 4
                ]
            )
        return EditionInput(purpose=OUTLINE.name, prompt=prompt, next_offset=None).model_dump_json()

    @activity.defn(name="material.edition_finish")
    async def finish(self, body: str, keys: list[str]) -> None:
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
        values = [await self.calls.candidate_content(run, UUID(key)) for key in keys]
        if job.action == "assess":
            assert source is not None and job.model_name is not None
            model_name = job.model_name
            claims = [
                claim
                for value in values
                for claim in AssessmentBatch.model_validate_json(canonical_json(value)).claims
            ]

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
        nodes = []
        reviews: list[TeachingReview] = []
        if job.action == "extract":
            assert source is not None
            proposals = [TeachingModelBatch.from_saved(v) for v in values]
            try:
                teaching, reviews = assemble_teaching_draft(
                    turn.request_ref, proposals, source.nodes
                )
            except RequestError as exc:
                await self.assistant.finish(
                    run, None, [], f"提炼关系需重新核对：{exc.message}", "needs_input", []
                )
                return
            pages = source.pages
        else:
            try:
                nodes, pages = assemble(
                    source.edition_id if source else turn.request_ref,
                    source.pages if source else pages,
                    [OutlineBatch.model_validate(v) for v in values],
                    source.nodes if source else None,
                )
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
            nodes=nodes,
            reviews=reviews,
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
