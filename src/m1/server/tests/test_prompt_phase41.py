"""阶段 4.1 的跨场次定位、评价发布、模型路由和图片身份反例。"""

import json
from unittest import IsolatedAsyncioTestCase
from unittest.mock import AsyncMock, Mock, patch
from uuid import UUID, uuid4

from deermind.abstractions.ai.calls import AIRejected
from deermind.abstractions.events import Ref
from deermind.bootstrap import model_catalog, model_management, student_materials, student_operation
from deermind.foundation.system.public.errors import RequestError
from deermind.infrastructure.ai.execution import pin_content
from deermind.spaces.evaluation import publication
from deermind.spaces.interaction import detection_reports as reports
from deermind.spaces.interaction import learning_materials
from pydantic_ai.messages import BinaryContent

from quality.prompt_lab.verification import run_for


class StudentCalls(IsolatedAsyncioTestCase):
    def test_fixed_media_before_cache(self) -> None:
        _, request, _ = student_operation.reply_input(
            run_for(student_operation.PURPOSE), '{"mode":"conversation"}'
        )
        a = BinaryContent(data=b"a", media_type="image/jpeg")
        b = BinaryContent(data=b"b", media_type="image/jpeg")
        content = [request.prompt, "q1", a, "q2", b]
        pinned = pin_content(request, content)
        self.assertEqual(pin_content(pinned, content), pinned)
        for changed in (
            None,
            [request.prompt, "q1", b, "q2", a],
            [request.prompt, "q2", a, "q1", b],
        ):
            with self.assertRaises(AIRejected):
                pin_content(pinned, changed)

    def test_catalog(self) -> None:
        steps = model_catalog.STEPS
        calls = [c for step in steps for c in step.calls]
        self.assertEqual((len(steps), len(set(calls)), sum(x.image for x in steps)), (34, 34, 15))
        self.assertEqual(
            {c for c in calls if c.startswith("student_conversation")},
            {
                "student_conversation",
                "student_conversation@activity_summary",
                "student_conversation@post_detection_help",
            },
        )

    def test_reference_is_not_advanced_by_read(self) -> None:
        current = uuid4()
        a = reports.Completed(uuid4(), uuid4(), current)
        b = reports.Completed(uuid4(), uuid4(), current)
        for _ in range(2):
            self.assertEqual(
                [(k, r.id) for k, r in reports.references([b, a], current, False)],
                [("这次检测", str(b.message)), ("上次检测", str(a.message))],
            )
        self.assertEqual(
            [(k, r.id) for k, r in reports.references([b, a], uuid4(), False)],
            [("上次检测", str(b.message))],
        )
        self.assertEqual(
            [(k, r.id) for k, r in reports.references([a], uuid4(), True)],
            [("这次检测", str(a.message))],
        )
        self.assertEqual(reports.references([], None, False), [])

    async def test_authorization_and_completion(self) -> None:
        db = AsyncMock()
        db.execute.return_value = []
        scope, adoption, selected = uuid4(), uuid4(), uuid4()
        self.assertEqual(await reports.questions(db, scope, adoption, selected), [])
        db.execute.assert_awaited_once()
        self.assertEqual(
            db.execute.await_args.args[1], dict(scope=scope, adoption=adoption, selected=selected)
        )

    async def test_published_evidence_must_match_submission_and_aspect(self) -> None:
        db = AsyncMock()
        scope, adoption, submission, trigger, claim, event, snapshot = [uuid4() for _ in range(7)]
        args = (db, scope, adoption, submission, trigger, {(claim, 1)}, ["independent"])
        row = Mock(input_id=uuid4(), state="running", event_id=event, outcome=None)
        db.execute.return_value = Mock(one_or_none=Mock(return_value=row))
        with patch.object(publication, "find_result", return_value=None) as find:
            for outcome, state in (
                (None, "处理中"),
                ("failed", "评价失败"),
                ("invalid", "未纳入评价"),
                ("updated", "无法核实"),
            ):
                row.outcome = outcome
                self.assertEqual((await publication.answer_result(*args))[0], {"state": state})
            ref = publication.mastery_facts.ref("mastery_snapshot", snapshot)
            find.return_value = Mock(event_id=uuid4(), result_ref=ref)
            self.assertEqual((await publication.answer_result(*args))[0], {"state": "无法核实"})
            find.return_value.event_id = event
            db.scalar.return_value = snapshot
            item = Mock(
                claim_id=claim,
                claim_revision=1,
                aspect_code="independent",
                qualification="eligible",
                verdict="positive",
                prior=None,
                p_current_after=0.82,
            )
            db.execute.return_value.all.return_value = [
                item,
                Mock(claim_id=uuid4()),
                Mock(claim_id=claim, claim_revision=1, aspect_code="transfer"),
            ]
            result, refs = await publication.answer_result(*args)
            self.assertEqual(refs, [ref])
            self.assertEqual(
                result["evidence"],
                [
                    dict(
                        aspect="独立",
                        qualification="eligible",
                        verdict="positive",
                        probability=0.82,
                    )
                ],
            )
            find.assert_awaited_with(db, scope, trigger)

    async def test_mixed_report(self) -> None:
        scope, adoption, claim = uuid4(), uuid4(), uuid4()
        spaces = Mock()
        spaces.fixed_adoption = AsyncMock()
        spaces.fixed_adoption.return_value.snapshot.items = [
            Mock(claim_ref=Mock(claim_id=claim, revision=1))
        ]
        reader = student_materials.StudentMaterialSources(spaces, Mock())
        raw = Ref(owner="interaction", type="detection_report", id=str(uuid4()))
        requirement = {
            "claim_aspects": [{"id": str(claim), "revision": 1}],
            "task_title": "分数除以整数",
            "aspects": ["independent"],
        }
        rows = [Mock(n=k, requirement=requirement) for k in range(1, 6)]
        rows[0].task_use_id = None
        rows[1].reason = "help_requested"
        rows[1].submission_ref = None
        rows[2].grade_state = "failed"
        rows[4].reason = "skipped"
        with (
            patch.object(reports, "questions", return_value=rows),
            patch.object(
                student_materials, "answer_result", return_value=({"state": "处理中"}, [])
            ) as read,
        ):
            answer = await reader.read(AsyncMock(), scope, adoption, raw)
            assert answer is not None and isinstance(answer[0], dict)
            questions = answer[0]["questions"]
            assert isinstance(questions, list)
            self.assertEqual(
                [q["state"] for q in questions if isinstance(q, dict)],
                ["未出题", "未答", "判题失败", "处理中", "跳过"],
            )
            read.assert_awaited_once()
            requirement["claim_aspects"] = [{"id": str(UUID(int=9)), "revision": 1}]
            self.assertIsNone(await reader.read(AsyncMock(), scope, adoption, raw))

    async def test_retire_only_two_steps(self) -> None:
        catalog, _ = model_catalog.initial_catalog()
        state = model_management.Stored(**catalog.model_dump(), refs={"default": "test"})
        engine = Mock()
        db = AsyncMock()
        engine.begin.return_value.__aenter__ = AsyncMock(return_value=db)
        engine.begin.return_value.__aexit__ = AsyncMock(return_value=False)
        row = Mock(revision=4)
        db.execute.return_value = Mock(first=Mock(return_value=row))
        for extra in ({}, {"student": "default"}, {"student.reply": "default"}):
            state.assignments = {"global": "default", **extra}
            routes = json.loads(model_management.compile_routes(state))
            row.settings = state.model_dump(mode="json")
            row.routes = dict(routes)
            for key, step in (("verify", "verify_teaching"), ("follow", "answer_mastery")):
                row.settings["assignments"][f"student.{key}"] = "default"
                row.routes[f"student_conversation@{step}"] = {}
            await model_management.initialize_models(engine)
            params = db.execute.await_args.args[1]
            self.assertEqual(json.loads(params["settings"])["assignments"], state.assignments)
            self.assertEqual(json.loads(params["routes"]), routes)
            row.settings, row.routes = json.loads(params["settings"]), routes
            db.reset_mock()
            await model_management.initialize_models(engine)
            self.assertEqual(db.execute.await_count, 1)
        row.routes["other"] = {}
        with self.assertRaises(RequestError):
            await model_management.initialize_models(engine)
        row.settings["assignments"]["unknown"] = "default"
        with self.assertRaises(RequestError):
            await model_management.initialize_models(engine)

    async def test_published_tool_closed_round_in_unfinished_test(self) -> None:
        handle = Mock()
        handle.input.step_key = "reply"
        current = Mock()
        current.current_activity.type = "detection"
        current.current_round.state = "closed"
        with (
            patch.object(learning_materials.store, "load", return_value=Mock()),
            patch.object(learning_materials.history, "current", return_value=current),
        ):
            self.assertIsNone(await learning_materials.read_scope(AsyncMock(), handle, "published"))

    async def test_only_fixed_completed_message_can_be_quoted(self) -> None:
        db = AsyncMock()
        scope, adoption, activity, message = [uuid4() for _ in range(4)]
        ref = Ref(owner="interaction", type="detection_report", id=str(message))
        db.execute.return_value = [(message, activity, None)]
        await reports.check_reference(db, scope, adoption, ref)
        for bad in (
            ref.model_copy(update={"id": "bad"}),
            ref.model_copy(update={"revision": 1}),
            ref.model_copy(update={"id": str(uuid4())}),
        ):
            with self.assertRaises(RequestError):
                await reports.check_reference(db, scope, adoption, bad)
        db.scalar.return_value = str(message)
        self.assertEqual(await reports.discussed(db, scope, activity), message)
