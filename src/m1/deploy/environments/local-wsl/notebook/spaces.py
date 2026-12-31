"""第 0 阶段合成学生空间。清理前先只读留存开通清单，清理后 --run，再 --verify。

只经正式学生入口开通新空间。固定请求号使超时重试不会产生额外进入事件。
不读取旧学习正文，不保存账号凭据，不为验收修改密码或直接写表。
"""

import argparse
import fcntl
import json
import os
import re
import subprocess
from hashlib import sha256
from pathlib import Path
from typing import Any
from urllib.parse import urlencode
from uuid import UUID, uuid5

from local_api import CONFIG, Admin, Session
from review import BATCH, require_stage

type Record = dict[str, Any]
FILES = (
    "accounts.json",
    "question-type-qt-a.json",
    "question-type-qt-b.json",
    "question-type-qt-c.json",
    "question-type-qt-detect1.json",
)
SQL = """
BEGIN ISOLATION LEVEL REPEATABLE READ READ ONLY;
WITH spaces AS (
  SELECT o.space_id AS old, o.student_id AS student, o.textbook_id AS book,
         o.target_id AS target, h.current_application_ref AS application,
         a.target_basis_ref AS basis,
         encode(sha256(convert_to(p.login_identifier,'UTF8')), 'hex') AS fingerprint,
         s.space_id AS space, d.adoption_id AS adoption, d.adoption_seq AS seq,
         d.application_ref AS adopted, d.target_basis_ref AS adopted_basis,
         (SELECT r.request_id FROM runtime.events e JOIN product.command_receipt r
             ON r.request_ref=e.correlation_id AND r.action='product.open_learning_space'
             WHERE e.scope_id=s.space_id AND e.scope_kind='learning_space'
               AND e.event_type='LearningSpaceCreated') AS request,
         (SELECT image_id FROM interaction.answer_images WHERE scope_id=o.space_id
            AND status='bound' ORDER BY image_id LIMIT 1) AS image
  FROM notebook_rebuild.old_spaces o
  JOIN product.accounts p ON p.account_id=o.student_id AND p.role='student' AND p.status='active'
  JOIN product.application_head h ON h.textbook_id=o.textbook_id AND h.target_id=o.target_id
  JOIN product.course_application a ON a.application_id=h.current_application_ref
  JOIN notebook_rebuild.old_batch b ON b.edition_id::text=a.content_snapshot->>'extraction_id'
  LEFT JOIN product.learning_space s ON s.student_id=o.student_id AND s.textbook_id=o.textbook_id
                                    AND s.target_id=o.target_id
  LEFT JOIN product.space_adoption d ON d.adoption_id=s.current_adoption_ref
                                     AND d.space_id=s.space_id
)
SELECT jsonb_build_object(
    'phase', phase, 'rows', (SELECT jsonb_agg(spaces ORDER BY old) FROM spaces),
    'source', (SELECT count(*) FROM notebook_rebuild.old_spaces),
    'spaces', (SELECT count(*) FROM product.learning_space),
    'adoptions', (SELECT count(*) FROM product.space_adoption),
    'requests', (SELECT count(*) FROM product.command_receipt
                 WHERE action='product.open_learning_space'),
    'anchor', (SELECT item_id FROM domain.anchor_reference
        WHERE item_id NOT IN (SELECT item_id FROM notebook_rebuild.old_items)
        ORDER BY item_id LIMIT 1),
    'blank', jsonb_build_object(
        'activities', (SELECT count(*) FROM interaction.activities),
        'messages', (SELECT count(*) FROM interaction.messages),
        'seen', (SELECT count(*) FROM interaction.task_uses),
        'answers', (SELECT count(*) FROM interaction.submissions),
        'images', (SELECT count(*) FROM interaction.answer_images),
        'evidence', (SELECT count(*) FROM evaluation.evidence),
        'beliefs', (SELECT count(*) FROM evaluation.belief_revision),
        'mastery', (SELECT count(*) FROM evaluation.mastery_snapshot)))
FROM notebook_rebuild.run
WHERE current_database()='deermind_nb_01' AND batch_id=:'batch' AND manifest=:'manifest';
ROLLBACK;
"""


