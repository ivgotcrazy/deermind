"""错题本第 0 阶段。默认只读清单，--run 补收并解析，--run --item 新题号单题续跑。

仅在清理完成的隔离副本运行。以正式执行记录和题版为准，进度文件仅供验收，
不保存教材正文、图片或答案。审核决定始终由管理员在正式界面操作。
"""

import argparse
import fcntl
import json
import os
import re
import subprocess
import time
from collections import Counter
from pathlib import Path
from uuid import UUID

from local_api import Admin, Record
from review import BATCH, require_stage

ACTIVE = {"ready", "running", "waiting"}
RETRY = {"failed", "cancelled"}
SQL = """
BEGIN ISOLATION LEVEL REPEATABLE READ READ ONLY;
SELECT jsonb_build_object(
    'course', c.course_id, 'book', b.textbook_id, 'tree', t.edition_id,
    'number', t.number, 'revision', t.revision, 'model', e.edition_id,
    'anchor', (SELECT item_id FROM domain.anchor_reference WHERE edition_id=e.edition_id
               ORDER BY item_id LIMIT 1),
    'old_ids', (SELECT jsonb_agg(item_id) FROM notebook_rebuild.old_items),
    'old', (SELECT jsonb_object_agg(question_node_id,item_id) FROM notebook_rebuild.old_roots),
    'jobs', (SELECT jsonb_object_agg(item,job) FROM (
        SELECT input_ref->>'id' AS item,
               jsonb_agg(jsonb_build_object('id',execution_id,'state',state)
                         ORDER BY created_at) AS job
        FROM runtime.executions WHERE scope_id=c.course_id
          AND entry_ref='product.parse_textbook_item'
        GROUP BY input_ref->>'id') q))
FROM notebook_rebuild.run r CROSS JOIN notebook_rebuild.old_batch o
JOIN product.material_edition e ON e.edition_id=o.edition_id
JOIN product.material_edition t ON t.edition_id=e.tree_id AND t.textbook_id=e.textbook_id
JOIN product.textbook b ON b.textbook_id=t.textbook_id
JOIN product.course c ON c.course_id=b.course_id
WHERE current_database()='deermind_nb_01' AND r.phase='cleaned'
  AND r.manifest=:'manifest' AND r.batch_id=:'batch' AND NOT c.deleted
  AND t.kind='tree' AND t.status='published' AND e.kind='extraction' AND e.status='published'
  AND NOT EXISTS (SELECT FROM domain.bank_entry JOIN notebook_rebuild.old_items USING(item_id));
ROLLBACK;
"""


def require(condition: object, message: str) -> None:
    if not condition:
        raise RuntimeError(message)


def snapshot(batch: UUID, manifest: str) -> Record:
    """一次只读查询确认批次，取回旧题根及本批已受理的工作号。"""
    result = subprocess.run(
        [
            "kubectl",
            "-n",
            "deermind-m1",
            "exec",
            "-i",
            "deermind-postgres-0",
            "--",
            "psql",
            "-X",
            "-qAt",
            "-U",
            "postgres",
            "-d",
            "deermind_nb_01",
            "-v",
            "ON_ERROR_STOP=1",
            "-v",
            f"batch={batch}",
            "-v",
            f"manifest={manifest}",
        ],
        input=SQL,
        text=True,
        capture_output=True,
        timeout=180,
        check=True,
        env={**os.environ, "KUBECONFIG": "/etc/rancher/k3s/k3s.yaml"},
    )
    rows = result.stdout.splitlines()
    require(len(rows) == 1, "隔离库清理状态、批次或唯一已发布教材不符")
    return json.loads(rows[0])


