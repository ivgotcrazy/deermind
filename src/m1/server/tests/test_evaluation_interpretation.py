"""核对同一作答的引用、帮助与逐方面资格。"""

from dataclasses import replace
from datetime import UTC, datetime
from unittest import IsolatedAsyncioTestCase, TestCase
from unittest.mock import patch
from uuid import uuid4

from deermind.abstractions.event_reading import EventPartRef
from deermind.abstractions.events import Ref
from deermind.abstractions.executions import RunInput
from deermind.product.public.learning_targets import (
    GoalItem,
    MethodRequirement,
    TargetAspect,
    TargetAspectRef,
    TaskConditions,
)
from deermind.spaces.domain.public import SolutionRef, TaskRef
from deermind.spaces.evaluation import input_facts, interpretation
from deermind.spaces.evaluation.inputs import EvaluationMaterials
from deermind.spaces.evaluation.mastery import calculate_revision, evidence_record, projected_item
from deermind.spaces.evaluation.public import (
    AspectDefinition,
    AspectRule,
    ClaimDefinition,
    ClaimRef,
    ClaimView,
    MethodDefinition,
)
from deermind.spaces.interaction.public import EvaluationMaterial, EvaluationSource
from pydantic import JsonValue
from temporalio.exceptions import ActivityError, ApplicationError

ANSWER = "120 × 1/4 = 30，120 + 30 = 150。"


def bundle() -> EvaluationMaterials:
    scope, event, adoption, work = [uuid4() for _ in range(4)]
    time = datetime.now(UTC)
    fixed = Ref(owner="product", type="space_adoption", id=str(adoption))
    activity = Ref(owner="interaction", type="activity", id=str(uuid4()))
    round_ref = Ref(owner="interaction", type="round", id=str(uuid4()))
    instance = Ref(owner="domain", type="task_instance", id=str(uuid4()), version=1)
    task = TaskRef(kind="task", object_id=uuid4(), version=1)
    method = SolutionRef(kind="solution", object_id=uuid4(), version=1)
    claim = ClaimRef(claim_id=uuid4(), revision=1)

    def material(role: str, body: JsonValue) -> EvaluationMaterial:
        return EvaluationMaterial.model_validate(
            {
                "role": role,
                "ref": EventPartRef(event_id=event, record_id=str(work), path=f"/{role}"),
                "sha256": "a" * 64,
                "content": body,
            }
        )

    return EvaluationMaterials(
        record=input_facts.InputRecord(
            input_id=work,
            scope_id=scope,
            trigger_event_id=event,
            source_seq=20,
            source_kind="answer",
            source_id=work,
            created_at=time,
            input=input_facts.EvaluationInput(
                adoption_ref=fixed,
                application_ref=fixed,
                target_basis_ref=fixed,
                activity_ref=activity,
                task_use_ref=None,
                round_ref=round_ref,
                plan_ref=None,
                task_instance_ref=instance,
                occurred_at=time,
                candidate_scope=[
                    input_facts.CandidateTask(
                        task_ref=task,
                        claim_ref=claim,
                        methods=[
                            input_facts.CandidateMethod(method_ref=method, chapter_sources=[fixed])
                        ],
                        gaps=[],
                    )
                ],
                materials=[],
                domain_materials=[],
                history_basis=[],
                missing_reasons=[],
                interpretation_contract_ref="test",
                parameter_ref="test",
                algorithm_ref="test",
            ),
        ),
        source=EvaluationSource(
            scope_id=scope,
            trigger_event_id=event,
            source_seq=20,
            source_kind="answer",
            source_id=work,
            adoption_ref=fixed,
            activity_ref=activity,
            task_use_ref=None,
            round_ref=round_ref,
            plan_ref=None,
            task_instance_ref=instance,
            occurred_at=time,
            materials=[
                material("answer", {"text": ANSWER}),
                material("question", {"text": "原有120本，增加四分之一"}),
                material(
                    "help_basis",
                    {
                        "mode": "detection",
                        "help_event_ids": [],
                        "external_help": "unknown",
                        "prior_task_use_event_ids": [],
                    },
                ),
            ],
            missing_reasons=[],
        ),
        claims=[
            ClaimView(
                claim_ref=claim,
                gaps=[],
                definition=ClaimDefinition(
                    domain_id=uuid4(),
                    task_ref=task,
                    title="四分之一",
                    description="求新量",
                    aspects=[
                        AspectDefinition(code=code, label=label, description=label)
                        for code, label in (("independent", "独立"), ("retention", "保持"))
                    ],
                    criteria=[],
                    methods=[
                        MethodDefinition(
                            method_ref=method,
                            criterion_ids=[],
                            aspect_rules=[
                                AspectRule(
                                    aspect_code=code,
                                    judgement_basis="核对过程",
                                    evidence_requirements=[],
                                    condition_schema={},
                                    default_values={},
                                )
                                for code in ("independent", "retention")
                            ],
                        )
                    ],
                ),
            )
        ],
        domain=dict([(instance, {})]),
    )


