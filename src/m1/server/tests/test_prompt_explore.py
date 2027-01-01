"""探索实验只使用临时文件与合成数据；在 HTTP 传输层拦截所有请求。"""

import json
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import httpx2

from quality.prompt_lab import __main__ as cli
from quality.prompt_lab import report, runner
from quality.prompt_lab.runner import Row, records


def obj(**fields: Row) -> Row:
    return dict(type="object", properties=fields, required=list(fields), additionalProperties=False)


def array(item: Row) -> Row:
    return dict(type="array", items=item)


def write(file: Path, data: object) -> None:
    file.write_text(json.dumps(data, ensure_ascii=False), encoding="utf8")


def reply(output: Row, finish: str = "tool_calls") -> httpx2.Response:
    call = dict(name="submit_candidate", arguments=json.dumps(output, ensure_ascii=False))
    message = dict(role="assistant", tool_calls=[dict(id="c", type="function", function=call)])
    return httpx2.Response(
        200,
        json=dict(
            id="test",
            object="chat.completion",
            created=1,
            model="deepseek-flash",
            choices=[dict(index=0, message=message, finish_reason=finish)],
            usage=dict(prompt_tokens=20, completion_tokens=10, total_tokens=30),
        ),
    )


class ExploreTests(unittest.TestCase):
    def setUp(self) -> None:
        root = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.root = root
        self.enterContext(patch.object(runner, "ROOT", root))
        self.enterContext(patch.object(report, "ROOT", root))
        self.enterContext(patch.object(cli, "ROOT", root))
        self.enterContext(patch.dict(os.environ, M1_DEEPSEEK_API_KEY="", M1_OPENAI_API_KEY=""))
        self.enterContext(patch.object(cli, "purposes", side_effect=AssertionError))
        self.send = self.enterContext(patch("httpx2.AsyncHTTPTransport.handle_async_request"))
        self.folder = root / "draft"
        (self.folder / "cases").mkdir(parents=True)
        self.config: Row = dict(
            id="intent",
            version=1,
            question="能否给出依据？",
            model=dict(provider="deepseek", name="deepseek-flash", thinking="disabled"),
            limits=dict(max_requests=6, max_output_tokens=4096),
            references=[dict(input="nodes[].id", output="results[].refs[]")],
        )
        self.text: Row = dict(type="string", minLength=1)
        self.schema = obj(
            results=array(
                obj(
                    refs=dict(**array(self.text), minItems=1),
                    kind=dict(type="string", enum=["示范", "训练"]),
                    reason=self.text,
                )
            )
        )
        self.valid: Row = dict(results=[dict(refs=["a"], kind="示范", reason="合成依据")])
        self.configure()
        write(self.folder / "input.schema.json", obj(nodes=array(obj(id=self.text))))
        for case in ("a", "b"):
            write(self.folder / "cases" / f"{case}.json", dict(nodes=[dict(id=case)]))

    def configure(self) -> None:
        write(self.folder / "experiment.json", self.config)
        write(self.folder / "output.schema.json", self.schema)
        (self.folder / "instructions.md").write_text("只处理材料。", encoding="utf8")

    def invoke(self, *args: str) -> int:
        with patch.object(sys, "argv", ["lab", *args]):
            return cli.main()

    def preview(self, *extra: str, name: str = "plan") -> int:
        return self.invoke("preview", "--name", name, "--experiment", str(self.folder), *extra)

    def run_plan(self, *responses: object, plan: str = "plan", name: str = "result") -> int:
        self.send.side_effect = responses
        with patch.dict(os.environ, M1_DEEPSEEK_API_KEY="local-test-credential"):
            return self.invoke("run", "--plan", plan, "--name", name)

    def test_x1_distinct_experiments_without_registration(self) -> None:
        with patch("quality.prompt_lab.transport.model_credential", side_effect=AssertionError):
            self.assertEqual(self.preview("--case", "a"), 0)
        first = records("plan")[0]["attempts"][0]["request"]
        self.assertEqual(first["thinking"], {"type": "disabled"})
        self.assertNotIn("reasoning_effort", first)
        self.assertEqual(first["max_tokens"], 4096)
        self.assertEqual(json.loads(first["messages"][-1]["content"]), dict(nodes=[dict(id="a")]))
        self.folder = self.root / "another"
        (self.folder / "cases").mkdir(parents=True)
        self.config.update(id="materials", references=[])
        self.schema = obj(complete={"type": "boolean"}, missing=array(self.text), reason=self.text)
        self.configure()
        write(self.folder / "cases/q.json", dict(prompt="见下图", images=[]))
        self.assertEqual(self.preview(name="materials"), 0)
        second = records("materials")[0]["attempts"][0]["request"]
        self.assertIn("complete", second["tools"][0]["function"]["parameters"]["properties"])
        self.assertNotEqual(first["tools"], second["tools"])
        self.send.assert_not_called()
        self.assertEqual(
            self.run_plan(reply(dict(complete="true", missing=[], reason="错")), plan="materials"),
            1,
        )
        self.assertEqual(records("result")[0]["state"], "invalid")

    def test_high_thinking_is_frozen_with_flash_request(self) -> None:
        self.config["model"]["thinking"] = "high"
        self.configure()
        self.assertEqual(self.preview("--case", "a"), 0)
        self.send.assert_not_called()
        wire = records("plan")[0]["attempts"][0]["request"]
        self.assertEqual(wire["thinking"], {"type": "enabled"})
        self.assertEqual(wire["reasoning_effort"], "high")
        self.assertEqual(wire["max_tokens"], 4096)
        with self.assertRaises(ValueError):
            self.invoke("run", "--plan", "plan", "--name", "change", "--thinking", "disabled")
        self.assertEqual(self.run_plan(reply(self.valid)), 0)
        self.send.assert_called_once()
        self.assertEqual(json.loads(self.send.call_args.args[0].content), wire)
        self.assertEqual(records("result")[0]["settings"]["thinking"], "high")

    def test_x2_reject_entire_batch_before_contact(self) -> None:
        with self.assertRaisesRegex(ValueError, "重复"):
            self.preview("--case", "a", "--case", "a")
        with self.assertRaisesRegex(ValueError, "上限"):
            self.preview("--repeat", "4")
        for field, value in [
            ("references", [dict(input="nodes[].id", output="wrong")]),
            ("model", dict(provider="deepseek", name="other", thinking="high")),
            ("model", dict(provider="deepseek", name="deepseek-v4-pro", thinking="high")),
            (
                "model",
                dict(provider="deepseek", name="deepseek-flash", thinking="provider_default"),
            ),
        ]:
            write(self.folder / "experiment.json", {**self.config, field: value})
            with self.assertRaises(ValueError):
                self.preview()
        self.configure()
        write(self.folder / "output.schema.json", {**self.schema, "$ref": "hidden"})
        with self.assertRaisesRegex(ValueError, "ref"):
            self.preview()
        self.configure()
        write(self.folder / "cases/b.json", dict(nodes=[dict(id=5)]))
        with self.assertRaisesRegex(ValueError, "b.*nodes.*id"):
            self.preview()
        self.assertFalse((self.root / "experiments" / "plan").exists())
        self.send.assert_not_called()

    def test_x3_freeze_repeat_and_drift(self) -> None:
        self.assertEqual(self.preview("--case", "a", "--case", "b", "--repeat", "3"), 0)
        rows = records("plan")
        self.assertEqual(len(rows), 6)
        self.assertEqual(len({r["wire"] for r in rows}), 2)
        self.assertEqual(len({r["wire"] for r in rows[:3]}), 1)
        file = self.root / "experiments/plan/plan.snapshot"
        before = file.read_bytes()
        (self.folder / "instructions.md").write_text("改动", encoding="utf8")
        write(self.folder / "cases/a.json", dict(nodes=[dict(id="changed")]))
        with (
            patch("quality.prompt_lab.explore.signature", return_value="changed"),
            self.assertRaisesRegex(ValueError, "计划"),
        ):
            self.run_plan()
        self.send.assert_not_called()
        alt = dict(results=[dict(refs=["b"], kind="训练", reason="示例")])
        self.assertEqual(self.run_plan(*[reply(x) for x in [self.valid] * 3 + [alt] * 3]), 0)
        self.assertEqual(file.read_bytes(), before)
        self.assertEqual(self.send.call_count, 6)
        for req, record in zip(self.send.call_args_list, rows, strict=True):
            wire = json.loads(req.args[0].content)
            self.assertEqual(wire, record["attempts"][0]["request"])
            self.assertEqual(len(wire["messages"]), 2)
        with self.assertRaises(FileExistsError):
            self.run_plan()
        self.assertEqual(self.send.call_count, 6)

    def test_x4_failures_stay_separate(self) -> None:
        self.preview("--case", "a", "--repeat", "6")
        wrong = dict(results=[dict(refs=["other"], kind="训练", reason="示例")])
        res = self.run_plan(
            httpx2.ReadTimeout("hidden"),
            reply(self.valid, "length"),
            reply({}),
            reply(wrong),
            reply(dict(results=[])),
            reply(self.valid),
        )
        self.assertEqual(res, 1)
        self.assertEqual(self.send.call_count, 6)
        rows = records("result")
        self.assertEqual(
            [r["state"] for r in rows],
            ["failed", "failed", "invalid", "review", "schema", "schema"],
        )
        self.assertIn("截断", rows[1]["reason"])
        self.assertIn("results", rows[2]["reason"])
        self.assertIn("results[0].refs[0]", rows[3]["reason"])
        self.assertEqual(rows[4]["output"], dict(results=[]))
        self.assertNotIn("hidden", str(rows))
        self.assertEqual(sum(bool(a.get("sent")) for r in rows for a in r["attempts"]), 6)

    def test_x5_recheck_uses_saved_responses(self) -> None:
        self.config["references"] = []
        self.configure()
        self.preview("--case", "b")
        self.assertEqual(self.run_plan(reply(self.valid)), 0)
        original = records("result")
        self.assertEqual(original[0]["state"], "schema")
        self.config["references"] = [dict(input="nodes[].id", output="results[].refs[]")]
        self.configure()
        self.assertEqual(
            self.invoke(
                "recheck", "--source", "result", "--experiment", str(self.folder), "--name", "check"
            ),
            1,
        )
        row = records("check")[0]
        self.assertEqual(row["prior"]["state"], "schema")
        self.assertEqual(row["state"], "review")
        self.config["references"] = []
        self.schema = obj(other=self.text)
        self.configure()
        self.assertEqual(
            self.invoke(
                "recheck",
                "--source",
                "result",
                "--experiment",
                str(self.folder),
                "--name",
                "changed",
            ),
            1,
        )
        changed = records("changed")[0]
        self.assertEqual(changed["state"], "invalid")
        self.assertNotIn("output", changed)
        self.assertEqual(changed["prior"]["state"], "schema")
        self.assertEqual(records("result"), original)
        self.assertEqual(self.send.call_count, 1)

    def test_x6_diff_and_isolated_reviews(self) -> None:
        self.preview("--case", "a")
        self.run_plan(reply(self.valid))
        self.config["model"] = dict(
            provider="deepseek", name="deepseek-v4-flash", thinking="disabled"
        )
        self.configure()
        with patch.dict(os.environ, M1_DEEPSEEK_MODEL="deepseek-v4-flash"):
            self.preview("--case", "a", name="flash")
            with (
                patch.dict(os.environ, M1_DEEPSEEK_MODEL="changed"),
                self.assertRaisesRegex(ValueError, "模型"),
            ):
                self.run_plan(plan="flash", name="drift")
            self.assertEqual(self.send.call_count, 1)
            self.run_plan(reply(self.valid), plan="flash", name="other")
        self.schema = obj(complete={"type": "boolean"})
        self.configure()
        (self.folder / "instructions.md").write_text("新指令", encoding="utf8")
        self.config["references"] = []
        write(self.folder / "experiment.json", self.config)
        write(self.folder / "cases/a.json", dict(nodes=[dict(id="z")]))
        with patch.dict(os.environ, M1_DEEPSEEK_MODEL="deepseek-v4-flash"):
            self.preview(name="combined")
        for candidate in ("other", "combined"):
            path = report.report(["result", candidate], None)
            html = path.read_text(encoding="utf8")
            groups = json.loads(html.split('id="payload">')[1].split("</script>")[0])["experiments"]
            a, b = groups["result"][0], groups[candidate][0]
            self.assertNotEqual(a["review_key"], b["review_key"])
            self.assertNotEqual(a["settings"], b["settings"])
            if candidate == "other":
                self.assertEqual(a["fingerprint"], b["fingerprint"])
            else:
                self.assertEqual(len(groups["combined"]), 2)
                for key in ("prompt", "instructions", "schema"):
                    self.assertNotEqual(a[key], b[key])

    def test_x7_isolation_and_redaction(self) -> None:
        self.preview("--case", "a")
        out = dict(results=[dict(refs=["a"], kind="训练", reason="</script>local-test-credential")])
        self.assertEqual(self.run_plan(reply(out)), 0)
        html = report.report(["result"], None).read_text(encoding="utf8")
        self.assertNotIn("</script>local", html)
        self.assertNotIn("local-test-credential", html)
        self.assertIn("[REDACTED]", html)
        self.assertEqual(self.send.call_count, 1)
        self.assertEqual(
            set(p.name for p in self.root.iterdir()), {"draft", "experiments", "reports"}
        )
        with self.assertRaises(ValueError):
            self.invoke("run", "--experiment", str(self.folder), "--name", "bad")
