"""一次实验固定一份指令、一个输出合同和一组可重放的输入。"""

import asyncio
import json
import os
import re
import time
from collections.abc import Callable
from dataclasses import replace
from pathlib import Path
from typing import Any, cast

from deermind.abstractions.ai.calls import AIRejected
from deermind.abstractions.ai.contracts import Budget, PurposeBinding
from deermind.abstractions.encoding import canonical_json
from deermind.bootstrap import book_operation
from deermind.bootstrap.material_operation import material_config
from deermind.bootstrap.model_config import model_credential
from deermind.bootstrap.prompts import configure_prompts
from deermind.infrastructure.ai.agent import Purpose
from deermind.product.materials.anchors import signature
from deermind.product.public.anchors import Solve

from .anchors import Draft, Sample, plain_card
from .transport import Trace, handle_for

ROOT = Path(".artifacts/prompt-lab")
Row = dict[str, Any]


def name(value: str) -> str:
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]{0,79}", value) or value.endswith("."):
        raise ValueError("无效的实验或样本名称")
    return value


def safe(text: str) -> str:
    for key in ("M1_DEEPSEEK_API_KEY", "M1_OPENAI_API_KEY"):
        secret = os.getenv(key)
        if secret:
            text = text.replace(secret, "[REDACTED]")
    text = re.sub(r"(?i)\b(?:sk-[\w-]{12,}|bearer\s+[\w./+=-]+)", "[REDACTED]", text)
    return re.sub(
        r'(?i)("(?:api[_-]?key|authorization|cookie|password|access_token|secret)"\s*:\s*")[^"]*"',
        r'\1[REDACTED]"',
        text,
    )


def dump(file: Path, data: object) -> None:
    with file.open("x", encoding="utf8") as stream:
        stream.write(safe(json.dumps(data, ensure_ascii=False, indent=2)) + "\n")


def read(file: Path) -> Row:
    obj = json.loads(file.read_text("utf-8-sig"))
    if not isinstance(obj, dict):
        raise ValueError("需要 JSON 对象")
    return cast(Row, obj)


def records(run: str) -> list[Row]:
    rows = [read(f) for f in sorted((ROOT / "experiments" / name(run)).glob("*.json"))]
    if not rows:
        raise ValueError("未找到实验记录")
    return rows


def purposes() -> dict[str, Purpose]:
    config = material_config()
    if not config:
        raise ValueError("教材模型配置不可用")
    return {
        p.name: p
        for p in vars(book_operation).values()
        if isinstance(p, Purpose)
        and p.name in config.purpose_bindings
        and p.schema_ref == config.purpose_bindings[p.name].schema_ref
        and p.prompt_ref == config.purpose_bindings[p.name].prompt_ref
    } | {p.name: p for p in (*book_operation.ANCHORS, *book_operation.EXTRACTION_PURPOSES)}


def instructions(
    key: str, version: str, file: Path | None, parts: list[str] | None
) -> tuple[Purpose, str]:
    purpose = purposes().get(key)
    if purpose is None:
        raise ValueError("该用途已退出或未登记，不能创建新实验。")
    if version == "draft":
        if key != "anchor_generate":
            raise ValueError("draft 只用于独立题，其他用途可用 --instructions 指定正文")
        purpose = replace(
            purpose,
            output=Draft,
            schema_ref=purpose.schema_ref.model_copy(update={"id": "LabDraft", "version": 1}),
        )
        file = file or Path(__file__).with_name("independent.md")
    elif key == book_operation.LEGACY_SOURCE_COMPARE.name and version == "v4":
        purpose = book_operation.LEGACY_SOURCE_COMPARE
    elif version != "current":
        if not re.fullmatch(r"v[1-9]\d*", version):
            raise ValueError("无效版本")
        purpose = replace(
            purpose, prompt_ref=purpose.prompt_ref.model_copy(update={"version": int(version[1:])})
        )
    if file:
        text = file.read_text("utf-8-sig").strip()
    else:
        text = configure_prompts().read(
            purpose.prompt_ref,
            parts or book_operation.anchor_parts(key, "independent", purpose.prompt_ref.version),
        )
    if not text.strip():
        raise ValueError("指令不能为空")
    return purpose, text


def inputs(dataset: str | None, previous: str | None, manual: Path | None) -> list[Row]:
    if manual:
        data = read(manual)
        if "model" in data and "nodes" in data:
            return [dict(case=manual.stem, sample=data)]
        if safe(canonical_json(data)) != canonical_json(data):
            raise ValueError("请先移除导出记录中的疑似凭据")
        if data.get("tool_grants") or data.get("material_refs") or "messages" in data:
            raise ValueError("仅支持无工具、无外部附件的文本请求")
        return [dict(case=manual.stem, manual=data)]
    if previous:
        rows: list[Row] = []
        for record in records(previous):
            source = record["sample"]
            why = ""
            blind_issue = record["purpose"] == "anchor_solve" and record["state"] == "review"
            if not source or (record["state"] != "checked" and not blind_issue):
                why = "上游没有可用结果 · " + (record.get("reason") or record["state"])
            elif record["purpose"] == "anchor_generate":
                source["card"] = plain_card(record["output"]).model_dump(mode="json")
            elif record["purpose"] == "anchor_solve":
                blind = Solve.model_validate(record["output"])
                if blind.blocked:
                    why = "盲解受阻 · " + blind.issue
                else:
                    source["blind"] = blind.model_dump()
            else:
                raise ValueError("只能接续生成或盲解实验")
            rows.append(
                dict(
                    case=record["id"],
                    sample=source,
                    skip=why,
                    label=record.get("label", record["case"]),
                )
            )
        return rows
    files = sorted((ROOT / "datasets" / name(dataset or "")).glob("*.json"))
    return [dict(case=f.stem, sample=read(f)) for f in files]


