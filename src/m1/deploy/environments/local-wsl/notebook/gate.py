"""先以隔离容器 anchors.py verify 生成 JSONL，再在 WSL 核对实际管理端及冻结清单。

默认仅输出核验 CSV。仅 --seal 可将 staged 推进至 verified。清理后须重新 verify。
"""

import argparse
import csv
import io
import json
import os
import re
import subprocess
from pathlib import Path
from typing import Any
from uuid import UUID

from anchors import DATABASE, freeze, require
from deermind.abstractions.encoding import canonical_json
from deermind.product.materials.anchors import confirmed, signature
from deermind.product.public.anchors import ROLES, AnchorBoard
from local_api import Admin
from review import BATCH, BOOK, EDITION, ENDPOINT, require_stage

type Row = dict[str, Any]
type Key = tuple[str, str]

# 快照中同一主键的各历史引用按是否属于冻结清单区分，不能用总数替代逐角色检查。
SNAPSHOT = """
SELECT jsonb_build_object(
    'phase',run.phase,'generation',b.generation,'revision',e.revision,'rows',b.results,
    'original',o.results,'stamp',(
        SELECT h.details->>'stamp' FROM product.anchor_history h
        WHERE h.edition_id=b.edition_id AND h.operation='notebook_seed'
          AND h.details->>'batch'=:'batch'
    ),
    'ids',(SELECT jsonb_agg(item_id ORDER BY item_id) FROM notebook_rebuild.old_items),
    'old_refs',(
        SELECT jsonb_agg(jsonb_build_object(
            'task',r.task_key,'role',r.role,'task_id',r.task_id,'task_version',r.task_version,
            'item',r.item_id,'version',r.item_version,'revision',r.revision,
            'enabled',v.content#>'{assessment_requirements,transfer,enabled}'
        ) ORDER BY r.task_key,r.role,r.revision)
        FROM notebook_rebuild.old_references r
        JOIN domain.object_version v
          ON v.object_id=r.task_id AND v.version=r.task_version AND NOT v.is_deleted
        WHERE r.edition_id=b.edition_id
    ),
    'new_refs',(
        SELECT jsonb_agg(jsonb_build_object(
            'task',r.task_key,'role',r.role,'task_id',r.task_id,'task_version',r.task_version,
            'item',r.item_id,'version',r.item_version,'revision',r.revision,
            'proof',r.proof,'content',v.content,
            'usable',i.status='approved' AND i.selected_version=r.item_version AND NOT v.is_deleted
        ) ORDER BY r.task_key,r.role,r.revision)
        FROM domain.anchor_reference r
        LEFT JOIN domain.bank_entry i ON i.item_id=r.item_id
        LEFT JOIN domain.object_version v ON v.object_id=r.item_id AND v.version=r.item_version
        WHERE r.edition_id=b.edition_id
          AND NOT EXISTS (SELECT FROM notebook_rebuild.old_items x WHERE x.item_id=r.item_id)
    )
) AS body
FROM notebook_rebuild.run run CROSS JOIN notebook_rebuild.old_batch o
JOIN product.anchor_batch b USING(edition_id)
JOIN product.material_edition e USING(edition_id)
WHERE current_database()='deermind_nb_01'
  AND run.batch_id=:'batch' AND run.manifest=:'manifest'
  AND b.edition_id=:'edition' AND b.state='finished' AND b.generation>o.generation
  AND e.status='published' AND e.textbook_id=:'book'
  AND NOT EXISTS (
      SELECT FROM product.anchor_history h WHERE h.edition_id=b.edition_id
        AND h.operation IN ('anchor_types','anchor_counter')
        AND NOT EXISTS (SELECT FROM notebook_rebuild.old_anchor_history v WHERE v.id=h.id)
  )
"""
HASH = "encode(sha256(convert_to(body::text,'UTF8')),'hex')"


