"""AI底座输入及事实合同检查；不访问模型、不消耗真实调用额度。"""

import hashlib
import unittest
from datetime import UTC, datetime
from io import BytesIO
from unittest.mock import AsyncMock, patch
from uuid import uuid4

import httpx2
from deermind.abstractions.ai.calls import AIRejected
from deermind.abstractions.ai.contracts import Budget, ExecutionConfig, ModelProfile, PurposeBinding
from deermind.abstractions.ai.requests import ModelRequestFact
from deermind.abstractions.encoding import canonical_json
from deermind.abstractions.events import EventDraft, FactRecord, InlineContent, Ref
from deermind.bootstrap.domain_operation import analysis_config
from deermind.bootstrap.evaluation_operation import evaluation_config
from deermind.bootstrap.material_operation import material_config
from deermind.bootstrap.model_config import model_credential
from deermind.bootstrap.student_operation import student_config
from deermind.bootstrap.supply_operation import supply_config
from deermind.foundation.ai.facts import AIEvent, validate
from deermind.foundation.ai.records import ConfigurationFact
from deermind.infrastructure.ai.models import (
    OPENAI_ENDPOINT,
    OpenAIProxyTransport,
    bounded_tokens,
    checked_response,
)
from deermind.spaces.evaluation.interpretation import Interpretation
from PIL import Image
from pydantic import ValidationError
from pydantic_ai.messages import (
    BinaryContent,
    ModelRequest,
    ModelResponse,
    ToolCallPart,
    UserPromptPart,
)
from pydantic_ai.models import ModelRequestParameters
from pydantic_ai.tools import ToolDefinition


class OpenAIProxyTests(unittest.IsolatedAsyncioTestCase):
    async def test_pre_send_connect_failures_recover_without_resending_a_read_error(self) -> None:
        request = httpx2.Request("POST", "https://api.openai.com/v1/responses")
        response = httpx2.Response(200)
        async with OpenAIProxyTransport() as transport:
            with (
                patch.object(
                    httpx2.AsyncHTTPTransport, "handle_async_request", new_callable=AsyncMock
                ) as send,
                patch("asyncio.sleep", new_callable=AsyncMock),
            ):
                send.side_effect = [
                    httpx2.ConnectError("TLS"),
                    httpx2.ConnectTimeout("TCP"),
                    response,
                ]
                self.assertIs(await transport.handle_async_request(request), response)
                self.assertEqual(send.await_count, 3)
                send.reset_mock()
                send.side_effect = httpx2.ReadError("response interrupted")
                with self.assertRaises(httpx2.ReadError):
                    await transport.handle_async_request(request)
                self.assertEqual(send.await_count, 1)
                send.reset_mock()
                send.side_effect = httpx2.ConnectError("offline")
                with self.assertRaises(httpx2.ConnectError):
                    await transport.handle_async_request(request)
                self.assertEqual(send.await_count, 4)


