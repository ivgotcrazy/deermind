"""只使用合成资料和离线预览，不访问数据库或模型服务。"""

import json
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from uuid import uuid4

from deermind.abstractions.ai.calls import AIRejected
from deermind.abstractions.encoding import canonical_json
from deermind.abstractions.question import ResponseItem
from deermind.bootstrap.book_operation import KC_JUDGE
from deermind.product.public.anchors import Card, Part, Solve
from pydantic import ValidationError

from quality.prompt_lab import __main__ as cli
from quality.prompt_lab import report, runner
from quality.prompt_lab.anchors import Draft, Sample, samples
from quality.prompt_lab.runner import (
    Row,
    dump,
    inputs,
    instructions,
    plan,
    prepare,
    purposes,
    run_one,
)
from quality.prompt_lab.transport import Trace, handle_for


def sample() -> Sample:
    node = str(uuid4())
    model = {
        "tasks": [
            dict(
                key="unit",
                name="演示任务",
                description="按单位分组",
                chapter_id=str(uuid4()),
                knowledge_key=None,
                task_type="knowledge_application",
                source_nodes=[node],
                assessment_requirements={"understanding": None, "transfer_constraint": None},
                capability_requirements=[{"id": "R1", "text": "写出组数"}],
            )
        ],
        "knowledge": [],
    }
    return Sample.model_validate_json(
        canonical_json(
            dict(
                model=model,
                course={"grade": "演示"},
                responses=["文字"],
                nodes=[
                    dict(
                        node_id=node,
                        parent_id=None,
                        node_kind="chapter",
                        sibling_order=1,
                        covered_page_ids=[],
                        content={"title": "分组"},
                    )
                ],
            )
        )
    )


def example() -> Card:
    return Card(
        title="内部题名",
        stem="两支笔，每组一支。",
        parts=[
            Part(
                prompt="分几组？",
                responses=[ResponseItem(key="r1", kind="free")],
                answer_key={},
                answer="两组",
                solution="逐支分组",
                basis="正确写出组数",
            )
        ],
    )


