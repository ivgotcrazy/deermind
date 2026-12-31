"""第 0 阶段隔离卷的文件清单、核验、移出与回退，必须在本机 WSL 执行。

默认 plan 只读。数据库清理事务提交后，停止隔离工作负载，执行 clean 和 verify。
旧文件移入同一文件系统下的批次私有目录，恢复数据库回退点前可执行 restore。
从不接收调用方提供的文件路径，不会永久删除文件或在源文件卷操作。
"""

import argparse
import fcntl
import hashlib
import json
import os
import re
import stat
import subprocess
from pathlib import Path
from uuid import UUID

BATCH = "36b85bc6-2750-4715-ae93-57cd057cf993"
DATABASE = "deermind_nb_01"
CLAIM = "dm-nb-files"
WORK = Path("/root/.local/state/deermind-notebook") / BATCH
STORAGE = Path("/var/lib/rancher/k3s/storage")
CREDENTIALS = ".model-credentials"
Files = dict[str, tuple[int, str]]

# 一次只读快照。提交前旧图仍有业务登记，提交后仅以事务产生的清单为准。
INVENTORY = r"""
BEGIN ISOLATION LEVEL REPEATABLE READ READ ONLY;
SELECT phase='cleaned' AS cleaned, phase FROM notebook_rebuild.run
WHERE current_database()='deermind_nb_01' AND batch_id=:'batch' AND manifest=:'manifest'
    AND (SELECT count(*) FROM notebook_rebuild.run)=1 \gset
\echo :phase
SELECT 'live',file_id,storage_key,byte_size,sha256 FROM runtime.file_objects
UNION ALL
SELECT 'live',staged_key,replace(staged_key::text,'-','')||'.blob',byte_count,sha256
FROM interaction.answer_images WHERE staged_key IS NOT NULL;
\if :cleaned
SELECT 'retired',file_id,storage_key,byte_size,sha256 FROM notebook_rebuild.retired_files
UNION ALL
SELECT 'staged',staged_key,replace(staged_key::text,'-','')||'.blob',byte_count,sha256
FROM notebook_rebuild.retired_staged;
\endif
ROLLBACK;
"""


def inventory(output: str, action: str) -> tuple[Files, Files]:
    """绑定过的图片可能同时在两张表登记，按物理 ID 核验一次。保留引用优先。"""
    phase, *rows = output.splitlines()
    if phase != "cleaned" and (action != "plan" or phase not in ("staged", "verified")):
        raise RuntimeError("尚未提交清理事务")
    live: Files = {}
    retired: Files = {}
    for row in rows:
        kind, identity, key, size, digest = row.split("|")
        if (
            kind not in ("live", "retired", "staged")
            or key != f"{UUID(identity).hex}.blob"
            or not size.isdecimal()
            or not re.fullmatch("[0-9a-f]{64}", digest)
        ):
            raise RuntimeError("文件登记格式错误")
        target = live if kind == "live" else retired
        record = (int(size), digest)
        if target.setdefault(key, record) != record:
            raise RuntimeError("重复登记的文件内容不一致")
        if kind == "retired" and key in live:
            raise RuntimeError("清理清单引用了保留文件")
    for key in live.keys() & retired.keys():
        if retired.pop(key) != live[key]:
            raise RuntimeError("暂存图片与保留文件内容不一致")
    if not live or (phase == "cleaned") != bool(retired):
        raise RuntimeError("保留或清理清单与阶段不符")
    return live, retired


def credentials(root: Path) -> dict[str, tuple[int, ...]]:
    """凭据目录不属于文件清单。只比较目录与文件元数据，禁止打开凭据。"""
    folder = root / CREDENTIALS
    if not os.path.lexists(folder):
        return {}
    if not stat.S_ISDIR(folder.lstat().st_mode) or folder.is_mount():
        raise RuntimeError("凭据目录不符合要求")
    result: dict[str, tuple[int, ...]] = {}
    for path in (folder, *folder.iterdir()):
        info = path.lstat()
        if path != folder and (
            not stat.S_ISREG(info.st_mode)
            or info.st_nlink != 1
            or not re.fullmatch("[0-9a-f]{32}", path.name)
        ):
            raise RuntimeError("凭据目录存在意外文件、链接或子目录")
        result[path.name] = (
            info.st_dev,
            info.st_ino,
            info.st_mode,
            info.st_uid,
            info.st_gid,
            info.st_size,
            info.st_mtime_ns,
            info.st_ctime_ns,
        )
    return result


def contents(folder: Path, *, volume: bool = False) -> Files:
    if folder.resolve(strict=True) != folder:
        raise RuntimeError("目录含有符号链接")
    files: Files = {}
    for path in folder.iterdir():
        info = path.lstat()
        if path.name == CREDENTIALS:
            if volume and stat.S_ISDIR(info.st_mode):
                continue
            raise RuntimeError("凭据目录类型或位置不符")
        if not stat.S_ISREG(info.st_mode) or info.st_nlink != 1:
            raise RuntimeError("发现目录、链接或非常规文件，停止操作")
        with path.open("rb") as source:
            digest = hashlib.file_digest(source, "sha256").hexdigest()
        files[path.name] = (info.st_size, digest)
    return files


