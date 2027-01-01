"""第一节供题至评价的合同测试。所有响应固定，不调用供应商。"""

import json
from datetime import UTC, datetime
from unittest import IsolatedAsyncioTestCase
from unittest.mock import AsyncMock, Mock, patch
from uuid import UUID

from deermind.abstractions.events import Ref
from deermind.abstractions.question import ResponseItem
from deermind.bootstrap import supply_operation as supply
from deermind.spaces.domain.course_supply import freeze_question, question_snapshot
from deermind.spaces.domain.generated_tasks import (
    GeneratedQuestion,
    GeneratedQuestions,
    GeneratedUnit,
    IndependentAnswer,
    IndependentSolutions,
    QualityChecks,
    QuestionCheck,
    RequirementCheck,
)
from deermind.spaces.domain.public import CompletionRequirement, TaskDefinition, TaskRef
from deermind.spaces.domain.supply_generation import (
    Basis,
    bind_review_lines,
    coverage_passes,
    review_snapshot,
)
from deermind.spaces.evaluation.input_facts import CandidateTask
from deermind.spaces.evaluation.inputs import matches_review
from deermind.spaces.evaluation.public import ClaimRef
from pydantic import JsonValue
from test_task_supply import free_answers, request

from quality.prompt_lab.verification import run_for

TASK = TaskRef(kind="task", object_id=UUID(int=10), version=1)
CLAIM = Ref(owner="evaluation", type="claim", id=str(UUID(int=11)), path="independent", revision=1)
RULES = [
    CompletionRequirement(id="R1", text="画图表示平均分"),
    CompletionRequirement(id="R2", text="计算每份"),
]
DEF = TaskDefinition(name="平均分纸", capability_requirements=RULES)
BASIS = Basis(
    scope_id=UUID(int=15),
    trigger_event_id=UUID(int=16),
    task=TASK,
    requested=request().model_copy(
        update={"course_id": UUID(int=17), "claim_aspects": [CLAIM], "allowed_method_refs": []}
    ),
    task_text=DEF.model_dump(mode="json"),
    method_text=[],
    methods=[],
    existing=[],
    remaining=1,
    seen_statements=[],
)


def proposal(*prompts: str) -> GeneratedQuestion:
    return GeneratedQuestion(
        title="分纸",
        stem="把4/5张纸平均分给两个人。",
        units=[
            GeneratedUnit(
                prompt=prompt,
                draw="画" in prompt,
                answer="2/5",
                answer_basis="正确等分标记并求每份",
                solution="4/5÷2=2/5",
                responses=[ResponseItem(kind="free", key="a")],
                answer_key={},
            )
            for prompt in prompts
        ],
    )


def receipt(n: int = 1) -> QuestionCheck:
    return QuestionCheck(
        question_number=n,
        judgment="pass",
        reason="需画图并计算",
        extra_required=False,
        requirements=[
            RequirementCheck(id=r.id, mandatory=True, bypassable=False, lines=["L2"]) for r in RULES
        ],
    )


def answers(blocked: set[int], count: int) -> IndependentSolutions:
    return IndependentSolutions(
        results=[
            IndependentAnswer(
                question_number=n,
                solvable=n not in blocked,
                units=[] if n in blocked else free_answers("2/5"),
                reasoning="缺图" if n in blocked else "4/5÷2",
            )
            for n in range(1, count + 1)
        ]
    )


