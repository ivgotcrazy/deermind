"""教材原题的双轮读取，凭不可变原件裁图，并原子提交新题版和执行结果。"""

import asyncio
from base64 import b64decode, b64encode
from uuid import UUID

from deermind.abstractions.encoding import canonical_json
from deermind.abstractions.executions import RunInput
from deermind.foundation.ai.execution import Calls
from deermind.foundation.system.executions import commands, store
from deermind.foundation.system.files.uploads import MAX_BYTES
from deermind.infrastructure.files.originals import (
    question_crop,
    render_original_page,
    touches_crop_edge,
    with_page_rulers,
)
from deermind.product.materials.assistant import MaterialAssistant
from deermind.product.materials.question_reading import (
    QuestionOutcome,
    QuestionReading,
    assemble,
    lecture_only,
    review_changes,
)
from deermind.spaces.domain.item_bank.public import (
    BankItemContent,
    BankItemView,
    TextbookClip,
    TextbookOrigin,
)
from sqlalchemy import text
from temporalio import activity


class QuestionActivities:
    def __init__(self, service: MaterialAssistant, calls: Calls) -> None:
        self.service = service
        self.calls = calls

    async def load(self, run: RunInput) -> tuple[BankItemView, list[bytes]]:
        service = self.service
        async with service.engine.begin() as db:
            work = await store.active(db, service.registry, run, "step")
            item = await service.materials.domain.bank.read_for_parse(
                db, work.scope_id, UUID(run.input_ref.id)
            )
            if not item.can_reparse or item.revision != run.input_ref.revision:
                raise ValueError("题目已变化或不允许重新解析。")
            origin = item.content.source
            assert isinstance(origin, TextbookOrigin)
            book = await db.scalar(
                text("select textbook_id from product.material_edition where edition_id=:id"),
                {"id": origin.tree_id},
            )
        pages = {page.page_id: page for page in await service.editions.pages(book)}
        images: list[bytes] = []
        for page_id in origin.page_ids:
            page = pages[page_id]
            file = await service.materials.uploads.registry.by_id(page.file_id)
            if not file:
                raise ValueError("教材原件不可用。")
            with service.materials.open_file(
                file.bytes_ref(), MAX_BYTES[file.media_type]
            ) as stream:
                images.append(
                    await asyncio.to_thread(
                        render_original_page, stream, file.media_type, page.index
                    )
                )
        return item, images

    async def reading(self, run: RunInput, key: str) -> QuestionOutcome:
        return QuestionOutcome.model_validate(await self.calls.candidate_content(run, UUID(key)))

    @activity.defn(name="material.question_input")
    async def prepare(self, raw: str, prior: str) -> list[str]:
        run = RunInput.model_validate_json(raw)
        item, images = await self.load(run)
        draft = await self.reading(run, prior) if prior else None
        return await question_payload(item, images, draft)

    @activity.defn(name="material.question_finish")
    async def finish(self, raw: str, key: str, initial: str) -> None:
        run = RunInput.model_validate_json(raw)
        service = self.service
        async with service.engine.connect() as db:
            if (await store.load(db, run.execution_id)).state == "completed":
                return
        item, images = await self.load(run)
        draft = await self.reading(run, key)
        first = await self.reading(run, initial)
        content, note = await resolve_question(item, images, first, draft)
        async with service.engine.begin() as db:
            work = await store.active(db, service.registry, run, "finish")
            bank = service.materials.domain.bank
            current = await bank.read_for_parse(db, work.scope_id, item.item_id)
            if current.revision != item.revision:
                raise ValueError("解析期间题目发生变更，未覆盖。")
            actor = (await store.authorization(db, work.execution_id)).initiator_ref
            await bank.save_parsed(db, current, actor, work.execution_id, content, note)
            await commands.complete(
                db,
                service.registry,
                run,
                run.input_ref.model_copy(update={"revision": current.revision + 1}),
            )


