"""聊天活动边界：固定来源、确认时点与真实的进度记录。"""

import json
from pathlib import Path
from types import SimpleNamespace
from unittest import IsolatedAsyncioTestCase, TestCase
from unittest.mock import AsyncMock, MagicMock, patch
from uuid import uuid4

from deermind.abstractions.events import Ref
from deermind.product.public.catalog import ActivityGuide, GuideKind, GuideRow
from deermind.spaces.interaction import chat_lifecycle, student_context
from deermind.spaces.interaction.blueprints import entry_node, validate_blueprint
from deermind.spaces.interaction.guide_flow import guide_config
from deermind.spaces.interaction.public import ActivityType


class DetectionGuideTests(IsolatedAsyncioTestCase):
    async def test_detection_messages_and_feedback_receive_only_the_pinned_detection_guide(
        self,
    ) -> None:
        record_id = uuid4()
        work = SimpleNamespace(
            scope_id=uuid4(),
            execution_id=uuid4(),
            input_ref=Ref(owner="interaction", type="input", id=str(record_id)),
        )
        grant = SimpleNamespace(
            basis_refs=[Ref(owner="product", type="space_adoption", id=str(uuid4()))]
        )
        db = AsyncMock()
        db.scalar.return_value = {"text": "这题做完了，还可以问问题吗？"}
        service = MagicMock()
        service.engine.begin.return_value.__aenter__.return_value = db
        course = SimpleNamespace(
            activity_guides=[
                SimpleNamespace(activity="detection", body="本目标选定的检测方法"),
                SimpleNamespace(activity="chat", body="本目标选定的闲聊方法"),
            ]
        )
        builder = student_context.StudentContext(
            service, MagicMock(), AsyncMock(return_value=(None, course)), AsyncMock(), None, None
        )
        submission = SimpleNamespace(
            round_id=record_id, instance_ref=None, answer={"text": "四分之一"}
        )
        position = SimpleNamespace(
            current_round=SimpleNamespace(state="closed", can_continue=False)
        )
        for answer, mode in ((None, "detection_message"), (submission, "answer_feedback")):
            with (
                self.subTest(mode=mode),
                patch.object(student_context.store, "active", AsyncMock(return_value=work)),
                patch.object(student_context.store, "authorization", AsyncMock(return_value=grant)),
                patch.object(
                    student_context, "read_answer_context", AsyncMock(return_value=answer)
                ),
                patch.object(student_context.history, "current", AsyncMock(return_value=position)),
                patch.object(
                    student_context.history,
                    "lifecycle_context",
                    AsyncMock(return_value={"enabled": True}),
                ),
            ):
                context = await builder.build(MagicMock())
                header = json.loads(context.split("\n本轮输入（JSON）\n")[0])
                self.assertEqual(header["mode"], mode)
                self.assertEqual(header["activity_guides"], {"detection": "本目标选定的检测方法"})


class GuideTests(TestCase):
    def test_seed_contains_one_default_for_each_activity(self) -> None:
        seed = Path(__file__).resolve().parents[2] / "scripts/activity-guide-defaults.json"
        rows = [
            GuideRow.model_validate(dict(item, source_event_id=uuid4()))
            for item in json.loads(seed.read_text(encoding="utf-8"))
        ]
        self.assertCountEqual(
            [row.activity for row in rows], ["explanation", "question", "detection", "chat"]
        )
        for row in rows:
            self.assertTrue(row.is_default)
            self.assertFalse(row.model_copy(update={"id": uuid4()}).is_default)
            self.assertFalse(row.model_copy(update={"status": "retired"}).is_default)

    def test_four_published_guides_keep_the_exact_selection(self) -> None:
        kinds: tuple[tuple[ActivityType, GuideKind], ...] = (
            ("explanation", "explanation"),
            ("question_answer", "question"),
            ("detection", "detection"),
            ("free_chat", "chat"),
        )
        for kind, guide_kind in kinds:
            with self.subTest(kind=kind):
                guide = ActivityGuide(
                    id=uuid4(),
                    family=uuid4(),
                    version=1,
                    status="published",
                    name="验收",
                    activity=guide_kind,
                    body="按学生需要讲解。",
                )
                ref = Ref(owner="product", type="activity_guide", id=str(guide.id), revision=1)
                config = guide_config(kind, guide, ref)
                assert config is not None
                self.assertEqual(config.config_ref, ref)
                validate_blueprint(config.definition.blueprint)
                node = entry_node(config.definition.blueprint)
                assert node is not None
                actions = node.allowed_actions
                self.assertEqual("start_detection" in actions, kind == "detection")
                self.assertIsNone(guide_config(kind, guide, ref.model_copy(update={"revision": 2})))
                self.assertIsNone(
                    guide_config(kind, guide, ref.model_copy(update={"id": str(uuid4())}))
                )
                self.assertIsNone(
                    guide_config(kind, guide.model_copy(update={"status": "draft"}), ref)
                )


