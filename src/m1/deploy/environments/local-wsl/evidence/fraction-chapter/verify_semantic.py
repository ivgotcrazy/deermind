"""按原书预先登记的题组、文字和图中取样点核对导出的 Edition JSON。只读，不向解析器提供答案。"""

import json
import re
import sys
import unicodedata
from collections import defaultdict
from pathlib import Path
from typing import NotRequired, TypedDict


class Clip(TypedDict):
    box: list[int]
    page_id: str


class NodeContent(TypedDict):
    text: NotRequired[str]
    source_clip: NotRequired[Clip]


class Node(TypedDict):
    node_id: str
    parent_id: str | None
    node_kind: str
    covered_page_ids: list[str]
    content: NodeContent | None


class Edition(TypedDict):
    nodes: list[Node]
    pages: list[dict[str, str]]


class Check(TypedDict):
    page: int
    item: str
    missing: list[str]
    visual: list[int]
    node: str | None


# 每行代表一件可单独查找的材料。两个连续的图内点需要同一局部图覆盖；
# 末尾点属于相邻小问或原解，题图不可包含。坐标均按原页千分数。
CASES = {
    2: [
        (
            "折纸平分两份",
            "平均分成2份",
            ["4/5", "几分之几"],
            [(403, 363, 502, 406), (407, 490, 505, 525)],
        ),
        (
            "折纸平分三份",
            "平均分成3份",
            ["4/5", "几分之几"],
            [(113, 713, 511, 747), (113, 862, 513, 893)],
        ),
    ],
    3: [
        ("算后观察", "2/5÷6", ["8/9÷4", "4/15÷12"], []),
        (
            "画涂两问",
            "涂一涂",
            ["4/7", "一半", "5份"],
            [(199, 463, 443, 506), (573, 464, 816, 506)],
        ),
        ("四道计算", "5/6÷4", ["6/13÷3", "8/5÷10", "8/15÷6"], []),
        ("三个乘法填空", "×5=1/2", ["×2=5/9", "1/4"], []),
        ("巧克力", "巧克力", ["1/2", "3份", "画一画"], []),
    ],
    4: [
        (
            "分饼四问",
            "同样大.{0,4}饼",
            ["每2张", "每1张", "每1/2张", "每1/3张"],
            [
                (285, 201, 414, 207),
                (180, 271, 327, 284, 632, 280),
                (575, 271, 721, 284, 253, 280),
                (181, 405, 329, 416, 640, 409),
                (576, 403, 740, 416, 250, 409),
            ],
        ),
        ("面积表", "表格", ["面积", "宽", "长", "算式"], [(130, 678, 800, 863)]),
    ],
    5: [
        ("计算注意事项", "注意些什么|5÷1/6", ["2/5÷3/4", "5/12÷10"], []),
        ("黑板证明", "转化为乘法计算|逆运算", ["逆运算", "等式"], [(379, 483, 707, 633)]),
        ("迁移说明", "智慧老人|说明4÷2", ["4÷2", "1/2"], [(338, 787, 489, 888)]),
    ],
    6: [
        (
            "两道分饼题",
            "2张同样大",
            ["2/3", "6张", "3/4"],
            [(194, 232, 330, 247), (181, 330, 603, 348)],
        ),
        ("分数计算", "2/3÷1/5", ["4/9÷2/3", "8/3÷4", "14÷7/5"], []),
        ("圈出得数", "得数大于6", ["6÷3/5", "6÷5/3"], []),
        ("比大小", "里填|填上", ["8/11", "7/12"], []),
        ("面积图说理", "结合下图|结合图", ["1/2", "1/4", "1/8", "1/16"], [(166, 757, 380, 890)]),
    ],
    7: [
        ("从跳绳人数求整体", "跳绳", ["6", "2/9", "27", "总人数"], [(611, 480, 859, 537)]),
    ],
    8: [
        ("倒果汁", "果汁", ["4瓶", "1/2"], []),
        ("蜗牛", "蜗牛", ["10分钟", "2/5"], []),
        ("光速", "玻璃", ["20万", "2/3"], []),
        ("衣服原价", "八折", ["原价", "56"], []),
        ("鸭鹅孵化期", "孵化期", ["21", "3/4", "14/15"], []),
        ("两代身高", "聪聪", ["150", "15/16", "8/9"], []),
        ("长颈鹿", "长颈鹿", ["2", "2/5"], []),
    ],
    9: [
        ("计数单位对照", "发现.{0,5}联系|40÷2", ["40÷2", "0.4÷2", "4/7÷2"], [(184, 340, 807, 400)]),
        ("未回答的探究", "小数除法", ["倒数", "吗"], []),
        ("给圆分份", "一个圆", ["3/4", "2份"], [(301, 848, 358, 886)]),
        ("每天看书", "冬冬", ["3天", "3/5"], [(600, 852, 858, 861)]),
    ],
    10: [
        ("观察商", "商和除数", ["3/4÷3", "3/4÷1"], []),
        ("六组比较", "里填|填上", ["4/5", "5/6", "2/3"], []),
        ("八道运算", "8×1/4", ["3/4÷4", "9/4÷3/2", "100×8/15"], []),
        ("竖列对应填空", "填一填", ["15/8", "18"], [(160, 501, 790, 624)]),
        ("卫星与飞船", "宇宙飞船", ["5.2", "2/3"], []),
        ("高铁", "高铁", ["5小时", "5/8"], []),
    ],
}