class PromptLabTests(unittest.IsolatedAsyncioTestCase):
    def setUp(self) -> None:
        self.enterContext(
            patch.dict(
                os.environ, {"M1_MATERIAL_MODEL_ENABLED": "true", "M1_MODEL_PROVIDER": "deepseek"}
            )
        )
        self.root = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.enterContext(patch.object(runner, "ROOT", self.root))
        self.enterContext(patch.object(cli, "ROOT", self.root))
        self.enterContext(patch.object(report, "ROOT", self.root))

    def test_cli_replay_preserves_or_overrides_thinking(self) -> None:
        source = self.root / "manual.json"
        dump(source, {"prompt": "合成输入"})

        def preview(name: str, *args: str) -> Row:
            with patch.object(sys, "argv", ["lab", "preview", "--name", name, *args]):
                self.assertEqual(cli.main(), 0)
            return runner.records(name)[0]["attempts"][0]["request"]

        with patch("httpx2.AsyncHTTPTransport.handle_async_request") as send:
            high = preview("high", "--input", str(source), "--thinking", "high")
            self.assertEqual(high["thinking"], {"type": "enabled"})
            self.assertEqual(high["reasoning_effort"], "high")
            self.assertEqual(preview("same", "--replay", "high"), high)
            off = preview("off", "--replay", "high", "--thinking", "disabled")
            self.assertNotIn("reasoning_effort", off)
            self.assertEqual(off, preview("default", "--input", str(source)))
            send.assert_not_called()

    def test_retired_judge_is_not_selectable(self) -> None:
        self.assertNotIn(KC_JUDGE.name, purposes())
        with self.assertRaisesRegex(ValueError, "已退出"):
            instructions(KC_JUDGE.name, "current", None, None)
        with self.assertRaisesRegex(ValueError, "已退出"):
            handle_for(KC_JUDGE, "核对知识", "合成材料")

    async def test_section_kc_uses_flash_and_a_real_output_limit(self) -> None:
        handle = handle_for(purposes()["book_section_kc"], "提炼知识", "合成材料")
        trace = Trace(preview=True)
        with patch("httpx2.AsyncHTTPTransport.handle_async_request") as send:
            await trace.execute(purposes()["book_section_kc"], handle)
            send.assert_not_called()
        wire = trace.attempts[0]["request"]
        self.assertEqual(wire["model"], "deepseek-flash")
        self.assertEqual(wire["thinking"], {"type": "disabled"})
        self.assertNotIn("reasoning_effort", wire)
        self.assertEqual(wire["max_tokens"], 65_536)
        self.assertNotIn("max_completion_tokens", wire)
        self.assertEqual(wire["temperature"], 0)
        self.assertLessEqual(await trace.remaining(handle), 360)

    async def test_output_ceiling_applies_to_both_reservation_and_wire(self) -> None:
        base = handle_for(purposes()["book_section_kc"], "提炼知识", "合成材料")
        for purpose_limit, run_limit in [(2048, 4096), (4096, 2048)]:
            binding = base.binding.model_copy(update={"max_output_tokens": purpose_limit})
            budget = base.budget.model_copy(update={"max_output_tokens": run_limit})
            handle = handle_for(
                purposes()["book_section_kc"], "提炼知识", "合成材料", (binding, budget)
            )
            trace = Trace(preview=True)
            await trace.execute(purposes()["book_section_kc"], handle)
            self.assertEqual(trace.attempts[0]["reserved_output"], 2048)
            self.assertEqual(handle.output_limit, 2048)
            self.assertEqual(trace.attempts[0]["request"]["max_tokens"], 2048)

    async def test_non_flash_run_rejected_before_credential_lookup(self) -> None:
        with patch.dict(os.environ, M1_MODEL_PROVIDER="openai"):
            handle = handle_for(purposes()["book_section_kc"], "提炼知识", "合成材料")
        trace = Trace(preview=False)
        with patch("quality.prompt_lab.transport.model_credential") as secret:
            with self.assertRaises(AIRejected):
                await trace.execute(purposes()["book_section_kc"], handle)
            secret.assert_not_called()
        self.assertEqual(trace.attempts, [])

    async def test_preview_assembles_wire_without_sending(self) -> None:
        s = sample()
        purpose, body = instructions("anchor_generate", "current", None, None)
        data = [dict(case="one", sample=s.model_dump(mode="json"))]
        rows = plan(data, purpose, body, "current", "current", 2)
        self.assertEqual([r["id"] for r in rows], ["one-r01", "one-r02"])
        self.assertEqual(rows[0]["fingerprint"], rows[1]["fingerprint"])
        with (
            patch("quality.prompt_lab.transport.model_credential") as lookup,
            patch("httpx2.AsyncHTTPTransport.handle_async_request") as send,
        ):
            await run_one(rows[0], purpose, True)
            lookup.assert_not_called()
            send.assert_not_called()
        self.assertEqual(rows[0]["state"], "preview")
        wire = rows[0]["attempts"][0]["request"]
        self.assertEqual([m["role"] for m in wire["messages"]], ["system", "user"])
        self.assertIn(body, wire["messages"][0]["content"])
        self.assertEqual(wire["messages"][1]["content"], s.step().prompt)
        self.assertEqual(wire["tools"][0]["function"]["name"], "submit_candidate")
        self.assertNotIn("authorization", wire)

    def test_draft_checks_channels_nodes_and_coverage(self) -> None:
        s = sample()
        p, body = instructions("anchor_generate", "draft", None, None)
        self.assertIs(p.output, Draft)
        row = plan(
            [dict(case="case", sample=s.model_dump(mode="json"))], p, body, "draft", "full", 1
        )[0]
        self.assertEqual(json.loads(row["prompt"]), s.packet())
        card = example().model_dump(mode="json")
        card["materials"] = []
        card["parts"][0].update(response=["文字"], materials=[])
        design: Row = dict(
            target="分组",
            sources=[str(s.nodes[0].node_id)],
            error_checks=["分错组"],
            parts=[dict(part=1, evidence={"R1": "写出组数"}, necessity="必备")],
        )
        out = dict(card=card, design=design, blocker=None)
        self.assertEqual(s.check(out, True), ("checked", ""))
        design["parts"][0]["evidence"] = {"R2": "不匹配"}
        self.assertIn("要求编号", s.check(out, True)[1])
        design["sources"] = ["unknown"]
        self.assertIn("教材依据", s.check(out, True)[1])
        card["parts"][0]["response"] = ["语音"]
        self.assertIn("渠道", s.check(out, True)[1])
        card["materials"] = ["无图"]
        self.assertIn("底图", s.check(out, True)[1])
        self.assertEqual(
            s.check(dict(card=None, design=None, blocker="缺素材"), True), ("blocked", "缺素材")
        )
        with self.assertRaises(ValidationError):
            Draft.model_validate({**out, "blocker": "与题卡同时存在"})

    def test_blind_step_sees_only_card_and_review_sees_both(self) -> None:
        s = sample()
        s = s.model_copy(update={"card": example()})
        self.assertEqual(
            json.loads(s.step().prompt),
            dict(
                stem="两支笔，每组一支。",
                question_type="solution",
                pictures=[],
                questions=[
                    dict(
                        key="1",
                        prompt="分几组？",
                        draw=False,
                        pictures=[],
                        responses=[dict(key="r1", kind="free", options=[])],
                    )
                ],
                question_count=1,
            ),
        )
        self.assertEqual(s.check(dict(answers=[], responses={}, issue=""), False)[0], "invalid")
        blind = Solve(answers=["独立求解"], responses={"1": {"r1": "两组"}}, issue="")
        s = s.model_copy(update={"blind": blind})
        review = json.loads(s.step().prompt)
        self.assertEqual(review["card"]["parts"][0]["answer"], "两组")
        self.assertEqual(review["blind"]["answers"], ["独立求解"])
        self.assertIn("要求R1", review["codes"])
        self.assertEqual(
            s.check({"findings": [], "issue": "", "change": None}, False)[0], "invalid"
        )
        with self.assertRaisesRegex(ValueError, "上游"):
            prepare(
                dict(case="case", sample=s.model_dump(mode="json")),
                instructions("anchor_solve", "current", None, None)[0],
                "current",
            )

    def test_skips_blocked_items_and_keeps_blind_objections(self) -> None:
        folder = self.root / "experiments" / "blind"
        folder.mkdir(parents=True)
        s = sample().model_copy(update={"card": example()})
        row: Row = dict(
            id="A",
            case="A",
            sample=s.model_dump(mode="json"),
            purpose="anchor_solve",
            state="review",
            output=dict(answers=["两组"], responses={"1": {"r1": "两组"}}, issue="单位有疑问"),
        )
        dump(folder / "a.json", row)
        dump(folder / "b.json", {**row, "state": "failed", "id": "B"})
        blocked = dict(answers=[], responses={}, issue="缺少底图", blocked={"1": ["r1"]})
        dump(folder / "c.json", {**row, "id": "C", "output": blocked})
        self.assertEqual(s.check(blocked, False)[0], "blocked")
        ok, failed, stopped = inputs(None, "blind", None)
        self.assertTrue(stopped["skip"])
        self.assertEqual(ok["sample"]["blind"]["issue"], "单位有疑问")
        self.assertTrue(failed["skip"])

    def test_rejects_different_editions_and_unsafe_requests(self) -> None:
        dump(self.root / "published-model.json", {"tree_id": "a"})
        dump(self.root / "published.json", {"edition_id": "b"})
        with self.assertRaisesRegex(ValueError, "版本"):
            samples(self.root, {})
        file = self.root / "tool.json"
        dump(file, {"tool_grants": ["read"]})
        with self.assertRaisesRegex(ValueError, "无工具"):
            inputs(None, None, file)
        with self.assertRaises(ValueError):
            runner.records("../outside")
        p, _ = instructions("anchor_generate", "v1", None, None)
        with self.assertRaisesRegex(ValueError, "凭据"):
            prepare(dict(case="x", manual={"password": "not-for-provider"}), p, "current")
        with self.assertRaisesRegex(ValueError, "重复"):
            plan([dict(case="x", manual={"v": 1})] * 2, p, "test", "current", "current", 1)

    def test_report_escapes_output_and_secrets_and_does_not_overwrite_runs(self) -> None:
        folder = self.root / "experiments" / "demo"
        folder.mkdir(parents=True)
        path = folder / "demo.json"
        dump(
            path,
            dict(
                id="case",
                fingerprint="hash",
                state="schema",
                output="</script><script>alert(1)",
                secret="do-not-save",
                settings={"model": "m"},
            ),
        )
        self.assertRaises(FileExistsError, dump, path, {})
        html = report.report(["demo"], [1.0, 2.0]).read_text("utf8")
        self.assertNotIn("<script>alert", html)
        self.assertIn(r"\u003c/script>", html)
        self.assertNotIn("do-not-save", html)
        self.assertRaises(ValueError, report.report, ["demo"], [-1.0, 0])
