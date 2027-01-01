"""模型目录读写与受理配置发布。外部测试和保存分离，事务内核验短时测试凭证。"""

import json
import os
from datetime import datetime
from uuid import UUID, uuid4

from deermind.abstractions.ai.contracts import RETIRED_PURPOSES
from deermind.abstractions.hashing import digest
from deermind.bootstrap.model_catalog import (
    SCENES,
    STEPS,
    Catalog,
    ModelCommand,
    Setting,
    initial_catalog,
    model_routes,
    step_limit,
)
from deermind.bootstrap.model_config import key_file, model_credential
from deermind.bootstrap.model_probe import ENDPOINTS, probe, validate_connection
from deermind.foundation.system.public.errors import RequestError
from pydantic import BaseModel, field_validator
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncConnection, AsyncEngine

_REMOVED_SCOPES = {
    "student.verify",
    "student.follow",
    "materials",
    "materials.extract",
    "materials.intake",
    "materials.match",
    "materials.check",
    "materials.assessment",
    "materials.unit",
}


class StepView(BaseModel):
    scene: str
    key: str
    label: str
    image: bool
    limit: int | None


class Change(BaseModel):
    revision: int
    summary: str
    actor: UUID
    created_at: datetime
    details: str
    previous: dict[str, str] | None

    @field_validator("previous")
    @classmethod
    def restorable(cls, previous: dict[str, str] | None) -> dict[str, str] | None:
        """恢复入口只提供仍有效的分配，审计原文及原路由不改。"""
        if previous is None:
            return None
        return {k: v for k, v in previous.items() if k not in _REMOVED_SCOPES}


class ModelView(Catalog):
    revision: int
    scenes: dict[str, str]
    steps: list[StepView]
    changes: list[Change]
    endpoints: dict[str, str]


class Stored(Catalog):
    """凭据引用只供服务内部读取，不能作为接口返回类型。"""

    refs: dict[str, str]


def compile_routes(state: Catalog) -> str:
    return json.dumps({k: v.model_dump(mode="json") for k, v in model_routes(state).items()})


async def initialize_models(engine: AsyncEngine) -> None:
    """只初始化一次，重启和多副本启动不会覆盖管理员设置。"""
    async with engine.begin() as db:
        current_settings = (
            await db.execute(
                text("SELECT revision,settings,routes FROM ai.model_settings FOR UPDATE")
            )
        ).first()
        if current_settings:
            state = Stored.model_validate(current_settings.settings)
            for key in _REMOVED_SCOPES:
                identity = state.assignments.pop(key, None)
                if identity is not None:
                    model = state.models.get(identity)
                    provider = state.providers.get(model.provider) if model else None
                    if not model or not model.enabled or not provider or not provider.enabled:
                        raise RequestError(409, "route_conflict", "旧步骤分配的模型或连接已失效。")
            routes = compile_routes(state)
            retained = dict(current_settings.routes)
            for key in (
                *RETIRED_PURPOSES,
                "student_conversation@verify_teaching",
                "student_conversation@answer_mastery",
            ):
                retained.pop(key, None)
            if json.loads(routes) != retained:
                raise RequestError(409, "route_conflict", "保留的模型步骤与当前配置不一致。")
            if (
                retained != current_settings.routes
                or state.assignments != current_settings.settings["assignments"]
            ):
                saved = await db.execute(
                    text("""WITH upgraded AS (
                        UPDATE ai.model_settings SET routes=CAST(:routes AS jsonb),
                        settings=CAST(:settings AS jsonb), revision=revision+1
                        WHERE revision=:revision RETURNING revision,routes
                    ) INSERT INTO ai.model_changes(revision,request_id,actor,summary,details,routes)
                    SELECT revision,:id,:actor,'更新模型步骤','清理已退出的模型步骤及分配',routes
                    FROM upgraded RETURNING revision"""),
                    {
                        "routes": routes,
                        "settings": state.model_dump_json(),
                        "revision": current_settings.revision,
                        "id": uuid4(),
                        "actor": UUID(int=0),
                    },
                )
                if saved.scalar_one_or_none() is None:
                    raise RequestError(409, "route_conflict", "模型分配已变化，未切换步骤。")
            return
        initial, ref = initial_catalog()
        state = Stored(**initial.model_dump(), refs={"default": ref})
        await db.execute(
            text("""INSERT INTO ai.model_settings(revision,settings,routes)
            VALUES(1,CAST(:settings AS jsonb),CAST(:routes AS jsonb)) ON CONFLICT DO NOTHING"""),
            {"settings": state.model_dump_json(), "routes": compile_routes(state)},
        )
        await db.execute(
            text("""INSERT INTO ai.model_changes
            (revision,request_id,actor,summary,details,routes)
            SELECT revision, :id, :actor, '初始化', '',routes FROM ai.model_settings
            WHERE revision=1 ON CONFLICT DO NOTHING"""),
            {"id": uuid4(), "actor": UUID(int=0)},
        )


