"""人工续接只能接受题版和内容都与正式回读一致的修订回执。"""

import json
import tempfile
import unittest
from pathlib import Path
from uuid import uuid4

from local_api import Record
from textbook import manual_revision


class ManualRevisionTests(unittest.TestCase):
    def test_requires_matching_receipt(self) -> None:
        item, request = str(uuid4()), str(uuid4())
        view: Record = {
            "item_id": item,
            "course_id": str(uuid4()),
            "version": 2,
            "content": {"structured": True, "title": "填空并说明理由"},
        }
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)
            with self.assertRaisesRegex(RuntimeError, "缺正式修订"):
                manual_revision(folder, view)
            receipt = folder / f"revision-{item}.json"
            receipt.write_text(json.dumps({"request_ref": request, "result": view}))
            self.assertEqual(manual_revision(folder, view), request)
            for change in ({"version": 3}, {"content": {"structured": True}}):
                with self.assertRaisesRegex(RuntimeError, "回读不符"):
                    manual_revision(folder, {**view, **change})