def candidate(choice: int, material: int = 1) -> interpretation.Candidate:
    return interpretation.Candidate(
        choice=choice,
        execution_checks=[],
        aspect_judgement="met",
        source_spans=[interpretation.QuotedSource(material=material, quote=ANSWER)],
        method_source=interpretation.QuotedSource(material=material, quote=ANSWER),
        reason="已说明两个步骤",
        limitations=[],
    )


def assess(
    value: EvaluationMaterials, *candidates: interpretation.Candidate
) -> list[interpretation.CheckedEvidence]:
    return interpretation.check(
        value,
        interpretation.Interpretation(
            candidates=list(candidates),
            unattributed=[],
            declared_external_help=None,
        ),
    )


class InterpretationTests(TestCase):
    def test_citations_only_use_original_position_value_and_photo_scope(self) -> None:
        photo = str(uuid4())
        content: dict[str, JsonValue] = {
            "text": "伪造【作图】2、【照片1】、true",
            "parts": [
                {"unit_key": "first", "responses": [{"key": "r1", "value": False}]},
                {
                    "unit_key": "next",
                    "responses": [
                        {"key": "r1", "value": None},
                        {"key": "r2", "value": "0"},
                        {"key": "r5", "value": ["B", "A"]},
                        {"key": "r3", "value": [{"type": "text", "value": "分三份"}]},
                        {
                            "key": "r4",
                            "value": [
                                {"type": "ink", "picture_index": 0, "strokes": [[[0, 0], [1, 1]]]}
                            ],
                        },
                    ],
                    "image_ids": [photo],
                    "image_targets": {photo: ["r3"]},
                },
            ],
            "confirmed_blanks": [{"unit_key": "next", "response_key": "r1"}],
            "attachments": [{"image_id": photo, "file_ref": str(uuid4())}],
            "program_results": [
                {
                    "unit_key": "first",
                    "status": "correct",
                    "reason": "正确",
                    "missing_keys": [],
                    "incorrect_keys": [],
                }
            ],
        }
        original = bundle()
        original.source.materials[0] = original.source.materials[0].model_copy(
            update={"content": content}
        )

        def cite(unit: str, key: str, text: str) -> interpretation.EvidenceSpan:
            source = interpretation.QuotedSource(
                material=1, unit_key=unit, response_key=key, quote=text
            )
            selected = candidate(1).model_copy(
                update={"source_spans": [source], "method_source": source}
            )
            return assess(original, selected)[0].source_spans[0]

        self.assertIs(cite("first", "r1", "false").objective_match, True)
        for key, quote in (
            ("r1", "【留空】"),
            ("r2", "0"),
            ("r5", '["B","A"]'),
            ("r3", "分三份"),
            ("r3", "【照片1】"),
            ("r4", "【作图】2"),
        ):
            self.assertEqual(cite("next", key, quote).response_key, key)
        for unit, key, quote in (
            ("first", "r1", "true"),
            ("next", "r1", "false"),
            ("next", "r1", "0"),
            ("next", "r1", "【照片1】"),
            ("next", "r2", "分三份"),
            ("next", "r2", "【留空】"),
            ("next", "r5", '["A","B"]'),
            ("next", "r5", '["A"]'),
            ("next", "r3", "【作图】2"),
            ("next", "r4", "【作图】1"),
            ("next", "r3", "【照片2】"),
            ("next", "missing", "分三份"),
        ):
            with (
                self.subTest(unit=unit, key=key, quote=quote),
                self.assertRaises(interpretation.InvalidCitation),
            ):
                cite(unit, key, quote)

    def test_system_facts_allow_independent_with_external_unknown(self) -> None:
        independent, retention = assess(bundle(), candidate(1), candidate(2))
        self.assertEqual((independent.qualification, independent.verdict), ("eligible", "positive"))
        self.assertNotIn("external_help", [f.condition for f in independent.condition_facts])
        self.assertEqual(independent.condition_facts[0].condition, "system_help_history_complete")
        self.assertEqual(independent.condition_facts[0].status, "known")
        self.assertEqual((retention.qualification, retention.verdict), ("unknown", None))

    def test_missing_help_is_unknown(self) -> None:
        value = bundle()
        source = value.source.model_copy(update={"materials": value.source.materials[:2]})
        (checked,) = assess(replace(value, source=source), candidate(1))
        self.assertEqual((checked.qualification, checked.verdict), ("unknown", None))

    def test_unverified_scope_keeps_independent_evidence_without_target_coverage(self) -> None:
        value = bundle()
        choice = interpretation.choices(value)[0]
        assert choice.method is not None
        chapter = uuid4()
        item = GoalItem(
            item_id=uuid4(),
            title="验证题面范围",
            claim_ref=choice.claim,
            chapter_refs=[chapter],
            task_conditions=TaskConditions(description="增加四分之一"),
            method_mode="specified",
            methods=[
                MethodRequirement(
                    method_ref=choice.method,
                    chapter_refs=[chapter],
                    aspects=[
                        TargetAspect(
                            aspect_ref=TargetAspectRef(
                                claim_ref=choice.claim, aspect_code="independent"
                            ),
                            condition_values={},
                        )
                    ],
                )
            ],
        )
        value = replace(value, targets=(item,))
        for quote, covered in (
            ("原有120本，增加五分之一", False),
            ("原有120本，增加四分之一", True),
        ):
            with self.subTest(quote=quote):
                (checked,) = interpretation.check(
                    value,
                    interpretation.Interpretation(
                        candidates=[candidate(1)],
                        unattributed=[],
                        declared_external_help=None,
                        covered_scopes=[
                            interpretation.TestedScope(
                                item_id=item.item_id,
                                source=interpretation.QuotedSource(material=2, quote=quote),
                            )
                        ],
                    ),
                )
                self.assertEqual((checked.qualification, checked.verdict), ("eligible", "positive"))
                self.assertEqual(
                    any(fact.condition == "target_scope" for fact in checked.condition_facts),
                    covered,
                )

    def test_retention_uses_qualified_server_history(self) -> None:
        value = bundle()
        selected = interpretation.choices(value)[1]
        assert selected.method is not None
        key = (
            selected.claim.claim_id,
            selected.claim.revision,
            selected.method.object_id,
            selected.method.version,
            selected.aspect,
        )
        parsed = interpretation.Interpretation(
            candidates=[candidate(2)],
            unattributed=[],
            declared_external_help=None,
        )
        (unknown,) = interpretation.check(value, parsed)
        self.assertEqual(unknown.reason_codes, ["retention_basis_unknown"])
        for elapsed, qualification in ((False, "ineligible"), (True, "eligible")):
            verified = interpretation.ConditionFact(
                condition="retention_window",
                status="known",
                value={"minimum_met": elapsed},
                source_refs=[value.source.materials[1].ref],
            )
            (checked,) = interpretation.check(value, parsed, {key: verified})
            self.assertEqual(checked.qualification, qualification)

    def test_unused_method_cannot_receive_a_negative_observation(self) -> None:
        item = candidate(1).model_copy(
            update={"aspect_judgement": "not_met", "method_source": None}
        )
        (checked,) = assess(bundle(), item)
        self.assertEqual((checked.qualification, checked.verdict), ("unknown", None))
        self.assertEqual(checked.reason_codes, ["method_unattributed"])

    def test_outside_scope_and_other_sources_rejected(self) -> None:
        for item in (candidate(3), candidate(1, 2)):
            with self.subTest(candidate=item), self.assertRaises(ValueError):
                assess(bundle(), item)

    def test_teaching_requires_original_number_and_text(self) -> None:
        raw = (
            bundle().source.materials[0].model_copy(update={"role": "teaching", "content": "原句"})
        )
        data = {
            "choices": [{"choice": 1}],
            "materials": [
                {"role": "closure"},
                {"material_number": 2, **raw.model_dump(mode="json")},
            ],
        }
        for number, phrase in [(2, "原句"), (1, "原句"), (2, "改写")]:
            quote = interpretation.QuotedSource(material=number, quote=phrase)
            output = interpretation.TeachingInterpretation(
                candidates=[],
                unattributed=[interpretation.Unattributed(source_spans=[quote], reason="归属不明")],
            )
            if number == 2 and phrase == "原句":
                interpretation.validate_teaching(data, output)
            else:
                with self.assertRaises(interpretation.InvalidCitation):
                    interpretation.validate_teaching(data, output)

    def test_rewritten_quote_requires_new_interpretation(self) -> None:
        quote = interpretation.QuotedSource(material=1, quote="非原文的转述")
        altered = candidate(1).model_copy(update={"source_spans": [quote]})
        with self.assertRaises(interpretation.InvalidCitation):
            assess(bundle(), altered)
        with self.assertRaises(ValueError) as err:
            assess(bundle(), candidate(3))
        self.assertNotIsInstance(err.exception, interpretation.InvalidCitation)

    def test_source_only_once_and_conflict_is_unknown(self) -> None:
        selected = candidate(1)
        (single,) = assess(bundle(), selected, selected)
        self.assertEqual(len(single.source_spans), 1)
        contrary = selected.model_copy(update={"aspect_judgement": "not_met"})
        (conflict,) = assess(bundle(), selected, contrary)
        self.assertEqual((conflict.qualification, conflict.verdict), ("unknown", None))

    def test_signed_anchor_still_requires_exact_card_role_and_task(self) -> None:
        from deermind.spaces.domain.public import CompletionRequirement, TaskDefinition
        from deermind.spaces.evaluation.inputs import matches_review

        target = (
            bundle()
            .record.input.candidate_scope[0]
            .model_copy(update={"aspect_codes": ["independent"]})
        )
        task = TaskDefinition(
            name="求商", capability_requirements=[CompletionRequirement(id="r1", text="写出商")]
        )
        uid = uuid4()
        fixed = Ref(
            owner="domain", type="bank_item", id=str(uuid4()), version=1, path=f"/supply/{uid}"
        )
        claim = Ref(
            owner="evaluation",
            type="claim",
            id=str(target.claim_ref.claim_id),
            revision=target.claim_ref.revision,
            path="independent",
        )
        check = Ref(owner="domain", type="use_check", id=str(uid))
        card: dict[str, JsonValue] = {"stem": "计算"}
        actual: dict[str, JsonValue] = {
            "method_conditions": {
                "verified_aspect": "independent",
                "question_card": card,
                "use_check_ref": check.model_dump(mode="json"),
            }
        }
        payload: dict[str, JsonValue] = {
            "result": "passed",
            "can_assess": True,
            "claim_aspects": [claim.model_dump(mode="json")],
            "question": {"task_ref": target.task_ref.model_dump(mode="json"), "card": card},
            "review": {"anchor_role": "independent"},
            "item_id": fixed.id,
            "item_version": fixed.version,
            "generated": False,
            "signed_anchor": True,
        }
        self.assertTrue(matches_review(payload, actual, fixed, target, task))
        bad_cases: tuple[dict[str, JsonValue], ...] = (
            {"review": {"anchor_role": "A"}},
            {"signed_anchor": False},
            {"item_id": str(uuid4())},
            {"item_version": 2},
            {"generated": True},
            {"question": {"card": {"stem": "改题"}}},
            {"claim_aspects": []},
        )
        for bad in bad_cases:
            self.assertFalse(matches_review({**payload, **bad}, actual, fixed, target, task))

    def test_teaching_only_qualifies_the_explained_responsibility(self) -> None:
        value = bundle()
        original = value.source.materials[0]
        teaching = original.model_copy(update={"role": "teaching"})
        source = value.source.model_copy(
            update={"source_kind": "teaching", "materials": [teaching, teaching]}
        )
        prepared = replace(value, source=source)
        payload = interpretation.prompt(prepared)
        self.assertNotIn("domain_facts", payload)
        self.assertIn("四分之一", payload)
        self.assertIn('"material_number":2', payload)
        self.assertIn('"choice":2', payload)
        self.assertIn("teaching", payload)
        whole, retention = assess(prepared, candidate(1), candidate(1, 2), candidate(2))
        self.assertEqual((whole.qualification, whole.verdict), ("eligible", None))
        self.assertEqual(len(whole.source_spans), 1)
        self.assertEqual(retention.reason_codes, ["no_learning_transfer_for_aspect"])
        # 教学判读不采纳模型额外提供的作答检查，尤其不能认作判据已满足。
        extra = interpretation.ExecutionCheck(
            criterion_id=uuid4(), judgement="met", sources=[], reason="不适用"
        )
        (explained,) = assess(
            prepared, candidate(1).model_copy(update={"execution_checks": [extra]})
        )
        self.assertEqual(explained.execution_checks, [])
        self.assertIsNone(explained.verdict)
        incomplete = candidate(1).model_copy(update={"aspect_judgement": "not_met"})
        (skipped,) = assess(prepared, incomplete)
        self.assertEqual(skipped.reason_codes, ["teaching_incomplete"])

    def test_numeric_update_keeps_prediction_and_observation_separate(self) -> None:
        value = bundle()
        now = value.record.created_at
        (checked,) = assess(value, candidate(1))
        evidence = evidence_record(value.record, uuid4(), checked, now)
        first = calculate_revision(evidence, None, value.record)
        self.assertIsNotNone(first)
        assert first
        current = projected_item(evidence, None, first)
        teaching = evidence.model_copy(update={"source_kind": "teaching", "verdict": None})
        second = calculate_revision(teaching, current, value.record)
        self.assertIsNotNone(second)
        assert second
        self.assertAlmostEqual(first.p_current_after, 0.7727272727)
        self.assertAlmostEqual(second.p_current_after, 0.7840909091)
        self.assertEqual(second.p_obs_after, first.p_obs_after)
        self.assertEqual(second.last_observed_at, first.last_observed_at)
        unknown = evidence.model_copy(update={"qualification": "unknown", "verdict": None})
        self.assertIsNone(calculate_revision(unknown, current, value.record))


