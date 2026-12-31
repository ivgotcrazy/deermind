"""模型管理回归。固定输入检查调用覆盖、分配、内联大小、凭据和预算，不访问供应商。"""

import asyncio
import os
import unittest
from tempfile import TemporaryDirectory
from unittest.mock import patch
from uuid import uuid4

import httpx2
from deermind.abstractions.ai.contracts import ExecutionConfig
from deermind.abstractions.encoding import canonical_json
from deermind.abstractions.events import INLINE_LIMIT
from deermind.bootstrap.domain_operation import analysis_config
from deermind.bootstrap.evaluation_operation import evaluation_config
from deermind.bootstrap.material_operation import material_config
from deermind.bootstrap.model_catalog import (
    STEPS,
    Catalog,
    ModelCommand,
    Provider,
    initial_catalog,
    model_routes,
    step_limit,
)
from deermind.bootstrap.model_config import model_credential
from deermind.bootstrap.model_management import Stored, fingerprint, update, write_credential
from deermind.bootstrap.model_probe import probe, sample, validate_connection
from deermind.bootstrap.notebook_proof import REVIEW, SOLVE
from deermind.bootstrap.recognition import PURPOSE as RECOGNIZE
from deermind.bootstrap.student_operation import greeting_config, student_config
from deermind.bootstrap.supply_operation import supply_config
from deermind.foundation.ai.routing import assign
from deermind.foundation.system.public.errors import RequestError
from deermind.infrastructure.ai.models import ZHIPU_ENDPOINT, bounded_tokens
from pydantic_ai.messages import BinaryContent, ModelRequest, UserPromptPart