class ConfirmationTests(IsolatedAsyncioTestCase):
    async def test_last_answer_confirmation_keeps_its_request_id(self) -> None:
        scope, activity, execution, input_id, request = (uuid4() for _ in range(5))
        work = AsyncMock(
            scope_id=scope,
            execution_id=execution,
            input_ref=SimpleNamespace(id=str(input_id)),
            acceptance_key=str(request),
        )
        current = SimpleNamespace(
            current_activity=SimpleNamespace(
                activity_ref=SimpleNamespace(activity_id=activity), node_id="work"
            ),
            current_round=SimpleNamespace(state="closed", can_continue=False),
        )
        state = SimpleNamespace(
            identity=SimpleNamespace(guide_ref=uuid4()), position=SimpleNamespace(reason="start")
        )
        owner = SimpleNamespace(initiator_ref=SimpleNamespace(id=str(uuid4())))
        service, db = AsyncMock(), AsyncMock()
        with (
            patch.object(chat_lifecycle.history, "current", AsyncMock(return_value=current)),
            patch.object(chat_lifecycle.history, "activity_at", AsyncMock(return_value=state)),
            patch.object(chat_lifecycle.store, "authorization", AsyncMock(return_value=owner)),
            patch.object(chat_lifecycle, "revise", return_value="revision"),
            patch.object(chat_lifecycle, "activity_change") as changed,
        ):
            wording = await chat_lifecycle.ask_after_detection(
                service, db, work, "反馈已给出。", "answer-123"
            )
        changed.assert_called_once_with(state.identity, "revision", "answer-123")
        service.append.assert_awaited_once()
        self.assertIn("还有想问", wording)

    async def test_no_repeated_question_on_retry_or_in_an_old_space(self) -> None:
        scope, input_id = uuid4(), uuid4()
        work = AsyncMock(scope_id=scope, input_ref=SimpleNamespace(id=str(input_id)))
        leaf = SimpleNamespace(activity_ref=SimpleNamespace(activity_id=uuid4()))
        for guide, reason, more in (
            (uuid4(), "awaiting_feedback", False),
            (None, "started", False),
            (uuid4(), "started", True),
        ):
            with self.subTest(reason=reason, more=more):
                pos = SimpleNamespace(
                    current_activity=leaf,
                    current_round=SimpleNamespace(state="closed", can_continue=more),
                )
                state = SimpleNamespace(
                    identity=SimpleNamespace(guide_ref=guide),
                    position=SimpleNamespace(reason=reason),
                )
                service = AsyncMock()
                with (
                    patch.object(chat_lifecycle.history, "current", AsyncMock(return_value=pos)),
                    patch.object(
                        chat_lifecycle.history, "activity_at", AsyncMock(return_value=state)
                    ),
                ):
                    self.assertEqual(
                        await chat_lifecycle.ask_after_detection(
                            service, AsyncMock(), work, "已提交。", "request-1"
                        ),
                        "已提交。",
                    )
                service.append.assert_not_awaited()
