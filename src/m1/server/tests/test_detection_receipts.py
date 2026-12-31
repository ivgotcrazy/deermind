"""按本人来源判定已有和新增，展示版调整不改变当时的收录。"""

import unittest
from datetime import UTC, datetime
from uuid import uuid4

from deermind.spaces.interaction.notebook import Source, detection_receipts, entry_identity


class DetectionReceiptsTests(unittest.TestCase):
    def test_first_repeat_and_missing(self) -> None:
        scope = uuid4()
        a = Source(uuid4(), "detection", uuid4(), 1, "one", datetime.now(UTC), 0)
        b = Source(uuid4(), "detection", uuid4(), 1, "one", datetime.now(UTC), 0)
        self.assertEqual(
            detection_receipts(scope, [a, b]),
            {
                a.source_id: ("added", entry_identity(scope, a)),
                b.source_id: ("existing", entry_identity(scope, a)),
            },
        )
        self.assertNotIn(a.source_id, detection_receipts(scope, []))

    def test_upload_then_detection_and_replacement(self) -> None:
        scope = uuid4()
        a = Source(uuid4(), "upload", uuid4(), 1, "one", datetime.now(UTC), 0)
        b = Source(uuid4(), "detection", uuid4(), 1, "one", datetime.now(UTC), 0)
        c = Source(uuid4(), "upload", uuid4(), 2, "one", datetime.now(UTC), 0, True)
        self.assertEqual(
            detection_receipts(scope, [a, b, c]),
            {b.source_id: ("existing", entry_identity(scope, c))},
        )