async def read_models(engine: AsyncEngine) -> ModelView:
    """返回当前分配及本次快照以前的操作，不传递任何密钥和密钥存储位置。"""
    async with engine.connect() as db:
        row = (await db.execute(text("SELECT revision,settings FROM ai.model_settings"))).one()
        changes = (
            await db.execute(
                text("""SELECT revision,summary,actor,created_at,details,previous
            FROM ai.model_changes WHERE revision>1 AND revision<=:revision
            ORDER BY revision DESC"""),
                {"revision": row.revision},
            )
        ).mappings()
        catalog = Catalog.model_validate(row.settings)
        return ModelView(
            **catalog.model_dump(),
            revision=row.revision,
            scenes=SCENES,
            endpoints=ENDPOINTS,
            steps=[
                StepView(
                    scene=s.scene,
                    key=s.scene + "." + s.key,
                    label=s.label,
                    image=s.image,
                    limit=step_limit(s),
                )
                for s in STEPS
            ],
            changes=[Change.model_validate(x) for x in changes],
        )


def invalid(message: str) -> RequestError:
    return RequestError(400, "invalid_model_setting", message)


def check_name(items: dict[str, Setting], name: str, identity: str) -> None:
    if any(k != identity and x.name.casefold() == name.casefold() for k, x in items.items()):
        raise invalid("名称已被使用，请更换名称。")


def update(state: Stored, cmd: ModelCommand) -> tuple[str, str]:
    """仅允许改变一项资源，或者原子替换全部分配。返回可公开的审计摘要与详情。"""
    identity = cmd.target or str(cmd.request_id)
    if cmd.action != "provider" and cmd.credential is not None:
        raise invalid("凭据只能在供应商连接中设置。")
    if cmd.action == "assign":
        if cmd.assignments is None or cmd.assignments == state.assignments:
            raise invalid("没有待生效的更改。")
        previous = state.assignments
        before = model_routes(state)
        state.assignments = cmd.assignments
        after = model_routes(state)
        state.locked = sorted(set(state.locked) | set(state.assignments.values()))
        labels = {s.scene + "." + s.key: SCENES[s.scene] + " · " + s.label for s in STEPS}
        labels.update({key: name + " · 场景默认" for key, name in SCENES.items()})
        labels["global"] = "全局默认"

        def setting(key: str | None) -> str:
            return state.models[key].name if key else "沿用上级"

        diff = [
            f"{labels[key]}：{setting(previous.get(key))} → {setting(state.assignments.get(key))}"
            for key in labels
            if previous.get(key) != state.assignments.get(key)
        ]
        for k, route in after.items():
            old = before[k]
            if old.profile != route.profile:
                diff.append(
                    f"生效模型 · {labels[route.step]}："
                    f"{state.models[old.profile.profile_ref.id].name}"
                    f" → {state.models[route.profile.profile_ref.id].name}"
                )
        return "模型分配已生效", "\n".join([cmd.note, *dict.fromkeys(diff)]).strip()
    if cmd.action == "provider" and cmd.provider:
        p = cmd.provider
        existing = state.providers.get(identity)
        if bool(existing) != bool(cmd.target):
            raise invalid("供应商不存在或编号重复。")
        check_name(dict(state.providers), p.name, identity)
        validate_connection(p, None)
        if existing and (existing.adapter != p.adapter or existing.url != p.url):
            raise invalid("修改地址或协议请新建连接。")
        if not existing and not cmd.credential:
            raise invalid("请填写 API Key。")
        if not p.enabled and (
            cmd.credential
            or not existing
            or any(m.enabled and m.provider == identity for m in state.models.values())
        ):
            raise invalid("请先停用关联模型，停用时不能更换密钥。")
        p.generation = existing.generation + int(bool(cmd.credential)) if existing else 1
        state.providers[identity] = p
        action = "添加供应商" if not existing else ("更换凭据" if cmd.credential else "更新供应商")
        return action, p.name + (" · 已启用" if p.enabled else " · 已停用")
    if cmd.action == "model" and cmd.model:
        m = cmd.model
        old_model = state.models.get(identity)
        if bool(old_model) != bool(cmd.target) or (not old_model and not m.enabled):
            raise invalid("请核对模型状态。")
        check_name(dict(state.models), m.name, identity)
        if (
            identity in state.locked
            and old_model
            and old_model.model_copy(update={"enabled": m.enabled}) != m
        ):
            raise invalid("模型有分配或历史引用，请复制后调整。")
        connection = state.providers.get(m.provider)
        if not connection or (m.enabled and not connection.enabled):
            raise invalid("请先启用供应商。")
        validate_connection(connection, m)
        state.models[identity] = m
        model_routes(state)
        return ("更新模型" if old_model else "添加模型"), m.name + (
            " · 已启用" if m.enabled else " · 已停用"
        )
    raise invalid("操作与配置内容不符。")


