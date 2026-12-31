"""维护脚本只在临时样本目录和模拟集群清单中测试，不连接集群。"""

import hashlib
import json
import unittest
from collections.abc import Mapping
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
from uuid import UUID

import files


def row(kind: str, value: int, data: bytes) -> str:
    identity = UUID(int=value)
    return "|".join(
        (
            kind,
            str(identity),
            f"{identity.hex}.blob",
            str(len(data)),
            hashlib.sha256(data).hexdigest(),
        )
    )


KEEP = row("live", 1, b"keep")
OLD = row("retired", 2, b"old")
TEMP = row("staged", 3, b"temporary")
SNAPSHOT = "\n".join(("cleaned", KEEP, OLD, TEMP))


class FileInventoryTests(unittest.TestCase):
    def test_bound_photos_are_counted_once_and_live_files_take_precedence(self) -> None:
        snapshot = SNAPSHOT + "\n" + row("staged", 1, b"keep") + "\n" + row("staged", 2, b"old")
        live, retired = files.inventory(snapshot, "clean")
        self.assertEqual(set(live), {f"{1:032x}.blob"})
        self.assertEqual(set(retired), {f"{2:032x}.blob", f"{3:032x}.blob"})

    def test_pending_phase_allows_only_read_only_plan(self) -> None:
        before = "verified\n" + KEEP
        self.assertEqual(files.inventory(before, "plan")[1], {})
        for action in ("verify", "clean", "restore"):
            with self.subTest(action=action), self.assertRaises(RuntimeError):
                files.inventory(before, action)

    def test_bad_registration_or_conflicting_reference_stops_the_batch(self) -> None:
        for changes in (
            row("retired", 1, b"keep"),
            row("staged", 1, b"other"),
            row("retired", 2, b"other"),
            TEMP.replace(f"{3:032x}.blob", "../unsafe"),
        ):
            with self.subTest(changes=changes), self.assertRaises(RuntimeError):
                files.inventory(SNAPSHOT + "\n" + changes, "clean")

    def test_source_volume_or_active_consumer_is_rejected(self) -> None:
        uid = str(UUID(int=4))
        volume = f"pvc-{uid}"
        claim = dict(
            metadata=dict(uid=uid), spec=dict(volumeName=volume), status=dict(phase="Bound")
        )
        ref = dict(name=files.CLAIM, uid=uid, namespace="deermind-m1")
        local = dict(path=str(files.STORAGE / f"{volume}_deermind-m1_{files.CLAIM}"))
        pv = dict(spec=dict(claimRef=ref, local=local))
        volumes = [dict(persistentVolumeClaim=dict(claimName=files.CLAIM))]
        status = dict(phase="Running")
        pod = dict(kind="Pod", spec=dict(volumes=volumes), status=status)
        app = dict(
            kind="Deployment",
            metadata=dict(name="deermind-app-api"),
            spec=dict(replicas=0, template=dict(spec=dict(volumes=volumes))),
        )

        def check(*items: Mapping[str, object]) -> Path:
            data = [json.dumps(doc) for doc in (claim, pv, dict(items=items))]
            with patch.object(files, "kubectl", side_effect=data):
                return files.volume()

        for consumer in (pod, app):
            with self.subTest(consumer=consumer), self.assertRaises(RuntimeError):
                check(consumer)
        status["phase"] = "Succeeded"
        self.assertEqual(check(pod), Path(local["path"]))
        local["path"] = "/var/lib/rancher/k3s/storage/pvc-source_deermind-m1_deermind-files"
        with self.assertRaises(RuntimeError):
            check()


