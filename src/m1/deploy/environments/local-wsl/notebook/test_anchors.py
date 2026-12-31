"""隔离维护脚本回归。只用合成卡、原裁决函数与查询替身，不连接真实环境。"""

import json
from argparse import Namespace
from types import SimpleNamespace
from unittest import IsolatedAsyncioTestCase, TestCase
from unittest.mock import AsyncMock
from uuid import UUID, uuid4

from anchors import DATABASE, Batch, freeze, load, read_group, restore, validate_group
from deermind.abstractions.events import Ref
from deermind.abstractions.question import ResponseItem
from deermind.product.materials import anchor_release
from deermind.product.materials.anchors import approval_key, checks, next_step, reconcile
from deermind.product.public.anchors import (
    Anchor,
    AnchorAudit,
    Card,
    ChangeProof,
    Choice,
    Finding,
    Part,
    Solve,
)
from deermind.product.public.material_editions import (
    CapabilityRequirement,
    DraftAssessment,
    ModelTask,
    TeachingModel,
)


def sample(*, all_excluded: bool = False) -> Batch:
    """原 A 通过，B 由反核找出可行方案，C 两轮均排除。"""
    task = ModelTask(
        key="t",
        name="平均分",
        description="列式求每份数量",
        chapter_id=uuid4(),
        source_nodes=[uuid4()],
        task_type="knowledge_application",
        knowledge_key=None,
        capability_requirements=[CapabilityRequirement(id="R1", text="列式计算")],
        assessment_requirements=DraftAssessment(understanding=None, transfer_constraint=None),
    )
    model = TeachingModel(tasks=[task], knowledge=[])
    originals: list[dict[str, object]] = []
    for row in reconcile(model, [], []):
        raw = row.model_dump(mode="json")
        raw.update(
            status="accepted",
            fingerprint="legacy",
            item_id=str(uuid4()),
            item_version=1,
            ref_revision=7,
            card={"legacy": True},
        )
        if row.role != "independent":
            decision = Choice(
                role=row.role,
                decision="try" if row.role == "A" and not all_excluded else "exclude",
                reason="原始依据",
            )
            raw.update(initial=decision.model_dump())
            if row.role == "B":
                raw.update(counter=decision.model_copy(update={"decision": "try"}).model_dump())
            if row.role == "C" or all_excluded:
                raw.update(
                    status="excluded",
                    reason="无适用类别",
                    counter=decision.model_dump(),
                    item_id=None,
                    item_version=None,
                    ref_revision=0,
                )
        originals.append(raw)
    return Batch(uuid4(), uuid4(), model, [], freeze(originals, ["t"]), "stamp", True, 2, "staged")


def approve(batch: Batch, row: Anchor, stem: str) -> Anchor:
    """构造审核摘要与题卡匹配的合成审核记录。"""
    card = Card(
        title="平均分",
        stem=stem,
        parts=[
            Part(
                prompt="求每组数量。",
                answer="4",
                basis="列式与结果均正确",
                solution="8÷2=4",
                responses=[ResponseItem(key="r", kind="free")],
                answer_key={},
            )
        ],
    )
    codes = checks(batch.model.tasks[0], row.role, card)
    audit = AnchorAudit(
        change=None
        if row.role == "independent"
        else ChangeProof(
            kind="representation" if row.role == "A" else "distractor",
            quote=stem,
            test="原始条件",
            consequence="改变后条件",
        ),
        findings=[Finding(code=c, verdict="pass", evidence="合成测试") for c in codes],
        issue="",
    )
    blind = Solve(answers=["4"], responses={"1": {"r": "4"}}, issue="")
    approved = row.model_copy(
        update={
            "card": card,
            "audit": audit,
            "blind": blind,
            "status": "accepted",
            "reviewer": str(uuid4()),
        }
    )
    return approved.model_copy(update={"approval": approval_key(approved)})