def fingerprint(cmd: ModelCommand, token: UUID) -> str:
    """一次性凭证只适用于同一管理员、修订和经过测试的完整参数。"""
    data = cmd.model_dump(mode="json", exclude={"ticket", "request_id", "credential"})
    return digest(
        {
            "nonce": str(token),
            "input": data,
            "value": cmd.credential.get_secret_value() if cmd.credential else "",
        }
    )


async def current(db: AsyncConnection, cmd: ModelCommand, *, lock: bool = False) -> Stored:
    statement = "SELECT revision,settings FROM ai.model_settings"
    row = (await db.execute(text(statement + (" FOR UPDATE" if lock else "")))).one()
    if row.revision != cmd.revision:
        raise RequestError(409, "stale_models", "配置已被修改，请刷新后核对。")
    return Stored.model_validate(row.settings)


async def test_connection(engine: AsyncEngine, actor: UUID, cmd: ModelCommand) -> UUID:
    """先读配置释放事务，避免网络等待占用数据库连接。"""
    async with engine.connect() as db:
        state = await current(db, cmd)
    if cmd.action == "assign":
        raise invalid("模型分配无需连接测试。")
    update(state, cmd)
    identity = cmd.target or str(cmd.request_id)
    m = cmd.model if cmd.action == "model" else None
    pid = m.provider if m else identity
    key = (
        cmd.credential.get_secret_value()
        if cmd.credential
        else model_credential(state.refs.get(pid, ""))
    )
    await probe(state.providers[pid], m, key)
    token = uuid4()
    async with engine.begin() as db:
        await db.execute(text("DELETE FROM ai.model_probes WHERE expires<=now()"))
        await db.execute(
            text("""INSERT INTO ai.model_probes VALUES
            (:token,:actor,:digest,clock_timestamp()+interval '5 minutes')"""),
            {"token": token, "actor": actor, "digest": fingerprint(cmd, token)},
        )
    return token


def write_credential(state: Stored, identity: str, key: str) -> str | None:
    """凭据文件独立于附件目录，随机命名、独占写入，数据库提交后才可见。"""
    previous = state.refs.get(identity)
    uid = uuid4()
    path = key_file(uid)
    path.parent.mkdir(mode=0o700, exist_ok=True)
    try:
        with os.fdopen(
            os.open(path, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600), "w", encoding="utf-8"
        ) as stream:
            stream.write(key)
            stream.flush()
            os.fsync(stream.fileno())
    except OSError:
        path.unlink(missing_ok=True)
        raise
    state.refs[identity] = "vault:" + str(uid)
    return previous


async def save_models(engine: AsyncEngine, actor: UUID, cmd: ModelCommand) -> None:
    """乐观修订号加行锁，重复请求不再消费测试凭证，分配、运行配置和审计同事务落库。"""
    previous_ref = None
    async with engine.begin() as db:
        await db.execute(text("SELECT revision FROM ai.model_settings FOR UPDATE"))
        already = await db.scalar(
            text("SELECT actor FROM ai.model_changes WHERE request_id=:request"),
            {"request": cmd.request_id},
        )
        if already == actor:
            return
        if already:
            raise invalid("操作编号冲突。")
        state = await current(db, cmd)
        previous = state.assignments
        summary, details = update(state, cmd)
        item = cmd.model if cmd.action == "model" else cmd.provider
        if cmd.action != "assign" and item and item.enabled:
            if not cmd.ticket or not await db.scalar(
                text("""DELETE FROM ai.model_probes
                WHERE token=:token AND actor=:actor AND fingerprint=:digest
                AND expires>clock_timestamp() RETURNING true"""),
                {"token": cmd.ticket, "actor": actor, "digest": fingerprint(cmd, cmd.ticket)},
            ):
                raise invalid("请先测试当前配置，测试结果有效期为五分钟。")
        routes = compile_routes(state)
        if cmd.action == "provider" and cmd.credential:
            previous_ref = write_credential(
                state, cmd.target or str(cmd.request_id), cmd.credential.get_secret_value()
            )
        await db.execute(
            text("""UPDATE ai.model_settings SET revision=revision+1,
            settings=CAST(:settings AS jsonb),routes=CAST(:routes AS jsonb)"""),
            {"settings": state.model_dump_json(), "routes": routes},
        )
        await db.execute(
            text("""INSERT INTO ai.model_changes
            (revision,request_id,actor,summary,details,previous,routes)
            VALUES(:revision,:request,:actor,:summary,:details,
                   CAST(:previous AS jsonb),CAST(:routes AS jsonb))"""),
            {
                "revision": cmd.revision + 1,
                "request": cmd.request_id,
                "actor": actor,
                "summary": summary,
                "details": details,
                "previous": json.dumps(previous) if cmd.action == "assign" else None,
                "routes": routes,
            },
        )
    if previous_ref and previous_ref.startswith("vault:"):
        key_file(UUID(previous_ref[6:])).unlink(missing_ok=True)