class AIContractTests(unittest.TestCase):
    def test_openai_model_selection_reaches_every_business_binding(self) -> None:
        """所有业务采用同一次部署选择，密钥只能由 OpenAI 的引用读取。"""
        with patch.dict(
            "os.environ",
            {
                "M1_OPENAI_MODEL": "gpt-5.4-mini",
                "M1_MODEL_PROVIDER": "openai",
                "M1_OPENAI_API_KEY": "test",
                "M1_MATERIAL_MODEL_ENABLED": "true",
                "M1_STUDENT_MODEL_ENABLED": "true",
            },
        ):
            for config in (
                material_config(),
                student_config(),
                supply_config(),
                analysis_config(),
                evaluation_config(1)[0],
            ):
                assert config
                for binding in config.purpose_bindings.values():
                    self.assertEqual(binding.profile.model, "gpt-5.4-mini")
                    self.assertEqual(binding.profile.adapter, "openai_responses")
                    self.assertEqual(binding.profile.base_url, OPENAI_ENDPOINT)
                    self.assertEqual(model_credential(binding.profile.credential_ref), "test")
            self.assertEqual(model_credential("M1_MATERIAL_MODEL_KEY"), "")

    def test_deepseek_switch_routes_every_binding_to_its_own_key(self) -> None:
        with patch.dict(
            "os.environ",
            {
                "M1_MODEL_PROVIDER": "deepseek",
                "M1_MATERIAL_MODEL_ENABLED": "true",
                "M1_STUDENT_MODEL_ENABLED": "true",
                "M1_DEEPSEEK_API_KEY": "deepseek-test",
                "M1_OPENAI_API_KEY": "openai-test",
            },
            clear=True,
        ):
            for config in (
                material_config(),
                student_config(),
                supply_config(),
                analysis_config(),
                evaluation_config(1)[0],
            ):
                assert config
                for binding in config.purpose_bindings.values():
                    profile = binding.profile
                    self.assertEqual(profile.connection_ref.id, "deepseek")
                    self.assertEqual(profile.model, "deepseek-flash")
                    self.assertEqual(profile.thinking, "disabled")
                    self.assertEqual(profile.temperature, 0)
                    self.assertEqual(profile.adapter, "openai_chat")
                    self.assertEqual(profile.base_url, "https://api.deepseek.com")
                    self.assertEqual(model_credential(profile.credential_ref), "deepseek-test")

    def test_deepseek_does_not_silently_accept_an_expensive_override(self) -> None:
        with patch.dict(
            "os.environ",
            M1_MODEL_PROVIDER="deepseek",
            M1_MATERIAL_MODEL_ENABLED="true",
            M1_DEEPSEEK_MODEL="deepseek-v4-pro",
        ):
            with self.assertRaisesRegex(ValueError, "Flash"):
                material_config()

    @patch.dict("os.environ", M1_MODEL_PROVIDER="openai")
    def test_openai_material_page_counts_as_an_image(self) -> None:
        """带图片的学生材料须能进入预约，同时按图像尺寸估算。"""
        self.assertNotIn("interpret_submission", evaluation_config(1)[0].purpose_bindings)
        profile = evaluation_config(1)[0].purpose_bindings["interpret_teaching"].profile

        def count(size: int) -> int:
            with BytesIO() as stream, Image.new("RGB", (size, size)) as page:
                page.save(stream, "PNG")
                content = BinaryContent(data=stream.getvalue(), media_type="image/png")
            return bounded_tokens(
                {}, [ModelRequest(parts=[UserPromptPart(content=[content])])], profile
            )

        self.assertGreater(count(1024), count(32))

    def test_extra_closers_preserve_the_evaluation_object_and_strict_validation(self) -> None:
        parameters = ModelRequestParameters(output_tools=[ToolDefinition(name="submit_candidate")])
        body = (
            '{"candidates":[],"unattributed":[],"declared_external_help":null,"covered_scopes":[]}'
        )
        for suffix in ("}", "]}", "{}", "附文"):
            raw = ToolCallPart("submit_candidate", body + suffix, tool_call_id="one")
            response = checked_response(
                ModelResponse(parts=[raw]), parameters, allow_repeated_closers=True
            )
            part = response.parts[0]
            assert isinstance(part, ToolCallPart) and isinstance(part.args, str)
            self.assertEqual(raw.args, body + suffix)
            if suffix in ("}", "]}"):
                self.assertEqual(Interpretation.model_validate_json(part.args).candidates, [])
            else:
                with self.assertRaises(ValidationError):
                    Interpretation.model_validate_json(part.args)

    def test_cached_response_cannot_bypass_tool_check(self) -> None:
        """新响应、缓存响应共用检查：未知工具及重复位置均不得执行。"""
        parameters = ModelRequestParameters(function_tools=[ToolDefinition(name="lookup")])
        for response in (
            ModelResponse(parts=[ToolCallPart("delete_everything", {}, tool_call_id="one")]),
            ModelResponse(
                parts=[
                    ToolCallPart("lookup", {}, tool_call_id="same"),
                    ToolCallPart("lookup", {}, tool_call_id="same"),
                ]
            ),
        ):
            with self.assertRaises(AIRejected):
                checked_response(response, parameters)

    """保证配置不带密钥、预算有限、事件范围及未知用量有明确边界。"""

    def test_configuration_rejects_secrets_and_invalid_budget(self) -> None:
        """配置只存凭据引用；隐式无限额度、额外字段和URL凭据都拒绝。"""
        profile = ModelProfile(
            connection_ref=Ref(owner="ai", type="connection", id="fixture", revision=1),
            profile_ref=Ref(owner="ai", type="profile", id="fixture", revision=1),
            adapter="openai_chat",
            base_url="https://example.invalid/v1",
            credential_ref="fixture-key",
            model="fixture-model",
            thinking="disabled",
            temperature=0,
        )
        for extra in ({"api_key": "test-secret"}, {"base_url": "https://secret@example.invalid"}):
            with self.subTest(fields=list(extra)), self.assertRaises(ValidationError):
                ModelProfile.model_validate({**profile.model_dump(), **extra})
        budget = Budget(
            max_model_requests=2,
            max_tool_attempts=0,
            max_repairs=1,
            max_input_tokens=128,
            max_output_tokens=64,
            max_total_tokens=384,
            max_input_bytes=1024,
            max_result_bytes=1024,
            finalize_reserve_seconds=10,
        )
        for change in (
            {"max_model_requests": 0},
            {"max_total_tokens": 100},
            {"max_repairs": 2},
            {"max_output_tokens": 65_537, "max_total_tokens": 100_000},
        ):
            with self.subTest(change=change), self.assertRaises(ValidationError):
                Budget.model_validate({**budget.model_dump(), **change})

    def test_configuration_fact_matrix_hash_and_scope(self) -> None:
        """完整配置才能记入当前工作事实；错hash、错范围和重复正文不能入库。"""
        execution_id = uuid4()
        reference = Ref(owner="ai", type="fixture", id="contract", revision=1)
        config = ExecutionConfig(
            revision="fixture-v1",
            purpose_bindings={
                "test": PurposeBinding(
                    contract_ref=reference,
                    prompt_ref=reference,
                    schema_ref=reference,
                    tool_refs=[],
                    profile=ModelProfile(
                        connection_ref=reference,
                        profile_ref=reference,
                        adapter="openai_chat",
                        base_url="https://example.invalid/v1",
                        credential_ref="fixture-key",
                        model="fixture-model",
                        thinking="disabled",
                        temperature=0,
                    ),
                )
            },
            budget=Budget(
                max_model_requests=2,
                max_tool_attempts=0,
                max_repairs=1,
                max_input_tokens=128,
                max_output_tokens=64,
                max_total_tokens=384,
                max_input_bytes=1024,
                max_result_bytes=1024,
                finalize_reserve_seconds=10,
            ),
        )
        fact = ConfigurationFact(
            execution_id=execution_id,
            config_revision=config.revision,
            config_hash=hashlib.sha256(
                canonical_json(config.model_dump(mode="json")).encode()
            ).hexdigest(),
            config=config.model_dump(mode="json"),
            created_at=datetime.now(UTC),
        )
        subject = Ref(owner="ai", type="configuration", id=str(execution_id))
        record = FactRecord(
            record_id="config",
            record_type="ai.execution_configs",
            schema_version=1,
            content=InlineContent(storage="inline", value=fact.model_dump(mode="json")),
        )
        payload = AIEvent(
            records=[record], subject_ref=subject, outcome="recorded", reason_code=None
        )
        draft = EventDraft(
            uuid4(),
            "AIConfigurationPinned",
            1,
            "execution",
            execution_id,
            subject,
            payload.model_dump(mode="json"),
            "fixture-request",
        )
        validate(draft, payload)
        for changed in (
            fact.model_copy(update={"config_hash": "0" * 64}),
            fact.model_copy(update={"execution_id": uuid4()}),
        ):
            invalid = record.model_copy(
                update={
                    "content": InlineContent(
                        storage="inline", value=changed.model_dump(mode="json")
                    )
                }
            )
            with self.assertRaises(ValueError):
                validate(draft, payload.model_copy(update={"records": [invalid]}))
        with self.assertRaises(ValueError):
            validate(draft, payload.model_copy(update={"records": [record, record]}))

    def test_unknown_usage_is_not_zero(self) -> None:
        """未知响应保留预约；只有完整usage才能结算实际token。"""
        request = ModelRequestFact(
            call_id=uuid4(),
            attempt_id=uuid4(),
            request_ordinal=1,
            transport_attempt=1,
            model="fixture-model",
            request_ref=Ref(owner="ai", type="request", id="fixture"),
            reserved_input_tokens=128,
            reserved_output_tokens=64,
            actual_input_tokens=None,
            actual_output_tokens=None,
            usage_state="unknown",
            provider_request_id=None,
            outcome="unknown",
            started_at=datetime.now(UTC),
            finished_at=datetime.now(UTC),
            response_ref=None,
        )
        for change in (
            {"actual_input_tokens": 0, "actual_output_tokens": 0},
            {"usage_state": "known"},
            {"finished_at": None},
        ):
            with self.subTest(change=change), self.assertRaises(ValidationError):
                ModelRequestFact.model_validate({**request.model_dump(), **change})
