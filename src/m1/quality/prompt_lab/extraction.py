"""离线回放已脱敏的教材提炼快照。请求发生变化时停在首个差异，不消费失配响应。"""

import os
from functools import lru_cache
from pathlib import Path
from uuid import UUID

from deermind.abstractions.events import FactModel
from deermind.bootstrap.book_operation import EXTRACTION_PURPOSES
from deermind.bootstrap.prompts import configure_prompts
from deermind.infrastructure.embedding import LocalEncoder
from deermind.product.materials.extraction import Draft, advance
from deermind.product.materials.extraction_candidates import Encode
from deermind.product.public.material_editions import Edition
from pydantic import JsonValue


class Step(FactModel):
    purpose: str
    prompt: str
    instructions: str
    response: dict[str, JsonValue]


class Snapshot(FactModel):
    identity: UUID
    source: Edition
    steps: list[Step]


def replay(snapshot: Snapshot, encode: Encode) -> Draft:
    prompts = configure_prompts()
    refs = {p.name: p.prompt_ref for p in EXTRACTION_PURPOSES}
    values: list[dict[str, JsonValue]] = []
    for index, row in enumerate(snapshot.steps, 1):
        step = advance(snapshot.identity, snapshot.source, values, encode)
        if isinstance(step, Draft):
            raise ValueError(f"第 {index} 步多出响应，草稿已完整")
        if step.purpose != row.purpose:
            raise ValueError(f"第 {index} 步用途变化，预期 {step.purpose}，记录 {row.purpose}")
        if prompts.read(refs[step.purpose], ["instructions"]) != row.instructions:
            raise ValueError(f"第 {index} 步 {step.purpose} 指令变化")
        if step.prompt != row.prompt:
            raise ValueError(f"第 {index} 步 {step.purpose} 业务输入变化")
        values.append(row.response)
    draft = advance(snapshot.identity, snapshot.source, values, encode)
    if not isinstance(draft, Draft):
        raise ValueError(f"第 {len(values) + 1} 步 {draft.purpose} 缺少响应")
    return draft


def local_encode() -> Encode:
    encoder = LocalEncoder(Path(os.environ.get("M1_EMBEDDING_DIR", "/opt/deermind/embedding")))

    @lru_cache(maxsize=1024)
    def encode(text: str) -> list[float]:
        return encoder.encode(text, query=False)

    return encode


def verify(source: Path, original: Path) -> int:
    snapshot = Snapshot.model_validate_json(source.read_bytes())
    expected = Edition.model_validate_json(original.read_bytes())
    if (
        expected.edition_id != snapshot.identity
        or expected.tree_id != snapshot.source.edition_id
        or expected.textbook_id != snapshot.source.textbook_id
        or snapshot.source.status != "published"
        or snapshot.source.kind != "tree"
        or expected.kind != "extraction"
    ):
        raise ValueError("教材或提炼版身份不一致")
    draft = replay(snapshot, local_encode())
    if draft.model != expected.teaching or draft.reviews != expected.reviews:
        raise ValueError("回放的提炼结果或核对项与原稿存在差异")
    print(f"已核对 {len(snapshot.steps)} 步，领域模型及 {len(draft.reviews)} 条核对记录与原稿一致")
    return 0
