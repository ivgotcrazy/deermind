"""校验整本教材的内容树、节点修订和原页定位。"""

import json
import unittest
from datetime import UTC, datetime
from unittest.mock import AsyncMock, MagicMock, Mock, patch
from uuid import UUID, uuid4

from deermind.foundation.system.public.errors import RequestError
from deermind.product.materials.content_tree import validate_tree
from deermind.product.materials.edition_facts import write_snapshot
from deermind.product.materials.edition_proposals import (
    InitialPageOutline,
    OutlineBatch,
    OutlineItem,
    PageOutline,
    PairedTeachingBatch,
    TeachingModelBatch,
    TeachingReuse,
    assemble,
    assemble_teaching_draft,
    join_outline_pages,
    teaching_batches,
)
from deermind.product.materials.editions import MaterialEditions, new_draft, read_edition
from deermind.product.materials.teaching_copy import edited_model
from deermind.product.materials.teaching_model import build_teaching, validate_model
from deermind.product.materials.teaching_reviews import decide_review, legacy_reviews
from deermind.product.materials.unit_teaching import UnitDraft, UnitReview, node_labels, unit_plans
from deermind.product.public.material_editions import (
    BookPage,
    CapabilityModel,
    ContentNode,
    Edition,
    EditionCommand,
    NodeKind,
    TeachingDependency,
    TeachingKnowledge,
    TeachingModel,
    TeachingReview,
)
from deermind.spaces.domain.definitions import DomainDefinitions
from deermind.spaces.domain.public import BankTaskAssignment, CompletionRequirement
from deermind.spaces.domain.relationships import references, validate_teaching_members
from pydantic import JsonValue


