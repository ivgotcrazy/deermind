"""以同一版教材、原题及两轮正式记录离线重放，首处差异即停止。"""

import asyncio
from base64 import b64decode
from hashlib import sha256
from pathlib import Path
from uuid import UUID

from deermind.abstractions.events import FactModel, Ref
from deermind.bootstrap.book_operation import CHECK_QUESTION, READ_QUESTION
from deermind.bootstrap.prompts import configure_prompts
from deermind.bootstrap.question_operation import question_payload, resolve_question
from deermind.infrastructure.files.originals import render_original_page
from deermind.product.materials.question_reading import QuestionOutcome
from deermind.product.public.material_editions import BookPage
from deermind.spaces.domain.item_bank.public import BankItemView, TextbookOrigin

from .originals import OriginalStep


class QuestionStep(OriginalStep):
    item_id: UUID


class Questions(FactModel):
    checksum: str
    pages: list[BookPage]
    before: list[BankItemView]
    expected: list[BankItemView]
    steps: list[QuestionStep]


async def replay(snapshot: Questions, original: Path) -> int:
    if not original.is_file() or sha256(original.read_bytes()).hexdigest() != snapshot.checksum:
        raise ValueError("缺少原件或内容已变化")
    prompts = configure_prompts()
    pages = {p.page_id: p for p in snapshot.pages}
    items = {item.item_id: item for item in snapshot.expected}
    count = len(snapshot.before)
    if (
        not count
        or count != len(items)
        or count != len(snapshot.expected)
        or count != len({item.item_id for item in snapshot.before})
        or len(snapshot.steps) != count * 2
        or len(pages) != len(snapshot.pages)
        or len({p.file_id for p in pages.values()}) != 1
    ):
        raise ValueError("必须提供单份原件和每题完整的两轮记录")
    calls = {(r.item_id, r.purpose): r for r in snapshot.steps}
    total_units = total_pictures = total_solutions = 0
    for i, item in enumerate(snapshot.before, 1):
        origin = item.content.source
        expected = items.get(item.item_id)
        where = f"第{i}题 {item.content.title}"
        if (
            not isinstance(origin, TextbookOrigin)
            or not expected
            or expected.revision != item.revision + 1
            or item.course_id != expected.course_id
        ):
            raise ValueError(f"{where} 题版不连续")
        images: list[bytes] = []
        for pid in origin.page_ids:
            if pid not in pages:
                raise ValueError(f"{where} 缺少原页 {pid}")
            with original.open("rb") as stream:
                images.append(render_original_page(stream, "application/pdf", pages[pid].index))
        draft = None
        for purpose in (READ_QUESTION, CHECK_QUESTION):
            step = calls.get((item.item_id, purpose.name))
            if not step or step.instructions != prompts.read(purpose.prompt_ref, ["instructions"]):
                raise ValueError(f"{where} 缺失或不匹配的 {purpose.name}")
            payload = await question_payload(item, images, draft)
            reference = Ref(
                owner="domain",
                type="bank_item",
                id=str(item.item_id),
                revision=item.revision,
                path=str(item.course_id),
            )
            if step.refs != [reference]:
                raise ValueError(f"{where} {purpose.name} 引用不一致")
            if step.images != [sha256(b64decode(b)).hexdigest() for b in payload[1:]]:
                raise ValueError(f"{where} {purpose.name} 原图或裁图次序不一致")
            if payload[0] != step.prompt:
                raise ValueError(f"{where} {purpose.name} 提示与输入不一致")
            initial = draft
            draft = QuestionOutcome.model_validate(step.response)
        assert initial is not None and draft is not None
        actual, _ = await resolve_question(item, images, initial, draft)
        if actual is None:
            raise ValueError("仅供讲解不能作为正式题版")
        for key in type(actual).model_fields:
            if getattr(actual, key) != getattr(expected.content, key):
                raise ValueError(f"{where} {key} 与正式题版不一致")
        total_units += len(actual.units)
        total_solutions += sum(len(unit.solutions) for unit in actual.units)
        total_pictures += len(actual.pictures)
    print(f"{count} 题、{total_units} 小问、{total_solutions} 解法、{total_pictures} 配图一致")
    return 0


def verify(source: Path, original: Path) -> int:
    return asyncio.run(replay(Questions.model_validate_json(source.read_bytes()), original))
