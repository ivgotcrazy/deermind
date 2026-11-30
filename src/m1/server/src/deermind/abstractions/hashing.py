"""合同内容摘要；与既有持久化哈希保持相同编码。"""

import hashlib

from deermind.abstractions.encoding import canonical_json


def digest(value: object) -> str:
    """计算内容的 SHA-256 十六进制摘要；输入先经确定性 JSON 编码。"""
    return hashlib.sha256(canonical_json(value).encode("utf-8")).hexdigest()