def query(manifest: str, seal_digest: str | None = None) -> str:
    """写入前锁定核对过的各表，重新生成全部状态的摘要。无匹配行时不更新。"""
    cmd = [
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
        "-v",
        "ON_ERROR_STOP=1",
        "-U",
        "postgres",
        "-d",
        DATABASE,
        "-v",
        f"batch={BATCH}",
        "-v",
        f"manifest={manifest}",
        "-v",
        f"edition={EDITION}",
        "-v",
        f"book={BOOK}",
    ]
    if seal_digest is None:
        statement = f"""
        BEGIN READ ONLY;
        WITH snapshot AS ({SNAPSHOT}) SELECT jsonb_build_array(body,{HASH}) FROM snapshot;
        COMMIT;
        """
    else:
        require(re.fullmatch("[a-f0-9]{64}", seal_digest), "快照摘要错误")
        cmd.extend(["-v", f"digest={seal_digest}"])
        statement = f"""
        BEGIN;
        SET LOCAL lock_timeout='8s';
        LOCK TABLE notebook_rebuild.run IN EXCLUSIVE MODE;
        LOCK TABLE notebook_rebuild.old_batch, notebook_rebuild.old_items,
          notebook_rebuild.old_references, notebook_rebuild.old_anchor_history,
          product.material_edition, product.anchor_batch, product.anchor_history,
          domain.anchor_reference, domain.bank_entry, domain.object_version IN SHARE MODE;
        WITH snapshot AS ({SNAPSHOT})
        UPDATE notebook_rebuild.run SET phase='verified'
        WHERE batch_id=:'batch' AND manifest=:'manifest' AND phase='staged'
          AND (SELECT {HASH} FROM snapshot)=:'digest' RETURNING phase;
        COMMIT;
        """
    cmd.extend(["-f", "-"])
    return subprocess.check_output(cmd, input=statement, text=True, timeout=60).strip()


def keyed(rows: list[Row]) -> dict[Key, Row]:
    result = {(r["task"], r["role"]): r for r in rows}
    require(len(result) == len(rows), "任务与角色重复")
    return result


def read_report(path: Path) -> dict[Key, Row]:
    """逐行只接受一项任务的四个角色。不能漏行或拼接两次回读。"""
    groups: list[list[Row]] = [json.loads(line) for line in path.read_text().splitlines()]
    require(len(groups) == 30, "运行时回读应有 30 组")
    for group in groups:
        require(
            len(group) == 4
            and {r["role"] for r in group} == set(ROLES)
            and len({r["task"] for r in group}) == 1,
            "运行时回读分组错误",
        )
    return keyed([r for group in groups for r in group])


def compare(
    snapshot: Row, board: AnchorBoard, runtime: dict[Key, Row], manifest: str, actor: str
) -> list[Row]:
    """把已签署的正式题卡、管理端实际输出和运行时实读逐项与原判定对齐。"""
    require(
        board.state == "finished"
        and not board.inactive
        and not board.error
        and board.generation == snapshot["generation"]
        and board.revision == snapshot["revision"]
        and board.model_dump(mode="json")["rows"] == snapshot["rows"],
        "管理端与数据库的看板内容、状态或代次不同",
    )
    tasks = {r.task for r in board.rows}
    require(len(tasks) == 30 and len(board.rows) == 120, "管理端任务或角色数不符")
    old = freeze(snapshot["original"], sorted(tasks))
    require(
        set(old) == set(runtime) == {(r.task, r.role) for r in board.rows},
        "管理端、冻结清单与运行时核验范围不同",
    )
    before, after = keyed(snapshot["old_refs"]), keyed(snapshot["new_refs"])
    require(
        set(before) == set(after) == {k for k, a in old.items() if a.status == "accepted"},
        "新旧正式引用集合不一致",
    )
    common = {
        "batch": str(BATCH),
        "edition": EDITION,
        "manifest": manifest,
        "phase": snapshot["phase"],
        "generation": board.generation,
        "stamp": snapshot["stamp"],
    }
    require(re.fullmatch("[a-f0-9]{64}", str(common["stamp"])), "缺少冻结依据")
    result: list[Row] = []
    for a in board.rows:
        key = a.task, a.role
        prior = old[key]
        enabled = any((a.task, role) in before for role in ROLES[1:])
        task_ref = before[a.task, "independent"]
        require(
            task_ref["enabled"] is enabled
            and a.status == prior.status
            and a.initial == prior.initial
            and a.counter == prior.counter,
            f"{key} 迁移开关、状态或裁决改变",
        )
        evidence = None
        if a.status == "accepted":
            previous, current = before[key], after[key]
            require(
                confirmed(a)
                and a.reviewer == actor
                and a.approval_note.strip()
                and a.card
                and a.blind
                and a.audit
                and current["usable"]
                and previous["item"] in snapshot["ids"]
                and current["item"] not in snapshot["ids"]
                and previous["task_id"] == current["task_id"] == task_ref["task_id"]
                and previous["task_version"] == current["task_version"] == 1
                and previous["item"] == str(prior.item_id)
                and previous["version"] == prior.item_version
                and current["item"] == str(a.item_id)
                and current["version"] == a.item_version
                and previous["revision"] == prior.ref_revision
                and current["revision"] == prior.ref_revision + 1 == a.ref_revision,
                f"{key} 审核或版本链不符",
            )
            proof = a.model_copy(update={"item_id": None, "item_version": None, "ref_revision": 0})
            require(current["proof"] == proof.model_dump(mode="json"), f"{key} 正式审核证据不符")
            evidence = signature([current["proof"], current["content"]])
        else:
            require(
                a.status == "excluded"
                and a.reason == prior.reason
                and a.reviewer == prior.reviewer
                and not any(
                    (
                        a.card,
                        a.blind,
                        a.audit,
                        a.approval,
                        a.item_id,
                        a.item_version,
                        a.ref_revision,
                    )
                ),
                f"{key} 排除依据或题卡不符",
            )
        expected = dict(
            common,
            task=a.task,
            role=a.role,
            status=a.status,
            old_item=str(prior.item_id) if prior.item_id else None,
            old_version=prior.item_version,
            old_revision=prior.ref_revision,
            old_fingerprint=prior.fingerprint,
            item=str(a.item_id) if a.item_id else None,
            version=a.item_version,
            revision=a.ref_revision,
            fingerprint=a.fingerprint,
            decision=signature(a.model_dump(mode="json", include={"initial", "counter"})),
            excluded_reason=signature(a.reason) if a.status == "excluded" else None,
            runtime="passed" if a.status == "accepted" else "absent",
            evidence=evidence,
            row=signature(a.model_dump(mode="json")),
            approval=a.approval,
        )
        require(runtime[key] == expected, f"{key} 运行时报告过期或证据不一致")
        result.append(
            dict(
                expected,
                task_id=task_ref["task_id"],
                task_version=task_ref["task_version"],
                transfer_enabled=enabled,
                initial=a.initial.decision if a.initial else None,
                initial_reason=a.initial.reason if a.initial else None,
                counter=a.counter.decision if a.counter else None,
                counter_reason=a.counter.reason if a.counter else None,
                exclusion=a.reason if a.status == "excluded" else None,
                admin="passed",
            )
        )
    return result


