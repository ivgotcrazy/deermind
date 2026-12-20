"""按部署选择供应商。各业务在受理时固定连接、模型和独立预算。"""

import os

from deermind.abstractions.ai.contracts import ModelProfile
from deermind.abstractions.events import Ref
from deermind.infrastructure.ai.models import OPENAI_ENDPOINT

_OPENAI_KEY = "M1_OPENAI_API_KEY"
_DEEPSEEK_KEY = "M1_DEEPSEEK_API_KEY"


def model_profile(purpose: str) -> ModelProfile:
    """在受理时固定实际选用的模型；新部署只影响后续受理的工作。"""
    provider = os.environ.get("M1_MODEL_PROVIDER", "openai")
    if provider == "deepseek":
        high = purpose == "unit_teaching"
        return ModelProfile(
            connection_ref=Ref(owner="ai", type="connection", id="deepseek", version=1),
            profile_ref=Ref(owner="ai", type="profile", id=purpose, version=4),
            adapter="openai_chat",
            base_url="https://api.deepseek.com",
            credential_ref=_DEEPSEEK_KEY,
            model="deepseek-v4-pro"
            if high
            else os.environ.get("M1_DEEPSEEK_MODEL", "deepseek-flash").strip(),
            thinking="high" if high else "disabled",
            temperature=None if high else 0,
        )
    if provider != "openai":
        raise ValueError("M1_MODEL_PROVIDER 必须是 openai 或 deepseek。")
    return ModelProfile(
        connection_ref=Ref(owner="ai", type="connection", id="openai", version=1),
        profile_ref=Ref(owner="ai", type="profile", id=purpose, version=3),
        adapter="openai_responses",
        base_url=OPENAI_ENDPOINT,
        credential_ref=_OPENAI_KEY,
        model=os.environ.get("M1_OPENAI_MODEL", "gpt-6.2-sol").strip(),
        thinking="provider_default",
        temperature=None,
    )


def model_credential(reference: str) -> str:
    """凭据只能按受理时保存的供应商专用引用读取。"""
    return os.environ.get(reference, "") if reference in {_DEEPSEEK_KEY, _OPENAI_KEY} else ""
