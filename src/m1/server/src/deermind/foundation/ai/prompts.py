"""按 Operation 固定的身份与版本加载不可变提示词资源。"""

import re
from collections.abc import Sequence
from dataclasses import dataclass
from importlib.resources import files

from deermind.abstractions.ai.calls import AIRejected
from deermind.abstractions.events import Ref


@dataclass(frozen=True)
class PromptSource:
    """一个模块登记提示词所在包、默认引用与所需片段。"""

    package: str
    default: Ref
    parts: tuple[str, ...] = ("instructions",)
    paragraphs_from: int | None = None
    historical_parts: tuple[str, ...] = ()


class PromptLibrary:
    """提示词库：按身份索引已登记来源，并按固定版本读取片段正文。"""

    def __init__(self, sources: Sequence[PromptSource]) -> None:
        """登记各提示词来源；重复身份报错，并在构造时预检默认片段可读。"""
        self._sources: dict[tuple[str, str, str], PromptSource] = {}
        # 逐条登记来源；身份重复报错，构造时即预检默认片段可读。
        for source in sources:
            key = (source.default.owner, source.default.type, source.default.id)
            if key in self._sources:
                raise ValueError(f"Duplicate prompt source: {source.default.id}")
            self._sources[key] = source
            self.read(source.default, source.parts)

    def read(self, reference: Ref, parts: Sequence[str]) -> str:
        """按引用的身份与版本读取指定片段；版本不符、片段未登记或文件缺失均拒绝。"""
        source = self._sources.get((reference.owner, reference.type, reference.id))
        version = reference.version
        # 未登记身份、缺版本、版本不符、片段为空或片段未登记，均拒绝读取。
        if (
            source is None
            or version is None
            or reference.model_copy(update={"version": source.default.version}) != source.default
            or not parts
            or any(
                part not in source.parts
                and not (
                    version < (source.default.version or 0) and part in source.historical_parts
                )
                for part in parts
            )
        ):
            raise AIRejected("configuration_unavailable")
        directory = files(source.package).joinpath("prompts", source.default.id, f"v{version}")

        def shared(match: re.Match[str]) -> str:
            # 仅展开包内模板明确锁定的公共片段，不解析模型输入，也不递归加载。
            path = files(source.package).joinpath(
                "prompts", "_shared", *match.groups(), "instructions.md"
            )
            body = path.read_text(encoding="utf-8").removesuffix("\n")
            if not body.strip():
                raise AIRejected("configuration_unavailable")
            return body

        pieces: list[str] = []
        for part in parts:
            try:
                # 仅去掉文件终止换行，历史版本自带的留白仍属于正文。
                value = directory.joinpath(f"{part}.md").read_text(encoding="utf-8")
                value = re.sub(r"(?m)^<!-- shared:([a-z_]+)/([v][0-9]+) -->$", shared, value)
            except (OSError, UnicodeError) as error:
                raise AIRejected("configuration_unavailable") from error
            value = value.removesuffix("\n")
            # 片段正文为空属资源损坏，拒绝拼接。
            if not value.strip():
                raise AIRejected("configuration_unavailable")
            pieces.append(value)
        # 分隔方式跟随受理时固定的版本，旧调用重放时不能插入额外字符。
        if source.paragraphs_from is not None and version >= source.paragraphs_from:
            return "\n\n".join(pieces)
        return "".join(pieces)
