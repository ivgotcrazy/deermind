"""把本地记录编成单文件评审页，不向网页提供文件读取或调用模型的能力。"""

import json
import math
from pathlib import Path
from typing import Any

from deermind.product.materials.anchors import signature

from .runner import ROOT, records, safe


def report(runs: list[str], price: list[float] | None = None) -> Path:
    if len(set(runs)) != len(runs):
        raise ValueError("请选择两个不同实验")
    experiments: dict[str, list[dict[str, Any]]] = {}
    models: set[str] = set()
    for run in runs:
        experiments[run] = records(run)
        for row in experiments[run]:
            if "settings" in row:
                models.add(row["settings"]["model"])
            row["review_key"] = signature(
                [
                    run,
                    row["id"],
                    row["fingerprint"],
                    row.get("settings"),
                    row.get("output"),
                    row["state"],
                    row.get("reason"),
                ]
            )
    if price and (
        len(models) != 1 or len(price) != 2 or any(not math.isfinite(v) or v < 0 for v in price)
    ):
        raise ValueError("估费仅支持同一模型，请提供每百万输入和输出 token 的非负单价")
    data = safe(json.dumps(dict(experiments=experiments, price=price), ensure_ascii=False))
    template = Path(__file__).with_name("report.html").read_text("utf8")
    # 即使模型输出 </script> 也不能越过 JSON 数据块。
    page = template.replace("LAB_REPORT_DATA", data.replace("<", r"\u003c"))
    path = ROOT / "reports" / ("--".join(runs) + ".html")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(page, "utf8")
    return path
