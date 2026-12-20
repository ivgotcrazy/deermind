"""把已锁定的题图和作答笔迹交给反馈与评价，避免将 JPEG 编码当作模型文字。"""

import json
import re
from base64 import b64decode, b64encode
from typing import Any

from deermind.abstractions.encoding import canonical_json
from deermind.infrastructure.files.originals import marked_question
from deermind.spaces.domain.public import QuestionCard


def card_images(card: QuestionCard, answer: str) -> list[tuple[str, str]]:
    """笔迹还原在活动中执行，工作流只使用已固化的图像。"""
    pictures: list[tuple[str, str]] = []
    pictures.extend(("公共材料", pic.jpeg) for pic in card.pictures)
    for n, q in enumerate(card.questions, 1):
        pictures.extend((f"第{n}问材料", pic.jpeg) for pic in q.pictures)
        if q.draw:
            strokes = re.search(rf"【作图】{n}:([0-9 ,;]+)", answer)
            if strokes:
                base = next(
                    (b64decode(pic.jpeg) for pic in q.pictures if pic.usage == "canvas"), b""
                )
                try:
                    ink = marked_question(base, strokes[1])
                except ValueError:
                    raise ValueError("学生笔迹无法还原，不能据此评价。") from None
                pictures.append((f"第{n}问学生笔迹（绿色）", b64encode(ink).decode()))
    return pictures


def feedback_material(context: str) -> str:
    """保留学生原话，图像和笔迹单独随活动结果返回。"""
    header, separator, tail = context.partition("\n本轮输入（JSON）\n")
    if not separator:
        return context
    data = json.loads(header)
    if data.get("mode") not in {"answer_feedback", "post_detection_help"}:
        return context
    question: dict[str, Any] = data.get("question") or {}
    raw = question.get("card")
    if not raw:
        return context
    card = QuestionCard.model_validate(raw)
    images = card_images(
        card, str(json.loads(tail)) if data.get("mode") == "answer_feedback" else ""
    )
    if not images:
        return context
    for group in [raw, *raw["questions"]]:
        for picture in group.get("pictures", []):
            picture["jpeg"] = "附图"
    data["question_images"] = images
    return canonical_json(data) + separator + tail


def unpack_feedback(context: str) -> tuple[str, list[tuple[str, str]]]:
    """旧活动未携带图片时保持原始上下文。"""
    header, separator, tail = context.partition("\n本轮输入（JSON）\n")
    if not separator or '"question_images"' not in header:
        return context, []
    data = json.loads(header)
    images = data.pop("question_images", [])
    return canonical_json(data) + separator + tail, [(label, image) for label, image in images]
