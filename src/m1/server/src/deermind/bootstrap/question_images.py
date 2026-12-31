"""把已锁定的题图和作答笔迹交给反馈与评价，避免将 JPEG 编码当作模型文字。"""

import asyncio
import json
from base64 import b64decode, b64encode
from typing import Any, cast
from uuid import UUID

from deermind.abstractions.encoding import canonical_json
from deermind.abstractions.events import Ref
from deermind.foundation.system.events.attachments import FactAttachments
from deermind.infrastructure.files.answer_pictures import for_model
from deermind.infrastructure.files.originals import marked_question
from deermind.spaces.domain.public import QuestionCard
from deermind.spaces.interaction.public import AnswerInk


def card_images(card: QuestionCard, answer: dict[str, Any]) -> list[tuple[str, str]]:
    """按原题、小问、作答项和底图复原笔迹。只从交给模型的副本去掉坐标。"""
    pictures: list[tuple[str, str]] = [("公共材料", pic.jpeg) for pic in card.pictures]
    parts = {p["unit_key"]: p for p in answer.get("parts", [])}
    for n, q in enumerate(card.questions, 1):
        pictures.extend((f"第{n}问材料", pic.jpeg) for pic in q.pictures)
        if not q.draw:
            continue
        for response in parts.get(q.key, {}).get("responses", []):
            blocks = response["value"]
            if not isinstance(blocks, list):
                continue
            for raw in cast(list[dict[str, Any] | str], blocks):
                if not isinstance(raw, dict) or raw.get("type") != "ink":
                    continue
                ink = AnswerInk.model_validate(raw)
                base = next(
                    (
                        b64decode(p.jpeg)
                        for i, p in enumerate(q.pictures)
                        if i == ink.picture_index and p.usage == "canvas"
                    ),
                    b"",
                )
                rendered = marked_question(base, ink.coordinates)
                label = f"第{n}问 {response['key']} 学生笔迹（绿色）"
                pictures.append((label, b64encode(rendered).decode()))
                del raw["strokes"]
                raw["label"] = f"【作图】{n}"
    return pictures


def feedback_material(context: str, photos: list[tuple[str, str]] | None = None) -> str:
    """保留学生原话，图像和笔迹单独随活动结果返回。"""
    header, separator, tail = context.partition("\n本轮输入（JSON）\n")
    if not separator:
        return context
    data = json.loads(header)
    if data.get("mode") not in {"answer_feedback", "post_detection_help", "conversation"}:
        return context
    question: dict[str, Any] = data.get("question") or {}
    raw = question.get("card")
    if not raw:
        return context
    card = QuestionCard.model_validate(raw)
    answer: dict[str, Any] = json.loads(tail) if data.get("mode") == "answer_feedback" else {}
    images = card_images(card, answer)
    if answer:
        tail = canonical_json(answer)
    images.extend(photos or [])
    if not images:
        return context
    for group in [raw, *raw["questions"]]:
        for picture in group.get("pictures", []):
            picture["jpeg"] = "附图"
    data["question_images"] = [*data.get("question_images", []), *images]
    return canonical_json(data) + separator + tail


def unpack_feedback(context: str) -> tuple[str, list[tuple[str, str]]]:
    """旧活动未携带图片时保持原始上下文。"""
    header, separator, tail = context.partition("\n本轮输入（JSON）\n")
    if not separator or '"question_images"' not in header:
        return context, []
    data = json.loads(header)
    images = data.pop("question_images", [])
    return canonical_json(data) + separator + tail, [(label, image) for label, image in images]


async def answer_photos(files: FactAttachments, answer: dict[str, Any]) -> list[tuple[str, str]]:
    """只按已提交的文件清单取原件。跨问复用时保留每个小问的位置。"""
    result: list[tuple[str, str]] = []
    for n, link in enumerate(answer.get("attachments", []), 1):
        image = link["image_id"]
        positions = [
            f"第{i}问（{'、'.join(part['image_targets'].get(image, [])) or '整问'}）"
            for i, part in enumerate(answer["parts"], 1)
            if image in part["image_ids"]
        ]
        source = Ref(owner="interaction", type="answer_image", id=image)
        record = await files.registry.by_id(UUID(link["file_ref"]))
        if (
            not positions
            or not record
            or record.category != "fact"
            or record.source_refs != [source]
            or record.media_type not in ("image/jpeg", "image/png")
        ):
            raise ValueError("未找到作答照片的固定文件。")
        data = await asyncio.to_thread(
            files.files.read, record.bytes_ref(), max_bytes=32 * 1024 * 1024
        )
        picture = await asyncio.to_thread(for_model, data)
        result.append((f"{'、'.join(positions)}学生作答【照片{n}】", b64encode(picture).decode()))
    return result


async def student_material(files: FactAttachments, context: str) -> str:
    header, sep, tail = context.partition("\n本轮输入（JSON）\n")
    if sep and '"attachments"' in tail and json.loads(header).get("mode") == "answer_feedback":
        answer = json.loads(tail)
        photos = await answer_photos(files, answer)
        for index, link in enumerate(answer["attachments"], 1):
            del link["file_ref"]
            link["label"] = f"【照片{index}】"
        return feedback_material(header + sep + canonical_json(answer), photos)
    return feedback_material(context)
