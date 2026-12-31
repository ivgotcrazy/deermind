"""只向已适配且受信任的固定接口发出一次无业务数据的最小请求。"""

import asyncio
import base64
import os
from io import BytesIO
from typing import Any

import httpx2
from deermind.bootstrap.model_catalog import ManagedModel, Provider
from deermind.foundation.system.public.errors import RequestError
from deermind.infrastructure.ai.models import OPENAI_ENDPOINT, ZHIPU_ENDPOINT
from PIL import Image

ENDPOINTS = {
    "openai_chat": "https://api.deepseek.com",
    "openai_responses": OPENAI_ENDPOINT,
    "zhipu_chat": ZHIPU_ENDPOINT,
}


def validate_connection(provider: Provider, model: ManagedModel | None) -> None:
    """固定站点、协议和参数组合。拒绝任意内网地址及未适配的选项。"""
    if provider.url != ENDPOINTS[provider.adapter]:
        raise RequestError(400, "unsupported_endpoint", "请选择协议对应的受信任接口地址。")
    if model and provider.adapter == "openai_responses" and model.thinking != "provider_default":
        raise RequestError(400, "unsupported_thinking", "此连接只支持供应商默认推理设置。")


def sample(provider: Provider, model: ManagedModel) -> tuple[str, dict[str, Any]]:
    """用固定色块和工具回执同时验证图片输入与结构化返回。"""
    chat = provider.protocol == "openai_chat"
    prompt = (
        "Call report with the color of the supplied square in English."
        if model.image
        else "Call report with the word blue."
    )
    parts: list[dict[str, Any]] = [{"type": "text" if chat else "input_text", "text": prompt}]
    if model.image:
        buf = BytesIO()
        Image.new("RGB", (128, 128), "blue").save(buf, format="PNG")
        url = "data:image/png;base64," + base64.b64encode(buf.getvalue()).decode()
        parts.append(
            {"type": "image_url", "image_url": {"url": url}}
            if chat
            else {"type": "input_image", "image_url": url}
        )
    fn = {
        "name": "report",
        "parameters": {
            "type": "object",
            "properties": {"color": {"type": "string"}},
            "required": ["color"],
            "additionalProperties": False,
        },
    }
    messages = [{"role": "user", "content": parts}]
    if chat:
        body: dict[str, Any] = {
            "model": model.model,
            "messages": messages,
            # 高推理模式的推理过程和工具回执共用输出额度。
            "max_tokens": min(model.output, 2048 if model.thinking == "high" else 512),
            "tools": [{"type": "function", "function": fn}],
        }
        if model.thinking != "provider_default":
            body["thinking"] = {"type": "enabled" if model.thinking == "high" else "disabled"}
        if model.thinking == "high":
            body["reasoning_effort"] = "high"
        return "/chat/completions", body
    return "/responses", {
        "model": model.model,
        "input": messages,
        "store": False,
        "max_output_tokens": min(model.output, 512),
        "tools": [{"type": "function", **fn}],
    }


async def probe(provider: Provider, model: ManagedModel | None, key: str) -> None:
    """测试失败只返回分类结果，第三方正文、地址和授权头均不写日志。"""
    import json

    validate_connection(provider, model)
    if not key or not key.isascii() or any(c.isspace() for c in key) or not key.isprintable():
        raise RequestError(400, "credential_missing", "请提供有效的 API Key。")
    proxy = (
        os.environ.get("M1_OPENAI_PROXY_URL") if provider.adapter == "openai_responses" else None
    )
    try:
        async with (
            asyncio.timeout(min(model.timeout, 35) if model else 12),
            httpx2.AsyncClient(
                headers={"Authorization": "Bearer " + key},
                follow_redirects=False,
                trust_env=False,
                proxy=proxy,
                timeout=35,
            ) as client,
        ):
            if model:
                suffix, body = sample(provider, model)
                response = await client.post(provider.url + suffix, json=body)
            else:
                response = await client.get(provider.url + "/models")
            if not response.is_success:
                reason = {
                    401: "凭据无效",
                    403: "连接未授权",
                    402: "账户额度不足",
                    429: "请求受限或额度不足",
                    404: "接口或模型不存在",
                }.get(response.status_code, "接口或能力参数不受支持")
                raise RequestError(
                    400, "probe_failed", f"测试失败，{reason}（{response.status_code}）。"
                )
            payload = response.json()
            if not model:
                if not isinstance(payload.get("data"), list):
                    raise ValueError
                return
            if provider.protocol == "openai_chat":
                choice = payload["choices"][0]
                if choice.get("finish_reason") == "length":
                    raise RequestError(
                        400, "probe_truncated", "连接测试已达到输出上限，请检查推理设置和输出额度。"
                    )
                call = choice["message"]["tool_calls"][0]["function"]
            else:
                call = next((x for x in payload["output"] if x["type"] == "function_call"), None)
                if not call:
                    raise ValueError
            if call["name"] != "report" or json.loads(call["arguments"])["color"].lower() != "blue":
                raise ValueError
    except (TimeoutError, httpx2.TimeoutException):
        raise RequestError(503, "probe_timeout", "模型测试超时，请稍后再试。") from None
    except httpx2.HTTPError:
        raise RequestError(503, "probe_unavailable", "供应商连接失败，请检查网络。") from None
    except (ValueError, KeyError, IndexError, TypeError, AttributeError):
        raise RequestError(
            400, "probe_invalid", "测试未收到有效回执，请核对模型和输入能力。"
        ) from None