def preflight(client: Admin, db: Record, base: str) -> dict[str, Record]:
    """转发端口可能连错服务。只有副本拥有新基准，查到同题同课才允许补收。"""
    anchor = db["anchor"]
    require(anchor and anchor not in db["old_ids"], "没有找到新基准")
    view = client.get_record(f"{base}/{anchor}")
    require(
        view["item_id"] == anchor
        and view["course_id"] == db["course"]
        and view["status"] == "approved"
        and view["selected_version"] == view["version"],
        "隔离 API 的新基准回读不符",
    )
    published: dict[str, Record] = {
        e["edition_id"]: e
        for e in client.get_records(f"/textbooks/{db['book']}/editions")
        if e["status"] == "published" and e["textbook_id"] == db["book"]
    }
    tree = published.get(db["tree"])
    model = published.get(db["model"])
    require(
        tree is not None
        and tree.get("kind") == "tree"
        and tree["number"] == db["number"]
        and tree["revision"] == db["revision"]
        and model is not None
        and model.get("tree_id") == db["tree"],
        "教材或领域模型版不符",
    )
    items = client.get_record(f"{base}/textbook-candidates?tree_id={db['tree']}")["items"]
    roots: dict[str, Record] = {}
    for item in items:
        source = item["source"]
        root = source["question_node_id"]
        require(
            source["kind"] == "textbook"
            and source["tree_id"] == db["tree"]
            and root
            and root not in roots
            and source["page_ids"],
            "候选题根重复、缺原页或来源不符",
        )
        roots[root] = source
    require(roots and roots.keys() == db["old"].keys(), "新旧教材题根有差异，请先逐根核对")
    return roots


def read_bank(client: Admin, base: str, db: Record, roots: dict[str, Record]) -> dict[str, Record]:
    """按实际来源核对题根，避免依赖补收回执的题序。"""
    url = f"{base}?source=textbook&limit=100"
    bank: dict[str, Record] = {}
    while True:
        page = client.get_record(url)
        for view in page["items"]:
            source = view["content"]["source"]
            root = source["question_node_id"]
            require(
                root in roots
                and source == roots[root]
                and root not in bank
                and view["course_id"] == db["course"]
                and view["item_id"] not in db["old_ids"],
                "课程、教材来源或新题号核对失败",
            )
            bank[root] = view
        if not page["next_cursor"]:
            return bank
        url = f"{base}?source=textbook&limit=100&cursor={UUID(page['next_cursor'])}"


def record(row: Record, view: Record, course: str, source: Record) -> None:
    """核对解析写回及人工核验状态。只摘录编号、缺项数和配图数量。"""
    data = view["content"]
    version, revision = view["version"], view["revision"]
    require(
        view["course_id"] == course
        and view["item_id"] == row["item"]
        and data["source"] == source
        and revision >= version >= 1,
        "解析写回的题目或来源改变",
    )
    approved = view["status"] == "approved"
    require(
        view["selected_version"] == (version if approved else None),
        "题目状态与供选版本不一致",
    )
    units = data["units"]
    row.update(
        version=version,
        revision=revision,
        status=view["status"],
        type=data["question_type"],
        units=len(units),
        missing=len(data["missing_materials"]),
        requires_picture=[u["key"] for u in units if u.get("requires_source_image")],
        required_pictures=sum(p["usage"] != "optional" for p in data.get("pictures", [])),
        solutions=sum(bool(u["solutions"]) for u in units),
        answers=sum(bool(u.get("answer") or u["answer_key"]) for u in units),
        criteria=sum(bool(u["answer_basis"]) for u in units),
    )
    if version == 1:
        require(revision == 1 and view["status"] == "draft", "初始题已被修改，停止自动处理")
    else:
        require(data.get("structured") and units, "新版缺少结构化题目")


def manual_revision(work: Path, current: Record) -> str:
    """失败后人工修订的正式回执必须与重新读取的题版一致。"""
    item = UUID(current["item_id"])
    receipt = work / f"revision-{item}.json"
    require(receipt.is_file(), f"{item} 缺正式修订回执")
    data: Record = json.loads(receipt.read_text())
    saved = data["result"]
    require(
        all(saved[k] == current[k] for k in ("course_id", "item_id", "version", "content"))
        and current["version"] > 1
        and current["content"]["structured"],
        f"{item} 人工修订与回读不符",
    )
    return str(UUID(data["request_ref"]))


