"""教材章节采用任务和方法的公开视图。"""

from typing import Literal, Protocol
from uuid import UUID

from deermind.abstractions.events import FactModel, Ref
from deermind.abstractions.material_intake import JsonUUID
from deermind.product.public.authentication import SessionView
from deermind.product.public.materials import RequestId, Revision
from deermind.spaces.domain.public import KnowledgeRef, SolutionRef, TaskRef
from pydantic import Field

CHAPTER_ACTION = "product.save_chapter_association"


# 新增时由服务端分配身份，更新或移除须带回所见关联及其修订。
class ChapterAssociationCommand(FactModel):
    request_id: RequestId
    action: Literal["add", "update", "remove"]
    task_ref: TaskRef
    association_id: JsonUUID | None = None
    expected_revision: Revision | None = None
    method_refs: list[SolutionRef] = Field(default_factory=list[SolutionRef], max_length=50)


class ChapterAssociationView(FactModel):
    association_ref: Ref
    task_ref: TaskRef
    method_refs: list[SolutionRef]
    active: bool


class ChapterAssociationResult(ChapterAssociationView):
    kc_refs: list[KnowledgeRef]


class ChapterAssociationReceipt(FactModel):
    request_ref: UUID
    result: ChapterAssociationResult


class ChapterAssociationList(FactModel):
    items: list[ChapterAssociationView]
    next_cursor: str | None


class ChapterAssociationService(Protocol):
    """按教材章节管理任务和方法的采用，修订或移除时核对现有关联版本。"""

    async def decide(
        self,
        session: SessionView,
        textbook_id: UUID,
        chapter_id: UUID,
        command: ChapterAssociationCommand,
    ) -> ChapterAssociationReceipt:
        """保存所选任务与方法的决定，返回其版本、知识来源及本次请求收据。"""
        ...

    async def list(
        self,
        session: SessionView,
        textbook_id: UUID,
        chapter_id: UUID,
        cursor: str | None,
        limit: int,
    ) -> ChapterAssociationList: ...