class DraftSourcesTest(unittest.TestCase):
    def test_legacy_link_survives_unrelated_edits_as_practice_until_coverage_is_reviewed(
        self,
    ) -> None:
        """保存旧稿保留可回查的原有配题；新的关联和模型发布仍须提供覆盖依据。"""
        old, _ = self.assemble_with(self.nodes[1].node_id)
        link = BankTaskAssignment(
            task_key=old.tasks[0].key,
            item_id=uuid4(),
            item_version=1,
            unit_key="whole",
            can_assess=True,
        )
        old = old.model_copy(update={"item_links": [link]})
        incoming = CapabilityModel.model_validate(
            old.model_dump(
                exclude={
                    "merged_keys": True,
                    "retired_requirements": True,
                    "tasks": {"__all__": {"methods", "capability_requirements"}},
                }
            )
        )
        corrected = edited_model(old, incoming)
        self.assertEqual(corrected.item_links, [link.model_copy(update={"can_assess": False})])
        validate_model(corrected, self.nodes, previous=old)
        with self.assertRaisesRegex(RequestError, "覆盖"):
            validate_model(corrected, self.nodes)

    def test_edit_keeps_stable_coverage_and_drops_only_matches_for_changed_tasks(self) -> None:
        """调整要求顺序沿用原编号，实质修改后的旧自动和人工配题都须重核。"""
        model, _ = self.assemble_with(self.nodes[1].node_id)
        reqs = [
            CompletionRequirement(id="first", text="算对"),
            CompletionRequirement(id="second", text="解释"),
        ]
        task = model.tasks[0].model_copy(update={"capability_requirements": reqs})
        other = task.model_copy(update={"key": "other"})
        link = BankTaskAssignment(
            task_key=task.key,
            item_id=uuid4(),
            item_version=1,
            unit_key="whole",
            can_assess=False,
            origin="automatic",
            rationale="提供解释",
            requirement_ids=["second"],
        )
        keep = link.model_copy(update={"task_key": "other", "origin": "manual"})
        previous = model.model_copy(update={"tasks": [task, other], "item_links": [link, keep]})
        payload = previous.model_dump(
            exclude={
                "merged_keys": True,
                "retired_requirements": True,
                "tasks": {"__all__": {"methods"}},
            }
        )
        incoming = CapabilityModel.model_validate(payload)
        reordered = incoming.tasks[0].model_copy(
            update={"capability_requirements": list(reversed(reqs))}
        )
        updated = edited_model(
            previous, incoming.model_copy(update={"tasks": [reordered, incoming.tasks[1]]})
        )
        self.assertEqual(updated.item_links, [link, keep])
        revised = reordered.model_copy(update={"description": "给出反例"})
        corrected = edited_model(
            previous, incoming.model_copy(update={"tasks": [revised, incoming.tasks[1]]})
        )
        self.assertEqual(corrected.item_links, [keep])
        self.assertEqual(
            [r.id for r in corrected.tasks[0].capability_requirements], ["second", "first"]
        )
        with self.assertRaisesRegex(RequestError, "人工"):
            edited_model(
                previous,
                incoming.model_copy(
                    update={"item_links": [link.model_copy(update={"rationale": "伪造"})]}
                ),
            )

    def test_legacy_task_edit_reuses_requirement_ids_for_unmodified_text(self) -> None:
        """旧客户端没有结构化要求字段，前插一项不会挪用原有的覆盖编号。"""
        model, _ = self.assemble_with(self.nodes[1].node_id)
        old = model.tasks[0].model_copy(
            update={"completion_conditions": "说明；列式", "capability_requirements": []}
        )
        previous = model.model_copy(update={"tasks": [old]})
        payload = old.model_dump(exclude={"methods", "capability_requirements"})
        incoming = CapabilityModel.model_validate(
            {"knowledge": [], "tasks": [{**payload, "completion_conditions": "画图；列式；说明"}]}
        )
        updated = edited_model(previous, incoming)
        ids = {r.text: r.id for r in updated.tasks[0].capability_requirements}
        self.assertEqual((ids["说明"], ids["列式"]), ("R1", "R2"))
        self.assertNotIn(ids["画图"], {"R1", "R2"})

    def test_generation_reports_unpaired_knowledge_before_saving(self) -> None:
        batch = self.batch.model_dump()
        batch["knowledge"] = [
            {
                "key": "inverse",
                "name": "乘除互逆",
                "meaning": "除法是乘法的逆运算",
                "applicability": "除数不为零",
            }
        ]
        with self.assertRaisesRegex(ValueError, "缺少任务的知识键.*inverse"):
            PairedTeachingBatch.model_validate(batch)

    def test_proof_can_restore_method_owner_without_crossing_the_contents_tree(self) -> None:
        from deermind.product.materials.page_reading import PageProof, SourceFix

        def node(key: str, kind: NodeKind, parent: str) -> OutlineItem:
            return OutlineItem(key=key, parent=parent, kind=kind, text=key, pages=[1], order=1)

        page = PageOutline(
            nodes=[
                node("n1", "section", "book"),
                node("n2", "example", "n1"),
                node("n3", "example", "n1"),
                node("n4", "solution", "n3"),
            ]
        )
        proof = PageProof(fixes=[SourceFix(node="n4", parent_node="n2")])
        corrected = proof.apply(page, [])
        self.assertEqual(corrected.nodes[-1].parent, "n2")
        with self.assertRaisesRegex(ValueError, "循环"):
            PageProof(fixes=[SourceFix(node="n3", parent_node="n4")]).apply(page, [])

    def test_proof_can_attach_a_diagram_to_its_subquestion_and_report_an_unusable_suggestion(
        self,
    ) -> None:
        from deermind.product.materials.page_reading import PageProof, SourceFix

        page = PageOutline(
            nodes=[
                OutlineItem(
                    key="n1", parent="book", kind="exercise", text="画一画", pages=[3], order=1
                ),
                OutlineItem(
                    key="n2", parent="n1", kind="subquestion", text="4/7 的一半", pages=[3], order=2
                ),
                OutlineItem(key="n3", parent="n1", kind="diagram", text="左图", pages=[3], order=3),
            ]
        )
        unresolved: dict[str, str] = {}
        corrected = PageProof(
            fixes=[
                SourceFix(node="n3", parent_node="n2"),
                SourceFix(node="n2", parent_node="n9", corrected_text="4/7 的一半是多少？"),
            ]
        ).apply(page, [], unresolved)
        self.assertEqual(corrected.nodes[2].parent, "n2")
        self.assertEqual(corrected.nodes[1].parent, "n1")
        self.assertEqual(corrected.nodes[1].text, "4/7 的一半是多少？")
        self.assertEqual(set(unresolved), {"n2"})

    def test_proof_keeps_directory_structure_while_correcting_its_exercises(self) -> None:
        from deermind.product.materials.page_reading import PageProof, SourceFix

        page = PageOutline(
            nodes=[
                OutlineItem(
                    key="n1",
                    parent="book",
                    kind="section",
                    text="分数除法（二）",
                    pages=[4],
                    order=1,
                ),
                OutlineItem(
                    key="n2", parent="book", kind="group", text="填一填，说一说", pages=[4], order=2
                ),
                OutlineItem(
                    key="n3", parent="n2", kind="exercise", text="每张一份", pages=[4], order=3
                ),
            ]
        )
        proof = PageProof(
            fixes=[
                SourceFix(node="n2", parent_node="n1"),
                SourceFix(
                    node="n3", parent_node="n1", corrected_text="每 2 张一份，可以分成几份？"
                ),
            ]
        )
        corrected = proof.apply(page, [])
        self.assertEqual(corrected.nodes[1], page.nodes[1])
        self.assertEqual(corrected.nodes[2].parent, "n2")
        self.assertEqual(corrected.nodes[2].text, "每 2 张一份，可以分成几份？")

    def test_large_sections_split_at_a_chapter_boundary(self) -> None:
        sections = [self.nodes[0].model_copy(update={"node_id": uuid4()}) for _ in range(2)]
        nodes: list[ContentNode] = []
        for section in sections:
            body = self.nodes[1].model_copy(
                update={
                    "node_id": uuid4(),
                    "parent_id": section.node_id,
                    "content": {"text": "分数除法" * 800},
                }
            )
            nodes.extend([section, body])
        groups = teaching_batches(nodes)
        self.assertEqual([list(group) for group in groups], [[s.node_id] for s in sections])
        self.assertEqual([len(rows) for group in groups for rows in group.values()], [2, 2])

    def test_unit_heading_does_not_separate_review_from_three_lessons(self) -> None:
        template = self.nodes[0]
        unit = template.model_copy(update={"node_kind": "unit"})
        nodes = [unit]
        for i in range(4):
            section = template.model_copy(
                update={
                    "node_id": uuid4(),
                    "parent_id": unit.node_id,
                    "sibling_order": i + 1,
                }
            )
            body = self.nodes[1].model_copy(
                update={"node_id": uuid4(), "parent_id": section.node_id}
            )
            nodes.extend([section, body])
        second_unit = unit.model_copy(update={"node_id": uuid4(), "sibling_order": 2})
        groups = teaching_batches([*nodes, second_unit])
        self.assertEqual([len(group) for group in groups], [5, 1])
        self.assertEqual(set(groups[0]), {n.node_id for n in nodes if n.node_kind != "exercise"})
        plans = unit_plans([*nodes, second_unit])
        self.assertEqual([(p.start, p.draft, p.review) for p in plans], [(0, 1, 2), (3, 4, 5)])
        scoped = unit_plans([*nodes, second_unit], with_outline=True)
        self.assertEqual(
            [(p.start, p.evidence_end, p.draft, p.review) for p in scoped],
            [(0, 1, 2, 3), (4, 5, 6, 7)],
        )
        self.assertEqual(set(plans[0].chapters()), set(groups[0]))

    def test_review_must_supply_replacement_only_when_revising(self) -> None:
        with self.assertRaisesRegex(ValueError, "完整替代稿"):
            UnitReview(decision="revise", reasons=["缺少识别数量关系的能力"], replacement=None)
        self.assertIsNone(UnitReview(decision="accept", reasons=[], replacement=None).replacement)

    def test_unit_draft_restores_original_ids_without_guessing(self) -> None:
        original = {v: k for k, v in node_labels(self.nodes).items()}
        draft = UnitDraft.model_validate(
            {"tasks": [], "reuse": [{"task_key": "prior", "source_nodes": ["n2"]}], "gaps": []}
        )
        self.assertEqual(draft.resolve(original).reuse[0].source_nodes, [self.nodes[1].node_id])
        with self.assertRaisesRegex(ValueError, "不存在的原文位置"):
            draft.resolve({"n1": self.nodes[0].node_id})

    def setUp(self) -> None:
        def node(
            parent: UUID | None = None, kind: NodeKind = "section", label: str = ""
        ) -> ContentNode:
            return ContentNode(
                node_id=uuid4(),
                parent_id=parent,
                node_kind=kind,
                sibling_order=1,
                content={"text": label},
                covered_page_ids=[],
            )

        chapter = node()
        exercise = node(chapter.node_id, "exercise", "本章练习")
        solution = node(exercise.node_id, "solution", "本章解法")
        foreign = node(uuid4(), "exercise", "其他章节的填空")
        self.nodes = [chapter, exercise, solution, foreign]
        self.edition = uuid4()
        self.batch = TeachingModelBatch.model_validate(
            dict(
                knowledge=[],
                gaps=[
                    dict(
                        title="原有缺口",
                        detail="题目缺少教材答案",
                        kind="item",
                        node_ids=[exercise.node_id],
                        task_keys=["solve"],
                    )
                ],
                tasks=[
                    dict(
                        key="solve",
                        name="练习",
                        chapter_id=chapter.node_id,
                        task_type="knowledge_application",
                        knowledge_key=None,
                        source_nodes=[],
                        description="求解",
                        expected_output="结果",
                        completion_conditions="算对",
                        prerequisites=[],
                    )
                ],
            )
        )

    def assemble_with(self, *sources: UUID) -> tuple[TeachingModel, list[TeachingReview]]:
        task = self.batch.tasks[0].model_copy(update={"source_nodes": list(sources)})
        return assemble_teaching_draft(
            self.edition, [self.batch.model_copy(update={"tasks": [task]})], self.nodes
        )

    def test_each_knowledge_has_one_direct_task_independent_of_teaching_use(self) -> None:
        """理解任务直接考查知识，其他任务的教学运用不能替代直接考查。"""
        source = self.nodes[1].node_id
        batch = PairedTeachingBatch.model_validate(
            {
                "knowledge": [
                    {
                        "key": "k",
                        "name": "份数",
                        "meaning": "总量除以每份量",
                        "applicability": "同单位",
                    }
                ],
                "tasks": [
                    {
                        **self.batch.tasks[0].model_dump(),
                        "task_type": "knowledge_understanding",
                        "knowledge_key": "k",
                        "key": key,
                        "name": name,
                        "description": name,
                        "source_nodes": [source],
                        "assessment_requirements": {
                            "understanding": None,
                            "transfer_constraint": None,
                        },
                    }
                    for key, name in (("explain", "解释份数"), ("solve", "求出份数"))
                ],
                "gaps": [],
            }
        )
        with self.assertRaisesRegex(RequestError, "重复直接考查"):
            assemble_teaching_draft(self.edition, [batch], self.nodes)
        single = batch.model_copy(update={"tasks": batch.tasks[:1]})
        model, reviews = assemble_teaching_draft(self.edition, [single], self.nodes)
        self.assertFalse(reviews)
        entries, members, _ = build_teaching(self.edition, model, self.nodes)
        self.assertEqual(len(members), 2)
        self.assertEqual(entries[0].knowledge, [members[0][0]])
        validate_teaching_members(members)
        with self.assertRaisesRegex(RequestError, "本版"):
            validate_teaching_members(members[1:])
        with self.assertRaisesRegex(RequestError, "知识任务"):
            validate_teaching_members(members[:1])
        # 用不同任务身份引用相同知识，防止仅检查任务标识或使用集合去重。
        _, other, _ = build_teaching(
            self.edition,
            model.model_copy(
                update={"tasks": [model.tasks[0].model_copy(update={"key": "other"})]}
            ),
            self.nodes,
        )
        with self.assertRaisesRegex(RequestError, "重复直接考查"):
            validate_teaching_members([*members, other[-1]])
        teaching = TeachingKnowledge(knowledge_key="k", reason="课堂示范", source_nodes=[source])
        related = self.batch.tasks[0].model_copy(
            update={"key": "apply", "source_nodes": [source], "related_knowledge": [teaching]}
        )
        merged = TeachingModel.model_validate(
            {"knowledge": model.knowledge, "tasks": [*model.tasks, related.model_dump()]}
        )
        catalog, published, _ = build_teaching(self.edition, merged, self.nodes)
        validate_teaching_members(published)
        self.assertFalse(catalog[-1].knowledge)
        self.assertEqual(catalog[-1].related_knowledge, catalog[0].knowledge)
        self.assertEqual([r.kind for r in references(published[-1][1])], ["task_related_knowledge"])
        with self.assertRaisesRegex(RequestError, "知识任务"):
            validate_teaching_members([published[0], published[-1]])
        # 两类任务可互为教学准备，但不能形成闭环。
        direct, application = merged.tasks
        after_use = direct.model_copy(
            update={
                "prerequisites": [
                    TeachingDependency(
                        task_key=application.key, reason="先试算", source_nodes=[source]
                    )
                ]
            }
        )
        reverse = application.model_copy(
            update={
                "prerequisites": [
                    TeachingDependency(task_key=direct.key, reason="先理解", source_nodes=[source])
                ]
            }
        )
        for pair, first in [([after_use, application], application), ([direct, reverse], direct)]:
            rows, definitions, _ = build_teaching(
                self.edition, merged.model_copy(update={"tasks": pair}), self.nodes
            )
            self.assertEqual(rows[0].task_key, first.key)
            validate_teaching_members(definitions)
        with self.assertRaisesRegex(RequestError, "循环"):
            validate_model(merged.model_copy(update={"tasks": [after_use, reverse]}), self.nodes)
        for bad in (
            [teaching, teaching],
            [teaching.model_copy(update={"knowledge_key": "unknown"})],
            [teaching.model_copy(update={"source_nodes": [uuid4()]})],
        ):
            changed = merged.tasks[-1].model_copy(update={"related_knowledge": bad})
            with self.assertRaises(RequestError):
                build_teaching(
                    self.edition,
                    merged.model_copy(update={"tasks": [*model.tasks, changed]}),
                    self.nodes,
                )
        with self.assertRaisesRegex(RequestError, "直接考查"):
            validate_model(
                model.model_copy(
                    update={
                        "tasks": [
                            model.tasks[0].model_copy(update={"related_knowledge": [teaching]})
                        ]
                    }
                ),
                self.nodes,
            )

        validate_model(model.model_copy(update={"tasks": model.tasks[:1]}), self.nodes)
        with self.assertRaisesRegex(RequestError, "知识任务"):
            validate_model(model.model_copy(update={"tasks": []}), self.nodes)

    def test_valid_nested_sources_and_duplicates(self) -> None:
        _, exercise, solution, _ = self.nodes
        model, issues = self.assemble_with(solution.node_id, exercise.node_id, solution.node_id)
        self.assertEqual(model.tasks[0].source_nodes, [solution.node_id, exercise.node_id])
        self.assertEqual(len(issues), 1)
        self.assertEqual(issues[0].kind, "item")
        self.assertEqual(issues[0].node_ids, [exercise.node_id])
        self.assertEqual(issues[0].task_keys, ["solve"])
        build_teaching(uuid4(), model, self.nodes)

    def test_mixed_sources_retain_valid_and_flag_unknown_and_foreign(self) -> None:
        _, exercise, _, foreign = self.nodes
        missing = uuid4()
        model, issues = self.assemble_with(foreign.node_id, exercise.node_id, missing)
        self.assertEqual(model.tasks[0].source_nodes, [exercise.node_id])
        self.assertIn("其他章节的填空", issues[1].detail)
        self.assertIn(str(missing), issues[1].detail)
        self.assertIn(foreign.node_id, issues[1].node_ids)
        self.assertNotIn(missing, issues[1].node_ids)
        self.assertEqual(issues[1].task_keys, ["solve"])

    def test_unseen_gap_references_cannot_pass_as_an_item_or_note(self) -> None:
        """其他批次的原文或不存在的任务键不能成为跳过模型核对的依据。"""
        gap = self.batch.gaps[0].model_copy(
            update={"node_ids": [self.nodes[3].node_id], "task_keys": ["unknown"]}
        )
        self.batch = self.batch.model_copy(update={"gaps": [gap]})
        _, reviews = self.assemble_with(self.nodes[1].node_id)
        self.assertEqual(len(reviews), 1)
        self.assertEqual(reviews[0].kind, "model")
        self.assertEqual(reviews[0].node_ids, [])
        self.assertEqual(reviews[0].task_keys, [])
        self.assertIn(gap.detail, reviews[0].detail)

    def test_resume_previous_batch_with_text_gaps(self) -> None:
        """已受理且保存候选的旧生成可以直接恢复。"""
        data = self.batch.model_dump(mode="json")
        self.batch = TeachingModelBatch.from_saved({**data, "gaps": ["原始说明"]})
        _, reviews = self.assemble_with(self.nodes[1].node_id)
        self.assertEqual(reviews[0].detail, "原始说明")
        self.assertEqual(reviews[0].kind, "model")
        self.assertEqual(reviews[0].node_ids, [])

    def test_empty_or_wholly_unverified_task_requires_repair_before_publication(self) -> None:
        for sources in ([], [uuid4()]):
            with self.subTest(sources=sources):
                model, issues = self.assemble_with(*sources)
                self.assertEqual(model.tasks[0].source_nodes, [])
                self.assertEqual(len(issues), 2)
                with self.assertRaises(RequestError):
                    build_teaching(uuid4(), model, self.nodes)

    def test_cross_batch_dependencies_keep_only_valid_edges_and_report_the_rest(self) -> None:
        original = self.batch.tasks[0]
        base_task = original.model_copy(
            update={
                "key": "base",
                "description": "辨认单位量",
                "source_nodes": [self.nodes[1].node_id],
            }
        )
        task = original.model_copy(
            update={
                "source_nodes": [self.nodes[1].node_id],
                "prerequisites": [
                    TeachingDependency(task_key=key, reason="需先掌握")
                    for key in ("base", "base", "solve", "unknown")
                ],
            }
        )
        model, issues = assemble_teaching_draft(
            self.edition,
            [
                self.batch.model_copy(update={"tasks": [task]}),
                self.batch.model_copy(update={"tasks": [base_task], "gaps": []}),
            ],
            self.nodes,
        )
        self.assertEqual([d.task_key for d in model.tasks[0].prerequisites], ["base"])
        self.assertEqual(len(issues), 5)  # 三项无效先修、同名任务与原有缺口。
        build_teaching(uuid4(), model, self.nodes)

    def test_later_section_reuses_task_without_creating_a_second_definition(self) -> None:
        _, exercise, _, _ = self.nodes
        chapter = self.nodes[0].model_copy(update={"node_id": uuid4()})
        later = exercise.model_copy(update={"node_id": uuid4(), "parent_id": chapter.node_id})
        original = self.batch.tasks[0].model_copy(update={"source_nodes": [exercise.node_id]})
        follow = TeachingModelBatch(
            knowledge=[],
            tasks=[],
            gaps=[],
            reuse=[TeachingReuse(task_key=original.key, source_nodes=[later.node_id])],
        )
        nodes = [*self.nodes, chapter, later]
        model, _ = assemble_teaching_draft(
            self.edition, [self.batch.model_copy(update={"tasks": [original]}), follow], nodes
        )
        self.assertEqual(model.tasks[0].reuse_nodes, [later.node_id])
        entries, members, _ = build_teaching(uuid4(), model, nodes)
        self.assertEqual(len(members), 1)
        self.assertEqual(entries[0].task_ref, entries[1].task_ref)

    def test_reuse_keeps_group_instruction_only_with_its_own_exercise(self) -> None:
        """同一节中其他栏目的正文不能为孤立的栏目标题作证。"""
        section, exercise, _, _ = self.nodes
        later = section.model_copy(update={"node_id": uuid4()})
        group = exercise.model_copy(
            update={
                "node_id": uuid4(),
                "parent_id": later.node_id,
                "node_kind": "group",
                "content": {"text": "算一算，说一说。"},
            }
        )
        inside = exercise.model_copy(update={"node_id": uuid4(), "parent_id": group.node_id})
        outside = exercise.model_copy(update={"node_id": uuid4(), "parent_id": later.node_id})
        nodes = [*self.nodes, later, group, inside, outside]
        model, _ = self.assemble_with(exercise.node_id)

        def check(*ids: UUID) -> list[UUID]:
            task = model.tasks[0].model_copy(update={"reuse_nodes": list(ids)})
            entries, _, _ = build_teaching(
                self.edition, model.model_copy(update={"tasks": [task]}), nodes
            )
            return entries[1].source_nodes

        self.assertEqual(check(group.node_id, inside.node_id), [group.node_id, inside.node_id])
        self.assertEqual(check(inside.node_id, group.node_id), [inside.node_id, group.node_id])
        for refs in (
            [group.node_id],
            [group.node_id, outside.node_id],
            [later.node_id, inside.node_id],
        ):
            with self.assertRaisesRegex(RequestError, "复用正文"):
                check(*refs)

    def test_inconsistent_batch_graph_or_unknown_chapter_fails(self) -> None:
        with self.assertRaises(RequestError):
            assemble_teaching_draft(self.edition, [self.batch, self.batch], self.nodes)
        self.batch = self.batch.model_copy(
            update={"tasks": [self.batch.tasks[0].model_copy(update={"chapter_id": uuid4()})]}
        )
        with self.assertRaises(RequestError):
            self.assemble_with()
        with self.assertRaises(RequestError):
            assemble_teaching_draft(self.edition, [], self.nodes)

    def test_legacy_reviews_have_edition_scoped_keys_and_audit_individual_decisions(self) -> None:
        """历史文本缺少绑定，保守阻塞模型。单项决定和重开均保留原文及其他条目。"""
        issues = ["相同说明", "相同说明"]
        reviews = legacy_reviews(self.edition, issues)
        self.assertEqual(reviews, legacy_reviews(self.edition, issues))
        self.assertNotEqual(reviews[0].key, reviews[1].key)
        self.assertNotEqual(reviews[0].key, legacy_reviews(uuid4(), issues)[0].key)
        self.assertEqual(reviews[0].kind, "model")
        self.assertEqual(reviews[0].task_keys, [])
        now = datetime.now(UTC)
        key = reviews[1].key
        for wrong_key, reason in (("foreign", "核对"), (key, " ")):
            with self.assertRaises(RequestError):
                decide_review(reviews, wrong_key, "kept", reason, "admin", now)
        closed = decide_review(reviews, key, "kept", "已回查原文", "admin", now)
        self.assertEqual(closed[0], reviews[0])
        self.assertEqual(closed[1].resolution, "kept")
        self.assertEqual(closed[1].detail, reviews[1].detail)
        self.assertEqual(closed[1].reviewed_at, now)
        self.assertEqual(closed[1].reviewed_by, "admin")
        self.assertEqual(closed[1].reason, "已回查原文")
        with self.assertRaises(RequestError):
            decide_review(closed, key, "resolved", "另一决定", "admin", now)
        reopened = decide_review(closed, key, "reopen", "需要再确认", "admin2", now)
        self.assertIsNone(reopened[1].resolution)
        self.assertEqual(reopened[1].reason, "需要再确认")
        self.assertEqual(reopened[1].reviewed_by, "admin2")