def reconcile(root: Path, archive: Path, live: Files, retired: Files, action: str) -> None:
    """必须先核对两侧全集再移动。中途失败后，重试与回退都可从实际位置继续。"""
    active = contents(root, volume=True)
    protected = credentials(root)
    saved = contents(archive) if os.path.lexists(archive) else {}
    if (saved.keys() - retired.keys()) or (active.keys() & saved.keys()):
        raise RuntimeError("隔离区有清单以外的文件或同名冲突")
    for name, record in (live | retired).items():
        if active.get(name, saved.get(name)) != record:
            raise RuntimeError(f"文件缺失或损坏 {name}")
    unknown = sorted(active.keys() - live.keys() - retired.keys())
    print(
        f"live={len(live)} retired={len(retired)} quarantined={len(saved)} unknown={len(unknown)}"
    )
    if unknown:
        print("未登记，原地保留", unknown[:10])
    if action == "verify" and saved.keys() != retired.keys():
        raise RuntimeError("隔离卷仍有待移出的旧文件")
    if action not in ("clean", "restore"):
        return
    pending = retired.keys() - saved.keys() if action == "clean" else saved.keys()
    if not pending:
        return
    archive.mkdir(mode=0o700, exist_ok=True)
    if archive.stat().st_dev != root.stat().st_dev:
        raise RuntimeError("跨文件系统无法原子移出")
    source, dest = (root, archive) if action == "clean" else (archive, root)
    for key in sorted(pending):
        if os.path.lexists(dest / key):
            raise RuntimeError("拒绝覆盖已有文件")
        (source / key).rename(dest / key)
    for folder in (source, dest):
        fd = os.open(folder, os.O_RDONLY | os.O_DIRECTORY)
        try:
            os.fsync(fd)
        finally:
            os.close(fd)
    if credentials(root) != protected:
        raise RuntimeError("文件操作期间凭据元数据发生变化")
    if contents(root, volume=True) != (
        {k: active[k] for k in unknown} | live | (retired if action == "restore" else {})
    ):
        raise RuntimeError("文件操作后隔离卷不符")
    if contents(archive) != (retired if action == "clean" else {}):
        raise RuntimeError("文件操作后隔离区不符")
    print(f"{action}={len(pending)}")


def kubectl(*args: str, sql: str = "") -> str:
    return subprocess.run(
        ["kubectl", "-n", "deermind-m1", *args],
        input=sql,
        text=True,
        stdout=subprocess.PIPE,
        check=True,
    ).stdout


def volume() -> Path:
    """检查绑定的 local-path 卷和挂载者，拒绝源卷、切换后的环境与仍有写入者的副本。"""
    claim = json.loads(kubectl("get", "pvc", CLAIM, "-o", "json"))
    name = f"pvc-{UUID(claim['metadata']['uid'])}"
    if claim["spec"]["volumeName"] != name or claim["status"]["phase"] != "Bound":
        raise RuntimeError("隔离文件卷未绑定")
    pv = json.loads(kubectl("get", "pv", name, "-o", "json"))["spec"]
    root = STORAGE / f"{name}_deermind-m1_{CLAIM}"
    ref = pv["claimRef"]
    if (
        ref["namespace"] != "deermind-m1"
        or ref["name"] != CLAIM
        or ref["uid"] != claim["metadata"]["uid"]
        or pv["local"]["path"] != str(root)
        or root.is_mount()
    ):
        raise RuntimeError("文件卷身份不符")
    for item in json.loads(kubectl("get", "deploy,pod", "-o", "json"))["items"]:
        deployment = item["kind"] == "Deployment"
        spec = item["spec"]["template"]["spec"] if deployment else item["spec"]
        if not any(
            vol.get("persistentVolumeClaim", {}).get("claimName") == CLAIM
            for vol in spec.get("volumes", [])
        ):
            continue
        if deployment:
            if item["metadata"]["name"].startswith("dm-nb-") and item["spec"]["replicas"] == 0:
                continue
        elif item["status"]["phase"] in ("Succeeded", "Failed"):
            continue
        raise RuntimeError("隔离卷仍挂载或已切换，禁止操作")
    return root


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("database", choices=[DATABASE])
    parser.add_argument("manifest")
    parser.add_argument(
        "action", nargs="?", choices=["plan", "clean", "verify", "restore"], default="plan"
    )
    args = parser.parse_args()
    os.environ["KUBECONFIG"] = "/etc/rancher/k3s/k3s.yaml"
    if (
        os.getenv("WSL_DISTRO_NAME") != "DeerMind-M1"
        or not re.fullmatch("[a-f0-9]{64}", args.manifest)
        or WORK.resolve(strict=True) != WORK
        or args.manifest != (WORK / "manifest").read_text().strip()
        or kubectl("config", "current-context").strip() != "default"
    ):
        raise RuntimeError("运行环境或清单不符")
    with (WORK / "lock").open("rb") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        root = volume()
        result = kubectl(
            "exec",
            "-i",
            "deermind-postgres-0",
            "--",
            "psql",
            "-XqAt",
            "-v",
            "ON_ERROR_STOP=1",
            "-U",
            "postgres",
            "-d",
            DATABASE,
            "-v",
            f"batch={BATCH}",
            "-v",
            f"manifest={args.manifest}",
            sql=INVENTORY,
        )
        live, retired = inventory(result, args.action)
        reconcile(root, WORK / root.name, live, retired, args.action)


if __name__ == "__main__":
    main()
