"""第 0 阶段的独立合成验收学生。只在恢复验收后显式运行，不开通旧空间。"""

import argparse
import fcntl
import inspect
import json
import os
import secrets
import subprocess
from pathlib import Path
from uuid import UUID

from local_api import CONFIG
from review import BATCH, require_stage


async def provision() -> None:
    """隔离 Pod 内调用原管理服务。认证材料只从标准输入读取，不作为进程参数。"""
    import json
    import os
    import sys
    from pathlib import Path
    from uuid import UUID, uuid5

    from deermind.abstractions.events import Ref
    from deermind.bootstrap.accounts import configure_account_management, configure_usage
    from deermind.bootstrap.database import DatabaseSettings
    from deermind.infrastructure.database.connection import application_engine
    from deermind.product.public.notice import TEST_NOTICE
    from deermind.product.public.usage import ConfirmationInput, ConfirmUsageRequest
    from sqlalchemy import text

    settings = DatabaseSettings.from_environment()
    if settings.name != "deermind_nb_01" or settings.user != "deermind_app":
        raise RuntimeError("需要本批隔离数据库")
    data = json.load(sys.stdin)
    batch = UUID(data["batch"])
    engine = application_engine(settings.url())
    auth = None
    session = None
    try:
        async with engine.connect() as db:
            if not await db.scalar(
                text("""SELECT 1 FROM notebook_rebuild.run
                        WHERE batch_id=:batch AND manifest=:manifest AND phase='cleaned'"""),
                {"batch": batch, "manifest": data["manifest"]},
            ):
                raise RuntimeError("清理清单不符")
        manager, auth = await configure_account_management(engine)
        session = await auth.sign_in(
            data["admin_login"], data["admin_password"], "management-cli", None
        )
        source = Ref(owner="product", type="synthetic_verification", id=f"notebook-{batch}")
        receipt = await manager.create_student(
            session.view,
            request_id=uuid5(batch, "qa-account"),
            login=data["student_login"],
            name="错题本验收学生",
            password=data["student_password"],
            guardian_name="合成监护人",
            verification_ref=source,
            synthetic=True,
        )
        if receipt.result_ref is None or receipt.result_ref.type != "account":
            raise RuntimeError("合成学生创建回执缺少账号")
        student = UUID(receipt.result_ref.id)
        usage = configure_usage(engine, Path(os.environ["M1_FILES_ROOT"]))
        await usage.confirm(
            session.view,
            ConfirmUsageRequest(
                request_id=uuid5(batch, "qa-guardian"),
                expected_revision=1,
                confirmation=ConfirmationInput(
                    student_id=student,
                    kind="guardian_consent",
                    notice_ref=TEST_NOTICE,
                    decision="accepted",
                    source_ref=source,
                ),
            ),
        )
        await auth.sign_out(session.token, str(session.view.session_id), session.view.csrf_token)
        session = None
        session = await auth.sign_in(
            data["student_login"], data["student_password"], "management-cli", None
        )
        state = await usage.view(session.view)
        if state.student_id != student or state.notice_ref != TEST_NOTICE:
            raise RuntimeError("合成账号或测试告知不符")
        if not state.allowed and state.can_confirm:
            await usage.confirm(
                session.view,
                ConfirmUsageRequest(
                    request_id=uuid5(batch, "qa-assent"),
                    expected_revision=state.revision,
                    confirmation=ConfirmationInput(
                        student_id=student,
                        kind="student_assent",
                        notice_ref=state.notice_ref,
                        decision="accepted",
                        source_ref=state.source_ref,
                    ),
                ),
            )
        if not (await usage.view(session.view)).allowed:
            raise RuntimeError("尚有未确认的使用条件")
    finally:
        if session and auth:
            await auth.sign_out(
                session.token, str(session.view.session_id), session.view.csrf_token
            )
        await engine.dispose()


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--batch", required=True, type=UUID)
    parser.add_argument("--manifest", required=True)
    parser.add_argument("--run", action="store_true")
    args = parser.parse_args()
    os.environ["KUBECONFIG"] = "/etc/rancher/k3s/k3s.yaml"
    work = Path.home() / ".local/state/deermind-notebook" / str(BATCH)
    if args.batch != BATCH or (work / "manifest").read_text().strip() != args.manifest:
        parser.error("批号或清单不符")
    os.umask(0o077)
    with (work / "lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        report = json.loads((work / "spaces.json").read_text())
        if (
            report["spaces"] != report["source"]
            or any(report["blank"].values())
            or require_stage() != "cleaned"
        ):
            parser.error("先完成空白空间验收")
        if not args.run:
            print("仅检查。已核对隔离端口和空白空间验收结果。")
            return
        path = CONFIG / "notebook-student.json"
        if not path.exists():
            with path.open("x") as out:
                json.dump(
                    {
                        "student_login": "m1-nb-" + secrets.token_hex(8),
                        "student_password": secrets.token_urlsafe(32),
                    },
                    out,
                )
        admin = json.loads((CONFIG / "accounts.json").read_text())
        payload = {
            "admin_login": admin["admin_login"],
            "admin_password": admin["admin_password"],
            **json.loads(path.read_text()),
            "batch": str(BATCH),
            "manifest": args.manifest,
        }
        code = "import asyncio\n" + inspect.getsource(provision) + "\nasyncio.run(provision())"
        command = [
            "kubectl",
            "-n",
            "deermind-m1",
            "exec",
            "-i",
            "deployment/dm-nb-api",
            "--",
            "python",
            "-c",
            code,
        ]
        result = subprocess.run(
            command, input=json.dumps(payload), text=True, capture_output=True, timeout=240
        )
        if result.returncode:
            raise RuntimeError("本批合成账号开通或确认失败，请核对隔离 Pod 和验收配置")
        print("本批专用合成学生和测试使用确认已核对。")


if __name__ == "__main__":
    main()