def write_csv(path: Path, rows: list[Row]) -> None:
    """保留既有证据，并将任意来源文本作为普通单元格展示。"""

    def safe(value: object) -> object:
        if isinstance(value, str) and value.lstrip().startswith(("=", "+", "-", "@")):
            return "'" + value
        return value

    buffer = io.StringIO(newline="")
    writer = csv.DictWriter(buffer, fieldnames=list(rows[0]))
    writer.writeheader()
    writer.writerows({k: safe(v) for k, v in row.items()} for row in rows)
    content = buffer.getvalue().encode("utf-8-sig")
    if path.exists():
        require(path.read_bytes() == content, "已存在不同验收记录，请改用新 CSV 路径")
    else:
        with path.open("xb") as file:
            file.write(content)


def run(args: argparse.Namespace) -> None:
    """默认只读，需显式提交匹配清单才允许单向放行。"""
    work = Path.home() / ".local/state/deermind-notebook" / str(BATCH)
    require(
        args.batch == BATCH and args.manifest == (work / "manifest").read_text().strip(),
        "批次或清单与本地隔离环境不符",
    )
    phase = require_stage()
    require(not args.seal or phase == "staged", "只能从 staged 进入 verified")
    runtime = read_report(args.report)
    admin = Admin()
    actor = str(getattr(admin, "actor", ""))
    require(actor == "abfba94c-6c5b-45fc-9c9b-ef9f9f429b87", "验收管理员不符")
    board = AnchorBoard.model_validate_json(canonical_json(admin.get(ENDPOINT)))
    raw = query(args.manifest)
    require(raw, "未找到可验收的已完成批次")
    snapshot, digest = json.loads(raw)
    require(snapshot["phase"] == phase, "核验期间阶段变化")
    rows = compare(snapshot, board, runtime, args.manifest, actor)
    write_csv(args.csv, rows)
    if args.seal:
        phase = query(args.manifest, digest)
        require(phase == "verified", "最终复查时发生变化，未放行")
    print(
        json.dumps(
            dict(
                phase=phase,
                generation=board.generation,
                snapshot=digest,
                rows=len(rows),
                verified=sum(r["runtime"] == "passed" for r in rows),
                csv=str(args.csv),
            )
        )
    )


if __name__ == "__main__":
    os.umask(0o077)
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--batch", type=UUID, required=True)
    parser.add_argument("--manifest", required=True)
    parser.add_argument("--report", type=Path, required=True)
    parser.add_argument("--csv", type=Path, required=True)
    parser.add_argument("--seal", action="store_true")
    run(parser.parse_args())
