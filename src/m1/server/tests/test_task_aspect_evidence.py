"""核对课程标准、目标、发题范围、学生整体作答与不可重复的观测身份。"""

import json
from dataclasses import replace
from datetime import UTC, datetime
from decimal import Decimal
from unittest import TestCase
from uuid import uuid4

from deermind.abstractions.events import Ref
from deermind.foundation.system.public.errors import RequestError
from deermind.product.learning.requirements import prepare_item
from deermind.product.public.chapter_associations import ChapterAssociationView
from deermind.product.public.courses import ChapterSnapshot, CourseSnapshot
from deermind.product.public.learning_targets import (
    GoalItemDraft,
    TargetAspect,
    TargetAspectRef,
    TargetRef,
    TaskConditions,
)
from deermind.spaces.evaluation import interpretation
from deermind.spaces.evaluation.assessment_models import definitions
from deermind.spaces.evaluation.conditions import resolve_conditions
from deermind.spaces.evaluation.goal_calculation import CoveredAnswer, Observation, derive_target
from deermind.spaces.evaluation.inputs import candidate_scope
from deermind.spaces.evaluation.mastery import calculate_revision, evidence_record
from deermind.spaces.evaluation.public import (
    AssessmentModel,
    ClaimView,
    EvidenceRule,
    PerformanceStandard,
    TaskStandard,
)
from deermind.spaces.interaction.public import AssessmentTarget
from test_evaluation_interpretation import ANSWER, assess, bundle, candidate


