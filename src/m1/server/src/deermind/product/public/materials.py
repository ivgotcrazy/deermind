"""教材登记、原件清单与上传用途的公开输入输出。"""

from datetime import datetime
from typing import Annotated, BinaryIO, Literal, Protocol
from uuid import UUID

from deermind.abstractions.events import FactModel, Ref
from deermind.foundation.system.files.uploads import FileReceipt, JsonUUID, OriginalMedia
from deermind.foundation.system.public.errors import Issue
from deermind.foundation.system.public.receipts import ReceiptQuery, ReceiptView
from deermind.product.public.authentication import SessionView
from pydantic import Field, StringConstraints, model_validator

RECEIVE_MATERIAL = "product.receive_material"
type RequestId = Annotated[str, Field(min_length=1, max_length=128)]
type Name = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=512)]
type Revision = Annotated[int, Field(ge=1, le=2**63 - 1)]


class MaterialDomainRef(FactModel):
    kind: Literal["domain"]
    object_id: JsonUUID


# 上传收据用于随后登记原件，新教材与已有导入补件分别核对领域归属。
class RegisterMaterialFile(FactModel):
    request_id: RequestId
    purpose: Literal["material_source"]
    original_name: Name
    declared_media_type: OriginalMedia
    declared_byte_size: Annotated[int, Field(gt=0, le=2**63 - 1)]
    domain_ref: MaterialDomainRef
    import_id: JsonUUID | None = None


class MaterialFile(FactModel):
    receipt: FileReceipt
    original_name: Name
    order: Revision


# 文件次序和收据身份分别去重，防止同一原件在本批中占多个位置。
class ReceiveFiles(FactModel):
    request_id: RequestId
    files: list[MaterialFile] = Field(min_length=1, max_length=600)

    @model_validator(mode="after")
    def unique_files(self) -> "ReceiveFiles":
        if len({file.order for file in self.files}) != len(self.files):
            # 同批文件局部序号不得重复。
            raise ValueError("File order must be unique")
        if len({file.receipt.storage_ref for file in self.files}) != len(self.files):
            # 同一文件不得在一批内重复登记。
            raise ValueError("File receipts must be unique")
        return self


class NewMaterial(ReceiveFiles):
    course_id: JsonUUID
    files: list[MaterialFile] = Field(default_factory=list[MaterialFile], max_length=600)
    domain_ref: MaterialDomainRef
    title: Name
    source: Name
    edition: Name | None = None


class AppendMaterial(ReceiveFiles):
    expected_revision: Revision


# received 与 failed 分别反映本批原件的登记结果，查询时保留原请求的修订。
class MaterialResult(FactModel):
    textbook_id: JsonUUID
    import_id: JsonUUID
    received: list[Ref]
    failed: list[Issue]
    source_revision: Revision


class MaterialReceipt(FactModel):
    request_ref: UUID
    result: MaterialResult


class TextbookMetadata(FactModel):
    title: Name
    source: Name
    edition: Name | None
    copyright_page_ref: Ref | None


class TextbookRow(FactModel):
    course_id: JsonUUID
    textbook_id: UUID
    domain_id: UUID
    import_id: UUID
    metadata: TextbookMetadata
    metadata_revision: Revision
    created_at: datetime


class TextbookListItem(TextbookRow):
    course_name: str | None
    deletion_block: str | None
    has_sources: bool
    processing: Literal["ready", "processing", "review", "needs_input", "failed", "adopted"]


class TextbookList(FactModel):
    items: list[TextbookListItem]
    next_cursor: str | None


class MaterialSourceView(FactModel):
    source_ref: Ref
    receipt: FileReceipt
    original_name: str
    order: Revision
    page_count: Revision


# 元数据、来源和内容独立修订。删除操作须交回所见删除范围和修订。
class MaterialView(FactModel):
    imported_at: datetime | None
    source_count: int
    total_pages: int
    deletion_block: str | None
    textbook: TextbookRow
    revision: Revision
    source_revision: Revision
    content_revision: int
    sources: list[MaterialSourceView]
    next_source_cursor: str | None
    deletion_scope_ref: Ref


class MaterialDetail(FactModel):
    material: MaterialView = Field(serialization_alias="import")


DELETE_MATERIAL = "product.delete_material_import"


class DeleteMaterial(FactModel):
    request_id: RequestId
    expected_revision: Revision
    confirmed_scope_ref: Ref


class MaterialDeletionResult(FactModel):
    import_id: UUID
    deleted: bool


class MaterialDeletionReceipt(FactModel):
    request_ref: UUID
    result: MaterialDeletionResult


class MaterialDeletionService(Protocol):
    """管理员按所见删除范围关闭教材导入并处理占用该导入的助手执行。"""

    async def delete(
        self,
        session: SessionView,
        import_id: UUID,
        command: DeleteMaterial,
    ) -> MaterialDeletionReceipt: ...


class MaterialService(Protocol):
    """管理员登记、补充或回读教材原件，上传和业务受理分别留有收据。"""

    async def authorize_upload(
        self, session: SessionView, domain: MaterialDomainRef, identity: UUID | None
    ) -> None:
        """在上传前核对领域和导入范围，补件须能关联到已有导入。"""
        ...

    async def receive(
        self, session: SessionView, body: NewMaterial | AppendMaterial, identity: UUID | None = None
    ) -> MaterialReceipt: ...

    async def list_books(
        self,
        session: SessionView,
        domain_id: UUID | None,
        name: str,
        cursor: str | None,
        limit: int,
    ) -> TextbookList: ...

    async def detail(
        self, session: SessionView, textbook_id: UUID, cursor: str | None, limit: int
    ) -> MaterialDetail: ...

    async def download(
        self, session: SessionView, source_id: UUID, file_id: UUID
    ) -> tuple[BinaryIO, str, int, str]:
        """核对原件登记并打开受保护的文件流，调用方负责关闭流。"""
        ...

    async def read_receipt(
        self, principal: UUID, session_id: UUID, query: ReceiptQuery
    ) -> ReceiptView[MaterialResult]: ...
