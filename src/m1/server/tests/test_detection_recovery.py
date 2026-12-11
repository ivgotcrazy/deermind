"""已登记的检测接续原等待，新输入仍进入正常意图判断。"""

from datetime import UTC, datetime, timedelta
from types import SimpleNamespace
from unittest import IsolatedAsyncioTestCase
from unittest.mock import AsyncMock, MagicMock, patch
from uuid import uuid4, uuid5

from deermind.abstractions.events import Ref
from deermind.abstractions.executions import RunInput
from deermind.bootstrap.student_operation import StudentWorkflow
from deermind.spaces.domain.public import TaskRef
from deermind.spaces.interaction.detection_plans import PlanRequirement, PlanRequirements
from deermind.spaces.interaction.detection_preparation import DetectionPreparation


def chat_run() -> RunInput:
    return RunInput(
        execution_id=uuid4(),
        attempt_id=uuid4(),
        input_ref=Ref(owner="interaction", type="input", id=str(uuid4())),
        implementation_ref=Ref(
            owner="interaction", type="operation", id="interaction.handle_input"
        ),
        ai_config_ref=uuid4(),
        deadline_at=datetime.now(UTC) + timedelta(minutes=5),
    )


class DetectionRecoveryTests(IsolatedAsyncioTestCase):
    async def test_restores_only_original_groups_waits_and_new_attempt(self) -> None:
        run, scope, activity, adoption = chat_run(), uuid4(), uuid4(), uuid4()
        keys = ["task:independent", "task:transfer"]
        groups = [
            PlanRequirement(
                key=k,
                task_ref=TaskRef(kind="task", object_id=uuid4(), version=1),
                methods=[],
                sources=[],
                aspects=[k.split(":")[1]],
                assessment_constraints=None,
            )
            for k in keys
        ]
        rows = [
            SimpleNamespace(
                scope_id=scope,
                activity_id=activity,
                revision=1,
                step_key="detection_supply:" + k,
                wait_id=uuid4(),
                trigger=str(uuid5(run.execution_id, "detection-supply:" + k)),
            )
            for k in keys
        ]
        connection = AsyncMock()
        connection.execute.return_value = MagicMock()
        conversation = MagicMock()
        conversation.engine.connect.return_value.__aenter__.return_value = connection
        service = DetectionPreparation(
            conversation,
            MagicMock(),
            AsyncMock(return_value=(None, MagicMock())),
            MagicMock(),
            AsyncMock(),
            AsyncMock(),
            AsyncMock(),
        )
        with (
            patch("deermind.spaces.interaction.detection_preparation.store.active") as active,
            patch("deermind.spaces.interaction.detection_preparation.store.authorization") as grant,
            patch.object(
                DetectionPreparation, "_requirements", return_value=PlanRequirements(groups, [])
            ),
        ):
            active.return_value.scope_id = scope
            active.return_value.execution_id = run.execution_id
            grant.return_value.basis_refs = [
                Ref(owner="product", type="space_adoption", id=str(adoption))
            ]
            connection.execute.return_value.all.return_value = []
            self.assertIsNone(await service.restore(run))
            active.assert_not_awaited()
            connection.execute.return_value.all.return_value = list(reversed(rows))
            restored = await service.restore(run)
            assert restored is not None
            self.assertEqual(
                [g.waiting.wait_id for g in restored.groups], [r.wait_id for r in rows]
            )
            self.assertTrue(all(g.waiting.run == run for g in restored.groups))
            self.assertEqual([str(g.trigger) for g in restored.groups], [r.trigger for r in rows])
            connection.execute.return_value.all.return_value = rows[:1]
            with self.assertRaisesRegex(ValueError, "groups"):
                await service.restore(run)
            conversation.begin.assert_not_called()

    async def test_recovered_plan_skips_memory_and_model(self) -> None:
        raw = chat_run().model_dump_json()
        with (
            patch("deermind.bootstrap.student_operation.workflow.execute_activity") as step,
            patch("deermind.bootstrap.student_operation.workflow.patched", return_value=True),
            patch.object(StudentWorkflow, "_prepare_detection", return_value=True) as resume,
            patch("deermind.bootstrap.student_operation.execute_ai_task") as ai,
        ):
            self.assertEqual(await StudentWorkflow().run(raw), raw)
            resume.assert_awaited_once_with(raw, None, restore=True)
            self.assertEqual(
                [c.args[0] for c in step.await_args_list], ["runtime.execution_started"]
            )
            ai.assert_not_awaited()
