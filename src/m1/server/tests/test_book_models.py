"""核对教材发布后固定的任务身份以及同一提炼版本上的评估标准。"""

import unittest
from datetime import UTC, datetime
from uuid import UUID, uuid4

from deermind.bootstrap.book_operation import ClaimCheck, bind_completion
from deermind.foundation.system.public.errors import RequestError
from deermind.product.materials.retrieval import adopted, chapter_nodes, documents
from deermind.product.materials.teaching_copy import editable_copy, legacy_review
from deermind.product.materials.teaching_model import build_teaching
from deermind.product.public.material_editions import (
    CapabilityModel,
    ContentNode,
    DraftAssessment,
    Edition,
    ModelKnowledge,
    ModelMethod,
    ModelTask,
    TeachingConcept,
    TeachingDependency,
    TeachingModel,
    TeachingTask,
)
from deermind.spaces.domain.public import (
    CompletionRequirement,
    SolutionRef,
    TaskAssessmentRequirements,
    TaskDefinition,
    TaskRef,
    TransferRequirements,
    UnderstandingRequirements,
)
from deermind.spaces.evaluation.assessment_models import definitions, task_standards
from deermind.spaces.evaluation.conditions import resolve_conditions
from deermind.spaces.evaluation.public import (
    STANDARD_ASPECTS,
    AssessmentBatch,
    AssessmentModel,
    EvidenceRule,
    MethodStandard,
    PerformanceStandard,
    TaskStandard,
)
from pydantic import ValidationError


