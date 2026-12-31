"""从评审文档生成离线目录，校验入口、流程和全局证据引用。仅写入本目录的 catalog.js。"""
import argparse
import json
import re
from pathlib import Path

HERE = Path(__file__).resolve().parent
CLIENT = HERE.parents[4] / "src/m1/clients/src"


def require(ok, error):
    if not ok:
        raise SystemExit(error)


def rows(filename, columns):
    section = ""
    for line in (HERE / filename).read_text(encoding="utf-8").splitlines():
        if line.startswith("### "):
            section = line[4:]
        if not line.startswith("|"):
            continue
        cells = [s.strip() for s in line.strip("|").split("|")]
        if not re.fullmatch(r"[ASFRDG]\d+", cells[0]):
            continue
        keys = columns.get((cells[0][0], len(cells)), columns.get(cells[0][0], []))
        require(len(cells) == len(keys) and all(cells), f"{filename} 字段缺失 {line}")
        yield dict(zip(keys, cells), group=section)


def sources():
    paths = {}
    for file in sorted(CLIENT.rglob("*.vue")):
        if "ui" in file.parts:
            continue
        name = file.stem if file.stem != "App" else file.parent.name.title() + "App"
        require(name not in paths, f"同名组件 {name}")
        paths[name] = file.relative_to(CLIENT).as_posix()
    pending = [CLIENT / role / "main.ts" for role in ("admin", "student")]
    used = set()
    while pending:
        file = pending.pop()
        if file in used:
            continue
        used.add(file)
        for rel in re.findall(r"""['"](\.[^'"\n ]+\.vue)['"]""", file.read_text(encoding="utf-8")):
            target = (file.parent / rel).resolve()
            require(target.is_file(), f"{file} 无法定位 {rel}")
            pending.append(target)
    return {key: value for key, value in paths.items() if CLIENT / value in used}


def global_review(ids):
    filename = "Stage1_Global_Review.md"
    entries = rows(filename, {"D": "id title question proposal tradeoff".split(),
                              ("D", 3): "id state boundary".split(),
                              "G": "id topic path result evidence suggestion refs photos".split()})
    topics, findings = {}, []
    for row in entries:
        key = row["id"]
        if "state" in row:
            require(key in topics and "state" not in topics[key], f"议题状态有误 {key}")
            topics[key].update(row)
            continue
        if key.startswith("D"):
            require(key not in topics, f"议题重复 {key}")
            topics[key] = row
            continue
        row["refs"] = row["refs"].split()
        require(set(row["refs"]) <= ids, f"全局评审引用失效 {key}")
        pics = re.findall(r"\[([^\]]+)\]\(\.\./\.\./\.\./\.\./\.\./output/playwright/m1-ui1/([\w-]+\.png)\)", row["photos"])
        require(pics and len(pics) == row["photos"].count(".png"), f"截图位置不合法 {key}")
        row["photos"] = pics
        findings.append(row)
    require(all("state" in d for d in topics.values()), "议题缺少确认状态")
    require(set(topics) == {f["topic"] for f in findings}, "全局议题与证据不对应")
    require(findings and len(findings) == len({f["id"] for f in findings}), "走查编号缺失或重复")
    return dict(topics=list(topics.values()), findings=findings)


def catalog():
    page = "id name type entry actions states expect source".split()
    flow = "id name entry steps states expect".split()
    items = list(rows("Inventory.md", {"A": page, "S": page, "F": flow}))
    rules = list(rows("Review_Standard.md", {"R": "id name how example".split()}))
    ids = [item["id"] for item in items + rules]
    require(len(ids) == len(set(ids)), "编号重复")
    require([r["id"] for r in rules] == [f"R{i}" for i in range(1, 10)], "九项准则不完整")
    pages = {row["id"] for row in items if "source" in row}
    links, names = set(), set()
    for row in items:
        key = row["id"]
        require(re.fullmatch(r"[SAF]\d{2,}", key) and row["group"], f"编号或分组不合规 {key}")
        if key in pages:
            row["side"] = "学生端" if key.startswith("S") else "管理端"
            row["source"] = row["source"].split()
            names.update(row["source"])
            continue
        row["side"] = row["group"]
        row["steps"] = [s.split(" ", 1) for s in row["steps"].split(" → ")]
        for step in row["steps"]:
            require(len(step) == 2 and step[0] in pages, f"{key} 步骤无效 {step}")
            links.add(step[0])
        sides = {step[0][0] for step in row["steps"]}
        require(row["side"] == ({"S": "学生端", "A": "管理端"}[next(iter(sides))]
                                if len(sides) == 1 else "跨端联动"), f"{key} 分端不符")
    require(links == pages, f"未覆盖页面 {pages - links}")
    paths = sources()
    require(names == paths.keys(), f"未映射入口或失效引用 {names ^ paths.keys()}")
    print(f"{len(paths)} 个业务组件，{len(pages)} 个对象，{len(items)-len(pages)} 条流程，{len(rules)} 项准则")
    return dict(items=items, rules=rules, paths=paths, review=global_review({x["id"] for x in items}))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="只校验，不生成文件")
    args = parser.parse_args()
    out = HERE / "catalog.js"
    data = json.dumps(catalog(), ensure_ascii=False, indent=2)
    content = "// 由 sync.py 从清单、评审规范与阶段 1 全局评审生成。\nwindow.CATALOG = " + data + ";\n"
    if args.check:
        require(out.is_file() and out.read_text(encoding="utf-8") == content, "请执行 sync.py 更新目录")
    else:
        out.write_text(content, encoding="utf-8", newline="\n")
