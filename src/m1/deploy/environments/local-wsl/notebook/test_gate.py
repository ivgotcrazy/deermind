"""全部证据来自合成题卡和存储替身。禁止连接真实管理端或 PostgreSQL。"""

import asyncio
import json
from argparse import Namespace
from copy import deepcopy
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from unittest import TestCase
from unittest.mock import AsyncMock, MagicMock, patch
from uuid import UUID, uuid4

from anchors import process_task, restore
from deermind.product.materials.anchors import reconcile
from deermind.product.materials.teaching_model import published_task_id
from deermind.product.public.anchors import AnchorBoard
from gate import BATCH, EDITION, Row, compare, query, read_report, run
from test_anchors import approve, sample

ACTOR = "abfba94c-6c5b-45fc-9c9b-ef9f9f429b87"
MANIFEST = "a" * 64


async def fixture() -> tuple[Row, AnchorBoard, list[list[Row]]]:
    """用正式 verify 路径输出 30 组，其中一组启用两种迁移，其余组关闭。"""
    args = Namespace(action="verify", batch=BATCH, manifest=MANIFEST, edition=UUID(EDITION))
    rows: list[Row] = []
    groups: list[list[Row]] = []
    data: Row = dict(
        phase="staged",
        generation=2,
        revision=1,
        rows=rows,
        original=[],
        stamp="b" * 64,
        ids=[],
        old_refs=[],
        new_refs=[],
    )
    db, engine = AsyncMock(), MagicMock()
    engine.begin.return_value.__aenter__.return_value = db
    for number in range(30):
        task = f"t{number}"
        batch = sample(all_excluded=number != 0)
        batch.stamp = data["stamp"]
        batch.model.tasks[0] = batch.model.tasks[0].model_copy(update={"key": task})
        batch.frozen = {
            (task, r): a.model_copy(update={"task": task}) for (_, r), a in batch.frozen.items()
        }
        group = reconcile(batch.model, [], [])
        group[0] = approve(batch, group[0], "8 个苹果分 2 组。")
        group, approvals = restore(batch, group, {task}, {})
        if number == 0:
            group[1] = approve(batch, group[1], "表格给出 8 和 2。")
            group[2] = approve(batch, group[2], "8 个苹果和 3 个梨，苹果分 2 组。")
        stored: list[SimpleNamespace] = []
        for index, row in enumerate(group):
            old = batch.frozen[task, row.role]
            data["original"].append(old.model_dump(mode="json"))
            if row.status == "accepted":
                task_id = published_task_id(args.edition, task)
                common = dict(
                    task=task, role=row.role, task_id=str(task_id), task_version=1, version=1
                )
                data["ids"].append(str(old.item_id))
                data["old_refs"].append(
                    dict(
                        common,
                        item=str(old.item_id),
                        revision=old.ref_revision,
                        enabled=number == 0,
                    )
                )
                signed = row.model_copy(update={"reviewer": ACTOR, "approval_note": "已核验"})
                item, revision = uuid4(), old.ref_revision + 1
                proof, content = signed.model_dump(mode="json"), {"test": number}
                group[index] = signed.model_copy(
                    update={"item_id": item, "item_version": 1, "ref_revision": revision}
                )
                stored.append(
                    SimpleNamespace(
                        role=row.role,
                        task_id=task_id,
                        task_version=1,
                        item_id=item,
                        item_version=1,
                        revision=revision,
                        proof=proof,
                        content=content,
                        reused=False,
                    )
                )
                data["new_refs"].append(
                    dict(
                        common,
                        item=str(item),
                        revision=revision,
                        proof=proof,
                        content=content,
                        usable=True,
                    )
                )
            rows.append(group[index].model_dump(mode="json"))
        db.execute.return_value = stored
        with (
            patch("anchors.load", return_value=batch),
            patch("anchors.restored", return_value=approvals),
            patch("anchors.anchor_release.load_cards", return_value=group),
            patch("anchors.check_runtime"),
        ):
            groups.append(await process_task(engine, args, task))
    board = AnchorBoard.model_validate_json(
        json.dumps(dict(generation=2, revision=1, state="finished", rows=rows))
    )
    return data, board, groups


