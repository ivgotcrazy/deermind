"""按冻结的原文和已保存的候选顺序重建提炼步骤，正式 Worker 与离线回放共用。"""

from collections.abc import Sequence
from dataclasses import dataclass
from uuid import UUID

from deermind.abstractions.encoding import canonical_json
from deermind.abstractions.events import FactModel
from deermind.product.materials import extraction_contracts as outputs
from deermind.product.materials.edition_proposals import teaching_chapters, teaching_source
from deermind.product.materials.teaching_reviews import pending_review
from deermind.product.materials.unit_teaching import node_labels
from deermind.product.public.material_editions import (
    CapabilityRequirement,
    ContentNode,
    DraftAssessment,
    Edition,
    IntentRef,
    ModelKnowledge,
    ModelTask,
    ReviewCategory,
    ReviewFinding,
    TeachingIntent,
    TeachingReview,
)
from deermind.spaces.domain.public import CompletionRequirement, UnderstandingRequirements
from pydantic import JsonValue


@dataclass(frozen=True)
class Request:
    purpose: str
    prompt: str


class NextRequest(Exception):
    def __init__(self, request: Request) -> None:
        self.request = request
        super().__init__(request.purpose)


def unique(values: list[str], label: str) -> None:
    if any(not s.strip() for s in values) or len(set(values)) != len(values):
        raise ValueError(label + "编号为空或重复。")


