"""受理时按已发布的分配快照选择实际模型。底座不解析具体业务名称。"""

from deermind.abstractions.ai.contracts import ExecutionConfig, ModelProfile
from deermind.abstractions.events import FactModel
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncConnection


class Route(FactModel):
    """业务登记的调用位置和已核验的执行参数。"""

    step: str
    source: str
    profile: ModelProfile
    output: int


def assign(config: ExecutionConfig, revision: int, routes: dict[str, Route]) -> ExecutionConfig:
    """仅覆盖已经获准的用途，保留原指令、工具与更严格的预算。"""
    bindings = dict(config.purpose_bindings)
    for key, route in routes.items():
        original = config.purpose_bindings.get(key.partition("@")[0])
        if original is None:
            continue
        bindings[key] = original.model_copy(
            update={
                "profile": route.profile,
                "routing_step": route.step,
                "routing_source": route.source,
                "max_output_tokens": min(original.max_output_tokens or route.output, route.output),
            }
        )
    return config.model_copy(
        update={
            "purpose_bindings": bindings,
            "model_revision": revision,
            "revision": f"{config.revision}/models-{revision}",
        }
    )


async def assigned_config(
    db: AsyncConnection, config: ExecutionConfig, revision: int | None = None
) -> ExecutionConfig:
    """先查现有快照再进入此处，跨进程不缓存可变分配。"""
    if revision is not None:
        row = (
            await db.execute(
                text("SELECT revision,routes FROM ai.model_changes WHERE revision=:revision"),
                {"revision": revision},
            )
        ).one()
    else:
        row = (await db.execute(text("SELECT revision, routes FROM ai.model_settings"))).first()
    if row is None:
        return config
    routes = {
        key: Route.model_validate(raw)
        for key, raw in row.routes.items()
        if key.partition("@")[0] in config.purpose_bindings
    }
    return assign(config, row.revision, routes)