class GateTests(TestCase):
    snapshot: Row
    board: AnchorBoard
    groups: list[list[Row]]

    @classmethod
    def setUpClass(cls) -> None:
        cls.snapshot, cls.board, cls.groups = asyncio.run(fixture())

    def setUp(self) -> None:
        work = TemporaryDirectory()
        self.addCleanup(work.cleanup)
        self.home = Path(work.name)
        directory = self.home / ".local/state/deermind-notebook" / str(BATCH)
        directory.mkdir(parents=True)
        (directory / "manifest").write_text(MANIFEST)
        self.args = Namespace(
            seal=False,
            batch=BATCH,
            manifest=MANIFEST,
            report=self.home / "verify.jsonl",
            csv=self.home / "gate.csv",
        )
        self.args.report.write_text("\n".join(map(json.dumps, self.groups)))

    def test_status_old_id_proof_and_card_drift(self) -> None:
        runtime = read_report(self.args.report)
        for name in (
            "generation",
            "phase",
            "old_id",
            "exclusion",
            "version",
            "proof",
            "content",
            "role",
        ):
            snap = deepcopy(self.snapshot)
            new = snap["new_refs"][0]
            if name == "generation":
                snap["generation"] += 1
            elif name == "phase":
                snap["phase"] = "cleaned"
            elif name == "old_id":
                snap["ids"].append(new["item"])
            elif name == "exclusion":
                snap["original"][3]["reason"] = "另一排除理由"
            elif name == "version":
                new["version"] += 1
            elif name == "proof":
                new["proof"]["approval"] = "bad"
            elif name == "content":
                new["content"]["test"] += 1
            else:
                snap["old_refs"].pop()
            with self.subTest(name=name), self.assertRaises(RuntimeError):
                compare(snap, self.board, runtime, MANIFEST, ACTOR)
        with self.assertRaisesRegex(RuntimeError, "代次"):
            compare(
                self.snapshot,
                self.board.model_copy(update={"state": "idle"}),
                runtime,
                MANIFEST,
                ACTOR,
            )

    def test_missing_or_repeated_group(self) -> None:
        for groups in (self.groups[:-1], [self.groups[1], *self.groups[1:]]):
            self.args.report.write_text("\n".join(map(json.dumps, groups)))
            with self.assertRaises(RuntimeError):
                read_report(self.args.report)

    def test_explicit_guard_and_post_cleanup(self) -> None:
        digest = "c" * 64
        snap = deepcopy(self.snapshot)
        with (
            patch("gate.Admin") as admin,
            patch("gate.require_stage", return_value="staged") as stage,
            patch("gate.query") as sql,
            patch("gate.Path.home", return_value=self.home),
        ):
            admin.return_value.actor = ACTOR
            admin.return_value.get.return_value = self.board.model_dump(mode="json")
            sql.return_value = json.dumps([snap, digest])
            run(self.args)
            sql.assert_called_once_with(MANIFEST)
            self.assertEqual(len(self.args.csv.read_text(encoding="utf-8-sig").splitlines()), 121)
            self.args.seal = True
            self.args.manifest = "0" * 64
            with self.assertRaisesRegex(RuntimeError, "清单"):
                run(self.args)
            sql.assert_called_once_with(MANIFEST)
            self.args.manifest = MANIFEST
            sql.side_effect = [sql.return_value, "", sql.return_value, "verified"]
            with self.assertRaisesRegex(RuntimeError, "未放行"):
                run(self.args)
            run(self.args)
            sql.assert_called_with(MANIFEST, digest)
            stage.return_value = "cleaned"
            sql.reset_mock()
            with self.assertRaisesRegex(RuntimeError, "只能"):
                run(self.args)
            sql.assert_not_called()
            self.args.seal = False
            snap["phase"] = "cleaned"
            groups = deepcopy(self.groups)
            for group in groups:
                for row in group:
                    row["phase"] = "cleaned"
            self.args.report.write_text("\n".join(map(json.dumps, groups)))
            self.args.csv = self.home / "clean.csv"
            sql.side_effect = [json.dumps([snap, digest])]
            run(self.args)
            sql.assert_called_once_with(MANIFEST)

    def test_sql_rechecks_snapshot_under_lock(self) -> None:
        with patch("gate.subprocess.check_output", return_value="") as command:
            query(MANIFEST)
            self.assertNotIn("UPDATE", command.call_args.kwargs["input"])
            query(MANIFEST, "b" * 64)
            statement = command.call_args.kwargs["input"]
            self.assertIn("phase='staged'", statement)
            self.assertIn("FROM snapshot)=:'digest'", statement)
            self.assertLess(statement.index("LOCK TABLE"), statement.index("UPDATE"))
