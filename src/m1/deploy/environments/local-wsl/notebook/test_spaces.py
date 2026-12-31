"""第 0 阶段开户验收。只用临时配置和内存替身，不连接集群。"""

import json
from copy import deepcopy
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import Mock, patch
from uuid import uuid4

import spaces
from local_api import Session


class SpaceTests(TestCase):
    """只按本批原空间复建，未清理、配置不符、意外记录均中止。"""

    def setUp(self) -> None:
        self.path = Path(self.enterContext(TemporaryDirectory()))
        self.enterContext(patch.object(spaces, "CONFIG", self.path))
        self.enterContext(patch.object(spaces, "require_stage", return_value="cleaned"))
        self.enterContext(patch.object(spaces, "Admin"))
        self.enterContext(patch.object(spaces, "Session"))
        self.restore = self.enterContext(patch.object(spaces, "restore"))
        self.source: list[spaces.Record] = []
        self.done: list[spaces.Record] = []
        for n, name in enumerate(spaces.FILES):
            user = f"user-{n}"
            (self.path / name).write_text(
                json.dumps(dict(student_login=user, student_password="synthetic"))
            )
            row = dict(
                old=str(uuid4()),
                student=str(uuid4()),
                book="b",
                target="t",
                application="a",
                basis="goal",
                adopted="a",
                adopted_basis="goal",
                seq=1,
                image=None,
                fingerprint=sha256(user.encode()).hexdigest(),
            )
            self.source.append(
                dict(row, space=row["old"], adoption=str(uuid4()), request=str(uuid4()))
            )
            self.done.append(
                dict(
                    row,
                    space=str(uuid4()),
                    adoption=str(uuid4()),
                    request=spaces.request_id(spaces.BATCH, row),
                )
            )
        self.initial: spaces.Record = dict(phase="staged", source=5, spaces=5, rows=self.source)
        self.final: spaces.Record = dict(
            phase="cleaned",
            source=5,
            spaces=5,
            adoptions=5,
            requests=5,
            anchor="new",
            rows=self.done,
            blank=dict(seen=0, beliefs=0),
        )
        self.snap = self.enterContext(patch.object(spaces, "snapshot"))

    def execute(self, *states: spaces.Record, run: bool = False, verify: bool = False) -> None:
        self.snap.side_effect = deepcopy(states)
        spaces.execute(spaces.BATCH, "c" * 64, self.path, run=run, verify=verify)

    def test_source_and_verify_are_read_only(self) -> None:
        self.execute(self.initial)
        self.execute(self.final, verify=True)
        self.restore.assert_not_called()
        for name in ("spaces-source.json", "spaces.json"):
            report = (self.path / name).read_text()
            for forbidden in ("user-", "synthetic", "fingerprint", "password"):
                self.assertNotIn(forbidden, report)

    def test_wrong_account(self) -> None:
        self.source[1]["fingerprint"] = "unrecognized"
        with self.assertRaisesRegex(RuntimeError, "合成账号"):
            self.execute(self.initial)

    def test_wrong_application(self) -> None:
        self.source[1]["application"] = "new-version"
        with self.assertRaisesRegex(RuntimeError, "当前课程"):
            self.execute(self.initial)

    def test_unclean(self) -> None:
        with self.assertRaisesRegex(RuntimeError, "尚未清理"):
            self.execute(self.initial, run=True)
        self.restore.assert_not_called()

    def test_partial_resume_and_verify(self) -> None:
        self.execute(self.initial)
        partial = deepcopy(self.final)
        partial.update(spaces=4, adoptions=4, requests=4)
        partial["rows"][0].update(space=None, adoption=None, request=None)
        with self.assertRaisesRegex(RuntimeError, "未恢复"):
            self.execute(partial, verify=True)
        self.execute(partial, self.final, run=True)
        self.restore.assert_called_once()

    def test_old_space_id_reused(self) -> None:
        self.execute(self.initial)
        self.done[0]["space"] = self.source[2]["old"]
        with self.assertRaisesRegex(RuntimeError, "不匹配"):
            self.execute(self.final, verify=True)

    def test_reject_history_or_wrong_request(self) -> None:
        self.execute(self.initial)
        self.final["blank"]["beliefs"] = 1
        with self.assertRaisesRegex(RuntimeError, "学习记录"):
            self.execute(self.final, run=True)
        self.final["blank"]["beliefs"] = 0
        self.done[2]["request"] = self.source[2]["request"]
        with self.assertRaisesRegex(RuntimeError, "不匹配"):
            self.execute(self.final, run=True)
        self.restore.assert_not_called()

    def test_missing_requires_not_found(self) -> None:
        for value in (None, "GET old HTTP 500 error", "GET old HTTP 403 forbidden"):
            client = Mock(spec=Session)
            if value:
                client.get.side_effect = RuntimeError(value)
            with self.assertRaises(RuntimeError):
                spaces.missing(client, "/old")
        client.get.side_effect = RuntimeError("GET old HTTP 404 not_found")
        spaces.missing(client, "/old")

    def test_response_contracts(self) -> None:
        client = Session.__new__(Session)
        replies = [{"id": 1}, [{"id": 2}], {"id": 3}, None, [1], "invalid"]
        with patch.object(client, "_call", side_effect=replies):
            self.assertEqual(client.get_record("/one"), {"id": 1})
            self.assertEqual(client.get_records("/many"), [{"id": 2}])
            self.assertEqual(client.post_record("/new"), {"id": 3})
            with self.assertRaises(RuntimeError):
                client.get_record("/none")
            with self.assertRaises(RuntimeError):
                client.get_records("/scalar-items")
            with self.assertRaises(RuntimeError):
                client.post_record("/scalar")
