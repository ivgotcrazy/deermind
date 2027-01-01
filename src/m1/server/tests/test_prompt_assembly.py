"""3B 的离线反例。只用第一节新构造的事实，冻结现行行为与后续修复的差别。"""

import json
import os
from datetime import UTC, datetime
from unittest import IsolatedAsyncioTestCase
from unittest.mock import AsyncMock, MagicMock, Mock, patch
from uuid import UUID

import httpx2
from deermind.abstractions.ai.contracts import ExecutionConfig
from deermind.abstractions.ai.tools import ToolResult
from deermind.abstractions.encoding import canonical_json
from deermind.abstractions.event_reading import EventPartRef
from deermind.abstractions.events import Ref
from deermind.abstractions.hashing import digest
from deermind.abstractions.question import ResponseItem
from deermind.bootstrap import (
    book_operation as book,
)
from deermind.bootstrap import (
    student_operation as student,
)
from deermind.bootstrap import (
    supply_operation as supply,
)
from deermind.bootstrap.material_operation import anchor_input, material_config
from deermind.infrastructure.ai import execution
from deermind.product.materials import anchors
from deermind.product.materials.anchors import Step
from deermind.product.public.anchors import ROLES, Card, Part, Solve
from deermind.product.public.material_editions import (
    CapabilityRequirement,
    DraftAssessment,
    ModelTask,
    TeachingModel,
)
from deermind.spaces.domain.public import CardQuestion, QuestionCard
from deermind.spaces.evaluation import interpretation
from deermind.spaces.interaction import detection_help, greetings, memory_steps
from deermind.spaces.interaction.answer_feedback import check_feedback
from deermind.spaces.interaction.grading import grade_items
from deermind.spaces.interaction.public import (
    SUBMIT_ANSWER,
    AnswerPart,
    EvaluationMaterial,
    ResponseAnswer,
)
from deermind.spaces.interaction.reply_candidate import ReplyCandidate
from pydantic import ValidationError
from pydantic_ai.messages import BinaryContent
from temporalio.exceptions import ApplicationError

from quality.prompt_lab.assembly import Offline, library, manifest, prepare
from quality.prompt_lab.runner import instructions
from quality.prompt_lab.verification import grading_sample, run_for, submission_input


