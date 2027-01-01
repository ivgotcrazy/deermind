"""按学习空间固定的课程快照，为学习工具组装教材、领域和评价材料。"""

import asyncio
import re
from base64 import b64encode
from collections.abc import Sequence
from uuid import UUID

from deermind.abstractions.encoding import canonical_json
from deermind.abstractions.events import Ref
from deermind.bootstrap.materials import configure_book_services
from deermind.bootstrap.model_catalog import Catalog
from deermind.bootstrap.retrieval import local_encoder
from deermind.foundation.retrieval.index import search
from deermind.foundation.system.public.errors import RequestError
from deermind.infrastructure.files.answer_pictures import for_model
from deermind.product.learning.book_chapters import published
from deermind.product.learning.course_spaces import CourseSpaces
from deermind.product.materials.editions import read_edition
from deermind.product.materials.retrieval import documents, passage
from deermind.product.materials.teaching_model import published_kc_id, published_task_id
from deermind.product.public.courses import CourseSnapshot
from deermind.product.public.material_editions import BookPage, ContentNode, Edition, TeachingModel
from deermind.spaces.domain.evaluation_references import read_fixed_reference
from deermind.spaces.domain.public import SolutionRef, TaskInstance
from deermind.spaces.evaluation.goal_results import GoalResults
from deermind.spaces.evaluation.publication import MasteryPublication, answer_result
from deermind.spaces.interaction import detection_reports
from deermind.spaces.interaction.learning_materials import ReadableMaterial
from deermind.spaces.interaction.public import PageReference
from pydantic import JsonValue
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncConnection

COURSE_LIMIT = 16
STATE_LIMIT = 8


async def read_study_method_name(
    db: AsyncConnection, domain: UUID, method: SolutionRef
) -> str | None:
    """读取采用目标所固定的 Solution 版本的名称。"""
    fixed = await read_fixed_reference(
        db,
        domain,
        Ref(owner="domain", type="solution", id=str(method.object_id), version=method.version),
    )
    name = fixed[0].get("name") if fixed else None
    return name if isinstance(name, str) else None


def domain_refs(snapshot: CourseSnapshot) -> list[ReadableMaterial]:
    """从启用的章节关联收集允许补读的任务和方法版本。"""
    items: list[ReadableMaterial] = []
    seen: set[tuple[str, UUID, int]] = set()
    # 遍历章节关联，归集任务与解法引用，并按身份+版本去重。
    for chapter in snapshot.chapters:
        for association in chapter.associations:
            if not association.active:
                continue
            for obj in (association.task_ref, *association.method_refs):
                key = (obj.kind, obj.object_id, obj.version)
                if key in seen:
                    continue
                seen.add(key)
                reference = Ref(
                    owner="domain", type=obj.kind, id=str(obj.object_id), version=obj.version
                )
                label = "任务" if reference.type == "task" else "解法"
                items.append(
                    ReadableMaterial(
                        kind="course", label=f"{chapter.title} · {label}", reference=reference
                    )
                )
    return items


def visible_definitions(model: Edition, allowed: list[Ref]) -> dict[tuple[str, str], Ref]:
    """章节授权限定到任务版本，只开放这些任务直接考查或预期运用的知识。"""
    tasks = {(r.id, r.version): r for r in allowed if r.type == "task" and r.owner == "domain"}
    known: set[tuple[UUID, int]] = set()
    for e in model.entries:
        if (str(e.task_ref.object_id), e.task_ref.version) in tasks:
            known.update((k.object_id, k.version) for k in [*e.knowledge, *e.related_knowledge])
    refs: dict[tuple[str, str], Ref] = {}
    if not isinstance(model.teaching, TeachingModel):
        return refs
    for k in model.teaching.knowledge:
        id_ = published_kc_id(model.edition_id, k.key)
        if (id_, 1) in known:
            refs[("kc", k.key)] = Ref(owner="domain", type="kc", id=str(id_), version=1)
    for t in model.teaching.tasks:
        ref = tasks.get((str(published_task_id(model.edition_id, t.key)), 1))
        if ref:
            refs[("task", t.key)] = ref
    return refs