class ReviewCommandTest(unittest.IsolatedAsyncioTestCase):
    """从版本写入口验证单项决定、修订锁、发布约束和复制边界。"""

    def setUp(self) -> None:
        self.db = AsyncMock()
        self.db.execute.return_value = Mock()
        materials = MagicMock()
        materials.engine.begin.return_value.__aenter__.return_value = self.db
        materials.read_import = AsyncMock()
        materials.domain.check_draft_item_links = AsyncMock()
        materials.administrator.return_value = uuid4()
        self.service = MaterialEditions(materials)
        self.identity = uuid4()
        self.book = uuid4()
        self.notes = legacy_reviews(self.identity, ["核对知识", "核对原题"])
        self.notes[1] = self.notes[1].model_copy(update={"kind": "item"})
        self.value = Edition(
            edition_id=self.identity,
            textbook_id=self.book,
            kind="extraction",
            number=1,
            tree_id=uuid4(),
            status="draft",
            revision=3,
            created_at=datetime.now(UTC),
            pages=[],
            nodes=[],
            entries=[],
            issues=["核对知识", "核对原题"],
            reviews=self.notes,
            teaching=TeachingModel(knowledge=[], tasks=[]),
        )
        self.read = self.enterContext(patch("deermind.product.materials.editions.read_edition"))
        self.read.return_value = self.value
        self.claim = self.enterContext(patch("deermind.product.materials.editions.claim_request"))
        self.claim.return_value = Mock(result_ref=None, request_ref=uuid4())
        self.enterContext(patch("deermind.product.materials.editions.complete_request"))
        self.persist = self.enterContext(patch.object(self.service, "persist"))
        self.cmd = EditionCommand(
            request_id="one",
            action="review_teaching",
            review_key=self.notes[0].key,
            decision="resolved",
            reason="删去无教材依据的知识与任务",
            revision=3,
            teaching=CapabilityModel(knowledge=[], tasks=[]),
        )

    async def test_student_binding_is_checked_before_reading_a_different_edition(self) -> None:
        connection = MagicMock()
        connection.return_value.__aenter__.return_value = self.db
        self.enterContext(patch.object(self.service.engine, "connect", connection))
        self.db.scalar.return_value = self.identity
        with self.assertRaisesRegex(RequestError, "采用的版本"):
            await self.service.for_target(self.book, uuid4(), 1, uuid4(), set())
        self.read.assert_not_awaited()
        self.db.scalar.return_value = None
        self.assertIsNone(
            await self.service.for_target(self.book, uuid4(), 1, self.identity, set())
        )
        self.read.assert_not_awaited()

    async def test_review_and_model_edit_persist_and_complete_together(self) -> None:
        """模型校验失败时不能先写完成；修正后的模型和核对项共用一个事件。"""
        original = TeachingModel.model_validate(
            {
                "knowledge": [
                    {"key": "k", "name": "原知识", "meaning": "含义", "applicability": "条件"}
                ],
                "tasks": [
                    {
                        "key": "master-k",
                        "name": "原任务",
                        "task_type": "knowledge_understanding",
                        "knowledge_key": "k",
                        "chapter_id": uuid4(),
                        "source_nodes": [],
                        "description": "目标",
                        "expected_output": "作品",
                        "completion_conditions": "要求",
                    }
                ],
            }
        )
        self.read.return_value = self.value.model_copy(update={"teaching": original})
        bad = self.cmd.model_copy(
            update={
                "teaching": CapabilityModel.model_validate(
                    {
                        "knowledge": [
                            {
                                "key": "k",
                                "name": "原知识",
                                "meaning": "含义",
                                "applicability": "条件",
                            }
                        ],
                        "tasks": [],
                    }
                )
            }
        )
        with self.assertRaisesRegex(RequestError, "知识任务"):
            await self.service.command(Mock(), self.book, self.identity, bad)
        self.persist.assert_not_awaited()
        info = await self.service.command(Mock(), self.book, self.identity, self.cmd)
        self.assertEqual(info.revision, 4)
        self.persist.assert_awaited_once()
        call = self.persist.await_args
        assert call is not None
        saved: Edition = call.args[2]
        self.assertEqual(saved.teaching, TeachingModel(knowledge=[], tasks=[]))
        self.assertEqual(saved.issues, self.value.issues)
        self.assertEqual(saved.reviews[0].resolution, "resolved")
        self.assertEqual(saved.reviews[0].allowed_actions, ["reopen"])
        self.assertEqual(
            saved.reviews[1],
            self.notes[1].model_copy(update={"allowed_actions": ["resolved", "kept"]}),
        )

    async def test_command_rejects_published_stale_and_untargeted(self) -> None:
        """未选核对项、旧修订和已发布版本均不能写入处理决定。"""
        for version, cmd in (
            (self.value, self.cmd.model_copy(update={"review_key": None})),
            (self.value, self.cmd.model_copy(update={"revision": 1})),
            (self.value.model_copy(update={"status": "published"}), self.cmd),
        ):
            self.read.return_value = version
            with self.assertRaises(RequestError):
                await self.service.command(Mock(), self.book, self.identity, cmd)
            self.persist.assert_not_awaited()

    async def test_publish_preserves_other_checks_after_last_model_review(self) -> None:
        """仅未处理的模型事项拦截核对关口；继续执行的发布仍会检验教学任务。"""
        publish = EditionCommand(request_id="publish", action="publish", revision=3)
        with self.assertRaises(RequestError) as blocked:
            await self.service.command(Mock(), self.book, self.identity, publish)
        self.assertEqual(blocked.exception.code, "incomplete")
        reviewed = decide_review(
            self.notes, self.notes[0].key, "kept", "核实", "admin", datetime.now(UTC)
        )
        tree = self.value.model_copy(update={"kind": "tree", "status": "published"})
        self.read.side_effect = [self.value.model_copy(update={"reviews": reviewed}), tree]
        with self.assertRaisesRegex(RequestError, "添加教学任务"):
            await self.service.command(Mock(), self.book, self.identity, publish)
        self.persist.assert_not_awaited()

    async def test_publishing_a_tree_collects_its_exercise_in_the_same_course(self) -> None:
        """从正式发布入口通过领域门面，把教材例题写入相同课程、事务及请求。"""
        page = BookPage(
            page_id=uuid4(), source_id=uuid4(), file_id=uuid4(), name="合成页", index=1, printed="1"
        )
        question = OutlineItem(
            key="q", parent="book", kind="exercise", text="计算 1 + 2。", pages=[1], order=1
        )
        nodes, pages = assemble(self.identity, [page], [OutlineBatch(nodes=[question])])
        self.read.return_value = self.value.model_copy(
            update={
                "kind": "tree",
                "tree_id": None,
                "nodes": nodes,
                "pages": pages,
                "issues": [],
                "reviews": [],
            }
        )
        course = uuid4()
        self.db.execute.return_value.one_or_none.return_value = Mock(course_id=course)
        sources = AsyncMock()
        sources.tree_nodes.return_value = nodes
        sources.domain.return_value = uuid4()
        domain = DomainDefinitions(Mock(), Mock(), Mock(), Mock(), AsyncMock(), sources)
        publish = EditionCommand(request_id="valid-tree", action="publish", revision=3)
        with (
            patch.object(self.service.materials, "domain", domain),
            patch.object(domain.bank, "textbook_entries", return_value={}),
            patch.object(domain.bank, "append", new_callable=AsyncMock) as append,
        ):
            info = await self.service.command(Mock(), self.book, self.identity, publish)
        self.assertEqual((info.status, info.revision), ("published", 4))
        sources.tree_nodes.assert_awaited_once_with(self.db, course, self.identity)
        append.assert_awaited_once()
        call = append.await_args
        assert call is not None
        db, request, change = call.args
        self.assertIs(db, self.db)
        self.assertEqual(request, self.claim.return_value.request_ref)
        self.assertEqual(
            (change.course_id, change.action, change.selected_version), (course, "create", None)
        )
        self.assertEqual(change.content.statement, "计算 1 + 2。")
        self.assertEqual(change.content.source.tree_id, self.identity)

    async def test_tree_publication_collects_items_before_completing_receipt(self) -> None:
        """题库收录故障沿原发布事务传播，避免只发布教材却留下空题库。"""
        self.read.return_value = self.value.model_copy(
            update={"kind": "tree", "tree_id": None, "issues": [], "reviews": []}
        )
        publish = EditionCommand(request_id="publish-tree", action="publish", revision=3)
        collect = AsyncMock(side_effect=RuntimeError("收录失败"))
        with (
            patch("deermind.product.materials.editions.validate_tree"),
            patch.object(self.service.materials.domain, "collect_textbook_items", collect),
            patch("deermind.product.materials.editions.complete_request") as complete,
            self.assertRaisesRegex(RuntimeError, "收录失败"),
        ):
            await self.service.command(Mock(), self.book, self.identity, publish)
        self.persist.assert_awaited_once()
        collect.assert_awaited_once()
        call = collect.await_args
        assert call is not None
        self.assertIs(call.args[0], self.db)
        self.assertEqual(call.args[-1], self.identity)
        complete.assert_not_awaited()

    async def test_copy_carries_only_open_items_with_new_keys(self) -> None:
        """已核对结论仍归原版；新稿继承未处理事项并分配本版身份。"""
        reviews = decide_review(
            self.notes, self.notes[0].key, "kept", "核实", "admin", datetime.now(UTC)
        )
        published = self.value.model_copy(update={"status": "published", "reviews": reviews})
        self.db.scalar.return_value = 2
        result = await new_draft(self.db, published, uuid4(), base=self.identity)
        self.assertEqual(result.issues, [])
        self.assertEqual(len(result.reviews), 1)
        self.assertNotEqual(result.reviews[0].key, self.notes[1].key)
        self.assertEqual(result.reviews[0].detail, self.notes[1].detail)

    async def test_same_receipt_returns_original_revision_without_writing_again(self) -> None:
        """同一处理请求重试返回原收据修订，即使当前草稿已继续编辑。"""
        self.claim.return_value.result_ref = Mock(id=str(self.identity), revision=4)
        row = self.value.model_dump(
            include={
                "edition_id",
                "textbook_id",
                "kind",
                "number",
                "tree_id",
                "status",
                "revision",
                "created_at",
            }
        )
        self.db.execute.return_value.mappings.return_value.one.return_value = {
            **row,
            "revision": 6,
        }
        info = await self.service.command(Mock(), self.book, self.identity, self.cmd)
        self.assertEqual(info.revision, 4)
        self.read.assert_not_awaited()
        self.persist.assert_not_awaited()

    async def test_snapshot_preserves_raw_and_structured_issues_across_read(self) -> None:
        """既存或重放得到的投影均可读取，结构化事实优先于历史说明。"""
        reviews = decide_review(
            self.notes, self.notes[0].key, "kept", "人工依据", "admin", datetime.now(UTC)
        )
        await write_snapshot(self.db, self.value.model_copy(update={"reviews": reviews}), uuid4())
        call = self.db.execute.await_args
        assert call is not None
        row = json.loads(call.args[1]["data"])
        snapshot = Mock()
        snapshot.mappings.return_value.one_or_none.return_value = row
        nodes = Mock()
        nodes.mappings.return_value = []
        self.db.execute.side_effect = [snapshot, nodes, snapshot, nodes]
        reread = await read_edition(self.db, self.book, self.identity)
        self.assertEqual(reread.issues, self.value.issues)
        self.assertEqual(
            reread.reviews,
            [
                reviews[0].model_copy(update={"allowed_actions": ["reopen"]}),
                reviews[1].model_copy(update={"allowed_actions": ["resolved", "kept"]}),
            ],
        )
        del row["pending"]["reviews"]
        old = await read_edition(self.db, self.book, self.identity)
        self.assertEqual(
            old.reviews,
            [
                item.model_copy(update={"allowed_actions": ["resolved", "kept"]})
                for item in legacy_reviews(self.identity, self.value.issues)
            ],
        )


