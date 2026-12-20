"""本地探索实验。先校验整批并冻结预览，只有显式运行已核对的计划才允许外发。"""

import json
import os
from importlib.metadata import version
from pathlib import Path
from typing import Literal

from deermind.abstractions.ai.calls import AIRejected
from deermind.abstractions.ai.contracts import HIGH_OUTPUT_TOKENS, Budget, PurposeBinding
from deermind.abstractions.encoding import canonical_json
from deermind.abstractions.events import Ref
from deermind.bootstrap.model_config import model_credential, model_profile
from deermind.infrastructure.ai.agent import Purpose
from deermind.product.materials.anchors import signature
from pydantic import BaseModel, Field

from . import runner
from .runner import Row, dump, name, read, records, safe
from .structure import Reference, Strict, check_paths, contract, validate, validate_refs


class Model(Strict):
    provider: Literal["deepseek", "openai"]
    name: str
    thinking: Literal["disabled", "provider_default", "high"]


class Limits(Strict):
    max_requests: int = Field(gt=0)
    max_output_tokens: int = Field(gt=0)


class Experiment(Strict):
    id: str
    version: int = Field(gt=0)
    question: str = Field(min_length=1)
    model: Model
    limits: Limits
    references: list[Reference] = Field(default_factory=list[Reference])


class Frozen(Strict):
    experiment: Experiment
    instructions: str
    input_schema: Row | None
    output_schema: Row
    cases: dict[str, Row]
    repeat: int = Field(ge=1, le=50)


def load(folder: Path, selection: list[str], repeat: int) -> Frozen:
    """只读实验约定的文件。拒绝重名样本及跳出实验目录的文件。"""

    def local(relative: str) -> Path:
        file = folder / relative
        if not file.resolve().is_relative_to(folder.resolve()):
            raise ValueError("实验文件超出目录")
        return file

    files = sorted(local("cases").glob("*.json"))
    keys = selection or [p.stem for p in files]
    if len(set(keys)) != len(keys):
        raise ValueError("重复样本 ID")
    inputs = local("input.schema.json")
    return Frozen(
        experiment=Experiment.model_validate(read(local("experiment.json"))),
        instructions=local("instructions.md").read_text(encoding="utf-8-sig"),
        input_schema=read(inputs) if inputs.exists() else None,
        output_schema=read(local("output.schema.json")),
        cases={k: read(local(f"cases/{name(k)}.json")) for k in keys},
        repeat=repeat,
    )


def build(frozen: Frozen) -> tuple[Purpose, tuple[PurposeBinding, Budget], list[Row]]:
    exp = frozen.experiment
    name(exp.id)
    if not frozen.instructions.strip() or not frozen.cases:
        raise ValueError("指令或样本为空")
    if len(frozen.cases) * frozen.repeat > exp.limits.max_requests:
        raise ValueError("计划超过请求上限")
    encoded = canonical_json(frozen.model_dump(mode="json"))
    if safe(encoded) != encoded:
        raise ValueError("实验中含疑似凭据，请先移除")
    output_model = contract(frozen.output_schema, "LabOutput")
    check_paths(exp.references, frozen.output_schema)
    input_model = (
        contract(frozen.input_schema, "LabInput") if frozen.input_schema is not None else None
    )
    samples: list[Row] = []
    for key, data in frozen.cases.items():
        try:
            if not data:
                raise ValueError("输入为空")
            if input_model:
                validate(input_model, data, "input")
            validate_refs(exp.references, data)
        except ValueError as exc:
            raise ValueError(f"样本 {key} · {exc}") from None
        samples.append(dict(case=key, manual={"prompt": canonical_json(data)}))

    def ref(kind: str) -> Ref:
        return Ref(owner="lab", type=kind, id=exp.id, version=exp.version)

    purpose = Purpose(
        "lab_explore",
        ref("contract"),
        ref("prompt"),
        ref("schema"),
        output_model,
    )
    # 只复用已登记连接及模型组合。实验文件不能提供 URL 或凭据。
    old = os.getenv("M1_MODEL_PROVIDER")
    os.environ["M1_MODEL_PROVIDER"] = exp.model.provider
    try:
        profile = model_profile("unit_teaching" if exp.model.thinking == "high" else "material")
    finally:
        if old is None:
            del os.environ["M1_MODEL_PROVIDER"]
        else:
            os.environ["M1_MODEL_PROVIDER"] = old
    if (profile.model, profile.thinking) != (exp.model.name, exp.model.thinking):
        raise ValueError("模型与推理档不符合当前受控配置")
    binding = PurposeBinding(
        contract_ref=purpose.contract_ref,
        prompt_ref=purpose.prompt_ref,
        schema_ref=purpose.schema_ref,
        tool_refs=[],
        profile=profile,
    )
    output = min(exp.limits.max_output_tokens, HIGH_OUTPUT_TOKENS)
    budget = Budget(
        max_model_requests=1,
        max_tool_attempts=0,
        max_repairs=0,
        max_input_tokens=64000,
        max_output_tokens=output,
        max_total_tokens=64000 + output,
        max_input_bytes=8 * 1024**2,
        max_result_bytes=1024**2,
        finalize_reserve_seconds=15,
    )
    rows = runner.plan(
        samples, purpose, frozen.instructions, f"v{exp.version}", "explore", frozen.repeat
    )
    for i, row in enumerate(rows):
        seq = i % frozen.repeat + 1
        row.update(
            id=name(f"{row['case']}-r{seq:02}"),
            round=seq,
            label=exp.question,
            references=[r.model_dump() for r in exp.references],
            input_schema=frozen.input_schema,
            output_schema=frozen.output_schema,
        )
    return purpose, (binding, budget), rows


