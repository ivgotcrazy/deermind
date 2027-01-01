"""校验共享规则与最新 Prompt 正文，指定用途时只创建下一版草稿。

运行 python3 quality/prompt_snapshots.py 检查一致性。修改共享规则后传入用途名，
逐个生成新版本，再由所属 Operation 显式升版。工具不会写入已存在的版本。
"""

import argparse
import re
from pathlib import Path

QUALITY = Path(__file__).resolve().parent
SOURCE = QUALITY.parent / "server/src/deermind"
OWNERS = {
    "neighbors": ("book_kc_catalog", "book_kc_judge"),
    "task": ("book_unit_draft", "book_unit_review", "book_unit_amend", "book_teaching"),
    "transfer": ("book_unit_draft", "book_unit_amend", "book_task_judge"),
    "blank": (
        "book_outline",
        "book_page_review",
        "book_page_proof",
        "book_source_inventory",
        "book_source_compare",
    ),
    "picture": ("book_page_review", "book_page_proof"),
    "role": ("book_page_review", "book_outline"),
    "title": ("book_page_review", "book_outline"),
    "channel": ("generate_supply", "check_supply"),
}


def render(name: str, text: str) -> str:
    """每条规则在所属正文中独占一个二级标题，缺失或重名均拒绝生成。"""
    for key, owners in OWNERS.items():
        if name not in owners:
            continue
        rule = (QUALITY / f"prompt_rules/{key}.md").read_text(encoding="utf-8").strip()
        title = rule.splitlines()[0]
        if not title.startswith("## ") or "\n## " in rule:
            raise ValueError(f"{key}: 共享规则须有且只有一个二级标题")
        pattern = rf"^{re.escape(title)}\n.*?(?=^## |\Z)"
        text, count = re.subn(pattern, lambda _, body=rule: body + "\n\n", text, flags=re.M | re.S)
        if count != 1:
            raise ValueError(f"{name}: {title} 需要恰好出现一次")
    return text.rstrip() + "\n"


def main() -> None:
    """无参数时仅比较。固定版本的运行不依赖本工具或可变的规则文件。"""
    names = sorted({name for owners in OWNERS.values() for name in owners})
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("name", nargs="?", choices=names)
    selected = parser.parse_args().name
    drift = []
    for name in [selected] if selected else names:
        (folder,) = SOURCE.glob(f"**/prompts/{name}")
        version = max(int(p.name[1:]) for p in folder.glob("v[0-9]*") if p.is_dir())
        current = folder / f"v{version}"
        if selected and {p.name for p in current.iterdir()} != {"instructions.md"}:
            raise ValueError(f"{name}: 多片段用途须逐个核对片段")
        before = (current / "instructions.md").read_text(encoding="utf-8")
        after = render(name, before)
        if after == before:
            continue
        if not selected:
            drift.append(name)
            continue
        target = folder / f"v{version + 1}"
        target.mkdir()
        with (target / "instructions.md").open("x", encoding="utf-8", newline="\n") as stream:
            stream.write(after)
        print(f"{name}: 已生成 v{version + 1}，请核对差异并更新用途登记")
    if drift:
        raise SystemExit("共享规则与最新版本不一致: " + ", ".join(drift))


if __name__ == "__main__":
    main()