class BookTreeTest(unittest.TestCase):
    def setUp(self) -> None:
        self.edition = uuid4()
        source = uuid4()
        self.pages = [
            BookPage(
                page_id=uuid4(),
                source_id=source,
                file_id=source,
                name="book.pdf",
                index=i,
                printed=None,
            )
            for i in (1, 2)
        ]
        self.items = [
            OutlineItem(key="section", parent="book", kind="section", text="", pages=[1], order=1),
            OutlineItem(
                key="q", parent="section", kind="exercise", text="行驶多远？", pages=[1], order=1
            ),
            OutlineItem(
                key="method", parent="q", kind="solution", text="速度乘时间", pages=[2], order=1
            ),
        ]

    def test_cross_page_parent_and_single_page_solution(self) -> None:
        nodes, pages = assemble(
            self.edition, self.pages, [OutlineBatch(nodes=self.items, printed_pages={"2": "50"})]
        )
        question = next(n for n in nodes if n.node_kind == "exercise")
        solution = next(n for n in nodes if n.node_kind == "solution")
        self.assertEqual(question.covered_page_ids, [p.page_id for p in pages])
        self.assertEqual(solution.parent_id, question.node_id)
        self.assertEqual(solution.covered_page_ids, [pages[1].page_id])
        self.assertEqual(pages[1].printed, "50")
        self.assertIsNone(pages[0].printed)

    def test_source_clip_is_scoped_to_the_node_and_cannot_change_its_text(self) -> None:
        self.items[-1] = self.items[-1].model_copy(update={"short_title": "用速度求路程"})
        nodes, pages = assemble(self.edition, self.pages, [OutlineBatch(nodes=self.items)])
        method = next(n for n in nodes if n.node_kind == "solution")
        assert method.content
        self.assertEqual(method.content["short_title"], "用速度求路程")
        clip: dict[str, JsonValue] = {"page_id": str(pages[1].page_id), "box": [0, 150, 900, 400]}
        method.content["source_clip"] = clip
        validate_tree(nodes, pages)
        corrected = self.items[-1].model_copy(
            update={"key": str(method.node_id), "parent": str(method.parent_id)}
        )
        kept, _ = assemble(self.edition, pages, [OutlineBatch(nodes=[corrected])], nodes)
        self.assertEqual(
            next(n.content for n in kept if n.node_id == method.node_id), method.content
        )
        invalid_clips: list[dict[str, JsonValue]] = [
            {**clip, "page_id": str(pages[0].page_id)},
            {**clip, "box": [0, 0, 1001, 200]},
            {**clip, "box": [400, 0, 200, 200]},
            {**clip, "box": [False, 0, 900, 200]},
        ]
        for invalid_clip in invalid_clips:
            method.content["source_clip"] = invalid_clip
            with self.assertRaisesRegex(ValueError, "原图选区"):
                validate_tree(nodes, pages)

    def test_two_batches_can_restart_sibling_order_on_a_later_page(self) -> None:
        later = self.items[1].model_copy(update={"key": "next", "text": "练一练", "pages": [2]})
        nodes, _ = assemble(
            self.edition, self.pages, [OutlineBatch(nodes=self.items), OutlineBatch(nodes=[later])]
        )
        exercises = sorted(
            (n for n in nodes if n.node_kind == "exercise"), key=lambda n: n.sibling_order
        )
        self.assertEqual(
            [n.content for n in exercises], [{"text": "行驶多远？"}, {"text": "练一练"}]
        )
        self.assertEqual([n.sibling_order for n in exercises], [1, 2])

    def test_reviewed_questions_keep_their_own_images_and_methods(self) -> None:
        from deermind.product.materials.page_reading import (
            Excerpt,
            PageReading,
            ReadingBlock,
            WorkedSolution,
        )

        page = PageReading(
            printed_page="12",
            blocks=[
                ReadingBlock(kind="section", text="观察长度"),
                ReadingBlock(
                    kind="example",
                    text="量一量",
                    subquestions=[
                        Excerpt(text="左图", source_box=[10, 20, 120, 150]),
                        Excerpt(text="右图", source_box=[200, 20, 320, 150]),
                    ],
                    solutions=[WorkedSolution(text="用尺测量")],
                ),
                ReadingBlock(kind="exercise", text="自己试一试"),
            ],
        )
        edition = join_outline_pages([page.outline(1)])[0]
        heading, example, left, right, method, exercise = edition.nodes
        self.assertEqual([left.parent, right.parent, method.parent], [example.key] * 3)
        self.assertEqual([example.parent, exercise.parent], [heading.key] * 2)
        self.assertEqual(left.source_box, [10, 20, 120, 150])
        self.assertEqual(right.source_box, [200, 20, 320, 150])
        self.assertEqual(edition.printed_pages, {"1": "12"})

    def test_review_can_read_a_complete_object_with_repeated_closers_only(self) -> None:
        from deermind.infrastructure.ai.models import single_output_object

        self.assertEqual(single_output_object('{"rows": []} ]}'), '{"rows": []}')
        for broken in ('{"rows": [', '{} {"extra":1}', '{"rows":[]} ignored', "[]]}"):
            self.assertEqual(single_output_object(broken), broken)

    def test_page_proof_preserves_unaffected_nodes_and_rejects_unbound_fixes(self) -> None:
        from deermind.product.materials.page_reading import PageProof, SourceFix

        page = PageOutline(
            nodes=[
                self.items[1].model_copy(update={"key": "n1", "parent": "book"}),
                self.items[2].model_copy(update={"key": "n2", "parent": "n1"}),
            ]
        )
        proof = PageProof(fixes=[SourceFix(node="n2", missing_source_text="图示长度 5 厘米。")])
        result = proof.apply(page, [])
        self.assertEqual(result.nodes[0], page.nodes[0])
        self.assertTrue(result.nodes[1].text.endswith("图示长度 5 厘米。"))
        self.assertEqual(proof.apply(result, []), result)
        with self.assertRaisesRegex(ValueError, "不存在"):
            PageProof(fixes=[SourceFix(node="n3")]).apply(page, [])

    def test_blank_answer_line_is_preserved_but_cannot_be_a_worked_method(self) -> None:
        from deermind.product.materials.page_reading import (
            PageReading,
            ReadingBlock,
            WorkedSolution,
        )

        reading = PageReading(
            printed_page=None,
            blocks=[
                ReadingBlock(
                    kind="example",
                    text="还剩多少本？",
                    solutions=[
                        WorkedSolution(text="9−4=5（本）"),
                        WorkedSolution(text="答：＿＿＿＿＿。"),
                    ],
                )
            ],
        )
        example, method, blank = reading.outline(1).nodes
        self.assertEqual((method.kind, blank.kind), ("solution", "paragraph"))
        self.assertEqual((blank.parent, blank.text), (example.key, "答：＿＿＿＿＿。"))

    def test_proof_keeps_visual_tasks_and_drops_redundant_arithmetic_thumbnails(self) -> None:
        from deermind.product.materials.page_reading import PageProof, SourceFix

        def row(key: str, parent: str, kind: str, text: str) -> OutlineItem:
            return self.items[1].model_copy(
                update={
                    "key": key,
                    "parent": parent,
                    "kind": kind,
                    "text": text,
                    "source_box": [20, 30, 400, 180],
                }
            )

        page = PageOutline(
            nodes=[
                row("n1", "book", "exercise", "2. 算一算。"),
                row("n2", "n1", "subquestion", "7/12 ÷ 3"),
                row("n3", "book", "exercise", "根据下图，计算并画出结果。"),
                row("n4", "n3", "subquestion", "7/12 ÷ 3"),
                row("n5", "book", "example", "图中标注：甲车\n甲车说：“甲车每小时行42千米。”"),
            ]
        )
        result = PageProof(
            fixes=[
                SourceFix(
                    node="n5", missing_source_text="图中标注：甲车；甲车说：“甲车每小时行42千米。”"
                )
            ]
        ).apply(page, [])
        self.assertIsNone(result.nodes[1].source_box)
        self.assertEqual(result.nodes[1].text, page.nodes[1].text)
        self.assertEqual(result.nodes[3:], page.nodes[3:])

    def test_matching_stem_retains_numeric_labels_but_keeps_other_questions_separate(self) -> None:
        from deermind.product.materials.page_reading import reconcile_page_readings

        stem = "观察图中长方形，计算这个花园的面积。"
        row = self.items[1].model_copy(
            update={"key": "n1", "parent": "book", "kind": "exercise", "text": stem}
        )
        first = PageOutline(
            nodes=[row.model_copy(update={"text": stem + "图中标注：宽12米，长16米。"})]
        )
        other = row.model_copy(update={"key": "n2", "text": "画一个圆并标出圆心。"})
        result = reconcile_page_readings(PageOutline(nodes=[row, other]), first)
        self.assertIn("宽12米", result.nodes[0].text)
        self.assertEqual(result.nodes[1], other)

    def test_solution_keeps_same_row_diagram_between_caption_and_equation(self) -> None:
        from deermind.product.materials.page_reading import reconcile_page_readings

        question = self.items[1].model_copy(
            update={"key": "p", "parent": "book", "kind": "example"}
        )
        method = question.model_copy(
            update={
                "key": "m",
                "parent": "p",
                "kind": "solution",
                "text": "3 × 5 = 15",
                "source_box": [640, 320, 920, 410],
            }
        )
        caption = method.model_copy(
            update={
                "key": "c",
                "kind": "paragraph",
                "text": "先画图看一看。",
                "source_box": [74, 302, 295, 415],
            }
        )
        original = method.model_copy(
            update={"text": "图示有三组，算式 3×5=15。", "source_box": [70, 294, 920, 420]}
        )
        result = reconcile_page_readings(
            PageOutline(nodes=[question, caption, method]), PageOutline(nodes=[question, original])
        )
        self.assertEqual(result.nodes[2].source_box, [295, 294, 920, 420])
        self.assertEqual(result.nodes[1], caption)

    def test_numbered_unit_review_and_worked_calculation(self) -> None:
        from deermind.product.materials.page_reading import (
            CountingLabel,
            PageReading,
            ReadingBlock,
            WorkedSolution,
        )

        reading = PageReading(
            printed_page="20",
            blocks=[
                ReadingBlock(kind="unit", text="本章小结", continues="previous_group"),
                ReadingBlock(kind="section", text="想一想"),
                ReadingBlock(
                    kind="example",
                    text="每份有多少？",
                    counted_labels=[CountingLabel(count=3, unit_value="0.01")],
                    solutions=[
                        WorkedSolution(text="算式为9÷3=3。", role="preparatory_explanation")
                    ],
                ),
            ],
        )
        review, column, example, solution = reading.outline(3, prior_unit="第二单元 小数").nodes
        self.assertEqual((review.kind, review.parent, column.kind), ("section", "book", "group"))
        self.assertEqual(example.parent, column.key)
        self.assertIn("3个0.01", example.text)
        self.assertEqual(solution.kind, "solution")

    def test_example_crop_ends_before_its_worked_answer(self) -> None:
        from deermind.product.materials.page_reading import (
            PageReading,
            ReadingBlock,
            WorkedSolution,
        )

        page = PageReading(
            printed_page="12",
            blocks=[
                ReadingBlock(
                    kind="example",
                    text="观察两幅图并计算。",
                    source_box=[40, 50, 920, 610],
                    solutions=[WorkedSolution(text="用尺测量。", figure_ref=1)],
                )
            ],
        )
        question, solution = page.outline(1, [[80, 310, 890, 600]]).nodes
        assert question.source_box and solution.source_box
        self.assertLess(question.source_box[3], 310)
        self.assertGreaterEqual(solution.source_box[3], 600)

    def test_only_place_value_counts_use_numeric_notation(self) -> None:
        from deermind.product.materials.page_reading import numeric_count_units

        self.assertEqual(
            numeric_count_units("左边有3个百，右边有7个十。"), "左边有3个100，右边有7个10。"
        )
        self.assertEqual(
            numeric_count_units("取2个十边形和3个十分之一。"), "取2个十边形和3个十分之一。"
        )

    def test_ink_repairs_clipped_grid_without_including_the_adjacent_question(self) -> None:
        from io import BytesIO

        from deermind.infrastructure.files.page_ink import page_ink_boxes
        from deermind.product.materials.page_reading import complete_figure
        from PIL import Image, ImageDraw

        image = Image.new("RGB", (500, 500), "white")
        draw = ImageDraw.Draw(image)
        for x in (40, 200):
            draw.rectangle((x, 120, x + 100, 190), outline="black", width=2)
        image_file = BytesIO()
        image.save(image_file, "PNG")
        boxes = page_ink_boxes(image_file.getvalue())
        left, top, right, bottom = complete_figure([100, 255, 260, 365], boxes)
        self.assertLess(left, 80)
        self.assertLess(top, 240)
        self.assertGreater(right, 280)
        self.assertGreater(bottom, 380)
        self.assertLess(right, 400)

    def test_numbered_header_is_reused_and_illustrated_givens_follow_the_question(self) -> None:
        from deermind.product.materials.page_reading import PageReading, ReadingBlock

        unit = ReadingBlock(kind="unit", text="第三单元 长度")
        start = PageReading(printed_page="1", blocks=[unit]).outline(1)
        later = PageReading(
            printed_page="2",
            blocks=[
                unit,
                ReadingBlock(kind="section", text="比较长度"),
                ReadingBlock(kind="image", text="两根彩绳"),
                ReadingBlock(kind="paragraph", text="蓝色彩绳长12厘米。"),
                ReadingBlock(kind="example", text="蓝色彩绳的一半有多长？"),
            ],
        ).outline(2)
        result = join_outline_pages([start, later])
        rows = [node for page in result for node in page.nodes]
        self.assertEqual(sum(n.kind == "unit" for n in rows), 1)
        q = next(n for n in rows if n.kind == "example")
        self.assertIn("12厘米", q.text)
        self.assertEqual([n.kind for n in rows if n.parent == q.key], ["image", "paragraph"])

    def test_visual_margin_reaches_fraction_label_and_stops_at_white_gap(self) -> None:
        from io import BytesIO

        from deermind.infrastructure.files.page_ink import include_margin_labels
        from PIL import Image, ImageDraw

        image = Image.new("RGB", (500, 500), "white")
        pen = ImageDraw.Draw(image)
        pen.rectangle((100, 180, 200, 250), outline="black")
        pen.rectangle((135, 168, 139, 176), fill="black")
        pen.rectangle((135, 133, 139, 149), fill="black")
        stream = BytesIO()
        image.save(stream, "PNG")
        _, top, _, _ = include_margin_labels(stream.getvalue(), [[200, 360, 405, 503]])[0]
        self.assertLessEqual(top, 336)
        self.assertGreater(top, 300)

    def test_continued_exercise_group_in_first_reading(self) -> None:
        """分数除法（二）第6印刷页的两次初识：同一新栏目、五题及两个小问。"""
        self.assertEqual(InitialPageOutline.model_json_schema(), PageOutline.model_json_schema())
        group = OutlineItem(
            key="g_lianyilian", parent="section", kind="group", text="练一练", pages=[5], order=1
        )
        page_rows: list[tuple[str, str, NodeKind, str]] = [
            ("q1", "g_lianyilian", "exercise", "算一算，说一说。"),
            ("q1_1", "q1", "subquestion", "2张同样大的饼，每2/3张一份，可以分成几份？"),
            ("q1_2", "q1", "subquestion", "6张同样大的饼，每3/4张一份，可以分成几份？"),
            ("q2", "g_lianyilian", "exercise", "四道分数除法计算"),
            ("q3", "g_lianyilian", "exercise", "圈出得数大于6的算式"),
            ("q4", "g_lianyilian", "exercise", "填大于小于或等于号"),
            ("q5", "g_lianyilian", "exercise", "结合面积图解释算式"),
        ]
        children = [
            OutlineItem(key=key, parent=parent, kind=kind, text=title, pages=[5], order=order)
            for order, (key, parent, kind, title) in enumerate(page_rows, 2)
        ]
        heading = group.model_copy(
            update={
                "key": "s",
                "parent": "book",
                "kind": "section",
                "text": "分数除法（二）",
                "pages": [4],
            }
        )
        first = PageOutline(nodes=[heading])
        for parent in ("section", "section:分数除法（二）"):
            rows = [group.model_copy(update={"parent": parent}), *children]
            with self.assertRaisesRegex(ValueError, "g_lianyilian"):
                PageOutline(nodes=rows)
            initial = InitialPageOutline(nodes=rows, printed_pages={"5": "6"})
            self.assertEqual(initial.nodes[0].parent, "book")
            self.assertEqual(initial.nodes[1:], children)
            joined = join_outline_pages([first, initial])[1]
            self.assertEqual(joined.nodes[0].parent, "page1:s")
            self.assertEqual(joined.nodes[2].parent, "page2:q1")
        for rows in (
            [group.model_copy(update={"parent": "typo"})],
            [group.model_copy(update={"pages": [1]})],
            [group.model_copy(update={"parent": "unknown-question"}), *children],
            [group, children[1].model_copy(update={"parent": "section"})],
            [heading.model_copy(update={"pages": [5]}), group],
        ):
            with self.assertRaises(ValueError):
                InitialPageOutline(nodes=rows)

    def test_page_local_keys_and_explicit_continuation(self) -> None:
        first = PageOutline(nodes=self.items[:2])
        second = PageOutline(
            nodes=[
                self.items[1].model_copy(update={"key": "new", "parent": "book"}),
                self.items[2].model_copy(update={"key": "q", "parent": "previous_question"}),
            ]
        )
        merged = join_outline_pages([first, second])
        prior_section, prior_q = merged[0].nodes
        new_q, continuation = merged[1].nodes
        self.assertEqual(new_q.parent, prior_section.key)
        self.assertEqual(continuation.parent, prior_q.key)
        self.assertNotEqual(continuation.key, prior_q.key)
        self.assertEqual(new_q.pages, [2])
        with self.assertRaisesRegex(ValueError, "父键"):
            PageOutline(nodes=[self.items[1]])

    def test_generated_region_binds_to_physical_page_and_rejects_ambiguous_pages(self) -> None:
        item = self.items[-1].model_copy(update={"source_box": [50, 100, 800, 350]})
        nodes, _ = assemble(
            self.edition, self.pages, [OutlineBatch(nodes=[*self.items[:-1], item])]
        )
        solution = next(n for n in nodes if n.node_kind == "solution")
        assert solution.content
        self.assertEqual(
            solution.content["source_clip"],
            {
                "page_id": str(self.pages[1].page_id),
                "box": [50, 100, 800, 350],
            },
        )
        for change in ({"pages": [1, 2]}, {"source_box": [0, 500, 1000, 400]}):
            with self.subTest(change=change), self.assertRaises(ValueError):
                assemble(
                    self.edition,
                    self.pages,
                    [OutlineBatch(nodes=[*self.items[:-1], item.model_copy(update=change)])],
                )

    def test_correction_preserves_identity_and_other_content(self) -> None:
        nodes, pages = assemble(self.edition, self.pages, [OutlineBatch(nodes=self.items)])
        old = next(n for n in nodes if n.node_kind == "solution")
        changed = self.items[-1].model_copy(
            update={
                "key": str(old.node_id),
                "parent": str(old.parent_id),
                "text": "路程等于速度乘时间",
            }
        )
        new, _ = assemble(self.edition, pages, [OutlineBatch(nodes=[changed])], nodes)
        self.assertEqual({n.node_id for n in new}, {n.node_id for n in nodes})
        self.assertEqual(
            next(n for n in new if n.node_id == old.node_id).content, {"text": changed.text}
        )
        self.assertNotEqual(old.content, {"text": changed.text})

    def test_invalid_page_parent_cycle_and_incomplete_coverage_fail(self) -> None:
        for replacement in (
            {"pages": [3]},
            {"parent": "missing"},
            {"parent": "method"},
            {"pages": [1]},
        ):
            with self.subTest(change=replacement), self.assertRaises(ValueError):
                assemble(
                    self.edition,
                    self.pages,
                    [
                        OutlineBatch(
                            nodes=[*self.items[:-1], self.items[-1].model_copy(update=replacement)]
                        )
                    ],
                )