def page_selection(
    query: str, pages: Sequence[BookPage], nodes: Sequence[ContentNode], refs: dict[str, Ref]
) -> list[ReadableMaterial] | None:
    """印刷页是硬范围。无页号才走相关性查找。重号、无权限不借用相邻页。"""
    numbers = re.findall(r"第\s*([0-9]+)\s*页", query)
    if not numbers:
        return None
    selected: list[ReadableMaterial] = []
    for number in dict.fromkeys(numbers):
        found = [p.page_id for p in pages if p.printed == number]
        if len(found) != 1:
            return []
        for node in nodes:
            ref = refs.get(str(node.node_id))
            if ref and found[0] in node.covered_page_ids and (body := passage(node)):
                selected.append(
                    ReadableMaterial(
                        kind="course",
                        reference=ref,
                        printed=number,
                        label=f"教材第 {number} 页 · {body[:60]}",
                        excerpt=body,
                    )
                )
    return selected


class StudentMaterialSources:
    """以课程采用快照限定学习助手可列举和读取的材料。"""

    def __init__(self, spaces: CourseSpaces, publications: MasteryPublication) -> None:
        self.spaces = spaces
        self.publications = publications
        self.encoder = local_encoder()

    async def _page(self, scope: UUID, adoption: UUID, selection: PageReference) -> BookPage:
        async with self.spaces.engine.connect() as db:
            fixed = await self.spaces.fixed_adoption(db, scope, adoption)
            snapshot = fixed.snapshot
            if not snapshot.extraction_id or not any(
                ref.type == "material_page" and ref.id == str(selection.page_id)
                for chapter in snapshot.chapters
                for ref in chapter.page_refs
            ):
                raise RequestError(404, "not_found", "这页教材不在当前学习范围内。")
            book = (await self.spaces.row(db, scope)).textbook_id
            model = await published(db, book, snapshot.extraction_id)
            if model.tree_id != selection.tree_id:
                raise RequestError(409, "invalid_reference", "教材版本已变化，请重新选择。")
            tree = await read_edition(db, book, selection.tree_id)
            page = next((p for p in tree.pages if p.page_id == selection.page_id), None)
            if page is None:
                raise RequestError(404, "not_found", "教材原页已不可用。")
            catalog = Catalog.model_validate(
                await db.scalar(text("SELECT settings FROM ai.model_settings"))
            )
            identity = next(
                (
                    catalog.assignments[key]
                    for key in ("student.reply", "student", "global")
                    if key in catalog.assignments
                ),
                None,
            )
            if not identity or not catalog.models[identity].image:
                raise RequestError(
                    422, "image_required", "当前老师无法看图，请移除引用后重发，或换成文字提问。"
                )
            return page

    async def check_page(self, scope: UUID, adoption: UUID, selection: PageReference) -> None:
        await self._page(scope, adoption, selection)

    async def page_image(self, scope: UUID, adoption: UUID, selection: PageReference) -> str:
        page = await self._page(scope, adoption, selection)
        _, _, render = configure_book_services(self.spaces.materials)
        data = await render(page)
        picture = await asyncio.to_thread(for_model, data, selection.box)
        return b64encode(picture).decode()

    async def catalogue(
        self, db: AsyncConnection, scope: UUID, adoption: UUID, explicit: Sequence[Ref], query: str
    ) -> list[ReadableMaterial]:
        """按课程和状态各自的数量上限，列出本空间可见材料。"""
        adopted = await self.spaces.fixed_adoption(db, scope, adoption)
        snapshot = adopted.snapshot
        items = await self.course_materials(db, scope, snapshot, explicit, query)
        fixed = await self.publications.current_reference(db, scope)
        goal = await GoalResults.current_reference(db, scope, UUID(adopted.target_basis_ref.id))
        published: list[ReadableMaterial] = []
        chosen = {r.id for r in explicit if r.owner == "product" and r.type == "goal_item"}
        matches = [
            x for x in snapshot.items if (str(x.item_id) in chosen if chosen else x.title in query)
        ]
        if chosen and len(matches) != 1 or len(matches) > 1:
            return items[:COURSE_LIMIT]
        for item in matches or snapshot.items:
            if fixed:
                # 有已发布掌握度时，为每个方面补一条掌握状态引用。
                published.append(
                    ReadableMaterial(
                        kind="published",
                        label=f"{item.title} · 掌握状态",
                        reference=fixed.model_copy(update={"path": f"/{item.item_id}"}),
                    )
                )
            if goal:
                # 有目标判断结果时，补一条目标判断引用。
                published.append(
                    ReadableMaterial(
                        kind="published",
                        label=f"{item.title} · 目标判断",
                        reference=Ref(
                            owner="evaluation",
                            type="goal_evaluation",
                            id=str(goal),
                            path=f"/{item.item_id}",
                        ),
                    )
                )
            if len(published) >= STATE_LIMIT:
                break
        return [*items[:COURSE_LIMIT], *published[:STATE_LIMIT]]

    async def course_materials(
        self,
        db: AsyncConnection,
        scope: UUID,
        snapshot: CourseSnapshot,
        explicit: Sequence[Ref],
        query: str,
    ) -> list[ReadableMaterial]:
        """只向模型提供本空间已采用的正文。明确引用由上游原样取回，不再猜章节。"""
        if not snapshot.extraction_id or not snapshot.course_id or explicit:
            return []
        book = (await self.spaces.row(db, scope)).textbook_id
        model = await published(db, book, snapshot.extraction_id)
        assert model.tree_id is not None
        tree = await read_edition(db, book, model.tree_id)
        refs = {
            ref.id: ref
            for ch in snapshot.chapters
            for ref in ch.content_refs
            if ref.type == "material_content_node" and ref.revision == tree.number
        }
        page = page_selection(query, tree.pages, tree.nodes, refs)
        if page is not None:
            return page
        allowed = {s: f for s, f in documents(tree).items() if s.key in refs}
        visible = visible_definitions(model, [x.reference for x in domain_refs(snapshot)])
        definitions = {s: f for s, f in documents(model).items() if (s.kind, s.key) in visible}
        if not (allowed or definitions) or not query.strip():
            return []
        try:
            async with asyncio.timeout(1):
                embedding = await asyncio.to_thread(self.encoder.encode, query, query=True)
        except (OSError, ValueError, RuntimeError, TimeoutError, ImportError):
            # 不可用时仅提供真实命中的文字片段，不能放宽课程和版本范围。
            embedding = None
        result = await search(
            db,
            snapshot.course_id,
            allowed,
            "material",
            query,
            self.encoder.model_key,
            embedding,
            window=6,
        )
        items: list[ReadableMaterial] = []
        for hit in result.hits:
            body = allowed[hit.source][0].text
            items.append(
                ReadableMaterial(kind="course", label=body[-90:], reference=refs[hit.source.key])
            )
        ranked = await search(
            db,
            snapshot.course_id,
            definitions,
            "definition",
            query,
            self.encoder.model_key,
            embedding,
            window=6,
        )
        for hit in ranked.hits:
            ref = visible[(hit.source.kind, hit.source.key)]
            text = definitions[hit.source][0].text
            label = "知识" if ref.type == "kc" else "能力"
            items.append(
                ReadableMaterial(
                    kind="course", label=f"{label} · {text.splitlines()[0]}", reference=ref
                )
            )
        return items

    async def read(
        self, db: AsyncConnection, scope: UUID, adoption: UUID, reference: Ref
    ) -> tuple[JsonValue, list[Ref]] | None:
        """在指定空间的采用快照内解析材料引用，超出可读范围时返回 None。"""
        adopted = await self.spaces.fixed_adoption(db, scope, adoption)
        if reference.owner == "interaction" and reference.type == "detection_report":
            rows = await detection_reports.questions(db, scope, adoption, UUID(reference.id))
            if not rows:
                return None
            allowed = {
                (item.claim_ref.claim_id, item.claim_ref.revision)
                for item in adopted.snapshot.items
            }
            results: list[JsonValue] = []
            refs = [reference]
            for row in rows:
                requirement = row.requirement
                claims = {(UUID(r["id"]), r["revision"]) for r in requirement["claim_aspects"]}
                if not claims or not claims <= allowed:
                    return None
                details: dict[str, JsonValue]
                if not row.task_use_id:
                    details = {"state": "未出题"}
                elif row.reason == "skipped":
                    details = {"state": "跳过"}
                elif not row.submission_ref:
                    details = {
                        "state": "未答"
                        if row.reason in {"unanswered", "help_requested"}
                        else "无法核实"
                    }
                elif row.grade_state == "failed":
                    details = {"state": "判题失败"}
                elif not row.trigger:
                    details = {"state": "无法核实"}
                else:
                    details, sources = await answer_result(
                        db,
                        scope,
                        adoption,
                        row.submission_ref,
                        row.trigger,
                        claims,
                        requirement["aspects"],
                    )
                    refs.extend(sources)
                results.append({"ordinal": row.n, "task": requirement.get("task_title"), **details})
            return {"questions": results}, refs
        if reference.owner == "product" and reference.type in {
            "material_candidate",
            "material_content_node",
        }:
            if reference.type == "material_candidate" and not any(
                reference in chapter.content_refs for chapter in adopted.snapshot.chapters
            ):
                # 候选内容不在本空间采用快照内。
                return None
            parts = await self.spaces.read_quoted_content(scope, adoption, reference)
            material: list[JsonValue] = [part for part in parts]
            return material, [reference]
        if reference.owner == "domain":
            allowed = [value.reference for value in domain_refs(adopted.snapshot)]
            if reference.type == "kc" and adopted.snapshot.extraction_id:
                book = (await self.spaces.row(db, scope)).textbook_id
                model = await published(db, book, adopted.snapshot.extraction_id)
                allowed.extend(visible_definitions(model, allowed).values())
            if reference.type != "task_instance" and reference not in allowed:
                # 领域引用不在本课程允许清单内。
                return None
            domain = await self.spaces.domain_for(db, scope)
            record = await read_fixed_reference(db, domain, reference)
            if record is None:
                return None
            body, event = record
            if reference.type == "task_instance":
                instance = TaskInstance.model_validate_json(canonical_json(body))
                task = Ref(
                    owner="domain",
                    type="task",
                    id=str(instance.task_ref.object_id),
                    version=instance.task_ref.version,
                )
                if task not in allowed:
                    # 实例所属任务不在允许清单内，不暴露题面。
                    return None
            return body, [reference, Ref(owner="domain", type="event", id=str(event))]

        if reference.owner != "evaluation" or reference.path is None:
            # 非评价域引用，或未带方面路径，不予读取。
            return None
        item_id = UUID(reference.path.removeprefix("/"))
        item = next((item for item in adopted.snapshot.items if item.item_id == item_id), None)
        if item is None:
            # 路径指向的方面不在快照内。
            return None
        fixed = reference.model_copy(update={"path": None})
        if reference.type == "mastery_snapshot":
            # 掌握度快照：按方面引用读取已发布记录。
            return await self.publications.read(scope, [item.claim_ref], fixed), [reference]
        if reference.type == "goal_evaluation":
            goal = await GoalResults.fixed_result(
                db, scope, UUID(adopted.target_basis_ref.id), UUID(reference.id)
            )
            if goal:
                match = next(
                    (entry for entry in goal.result.items if entry.item_id == item_id), None
                )
                if match:
                    return match.model_dump(mode="json"), [reference, adopted.target_basis_ref]
        return None