def compact(text: str) -> str:
    return re.sub(r"\s+|[\\$]", "", unicodedata.normalize("NFKC", text))


def audit(edition: Edition) -> list[Check]:
    children: defaultdict[str | None, list[Node]] = defaultdict(list)
    for node in edition["nodes"]:
        children[node["parent_id"]].append(node)

    def subtree(node: Node) -> list[Node]:
        return [node, *(part for child in children[node["node_id"]] for part in subtree(child))]

    def covered(boxes: list[list[int]], points: tuple[int, ...]) -> bool:
        x, y, xx, yy, *excluded = points
        return any(
            a <= x
            and b <= y
            and c >= xx
            and d >= yy
            and not (excluded and a <= excluded[0] <= c and b <= excluded[1] <= d)
            for a, b, c, d in boxes
        )

    pages = {p["printed"]: p["page_id"] for p in edition["pages"]}
    results = []
    for number, cases in CASES.items():
        page = pages.get(str(number))
        for name, match, required, anchors in cases:
            attempts = []
            for node in edition["nodes"]:
                if node["node_kind"] in {"book", "unit", "chapter", "section", "heading", "group"}:
                    continue
                if page not in node["covered_page_ids"]:
                    continue
                parts = subtree(node)
                texts = [compact((p["content"] or {}).get("text", "")) for p in parts]
                if not re.search(match, "".join(texts)):
                    continue
                boxes = [
                    clip["box"]
                    for p in parts
                    if (clip := (p["content"] or {}).get("source_clip"))
                    and clip["page_id"] == page
                    and clip["box"] != [0, 0, 1000, 1000]
                ]
                combined = "".join(texts)
                missing = [s for s in required if s not in combined]
                if name == "黑板证明" and re.search(r"(?:2/3|3/4)÷3/4", combined):
                    missing.append("板书被除数转写错误")
                if name == "从跳绳人数求整体" and (
                    node["node_kind"] != "example"
                    or sum(p["node_kind"] == "solution" for p in parts) < 3
                ):
                    missing.append("一道例题下的三种原解")
                visual = [i + 1 for i, pts in enumerate(anchors) if not covered(boxes, pts)]
                attempts.append(
                    (len(missing) + len(visual), len(parts), missing, visual, node["node_id"])
                )
            if attempts:
                _, _, missing, visual, key = min(attempts)
            else:
                missing, visual, key = ["未定位到完整对象"], list(range(1, len(anchors) + 1)), None
            results.append(dict(page=number, item=name, missing=missing, visual=visual, node=key))
    return results


def relations(edition: Edition) -> dict[str, bool]:
    """比对少数会被文字或取样点命中掩盖的错误，标准来自原书。"""
    nodes = edition["nodes"]
    page = {int(p["printed"]): p["page_id"] for p in edition["pages"] if p["printed"]}

    def text(n: Node) -> str:
        return compact((n["content"] or {}).get("text", ""))

    def local(number: int) -> list[Node]:
        return [n for n in nodes if n["covered_page_ids"] == [page.get(number)]]

    def children(n: Node, kind: str) -> list[Node]:
        return [c for c in nodes if c["parent_id"] == n["node_id"] and c["node_kind"] == kind]

    def questions(number: int, phrase: str, count: int) -> bool:
        for n in local(number):
            subs = children(n, "subquestion")
            boxes = [(s["content"] or {}).get("source_clip") for s in subs]
            if (
                phrase in text(n)
                and len(subs) == count
                and len({tuple(c["box"]) for c in boxes if c is not None}) == count
            ):
                return True
        return False

    unit = [n for n in nodes if n["node_kind"] == "unit"]
    labels = {text(c) for u in unit for c in children(u, "section")}
    voices = "".join(map(text, local(8)))
    review = "".join(map(text, local(9)))
    return {
        "单元及四节归属": len(unit) == 1
        and labels == {"分数除法(一)", "分数除法(二)", "分数除法(三)", "整理与复习"},
        "两张作答底图分别归问": questions(3, "涂一涂", 2),
        "四张分组图逐问绑定": questions(4, "同样大", 4),
        "两道分饼练习各有图": questions(6, "算一算", 2),
        "同一道跳绳题下三种列式原解": any(
            "跳绳" in text(n) and len(children(n, "solution")) == 3 for n in local(7)
        ),
        "鸡鸭鹅与发言一一对应": all(
            re.search(s, voices) is not None
            for s in (
                r"鸡说.{0,10}我的孵化期是21",
                r"鸭说.{0,10}鸡的孵化期是我的3/4",
                r"鹅说.{0,10}鸭的孵化期是我的14/15",
            )
        ),
        "计数单位表达与原图一致": all(s in review for s in ("2个10", "2个0.1", "2个1/7"))
        and not re.search(r"把(?:40|0\.4|4/7)表示为2个", review),
    }


if __name__ == "__main__":
    edition = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8-sig"))
    report = audit(edition)
    for item in report:
        print(
            f"{item['page']:2} {item['item']}　缺文本 {item['missing']}　缺图取样 {item['visual']}"
        )
    passed = sum(not item["missing"] and not item["visual"] for item in report)
    print(f"初筛 {passed}/{len(report)}。仍须核对原解归属、说话者、算式与实际选区边缘。")
    critical = relations(edition)
    failures = [name for name, matched in critical.items() if not matched]
    print(f"关系复核 {sum(critical.values())}/{len(critical)}，未通过：{failures}")
    sys.exit(passed != len(report) or not all(critical.values()))
