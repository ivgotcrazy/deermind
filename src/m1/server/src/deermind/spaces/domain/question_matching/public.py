"""只根据公开题卡识别重复题；在服务端逐项核对盲解与私有答案。"""

import re
from dataclasses import dataclass
from fractions import Fraction
from hashlib import sha256

from deermind.abstractions.encoding import canonical_json
from deermind.abstractions.question import AnswerValue
from deermind.foundation.retrieval.ranking import terms
from deermind.spaces.domain.public import QuestionCard


def card_terms(card: QuestionCard, descriptions: list[str] | None = None) -> set[str]:
    """同一题的所有公开内容合并一次，去掉空位内部键，忽略题号、标题和答案。"""
    result = terms(card.stem)
    for q in card.questions:
        result.update(terms(re.sub(r"\{\{[^{}]*\}\}", " ", q.prompt)))
        for response in q.responses:
            for option in response.options:
                result.update(terms(option.text))
    for description in descriptions or []:
        result.update(terms(description))
    return result


def similarity(tokens: set[str], groups: list[set[str]]) -> float:
    best = 0.0
    for group in groups:
        overlap = len(tokens & group)
        union = len(tokens) + len(group) - overlap
        if union and overlap * 2 >= union:
            best = max(best, overlap / union)
    return best


def compact(text: str) -> str:
    """仅保留数字之间的分隔，避免把带分数 1 1/2 合成 11/2。"""
    return re.sub(r"(?<!\d) | (?!\d)", "", " ".join(text.split()))


def card_fingerprint(card: QuestionCard, *, ignore_option_order: bool = False) -> str:
    """保留可阅读的文本供语义复核，去掉随机键和排版差异。图片按实际内容比对。"""
    units: list[object] = []
    for unit in card.questions:
        slots = {r.key: str(i) for i, r in enumerate(unit.responses) if r.kind == "blank"}
        prompt = re.sub(
            r"\{\{([A-Za-z0-9_-]{1,64})\}\}",
            lambda m, slots=slots: "{{" + slots[m[1]] + "}}",
            unit.prompt,
        )
        responses: list[object] = []
        for response in unit.responses:
            options = [compact(o.text) for o in response.options]
            responses.append([response.kind, sorted(options) if ignore_option_order else options])
        units.append([compact(prompt), unit.draw, responses])
    pictures = [
        [[p.usage, sha256(p.jpeg.encode()).hexdigest()] for p in group]
        for group in (card.pictures, *(q.pictures for q in card.questions))
    ]
    return canonical_json([compact(card.stem), units, pictures])


def card_keys(card: QuestionCard) -> tuple[str, str]:
    """严格题面键用于同题查找，选项换序键仅用于已见排除。"""
    strict = card_fingerprint(card)
    seen = card_fingerprint(card, ignore_option_order=True)
    return sha256(strict.encode()).hexdigest(), sha256(seen.encode()).hexdigest()


def duplicate_keys(card: QuestionCard) -> set[str]:
    """换序仍视为见过，但不丢失原始顺序的精确比较。"""
    return {card_fingerprint(card), card_fingerprint(card, ignore_option_order=True)}


_NUMBER = r"-?(?:\d{1,32} \d{1,32}/\d{1,32}|\d{1,32}(?:[./]\d{1,32})?)"
_EXPRESSION = re.compile(
    rf"(?<![\d./+×÷-])(?:({_NUMBER})=)?({_NUMBER})([÷×+-])({_NUMBER})(?![\d./+×÷-])"
    rf"(?:=({_NUMBER})(?![\d./+×÷-]))?"
)


def _number(value: str) -> Fraction:
    whole, _, part = value.rpartition(" ")
    if not whole:
        return Fraction(part)
    mixed = Fraction(whole.lstrip("-")) + Fraction(part)
    return -mixed if whole.startswith("-") else mixed


def _calculate(left: Fraction, op: str, right: Fraction) -> Fraction:
    if op == "÷":
        return left / right
    if op == "×":
        return left * right
    if op == "+":
        return left + right
    return left - right


@dataclass(frozen=True)
class VisibleQuestion:
    """只记录公开题面和可直接核算的算式，组卷时双向比较。"""

    content: str
    asked: frozenset[str] = frozenset()
    disclosed: frozenset[str] = frozenset()

    def conflicts(self, other: "VisibleQuestion") -> bool:
        """数字共用不算冲突，完整算式和正确结果同时出现才判为直接泄题。"""
        return (
            self.content == other.content
            or not self.asked.isdisjoint(other.disclosed)
            or not self.disclosed.isdisjoint(other.asked)
        )


def visible_card(card: QuestionCard) -> VisibleQuestion:
    """检查题干和各问中的二元求值算式。选项及私有题解不作已给条件。"""
    asked: set[str] = set()
    disclosed: set[str] = set()
    for source in (card.stem, *(q.prompt for q in card.questions)):
        text = source.replace("\\times", "×").replace("\\div", "÷")
        text = re.sub(r"\\d?frac\{(\d+)\}\{(\d+)\}", r" \1/\2", text)
        text = compact(text.translate(str.maketrans("＝−＊*", "=-××")))
        for match in _EXPRESSION.finditer(text):
            before, left, op, right, after = match.groups()
            expression = left + op + right
            if before is None and after is None:
                asked.add(expression)
                continue
            # 改错和判断题可能故意给出错误等式，不能仅凭等号认定泄题。
            try:
                actual = _calculate(_number(left), op, _number(right))
                if any(v is not None and _number(v) == actual for v in (before, after)):
                    disclosed.add(expression)
            except ZeroDivisionError:
                continue
    return VisibleQuestion(
        card_fingerprint(card, ignore_option_order=True), frozenset(asked), frozenset(disclosed)
    )


def answers_match(
    card: QuestionCard,
    expected: dict[str, dict[str, AnswerValue]],
    actual: dict[str, dict[str, AnswerValue]],
) -> bool:
    """盲解须覆盖每问每项，填空和自由回答的语义留给独立复核。"""
    keys = {q.key for q in card.questions}
    if keys != actual.keys() or keys != expected.keys() or len(keys) != len(card.questions):
        return False
    for question in card.questions:
        private, solved = expected[question.key], actual[question.key]
        if {r.key for r in question.responses} != solved.keys():
            return False
        if {r.key for r in question.responses if r.kind not in {"blank", "free"}} != private.keys():
            return False
        for response in question.responses:
            value = solved[response.key]
            if not response.accepts(value):
                return False
            if response.key not in private:
                continue
            correct = private[response.key]
            if not response.accepts(correct):
                return False
            if isinstance(value, list) and isinstance(correct, list):
                if set(value) != set(correct):
                    return False
            elif value != correct:
                return False
    return True
