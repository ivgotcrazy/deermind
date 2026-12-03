"""供 Domain 在业务事务内核对课程归属及不可变教材来源。"""

from typing import Protocol
from uuid import UUID

from deermind.product.public.material_editions import ContentNode


class CourseBankSources[Tx](Protocol):
    async def domain(self, db: Tx, course: UUID, *, lock: bool = False) -> UUID: ...

    async def model_belongs(
        self, db: Tx, course: UUID, edition: UUID, *, publishing: bool = False
    ) -> bool: ...

    async def tree_nodes(self, db: Tx, course: UUID, tree: UUID) -> list[ContentNode]: ...
