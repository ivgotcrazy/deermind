"""从 src/m1 使用 server/.venv/bin/python -m quality.prompt_lab。"""

import argparse
import asyncio
import logging
import os
import sys
from pathlib import Path

from deermind.bootstrap.model_config import model_credential
from deermind.product.materials.anchors import signature
from pydantic import ValidationError

from .anchors import samples
from .runner import ROOT, Row, dump, execute, inputs, instructions, name, plan, purposes, records
from .transport import material_settings


def parser() -> argparse.ArgumentParser:
    cli = argparse.ArgumentParser(description="DeerMind Prompt Lab · 本地独立实验")
    actions = cli.add_subparsers(dest="action", required=True)
    assembly = actions.add_parser("verify-assembly", help="仅离线核对绑定、适配器请求和候选")
    assembly.add_argument("--output", type=Path, required=True)
    assembly.add_argument(
        "--pages", type=Path, required=True, help="第一节原图目录，005.jpg 和 006.jpg"
    )
    workbench = actions.add_parser("workbench", help="本地回放提炼并展示同版实验差异")
    workbench.add_argument("--source", type=Path, required=True)
    workbench.add_argument("--other", type=Path)
    workbench.add_argument("--output", type=Path, required=True)
    questions = actions.add_parser("verify-questions", help="离线重放教材原题的双轮识别与装配")
    questions.add_argument("--source", type=Path, required=True)
    questions.add_argument("--original", type=Path, required=True)
    originals = actions.add_parser("verify-originals", help="按顺序重放单份原件 PDF 与裁图")
    originals.add_argument("--source", type=Path, required=True)
    originals.add_argument("--original", type=Path, required=True)
    replay = actions.add_parser("verify-extraction", help="离线比对正式提炼快照与自动原稿")
    replay.add_argument("--source", type=Path, required=True)
    replay.add_argument("--original", type=Path, required=True)
    make = actions.add_parser("snapshot", help="从本地同版教材和任务导出制作样本")
    make.add_argument("--source", type=Path, required=True)
    make.add_argument("--dataset", required=True)
    for field in ("subject", "grade", "chapter"):
        make.add_argument("--" + field, required=True)
    for action in ("preview", "run"):
        p = actions.add_parser(
            action, help="只预览，不联网" if action == "preview" else "向模型发送所选样本"
        )
        p.add_argument("--name", required=True)
        p.add_argument("--prompt", help="正式用途，默认 anchor_generate")
        source = p.add_mutually_exclusive_group(required=True)
        source.add_argument("--dataset")
        source.add_argument("--input", type=Path, help="手工样本或导出的文本请求")
        source.add_argument("--from-run", help="接续上一步可用结果")
        source.add_argument("--replay", help="使用原指令及原输入重新执行")
        source.add_argument("--experiment", type=Path, help="本地实验目录，仅预览")
        source.add_argument("--plan", help="运行已冻结的探索计划")
        p.add_argument("--case", action="append")
        p.add_argument("--version", help="current、v1 等版本或 draft")
        p.add_argument("--instructions", type=Path, help="自定义固定指令")
        p.add_argument("--parts", nargs="+")
        p.add_argument("--context", choices=["current", "full"])
        p.add_argument("--provider", choices=["openai", "deepseek"])
        p.add_argument("--model")
        p.add_argument(
            "--thinking", choices=["disabled", "high"], help="Flash 思考档，默认关闭，重放沿用原档"
        )
        p.add_argument("--repeat", type=int, default=1)
        p.add_argument("--jobs", type=int, choices=range(1, 5), default=1)
    check = actions.add_parser("recheck", help="离线重验已有探索结果")
    check.add_argument("--source", required=True)
    check.add_argument("--experiment", type=Path, required=True)
    check.add_argument("--name", required=True)
    for action in ("report", "compare"):
        p = actions.add_parser(action)
        p.add_argument(
            "--price",
            nargs=2,
            type=float,
            metavar=("INPUT", "OUTPUT"),
            help="每百万输入与输出 token 的人民币单价",
        )
        if action == "compare":
            p.add_argument("--baseline", required=True)
            p.add_argument("--candidate", required=True)
        else:
            p.add_argument("experiment")
    return cli


