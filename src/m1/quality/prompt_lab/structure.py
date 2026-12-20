"""探索实验只接受可映射为严格 Pydantic 类型的结构，不执行用户代码。"""

import re
from typing import Annotated, Any, Literal, cast

from pydantic import BaseModel, ConfigDict, Field, TypeAdapter, ValidationError, create_model

from .runner import Row


class Strict(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)


class Reference(Strict):
    input: str
    output: str


def _annotation(spec: Row, path: str) -> object:
    kind = spec.get("type")
    supported: dict[str, set[str]] = {
        "object": {"properties", "required", "additionalProperties"},
        "array": {"items", "minItems"},
        "string": {"minLength", "enum"},
        "integer": set(),
        "number": set(),
        "boolean": set(),
    }
    if not isinstance(kind, str) or kind not in supported:
        raise ValueError(f"{path} 不支持该类型")
    unknown = spec.keys() - {"type"} - supported[kind]
    if unknown:
        raise ValueError(f"{path} 不支持的关键字 {sorted(unknown)}")
    if kind == "object":
        props = TypeAdapter(dict[str, Row]).validate_python(spec.get("properties", {}), strict=True)
        required = TypeAdapter(list[str]).validate_python(spec.get("required", []), strict=True)
        if (
            not props
            or len(required) != len(props)
            or set(required) != set(props)
            or spec.get("additionalProperties") is not False
        ):
            raise ValueError(f"{path} 必须明确属性、全部必填并禁止额外属性")
        fields: Row = {}
        for key, child in props.items():
            if not key.isidentifier() or key.startswith("_") or hasattr(Strict, key):
                raise ValueError(f"{path}.{key} 字段名或结构无效")
            fields[key] = (_annotation(child, path + "." + key), ...)
        return create_model(path.replace(".", "__"), __base__=Strict, **fields)
    if kind in ("string", "array"):
        limit = spec.get("minItems" if kind == "array" else "minLength", 0)
        if type(limit) is not int or limit < 0:
            raise ValueError(f"{path} 最小长度必须是非负整数")
        if kind == "array":
            if not isinstance(spec.get("items"), dict):
                raise ValueError(f"{path} 缺少数组元素结构")
            item = cast(Any, _annotation(spec["items"], path + ".item"))
            return Annotated[list[item], Field(min_length=limit)]
        if "enum" in spec:
            options = TypeAdapter(list[str]).validate_python(spec["enum"], strict=True)
            if (
                not options
                or not all(len(v) >= limit for v in options)
                or len(set(options)) != len(options)
            ):
                raise ValueError(f"{path} 枚举值须为满足长度且不重复的字符串")
            return cast(Any, Literal)[tuple(options)]
        return Annotated[str, Field(min_length=limit)]
    return {"integer": int, "number": float, "boolean": bool}[kind]


def contract(spec: Row, label: str) -> type[BaseModel]:
    if spec.get("type") != "object":
        raise ValueError(f"{label} 根必须是对象")
    return cast(type[BaseModel], _annotation(spec, label))


def validate(model: type[BaseModel], data: object, label: str) -> None:
    """不把可能含敏感内容的字段值放入校验错误。"""
    try:
        model.model_validate(data)
    except ValidationError as exc:
        err = exc.errors(include_input=False)[0]
        field = ".".join(map(str, err["loc"]))
        raise ValueError(f"{label}.{field} {err['type']}") from None


def values(data: Row, path: str) -> list[tuple[str, str]]:
    found: list[tuple[str, Any]] = [("", data)]
    for part in path.split("."):
        key = part.removesuffix("[]")
        result: list[tuple[str, Any]] = []
        for prefix, obj in found:
            if not isinstance(obj, dict) or key not in obj:
                raise ValueError(f"引用路径 {path} 不存在")
            value: Any = cast(Row, obj)[key]
            pos = f"{prefix}.{key}" if prefix else key
            if part == key:
                result.append((pos, value))
            elif isinstance(value, list):
                result.extend((f"{pos}[{i}]", v) for i, v in enumerate(cast(list[Any], value)))
            else:
                raise ValueError(f"{pos} 不是数组")
        found = result
    if any(not isinstance(v, str) or not v.strip() for _, v in found):
        raise ValueError(f"{path} 需要非空字符串编号")
    return found


def check_paths(refs: list[Reference], schema: Row) -> None:
    """即使输出数组为空，也必须能在结构定义中定位引用字段。"""
    for ref in refs:
        node = schema
        for part in ref.output.split("."):
            key = part.removesuffix("[]")
            node = node.get("properties", {}).get(key, {})
            if key != part:
                node = node.get("items", {})
        if node.get("type") != "string" or not re.fullmatch(r"[\w.\[\]]+", ref.input):
            raise ValueError(f"引用路径无效 {ref.input} → {ref.output}")


def validate_refs(refs: list[Reference], data: Row, result: Row | None = None) -> None:
    for ref in refs:
        allowed = [value for _, value in values(data, ref.input)]
        if not allowed or len(set(allowed)) != len(allowed):
            raise ValueError(f"{ref.input} 编号为空或重复")
        if result is not None:
            for pos, value in values(result, ref.output):
                if value not in allowed:
                    raise ValueError(f"{pos} 引用了本样本之外的编号 {value}")