class SupplyTests(IsolatedAsyncioTestCase):
    def test_full_review_is_not_a_map_of_question_keys(self) -> None:
        for prompts in [
            ("请画图并计算。",),
            ("画图表示平均分。", "计算每份。"),
            ("请画图。", "结合前图计算并说明。"),
        ]:
            q = proposal(*prompts)
            check = receipt()
            if len(prompts) > 1:
                check.requirements[1].lines.append("L3")

            def passed(c: QuestionCheck, q: GeneratedQuestion = q) -> bool:
                fixed = bind_review_lines(
                    BASIS, QualityChecks(checks=[c]), [q.statement], cards=[q.card()]
                )
                return coverage_passes(BASIS, fixed.checks[0], q.statement, q.card())

            self.assertTrue(passed(check))
            first, last = check.requirements
            for patch_value in [
                {"extra_required": True},
                {"requirements": [last]},
                {"requirements": [first, first]},
                {"requirements": [first.model_copy(update={"mandatory": False}), last]},
                {"requirements": [first.model_copy(update={"bypassable": True}), last]},
                {"requirements": [first.model_copy(update={"lines": ["L99"]}), last]},
            ]:
                self.assertFalse(passed(check.model_copy(update=patch_value)))

    def test_published_review_bound_to_candidate_and_version(self) -> None:
        q = proposal("请画图并计算。")
        checks = bind_review_lines(
            BASIS, QualityChecks(checks=[receipt()]), [q.statement], cards=[q.card()]
        )
        question = question_snapshot(TASK, q.title, q.statement, q.answer_basis).model_copy(
            update={
                "card": q.card(),
                "answer_key": {"1": {}},
                "unit_bases": {"1": q.units[0].answer_basis},
            }
        )
        item, artifact = freeze_question(
            BASIS.requested,
            BASIS.trigger_event_id,
            CLAIM,
            UUID(int=22),
            1,
            "whole",
            question,
            q.statement,
            q.answer_basis,
            True,
            datetime.now(UTC),
            generated_by=UUID(int=23),
            reviewed_by=UUID(int=24),
            review=review_snapshot(BASIS, checks.checks[0], q.statement, q.card()),
        )
        target = CandidateTask(
            task_ref=TASK,
            claim_ref=ClaimRef(claim_id=UUID(CLAIM.id), revision=1),
            methods=[],
            aspect_codes=["independent"],
            gaps=[],
        )
        given = question.model_dump(mode="json")
        given["method_conditions"] = {
            "verified_aspect": "independent",
            "use_check_ref": item.use_check_ref.model_dump(mode="json"),
            "question_card": given["card"],
            "answer_basis": given["answer_basis"],
            "answer_key": given["answer_key"],
            "unit_bases": given["unit_bases"],
        }
        fixed = item.task_instance_ref
        self.assertTrue(matches_review(artifact.payload, given, fixed, target, DEF))
        for change in (
            {"version": 2},
            {"id": str(UUID(int=27))},
            {"path": "/supply/" + str(UUID(int=30))},
        ):
            self.assertFalse(
                matches_review(
                    artifact.payload, given, fixed.model_copy(update=change), target, DEF
                )
            )
        changes: tuple[dict[str, JsonValue], ...] = (
            {"review_candidate_ref": str(UUID(int=33))},
            {"review": {}},
            {"claim_aspects": []},
            {"review_digest": None},
        )
        for change in changes:
            self.assertFalse(
                matches_review({**artifact.payload, **change}, given, fixed, target, DEF)
            )

    async def test_skip_is_earned_and_numbers_do_not_shift(self) -> None:
        qs = GeneratedQuestions(questions=[proposal("画图并计算。")] * 3)
        solved = answers({2}, 3)
        blind = supply.blind_prompt(qs)
        self.assertNotIn("answer", blind)
        self.assertNotIn("R1", blind)
        review = json.loads(supply.review_prompt(BASIS, qs, solved))
        self.assertEqual(review["required_question_numbers"], [1, 3])
        for field in ["questions", "independent"]:
            self.assertEqual([r["question_number"] for r in review[field]], [1, 3])
        checked = QualityChecks(checks=[receipt(3), receipt(1)])
        result = supply.complete_checks(qs, solved, checked)
        self.assertEqual([c.judgment for c in result.checks], ["pass", "fail", "pass"])
        for invalid in (answers(set(), 3), answers({2}, 2)):
            with self.assertRaises(ValueError):
                supply.complete_checks(qs, invalid, checked)
        self.assertEqual(supply.review_prompt(BASIS, qs, answers({1, 2, 3}, 3)), "")

    async def test_all_blocked_finishes_once_without_review_or_regeneration(self) -> None:
        run = run_for(supply.GENERATE)
        answered = UUID(int=4)
        with (
            patch.object(
                supply.workflow,
                "execute_activity",
                AsyncMock(side_effect=[None, BASIS.model_dump_json(), "{}", "", None]),
            ) as activities,
            patch.object(
                supply, "execute_ai_task", AsyncMock(side_effect=[UUID(int=3), answered])
            ) as llm,
        ):
            await supply.SupplyWorkflow.run(Mock(), run.model_dump_json())
        self.assertEqual(
            [c.args[1].purpose for c in llm.await_args_list], ["generate_supply", "solve_supply"]
        )
        self.assertEqual(activities.await_args_list[-1].args[0], "domain.supply_commit")
        self.assertIsNone(activities.await_args_list[-1].kwargs["args"][2])

    async def test_first_parse_rejects_wrong_number(self) -> None:
        prompt = supply.review_prompt(
            BASIS, GeneratedQuestions(questions=[proposal("画图并计算。")]), answers(set(), 1)
        )
        handle = Mock()
        handle.input.prompt = prompt
        for checks in ([receipt(), receipt()], [receipt(2)], []):
            with self.assertRaises(ValueError):
                supply.check_result(handle, QualityChecks(checks=checks))
        check = receipt()
        for patch_value in [
            {"requirements": list[RequirementCheck]()},
            {"requirements": [check.requirements[0]] * 2},
        ]:
            with self.assertRaises(ValueError):
                supply.check_result(
                    handle, QualityChecks(checks=[check.model_copy(update=patch_value)])
                )
        raw = check.model_dump()
        del raw["extra_required"]
        with self.assertRaises(ValueError):
            QuestionCheck.model_validate(raw)
        raw = check.model_dump()
        del raw["requirements"][0]["mandatory"]
        with self.assertRaises(ValueError):
            QuestionCheck.model_validate(raw)

    async def test_bank_selection_reduces_gap_without_marking_questions_seen(self) -> None:
        activity = Mock()
        basis = BASIS.model_copy(update={"remaining": 2, "seen_statements": ["旧题"]})
        activity.service.basis = AsyncMock(return_value=basis)
        activity.bank_checks = AsyncMock(return_value=(basis, QualityChecks(checks=[receipt()])))
        unit = Mock()
        unit.question_text.return_value = "已选题"
        with patch.object(supply, "reviewed_bank", return_value=[(unit, receipt())]):
            raw = await supply.SupplyActivities.after_bank(
                activity, run_for(supply.GENERATE).model_dump_json(), ["1"]
            )
        ctx = Basis.model_validate_json(raw).question_context()
        self.assertEqual(ctx["already_selected"], ["已选题"])
        self.assertEqual(ctx["seen_statements"], ["旧题"])
        self.assertEqual(ctx["remaining"], 1)

    async def test_transfer_uses_one_role_per_request(self) -> None:
        data: dict[str, JsonValue] = {
            "active_aspect": "transfer",
            "anchor_refs": {"independent": {}, "A": {}},
        }

        def parts() -> list[str]:
            return supply.supply_parts(
                supply.GENERATE.name, "generate_candidates", json.dumps(data)
            )

        self.assertIn("A", parts())
        self.assertNotIn("B", parts())
        data["anchor_refs"] = {"independent": {}, "A": {}, "B": {}}
        with self.assertRaises(ValueError):
            parts()
