"""课程锁、课程模型和已发布树的读取由教材所有者提供。"""

from uuid import UUID

from deermind.foundation.system.public.errors import RequestError
from deermind.product.public.material_editions import ContentNode
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncConnection


class BookBankSources:
    async def domain(self, db: AsyncConnection, course: UUID, *, lock: bool = False) -> UUID:
        query = "SELECT domain_id FROM product.course WHERE course_id=:course AND NOT deleted"
        value = await db.scalar(text(query + (" FOR UPDATE" if lock else "")), {"course": course})
        if value is None:
            raise RequestError(404, "course_not_found", "找不到该课程。")
        return value

    async def model_belongs(
        self, db: AsyncConnection, course: UUID, edition: UUID, *, publishing: bool = False
    ) -> bool:
        return bool(
            await db.scalar(
                text("""
            SELECT 1 FROM product.material_edition e JOIN product.textbook b USING(textbook_id)
            WHERE b.course_id=:course AND e.edition_id=:edition AND e.kind='extraction'
            AND (e.status='published' OR (:publishing AND e.status='draft'))
        """),
                {"course": course, "edition": edition, "publishing": publishing},
            )
        )

    async def tree_nodes(self, db: AsyncConnection, course: UUID, tree: UUID) -> list[ContentNode]:
        rows = await db.execute(
            text("""
            SELECT n.node_id,n.parent_id,n.node_kind,n.sibling_order,n.content,n.covered_page_ids
            FROM product.material_edition e JOIN product.textbook b USING(textbook_id)
            JOIN product.material_content_node n ON n.material_version_id=e.edition_id
            WHERE b.course_id=:course AND e.edition_id=:tree AND e.kind='tree'
                AND e.status='published'
            ORDER BY n.sibling_order,n.node_id
        """),
            {"course": course, "tree": tree},
        )
        nodes = [ContentNode.model_validate(dict(row)) for row in rows.mappings()]
        if not nodes:
            raise RequestError(404, "tree_not_found", "找不到本课程已发布的教材内容版本。")
        return nodes