def require(ok: object, reason: str) -> None:
    if not ok:
        raise RuntimeError(reason)


def snapshot(batch: UUID, manifest: str) -> Record:
    """只读隔离库。账号指纹只在本次进程中同本机验收配置比对。"""
    command = [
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
    ]
    result = subprocess.run(
        command,
        input=SQL,
        capture_output=True,
        text=True,
        timeout=180,
        check=True,
        env={**os.environ, "KUBECONFIG": "/etc/rancher/k3s/k3s.yaml"},
    )
    require(len(result.stdout.splitlines()) == 1, "隔离库、批次或摘要不符")
    return json.loads(result.stdout)


def accounts(rows: list[Record]) -> dict[str, Path]:
    """仅接受本机主验收学生和题型验收专用的四个学生，不匹配时不尝试登录。"""
    files: dict[str, Path] = {}
    for name in FILES:
        path = CONFIG / name
        data = json.loads(path.read_text(encoding="utf-8"))
        login = data["student_login"].strip().casefold()
        require(login and data["student_password"], "缺少合成账号配置")
        files[sha256(login.encode()).hexdigest()] = path
    require(
        len(rows) == len(files) == len(FILES) and {r["fingerprint"] for r in rows} == files.keys(),
        "本机合成账号与旧空间未一一对应",
    )
    return {row["student"]: files[row.pop("fingerprint")] for row in rows}


def request_id(batch: UUID, row: Record) -> str:
    return str(uuid5(batch, "space:" + row["old"]))


def audit(db: Record, batch: UUID, old: list[Record], *, complete: bool) -> None:
    """区分已开通、待补开与意外空间。重试只能接续由同批正式命令创建的记录。"""
    require(db["phase"] == "cleaned" and db["anchor"], "清理或基准题替换未完成")
    require(not any(db["blank"].values()), "副本已有学习记录，请核对后再继续")
    previous = {r["old"] for r in old}
    adoptions = {r["adoption"] for r in old}
    created = 0
    for row, source in zip(db["rows"], old, strict=True):
        require(
            all(
                row[k] == source[k]
                for k in ("old", "student", "book", "target", "application", "basis")
            ),
            "开通清单或课程版本已变动",
        )
        if row["space"] is None:
            require(not complete, "尚有未恢复空间")
            continue
        created += 1
        require(
            row["space"] not in previous
            and row["adoption"]
            and row["adoption"] not in adoptions
            and row["seq"] == 1
            and row["adopted"] == source["application"]
            and row["adopted_basis"] == source["basis"]
            and row["request"] == request_id(batch, row),
            "新空间或采纳记录与开通清单不匹配",
        )
    require(
        created == db["spaces"] == db["adoptions"] == db["requests"],
        "存在额外空间、采纳记录或开户请求",
    )


def missing(client: Session, path: str) -> None:
    try:
        client.get(path)
    except RuntimeError as error:
        if " HTTP 404 " in str(error):
            return
        raise
    raise RuntimeError("仍可访问清理前的资源")


