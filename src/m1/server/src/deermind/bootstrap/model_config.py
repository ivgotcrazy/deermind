"""按部署选择供应商。各业务在受理时固定连接、模型和独立预算。"""

import os
from pathlib import Path
from uuid import UUID

from deermind.abstractions.ai.contracts import ModelProfile
from deermind.abstractions.events import Ref
from deermind.infrastructure.ai.models import OPENAI_ENDPOINT

_OPENAI_KEY = "M1_OPENAI_API_KEY"
_DEEPSEEK_KEY = "M1_DEEPSEEK_API_KEY"
FLASH_MODELS = frozenset({"deepseek-flash", "deepseek-v4-flash"})


def model_profile(purpose: str, *, provider: str | None = None) -> ModelProfile:
    """在受理时固定实际选用的模型；新部署只影响后续受理的工作。"""
    if provider is None:
        provider = os.environ.get("M1_MODEL_PROVIDER", "deepseek")
    if provider == "deepseek":
        model = os.environ.get("M1_DEEPSEEK_MODEL", "deepseek-flash").strip()
        if model not in FLASH_MODELS:
            raise ValueError("本轮 DeepSeek 模型仅允许 Flash，请检查 M1_DEEPSEEK_MODEL。")
        return ModelProfile(
            connection_ref=Ref(owner="ai", type="connection", id="deepseek", version=1),
            profile_ref=Ref(owner="ai", type="profile", id=purpose, version=5),
            adapter="openai_chat",
            base_url="https://api.deepseek.com",
            credential_ref=_DEEPSEEK_KEY,
            model=model,
            thinking="disabled",
            temperature=0,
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
    if reference.startswith("vault:"):
        try:
            return key_file(UUID(reference[6:])).read_text(encoding="utf-8")
        except (ValueError, OSError):
            return ""
    return os.environ.get(reference, "") if reference in {_DEEPSEEK_KEY, _OPENAI_KEY} else ""


def key_file(identity: UUID) -> Path:
    """固定私有目录，不接受来自浏览器的路径或文件名。"""
    return Path(os.environ["M1_FILES_ROOT"]) / ".model-credentials" / identity.hex