class Extraction:
    def __init__(
        self, identity: UUID, source: Edition, values: Sequence[dict[str, JsonValue]]
    ) -> None:
        self.identity = identity
        self.source = source
        self.values = values
        self.position = 0
        self.names = node_labels(source.nodes)
        self.original = {n: k for k, n in self.names.items()}
        self.pages = {page.page_id: page.printed or str(page.index) for page in source.pages}
        self.nodes = {n.node_id: n for n in source.nodes}
        self.intents: list[TeachingIntent] = []
        self.reviews: list[TeachingReview] = []
        self.redirects: dict[str, str] = {}
        self.alternatives: dict[str, str] = {}
        self.knowledge: list[ModelKnowledge] = []
        self.tasks: list[ModelTask] = []

    def call[T: FactModel](self, purpose: str, payload: object, result: type[T]) -> T:
        if self.position == len(self.values):
            raise NextRequest(Request(purpose, canonical_json(payload)))
        value = result.model_validate(self.values[self.position])
        self.position += 1
        return value

    def valid_citations(self, ids: list[str], allowed: list[UUID]) -> bool:
        try:
            self.cite(ids, allowed)
        except ValueError:
            return False
        return True

    def cite(self, ids: list[str], allowed: list[UUID]) -> list[UUID]:
        unique(ids, "教材节点")
        # 模型有时把同一原文同时标作 72 和 n72。只在本次冻结编号表内解析。
        ids = list(dict.fromkeys(f"n{key}" if key.isdecimal() else key for key in ids))
        if not ids or any(self.original.get(key) not in allowed for key in ids):
            raise ValueError("原文出处缺失或超出本次请求范围。")
        return [self.original[key] for key in ids]

    def flag(
        self,
        category: ReviewCategory,
        title: str,
        detail: str,
        nodes: list[UUID],
        tasks: list[str] | None = None,
        *,
        kc: str | None = None,
        related: str | None = None,
        informational: bool = False,
        intents: list[IntentRef] | None = None,
    ) -> None:
        finding = ReviewFinding(
            category=category,
            knowledge_keys=[x for x in (kc, related) if x],
            title=title,
            detail=detail,
            kind="note" if informational else "model",
            intent_refs=intents or [],
            node_ids=nodes,
            task_keys=tasks or [],
        )
        review = pending_review(self.identity, finding).model_copy(update={"candidate_key": kc})
        if review not in self.reviews:
            self.reviews.append(review)

    def materials(self, ids: list[UUID], *, mark_images: bool = True) -> list[dict[str, object]]:
        return [
            dict(
                id=self.names[x],
                parent=self.names.get(n.parent_id) if n.parent_id else None,
                kind=n.node_kind,
                **(
                    {"has_unseen_image": bool((n.content or {}).get("source_clip"))}
                    if mark_images
                    else {}
                ),
                pages=[self.pages[p] for p in n.covered_page_ids if p in self.pages],
                **{
                    k: v
                    for k, v in teaching_source(n).items()
                    if k not in {"parent_id", "node_id", "node_kind"}
                },
            )
            for x in dict.fromkeys(ids)
            for n in [self.nodes[x]]
        ]

    def sections(self) -> dict[UUID, list[ContentNode]]:
        groups = teaching_chapters(self.source.nodes)
        selected: dict[UUID, list[ContentNode]] = {}
        for key, group in groups.items():
            if group[0].node_kind == "section":
                selected[key] = group
        if not selected:
            raise ValueError("教材缺少节级正文，请先核对教材内容层级。")
        included = {n.node_id for group in selected.values() for n in group}
        for node in self.source.nodes:
            if (
                node.node_id not in included
                and node.node_kind not in {"book", "unit", "chapter", "heading"}
                and node.content
            ):
                self.flag(
                    "coverage", "教材正文未归入节", "请核对教材层级和未归属的正文。", [node.node_id]
                )
        return selected

    def section(self, section: UUID, group: list[ContentNode]) -> None:
        title = self.names[section]
        ids = [n.node_id for n in group]
        allowed = [
            n.node_id for n in group if n.content and n.node_kind not in {"section", "heading"}
        ]
        if not allowed:
            self.flag(
                "coverage", "本节没有可用正文", "请检查教材是否缺页或章节划分错误。", [section]
            )
            return
        parent = self.nodes.get(group[0].parent_id) if group[0].parent_id else None
        payload: dict[str, object] = {
            "unit": (parent.content or {}).get("text", "") if parent else "",
            "section": title,
            "nodes": [dict(n, section=title) for n in self.materials(ids, mark_images=False)],
        }
        observed = self.call("book_section_intent", payload, outputs.SectionIntents)
        refs: dict[str, IntentRef] = {}
        packed: list[dict[str, object]] = []
        for i, row in enumerate(observed.intents, 1):
            label = f"I{i}"
            refs[label] = IntentRef(section_id=section, id=label)
            cited = self.cite(row.source_nodes, allowed)
            self.intents.append(
                TeachingIntent(
                    section_id=section,
                    id=label,
                    description=row.description,
                    basis=row.basis,
                    reason=row.reason,
                    source_nodes=cited,
                )
            )
            packed.append(dict(row.model_dump(), id=label))
            if "存疑" in row.reason:
                self.flag("coverage", "教学意图存疑", row.description + "。" + row.reason, cited)
        payload["intents"] = packed
        knowledge = self.call("book_section_kc", payload, outputs.SectionKnowledge)
        applications = self.call("book_section_application", payload, outputs.SectionApplications)
        used: set[str] = set()
        for batch in (knowledge, applications):
            unique([item.id for item in batch.items], "本节候选")
            for issue in batch.reservations:
                if not set(issue.intent_ids) <= refs.keys():
                    raise ValueError("存疑项引用未知意图。")
                self.flag(
                    "coverage",
                    issue.claim,
                    issue.reason,
                    self.cite(issue.source_nodes, allowed),
                    intents=[refs[i] for i in issue.intent_ids],
                    informational=issue.reason.strip().startswith(("不立项", "部分采纳")),
                )
                used.update(issue.intent_ids)
            for item in batch.items:
                unique(item.intent_ids, "来源意图")
                if not set(item.intent_ids) <= refs.keys():
                    raise ValueError("候选引用未知意图。")
                cited = self.cite(item.source_nodes, allowed)
                used.update(item.intent_ids)
                linked = [refs[r] for r in item.intent_ids]
                if isinstance(item, outputs.Concept):
                    self.knowledge.append(
                        ModelKnowledge(
                            key=f"{title}.kc.{item.id}",
                            chapter_id=section,
                            name=item.name,
                            meaning=item.meaning,
                            applicability=item.conditions,
                            source_nodes=cited,
                            intent_refs=linked,
                        )
                    )
                    continue
                unique([r.id for r in item.capability_requirements], "能力要求")
                rows = [
                    CapabilityRequirement(
                        id=r.id, text=r.result, source_nodes=self.cite(r.source_nodes, allowed)
                    )
                    for r in item.capability_requirements
                ]
                cited = list(dict.fromkeys([*cited, *(n for r in rows for n in r.source_nodes)]))
                goal = item.understanding_goal.strip()
                if bool(item.understanding_requirements) != (goal not in {"", "无"}):
                    raise ValueError("理解目标和理解要求须同时存在或同时留空。")
                assessment = DraftAssessment(
                    understanding=UnderstandingRequirements(
                        goal=goal,
                        requirements=[
                            CompletionRequirement(id=f"understanding.{j}", text=text)
                            for j, text in enumerate(item.understanding_requirements, 1)
                        ],
                    )
                    if item.understanding_requirements
                    else None,
                    transfer_constraint=None
                    if item.transfer_constraint.strip() in {"", "无"}
                    else item.transfer_constraint,
                )
                if item.alternatives.strip() not in {"", "无"}:
                    self.alternatives[f"{title}.task.{item.id}"] = item.alternatives
                self.tasks.append(
                    ModelTask(
                        key=f"{title}.task.{item.id}",
                        task_type="knowledge_application",
                        knowledge_key=None,
                        name=item.name,
                        description=item.description,
                        chapter_id=section,
                        intent_refs=linked,
                        source_nodes=cited,
                        capability_requirements=rows,
                        assessment_requirements=assessment,
                    )
                )
        for label in refs:
            if label not in used:
                intent = observed.intents[int(label[1:]) - 1]
                self.flag(
                    "coverage",
                    "教学意图未形成候选",
                    intent.description,
                    self.cite(intent.source_nodes, allowed),
                    intents=[refs[label]],
                )