def verify(row: Row, output_model: type[BaseModel], refs: list[Reference]) -> None:
    """从适配器保留的首次响应复查，明确区分传输失败、结构错误及越界引用。"""
    row.pop("output", None)
    response = next((a["response"] for a in row["attempts"] if a.get("response")), None)
    if not response:
        return
    if response.get("finish_reason") == "length":
        row.update(state="failed", reason="输出截断")
        return
    calls = [p for p in response["parts"] if p.get("part_kind") == "tool-call"]
    try:
        if len(calls) != 1 or calls[0].get("tool_name") != "submit_candidate":
            raise ValueError("需要一次完整的结构化提交")
        args = calls[0].get("args")
        data = json.loads(args) if isinstance(args, str) else args
        validate(output_model, data, "output")
    except ValueError as exc:
        row.update(state="invalid", reason=str(exc))
        return
    if row["state"] == "failed" and not row.get("rechecked"):
        return
    row.update(output=data, state="schema", reason="")
    try:
        validate_refs(refs, json.loads(row["prompt"]), data)
    except ValueError as exc:
        row.update(state="review", reason=str(exc))


def folder_for(run: str) -> Path:
    return runner.ROOT / "experiments" / name(run)


async def preview(frozen: Frozen) -> tuple[list[Row], Row]:
    purpose, local, rows = build(frozen)
    fingerprints: Row = {}
    for row in rows:
        await runner.run_one(row, purpose, True, local)
        if row["state"] != "preview":
            raise ValueError(f"{row['id']} 无法预览 · {row['reason']}")
        attempt = row["attempts"][0]
        row["wire"] = signature(attempt["request"])
        row["estimate"] = attempt["estimate"]
        fingerprints[row["id"]] = signature([row["wire"], row["settings"], row["schema"]])
    return rows, fingerprints


async def freeze(frozen: Frozen, run: str) -> None:
    rows, hashes = await preview(frozen)
    doc = dict(
        format=1,
        snapshot=frozen.model_dump(mode="json"),
        requests=hashes,
        versions={k: version(k) for k in ("pydantic", "pydantic-ai-slim")},
    )
    folder = folder_for(run)
    folder.mkdir(parents=True, exist_ok=False)
    for row in rows:
        dump(folder / (row["id"] + ".json"), row)
    dump(folder / "plan.snapshot", dict(**doc, digest=signature(doc)))
    print(
        folder,
        len(rows),
        "次计划请求，预计输入上界",
        sum(r["estimate"] for r in rows),
        "每次输出上限",
        rows[0]["settings"]["max_tokens"],
    )


async def execute(plan: str, run: str) -> bool:
    """实际发送前先复验整批，HTTP 钩子再次核对每份请求并按批次扣减。"""
    saved = read(folder_for(plan) / "plan.snapshot")
    if saved.pop("digest", None) != signature(saved) or saved["format"] != 1:
        raise ValueError("计划记录已改变，请重新预览")
    frozen = Frozen.model_validate(saved["snapshot"])
    previews, hashes = await preview(frozen)
    if hashes != saved["requests"]:
        raise ValueError("请求或模型配置已变化，请重新预览")
    purpose, local, rows = build(frozen)
    if not model_credential(local[0].profile.credential_ref):
        raise ValueError("当前模型未配置凭据，未发送请求")
    folder = folder_for(run)
    folder.mkdir(parents=True, exist_ok=False)
    remaining = frozen.experiment.limits.max_requests
    sent: set[str] = set()

    def reserve(body: Row) -> None:
        nonlocal remaining
        if signature(body) != expected or current in sent or remaining <= 0:
            raise AIRejected("unexpected_request")
        remaining -= 1
        sent.add(current)

    for row, planned in zip(rows, previews, strict=True):
        current = row["id"]
        expected = planned["wire"]
        row.update(wire=expected, plan=plan, estimate=planned["estimate"])
        if remaining <= 0:
            row.update(state="skipped", reason="达到请求上限", attempts=[])
        else:
            await runner.run_one(row, purpose, False, local, reserve)
            verify(row, purpose.output, frozen.experiment.references)
        dump(folder / (current + ".json"), row)
        print(current, row["state"], flush=True)
    print("本批实际外发", len(sent), "次")
    return all(r["state"] == "schema" for r in rows)


def recheck(source: str, folder: Path, run: str) -> bool:
    """仅替换输出结构与引用检查，原始输入、指令和响应沿用原记录。"""
    rows = records(source)
    if any(r.get("context") != "explore" or not r.get("plan") for r in rows):
        raise ValueError("仅可重验探索运行记录")
    cfg = Experiment.model_validate(read(folder / "experiment.json"))
    schema = read(folder / "output.schema.json")
    output_model = contract(schema, "LabOutput")
    check_paths(cfg.references, schema)
    for row in rows:
        validate_refs(cfg.references, json.loads(row["prompt"]))
    target = folder_for(run)
    target.mkdir(parents=True, exist_ok=False)
    for row in rows:
        row.update(
            rechecked=source,
            prior=dict(
                state=row["state"],
                reason=row["reason"],
                schema=row["schema"],
                references=row["references"],
            ),
            references=[r.model_dump() for r in cfg.references],
            output_schema=schema,
            schema=signature(output_model.model_json_schema()),
        )
        verify(row, output_model, cfg.references)
        dump(target / (name(row["id"]) + ".json"), row)
    return all(r["state"] == "schema" for r in rows)