class TaskAspectTests(TestCase):
    def setUp(self) -> None:
        original = bundle()
        task = original.claims[0].definition.task_ref
        rule = PerformanceStandard(
            pass_description="提交算式和正确结果",
            fail_description="结果或关系不正确",
            unknown_description="无法读取作答",
            aspects=[
                EvidenceRule(aspect=code, evidence="有可归属的原文")
                for code in ("independent", "understanding")
            ],
        )
        standard = TaskStandard(
            task_id=task.object_id, title="求新量", description="表示数量关系", performance=rule
        )
        model = AssessmentModel(
            claims=[standard],
            model_id=uuid4(),
            extraction_id=uuid4(),
            name="整体表现",
            number=1,
            revision=1,
            status="published",
            created_at=datetime.now(UTC),
        )
        domain = uuid4()
        ((claim, definition),) = definitions(model, domain, dict.fromkeys([task]))
        self.claim = ClaimView(claim_ref=claim, definition=definition, gaps=[])
        chapter = uuid4()
        association = ChapterAssociationView(
            association_ref=Ref(
                owner="product", type="chapter_association", id=str(chapter), revision=1
            ),
            task_ref=task,
            method_refs=[],
            active=True,
        )
        self.draft = GoalItemDraft(
            title="求新量",
            claim_ref=claim,
            chapter_refs=[chapter],
            task_conditions=TaskConditions(description=""),
            aspects=[
                TargetAspect(
                    aspect_ref=TargetAspectRef(claim_ref=claim, aspect_code=code),
                    condition_values={},
                )
                for code in ("independent", "understanding")
            ],
        )
        self.chapters = {chapter: association}
        item, gaps, _ = prepare_item(
            self.draft,
            self.claim,
            self.chapters,
            set(),
            "/items/0",
            lambda rule, values: resolve_conditions(
                rule.condition_schema, rule.default_values, values
            ),
        )
        self.assertEqual(gaps, [])
        self.assertEqual((item.task_ref, item.methods, item.method_mode), (task, [], None))
        self.snapshot = CourseSnapshot(
            textbook_title="分数",
            target_ref=TargetRef(target_id=uuid4(), revision=1),
            target_title="目标",
            chapters=[
                ChapterSnapshot(
                    chapter_id=chapter,
                    revision=1,
                    title="数量关系",
                    page_refs=[],
                    content_refs=[],
                    associations=[association],
                )
            ],
            readiness=[],
            activity_config_refs=[],
            items=[item],
            evaluation_gaps=[],
        )
        answer, question, help_basis = original.source.materials
        question = question.model_copy(
            update={
                "content": {
                    "statement": {"text": "求新量"},
                    "method_conditions": {"answer_basis": {"text": "150"}},
                }
            }
        )
        help_basis = help_basis.model_copy(
            update={
                "content": {
                    "mode": "practice",
                    "help_event_ids": [],
                    "prior_task_use_event_ids": [],
                }
            }
        )
        self.selected = AssessmentTarget(
            task_ref=task, claim_ref=claim, aspect_codes=["independent"]
        )
        source = original.source.model_copy(
            update={
                "assessment_targets": [self.selected],
                "round_ref": None,
                "task_use_ref": Ref(owner="interaction", type="task_use", id=str(uuid4())),
                "task_instance_ref": Ref(
                    owner="domain", type="bank_item", id=str(uuid4()), version=1
                ),
                "materials": [answer, question, help_basis],
            }
        )
        options = candidate_scope(self.snapshot, dict([(claim, self.claim)]), source)
        record = original.record.model_copy(
            update={"input": original.record.input.model_copy(update={"candidate_scope": options})}
        )
        self.value = replace(
            original,
            record=record,
            source=source,
            claims=[self.claim],
            domain=dict(
                [
                    (
                        Ref(
                            owner="domain",
                            type="task",
                            id=str(task.object_id),
                            version=task.version,
                        ),
                        {"name": definition.title},
                    )
                ]
            ),
            targets=(item,),
        )
        self.check = interpretation.ExecutionCheck(
            criterion_id=definition.criteria[0].criterion_id,
            judgement="met",
            sources=[interpretation.QuotedSource(material=1, quote=ANSWER)],
            reason="数量关系及结果完整",
        )
        self.answer = candidate(1).model_copy(
            update={"method_source": None, "execution_checks": [self.check]}
        )

    def test_submission_choice_is_explicit_and_not_a_question_number(self) -> None:
        """真实三问题只评价一个方面。第 2 问不产生第 2 个评价对象。"""
        choices = json.loads(interpretation.prompt(self.value))["choices"]
        self.assertEqual([item["choice"] for item in choices], [1])
        with self.assertRaises(interpretation.InvalidChoice):
            assess(self.value, self.answer, self.answer.model_copy(update={"choice": 2}))
        (evidence,) = assess(self.value, self.answer)
        self.assertEqual(evidence.verdict, "positive")

    def test_frozen_scope_excludes_partial_links_unselected_aspects_and_other_revisions(
        self,
    ) -> None:
        claim = self.claim.claim_ref
        self.assertEqual([c.aspect for c in interpretation.choices(self.value)], ["independent"])
        for selected in (
            [],
            [
                self.selected.model_copy(
                    update={"claim_ref": claim.model_copy(update={"revision": 2})}
                )
            ],
        ):
            source = self.value.source.model_copy(update={"assessment_targets": selected})
            self.assertEqual(
                candidate_scope(self.snapshot, dict([(claim, self.claim)]), source), []
            )
        with self.assertRaises(ValueError):
            assess(self.value, candidate(2))

    def test_practice_and_retry_keep_one_observation_and_goal_evidence(self) -> None:
        (checked,) = assess(self.value, self.answer, self.answer)
        self.assertEqual(
            (checked.method_ref, checked.qualification, checked.verdict),
            (None, "eligible", "positive"),
        )
        record = self.value.record
        first = evidence_record(record, uuid4(), checked, record.created_at)
        replay = evidence_record(record, uuid4(), checked, record.created_at)
        self.assertEqual(first.evidence_id, replay.evidence_id)
        revision = calculate_revision(first, None, record)
        assert revision is not None
        self.assertEqual(revision.update_kind, "observation")
        ref = Ref(owner="evaluation", type="evidence", id=str(first.evidence_id))
        result = derive_target(
            self.snapshot.items,
            {},
            {
                (self.claim.claim_ref, None, "independent"): Observation(
                    Decimal("0.95"), [CoveredAnswer(ref, "eligible", {})]
                )
            },
        )
        independent, understanding = result.items[0].aspects
        self.assertEqual((independent.attainment, independent.evidence_refs), ("met", [ref]))
        self.assertEqual(
            (understanding.attainment, result.attainment), ("unknown", "needs_strengthening")
        )
        self.assertEqual(result.items[0].current_probability, Decimal("0.725"))

    def test_reply_given_between_a_practice_card_and_submission_precludes_independent_credit(
        self,
    ) -> None:
        reply = self.value.source.materials[0].model_copy(
            update={
                "role": "provided_help",
                "content": {"type": "text", "text": "用 96 除以 4/7，结果是 168 本。"},
                "ref": self.value.source.materials[0].ref.model_copy(update={"event_id": uuid4()}),
            }
        )
        source = self.value.source.model_copy(
            update={"materials": [*self.value.source.materials, reply]}
        )
        (entry,) = assess(replace(self.value, source=source), self.answer)
        self.assertEqual((entry.qualification, entry.verdict), ("unknown", None))
        self.assertIn("practice_help_unverified", entry.reason_codes)
        evidence = evidence_record(self.value.record, uuid4(), entry, self.value.record.created_at)
        self.assertIn(reply.ref, evidence.source_refs)
        self.assertIsNone(calculate_revision(evidence, None, self.value.record))

    def test_understanding_probe_cannot_credit_an_explanation_supplied_after_the_question(
        self,
    ) -> None:
        source = self.value.source.model_copy(
            update={
                "assessment_targets": [
                    self.selected.model_copy(update={"aspect_codes": ["understanding"]})
                ]
            }
        )
        options = candidate_scope(self.snapshot, dict([(self.claim.claim_ref, self.claim)]), source)
        record = self.value.record.model_copy(
            update={
                "input": self.value.record.input.model_copy(update={"candidate_scope": options})
            }
        )
        value = replace(self.value, source=source, record=record)
        (valid,) = assess(value, self.answer)
        self.assertEqual(
            (valid.aspect_code, valid.qualification, valid.verdict),
            ("understanding", "eligible", "positive"),
        )
        help_fact = source.materials[0].model_copy(
            update={
                "role": "help",
                "content": {
                    "stage": "provided",
                    "classification": "substantive",
                    "text": "已经给出该题所问原理和原因。",
                },
            }
        )
        assisted = source.model_copy(update={"materials": [*source.materials, help_fact]})
        (blocked,) = assess(replace(value, source=assisted), self.answer)
        self.assertEqual((blocked.qualification, blocked.verdict), ("ineligible", None))
        self.assertIn("substantive_help", blocked.reason_codes)

    def test_two_explicit_claims_can_independently_observe_the_same_submission(self) -> None:
        second = TaskAspectTests()
        second.setUp()
        claims = [self.claim, second.claim]
        snapshot = self.snapshot.model_copy(
            update={
                "chapters": [*self.snapshot.chapters, *second.snapshot.chapters],
                "items": [*self.snapshot.items, *second.snapshot.items],
            }
        )
        source = self.value.source.model_copy(
            update={"assessment_targets": [self.selected, second.selected]}
        )
        targets = candidate_scope(snapshot, {c.claim_ref: c for c in claims}, source)
        record = self.value.record.model_copy(
            update={
                "input": self.value.record.input.model_copy(update={"candidate_scope": targets})
            }
        )
        value = replace(
            self.value,
            claims=claims,
            record=record,
            source=source,
            domain={**self.value.domain, **second.value.domain},
            targets=tuple(snapshot.items),
        )
        # 第二项实际缺乏可单独判定的作答依据，不从整题总分复制第一项的结论。
        other = second.answer.model_copy(update={"choice": 2, "aspect_judgement": "unknown"})
        a, b = assess(value, self.answer, other)
        self.assertEqual((a.verdict, b.verdict), ("positive", None))
        a, b = assess(value, self.answer, second.answer.model_copy(update={"choice": 2}))
        self.assertEqual((a.verdict, b.verdict), ("positive", "positive"))
        ids = [
            evidence_record(record, uuid4(), entry, record.created_at).evidence_id
            for entry in (a, b)
        ]
        self.assertNotEqual(*ids)

    def test_incomplete_work_is_negative_but_help_or_missing_basis_is_not(self) -> None:
        fail = self.check.model_copy(update={"judgement": "not_met"})
        response = self.answer.model_copy(
            update={"aspect_judgement": "not_met", "execution_checks": [fail]}
        )
        (negative,) = assess(self.value, response)
        self.assertEqual(negative.verdict, "negative")
        contradiction = self.answer.model_copy(update={"execution_checks": [self.check, fail]})
        self.assertIsNone(assess(self.value, contradiction)[0].verdict)
        materials = self.value.source.materials
        hint = materials[0].model_copy(
            update={
                "role": "help",
                "content": {"stage": "provided", "classification": "substantive"},
            }
        )
        for changed in (
            [*materials, hint],
            materials[:1] + [materials[1].model_copy(update={"content": {}})] + materials[2:],
        ):
            source = self.value.source.model_copy(update={"materials": changed})
            (checked,) = assess(replace(self.value, source=source), self.answer)
            self.assertIsNone(checked.verdict)

    def test_mixed_or_duplicate_goal_requirements_are_rejected(self) -> None:
        prepared, gaps, _ = prepare_item(
            self.draft.model_copy(update={"aspects": []}),
            self.claim,
            self.chapters,
            set(),
            "/items/0",
            lambda rule, values: values,
        )
        self.assertEqual(gaps, [])
        self.assertEqual(prepared.aspects, self.draft.aspects)
        for update in (
            {"method_mode": "each"},
            {"aspects": [self.draft.aspects[0]]},
            {"aspects": [self.draft.aspects[0]] * 2},
            {"task_conditions": TaskConditions(description="只需给答案")},
        ):
            with self.assertRaises(RequestError):
                prepare_item(
                    self.draft.model_copy(update=update),
                    self.claim,
                    self.chapters,
                    set(),
                    "/items/0",
                    lambda rule, values: resolve_conditions(
                        rule.condition_schema, rule.default_values, values
                    ),
                )
