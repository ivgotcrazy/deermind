"""已存题目按固定 Task、方法、用途和学生接触事实筛选。"""

from datetime import UTC, datetime
from unittest import TestCase
from uuid import UUID

from deermind.abstractions.encoding import canonical_json
from deermind.abstractions.events import Ref
from deermind.abstractions.task_supply import TaskSupplyRequested
from deermind.spaces.domain.course_supply import freeze_question, question_snapshot
from deermind.spaces.domain.generated_tasks import (
    GeneratedQuestion,
    GeneratedQuestions,
    QualityChecks,
    QuestionCheck,
    accepted_numbers,
    materialize,
)
from deermind.spaces.domain.public import InstanceView
from deermind.spaces.domain.supply_generation import Basis, verified_questions
from deermind.spaces.domain.supply_selection import select_instances
from deermind.spaces.interaction.task_facts import assessment_conditions
from pydantic import JsonValue

TASK = UUID(int=1)
METHOD = UUID(int=2)
SCOPE = UUID(int=3)


def ref(kind: str, identity: UUID) -> Ref:
    return Ref(owner="domain", type=kind, id=str(identity), version=1)


def instance(value: int, solution: UUID = METHOD, *, answer: bool = True) -> InstanceView:
    number = UUID(int=value)
    statement: dict[str, JsonValue] = {
        "schema_version": "1",
        "role": "statement",
        "source_refs": [],
        "data_tables": [],
        "blocks": [
            {
                "block_id": "text",
                "type": "paragraph",
                "provenance": {"source_refs": [], "transformation": "generated"},
                "payload": {"spans": [{"type": "text", "text": f"{value} 增加四分之一是多少？"}]},
            }
        ],
    }
    return InstanceView.model_validate(
        {
            "instance_ref": {"object_id": number, "version": 1},
            "is_deleted": False,
            "content": {
                "title": f"求 {value} 的新量",
                "task_ref": {"kind": "task", "object_id": TASK, "version": 1},
                "statement": statement,
                "answer_basis": {**statement, "role": "reference"} if answer else None,
                "reference_solutions": [
                    {
                        "reference_id": number,
                        "solution_ref": {"kind": "solution", "object_id": solution, "version": 1},
                        "content": {**statement, "role": "reference"},
                        "origin": "admin_authored",
                        "source_refs": [],
                    }
                ],
                "source_refs": [],
            },
        }
    )


def request() -> TaskSupplyRequested:
    basis = Ref(owner="interaction", type="input", id=str(SCOPE))
    return TaskSupplyRequested(
        request_ref=basis,
        supply_input_ref=basis,
        domain_id=SCOPE,
        activity_ref=Ref(owner="interaction", type="activity", id=str(SCOPE)),
        purpose="assessment",
        task_ref=ref("task", TASK),
        allowed_method_refs=[ref("solution", METHOD)],
        assessment_constraints_ref=basis,
        assessment_constraints=None,
        method_source_refs=[Ref(owner="product", type="chapter_association", id=str(SCOPE))],
        exposure_refs=[],
        exposed_instances=[],
        count=1,
        records=[],
    )


