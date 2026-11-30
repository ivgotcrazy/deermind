"""文件字节端口；路径规则和挂载检查由后端实现，不包含业务授权。"""

from dataclasses import dataclass
from typing import BinaryIO, Literal, Protocol
from uuid import UUID


@dataclass(frozen=True)
class FileBytes:
    """定位一份字节内容的最小引用：编号、存储键、大小与摘要。"""

    file_id: UUID
    storage_key: str
    byte_size: int
    sha256: str


class FileStorage(Protocol):
    """文件字节存储端口：保存与读取，均带大小上限。"""

    @property
    def backend(self) -> Literal["local", "pvc", "object"]:
        """返回登记文件时使用的后端标识。"""
        ...

    def save(self, source: BinaryIO, *, max_bytes: int) -> FileBytes:
        """在上限内读取输入流并发布字节，返回可供登记的编号和校验信息。"""
        ...

    def read(self, file: FileBytes, *, max_bytes: int) -> bytes:
        """在上限内读取指定文件，核对登记的大小与摘要。"""
        ...


class PayloadStorage(Protocol):
    """保存及读取本部署已登记的运行载荷。"""

    async def save_payload(self, content: bytes, sha256: str) -> UUID:
        """固定有内容摘要的运行载荷，返回可写入历史的文件编号。"""
        ...

    async def read_payload(self, file_id: UUID, *, byte_size: int, sha256: str) -> bytes:
        """按登记编号读取并核对大小和摘要，失配时拒绝恢复载荷。"""
        ...
