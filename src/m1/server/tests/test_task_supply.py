"""已存题目按固定 Task、方法、用途和学生接触事实筛选。"""

from datetime import UTC, datetime
from unittest import IsolatedAsyncioTestCase, TestCase
from unittest.mock import AsyncMock, MagicMock, Mock, patch
from uuid import UUID

from deermind.abstractions.encoding import canonical_json
from deermind.abstractions.events import EventPayload, InlineContent, PreparedEvents, Ref
from deermind.abstractions.task_supply import TaskSupplyRequested
from deermind.bootstrap.events import event_store
from deermind.foundation.system.events.attachments import FactAttachments
from deermind.spaces.domain import supply_facts
from deermind.spaces.domain.bank_queries import BankSupplyUnit
from deermind.spaces.domain.course_supply import freeze_question, question_snapshot
from deermind.spaces.domain.generated_tasks import (
    GeneratedQuestion,
    GeneratedQuestions,
    GeneratedUnit,
    IndependentAnswer,
    IndependentSolutions,
    QualityChecks,
    QuestionCheck,
    accepted_numbers,
    materialize,
)
from deermind.spaces.domain.item_bank import facts as bank_facts
from deermind.spaces.domain.item_bank.public import GeneratedOrigin
from deermind.spaces.domain.public import InstanceView
from deermind.spaces.domain.supply_generation import (
    Basis,
    GenerateSupply,
    bind_review_lines,
    coverage_passes,
    question_lines,
    review_snapshot,
    reviewed_bank,
    verified_questions,
)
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

    def test_runtime_checks_only_accept_requirements_observable_in_this_unit(self) -> None:
        unit = BankSupplyUnit(
            item_id=SCOPE,
            item_version=2,
            unit_key="first",
            title="平均分",
            statement="半块饼分成三份。",
            prompt="画图，并算出每份大小。",
            answer_basis="1/6",
            solution="每份 1/6。",
            generated_from=None,
        )
        claim = Ref(owner="evaluation", type="claim", id=str(SCOPE), revision=1, path="independent")
        basis = Basis(
            scope_id=SCOPE,
            trigger_event_id=SCOPE,
            requested=request().model_copy(update={"course_id": SCOPE, "claim_aspects": [claim]}),
            task=instance(1).content.task_ref,
            methods=[],
            existing=[],
            remaining=1,
            task_text={"requirements": [{"id": "r1"}, {"id": "r2"}]},
            method_text=[],
            seen_statements=[],
            bank_units=[unit],
        )
        first, second = question_lines(unit.question_text())
        result = QuestionCheck(
            question_number=1,
            judgment="pass",
            reason="题面要求两项产出",
            coverage={"r1": [second], "r2": [first, second]},
        )
        short = result.model_copy(update={"coverage": {"r1": ["L2"], "r2": ["L1", "L2"]}})
        checked = bind_review_lines(basis, QualityChecks(checks=[short]), [unit.question_text()])
        practice = basis.model_copy(
            update={
                "requested": basis.requested.model_copy(
                    update={"purpose": "practice", "claim_aspects": []}
                )
            }
        )
        # 不评价的练习不冻结模型多报的覆盖行，更不能因此产生评价证据。
        unscored = bind_review_lines(
            practice, QualityChecks(checks=[short]), [unit.question_text()]
        )
        self.assertEqual(unscored.checks[0].coverage, {})
        self.assertTrue(reviewed_bank(practice, unscored))
        self.assertEqual(checked.checks, [result])
        self.assertFalse(coverage_passes(basis, checked.checks[0], unit.question_text() + "已换题"))
        self.assertEqual(reviewed_bank(basis, QualityChecks(checks=[result])), [(unit, result)])
        self.assertEqual(
            review_snapshot(basis, result, unit.question_text())["coverage"],
            {"r1": "画图，并算出每份大小。", "r2": "半块饼分成三份。 … 画图，并算出每份大小。"},
        )
        self.assertFalse(coverage_passes(basis, result, unit.question_text() + "材料变更"))
        for quotes in (
            {"r1": [second]},
            {"r1": [second], "r2": ["L3-bad"]},
            {"r1": [], "r2": [first]},
        ):
            self.assertFalse(
                coverage_passes(
                    basis, result.model_copy(update={"coverage": quotes}), unit.question_text()
                )
            )
        for aspect in ("transfer", "understanding"):
            req = basis.requested.model_copy(
                update={"claim_aspects": [claim.model_copy(update={"path": aspect})]}
            )
            fixed = basis.model_copy(
                update={
                    "requested": req,
                    "task_text": {
                        **basis.task_text,
                        "assessment_requirements": {
                            "understanding": "解释机制",
                            "transfer": "改变关系",
                        },
                    },
                }
            )
            context = fixed.question_context()
            task_text = context["task_text"]
            assert isinstance(task_text, dict)
            self.assertEqual(
                task_text["assessment_requirements"],
                {aspect: "解释机制" if aspect == "understanding" else "改变关系"},
            )
            self.assertEqual("requirements" in task_text, aspect != "understanding")
            self.assertFalse(coverage_passes(fixed, result, unit.question_text()))
            quotes = (
                {**result.coverage, aspect: [first]} if aspect == "transfer" else {aspect: [first]}
            )
            self.assertTrue(
                coverage_passes(
                    fixed, result.model_copy(update={"coverage": quotes}), unit.question_text()
                )
            )

    def test_one_missing_question_takes_first_verified_unseen_from_larger_batch(self) -> None:
        task = instance(10).content.task_ref
        old = GeneratedQuestion(
            title="旧题",
            stem="",
            units=[
                GeneratedUnit(prompt="求甲", answer="3", answer_basis="结果正确", solution="除法")
            ],
        )
        next_one = old.model_copy(
            update={"units": [old.units[0].model_copy(update={"prompt": "求乙"})]}
        )
        extra = old.model_copy(
            update={"units": [old.units[0].model_copy(update={"prompt": "求丙"})]}
        )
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
        self.assertEqual(verified_questions(basis, batch, checks, banked={"求乙"}), ([], [extra]))
        self.assertEqual(
            verified_questions(basis, batch, checks, banked={"求乙", "求丙"}), ([], [])
        )

    def test_generation_cannot_choose_method_outside_fixed_request(self) -> None:
        original = instance(20).content
        reference = original.reference_solutions[0]
        assert original.answer_basis is not None
        candidate = GeneratedQuestion(
            title=original.title,
            stem="",
            method_number=1,
            units=[
                GeneratedUnit(
                    prompt="20 增加四分之一是多少？",
                    answer="25",
                    answer_basis="25",
                    solution="20 × (1 + 1/4) = 25",
                )
            ],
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


class GeneratedIntakeTests(IsolatedAsyncioTestCase):
    def test_ambiguous_structure_and_conflicting_answers_block_supply(self) -> None:
        unit = GeneratedUnit(
            prompt="算出正确的商。", answer="10/9", answer_basis="等值即可", solution="5/6 × 4/3"
        )
        q = GeneratedQuestion(title="分数除法", stem="5/6 ÷ 3/4", units=[unit])
        for stem in (unit.prompt, "(1) 找错 (2) 改正"):
            with self.assertRaises(ValueError):
                GeneratedQuestion(title=q.title, stem=stem, units=q.units)
        with self.assertRaises(ValueError):
            GeneratedQuestion(
                title=q.title, stem="", units=[unit.model_copy(update={"depends_on": [1]})]
            )
        solved = IndependentAnswer(
            question_number=1, solvable=True, answers=["20/18"], reasoning="乘倒数"
        )
        proof = IndependentSolutions(results=[solved])
        self.assertTrue(proof.accepts(1, q))
        for result in (
            [],
            [solved, solved],
            [solved.model_copy(update={"answers": ["16/15"]})],
            [solved.model_copy(update={"solvable": False})],
            [solved.model_copy(update={"answers": []})],
        ):
            self.assertFalse(IndependentSolutions(results=result).accepts(1, q))
        self.assertFalse(proof.accepts(1, q.model_copy(update={"stem": "根据下图作答"})))

    def test_generated_card_preserves_dependency_and_hides_private_fields(self) -> None:
        first = GeneratedUnit(
            prompt="错在哪一步？", answer="第一步", answer_basis="说明理由", solution="错取倒数"
        )
        second = GeneratedUnit(
            prompt="写出正确等式。",
            depends_on=[1],
            answer="10/9",
            answer_basis="正确的商",
            solution="乘倒数",
        )
        q = GeneratedQuestion(title="纠错", stem="5/6 ÷ 3/4 = 6/5 × 4/3", units=[first, second])
        short = IndependentAnswer(
            question_number=1, solvable=True, answers=["第一步"], reasoning="误取倒数"
        )
        split = IndependentSolutions(
            results=[short, short.model_copy(update={"question_number": 2, "answers": ["10/9"]})]
        )
        self.assertFalse(split.accepts(1, q))
        combined = IndependentSolutions(
            results=[short.model_copy(update={"answers": ["第一步", "10/9"]})]
        )
        self.assertTrue(combined.accepts(1, q))
        content = q.content(SCOPE, UUID(int=95))
        self.assertEqual(content.card(None), content.card("2"))
        self.assertEqual(len(content.card("1").questions), 1)
        self.assertNotIn("10/9", content.card(None).model_dump_json())
        self.assertEqual(content.solutions[1].unit_keys, ["2"])

    async def test_first_issue_stores_pending_item_and_original_use_in_one_event_batch(
        self,
    ) -> None:
        course, check = UUID(int=24), UUID(int=25)
        events, sources = event_store(), AsyncMock()
        generation = GenerateSupply(
            MagicMock(), events, FactAttachments(Mock(), Mock()), "test", None, sources
        )
        basis = Basis(
            scope_id=SCOPE,
            trigger_event_id=UUID(int=26),
            task=instance(10).content.task_ref,
            methods=[],
            existing=[],
            requested=request().model_copy(update={"course_id": course}),
            remaining=1,
            task_text={},
            method_text=[],
            seen_statements=[],
        )
        proposal = GeneratedQuestion(
            title="分巧克力",
            stem="半块分三份。",
            units=[
                GeneratedUnit(
                    prompt="每份多大？",
                    answer="1/6 块",
                    answer_basis="按整块计算",
                    solution="1/2 ÷ 3 = 1/6",
                )
            ],
        )
        run = Mock(execution_id=UUID(int=42))
        work = Mock(scope_id=SCOPE, input_ref=ref("supply_input", SCOPE), state="running")
        questions = GeneratedQuestions(questions=[proposal])
        checks = QualityChecks(
            checks=[QuestionCheck(question_number=1, judgment="pass", reason="已核对")]
        )
        module = "deermind.spaces.domain.supply_generation"
        with (
            patch(f"{module}.store.load", return_value=work),
            patch(f"{module}.store.lock_owned", side_effect=[work, Mock(state="completed")]),
            patch(f"{module}.store.active"),
            patch(f"{module}.commands.complete") as completed,
            patch(f"{module}.previously_banked_statements", return_value=set()),
            patch(f"{module}.lock_scope_sequence", return_value=0),
            patch.object(generation, "_basis", return_value=basis),
            patch.object(events, "append", return_value=[]) as append,
        ):
            await generation.save(run, questions, checks, check)
            await generation.save(run, questions, checks, check)
            sources.domain.assert_awaited_once()
            append.assert_awaited_once()
            completed.assert_awaited_once()
            assert append.await_args is not None
            prepared = append.await_args.args[2]
            assert isinstance(prepared, PreparedEvents)
        checked, queued, supplied = prepared.drafts
        self.assertEqual(
            (checked.event_type, queued.event_type), (supply_facts.CHECKED, bank_facts.EVENT)
        )
        self.assertEqual((queued.scope_id, supplied.scope_id), (course, SCOPE))
        record = EventPayload.model_validate_json(canonical_json(queued.payload)).records[0]
        assert isinstance(record.content, InlineContent)
        pending = bank_facts.BankChange.model_validate_json(canonical_json(record.content.value))
        assert pending.content is not None and isinstance(pending.content.source, GeneratedOrigin)
        self.assertEqual((pending.status, pending.selected_version), ("draft", None))
        self.assertTrue(pending.content.structured)
        self.assertEqual(pending.content.statement, proposal.stem)
        self.assertEqual(pending.content.units[0].prompt, "每份多大？")
        self.assertEqual(pending.content.units[0].answer_basis, proposal.units[0].answer_basis)
        self.assertEqual(pending.content.solutions[0].content, proposal.method_body)
        result = EventPayload.model_validate_json(
            canonical_json({"records": supplied.payload["records"]})
        ).records[0]
        assert isinstance(result.content, InlineContent)
        batch = supply_facts.SupplyBatch.model_validate_json(canonical_json(result.content.value))
        (item,) = batch.items
        self.assertEqual(item.source, "generated")
        self.assertEqual(str(pending.item_id), item.task_instance_ref.id)
        self.assertEqual(str(pending.content.source.check_id), item.use_check_ref.id)
