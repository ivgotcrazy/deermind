"""按现有管理分配固定错题识别与核验的图像模型。旧目录也按继承顺序解析新增用途。"""

from base64 import b64decode

from deermind.abstractions.ai.contracts import (
    Budget,
    ExecutionConfig,
    PromptCallInput,
    PurposeBinding,
)
from deermind.abstractions.executions import RunInput
from deermind.bootstrap.model_catalog import Catalog, model_routes
from deermind.foundation.system.public.errors import RequestError
from deermind.infrastructure.ai.agent import Purpose
from pydantic_ai.messages import BinaryContent, UserContent
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncConnection


async def notebook_config(db: AsyncConnection, purposes: tuple[Purpose, ...]) -> ExecutionConfig:
    """与受理快照在同一事务读取，不能按旧配置检查图片、再按新配置调用。"""
    raw = await db.scalar(text("SELECT settings FROM ai.model_settings FOR SHARE"))
    if raw is None:
        raise RequestError(503, "model_unavailable", "暂时无法读取图片，请稍后再试。")
    try:
        routes = model_routes(Catalog.model_validate(raw))
    except (ValueError, RequestError) as exc:
        raise RequestError(503, "model_unavailable", "图片模型暂不可用，请稍后再试。") from exc
    bindings: dict[str, PurposeBinding] = {}
    for purpose in purposes:
        route = routes[purpose.name]
        bindings[purpose.name] = PurposeBinding(
            contract_ref=purpose.contract_ref,
            prompt_ref=purpose.prompt_ref,
            schema_ref=purpose.schema_ref,
            tool_refs=[],
            profile=route.profile,
            routing_step=route.step,
            routing_source=route.source,
            max_output_tokens=min(8192, route.output),
        )
    return ExecutionConfig(
        revision="notebook-2",
        purpose_bindings=bindings,
        budget=Budget(
            max_model_requests=len(purposes),
            max_tool_attempts=0,
            max_repairs=0,
            max_input_tokens=64_000,
            max_output_tokens=8192,
            max_total_tokens=(64_000 + 8192) * len(purposes),
            max_input_bytes=8 * 1024**2,
            max_result_bytes=1024**2,
            finalize_reserve_seconds=15,
        ),
    )


def notebook_input(
    run: RunInput, purpose: Purpose, material: list[str], parts: list[str]
) -> tuple[PromptCallInput, list[UserContent]]:
    """识别用一幅当前图，求解和核验在同一题面上复用净图次序。"""
    prompt, *images = material
    recognize = purpose.name == "notebook_recognize"
    if recognize and len(images) != 1:
        raise ValueError("一次识别必须提供一张原图")
    request = PromptCallInput(
        run=run,
        step_key="recognize" if recognize else purpose.name,
        call_key="photo" if recognize else "original",
        purpose=purpose.name,
        prompt_parts=parts,
        prompt=prompt,
        material_refs=[run.input_ref],
        tool_grants=[],
    )
    return request, [
        prompt,
        *(BinaryContent(data=b64decode(x, validate=True), media_type="image/jpeg") for x in images),
    ]