def restore(batch: UUID, db: Record, old: list[Record], users: dict[str, Path]) -> None:
    """先核对隔离 API 和全部学生身份，再串行开户。旧链接须以原拥有者身份访问。"""
    anchor = db["anchor"]
    admin = Admin()
    courses = admin.get_records("/course-catalog")
    (course,) = [c["course_id"] for c in courses if c["textbook_id"] == old[0]["book"]]
    view = admin.get_record(f"/courses/{course}/items/{anchor}")
    require(view["item_id"] == anchor and view["status"] == "approved", "API 未连接新题库")
    sessions: dict[str, Session] = {}
    for row in old:
        client = Session("student", users[row["student"]])
        require(client.actor == row["student"], "会话学生与原开通清单不符")
        sessions[client.actor] = client
        missing(client, f"/learning-spaces/{row['old']}/workspace")
        if row["image"]:
            missing(
                client, f"/learning-spaces/{row['old']}/answer-images/{row['image']}?view=status"
            )
        query = urlencode(
            dict(
                action="product.open_learning_space",
                resource_kind="account",
                resource_id=client.actor,
                request_id=row["request"],
            )
        )
        receipt = client.get_record("/requests/receipt?" + query)
        require(receipt["receipt_state"] == "not_found", "仍可读取旧空间开通回执")
    for row in db["rows"]:
        client = sessions[row["student"]]
        space = row["space"]
        if not space:
            result = client.post_record(
                "/learning-spaces/open",
                {
                    "action": "create",
                    "request_id": request_id(batch, row),
                    "textbook_id": row["book"],
                    "target_id": row["target"],
                    "expected_application_ref": {
                        "owner": "product",
                        "type": "course_application",
                        "id": row["application"],
                    },
                },
            )["result"]
            require(result["created"], "新请求复用了意外空间")
            space = result["space"]["space_id"]
        view = client.get_record(f"/learning-spaces/{space}/workspace")
        goal = client.get_record(f"/learning-spaces/{space}/goal")
        require(
            view["space"]["student_id"] == client.actor
            and view["adoption"]["application_ref"]["id"] == row["application"]
            and goal["target_basis_ref"]["id"] == row["basis"]
            and not goal["retest"]
            and all(g["mean"] is None and not g["met_count"] for g in goal["knowledge_groups"]),
            "正式学生入口的空间、采用或空白学情不符",
        )


def execute(batch: UUID, manifest: str, work: Path, *, run: bool, verify: bool) -> None:
    db = snapshot(batch, manifest)
    rows: list[Record] = db["rows"] or []
    require(len(rows) == db["source"] and rows, "原开通记录有缺失或账号不再有效")
    users = accounts(rows)
    path = work / "spaces-source.json"
    if db["phase"] in {"staged", "verified"}:
        require(not run and not verify, "尚未清理，只能确认旧空间")
        require(
            db["spaces"] == len(rows)
            and all(
                r["old"] == r["space"]
                and r["request"]
                and r["adoption"]
                and r["application"] == r["adopted"]
                and r["basis"] == r["adopted_basis"]
                for r in rows
            ),
            "旧空间未采用当前课程，不能直接恢复",
        )
        source = {"batch": str(batch), "manifest": manifest, "rows": rows}
        if path.exists():
            require(json.loads(path.read_text()) == source, "原开通清单已变化")
        else:
            path.write_text(json.dumps(source, indent=2))
        print(f"旧空间与本机合成账号匹配 {len(users)}，已核对课程与目标")
        return
    saved = json.loads(path.read_text())
    require(saved["batch"] == str(batch) and saved["manifest"] == manifest, "开通清单批次不符")
    old = saved["rows"]
    audit(db, batch, old, complete=verify)
    if run:
        require(batch == BATCH and require_stage() == "cleaned", "请核对隔离 API 端口及批次")
        restore(batch, db, old, users)
        db = snapshot(batch, manifest)
        accounts(db["rows"])
        audit(db, batch, old, complete=True)
    (work / "spaces.json").write_text(json.dumps(db, indent=2))
    print(f"已恢复 {db['spaces']}/{len(old)}，初始学情核对通过")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--batch", type=UUID, required=True)
    parser.add_argument("--manifest", required=True)
    choice = parser.add_mutually_exclusive_group()
    choice.add_argument("--run", action="store_true")
    choice.add_argument("--verify", action="store_true")
    args = parser.parse_args()
    work = Path("/root/.local/state/deermind-notebook") / str(args.batch)
    require(os.getenv("WSL_DISTRO_NAME") == "DeerMind-M1", "仅供 DeerMind-M1 使用")
    require(
        re.fullmatch("[0-9a-f]{64}", args.manifest)
        and (work / "manifest").read_text().strip() == args.manifest,
        "摘要不符",
    )
    os.umask(0o077)
    os.environ["KUBECONFIG"] = "/etc/rancher/k3s/k3s.yaml"
    with (work / "lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        execute(args.batch, args.manifest, work, run=args.run, verify=args.verify)


if __name__ == "__main__":
    main()