async def question_payload(
    item: BankItemView, images: list[bytes], draft: QuestionOutcome | None
) -> list[str]:
    """原页、候选和复读裁图的唯一装配入口。"""
    content = item.content
    origin = content.source
    assert isinstance(origin, TextbookOrigin)
    prompt = canonical_json(
        {
            "题名": content.title,
            "题根": str(origin.question_node_id),
            "历史文字": content.statement,
            "原设问": [u.prompt for u in content.units],
            "选区": [
                [origin.page_ids.index(clip.page_id) + 1, clip.role, clip.box]
                for clip in origin.clips
            ],
        }
    )
    payload = [
        b64encode(await asyncio.to_thread(with_page_rulers, image)).decode() for image in images
    ]
    prompt += f"\n前 {len(images)} 张为原页。"
    if draft:
        prompt += "\n候选内容及实际裁图片段依次如下。" + draft.model_dump_json()
        for index, clip in enumerate(draft.question.pictures if draft.question else [], 1):
            prompt += f"\n候选图{index}："
            if 1 <= clip.page <= len(images):
                cut = await asyncio.to_thread(question_crop, images[clip.page - 1], clip.box)
                if cut:
                    payload.append(b64encode(cut).decode())
                    prompt += f"附件{len(payload)}"
                    continue
            prompt += "无附件，页码或选区无效，须以原页核对。"
    return [prompt, *payload]


async def parsed_question(
    item: BankItemView, images: list[bytes], draft: QuestionReading
) -> BankItemContent:
    """只按最后一轮选区生成题版，不写库。"""
    pieces = [
        b64encode(await asyncio.to_thread(question_crop, images[p.page - 1], p.box)).decode()
        if 1 <= p.page <= len(images)
        else ""
        for p in draft.pictures
    ]
    return assemble(item.content, draft, pieces)


async def resolve_question(
    item: BankItemView, images: list[bytes], initial: QuestionOutcome, final: QuestionOutcome
) -> tuple[BankItemContent | None, str]:
    if (
        item.revision == item.version == 1
        and item.can_reparse
        and item.selected_version is None
        and lecture_only(item.content, initial, final)
    ):
        return None, "仅供讲解：" + str(final.discussion_quote)
    draft = final.question or initial.question
    content = await parsed_question(item, images, draft) if draft else item.content
    if initial.question and final.question:
        note = review_changes(initial.question, final.question)
        source = content.source
        assert isinstance(source, TextbookOrigin)

        def positions(reading: QuestionReading) -> list[tuple[int, int, str, list[int]]]:
            return sorted((p.page, p.unit, p.usage, p.box) for p in reading.pictures)

        if positions(initial.question) != positions(final.question):
            clips = [
                TextbookClip(
                    node_id=source.question_node_id or source.node_ids[0],
                    page_id=source.page_ids[pic.page - 1],
                    box=pic.box,
                    role="unit" if pic.unit else "statement",
                    unit_key=str(pic.unit) if pic.unit else None,
                )
                for pic in initial.question.pictures
                if 1 <= pic.page <= len(source.page_ids)
                and 0 <= pic.unit <= len(initial.question.units)
                and pic.box[0] < pic.box[2]
                and pic.box[1] < pic.box[3]
            ]
            content = content.model_copy(update={"initial_clips": clips})
        warnings = [note] if note else []
        for picture in content.pictures:
            if picture.usage == "canvas" and await asyncio.to_thread(
                touches_crop_edge, b64decode(picture.jpeg)
            ):
                where = f"第{picture.unit_key}问" if picture.unit_key else "公共"
                warnings.append(where + "作图底图墨迹贴边，请检查是否截断。")
        return content, "；".join(warnings)
    return content.model_copy(
        update={
            "missing_materials": [
                *content.missing_materials,
                "两轮用途不一致或交流原文未能安全确认，请核对原题。",
            ]
        }
    ), ""