class AssemblyTests(IsolatedAsyncioTestCase):
    def setUp(self) -> None:
        env = patch.dict(
            os.environ,
            M1_MATERIAL_MODEL_ENABLED="true",
            M1_STUDENT_MODEL_ENABLED="true",
            M1_MODEL_PROVIDER="deepseek",
            M1_DEEPSEEK_MODEL="deepseek-flash",
        )
        env.start()
        self.addCleanup(env.stop)
        config = material_config()
        current = student.student_config()
        assert config and current
        self.config = config
        self.student = current
        self.job = run_for(student.PURPOSE)
        _, self.request, _ = student.reply_input(self.job, '{"mode":"conversation"}')
        self.result = dict(unit_key="q2", response_key="r1", result="correct", reason="每人2/5张")
        self.raw = dict(
            intent="feedback",
            wording="每人分得2/5张。",
            topic="平均分",
            response_results=[self.result],
        )

    def test_b03_roles(self) -> None:
        for purpose in book.ANCHORS[:3]:
            for role in ROLES:
                with self.subTest(purpose=purpose.name, role=role):
                    blind = purpose.name == "anchor_solve"
                    body = "{}" if blind else canonical_json({"role": role})
                    step = Step.model_validate(
                        {"task": "t", "role": role, "purpose": purpose.name, "prompt": body}
                    )
                    request = anchor_input(self.job, purpose.name, role, body, "1")
                    expected = ["instructions"] if blind else ["instructions", role]
                    _, handle = prepare(self.config, request, step)
                    self.assertEqual(request.prompt_parts, expected)
                    self.assertEqual(
                        handle.input.instructions,
                        library().read(purpose.prompt_ref, expected),
                    )
                    with self.assertRaises(ValueError):
                        prepare(self.config, request)
                    for parts in (
                        ["instructions", "B" if role == "A" else "A"],
                        [role, "instructions"],
                        [] if blind else ["instructions"],
                    ):
                        with self.assertRaises(ValueError):
                            prepare(
                                self.config,
                                request.model_copy(update={"prompt_parts": parts}),
                                step,
                            )
                    if not blind:
                        with self.assertRaises(ValueError):
                            prepare(
                                self.config,
                                request,
                                step.model_copy(update={"role": "B" if role == "A" else "A"}),
                            )

    def test_b04_exact_contract_and_exploration(self) -> None:
        old = book.LEGACY_SOURCE_COMPARE
        purpose, _ = instructions(old.name, "v4", None, None)
        self.assertIs(purpose.output, old.output)
        request = self.request.model_copy(update={"purpose": old.name, "step_key": "parse"})
        base = self.config.purpose_bindings[old.name]

        def frozen(**changes: object) -> ExecutionConfig:
            return self.config.model_copy(
                update={"purpose_bindings": {old.name: base.model_copy(update=changes)}}
            )

        valid = frozen(prompt_ref=old.prompt_ref, schema_ref=old.schema_ref)
        bound, _ = prepare(valid, request)
        self.assertIs(bound.output, old.output)
        self.assertEqual(bound.schema_ref.version, 2)
        for config in (
            self.student,
            frozen(prompt_ref=old.prompt_ref),
            frozen(schema_ref=old.schema_ref),
            frozen(contract_ref=self.job.input_ref),
        ):
            with self.assertRaises(ValueError):
                prepare(config, request)
        old_gen, body = instructions("anchor_generate", "v1", None, None)
        self.assertTrue(body)
        with self.assertRaises(ValueError):
            prepare(
                self.config.model_copy(
                    update={
                        "purpose_bindings": {
                            old_gen.name: self.config.purpose_bindings[old_gen.name].model_copy(
                                update={"prompt_ref": old_gen.prompt_ref}
                            )
                        }
                    }
                ),
                anchor_input(self.job, old_gen.name, "independent", "{}", "1"),
            )
        with patch("quality.prompt_lab.assembly.library") as fake_library:
            fake_library.return_value.read.return_value = "<!-- shared:missing/v1 -->"
            with self.assertRaises(ValueError):
                prepare(self.student, self.request)

    def test_raw_fields_and_pairs(self) -> None:
        card, conditions, parts = grading_sample(True, "2/5")
        grade = grade_items(card, conditions, parts)
        self.assertEqual(grade.targets, [{"unit_key": "q2", "response_key": "r1"}])
        valid = ReplyCandidate.model_validate(self.raw)
        checked = grade_items(card, conditions, parts, valid.response_results)
        self.assertEqual(checked.judgement, "met")
        self.assertEqual([row["source"] for row in checked.items], ["program", "semantic"])
        check_feedback(True, valid)
        with self.assertRaises(ValueError):
            ReplyCandidate.model_validate({**self.raw, "external_help": None})
        chat = ReplyCandidate(intent="free_chat", topic="分数", wording="你好")
        check_feedback(False, chat)
        with self.assertRaises(ValueError):
            check_feedback(True, chat)
        empty = ReplyCandidate.model_validate({**self.raw, "response_results": []})
        omitted = ReplyCandidate.model_validate(
            {k: v for k, v in self.raw.items() if k != "response_results"}
        )
        self.assertNotEqual(empty.model_fields_set, omitted.model_fields_set)
        for value in (
            empty,
            omitted,
            *(
                ReplyCandidate.model_validate({**self.raw, "response_results": items})
                for items in (
                    [self.result, self.result],
                    [dict(self.result, unit_key="q1")],
                    [dict(self.result, response_key="r2")],
                    [self.result, dict(self.result, unit_key="q1")],
                )
            ),
        ):
            with self.assertRaises(ValueError):
                grade_items(card, conditions, parts, value.response_results)
        with self.assertRaises(ValidationError):
            ReplyCandidate.model_validate({**self.raw, "response_results": [{"unit_key": "q2"}]})

    async def test_program_only_and_omissions(self) -> None:
        card, conditions, _ = grading_sample(True, "2/5")
        objective = card.questions[0]
        yes = ResponseAnswer(key="r1", value=True)
        blank = ResponseAnswer(key="r1", value=None)
        parts = [AnswerPart(unit_key="q1", responses=[yes])]
        only = QuestionCard(question_type="judge", stem=card.stem, questions=[objective])
        self.assertEqual(
            json.loads(await submission_input(only, conditions, parts, [])),
            {"mode": "program_feedback"},
        )
        self.assertEqual(grade_items(only, conditions, parts, []).judgement, "met")
        missing = parts + [AnswerPart(unit_key="q2", responses=[blank])]
        self.assertEqual(grade_items(card, conditions, missing, []).judgement, "unknown")
        pair = CardQuestion(
            key="q1",
            prompt="判断两人是否都分得2/5张。",
            responses=[
                objective.responses[0],
                objective.responses[0].model_copy(update={"key": "r2"}),
            ],
        )
        both = QuestionCard(question_type="judge", stem=card.stem, questions=[pair])
        partial = AnswerPart(unit_key="q1", responses=[yes, ResponseAnswer(key="r2", value=None)])
        self.assertEqual(
            grade_items(
                both, {"answer_key": {"q1": {"r1": True, "r2": True}}}, [partial], []
            ).judgement,
            "not_met",
        )
        flow = student.StudentWorkflow()
        run = self.job.model_copy(
            update={
                "implementation_ref": self.job.implementation_ref.model_copy(
                    update={"id": SUBMIT_ANSWER}
                )
            }
        )
        with (
            patch.object(
                student.workflow,
                "execute_activity",
                AsyncMock(side_effect=[None, '{"mode":"program_feedback"}', None]),
            ) as calls,
            patch.object(student, "execute_ai_task") as llm,
        ):
            await flow.run(run.model_dump_json())
            llm.assert_not_called()
            self.assertEqual(
                calls.await_args_list[-1].kwargs["args"], [run.model_dump_json(), None]
            )

    async def test_m1_m2_m3_material_identity_and_missing_file(self) -> None:
        card, conditions, parts = grading_sample(True, "2/5")
        with self.assertRaisesRegex(ValueError, "未找到作答照片"):
            await submission_input(card, conditions, parts, [])
        label = "第2问 r1"
        a = BinaryContent(data=b"one", media_type="image/jpeg")
        b = BinaryContent(data=b"two", media_type="image/jpeg")
        _, handle = prepare(self.student, self.request)
        old = {
            "input": handle.input.model_dump(mode="json", exclude={"run"}),
            "binding": handle.binding.model_dump(mode="json"),
        }
        original = manifest(["题", label, a, "图2", b])
        self.assertEqual(original, manifest(["题", label, a, "图2", b]))
        for other in (
            ["题", label, b, "图2", a],
            ["题", label, b, "图2", b],
            ["题", "第1问 r1", a, "图2", b],
            ["题", label, a, "补充", b],
        ):
            self.assertNotEqual(digest(original), digest(manifest(other)))
        self.assertNotIn("media", old["input"])
        self.assertEqual(manifest(None), [])
        with self.assertRaises(ValueError):
            manifest([BinaryContent(data=b"", media_type="image/jpeg")])
        with self.assertRaises(ValueError):
            prepare(
                self.student, self.request.model_copy(update={"tool_grants": [self.job.input_ref]})
            )

    async def test_r2_sdk_format_repair_then_wrong_unit(self) -> None:
        config = self.student
        purpose, handle = prepare(config, self.request)
        wrong = canonical_json({**self.raw, "response_results": [dict(self.result, unit_key="q1")]})
        offline = Offline(["{}", wrong, canonical_json(self.raw)])
        from pydantic_ai.exceptions import UnexpectedModelBehavior

        with self.assertRaises(UnexpectedModelBehavior):
            await offline.replay(purpose, handle)
        self.assertEqual([a["repair"] for a in offline.attempts], [False, True])

    async def test_r2_feedback_first_parse(self) -> None:
        _, request, _ = student.reply_input(
            self.job,
            canonical_json(
                {
                    "mode": "answer_feedback",
                    "review_targets": [{"unit_key": "q2", "response_key": "r1"}],
                }
            ),
        )
        purpose, handle = prepare(self.student, request)
        for results in ([], [self.result] * 2, [dict(self.result, unit_key="q1")]):
            trace = Offline(
                [
                    canonical_json({**self.raw, "response_results": results}),
                    canonical_json(self.raw),
                ]
            )
            self.assertIsInstance(await trace.replay(purpose, handle), ReplyCandidate)
            self.assertEqual([a["repair"] for a in trace.attempts], [False, True])

    async def test_r3_cached_candidate_no_request(self) -> None:
        _, handle = prepare(self.student, self.request)
        identity = UUID(int=9)
        saved = handle.model_copy(update={"candidate_ref": identity})
        with (
            patch.object(execution.workflow, "in_workflow", return_value=True),
            patch.object(
                execution.workflow,
                "execute_activity",
                AsyncMock(return_value=saved.model_dump_json()),
            ) as calls,
        ):
            agent = Mock()
            self.assertEqual(await execution.execute_ai_task(agent, self.request), identity)
            agent.run.assert_not_called()
            self.assertEqual(calls.await_count, 1)

    def test_x1_fallback_is_not_retirement(self) -> None:
        for key in ("reply", "post_detection_help", "activity_summary"):
            self.assertEqual(
                self.student.binding(student.PURPOSE.name, key),
                self.student.purpose_bindings[student.PURPOSE.name],
            )
        # 在用途回落前拒绝退出步骤。
        for key in ("verify_teaching", "answer_mastery", "typo"):
            self.assertIsNone(self.student.binding(student.PURPOSE.name, key))
            with self.assertRaises(ValueError):
                prepare(self.student, self.request.model_copy(update={"step_key": key}))

    async def test_s1_summary_window_and_stale(self) -> None:
        engine = MagicMock()
        db = engine.begin.return_value.__aenter__.return_value
        result = Mock()
        db.execute = AsyncMock(return_value=result)
        current = Mock()
        leaf = current.current_activity
        leaf.type = "explanation"
        leaf.activity_ref.activity_id = UUID(int=13)
        leaf.activity_ref.revision = 1
        rows = [
            Mock(message_id=UUID(int=n), message_seq=n, role="student", parts=["为什么这样分？"])
            for n in range(1, 13)
        ]
        conversation = Mock(engine=engine, append=AsyncMock())
        with (
            patch.object(
                memory_steps.store, "active", return_value=Mock(input_ref=self.job.input_ref)
            ),
            patch.object(memory_steps.history, "current", return_value=current),
            patch.object(memory_steps.memory_facts, "read", return_value=[]),
            patch.object(memory_steps.store, "lock_owned"),
        ):
            result.all.return_value = rows[:-1]
            self.assertIsNone(await memory_steps.prepare(engine, Mock(), self.job))
            result.all.return_value = rows
            window = await memory_steps.prepare(engine, Mock(), self.job)
            assert window
            self.assertEqual((window.covered_through, len(window.covered_refs)), (6, 6))
            rows[0].parts = ["分" * 6000]
            self.assertIsNone(await memory_steps.prepare(engine, Mock(), self.job))
            await memory_steps.save(conversation, Mock(), self.job, window, "分" * 769, UUID(int=2))
            leaf.activity_ref.activity_id = UUID(int=14)
            await memory_steps.save(conversation, Mock(), self.job, window, "平均分", UUID(int=2))
            conversation.append.assert_not_called()

    async def test_s1_summary_has_no_actions(self) -> None:
        from pydantic_ai.exceptions import UnexpectedModelBehavior

        req = self.request.model_copy(
            update={"step_key": "activity_summary", "prompt_parts": ["summary"]}
        )
        purpose, handle = prepare(self.student, req)
        for extra in ({"wording": "字" * 769}, {"cancel_practice": True}):
            raw = canonical_json(
                {"intent": "memory_summary", "topic": "分数", "wording": "一半", **extra}
            )
            with self.assertRaises(UnexpectedModelBehavior):
                await Offline([raw, raw]).replay(purpose, handle)

    async def test_s3_help_needs_quote_and_current_round(self) -> None:
        conv = MagicMock()
        db = conv.engine.begin.return_value.__aenter__.return_value
        accepted = Mock(input={"text": "给个提示", "attachment_refs": [], "explicit_refs": []})
        db.execute = AsyncMock(return_value=Mock(one=Mock(return_value=accepted)))
        db.scalar = AsyncMock(return_value=None)
        current = Mock()
        current.current_activity.type = "detection"
        current.current_round.state = "open"
        # 在首个拟关轮动作截断，不能把命中此处当成已经写入。
        with (
            patch.object(detection_help.store, "lock_owned"),
            patch.object(
                detection_help.store, "active", return_value=Mock(input_ref=self.job.input_ref)
            ),
            patch.object(detection_help.history, "current", return_value=current),
            patch.object(
                detection_help.round_facts, "close_payload", side_effect=StopAsyncIteration
            ) as close,
        ):
            for quote in (None, "伪造的引文"):
                self.assertFalse(await detection_help.prepare_help(conv, Mock(), self.job, quote))
            close.assert_not_called()
            with self.assertRaises(StopAsyncIteration):
                await detection_help.prepare_help(conv, Mock(), self.job, "给个提示")
            self.assertEqual(close.await_count, 1)
            accepted.input["text"] = "再看题面"
            self.assertFalse(await detection_help.prepare_help(conv, Mock(), self.job, "再看题面"))
            self.assertEqual(close.await_count, 1)
            current.current_round = None
            self.assertFalse(await detection_help.prepare_help(conv, Mock(), self.job, "再看题面"))

    async def test_s3_mastery_and_citation(self) -> None:
        activity = UUID(int=3)
        source = EventPartRef(event_id=activity, record_id=None, path="/text")
        material = EvaluationMaterial(
            role="teaching", ref=source, sha256="a" * 64, content={"text": "把4/5张纸平均分成两份"}
        )
        quote = interpretation.QuotedSource(material=1, quote="平均分成两份")
        bundle = Mock()
        bundle.source.source_kind = "teaching"
        bundle.source.materials = [material]

        def check(citation: interpretation.QuotedSource) -> None:
            result = interpretation.Interpretation(
                candidates=[],
                declared_external_help=None,
                unattributed=[
                    interpretation.Unattributed(source_spans=[citation], reason="方法暂未确定")
                ],
            )
            self.assertEqual(interpretation.check(bundle, result), [])

        with patch.object(interpretation, "choices", return_value=[]):
            check(quote)
            with self.assertRaises(interpretation.InvalidCitation):
                check(quote.model_copy(update={"material": 2}))
            bundle.source.materials = [material.model_copy(update={"role": "answer"})]
            with self.assertRaises(interpretation.InvalidCitation):
                check(quote)

    async def test_g1_no_fact_and_wrong_batch(self) -> None:
        run = self.job.model_copy(
            update={
                "implementation_ref": self.job.implementation_ref.model_copy(
                    update={"id": greetings.NAME}
                )
            }
        )
        with (
            patch.object(
                student.workflow, "execute_activity", AsyncMock(side_effect=[None, "", None])
            ) as calls,
            patch.object(student, "execute_ai_task") as llm,
        ):
            await student.StudentWorkflow().run(run.model_dump_json())
            llm.assert_not_called()
            self.assertEqual(calls.await_args_list[-1].kwargs["args"][-1], "")
        engine = MagicMock()
        db = engine.begin.return_value.__aenter__.return_value
        db.scalar = AsyncMock(side_effect=[None, "ability", "ability"])
        db.execute = AsyncMock()
        with patch.object(greetings.commands, "complete"):
            for text in ("你有一项能力首次达标了", "你完成了全单元", "你有一项能力首次达标了"):
                await greetings.save(engine, Mock(), self.job, text)
        self.assertEqual(db.execute.await_count, 1)
        assert db.execute.await_args is not None
        self.assertIn("written_batch IS DISTINCT FROM batch", str(db.execute.await_args.args[0]))

    async def test_r2_supply_never_reopens_call_key(self) -> None:
        source = Mock()
        source.requested.target = self.job.input_ref
        source.requested.allowed_method_refs = []
        source.bank_units = [
            Mock(
                card=None,
                answer_key={},
                unit_bases={},
                answer_basis="每份2/5张",
                solution="4/5÷2=2/5",
                question_text=Mock(return_value="4/5张分给2人，每人多少张？"),
            )
        ]
        source.question_context.return_value = {}
        # 首次解析负责纠正错号，工作流不能再换调用键。
        source.remaining = 0
        flow = Mock()
        with (
            patch.object(supply.Basis, "model_validate_json", return_value=source),
            patch.object(
                supply.workflow,
                "execute_activity",
                AsyncMock(side_effect=[None, "input", "ok", None]),
            ),
            patch.object(supply, "execute_ai_task", AsyncMock(return_value=UUID(int=1))) as llm,
        ):
            await supply.SupplyWorkflow.run(flow, self.job.model_dump_json())
            self.assertEqual([c.args[1].call_key for c in llm.await_args_list], ["bank_0_0"])

    async def test_r1_transport_classification(self) -> None:
        purpose, handle = prepare(self.student, self.request)

        class Failed(Offline):
            status = 503

            async def respond(self, request: httpx2.Request) -> httpx2.Response:
                return httpx2.Response(self.status, json={"error": {"message": "offline"}})

        for status, retryable in ((503, True), (400, False)):
            attempt = Failed([])
            attempt.status = status
            with self.assertRaises(ApplicationError) as raised:
                await attempt.replay(purpose, handle)
            self.assertEqual(len(attempt.attempts), 1)
            self.assertEqual(raised.exception.non_retryable, not retryable)
        expired = handle.input.run.model_copy(
            update={"deadline_at": datetime(2020, 1, 1, tzinfo=UTC)}
        )
        closed = handle.model_copy(
            update={"input": handle.input.model_copy(update={"run": expired})}
        )
        denied = Offline([])
        with self.assertRaisesRegex(ValueError, "time_exhausted"):
            await denied.replay(purpose, closed)
        self.assertEqual(denied.attempts, [])

    async def test_r4_tool_then_format_repair(self) -> None:
        ref = Ref(owner="evaluation", type="mastery_snapshot", id="new")
        context = canonical_json(
            {
                "mode": "conversation",
                "readable_materials": [
                    {
                        "kind": "published",
                        "label": "本次结果",
                        "reference": ref.model_dump(mode="json"),
                    }
                ],
            }
        )
        _, req, _ = student.reply_input(self.job, context)
        purpose, handle = prepare(self.student, req)
        tool = "read_published_state"
        result = ToolResult(
            status="ok", data={"text": "本次已达标"}, source_refs=[ref], owner_receipt_ref=None
        )
        offline = Offline(
            [
                (tool, '{"number":1}'),
                "{}",
                '{"intent":"clarify","topic":"分数","wording":"本次已达标。"}',
            ],
            reads=[(tool, {"number": 1}, result)],
        )
        parsed = await offline.replay(purpose, handle)
        self.assertEqual(parsed.model_dump()["wording"], "本次已达标。")
        self.assertEqual([a["repair"] for a in offline.attempts], [False, False, True])
        self.assertEqual(offline.tool_count, 1)
        for key, number, target in (
            (tool, 2, ref),
            ("read_course_material", 1, ref),
            (tool, 1, self.job.input_ref),
        ):
            other = Offline(
                [],
                reads=[(tool, {"number": 1}, result.model_copy(update={"source_refs": [target]}))],
            )
            with self.assertRaises(ValueError):
                await other.invoke(handle, key, {"number": number}, 1, 1)
        removed = handle.model_copy(
            update={"input": handle.input.model_copy(update={"tool_grants": []})}
        )
        with self.assertRaises(ValueError):
            await Offline([], reads=[(tool, {"number": 1}, result)]).invoke(
                removed, tool, {"number": 1}, 1, 1
            )

    def test_a2_unanswerable_and_self_draw(self) -> None:
        model = TeachingModel(
            knowledge=[],
            tasks=[
                ModelTask(
                    key="t",
                    name="画图",
                    description="表示平均分",
                    chapter_id=UUID(int=4),
                    source_nodes=[UUID(int=5)],
                    task_type="knowledge_application",
                    knowledge_key=None,
                    capability_requirements=[CapabilityRequirement(id="R1", text="用图表示")],
                    assessment_requirements=DraftAssessment(
                        understanding=None, transfer_constraint=None
                    ),
                )
            ],
        )
        for prompt, issue in (
            ("在下图中涂出每人分得的部分", "缺图"),
            ("请自己画图表示每人分得的部分", ""),
        ):
            rows = anchors.reconcile(model, [], [])
            start = anchors.next_step(model, [], rows)
            assert start
            card = Card(
                title="画图",
                stem="4/5张纸分给2人。",
                parts=[
                    Part(
                        draw=True,
                        prompt=prompt,
                        answer="2/5",
                        solution="4/5÷2=2/5",
                        basis="每人2/5",
                        responses=[ResponseItem(key="r1", kind="free")],
                        answer_key={},
                    )
                ],
            )
            rows = anchors.apply_step(model, rows, start, card.model_dump_json())
            step = anchors.next_step(model, [], rows)
            assert step
            response = (
                Solve(answers=[], responses={}, blocked={"1": ["r1"]}, issue=issue)
                if issue
                else Solve(answers=["2/5"], responses={"1": {"r1": "2/5"}}, issue="")
            )
            rows = anchors.apply_step(model, rows, step, response.model_dump_json())
            review = anchors.next_step(model, [], rows)
            if issue:
                self.assertIsNone(review)
                self.assertEqual(rows[0].status, "review")
            else:
                assert review
                self.assertEqual(review.purpose, "anchor_review")
                with self.assertRaisesRegex(ValueError, "审核编号"):
                    anchors.apply_step(
                        model, rows, review, '{"change":null,"issue":"","findings":[]}'
                    )