def main() -> int:
    os.umask(0o077)
    os.environ["M1_MATERIAL_MODEL_ENABLED"] = "true"
    args = parser().parse_args()
    if args.action == "verify-assembly":
        from .verification import verify

        os.environ["M1_STUDENT_MODEL_ENABLED"] = "true"
        return asyncio.run(verify(args.pages, args.output))
    if args.action == "workbench":
        from .extraction import local_encode
        from .workbench import report as workbench

        return workbench(args.source, args.other, args.output, local_encode())
    if args.action == "verify-questions":
        from .questions import verify as verify_questions

        return verify_questions(args.source, args.original)
    if args.action == "verify-originals":
        from .originals import verify as verify_originals

        return verify_originals(args.source, args.original)
    if args.action == "verify-extraction":
        from .extraction import verify

        return verify(args.source, args.original)
    if args.action == "snapshot":
        data = samples(
            args.source, dict(subject=args.subject, grade=args.grade, chapter=args.chapter)
        )
        folder = ROOT / "datasets" / name(args.dataset)
        folder.mkdir(parents=True, exist_ok=False)
        for key, s in data.items():
            dump(folder / (key + ".json"), s.model_dump(mode="json"))
        print(folder, len(data))
        return 0
    if args.action in ("report", "compare"):
        from .report import report

        print(
            report(
                [args.experiment] if args.action == "report" else [args.baseline, args.candidate],
                args.price,
            )
        )
        return 0
    if args.action == "recheck" or args.experiment or args.plan:
        from . import explore

        if args.action == "recheck":
            return int(not explore.recheck(args.source, args.experiment, args.name))
        if (
            args.prompt
            or args.provider
            or args.model
            or args.thinking
            or args.parts
            or args.context
            or args.version
            or args.instructions
            or args.jobs != 1
        ):
            raise ValueError("探索实验仅使用实验目录中的配置，串行执行")
        if args.action == "preview" and args.experiment:
            logging.getLogger("ai").setLevel(logging.ERROR)
            frozen = explore.load(args.experiment, args.case or [], args.repeat)
            asyncio.run(explore.freeze(frozen, args.name))
            return 0
        if args.action == "run" and args.plan and not args.case and args.repeat == 1:
            return int(not asyncio.run(explore.execute(args.plan, args.name)))
        raise ValueError("请先 preview --experiment，再 run --plan，运行时不能更改样本或次数")
    args.prompt = args.prompt or "anchor_generate"
    if args.prompt not in purposes():
        raise ValueError("未知用途，可选 " + ", ".join(sorted(purposes())))
    if not 1 <= args.repeat <= 50:
        raise ValueError("重复次数应为 1–50")
    row: Row = {}
    if args.replay:
        if args.version or args.context or args.instructions or args.parts:
            raise ValueError("重放使用原指令和输入，不可覆盖")
        old = records(args.replay)
        if any(item.get("context") == "explore" for item in old):
            raise ValueError("探索实验请用 run --plan 运行冻结计划")
        row = next((r for r in old if "settings" in r), row)
        if not row:
            raise ValueError("此实验没有可重放的输入")
        args.context = row["context"]
        args.prompt = row["purpose"]
        args.version = row["version"] if row["version"] == "draft" else "current"
        args.provider = args.provider or row["settings"]["provider"]
        if args.provider == row["settings"]["provider"]:
            args.model = args.model or row["settings"]["model"]
            args.thinking = args.thinking or row["settings"].get("thinking")
        data = [
            dict(
                case=r["id"],
                label=r.get("label", r["id"]),
                manual={"prompt": r["prompt"]},
                sample=r.get("sample"),
                task=r.get("task"),
            )
            for r in old
            if not r.get("skip")
        ]
    else:
        data = inputs(args.dataset, args.from_run, args.input)
    if args.parts and (args.instructions or args.version == "draft"):
        raise ValueError("不能同时指定本地指令与正式片段")
    if args.provider:
        os.environ["M1_MODEL_PROVIDER"] = args.provider
    if args.model:
        os.environ["M1_" + os.getenv("M1_MODEL_PROVIDER", "deepseek").upper() + "_MODEL"] = (
            args.model
        )
    if args.case:
        data = [r for r in data if r["case"] in args.case]
    version = args.version or "current"
    purpose, body = instructions(args.prompt, version, args.instructions, args.parts)
    if args.replay:
        if signature(purpose.output.model_json_schema()) != row["schema"]:
            raise ValueError("当前输出合同已改变，无法精确重放")
        body = row["instructions"]
        version = row["version"]
    elif args.input and not (args.instructions or args.parts or args.version):
        original = data[0].get("manual", {}).get("instructions")
        if isinstance(original, str):
            if not original.strip():
                raise ValueError("导出请求的指令为空")
            body = original
            version = "export"
    context = args.context or ("full" if version == "draft" else "current")
    planned = plan(data, purpose, body, version, context, args.repeat)
    for item in planned:
        if args.replay:
            item["prompt_version"] = row.get("prompt_version")
            item["version"] = row["version"]
        elif args.instructions or version == "export":
            item["prompt_version"] = None
            if args.instructions and version != "draft":
                item["version"] = "custom"
    preview = args.action == "preview"
    if preview:
        logging.getLogger("ai").setLevel(logging.ERROR)
    local = material_settings(purpose, args.thinking)
    profile = local[0].profile
    if not preview and not model_credential(profile.credential_ref):
        raise ValueError("请配置凭据环境变量 " + profile.credential_ref)
    folder = ROOT / "experiments" / name(args.name)
    print(folder, profile.model, profile.thinking, len(planned), flush=True)
    asyncio.run(execute(planned, purpose, folder, preview, args.jobs, local))
    return int(any(r["state"] in {"failed", "invalid"} for r in planned))


if __name__ == "__main__":
    try:
        sys.exit(main())
    except ValidationError as e:
        sys.exit(
            "输入不符合合同："
            + str(e.errors(include_input=False, include_context=False, include_url=False)[:2])
        )
    except (ValueError, OSError, KeyError, StopIteration) as e:
        sys.exit(str(e))
