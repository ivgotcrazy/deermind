"""基准题的可见材料、裁决、重审范围与发布门槛。"""

import json
from unittest import TestCase
from uuid import uuid4

from deermind.abstractions.question import ResponseItem
from deermind.foundation.system.public.errors import RequestError
from deermind.product.materials.anchor_jobs import confirmation_block, revise
from deermind.product.materials.anchor_release import verify
from deermind.product.materials.anchors import (
    Step,
    apply_step,
    approval_key,
    change_error,
    checks,
    decisions,
    next_step,
    reconcile,
    wrong_arithmetic,
)
from deermind.product.public.anchors import (
    AnchorAudit,
    AnchorCommand,
    Assessment,
    Card,
    ChangeProof,
    Choice,
    Finding,
    Part,
    Solve,
    TypeBasis,
)
from deermind.product.public.material_editions import (
    CapabilityRequirement,
    ContentNode,
    DraftAssessment,
    ModelKnowledge,
    ModelTask,
    TeachingModel,
)


class AnchorTests(TestCase):
    def setUp(self) -> None:
        self.task = ModelTask(
            key="t",
            name="求整体",
            description="已知部分量与分率求整体量",
            chapter_id=uuid4(),
            source_nodes=[uuid4()],
            task_type="knowledge_application",
            knowledge_key=None,
            capability_requirements=[CapabilityRequirement(id="R1", text="列式并计算")],
            assessment_requirements=DraftAssessment(understanding=None, transfer_constraint=None),
        )
        self.model = TeachingModel(knowledge=[], tasks=[self.task])
        self.card = Card(
            title="求总本数",
            stem="故事书24本，占总数的3/8。",
            parts=[
                Part(
                    responses=[ResponseItem(key="r1", kind="free")],
                    answer_key={},
                    prompt="列式计算共有多少本。",
                    answer="64本",
                    basis="算式与结果",
                    solution="24÷3/8=64",
                )
            ],
        )
        self.blind = Solve(answers=["64本"], responses={"1": {"r1": "64本"}}, issue="")
        self.rows = reconcile(self.model, [], [])
        self.audit = AnchorAudit(
            change=None,
            issue="",
            findings=[
                Finding(code=code, verdict="pass", evidence="题中要求列式计算")
                for code in checks(self.task, "independent", self.card)
            ],
        )
        self.rows[0] = self.rows[0].model_copy(
            update={
                "status": "accepted",
                "card": self.card,
                "audit": self.audit,
                "blind": self.blind,
            }
        )
        self.rows[0] = self.rows[0].model_copy(
            update={"reviewer": str(uuid4()), "approval": approval_key(self.rows[0])}
        )
        self.rows = reconcile(self.model, [], self.rows)

    def advance(self, choices: list[Choice]) -> Step:
        step = next_step(self.model, [], self.rows)
        assert step
        self.rows = apply_step(
            self.model, self.rows, step, Assessment(choices=choices).model_dump_json()
        )
        return step

    def exclude(self) -> list[Choice]:
        return [
            Choice(
                role=k,
                decision="exclude",
                constraint="列式并计算",
                criterion=k + "1",
                reason="只能换数字，不能引入新的必要判断",
            )
            for k in ("A", "B", "C")
        ]

    def test_exclusion_evidence_must_belong_to_current_role_and_task(self) -> None:
        for patch in (
            {"constraint": None},
            {"constraint": "题卡中的数字"},
            {"criterion": "B1"},
            {"criterion": "G6"},
            {"criterion": "A4"},
        ):
            choices = self.exclude()
            choices[0] = choices[0].model_copy(update=patch)
            with self.assertRaises(ValueError):
                self.advance(choices)
        self.advance(self.exclude())
        choices = self.exclude()
        choices[0] = choices[0].model_copy(update={"criterion": "G2"})
        self.advance(choices)
        self.assertEqual(self.rows[1].status, "excluded")

    def test_blocked_answer_even_with_matching_number_stops_review(self) -> None:
        self.rows[0] = self.rows[0].model_copy(update={"status": "waiting", "blind": None})
        step = next_step(self.model, [], self.rows)
        assert step
        payload = self.blind.model_dump()
        payload.update(blocked={"1": ["r1"]}, issue="需在给定底图涂色，底图缺失")
        rows = apply_step(self.model, self.rows, step, json.dumps(payload))
        self.assertEqual(rows[0].status, "review")
        self.assertIn("底图", rows[0].reason)
        self.assertIsNone(next_step(self.model, [], rows))
        payload["blocked"] = {"2": ["r1"]}
        with self.assertRaises(ValueError):
            apply_step(self.model, self.rows, step, json.dumps(payload))

    def test_requires_two_exclusions_and_every_role(self) -> None:
        self.advance(self.exclude())
        with self.assertRaises(RequestError):
            verify(self.model, self.rows)
        step = self.advance(self.exclude())
        self.assertEqual(step.purpose, "anchor_counter")
        self.assertNotIn("只能换数字", step.prompt)
        self.assertEqual(verify(self.model, self.rows), {"t": False})
        with self.assertRaises(RequestError):
            verify(self.model, self.rows[:-1])

    def test_every_unit_needs_current_card_approval(self) -> None:
        """同册两个单元都阻止自动通过，修订答案后原确认无效。"""
        unit = ContentNode(
            node_id=uuid4(),
            parent_id=None,
            node_kind="unit",
            sibling_order=1,
            content=None,
            covered_page_ids=[],
        )
        section = unit.model_copy(
            update={
                "node_id": self.task.chapter_id,
                "parent_id": unit.node_id,
                "node_kind": "section",
            }
        )
        other = unit.model_copy(update={"node_id": uuid4(), "sibling_order": 2})
        nodes = [other, section, unit]
        rows = reconcile(self.model, nodes, [])
        rows[0] = rows[0].model_copy(update={"card": self.card, "blind": self.blind})
        step = next_step(self.model, nodes, rows)
        assert step
        rows = apply_step(self.model, rows, step, self.audit.model_dump_json())
        self.assertEqual(rows[0].status, "confirmation")
        self.assertIsNone(next_step(self.model, nodes, rows))
        cmd = AnchorCommand(
            request_id=uuid4(),
            revision=1,
            generation=1,
            task="t",
            role="independent",
            action="confirm",
            card=self.card,
        )
        changed = self.card.model_copy(
            update={"parts": [self.card.parts[0].model_copy(update={"answer": "六十四本"})]}
        )
        with self.assertRaises(RequestError):
            revise(rows, cmd.model_copy(update={"card": changed}), uuid4())
        self.assertEqual(confirmation_block(rows[0]), "")
        for key in ("blind", "audit", "card"):
            incomplete = rows[0].model_copy(update={key: None})
            self.assertTrue(confirmation_block(incomplete))
            with self.assertRaises(RequestError):
                revise([incomplete], cmd, uuid4())
        revise(rows, cmd, uuid4())
        rows = reconcile(self.model, nodes, rows)
        self.assertEqual(rows[0].status, "accepted")
        self.rows = rows
        self.advance(self.exclude())
        self.advance(self.exclude())
        self.assertEqual(verify(self.model, self.rows), {"t": False})
        self.rows[0] = self.rows[0].model_copy(update={"card": changed})
        with self.assertRaises(RequestError):
            verify(self.model, self.rows)
        self.assertNotEqual(reconcile(self.model, nodes, self.rows)[0].status, "accepted")
        later = section.model_copy(update={"parent_id": other.node_id})
        self.assertTrue(
            all(a.requires_confirmation for a in reconcile(self.model, [unit, other, later], []))
        )

    def test_counterexample_and_uncertainty_both_trigger_generation(self) -> None:
        for decision in ("try", "uncertain"):
            self.rows = reconcile(self.model, [], self.rows[:1])
            self.advance(self.exclude())
            answer = self.exclude()
            answer[0] = answer[0].model_copy(update={"decision": decision})
            self.advance(answer)
            step = next_step(self.model, [], self.rows)
            assert step
            self.assertEqual((step.role, step.purpose), ("A", "anchor_generate"))

    def test_human_decision_retains_semantic_dispute_and_expires_on_edit(self) -> None:
        """误报须留理由，确认不抹去原意见，修订和重出不能继承签字。"""
        self.rows[0] = self.rows[0].model_copy(
            update={"requires_confirmation": True, "status": "waiting"}
        )
        step = next_step(self.model, [], self.rows)
        assert step
        findings = [
            f.model_copy(update={"verdict": "fail", "evidence": "疑似限定解法"})
            if f.code == "B3"
            else f
            for f in self.audit.findings
        ]
        audit = self.audit.model_copy(update={"findings": findings})
        rows = apply_step(self.model, self.rows, step, audit.model_dump_json())
        self.assertEqual(rows[0].status, "confirmation")
        cmd = AnchorCommand(
            request_id=uuid4(),
            revision=1,
            generation=1,
            task="t",
            role="independent",
            action="confirm",
            card=self.card,
        )
        with self.assertRaises(RequestError):
            revise(rows, cmd, uuid4())
        actor = uuid4()
        revise(rows, cmd.model_copy(update={"reason": "列式未限定算法"}), actor)
        self.assertEqual(rows[0].reviewer, str(actor))
        self.assertEqual(rows[0].audit, audit)
        self.assertEqual(rows[0].approval_note, "列式未限定算法")
        self.rows = rows
        self.advance(self.exclude())
        self.advance(self.exclude())
        self.assertEqual(verify(self.model, self.rows), {"t": False})
        for action in ("edit", "regenerate"):
            updated = list(self.rows)
            revise(updated, cmd.model_copy(update={"action": action}), actor)
            self.assertFalse(updated[0].approval)
            self.assertTrue(updated[0].requires_confirmation)
            with self.assertRaises(RequestError):
                verify(self.model, updated)

    def test_confirmation_cannot_override_unavailable_material_or_bad_math(self) -> None:
        """明确缺图、错算均禁止确认；自绘与文字表格不依赖附件。"""
        for stem, bad, expected in [
            ("下面两小题各有一张方格图。", False, "review"),
            ("故事书24本，占总数的3/8。", True, "review"),
            ("请自己画一张方格图。", False, "confirmation"),
            ("表格如下\n|甲|乙|\n|---|---|\n|1|2|", False, "confirmation"),
        ]:
            card = self.card.model_copy(update={"stem": stem})
            if bad:
                card = card.model_copy(
                    update={"parts": [card.parts[0].model_copy(update={"answer": "24÷3/8=7"})]}
                )
            self.rows[0] = self.rows[0].model_copy(
                update={"card": card, "requires_confirmation": True, "status": "waiting"}
            )
            step = next_step(self.model, [], self.rows)
            assert step
            result = apply_step(self.model, self.rows, step, self.audit.model_dump_json())
            self.assertEqual(result[0].status, expected)
            if expected == "review":
                cmd = AnchorCommand(
                    request_id=uuid4(),
                    revision=1,
                    generation=1,
                    task="t",
                    role="independent",
                    action="confirm",
                    reason="强行确认",
                    card=card,
                )
                with self.assertRaises(RequestError):
                    revise(result, cmd, uuid4())

    def test_duplicate_types_and_incomplete_audit_are_rejected(self) -> None:
        choices = self.exclude()
        with self.assertRaises(ValueError):
            self.advance([choices[1], *choices[1:]])
        self.rows[0] = self.rows[0].model_copy(update={"status": "waiting"})
        step = next_step(self.model, [], self.rows)
        assert step
        with self.assertRaises(ValueError):
            apply_step(
                self.model,
                self.rows,
                step,
                AnchorAudit(change=None, issue="", findings=[]).model_dump_json(),
            )

    def test_blind_solver_never_sees_key_or_solution(self) -> None:
        self.rows[0] = self.rows[0].model_copy(update={"status": "waiting", "blind": None})
        step = next_step(self.model, [], self.rows)
        assert step
        self.assertEqual(step.purpose, "anchor_solve")
        self.assertEqual(
            set(json.loads(step.prompt)),
            {"questions", "stem", "question_count", "question_type", "pictures"},
        )
        self.assertNotIn("64", step.prompt)
        with self.assertRaises(ValueError):
            apply_step(
                self.model,
                self.rows,
                step,
                Solve(answers=[], responses={}, issue="").model_dump_json(),
            )

    def test_change_requires_new_verbatim_evidence(self) -> None:
        proof = ChangeProof(
            kind="representation", quote="故事书24本", test="移去图", consequence="无法求分率"
        )
        audit = self.audit.model_copy(update={"change": proof})
        same = self.rows[1].model_copy(update={"card": self.card})
        self.assertTrue(change_error(same, self.rows[0], audit))
        other = same.model_copy(update={"card": self.card.model_copy(update={"stem": "■ ■ □ □"})})
        self.assertTrue(change_error(other, self.rows[0], audit))
        self.assertFalse(
            change_error(
                other,
                self.rows[0],
                audit.model_copy(update={"change": proof.model_copy(update={"quote": "■ ■ □ □"})}),
            )
        )

    def test_duplicate_card_and_stale_proof_block_publish(self) -> None:
        self.rows[1] = self.rows[0].model_copy(update={"role": "A", "applicability": "applicable"})
        self.rows[1] = self.rows[1].model_copy(update={"approval": approval_key(self.rows[1])})
        with self.assertRaises(RequestError) as exc:
            decisions(self.rows, ["t"])
        self.assertIn("兼任", str(exc.exception))
        changed = self.model.model_copy(
            update={"tasks": [self.task.model_copy(update={"description": "判断分率"})]}
        )
        self.assertTrue(all(a.status == "waiting" for a in reconcile(changed, [], self.rows)))

    def test_name_and_transfer_constraint_have_different_scope(self) -> None:
        self.advance(self.exclude())
        self.advance(self.exclude())
        renamed = self.task.model_copy(update={"name": "求总量"})
        self.assertEqual(
            reconcile(self.model.model_copy(update={"tasks": [renamed]}), [], self.rows), self.rows
        )
        changed = self.task.model_copy(
            update={
                "assessment_requirements": DraftAssessment(
                    understanding=None, transfer_constraint="不换图"
                )
            }
        )
        fresh = reconcile(self.model.model_copy(update={"tasks": [changed]}), [], self.rows)
        self.assertEqual(fresh[0], self.rows[0])
        self.assertTrue(all(a.initial is None and a.status == "waiting" for a in fresh[1:]))

    def test_exclusion_must_address_counterexample(self) -> None:
        self.advance(self.exclude())
        choices = self.exclude()
        choices[0] = Choice(role="A", decision="try", reason="可用线段图")
        self.advance(choices)
        cmd = AnchorCommand(
            request_id=uuid4(),
            revision=1,
            generation=1,
            task="t",
            role="A",
            action="exclude",
            reason="A1 所有条件均为文字直述",
            type_basis=TypeBasis.model_validate(
                {
                    "criterion": "A1",
                    "constraint": "只允许文字直述",
                    "necessity": "不允许图表",
                }
            ),
        )
        with self.assertRaises(RequestError):
            revise(self.rows, cmd, uuid4())
        revise(self.rows, cmd.model_copy(update={"response": "约束不允许使用图表"}), uuid4())
        self.assertFalse(verify(self.model, self.rows)["t"])
        with self.assertRaises(RequestError):
            revise(self.rows, cmd.model_copy(update={"role": "independent"}), uuid4())

    def test_known_bad_equation_cannot_be_approved_by_model(self) -> None:
        self.assertFalse(wrong_arithmetic("24÷3/8=64"))
        self.assertTrue(wrong_arithmetic("24÷0=64"))
        bad = self.card.model_copy(
            update={"parts": [self.card.parts[0].model_copy(update={"solution": "24÷3/8=9"})]}
        )
        self.rows[0] = self.rows[0].model_copy(update={"card": bad, "status": "waiting"})
        step = next_step(self.model, [], self.rows)
        assert step
        result = apply_step(self.model, self.rows, step, self.audit.model_dump_json())
        self.assertEqual(result[0].status, "review")
        self.assertEqual(result[0].attempt, self.rows[0].attempt)
        self.assertIsNone(next_step(self.model, [], result))

    def test_confirmed_type_cannot_be_excluded_after_reject(self) -> None:
        self.advance(self.exclude())
        choices = self.exclude()
        choices[0] = Choice(role="A", decision="try", reason="改用线段图")
        self.advance(choices)
        cmd = AnchorCommand(
            request_id=uuid4(),
            revision=1,
            generation=1,
            task="t",
            role="A",
            action="mark_applicable",
        )
        revise(self.rows, cmd, uuid4())
        revise(self.rows, cmd.model_copy(update={"action": "reject", "reason": "缺图"}), uuid4())
        self.assertEqual(self.rows[1].applicability, "applicable")
        with self.assertRaises(RequestError):
            revise(
                self.rows,
                cmd.model_copy(
                    update={
                        "action": "exclude",
                        "reason": "G6 图片未能完整显示",
                        "response": "缺图",
                    }
                ),
                uuid4(),
            )
        with self.assertRaises(RequestError):
            verify(self.model, self.rows)

    def test_explicit_positive_operands_override_unanimous_pass(self) -> None:
        kc = ModelKnowledge(
            key="k",
            name="比较",
            meaning="比较商和被除数",
            applicability="只适用于被除数为正数、除数为正数的情形",
        )
        model = TeachingModel(
            knowledge=[kc], tasks=[self.task.model_copy(update={"knowledge_key": "k"})]
        )
        for text, expected in (
            ("0÷3/5", "review"),
            ("(-6)÷1", "review"),
            ("8/11÷(-1/2)", "review"),
            ("10÷0.5", "confirmation"),
            ("6÷3/5", "confirmation"),
        ):
            rows = reconcile(model, [], [])
            rows[0] = rows[0].model_copy(
                update={"card": self.card.model_copy(update={"stem": text}), "blind": self.blind}
            )
            step = next_step(model, [], rows)
            assert step
            self.assertEqual(
                apply_step(model, rows, step, self.audit.model_dump_json())[0].status,
                expected,
                text,
            )

    def test_transfer_needs_separate_approval_and_unchanged_evidence(self) -> None:
        choices = self.exclude()
        choices[0] = choices[0].model_copy(
            update={"decision": "try", "reason": "表格中提取必要分率"}
        )
        self.advance(choices)
        self.advance(choices[1:])
        card = self.card.model_copy(
            update={"stem": "故事书24本，表中故事书占全部图书的比例为3/8。"}
        )
        self.rows[1] = self.rows[1].model_copy(update={"card": card, "blind": self.blind})
        step = next_step(self.model, [], self.rows)
        assert step
        audit = AnchorAudit(
            change=ChangeProof(
                kind="representation", quote="表中故事书", test="移去表格", consequence="无法求分率"
            ),
            issue="",
            findings=[
                Finding(code=c, verdict="pass", evidence="从表格找出分率")
                for c in checks(self.task, "A", card)
            ],
        )
        rows = apply_step(self.model, self.rows, step, audit.model_dump_json())
        self.assertEqual(rows[1].status, "confirmation")
        with self.assertRaises(RequestError):
            verify(self.model, rows)
        cmd = AnchorCommand(
            request_id=uuid4(),
            revision=1,
            generation=1,
            task="t",
            role="A",
            action="confirm",
            card=card,
        )
        revise(rows, cmd, uuid4())
        self.assertEqual(verify(self.model, rows), {"t": True})
        rows[1] = rows[1].model_copy(
            update={"initial": choices[0].model_copy(update={"reason": "变化依据已更新"})}
        )
        with self.assertRaises(RequestError):
            verify(self.model, rows)

    def test_formal_prompts_are_role_specific_and_all_parts_resolve(self) -> None:
        from deermind.bootstrap.book_operation import ANCHORS, anchor_parts
        from deermind.bootstrap.prompts import configure_prompts

        library = configure_prompts()
        for purpose in ANCHORS:
            values: set[str] = set()
            for role in ("independent", "A", "B", "C"):
                body = library.read(purpose.prompt_ref, anchor_parts(purpose.name, role))
                self.assertNotIn("<!-- shared:", body)
                values.add(body)
            self.assertEqual(
                len(values), 4 if purpose.name in {"anchor_generate", "anchor_review"} else 1
            )
        self.assertEqual(anchor_parts("anchor_generate", "independent", 1), ["instructions"])

    def test_drawing_channel_bound_to_preview_and_approval(self) -> None:
        from deermind.product.materials.anchors import card_blocker, public_card

        card = self.card.model_copy(
            update={"parts": [self.card.parts[0].model_copy(update={"prompt": "请画图说明。"})]}
        )
        self.assertTrue(card_blocker(card))
        marked = card.model_copy(
            update={"parts": [card.parts[0].model_copy(update={"draw": True})]}
        )
        self.assertFalse(card_blocker(marked))
        self.assertTrue(public_card(marked).questions[0].draw)
        before = self.rows[0].model_copy(update={"card": card})
        self.assertNotEqual(
            approval_key(before), approval_key(before.model_copy(update={"card": marked}))
        )

    def test_exact_numeric_comparison_in_worked_answer(self) -> None:
        self.assertTrue(wrong_arithmetic("9/20<3/10"))
        self.assertFalse(wrong_arithmetic("9/20>3/10"))
        self.assertFalse(wrong_arithmetic("x>3/10"))

    def test_source_enumeration_does_not_invalidate_confirmation(self) -> None:
        first = ContentNode(
            node_id=self.task.source_nodes[0],
            parent_id=self.task.chapter_id,
            node_kind="example",
            sibling_order=1,
            content={"text": "全书有多少本"},
            covered_page_ids=[],
        )
        second = first.model_copy(
            update={"node_id": uuid4(), "parent_id": uuid4(), "content": {"text": "对应总量的分率"}}
        )
        reused = self.task.model_copy(update={"reuse_nodes": [second.node_id]})
        model = self.model.model_copy(update={"tasks": [reused]})
        rows = reconcile(model, [first, second], [])
        rows[0] = self.rows[0].model_copy(update={"fingerprint": rows[0].fingerprint})
        rows[0] = rows[0].model_copy(update={"approval": approval_key(rows[0])})
        self.assertEqual(reconcile(model, [second, first], rows)[0].status, "accepted")
        edited = second.model_copy(update={"content": {"text": "分率对应另一个量"}})
        self.assertEqual(reconcile(model, [first, edited], rows)[0].status, "waiting")
