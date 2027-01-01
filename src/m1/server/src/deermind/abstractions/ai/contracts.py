"""调用方提供用途、材料和权限；AI底座只执行登记的能力和有限预算。"""

from typing import Annotated, Literal
from urllib.parse import urlsplit
from uuid import UUID

from pydantic import Field, model_validator

from deermind.abstractions.events import FactModel, NonEmpty, Ref
from deermind.abstractions.executions import RunInput

Positive = Annotated[int, Field(gt=0)]
NonNegative = Annotated[int, Field(ge=0)]
HIGH_OUTPUT_TOKENS = 65_536
FLASH_REQUEST_SECONDS = 160

# 旧快照仍按受理版本读取。任何新受理都不得通过默认模型启用这些用途。
RETIRED_PURPOSES = frozenset(
    {
        "material_extraction",
        "domain_intake_analysis",
        "book_item_match",
        "book_item_match_check",
        "book_assessment",
        "book_teaching",
        "book_unit_evidence",
        "book_unit_outline",
        "book_unit_draft",
        "book_unit_review",
        "book_unit_amend",
        "book_kc_catalog",
        "book_kc_judge",
        "book_task_judge",
        "book_unit_coverage",
    }
)


class Budget(FactModel):
    """所有数值显式给出；真实外发、工具失败和修正均消耗原工作的额度。"""

    max_model_requests: Positive
    max_tool_attempts: NonNegative
    max_repairs: Annotated[int, Field(ge=0, le=1)]
    max_input_tokens: Positive
    max_output_tokens: Annotated[int, Field(gt=0, le=HIGH_OUTPUT_TOKENS)]
    max_total_tokens: Positive
    max_input_bytes: Positive
    max_result_bytes: Positive
    finalize_reserve_seconds: Positive

    @model_validator(mode="after")
    def total_covers_one_request(self) -> "Budget":
        """确保额度容得下一次完整请求，并为首次请求保留名额。"""
        if self.max_total_tokens < self.max_input_tokens + self.max_output_tokens:
            raise ValueError("Total budget must cover one maximum request")
        if self.max_repairs >= self.max_model_requests:
            raise ValueError("Repair requires a remaining model request")
        return self


class ModelProfile(FactModel):
    """固定连接和模型设置，不保存密钥或任意可透传的供应商参数。"""

    connection_ref: Ref
    profile_ref: Ref
    adapter: Literal["openai_chat", "openai_responses"]
    base_url: NonEmpty
    credential_ref: NonEmpty
    model: NonEmpty
    thinking: Literal["disabled", "provider_default", "high"]
    temperature: Literal[0] | None
    timeout_seconds: Annotated[int, Field(ge=1, le=600)] | None = Field(
        default=None, exclude_if=lambda v: v is None
    )

    @model_validator(mode="after")
    def controlled_address(self) -> "ModelProfile":
        """拒绝会把认证信息写入配置快照的地址，仅接受 HTTPS 端点。"""
        address = urlsplit(self.base_url)
        if (
            address.scheme != "https"
            or not address.hostname
            or address.username is not None
            or address.password is not None
            or address.query
            or address.fragment
        ):
            raise ValueError("Model endpoint requires HTTPS and no embedded credentials")
        return self


class PurposeBinding(FactModel):
    """受理时固定所需用途；运行中只能缩小工具集合，不能替换提示合同。"""

    contract_ref: Ref
    prompt_ref: Ref
    schema_ref: Ref
    tool_refs: list[Ref]
    profile: ModelProfile
    routing_step: str | None = Field(default=None, exclude_if=lambda v: v is None)
    routing_source: str | None = Field(default=None, exclude_if=lambda v: v is None)
    max_output_tokens: Annotated[int, Field(gt=0, le=HIGH_OUTPUT_TOKENS)] | None = None


class ExecutionConfig(FactModel):
    """工作配置快照；恢复沿用同一份配置，凭据每次从当前秘密存储取得。"""

    revision: NonEmpty
    model_revision: int | None = Field(default=None, exclude_if=lambda v: v is None)
    purpose_bindings: dict[str, PurposeBinding]
    budget: Budget

    def binding(self, purpose: str, step: str) -> PurposeBinding | None:
        """同一用途允许指定业务步骤覆盖默认模型，不改变原有用途和工具权限。"""
        if purpose == "interpret_submission":
            return None
        if purpose == "student_conversation" and step not in {
            "reply",
            "post_detection_help",
            "activity_summary",
        }:
            return None
        return self.purpose_bindings.get(f"{purpose}@{step}") or self.purpose_bindings.get(purpose)

    @model_validator(mode="after")
    def nonempty_bindings(self) -> "ExecutionConfig":
        """要求受理快照至少登记一种具名模型用途。"""
        if not self.purpose_bindings or any(not key.strip() for key in self.purpose_bindings):
            raise ValueError("An AI work requires registered purposes")
        return self


class CallParameters(FactModel):
    """Operation 选定材料及工具权限，适用于两种调用输入。"""

    run: RunInput
    step_key: NonEmpty
    call_key: NonEmpty
    purpose: NonEmpty
    prompt: NonEmpty
    material_refs: list[Ref]
    tool_grants: list[Ref]
    media: str | None = Field(default=None, exclude_if=lambda v: v is None)


class CallInput(CallParameters):
    """已组装的调用输入，保存实际送模指令。"""

    instructions: NonEmpty


class PromptCallInput(CallParameters):
    """Operation 按顺序指定指令文件，由受理时固定的版本提供正文。"""

    prompt_parts: Annotated[list[NonEmpty], Field(min_length=1)]

    def assemble(self, instructions: str) -> CallInput:
        """片段展开后保留调用者的原始引用、顺序与授权。"""
        return CallInput(
            run=self.run,
            step_key=self.step_key,
            call_key=self.call_key,
            purpose=self.purpose,
            prompt=self.prompt,
            material_refs=self.material_refs,
            tool_grants=self.tool_grants,
            media=self.media,
            instructions=instructions,
        )


class CallHandle(FactModel):
    """可进入执行历史的调用身份；只含非秘密配置，凭据在外发前取得。"""

    input: CallInput
    call_id: UUID
    attempt_id: UUID
    binding: PurposeBinding
    budget: Budget
    candidate_ref: UUID | None

    @property
    def output_limit(self) -> int:
        """用途只能收紧工作上限。请求、记账和回放共用同一值。"""
        maximum = self.budget.max_output_tokens
        limit = self.binding.max_output_tokens
        return maximum if limit is None else min(limit, maximum)