class AnchorRestoreTests(TestCase):
    """原题与原判定独立处理，复用判定不能跳过重新审核。"""

    def test_no_transfer_remains_closed_on_prepare(self) -> None:
        """三类全排除时，正式准备流程不需要新的模型调用，整组仅独立题待绑定。"""
        batch = sample(all_excluded=True)
        rows = reconcile(batch.model, [], [])
        rows[0] = approve(batch, rows[0], "8 个苹果分 2 组。")
        ready, approvals = restore(batch, rows, {"t"}, {})
        repeated = reconcile(batch.model, [], ready)
        self.assertIsNone(next_step(batch.model, [], repeated))
        self.assertEqual([r.status for r in repeated], ["accepted"] + ["excluded"] * 3)
        self.assertEqual(anchor_release.verify(batch.model, repeated), {"t": False})
        validate_group(batch, repeated, "t", approvals)

    def test_seed_waits_for_independent_then_skips_types(self) -> None:
        """确认前停止。恢复后每个角色的下一次模型调用必须是建题。"""
        batch = sample()
        rows = reconcile(batch.model, [], [])
        with self.assertRaises(RuntimeError):
            restore(batch, rows, {"t"}, {})
        rows[0] = approve(batch, rows[0], "8 个苹果分 2 组。")
        pending = rows[0].model_copy(update={"status": "confirmation", "approval": ""})
        self.assertIsNone(next_step(batch.model, [], [pending, *rows[1:]]))
        stale = reconcile(batch.model, [], rows)
        step = next_step(batch.model, [], stale)
        self.assertIsNotNone(step)
        self.assertEqual(step and step.purpose, "anchor_types")
        ready, records = restore(batch, stale, {"t"}, {})
        self.assertEqual(records, {"t": rows[0].approval})
        self.assertEqual(ready, reconcile(batch.model, [], ready))
        self.assertEqual(ready[3].status, "excluded")
        self.assertEqual(ready[3].reason, "无适用类别")
        for item in ready[1:]:
            self.assertIsNone(item.card)
            self.assertIsNone(item.blind)
            self.assertIsNone(item.audit)
            self.assertIsNone(item.item_id)
            self.assertNotEqual(item.fingerprint, "legacy")
            step = next_step(batch.model, [], ready, "t", item.role)
            self.assertEqual(step and step.purpose, None if item.role == "C" else "anchor_generate")

    def test_resume_and_rebuild_when_independent_changed(self) -> None:
        """恢复重放不丢已审核的题。新独立题使旧组失效，三类都按新指纹处理。"""
        batch = sample()
        rows = reconcile(batch.model, [], [])
        rows[0] = approve(batch, rows[0], "8 个苹果分 2 组。")
        ready, records = restore(batch, rows, {"t"}, {})
        ready[1] = approve(batch, ready[1], "表格给出 8 和 2。")
        ready[2] = approve(batch, ready[2], "8 个苹果和 3 个梨，苹果分 2 组。")
        validate_group(batch, ready, "t", records)
        self.assertEqual(restore(batch, ready, {"t"}, records), (ready, {}))
        with self.assertRaises(RuntimeError):
            validate_group(batch, ready, "t", {})
        updated = [approve(batch, rows[0], "把 8 支笔平均分成 2 份。"), *ready[1:]]
        changed, _ = restore(batch, reconcile(batch.model, [], updated), {"t"}, records)
        for before, after in zip(ready[1:], changed[1:], strict=True):
            self.assertNotEqual(before.fingerprint, after.fingerprint)
            self.assertEqual(before.initial, after.initial)
            self.assertEqual(before.counter, after.counter)
            self.assertIsNone(after.card)


class AnchorGuardTests(IsolatedAsyncioTestCase):
    """目标不匹配或命中旧题时禁止继续。"""

    async def test_refuse_wrong_database_manifest_phase_or_actor(self) -> None:
        """正式库、错误清单、封存后重写或非管理员均不进入业务操作。"""
        args = Namespace(action="seed", batch=uuid4(), manifest="abc", actor=uuid4())
        for values in (
            ["production"],
            [DATABASE, None],
            [DATABASE, "verified"],
            [DATABASE, "cleaned"],
            [DATABASE, "staged", None],
        ):
            db = AsyncMock()
            db.scalar.side_effect = values
            with self.assertRaises(RuntimeError):
                await load(db, args)
            db.execute.assert_not_called()

    async def test_old_anchor_identity_rejected(self) -> None:
        """即便新旧题内容相同，旧 ID 仍会拦截整组提交。"""
        batch = sample()
        db = AsyncMock()
        db.execute.return_value = [
            SimpleNamespace(role=role, reused=True) for role in ["independent", "A", "B"]
        ]
        with self.assertRaisesRegex(RuntimeError, "旧题"):
            await read_group(
                db, Namespace(edition=UUID(int=1)), batch, list(batch.frozen.values()), "t"
            )

    async def test_bound_cards_match_runtime_for_enabled_roles_only(self) -> None:
        """真实绑定投影和运行时读取共用一批合成题，替身仅负责存取。"""
        args = Namespace(edition=uuid4(), batch=uuid4())
        batch = sample()
        rows = reconcile(batch.model, [], [])
        rows[0] = approve(batch, rows[0], "8 个苹果分 2 组。")
        rows, approvals = restore(batch, rows, {"t"}, {})
        rows[1] = approve(batch, rows[1], "表格给出 8 和 2。")
        rows[2] = approve(batch, rows[2], "8 个苹果和 3 个梨，苹果分 2 组。")
        validate_group(batch, rows, "t", approvals)
        db, bank = AsyncMock(), AsyncMock()
        bank.current_anchors.return_value = {
            key: (a.item_id, a.item_version, a.ref_revision, True)
            for key, a in batch.frozen.items()
            if a.status == "accepted"
        }
        bank.bind_anchor.side_effect = [(uuid4(), 1) for _ in range(3)]
        actor = Ref(owner="product", type="account", id=str(uuid4()))
        await anchor_release.bind(db, bank, args.edition, batch.course, actor, uuid4(), rows, "t")
        saved: list[SimpleNamespace] = []
        for row, call in zip(rows[:3], bank.bind_anchor.await_args_list, strict=True):
            binding = call.args[-1]
            saved.append(
                SimpleNamespace(
                    role=binding.role,
                    item_id=row.item_id,
                    item_version=row.item_version,
                    task_id=binding.task.object_id,
                    task_version=binding.task.version,
                    revision=binding.revision + 1,
                    proof=json.loads(binding.proof),
                    content=binding.content.model_dump(mode="json"),
                    approval=row.approval,
                    reused=False,
                )
            )
        db.execute.return_value = saved
        report = await read_group(db, args, batch, rows, "t")
        self.assertEqual([r["runtime"] for r in report], ["passed", "passed", "passed", "absent"])
        saved[1].approval = "wrong"
        with self.assertRaisesRegex(RuntimeError, "证据不一致"):
            await read_group(db, args, batch, rows, "t")