class BookModelTests(unittest.TestCase):
    def setUp(self) -> None:
        self.chapter = ContentNode(
            node_id=uuid4(),
            parent_id=None,
            node_kind="section",
            sibling_order=1,
            content=None,
            covered_page_ids=[uuid4()],
        )
        self.source = self.chapter.model_copy(
            update={
                "node_id": uuid4(),
                "node_kind": "paragraph",
                "parent_id": self.chapter.node_id,
                "content": {"text": "部分与整体之比称为分率。"},
            }
        )
        self.task = ModelTask(
            key="recognize",
            task_type="knowledge",
            knowledge_key="fraction",
            insufficient_example="仅报答案",
            chapter_id=self.chapter.node_id,
            name="读懂分率",
            description="说明单位量",
            expected_output="说明分率",
            completion_conditions="写明部分与整体的关系",
            assessment_requirements=DraftAssessment(
                understanding=UnderstandingRequirements(
                    goal="解释单位量改变后，同一部分为什么有不同分率。",
                    requirements=[
                        CompletionRequirement(
                            id="understanding.1",
                            text="解释单位量改变后，同一部分为什么有不同分率。",
                        )
                    ],
                ),
                transfer_constraint=None,
            ),
            source_nodes=[self.source.node_id],
        )
        self.model = TeachingModel(
            knowledge=[
                ModelKnowledge(
                    key="fraction",
                    name="分率",
                    meaning="部分与整体之比",
                    applicability="单位量已知",
                )
            ],
            tasks=[self.task],
        )

    def test_draft_is_not_a_transfer_decision(self) -> None:
        nodes = [self.chapter, self.source]
        entries, _, _ = build_teaching(uuid4(), self.model, nodes)
        self.assertIsNone(entries[0].assessment_requirements)
        with self.assertRaises(RequestError):
            build_teaching(uuid4(), self.model, nodes, transfer_decisions={})
        entries, _, _ = build_teaching(
            uuid4(), self.model, nodes, transfer_decisions={self.task.key: True}
        )
        profile = entries[0].assessment_requirements
        assert profile and isinstance(profile.transfer, TransferRequirements)
        self.assertTrue(profile.transfer.enabled)
        self.assertIsNone(profile.transfer.constraint)

    def test_adopted_chapter_excludes_other_sections_and_unpublished_editions(self) -> None:
        other = self.chapter.model_copy(update={"node_id": uuid4()})
        tree = Edition(
            edition_id=uuid4(),
            textbook_id=uuid4(),
            kind="tree",
            number=1,
            tree_id=None,
            status="published",
            revision=2,
            created_at=datetime.now(UTC),
            pages=[],
            nodes=[self.chapter, self.source, other],
            entries=[],
        )
        model = tree.model_copy(
            update={
                "edition_id": uuid4(),
                "kind": "extraction",
                "tree_id": tree.edition_id,
                "nodes": [],
                "teaching": self.model,
            }
        )
        self.assertEqual(
            chapter_nodes(tree, self.chapter.node_id), {self.chapter.node_id, self.source.node_id}
        )
        result = adopted(tree, model, self.chapter.node_id)
        self.assertEqual({s.kind for s in result}, {"kc", "task", "material"})
        self.assertNotIn(str(other.node_id), {s.key for s in result})
        with self.assertRaises(ValueError):
            adopted(tree, model.model_copy(update={"tree_id": uuid4()}))
        with self.assertRaises(ValueError):
            adopted(tree, model, uuid4())
        self.assertEqual(documents(tree.model_copy(update={"status": "draft"})), {})

    def test_claim_uses_exactly_the_aspects_enabled_for_its_task(self) -> None:
        entries, members, _ = build_teaching(
            uuid4(),
            self.model,
            [self.chapter, self.source],
            transfer_decisions={self.task.key: False},
        )
        entry = entries[0]
        basis = entry.assessment_requirements
        self.assertIsNotNone(basis)
        assert basis and self.task.assessment_requirements
        self.assertEqual(basis.understanding, self.task.assessment_requirements.understanding)
        task = dict(members)[entry.task_ref]
        assert isinstance(task, TaskDefinition)
        self.assertEqual(task.assessment_requirements, basis)
        # 以下校验仍针对原有自由文本 Claim 合同，草稿不能替代正式判据。
        expected = dict.fromkeys(
            [entry.task_ref],
            TaskAssessmentRequirements(understanding=basis.understanding_text(), transfer=None),
        )
        independent = EvidenceRule(aspect="independent", evidence="独立说明部分与整体的关系")
        understanding = EvidenceRule(aspect="understanding", evidence="解释单位量改变的影响")
        performance = PerformanceStandard(
            pass_description="关系和解释均正确",
            fail_description="错认整体",
            unknown_description="缺少原始作答",
            aspects=[independent, understanding],
        )
        standard = TaskStandard(
            task_id=entry.task_ref.object_id,
            title="读懂分率",
            description="说明单位量",
            performance=performance,
        )
        self.assertEqual(task_standards([standard], expected), {standard.task_id: standard})
        # 模型把原理专问混入了计算结果的通过条件，发布任务定义须优先。
        fixed = bind_completion(standard, self.task)
        assert fixed.performance is not None
        self.assertEqual(fixed.performance.pass_description, self.task.completion_conditions)
        self.assertNotIn("解释", fixed.performance.aspects[0].evidence)
        self.assertEqual(fixed.performance.aspects[1], understanding)
        self.assertEqual(standard.performance, performance)
        assert isinstance(basis, TaskAssessmentRequirements)
        check = ClaimCheck(task=entry.task_ref, requirements=basis)
        batch = AssessmentBatch(claims=[standard]).model_dump_json()
        self.assertTrue(check.accepts(batch))
        transfer = ClaimCheck(
            task=entry.task_ref,
            requirements=TaskAssessmentRequirements(understanding=None, transfer="改变表征"),
        )
        missing = performance.model_copy(update={"aspects": [independent]})
        unknown = standard.model_copy(update={"task_id": uuid4()})
        self.assertFalse(
            transfer.accepts(
                AssessmentBatch(
                    claims=[standard.model_copy(update={"performance": missing})]
                ).model_dump_json()
            )
        )
        self.assertFalse(check.accepts(AssessmentBatch(claims=[unknown]).model_dump_json()))
        self.assertFalse(
            check.accepts(AssessmentBatch(claims=[standard, standard]).model_dump_json())
        )
        model = AssessmentModel(
            claims=[standard],
            model_id=uuid4(),
            extraction_id=uuid4(),
            name="专项评估要求",
            number=1,
            revision=1,
            status="draft",
            created_at=datetime.now(UTC),
        )
        _, definition = definitions(model, uuid4(), expected)[0]
        criteria = {c.criterion_id: c for c in definition.criteria}
        by_code = {a.aspect_code: criteria[a.criterion_ids[0]] for a in definition.aspect_rules}
        self.assertEqual(by_code["independent"].title, standard.title)
        self.assertEqual(by_code["understanding"].title, "理解专问")
        self.assertEqual(by_code["understanding"].pass_description, understanding.evidence)
        for aspects in (
            [independent],
            [independent, understanding, understanding],
            [independent, understanding, EvidenceRule(aspect="transfer", evidence="换一情境")],
            [independent, understanding, EvidenceRule(aspect="retention", evidence="延迟复测")],
        ):
            invalid = standard.model_copy(
                update={"performance": performance.model_copy(update={"aspects": aspects})}
            )
            with self.subTest(aspects=[a.aspect for a in aspects]), self.assertRaises(RequestError):
                task_standards([invalid], expected)

    def test_new_edition_owns_new_definitions(self) -> None:
        first, second = uuid4(), uuid4()

        def ident(edition: UUID) -> TaskRef:
            entries, _, _ = build_teaching(edition, self.model, [self.chapter, self.source])
            return entries[0].task_ref

        self.assertEqual(ident(first), ident(first))
        self.assertNotEqual(ident(first), ident(second))

    def test_course_capability_is_published_without_a_solution(self) -> None:
        entries, members, paths = build_teaching(
            uuid4(),
            self.model,
            [self.chapter, self.source],
            transfer_decisions={self.task.key: False},
        )
        self.assertEqual(entries[0].assessment_basis, "task_requirements")
        self.assertEqual([ref.kind for ref, _ in members], ["kc", "task"])
        self.assertEqual(entries[0].method_refs, [])
        self.assertEqual(paths, [])

    def test_broken_graph_and_missing_evidence_rejected(self) -> None:
        dep = TeachingDependency(task_key=self.task.key, reason="准备")
        for changes in (
            {"source_nodes": [uuid4()]},
            {"source_nodes": [self.chapter.node_id]},
            {"knowledge_key": "unknown"},
            {"prerequisites": [dep]},
        ):
            model = self.model.model_copy(update={"tasks": [self.task.model_copy(update=changes)]})
            with self.subTest(changes=changes), self.assertRaises(RequestError):
                build_teaching(uuid4(), model, [self.chapter, self.source])

    def test_old_method_is_readable_but_cannot_be_submitted_as_a_capability(self) -> None:
        method = ModelMethod(
            key="diagram",
            name="画图",
            steps="标出单位量",
            rationale="等份",
            applicability="整体已知",
            dependencies=[],
        )
        old = self.model.model_copy(
            update={
                "tasks": [self.task.model_copy(update={"methods": [method]})],
            }
        )
        with self.assertRaises(ValidationError):
            CapabilityModel.model_validate(old.model_dump())
        converted = editable_copy(old)
        assert converted is not None
        self.assertEqual(old.tasks[0].methods, [method])
        self.assertEqual(converted.tasks[0].methods, [])
        self.assertTrue(legacy_review(old))
        self.assertEqual(legacy_review(converted), [])

    def test_direct_prerequisites_and_rename_preserve_task_identity(self) -> None:
        composite = self.task.model_copy(
            update={
                "key": "apply",
                "name": "计算",
                "task_type": "composite",
                "knowledge_key": None,
                "prerequisites": [TeachingDependency(task_key=self.task.key, reason="识别分率")],
            }
        )
        model = self.model.model_copy(update={"tasks": [composite, self.task]})
        nodes = [self.chapter, self.source]
        edition = uuid4()
        entries, _, _ = build_teaching(edition, model, nodes)
        target = entries[-1]
        self.assertEqual(target.prerequisites[0].task_ref, entries[0].task_ref)
        self.assertEqual(target.prerequisites[0].applies_to, "all")
        self.assertEqual(target.prerequisites[0].method_refs, [])
        renamed = composite.model_copy(update={"name": "改名"})
        result, _, _ = build_teaching(
            edition, model.model_copy(update={"tasks": [self.task, renamed]}), nodes
        )
        self.assertEqual(result[-1].task_ref, target.task_ref)
        reverse = self.task.model_copy(
            update={"prerequisites": [TeachingDependency(task_key="apply", reason="无效")]}
        )
        with self.assertRaisesRegex(RequestError, "知识任务"):
            build_teaching(edition, model.model_copy(update={"tasks": [reverse, composite]}), nodes)
        for tasks in ([composite], [self.task, self.task.model_copy(update={"key": "second"})]):
            with self.assertRaises(RequestError):
                build_teaching(edition, model.model_copy(update={"tasks": tasks}), nodes)

    def test_old_repeated_knowledge_preserves_chapters_and_distinct_meanings(self) -> None:
        second = self.chapter.model_copy(update={"node_id": uuid4()})
        later = self.source.model_copy(update={"node_id": uuid4(), "parent_id": second.node_id})
        concept = TeachingConcept(
            name="分率",
            meaning="部分量与整体量之比",
            applicability="同单位",
            observable_behavior="解释谁占谁的几分之几",
            insufficient_example="只报得数",
            test_method="画图",
        )
        first = TeachingTask(
            name="辨认基准量",
            chapter_id=self.chapter.node_id,
            source_nodes=[self.source.node_id],
            description="说明基准量",
            expected_output="指出整体",
            completion_conditions="所指符合题意",
            methods=[],
            prerequisites=[],
            direct_knowledge=[concept],
        )
        follow = first.model_copy(
            update={
                "name": "列式求整体量",
                "chapter_id": second.node_id,
                "source_nodes": [later.node_id],
                "prerequisites": [first.name],
                "direct_knowledge": [
                    concept,
                    concept.model_copy(
                        update={"meaning": "变化量与原量之比", "observable_behavior": "说明变化率"}
                    ),
                ],
            }
        )
        copied = editable_copy([first, follow])
        assert copied is not None
        self.assertEqual(len(copied.knowledge), 2)
        paired, distinct, before, after = copied.tasks
        self.assertEqual(paired.source_nodes, [self.source.node_id])
        self.assertEqual(paired.reuse_nodes, [later.node_id])
        self.assertEqual(distinct.chapter_id, second.node_id)
        self.assertNotEqual(paired.knowledge_key, distinct.knowledge_key)
        self.assertEqual([p.task_key for p in after.prerequisites], [before.key])
        self.assertEqual(first.source_nodes, [self.source.node_id])
        entries, _, _ = build_teaching(uuid4(), copied, [self.chapter, self.source, second, later])
        self.assertEqual(
            {e.chapter_id for e in entries if e.task_key == paired.key},
            {self.chapter.node_id, second.node_id},
        )

    def test_cross_chapter_reuse_and_indirect_cycle(self) -> None:
        second = self.chapter.model_copy(update={"node_id": uuid4()})
        reused = self.source.model_copy(update={"node_id": uuid4(), "parent_id": second.node_id})
        nodes = [self.chapter, self.source, second, reused]
        first = self.task.model_copy(update={"reuse_nodes": [reused.node_id]})
        later = first.model_copy(
            update={
                "key": "later",
                "name": "求部分量",
                "task_type": "composite",
                "knowledge_key": None,
                "reuse_nodes": [],
                "prerequisites": [TeachingDependency(task_key=first.key, reason="先辨认单位量")],
            }
        )
        third = later.model_copy(
            update={
                "key": "third",
                "name": "根据分率比较数量",
                "prerequisites": [TeachingDependency(task_key=later.key, reason="准备")],
            }
        )
        graph = self.model.model_copy(update={"tasks": [third, later, first]})
        entries, members, _ = build_teaching(uuid4(), graph, nodes)
        self.assertEqual(entries[0].task_ref, entries[1].task_ref)
        self.assertEqual(entries[1].chapter_id, second.node_id)
        self.assertEqual(len([r for r, _ in members if r.kind == "task"]), 3)
        for target in ("third", "absent"):
            damaged = later.model_copy(
                update={
                    "prerequisites": [TeachingDependency(task_key=target, reason="错误")],
                }
            )
            with self.subTest(target=target), self.assertRaises(RequestError):
                build_teaching(
                    uuid4(), graph.model_copy(update={"tasks": [first, damaged, third]}), nodes
                )

    def test_distinct_assessment_sets_cannot_share_claim_identity(self) -> None:
        # 历史评估标准按方法组织；原来固定的版本应能继续解析。
        task_ref = TaskRef(kind="task", object_id=uuid4(), version=1)
        method_ref = SolutionRef(kind="solution", object_id=uuid4(), version=1)
        method = MethodStandard(
            method_id=method_ref.object_id,
            pass_description="说明单位量",
            fail_description="混淆单位量",
            unknown_description="缺少作答",
            aspects=[
                EvidenceRule(aspect=k, evidence="原文表现")
                for k in ("independent", "understanding", "transfer", "retention")
            ],
        )
        standard = TaskStandard(
            task_id=task_ref.object_id,
            title=self.task.name,
            description="说明单位量",
            methods=[method],
        )
        model = AssessmentModel(
            model_id=uuid4(),
            extraction_id=uuid4(),
            name="课堂",
            number=1,
            revision=1,
            status="draft",
            created_at=datetime.now(UTC),
            claims=[standard],
        )
        expected = dict(zip([task_ref], [[method_ref]], strict=True))
        domain = uuid4()
        ref, definition = definitions(model, domain, expected)[0]
        for rule in definition.methods[0].aspect_rules:
            self.assertEqual(resolve_conditions(rule.condition_schema, rule.default_values, {}), {})
        self.assertEqual({a.code for a in definition.aspects}, set(STANDARD_ASPECTS))
        self.assertNotEqual(
            ref, definitions(model.model_copy(update={"model_id": uuid4()}), domain, expected)[0][0]
        )
        with self.assertRaises(RequestError):
            definitions(model.model_copy(update={"claims": []}), domain, expected)