def run(
    client: Admin, db: Record, report: Record, path: Path, write: bool, item: str | None
) -> None:
    """正式 API 一次补收，最多同时三题解析。重启接管未结束的工作，已写回题版只读。"""
    base = f"/courses/{db['course']}/items"
    roots = preflight(client, db, base)
    bank = read_bank(client, base, db, roots)
    if write and not item and not bank:
        receipt = client.post_record(f"{base}/textbook-intake?tree_id={db['tree']}")
        bank = read_bank(client, base, db, roots)
        require(
            receipt["created"] == len(roots)
            and not receipt["upgraded"]
            and set(receipt["item_ids"]) == {v["item_id"] for v in bank.values()},
            "补收结果与回读不符",
        )
    require(not bank or bank.keys() == roots.keys(), "补收不完整，先核对异常题根")
    report.update({k: db[k] for k in ("course", "book", "tree", "model", "number", "revision")})
    rows: list[Record] = []
    report["rows"] = rows
    queue: list[Record] = []
    active: list[Record] = []
    jobs_by_item: dict[str, list[Record]] = db["jobs"] or {}
    for root, source in roots.items():
        row: Record = {"root": root, "pages": source["page_ids"], "old": db["old"][root]}
        rows.append(row)
        if not bank:
            continue
        row["item"] = key = bank[root]["item_id"]
        record(row, bank[root], db["course"], source)
        jobs: list[Record] = jobs_by_item.get(key, [])
        row["jobs"] = jobs
        if row["version"] > 1:
            if jobs and jobs[-1]["state"] in ACTIVE:
                # 解析可能恰好在数据库快照和 API 回读之间完成。
                jobs[-1]["state"] = client.get(f"{base}/{key}/parse")
            if jobs and jobs[-1]["state"] in RETRY:
                row["manual_revision"] = manual_revision(path.parent, bank[root])
            else:
                require(jobs and jobs[-1]["state"] == "completed", f"{key} 缺正式解析回执")
        elif jobs and jobs[-1]["state"] in ACTIVE:
            active.append(row)
        else:
            require(not jobs or jobs[-1]["state"] in RETRY, f"{key} 的工作状态与题版不符")
            if not item or item == key:
                queue.append(row)
    require(not item or any(r.get("item") == item for r in rows), "指定新题号不在本批")

    def checkpoint() -> None:
        tmp = path.with_suffix(".tmp")
        tmp.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
        tmp.replace(path)
        counts: Counter[str] = Counter()
        for entry in rows:
            state = entry["jobs"][-1]["state"] if entry.get("jobs") else "idle"
            counts["revised" if entry.get("manual_revision") else state] += 1
        print(json.dumps(dict(counts)), flush=True)

    checkpoint()
    if not write:
        return
    failed: list[str] = []
    deadline = time.monotonic() + 1860
    while queue or active:
        if not active:
            deadline = time.monotonic() + 1860
            for row in queue[:3]:
                key = row["item"]
                job = client.post(f"{base}/{key}/parse?revision={row['revision']}")
                if not isinstance(job, str):
                    raise TypeError("解析接口未返回工作号")
                row["jobs"].append({"id": str(UUID(job)), "state": "ready"})
                active.append(row)
                queue.pop(0)
            checkpoint()
        require(time.monotonic() < deadline, "本组超时，复跑时接续原工作")
        time.sleep(15)
        for row in active.copy():
            url = f"{base}/{row['item']}"
            state = client.get(url + "/parse")
            require(state in ACTIVE | RETRY | {"completed"}, "解析工作状态异常")
            row["jobs"][-1]["state"] = state
            if state in ACTIVE:
                continue
            active.remove(row)
            if state in RETRY:
                failed.append(row["item"])
                continue
            record(row, client.get_record(url), db["course"], roots[row["root"]])
            require(
                row["version"] == row["revision"] == 2 and row["status"] == "draft",
                "解析结束后未生成待核验的新题版",
            )
        checkpoint()
        require(len(failed) < 3, f"已有三题解析未完成，暂停检查配置 {failed}")
    require(not failed, f"可用 --run --item 单题续跑 {failed}")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--batch", type=UUID, required=True)
    parser.add_argument("--manifest", required=True)
    parser.add_argument("--item", type=UUID)
    parser.add_argument("--run", action="store_true")
    args = parser.parse_args()
    work = Path("/root/.local/state/deermind-notebook") / str(args.batch)
    require(os.getenv("WSL_DISTRO_NAME") == "DeerMind-M1", "仅供 DeerMind-M1 使用")
    require(
        re.fullmatch("[0-9a-f]{64}", args.manifest)
        and (work / "manifest").read_text().strip() == args.manifest,
        "清单摘要不符",
    )
    os.umask(0o077)
    os.environ["KUBECONFIG"] = "/etc/rancher/k3s/k3s.yaml"
    with (work / "lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        require(args.batch == BATCH and require_stage() == "cleaned", "隔离端口或批次不符")
        db = snapshot(args.batch, args.manifest)
        report = {"batch": str(args.batch), "manifest": args.manifest}
        run(
            Admin(),
            db,
            report,
            work / "textbook.json",
            args.run,
            str(args.item) if args.item else None,
        )


if __name__ == "__main__":
    main()