class FileRecoveryTests(unittest.TestCase):
    def setUp(self) -> None:
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve() / "volume"
        self.saved = self.root.parent / "quarantine"
        self.root.mkdir()
        self.keep = self.root / f"{1:032x}.blob"
        self.old = self.root / f"{2:032x}.blob"
        self.image = self.root / f"{3:032x}.blob"
        self.extra = self.root / f"{4:032x}.blob"
        self.keep.write_bytes(b"keep")
        self.old.write_bytes(b"old")
        self.image.write_bytes(b"temporary")
        self.extra.write_bytes(b"unregistered")

    def run_action(self, action: str) -> None:
        files.reconcile(self.root, self.saved, *files.inventory(SNAPSHOT, action), action)

    def test_credentials_never_opened_or_moved(self) -> None:
        folder = self.root / files.CREDENTIALS
        folder.mkdir()
        key = folder / f"{8:032x}"
        key.touch()
        before = files.credentials(self.root)
        original_open = Path.open

        def guarded_open(path: Path, mode: str) -> object:
            self.assertNotIn(folder, path.parents)
            return original_open(path, mode)

        with patch.object(Path, "open", guarded_open):
            for action in ("plan", "clean", "verify", "restore"):
                self.run_action(action)
                self.assertEqual(files.credentials(self.root), before)
                self.assertFalse((self.saved / files.CREDENTIALS).exists())

    def test_credential_directory_refuses_links_and_subdirectories(self) -> None:
        folder = self.root / files.CREDENTIALS
        folder.mkdir()
        bad = folder / f"{9:032x}"
        target = self.root.parent / "mock"
        target.touch()
        for create in (lambda: bad.symlink_to(target), lambda: bad.hardlink_to(target), bad.mkdir):
            create()
            with self.assertRaises(RuntimeError):
                self.run_action("clean")
            self.assertFalse(self.saved.exists())
            if bad.is_dir():
                bad.rmdir()
            else:
                bad.unlink()
        folder.rmdir()
        folder.symlink_to(self.root.parent, target_is_directory=True)
        with self.assertRaises(RuntimeError):
            self.run_action("clean")
        folder.unlink()
        (self.root / "other").mkdir()
        with self.assertRaises(RuntimeError):
            self.run_action("clean")

    def test_credential_metadata_drift_is_detected_after_move(self) -> None:
        with patch.object(files, "credentials", side_effect=[{}, {"changed": (1,)}]):
            with self.assertRaisesRegex(RuntimeError, "元数据"):
                self.run_action("clean")

    def test_plan_move_verify_restore_and_retry(self) -> None:
        original = files.contents(self.root)
        self.run_action("plan")
        self.assertFalse(self.saved.exists())
        self.assertEqual(files.contents(self.root), original)
        with self.assertRaises(RuntimeError):
            self.run_action("verify")
        self.run_action("clean")
        self.run_action("clean")
        self.run_action("verify")
        self.assertEqual(set(self.root.iterdir()), {self.keep, self.extra})
        self.assertEqual(set(files.contents(self.saved)), {self.old.name, self.image.name})
        self.run_action("restore")
        self.run_action("restore")
        self.assertEqual(files.contents(self.root), original)
        self.assertEqual(files.contents(self.saved), {})

    def test_partial_move_allows_both_resume_and_rollback(self) -> None:
        original = files.contents(self.root)
        self.saved.mkdir()
        self.old.rename(self.saved / self.old.name)
        self.run_action("restore")
        self.assertEqual(files.contents(self.root), original)
        self.old.rename(self.saved / self.old.name)
        self.run_action("clean")
        self.run_action("verify")

    def test_preflight_rejects_corruption_links_and_missing_files_before_moving(self) -> None:
        self.image.write_bytes(b"incorrect")
        with self.assertRaises(RuntimeError):
            self.run_action("clean")
        self.assertFalse(self.saved.exists())
        self.image.rename(self.root.parent / "moved")
        with self.assertRaises(RuntimeError):
            self.run_action("clean")
        self.image.symlink_to(self.root.parent / "moved")
        with self.assertRaises(RuntimeError):
            self.run_action("clean")
        self.assertFalse(self.saved.exists())

    def test_restore_refuses_to_overwrite_a_collision(self) -> None:
        self.run_action("clean")
        self.old.write_bytes(b"unrelated")
        with self.assertRaises(RuntimeError):
            self.run_action("restore")
        self.assertEqual(self.old.read_bytes(), b"unrelated")
        self.assertEqual((self.saved / self.old.name).read_bytes(), b"old")


if __name__ == "__main__":
    unittest.main()