class SubmissionRecoveryTests(IsolatedAsyncioTestCase):
    async def test_save_rejection_does_not_open_a_new_call(self) -> None:
        """接收时发现无效编号，不再开启另一轮取证。"""
        from deermind.bootstrap import evaluation_operation as operation

        def rejected(kind: str) -> ActivityError:
            error = ActivityError(
                "rejected",
                scheduled_event_id=1,
                started_event_id=2,
                identity="worker",
                activity_type="evaluation.save_interpretation",
                activity_id="6",
                retry_state=None,
            )
            error.__cause__ = ApplicationError(kind, type=kind, non_retryable=True)
            return error

        ref = Ref(owner="interaction", type="answer_event", id=str(uuid4()))
        run = RunInput(
            execution_id=uuid4(),
            attempt_id=uuid4(),
            input_ref=ref,
            implementation_ref=Ref(
                owner="evaluation", type="operation", id="evaluation.evaluate_submission"
            ),
            ai_config_ref=uuid4(),
            deadline_at=datetime.now(UTC),
        )
        material = operation.ModelMaterial(
            input_ref=ref, material_refs=[ref], prompt='{"choices":[{"choice":1}]}'
        )
        with (
            patch.object(operation.workflow, "execute_activity") as step,
            patch.object(operation.workflow, "patched", return_value=True),
            patch.object(operation.EvaluationWorkflow, "agent", create=True),
            patch.object(operation, "execute_ai_task", return_value=uuid4()) as ai,
        ):
            step.side_effect = [
                None,
                material.model_dump_json(),
                rejected("InvalidChoice"),
                None,
            ]
            with self.assertRaises(ApplicationError):
                await operation.EvaluationWorkflow().run(run.model_dump_json())
            self.assertEqual(ai.await_count, 1)
            self.assertEqual(step.await_args_list[-1].args[0], "runtime.execution_failed")
