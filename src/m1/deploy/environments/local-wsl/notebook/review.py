"""隔离环境的基准题看板。审核人按整行摘要、任务和角色提交意见，不自动确认。"""

import argparse
import hashlib
import json
import os
import subprocess
from pathlib import Path
from typing import Any
from uuid import UUID, uuid5

from local_api import Admin

type Record = dict[str, Any]

BATCH = UUID("36b85bc6-2750-4715-ae93-57cd057cf993")
EDITION = "b690f2b5-ecfe-5da5-85be-3196f57042a1"
BOOK = "34f45472-e900-4117-b8a3-f51174935def"
ENDPOINT = f"/textbooks/{BOOK}/editions/{EDITION}/anchors"


def require_stage() -> str:
    """从端口转发的本地进程、Pod 目标及维护清单确认读写边界。"""
    if os.environ.get("WSL_DISTRO_NAME") != "DeerMind-M1":
        raise RuntimeError("请在本机验收环境执行")
    work = Path.home() / ".local/state/deermind-notebook" / str(BATCH)
    manifest = (work / "manifest").read_text().strip()
    if len(manifest) != 64 or any(c not in "0123456789abcdef" for c in manifest):
        raise RuntimeError("清单错误")
    pid = int((work / "forward.pid").read_text())
    # K3s 启动后会覆盖 /proc/cmdline。交叉核对本批日志、监听 PID 和数据库看板代次。
    output = Path(f"/proc/{pid}/fd/1").resolve(strict=True)
    sockets = subprocess.check_output(["ss", "-Hltnp", "sport", "=", ":15887"], text=True)
    if (
        output != work / "forward.log"
        or f"pid={pid}," not in sockets
        or "127.0.0.1:15887" not in sockets
    ):
        raise RuntimeError("需要本批隔离端口")
    cmd = [
        "kubectl",
        "-n",
        "deermind-m1",
        "exec",
        "deermind-postgres-0",
        "--",
        "psql",
        "-X",
        "-At",
        "-U",
        "postgres",
        "-d",
        "deermind_nb_01",
        "-c",
        "SELECT phase FROM notebook_rebuild.run "
        f"WHERE batch_id='{BATCH}' AND manifest='{manifest}'",
    ]
    phase = subprocess.check_output(cmd, text=True).strip()
    if phase not in {"staged", "verified", "cleaned"}:
        raise RuntimeError("隔离库与清单不符")
    return phase


def digest(row: Record) -> str:
    canonical = json.dumps(row, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(canonical.encode()).hexdigest()


def get_board(admin: Admin) -> Record:
    board = admin.get(ENDPOINT)
    if not isinstance(board, dict) or not isinstance(board.get("rows"), list):
        raise RuntimeError("无法读取审核列表")
    return board


def show(board: Record) -> None:
    counts: dict[str, int] = {}
    for row in board["rows"]:
        state = row["status"]
        counts[state] = counts.get(state, 0) + 1
    print(board["state"], board["generation"], counts, board.get("requests"), board.get("error"))
    if board["state"] not in {"running", "stopping"}:
        path = Path(f"board-{board['generation']}.json")
        path.write_text(json.dumps(board, ensure_ascii=False))


def review(admin: Admin, board: Record, file: Path) -> None:
    for line in file.read_text().splitlines():
        if not line.strip():
            continue
        review_item = json.loads(line)
        row = next(
            r
            for r in board["rows"]
            if r["task"] == review_item["task"] and r["role"] == review_item["role"]
        )
        note = review_item["reason"].strip()
        if not note:
            raise ValueError("逐题审核必须记录意见")
        if row["status"] == "accepted" and row["approval_note"] == note:
            continue
        if row["status"] != "confirmation" or digest(row) != review_item["digest"]:
            raise RuntimeError("审核对象已变，重新取证")
        send(
            admin,
            board,
            "confirm",
            task=row["task"],
            role=row["role"],
            reason=note,
            card=row["card"],
        )
        board = get_board(admin)
        confirmed = next(
            r for r in board["rows"] if (r["task"], r["role"]) == (row["task"], row["role"])
        )
        if confirmed["status"] != "accepted" or confirmed["approval_note"] != note:
            raise RuntimeError("审核回读不一致")
        print("confirmed", row["task"], row["role"], board["generation"], flush=True)


def send(admin: Admin, board: Record, action: str, **values: object) -> None:
    if board["state"] in {"running", "stopping"}:
        raise RuntimeError("请等待本轮结束")
    body = dict(revision=board["revision"], generation=board["generation"], action=action, **values)
    body["request_id"] = str(uuid5(BATCH, digest(body)))
    admin.post(ENDPOINT, body)


def main() -> None:
    os.umask(0o077)
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "command", choices=["show", "independent", "transfer", "confirm", "regenerate", "edit"]
    )
    parser.add_argument("--task")
    parser.add_argument("--role", choices=["independent", "A", "B", "C"])
    parser.add_argument("--file", type=Path)
    parser.add_argument("--generation", type=int)
    args = parser.parse_args()
    phase = require_stage()
    client = Admin()
    board = get_board(client)
    show(board)
    if args.command == "show":
        return
    if str(client.actor) != "abfba94c-6c5b-45fc-9c9b-ef9f9f429b87":
        raise RuntimeError("需要本轮授权的验收管理员")
    if phase != "staged" or board["generation"] != args.generation:
        raise RuntimeError("清单阶段或看板版本不符")
    if args.command in {"independent", "transfer"}:
        refs = [r for r in board["rows"] if r["role"] == "independent"]
        if len(refs) != 30:
            raise RuntimeError("独立题数量异常")
        if args.command == "independent":
            if any(r["status"] == "accepted" for r in refs):
                raise RuntimeError("已有已确认独立题，禁止跨任务重启")
        elif any(r["status"] != "accepted" for r in refs) or any(
            r["role"] != "independent" and not r["initial"] for r in board["rows"]
        ):
            raise RuntimeError("独立题确认或迁移判定恢复未完成")
        send(client, board, "prepare")
    elif args.command == "confirm":
        review(client, board, args.file)
    else:
        if not args.task or not args.role:
            raise ValueError("缺少任务或类型")
        row = next(r for r in board["rows"] if (r["task"], r["role"]) == (args.task, args.role))
        if args.role != "independent" and (not row["initial"] or row["status"] == "excluded"):
            raise ValueError("不能变更迁移判定")
        card = json.loads(args.file.read_text()) if args.command == "edit" else None
        send(client, board, args.command, task=args.task, role=args.role, card=card)
    show(get_board(client))


if __name__ == "__main__":
    main()
