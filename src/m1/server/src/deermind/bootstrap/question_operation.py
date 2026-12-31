"""教材原题的双轮读取，凭不可变原件裁图，并原子提交新题版和执行结果。"""

import asyncio
from base64 import b64encode
from uuid import UUID

from deermind.abstractions.encoding import canonical_json
from deermind.abstractions.executions import RunInput
from deermind.foundation.ai.execution import Calls
from deermind.foundation.system.executions import commands, store
from deermind.foundation.system.files.uploads import MAX_BYTES
from deermind.infrastructure.files.originals import (
    question_crop,
    render_original_page,
    with_page_rulers,
)
from deermind.product.materials.assistant import MaterialAssistant
from deermind.product.materials.question_reading import QuestionReading, assemble
from deermind.spaces.domain.item_bank.public import BankItemContent, BankItemView, TextbookOrigin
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

    async def reading(self, run: RunInput, key: str) -> QuestionReading:
        return QuestionReading.model_validate(await self.calls.candidate_content(run, UUID(key)))

    @activity.defn(name="material.question_input")
    async def prepare(self, raw: str, prior: str) -> list[str]:
        run = RunInput.model_validate_json(raw)
        item, images = await self.load(run)
        draft = await self.reading(run, prior) if prior else None
        return await question_payload(item, images, draft)

    @activity.defn(name="material.question_finish")
    async def finish(self, raw: str, key: str) -> None:
        run = RunInput.model_validate_json(raw)
        service = self.service
        async with service.engine.connect() as db:
            if (await store.load(db, run.execution_id)).state == "completed":
                return
        item, images = await self.load(run)
        draft = await self.reading(run, key)
        content = await parsed_question(item, images, draft)
        async with service.engine.begin() as db:
            work = await store.active(db, service.registry, run, "finish")
            bank = service.materials.domain.bank
            current = await bank.read_for_parse(db, work.scope_id, item.item_id)
            if current.revision != item.revision:
                raise ValueError("解析期间题目发生变更，未覆盖。")
            actor = (await store.authorization(db, work.execution_id)).initiator_ref
            await bank.save_parsed(db, current, actor, work.execution_id, content)
            await commands.complete(
                db,
                service.registry,
                run,
                run.input_ref.model_copy(update={"revision": current.revision + 1}),
            )


async def question_payload(
    item: BankItemView, images: list[bytes], draft: QuestionReading | None
) -> list[str]:
    """原页、候选和复读裁图的唯一装配入口。"""
    content = item.content
    origin = content.source
    assert isinstance(origin, TextbookOrigin)
    prompt = canonical_json(
        {
            "题名": content.title,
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
        for clip in draft.pictures:
            if 1 <= clip.page <= len(images):
                cut = await asyncio.to_thread(question_crop, images[clip.page - 1], clip.box)
                if cut:
                    payload.append(b64encode(cut).decode())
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
