"""用隔离的规则和版本验证共享正文校验与升版，不接触已发布资源。"""

import sys
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch

from quality import prompt_snapshots as snapshots


class PromptSnapshotTests(TestCase):
    def test_check_detects_drift_and_generation_never_overwrites(self) -> None:
        with TemporaryDirectory() as directory:
            root = Path(directory)
            rule = root / "prompt_rules/test.md"
            rule.parent.mkdir()
            rule.write_text("## 共用\n\n新版\n", encoding="utf-8")
            folder = root / "prompts/example"
            old = folder / "v1/instructions.md"
            old.parent.mkdir(parents=True)
            before = "# 示例\n\n## 共用\n\n旧版\n\n## 例外\n\n保持原样\n"
            old.write_text(before, encoding="utf-8")
            with (
                patch.object(snapshots, "QUALITY", root),
                patch.object(snapshots, "SOURCE", root),
                patch.object(snapshots, "OWNERS", {"test": ("example",)}),
                patch.object(sys, "argv", ["prompt_snapshots.py"]),
            ):
                with self.assertRaisesRegex(SystemExit, "example"):
                    snapshots.main()
                self.assertFalse((folder / "v2").exists())
                with patch.object(sys, "argv", ["prompt_snapshots.py", "example"]):
                    snapshots.main()
                    snapshots.main()
                snapshots.main()
                self.assertEqual(old.read_text(encoding="utf-8"), before)
                self.assertEqual(
                    (folder / "v2/instructions.md").read_text(encoding="utf-8"),
                    before.replace("旧版", "新版"),
                )
                self.assertFalse((folder / "v3").exists())

    def test_missing_or_duplicate_rule_section_is_rejected(self) -> None:
        rule = (snapshots.QUALITY / "prompt_rules/channel.md").read_text(encoding="utf-8")
        for text in ("# 没有规则\n", rule + "\n" + rule):
            with self.assertRaisesRegex(ValueError, "恰好出现一次"):
                snapshots.render("check_supply", text)
