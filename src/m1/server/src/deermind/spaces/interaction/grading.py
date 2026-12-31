"""以冻结题面和私有判据逐问分流。程序判断可在提交、反馈和评价中独立重建。"""

import re
from dataclasses import dataclass
from typing import Literal

from deermind.abstractions.encoding import canonical_json
from deermind.abstractions.question import AnswerValue, check_answer_key
from deermind.spaces.domain.public import QuestionCard
from deermind.spaces.interaction.public import AnswerPart, UnitResult
from deermind.spaces.interaction.reply_candidate import UnitFeedback
from pydantic import JsonValue, TypeAdapter

_ANSWERS = TypeAdapter(dict[str, AnswerValue])


@dataclass(frozen=True)
class Grading:
    results: list[UnitResult]
    review_keys: list[str]

    @property
    def verdict(self) -> Literal["correct", "incorrect", "partial", "uncertain"]:
        if any(unit.status == "unknown" for unit in self.results):
            return "uncertain"
        if all(unit.status == "correct" and not unit.missing_keys for unit in self.results):
            return "correct"
        if all(unit.status == "incorrect" for unit in self.results):
            return "incorrect"
        return "partial"

    @property
    def feedback(self) -> str:
        lines: list[str] = []
        for n, result in enumerate(self.results, 1):
            label = f"第 {n} 问：" if len(self.results) > 1 else ""
            missing = (
                f"还有 {len(result.missing_keys)} 项未答。"
                if result.missing_keys and result.status != "unanswered"
                else ""
            )
            lines.append(label + result.reason + missing)
        return "\n\n".join(lines)


def _can_be_wrong(part: AnswerPart, key: str, answers: dict[str, AnswerValue]) -> bool:
    """语义判读不能把缺失的说明归咎于正确选项，也不把明确放弃当成试答。"""
    for response in part.responses:
        if response.key != key:
            continue
        value = response.value
        if value is None:
            return bool(part.photos_for(key))
        if key in answers:
            expected = answers[key]
            if isinstance(value, list) and isinstance(expected, list):
                return set(value) != set(expected)
            return value != expected
        if not part.photos_for(key) and re.fullmatch(
            r"(?:我)?(?:不会(?:做|写|算)?|不知道|不懂|跳过)[。！？!?.]*", response.text.strip()
        ):
            return False
        return True
    return False


def grade(
    card: QuestionCard,
    conditions: dict[str, JsonValue],
    parts: list[AnswerPart],
    feedback: list[UnitFeedback] | None = None,
) -> Grading:
    """每问只走一条路径。语义结果缺失、冲突或越界时只隔离本问。"""
    keys = conditions.get("answer_key")
    bases = conditions.get("unit_bases")
    results: list[UnitResult] = []
    review: list[str] = []
    for q, part in zip(card.questions, parts, strict=True):
        if q.key != part.unit_key:
            raise ValueError("作答与原题的小问不一致。")
        missing = part.missing
        unit = UnitResult(
            unit_key=q.key,
            status="unknown",
            missing_keys=missing,
            incorrect_keys=[],
            reason="缺少有效判据，暂时无法判断。",
        )
        if len(missing) == len(q.responses):
            results.append(unit.model_copy(update={"status": "unanswered", "reason": "未作答。"}))
            continue
        try:
            answers = _ANSWERS.validate_python(
                keys.get(q.key, {}) if isinstance(keys, dict) else {}, strict=True
            )
            check_answer_key(q.responses, answers, complete=True)
        except ValueError:
            results.append(unit)
            continue
        if part.image_ids or any(r.kind in {"blank", "free"} for r in q.responses):
            if not isinstance(bases, dict) or not bases.get(q.key):
                results.append(unit)
                continue
            review.append(q.key)
            if feedback is None:
                # 先保存可以独立确认的结果，其他问等待语义判读。
                continue
            matches = [f for f in feedback if f.unit_key == q.key]
            if len(matches) == 1:
                candidate = matches[0]
                wrong = candidate.incorrect_keys
                if (
                    all(_can_be_wrong(part, key, answers) for key in wrong)
                    and len(wrong) == len(set(wrong))
                    and bool(wrong) == (candidate.status == "incorrect")
                ):
                    results.append(unit.model_copy(update=candidate.model_dump()))
                    continue
            results.append(unit.model_copy(update={"reason": "暂时无法确认这道小问的作答。"}))
            continue
        incorrect: list[str] = []
        for response in part.responses:
            value = response.value
            if value is None:
                continue
            expected = answers[response.key]
            if isinstance(value, list) and isinstance(expected, list):
                equal = set(value) == set(expected)
            else:
                equal = value == expected
            if not equal:
                incorrect.append(response.key)
        results.append(
            UnitResult(
                unit_key=q.key,
                status="incorrect" if incorrect else "correct",
                missing_keys=missing,
                incorrect_keys=incorrect,
                reason="再检查一下所选的答案。" if incorrect else "已答内容正确。",
            )
        )
    return Grading(results, review)


def grade_saved(
    conditions: dict[str, JsonValue],
    answer: dict[str, JsonValue],
    feedback: list[UnitFeedback] | None = None,
) -> Grading:
    """仅用原用题事件与原答，避免按后来修改过的题库版本重判。"""
    card = QuestionCard.model_validate_json(canonical_json(conditions["question_card"]))
    raw = answer["parts"]
    if not isinstance(raw, list):
        raise ValueError("作答缺少原始小问。")
    return grade(
        card, conditions, [AnswerPart.model_validate_json(canonical_json(p)) for p in raw], feedback
    )
