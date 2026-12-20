"""整式匹配与文字、向量两路按对象融合，同一来源多个小问不重复加分。"""

import re
import unicodedata
from collections import Counter
from math import fsum

from deermind.abstractions.retrieval import Fragment, Hit, Source

_NUMBER = r"\d+(?:\.\d+)?(?:/\d+)?"
_MATH = re.compile(rf"{_NUMBER}(?:[÷×+−-]{_NUMBER})*")


def normalized(s: str) -> str:
    s = unicodedata.normalize("NFKC", s).lower()
    s = re.sub(r"\\frac\{(\d+)\}\{(\d+)\}", r"\1/\2", s)
    return re.sub(r"\s*([÷×/+\-−])\s*", r"\1", s.replace("\\div", "÷").replace("\\times", "×"))


def expressions(s: str) -> list[str]:
    return [m for m in _MATH.findall(normalized(s)) if any(c in m for c in "/÷×+-−")]


def terms(value: str) -> set[str]:
    text = normalized(value)
    words = re.findall(r"[^\W\d_]+", _MATH.sub(" ", text))
    return set(expressions(text)) | {w[i : i + 2] for w in words for i in range(max(1, len(w) - 1))}


def rank(
    query: str, rows: list[tuple[Source, Fragment, float | None]], window: int
) -> tuple[list[Hit], bool]:
    """窗口按来源计数，先合并同一对象的最佳片段，再计算两路并列名次。"""
    tokens = terms(query)
    bags = [terms(f.text) for _, f, _ in rows]
    counts = Counter(t for bag in bags for t in bag)
    lexical: dict[Source, tuple[float, str]] = {}
    semantic: dict[Source, tuple[float, str]] = {}
    for (source, f, distance), bag in zip(rows, bags, strict=True):
        value = fsum(1 / counts[t] for t in tokens & bag)
        if value > 0:
            lexical[source] = max(lexical.get(source, (0.0, "")), (value, f.key))
        if distance is not None:
            semantic[source] = max(semantic.get(source, (-float("inf"), "")), (-distance, f.key))
    scores: dict[Source, float] = {}
    parts: dict[Source, list[str]] = {}
    more = False
    ranks: list[dict[Source, int]] = []
    for channel in (lexical, semantic):
        ranks.append({})
        previous = None
        position = 0
        for i, source in enumerate(sorted(channel, key=lambda s: (-channel[s][0], s)), 1):
            score, part = channel[source]
            if score != previous:
                position = i
                previous = score
            # 同分仍按并列名次计分，但不能突破本路的候选数量。
            if i > window:
                more = True
                break
            ranks[-1][source] = position
            scores[source] = scores.get(source, 0) + 1 / (60 + position)
            parts.setdefault(source, []).append(part)
    hits = [
        Hit(s, tuple(dict.fromkeys(parts[s])), scores[s], ranks[0].get(s), ranks[1].get(s))
        for s in sorted(scores, key=lambda s: (-scores[s], s))
    ]
    return hits, more
