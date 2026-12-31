"""生成只读本地提炼报告。只比较有明确身份的对象，不根据名称猜测对应关系。"""

import json
from pathlib import Path
from typing import Any

from deermind.product.materials.extraction import Draft
from deermind.product.materials.extraction_candidates import Encode

from .extraction import Snapshot, replay


def trace(data: Snapshot, encode: Encode) -> dict[str, Any]:
    draft: Draft | None = None
    problem = ""
    try:
        draft = replay(data, encode)
    except ValueError as exc:
        problem = str(exc)
    return dict(
        identity=str(data.identity),
        source=str(data.source.edition_id),
        revision=data.source.revision,
        problem=problem,
        steps=[
            dict(
                purpose=s.purpose, instructions=s.instructions, prompt=s.prompt, response=s.response
            )
            for s in data.steps
        ],
        objects={}
        if not draft
        else {
            **{f"KC/{k.key}": k.model_dump(mode="json") for k in draft.model.knowledge},
            **{f"Task/{t.key}": t.model_dump(mode="json") for t in draft.model.tasks},
            **{f"核对/{r.key}": r.model_dump(mode="json") for r in draft.reviews},
        },
    )


def compare(base: dict[str, Any], other: dict[str, Any]) -> dict[str, Any]:
    if (base["identity"], base["source"]) != (other["identity"], other["source"]):
        raise ValueError("只可对比同一次提炼的快照与实验副本")
    diffs: list[dict[str, int | str]] = []
    for i, (left, right) in enumerate(zip(base["steps"], other["steps"], strict=False), 1):
        for key, label in (
            ("purpose", "用途"),
            ("instructions", "指令"),
            ("prompt", "业务输入"),
            ("response", "响应"),
        ):
            if left[key] != right[key]:
                diffs.append(dict(step=i, field=label))
        if left["purpose"] != right["purpose"]:
            break
    if len(base["steps"]) != len(other["steps"]):
        diffs.append(dict(step=min(len(base["steps"]), len(other["steps"])) + 1, field="步骤数"))
    changes: dict[str, str] = {}
    if not base["problem"] and not other["problem"]:
        a, b = base["objects"], other["objects"]
        for key in sorted(a.keys() | b.keys()):
            if a.get(key) != b.get(key):
                changes[key] = "新增" if key not in a else "移除" if key not in b else "变更"
    return dict(differences=diffs, changes=changes)


def report(source: Path, other: Path | None, target: Path, encode: Encode) -> int:
    if target.suffix.lower() != ".html" or target.exists():
        raise ValueError("请指定未使用的 .html 报告路径")
    base = trace(Snapshot.model_validate_json(source.read_bytes()), encode)
    payload = {"base": base}
    if other:
        candidate = trace(Snapshot.model_validate_json(other.read_bytes()), encode)
        payload["other"] = candidate
        payload["result"] = compare(base, candidate)
        print("首次差异", payload["result"]["differences"][:1] or "无")
    html = Path(__file__).with_name("workbench.html").read_text(encoding="utf8")
    with target.open("x", encoding="utf8") as stream:
        stream.write(
            html.replace(
                "__TRACE__", json.dumps(payload, ensure_ascii=False).replace("<", "\\u003c")
            )
        )
    print(target)
    issues = [d["problem"] for d in [base, payload.get("other", {})] if d.get("problem")]
    for issue in issues:
        print(issue)
    return int(bool(issues))
