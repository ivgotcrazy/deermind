"""定位同一来源内的连续引文，回显原始字符，不把答案或另一个小问拼入证据。"""

import unicodedata


def _indexed(text: str) -> tuple[str, list[int]]:
    characters: list[str] = []
    positions: list[int] = []
    space: int | None = None
    for index, char in enumerate(text):
        if char.isspace():
            space = index
            continue
        if unicodedata.decomposition(char).startswith(("<wide>", "<narrow>")):
            char = unicodedata.normalize("NFKC", char)
        # 允许排版换行、公式周围空格，保留英文单词与独立数字之间的分隔。
        if space is not None and characters and char[0].isascii() and char[0].isalnum():
            last = characters[-1]
            if last.isascii() and last.isalnum():
                characters.append(" ")
                positions.append(space)
        space = None
        characters.extend(char)
        positions.extend([index] * len(char))
    return "".join(characters), positions


def source_quote(quote: str, *sources: str) -> str | None:
    """只容许空白和字符宽度差异；从实际来源返回完整匹配区间。"""
    quote = quote.strip()
    if not quote:
        return None
    for value in sources:
        if quote in value:
            return quote
    target, _ = _indexed(quote)
    for value in sources:
        normalized, positions = _indexed(value)
        start = normalized.find(target)
        if start >= 0:
            return value[positions[start] : positions[start + len(target) - 1] + 1]
    return None


def quote_error(
    unit: str, task: str, requirement: str, text: str, prompt: str, statement: str
) -> ValueError:
    """给纠错调用明确的编号与本轮实际可引原文，范围限定在当前单元和共用题干。"""
    return ValueError(
        f"正向引文无法定位。unit={unit} task={task} requirement={requirement}。"
        f"从本问「{prompt[:80]}」或共享题干「{statement[:80]}」复制一个连续片段。"
        f"当前编号的正式要求为「{text[:100]}」。"
    )