class ModelManagementTests(unittest.TestCase):
    def setUp(self) -> None:
        env = patch.dict(
            os.environ,
            {
                "M1_MODEL_PROVIDER": "deepseek",
                "M1_DEEPSEEK_MODEL": "deepseek-flash",
                "M1_MATERIAL_MODEL_ENABLED": "true",
                "M1_STUDENT_MODEL_ENABLED": "true",
            },
        )
        env.start()
        self.addCleanup(env.stop)
        initial, ref = initial_catalog()
        self.state = Stored(**initial.model_dump(), refs={"default": ref})
        self.state.models["second"] = self.state.models["default"].model_copy(
            update={"name": "Flash 测试", "image": False, "output": 6000}
        )

    def test_high_probe_allows_reasoning_within_model_limit(self) -> None:
        provider = self.state.providers["default"]
        flash = self.state.models["default"]
        pro = flash.model_copy(update={"model": "deepseek-v4-pro", "thinking": "high"})
        _, body = sample(provider, pro)
        self.assertEqual(body["thinking"], {"type": "enabled"})
        self.assertEqual(body["reasoning_effort"], "high")
        self.assertEqual(body["max_tokens"], 2048)
        self.assertEqual(sample(provider, flash)[1]["max_tokens"], 512)
        limited = pro.model_copy(update={"output": 1024})
        self.assertEqual(sample(provider, limited)[1]["max_tokens"], 1024)

    def test_probe_reports_truncation_before_missing_tool_call(self) -> None:
        response = httpx2.Response(200, json={"choices": [{"finish_reason": "length"}]})
        with patch.object(httpx2.AsyncClient, "post", return_value=response):
            with self.assertRaisesRegex(RequestError, "输出上限"):
                asyncio.run(
                    probe(self.state.providers["default"], self.state.models["default"], "test")
                )

    def test_every_registered_business_purpose_maps_to_one_step(self) -> None:
        keys: list[str] = [call for s in STEPS for call in s.calls]
        self.assertEqual(len(keys), len(set(keys)))
        configs = [
            material_config(),
            student_config(),
            greeting_config(),
            analysis_config(),
            supply_config(),
            evaluation_config(1)[0],
        ]
        purposes = {k for c in configs if c for k in c.purpose_bindings}
        purposes.update(p.name for p in (RECOGNIZE, SOLVE, REVIEW))
        self.assertEqual(purposes, {k.partition("@")[0] for k in keys})

    def test_pinned_model_and_operation_limits(self) -> None:
        cfg = material_config()
        assert cfg
        before = assign(cfg, 1, model_routes(self.state))
        self.state.assignments.update({"domain": "second", "domain.dependency": "default"})
        after = assign(cfg, 2, model_routes(self.state))
        self.assertEqual(
            before.purpose_bindings["book_section_kc"].profile.profile_ref.id, "default"
        )
        self.assertEqual(after.purpose_bindings["book_section_kc"].max_output_tokens, 6000)
        self.assertEqual(
            after.purpose_bindings["book_prerequisite"].routing_source, "domain.dependency"
        )
        self.assertEqual(after.purpose_bindings["book_application_pair"].max_output_tokens, 2048)
        self.assertEqual(after.budget, before.budget)

    def test_shared_usage_is_separate(self) -> None:
        for config, purpose, change, step, unchanged in [
            (
                student_config(),
                "student_conversation",
                "student.summary",
                "activity_summary",
                "reply",
            ),
            (supply_config(), "check_supply", "supply.check", "check_candidates", "check_bank_0_1"),
        ]:
            assert config
            self.state.assignments[change] = "second"
            c = assign(config, 2, model_routes(self.state))
            selected = c.binding(purpose, step)
            other = c.binding(purpose, unchanged)
            assert selected and other
            self.assertEqual(selected.profile.profile_ref.id, "second")
            self.assertEqual(other.profile.profile_ref.id, "default")
            self.assertEqual(selected.prompt_ref, other.prompt_ref)
            self.assertEqual(selected.tool_refs, other.tool_refs)

    def test_preview_and_history_show_effective_limits_and_inheritance(self) -> None:
        limits = {s.scene + "." + s.key: step_limit(s) for s in STEPS}
        for config in (
            student_config(),
            greeting_config(),
            supply_config(),
            evaluation_config(1)[0],
            analysis_config(),
        ):
            assert config
            for binding in assign(config, 1, model_routes(self.state)).purpose_bindings.values():
                assert binding.routing_step
                self.assertEqual(limits[binding.routing_step], config.budget.max_output_tokens)
        _, details = update(
            self.state,
            ModelCommand(
                action="assign",
                revision=1,
                request_id=uuid4(),
                assignments={"global": "default", "student.summary": "default"},
            ),
        )
        self.assertIn("沿用上级 → DeepSeek Flash", details)
        self.assertNotIn("生效模型 ·", details)

    def test_zhipu_chat_validates_endpoint_image_and_routing(self) -> None:
        provider = Provider(name="智谱", adapter="zhipu_chat", url=ZHIPU_ENDPOINT)
        model = self.state.models["default"].model_copy(
            update={"provider": "glm", "model": "glm-5.3-flashx"}
        )
        validate_connection(provider, model)
        with self.assertRaises(RequestError):
            validate_connection(
                provider.model_copy(update={"url": "https://api.deepseek.com"}), model
            )
        path, body = sample(provider, model)
        self.assertEqual(path, "/chat/completions")
        self.assertEqual(body["messages"][0]["content"][1]["type"], "image_url")
        self.state.providers["glm"] = provider
        self.state.models["flashx"] = model
        self.state.assignments["pages.read"] = "flashx"
        routes = model_routes(self.state)
        profile = routes["book_page_review"].profile
        self.assertEqual(profile.adapter, "openai_chat")
        self.assertEqual(profile.base_url, ZHIPU_ENDPOINT)
        self.assertEqual(profile.connection_ref.id, "glm")
        self.assertEqual(routes["book_outline"].profile.base_url, "https://api.deepseek.com")
        image = BinaryContent(data=b"sample", media_type="image/png")
        self.assertGreater(
            bounded_tokens({}, [ModelRequest(parts=[UserPromptPart(content=[image])])], profile),
            1024,
        )

    def test_long_identifiers_round_trip_within_inline_limit(self) -> None:
        c = material_config()
        assert c
        uid = str(uuid4())
        self.state.providers[uid] = Provider(name="智谱", adapter="zhipu_chat", url=ZHIPU_ENDPOINT)
        self.state.models[uid] = self.state.models["default"].model_copy(
            update={"model": "x" * 96, "provider": uid}
        )
        self.state.assignments = {"global": uid, **{s.scene + "." + s.key: uid for s in STEPS}}
        pinned = assign(c, 1234, model_routes(self.state))
        data = canonical_json(pinned.model_dump(mode="json", exclude_defaults=True))
        self.assertLess(len(data.encode()) + 480, INLINE_LIMIT)
        self.assertEqual(ExecutionConfig.model_validate_json(data), pinned)

    def test_unusable_assignments_and_lock(self) -> None:
        for bad in (
            {},
            {"global": "second"},
            {"global": "default", "other": "second"},
            {"global": "missing"},
        ):
            with self.assertRaises(RequestError):
                model_routes(self.state.model_copy(update={"assignments": bad}))
        for changes in ({"enabled": False}, {"timeout": 3}):
            with self.assertRaises(RequestError):
                update(
                    self.state.model_copy(deep=True),
                    ModelCommand(
                        request_id=uuid4(),
                        revision=1,
                        action="model",
                        target="default",
                        model=self.state.models["default"].model_copy(update=changes),
                    ),
                )

    def test_only_trusted_address_and_exact_probe_parameters(self) -> None:
        p = self.state.providers["default"]
        for url in (
            "https://127.0.0.1",
            "https://api.deepseek.com.evil.example",
            "https://api.deepseek.com?x",
        ):
            with self.assertRaises(RequestError):
                validate_connection(p.model_copy(update={"url": url}), None)
        token = uuid4()
        cmd = ModelCommand(
            request_id=uuid4(), revision=1, action="model", model=self.state.models["second"]
        )
        old = fingerprint(cmd, token)
        self.assertNotEqual(old, fingerprint(cmd, uuid4()))
        self.assertNotEqual(old, fingerprint(cmd.model_copy(update={"revision": 2}), token))
        self.state.models["second"].timeout = 42
        self.assertNotEqual(old, fingerprint(cmd, token))

    def test_secret_not_present_in_catalog_or_routes(self) -> None:
        value = str(uuid4())
        with TemporaryDirectory() as root, patch.dict(os.environ, {"M1_FILES_ROOT": root}):
            write_credential(self.state, "default", value)
            self.assertEqual(model_credential(self.state.refs["default"]), value)
            self.assertNotIn(value, self.state.model_dump_json())
            self.assertNotIn(
                "vault:", Catalog.model_validate(self.state.model_dump()).model_dump_json()
            )
            self.assertNotIn(value, str(model_routes(self.state)))