class TaskSupplyTests(TestCase):
    def test_course_item_freezes_the_actual_unit_and_only_assessable_practice_counts(self) -> None:
        req = request().model_copy(
            update={
                "course_id": UUID(int=14),
                "purpose": "practice",
                "claim_aspects": [
                    Ref(
                        owner="evaluation",
                        type="claim",
                        id=str(SCOPE),
                        revision=2,
                        path="independent",
                    )
                ],
            }
        )
        task = instance(10).content.task_ref
        fixed = question_snapshot(task, "求全班人数", "6 人占全班 2/9，全班有多少人？", "27 人")
        for allowed in (True, False):
            item, check = freeze_question(
                req,
                SCOPE,
                req.supply_input_ref,
                UUID(int=20),
                2,
                "q1",
                fixed,
                "6 人占全班 2/9，全班有多少人？",
                "27 人",
                allowed,
                datetime.now(UTC),
                link_event=UUID(int=21),
            )
            self.assertEqual(item.task_instance_ref.path, f"/supply/{check.artifact_id}")
            self.assertEqual(check.payload["unit_key"], "q1")
            conditions = assessment_conditions(task, item, "27 人")
            self.assertEqual(bool(conditions["assessment_targets"]), allowed)
            self.assertEqual(item.matched_method_refs, [])

    def test_temporary_example_shows_its_worked_solution_and_keeps_original_answer(self) -> None:
        req = request().model_copy(update={"course_id": UUID(int=14), "purpose": "example"})
        task = instance(10).content.task_ref
        fixed = question_snapshot(task, "求全班人数", "6 人占全班 2/9，全班有多少人？", "27 人")
        item, check = freeze_question(
            req,
            SCOPE,
            req.supply_input_ref,
            UUID(int=20),
            1,
            "whole",
            fixed,
            "6 人占全班 2/9，全班有多少人？",
            "27 人",
            True,
            datetime.now(UTC),
            generated_by=UUID(int=23),
            solution="每一份是 3 人，九份是 27 人。",
        )
        self.assertEqual(item.task_instance_ref.type, "generated_item")
        self.assertEqual(check.payload["answer_basis"], "27 人")
        self.assertIn("九份", str(check.payload["question"]))
        self.assertNotIn("九份", str(fixed.statement))

    def test_generated_question_requires_complete_independent_check(self) -> None:
        checks = QualityChecks(
            checks=[
                QuestionCheck(question_number=1, judgment="pass", reason="列式成立"),
                QuestionCheck(question_number=2, judgment="unknown", reason="条件不足"),
            ]
        )
        self.assertEqual(accepted_numbers(checks, 2), [1])
        self.assertEqual(accepted_numbers(checks, 3), [])
        self.assertEqual(
            accepted_numbers(QualityChecks(checks=[*checks.checks, checks.checks[0]]), 2), []
        )

    def test_one_missing_question_takes_first_verified_unseen_from_larger_batch(self) -> None:
        task = instance(10).content.task_ref
        old = GeneratedQuestion(
            title="旧题", statement="求甲", answer_basis="3", method_body="除法"
        )
        next_one = old.model_copy(update={"statement": "求乙"})
        extra = old.model_copy(update={"statement": "求丙"})
        batch = GeneratedQuestions(questions=[old, next_one, extra])
        checks = QualityChecks(
            checks=[
                QuestionCheck(question_number=i, judgment="pass", reason="已核对")
                for i in (1, 2, 3)
            ]
        )
        old_statement = question_snapshot(
            task, old.title, old.statement, old.answer_basis
        ).statement
        basis = Basis(
            scope_id=SCOPE,
            trigger_event_id=SCOPE,
            task=task,
            methods=[],
            existing=[],
            requested=request().model_copy(update={"course_id": SCOPE}),
            remaining=1,
            task_text={},
            method_text=[],
            seen_statements=[canonical_json(old_statement.model_dump(mode="json"))],
        )
        self.assertEqual(verified_questions(basis, batch, checks), ([], [next_one]))

    def test_generation_cannot_choose_method_outside_fixed_request(self) -> None:
        original = instance(20).content
        reference = original.reference_solutions[0]
        assert original.answer_basis is not None
        candidate = GeneratedQuestion(
            title=original.title,
            statement="20 增加四分之一是多少？",
            answer_basis="25",
            method_number=1,
            method_body="20 × (1 + 1/4) = 25",
        )
        question = materialize(candidate, original.task_ref, [reference.solution_ref], SCOPE, 1)
        self.assertEqual(question.reference_solutions[0].origin, "system_generated")
        self.assertEqual(question.reference_solutions[0].solution_ref, reference.solution_ref)
        self.assertEqual(
            question.reference_solutions[0].reference_id,
            materialize(candidate, original.task_ref, [reference.solution_ref], SCOPE, 1)
            .reference_solutions[0]
            .reference_id,
        )
        with self.assertRaisesRegex(ValueError, "outside the request"):
            materialize(candidate, original.task_ref, [], SCOPE, 1)

    def test_existing_question_must_match_method_and_purpose_and_be_unseen(self) -> None:
        stock = [instance(20), instance(24, UUID(int=9)), instance(28, answer=False), instance(32)]
        requested = request().model_copy(
            update={"exposed_instances": [ref("task_instance", UUID(int=20))]}
        )
        selected, unfilled = select_instances(requested, stock)
        self.assertIsNone(unfilled)
        self.assertEqual(
            [item.instance.instance_ref.object_id for item in selected], [UUID(int=32)]
        )

    def test_unknown_history_or_unverified_scope_does_not_supply_a_question(self) -> None:
        for fields, reason in (
            ({"exposed_instances": None}, "exposure_unknown"),
            ({"assessment_constraints": "要求新情境的迁移题"}, "requires_semantic_check"),
        ):
            selected, unfilled = select_instances(
                request().model_copy(update=fields), [instance(20)]
            )
            self.assertEqual(selected, [])
            assert unfilled is not None
            self.assertEqual(unfilled.reason, reason)
