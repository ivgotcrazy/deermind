"""核查新提炼结构及旧执行的固定输出合同。"""

from unittest import TestCase
from uuid import uuid4

from deermind.bootstrap.book_operation import (
    LEGACY_UNIT_PURPOSES,
    TEACHING,
    UNIT_AMEND,
    UNIT_DRAFT,
    UNIT_REVIEW,
)
from deermind.product.materials.unit_teaching import ResolvedUnitTask, reviewed_draft
from pydantic import JsonValue


def task(key: str, knowledge: str | None, node: str) -> dict[str, JsonValue]:
    """构建引用同一教材片段的独立能力。"""
    return {
        "key": key,
        "name": key,
        "knowledge_key": knowledge,
        "chapter_id": "n1",
        "source_nodes": [node],
        "description": key,
        "expected_output": "结果",
        "completion_conditions": "结果正确",
        "assessment_requirements": {
            "understanding": None,
            "transfer_constraint": None,
        },
        "insufficient_example": "",
        "prerequisites": [],
        "related_knowledge": [],
    }


class KeyedUnitDraftTests(TestCase):
    """同一命题可支撑多项直接考查，教学预期分别保留依据。"""

    def setUp(self) -> None:
        self.knowledge: dict[str, JsonValue] = {
            "key": "k",
            "name": "法则",
            "meaning": "运算关系",
            "applicability": "正数",
        }
        self.first = task("计算", "k", "n2")
        self.second = task("纠错", "k", "n3")
        self.problem = task("应用", None, "n4")
        self.problem["related_knowledge"] = [
            {"knowledge_key": "k", "reason": "教材示范法则", "source_nodes": ["n4"]}
        ]
        self.problem["prerequisites"] = [
            {"task_key": "计算", "reason": "已学计算", "source_nodes": ["n3"]}
        ]
        self.draft: dict[str, JsonValue] = {
            "knowledge": [self.knowledge],
            "tasks": [self.first, self.second, self.problem],
            "reuse": [{"task_key": "计算", "source_nodes": ["n5"]}],
            "gaps": [],
        }
        self.changes: dict[str, JsonValue] = {
            "knowledge": [],
            "remove_knowledge": [],
            "tasks": [],
            "remove": [],
            "reuse": None,
            "gaps": None,
        }
        self.nodes = {f"n{i}": uuid4() for i in range(1, 6)}

    def test_shared_knowledge_and_independent_sources_survive_both_reviews(self) -> None:
        """互换顺序及切换修订合同均不改变直接引用或教学预期。"""
        reviews: list[dict[str, JsonValue]] = [
            self.changes,
            {"decision": "revise", "reasons": ["核对"], "replacement": self.draft},
        ]
        for changes in reviews:
            for tasks in ([self.first, self.second], [self.second, self.first]):
                self.draft["tasks"] = [*tasks, self.problem]
                draft = reviewed_draft(self.draft, changes, keyed=True)
                batch = draft.resolve(self.nodes)
                self.assertEqual([k.key for k in batch.knowledge], ["k"])
                self.assertEqual([t.knowledge_key for t in batch.tasks], ["k", "k", None])
                self.assertEqual(set(draft.knowledge_sources()[0][1]), {"n2", "n3", "n5"})
                problem = batch.tasks[-1]
                self.assertEqual(problem.related_knowledge[0].source_nodes, [self.nodes["n4"]])
                self.assertEqual(problem.prerequisites[0].source_nodes, [self.nodes["n3"]])

    def test_patch_updates_all_references_but_removes_only_named_task(self) -> None:
        """知识正文改动只写一次，删掉一项能力仍可直接考查。"""
        self.changes["knowledge"] = [{**self.knowledge, "meaning": "修订"}]
        self.changes["remove"] = ["纠错"]
        draft = reviewed_draft(self.draft, self.changes, keyed=True)
        self.assertEqual([t.key for t in draft.tasks], ["计算", "应用"])
        self.assertEqual(draft.resolve(self.nodes).knowledge[0].meaning, "修订")
        self.changes["remove"] = ["纠错", "计算"]
        with self.assertRaisesRegex(ValueError, "k"):
            reviewed_draft(self.draft, self.changes, keyed=True)

    def test_structural_errors_fail_before_judging(self) -> None:
        """错误知识键及没有可用依据的教学关系须在送审前拒绝。"""
        with self.assertRaisesRegex(ValueError, "k"):
            UNIT_DRAFT.output.model_validate(
                {**self.draft, "knowledge": [self.knowledge, {**self.knowledge, "meaning": "异义"}]}
            )
        self.first["knowledge_key"] = "伪造"
        with self.assertRaisesRegex(ValueError, "伪造"):
            UNIT_DRAFT.output.model_validate(self.draft)
        self.first["knowledge_key"] = "k"
        self.first["related_knowledge"] = self.problem["related_knowledge"]
        with self.assertRaisesRegex(ValueError, "k"):
            UNIT_DRAFT.output.model_validate(self.draft)
        self.first["related_knowledge"] = []
        self.problem["prerequisites"] = [
            {"task_key": "计算", "reason": "已学计算", "source_nodes": []}
        ]
        with self.assertRaisesRegex(ValueError, "source_nodes"):
            UNIT_DRAFT.output.model_validate(self.draft)
        self.problem["prerequisites"] = [
            {"task_key": "计算", "reason": "已学计算", "source_nodes": ["n9"]}
        ]
        with self.assertRaisesRegex(ValueError, "n9"):
            reviewed_draft(self.draft, self.changes, keyed=True).resolve(self.nodes)

    def test_previous_keys_are_bound_to_the_reviewed_units(self) -> None:
        """跨单元关联和前置必须确实出现在同版前序单元。"""
        previous = reviewed_draft({**self.draft, "tasks": [self.first]}, self.changes, keyed=True)
        current: dict[str, JsonValue] = {
            "knowledge": [],
            "tasks": [self.problem],
            "reuse": [],
            "gaps": [],
        }
        with self.assertRaisesRegex(ValueError, "关联知识 k"):
            reviewed_draft(current, self.changes, keyed=True)
        result = reviewed_draft(current, self.changes, keyed=True, previous=[previous])
        self.assertEqual(result.resolve(self.nodes).tasks[0].prerequisites[0].task_key, "计算")
        subject = result.tasks[0]
        assert isinstance(subject, ResolvedUnitTask)
        self.assertEqual(subject.judgment_input()["prerequisites"], self.problem["prerequisites"])

    def test_accepted_schemas_and_legacy_draft_are_isolated(self) -> None:
        """旧执行保持原工具和正文，新稿必须带知识表及两类关系的出处。"""
        for legacy, current in zip(
            LEGACY_UNIT_PURPOSES, (UNIT_DRAFT, UNIT_REVIEW, UNIT_AMEND), strict=True
        ):
            self.assertEqual(legacy.name, current.name)
            self.assertEqual((legacy.schema_ref.version, current.schema_ref.version), (2, 5))
            self.assertNotIn("related_knowledge", str(legacy.output.model_json_schema()))
            self.assertIn("related_knowledge", str(current.output.model_json_schema()))
        self.assertNotIn("related_knowledge", str(TEACHING.output.model_json_schema()))
        old = dict(self.first)
        del old["knowledge_key"], old["related_knowledge"]
        old["knowledge"] = self.knowledge
        old["prerequisites"] = [{"task_key": "之前", "reason": "已学"}]
        legacy_draft: dict[str, JsonValue] = {"tasks": [old], "reuse": [], "gaps": []}
        accepted: dict[str, JsonValue] = {"decision": "accept", "replacement": None, "reasons": []}
        draft = reviewed_draft(legacy_draft, accepted)
        self.assertEqual(draft.model_dump(mode="json"), legacy_draft)
        with self.assertRaisesRegex(ValueError, "knowledge"):
            reviewed_draft(legacy_draft, accepted, keyed=True)