def prepare(row: Row, purpose: Purpose, context: str) -> Row:
    result: Row = {
        "case": name(row["case"]),
        "sample": row.get("sample"),
        "skip": row.get("skip", ""),
    }
    if result["skip"]:
        result["label"] = row["label"]
        return result
    if "manual" in row:
        data = row["manual"]
        if data.get("purpose", purpose.name) != purpose.name:
            raise ValueError("导出请求的用途不一致")
        if "prompt" in data and not isinstance(data["prompt"], str):
            raise ValueError("导出的 prompt 必须是文本")
        result["prompt"] = (
            data["prompt"] if isinstance(data.get("prompt"), str) else canonical_json(data)
        )
        result["label"] = row.get("label", result["case"])
        result["task"] = row.get("task")
    else:
        s = Sample.model_validate_json(canonical_json(row["sample"]))
        if len(s.model.tasks) != 1 or (s.blind and not s.card):
            raise ValueError("每个样本应包含一个任务，盲解必须与题卡一起提供")
        step = s.step()
        if purpose.name != step.purpose:
            raise ValueError(f"此样本对应 {step.purpose}，请核对上游结果")
        result["label"] = s.model.tasks[0].name
        result["task"] = step.task
        result["prompt"] = step.prompt
        if context == "full":
            if purpose.name != "anchor_generate":
                raise ValueError("完整教学上下文只允许用于出题")
            result["prompt"] = canonical_json(s.packet())
    if not result["prompt"].strip() or safe(result["prompt"]) != result["prompt"]:
        raise ValueError("输入为空或包含疑似凭据")
    return result


async def run_one(
    row: Row,
    purpose: Purpose,
    preview: bool,
    local: tuple[PurposeBinding, Budget] | None = None,
    before_send: Callable[[Row], None] | None = None,
) -> None:
    trace = Trace(preview, before_send)
    started = time.monotonic()
    row.update(attempts=trace.attempts, state="skipped", reason=row.get("skip", ""))
    if row["reason"]:
        return
    try:
        handle = handle_for(purpose, row["instructions"], row["prompt"], local)
        profile = handle.binding.profile
        row["settings"] = dict(
            model=profile.model,
            provider=profile.connection_ref.id,
            temperature=profile.temperature,
            thinking=profile.thinking,
            adapter=profile.adapter,
            max_tokens=handle.output_limit,
        )
        if not preview and not model_credential(profile.credential_ref):
            raise ValueError("模型凭据缺失")
        response = await trace.execute(purpose, handle)
        if preview:
            row["state"] = "preview"
            return
        assert response is not None
        row.update(output=response, state="schema")
        if row["sample"]:
            sample = Sample.model_validate_json(canonical_json(row["sample"]))
            row["state"], row["reason"] = sample.check(response, purpose.output is Draft)
    except AIRejected as exc:
        row.update(state="failed", reason="调用未完成 · " + str(exc))
    except Exception as exc:
        # SDK 异常可能夹带供应商请求，故只记录固定类别。
        row.update(state="failed", reason=f"{type(exc).__name__} · 请检查请求与返回记录")
    finally:
        row["seconds"] = round(time.monotonic() - started, 2)


async def execute(
    rows: list[Row],
    purpose: Purpose,
    folder: Path,
    preview: bool,
    jobs: int,
    local: tuple[PurposeBinding, Budget] | None = None,
) -> None:
    folder.mkdir(parents=True, exist_ok=False)
    limit = asyncio.Semaphore(jobs)

    async def single(row: Row) -> None:
        async with limit:
            await run_one(row, purpose, preview, local)
            dump(folder / (name(row["id"]) + ".json"), row)
            print(row["id"], row["state"], row.get("seconds", 0), flush=True)

    await asyncio.gather(*(single(r) for r in rows))


def plan(
    data: list[Row], purpose: Purpose, body: str, version: str, context: str, repeat: int
) -> list[Row]:
    if not data or safe(body) != body:
        raise ValueError("未找到样本或指令包含疑似凭据")
    schema = signature(purpose.output.model_json_schema())
    result: list[Row] = []
    for source in data:
        fixed = prepare(source, purpose, context)
        for i in range(1, repeat + 1):
            suffix = f"-r{i:02}" if repeat > 1 else ""
            result.append(
                dict(
                    **fixed,
                    id=name(fixed["case"] + suffix),
                    purpose=purpose.name,
                    version=version,
                    prompt_version=(None if version == "draft" else purpose.prompt_ref.version),
                    contract=purpose.schema_ref.model_dump(mode="json"),
                    context=context,
                    instructions=body,
                    schema=schema,
                    fingerprint=signature([body, fixed.get("prompt"), schema]),
                )
            )
    if len({r["id"] for r in result}) != len(result):
        raise ValueError("样本编号重复")
    return result
