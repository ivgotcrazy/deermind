"""第一节切版时退休步骤、现有调用和历史回执的边界。"""

import json
import os
from datetime import UTC, datetime
from types import SimpleNamespace
from unittest import IsolatedAsyncioTestCase
from unittest.mock import AsyncMock, Mock, patch
from uuid import uuid4

from deermind.abstractions.ai.contracts import RETIRED_PURPOSES
from deermind.abstractions.hashing import digest
from deermind.bootstrap import model_catalog, model_management
from deermind.bootstrap.material_operation import material_config
from deermind.foundation.ai import store
from deermind.foundation.system.public.errors import RequestError
from deermind.product.materials import adoption, intake
from deermind.product.materials.assistant import MaterialAssistant
from deermind.product.public.material_assistant import MaterialMessageInput
from deermind.spaces.domain import instance_management, intake_processing
from deermind.spaces.domain.analysis import DomainAnalysis

OLD = set(
    """material_extraction domain_intake_analysis book_item_match book_item_match_check
book_assessment book_teaching book_unit_evidence book_unit_outline book_unit_draft
book_unit_review book_unit_amend book_kc_catalog book_kc_judge book_task_judge book_unit_coverage
""".split()
)


class RetirementTests(IsolatedAsyncioTestCase):
    def setUp(self) -> None:
        env = patch.dict(os.environ, M1_MATERIAL_MODEL_ENABLED="true", M1_MODEL_PROVIDER="deepseek")
        env.start()
        self.addCleanup(env.stop)
        self.engine = Mock()
        self.db = AsyncMock()
        for manager in [self.engine.begin.return_value, self.engine.connect.return_value]:
            manager.__aenter__ = AsyncMock(return_value=self.db)
            manager.__aexit__ = AsyncMock(return_value=False)

    def test_routes_and_bindings(self) -> None:
        steps = model_catalog.STEPS
        keys = {k for x in steps for k in x.calls}
        self.assertEqual(
            (
                len(model_catalog.SCENES),
                len(steps),
                len(keys),
                len({k.split("@")[0] for k in keys}),
                sum(x.image for x in steps),
            ),
            (8, 34, 34, 31, 15),
        )
        self.assertEqual(RETIRED_PURPOSES, OLD)
        self.assertFalse(keys & OLD)
        config = material_config()
        assert config
        expected = {
            k
            for step in steps
            if step.scene in {"pages", "items", "domain", "anchors"}
            for k in step.calls
        }
        self.assertEqual(set(config.purpose_bindings), expected)
        self.assertEqual(len(expected), 22)
        for name in OLD:
            self.assertIsNone(config.binding(name, "parse"))

    async def test_migrate_once(self) -> None:
        catalog, ref = model_catalog.initial_catalog()
        state = model_management.Stored(**catalog.model_dump(), refs={"default": ref})
        row = SimpleNamespace(revision=2)
        self.db.execute.return_value = Mock(first=Mock(return_value=row))
        for scope in ({}, {"domain": "default"}, {"domain.dependency": "default"}):
            state.assignments = {"global": "default", **scope}
            row.settings = state.model_dump(mode="json")
            wanted = json.loads(model_management.compile_routes(state))
            row.routes = {**wanted, **dict.fromkeys(OLD, dict[str, object]())}
            old = [
                "materials",
                *(
                    f"materials.{s}"
                    for s in ("extract", "intake", "match", "check", "assessment", "unit")
                ),
            ]
            row.settings["assignments"].update(dict.fromkeys(old, "default"))
            await model_management.initialize_models(self.engine)
            args = self.db.execute.await_args.args[1]
            self.assertEqual(args["revision"], 2)
            self.assertEqual(json.loads(args["settings"])["assignments"], state.assignments)
            self.assertEqual(json.loads(args["routes"]), wanted)
            row.settings, row.routes = json.loads(args["settings"]), wanted
            self.db.reset_mock()
            await model_management.initialize_models(self.engine)
            self.assertEqual(self.db.execute.await_count, 1)
        row.settings["assignments"]["materials"] = "missing"
        with self.assertRaises(RequestError):
            await model_management.initialize_models(self.engine)
        row.settings["assignments"]["materials"] = "default"
        self.db.execute.return_value.scalar_one_or_none.return_value = None
        with self.assertRaisesRegex(RequestError, "模型分配已变化"):
            await model_management.initialize_models(self.engine)
        self.db.execute.reset_mock()
        row.settings["assignments"]["materials.unlisted"] = "default"
        with self.assertRaises(RequestError):
            await model_management.initialize_models(self.engine)
        self.db.execute.assert_awaited_once()

    async def test_legacy_messages_replay_only(self) -> None:
        who, book, run = uuid4(), uuid4(), uuid4()
        svc = Mock(engine=self.engine, config=material_config())
        svc.materials.administrator.return_value = who
        svc.materials.read_import = AsyncMock(return_value={"active_request_ref": None})
        svc._turn = AsyncMock(side_effect=LookupError)
        svc._manifest = AsyncMock(side_effect=AssertionError("retired turn reached pages"))
        cmd = MaterialMessageInput(message="把4/5平均分成两份", request_id=str(uuid4()))
        with self.assertRaisesRegex(RequestError, "停用"):
            await MaterialAssistant.accept(svc, Mock(), book, cmd)
        previous = Mock(input_digest=digest(cmd.model_dump(mode="json")), runtime_ref=run)
        svc._turn = AsyncMock(return_value=previous)
        self.assertEqual(
            (await MaterialAssistant.accept(svc, Mock(), book, cmd)).execution_ref, run
        )
        with self.assertRaisesRegex(RequestError, "编号"):
            await MaterialAssistant.accept(
                svc, Mock(), book, cmd.model_copy(update={"message": "另一题"})
            )
        self.db.execute.assert_not_awaited()

    async def test_analysis_replay_before_reject(self) -> None:
        scope, who = uuid4(), uuid4()
        cmd = Mock(request_id=str(uuid4()))
        cmd.model_dump.return_value = {"text": "4/5÷2"}
        svc = Mock(engine=self.engine)
        self.db.scalar.return_value = None
        with self.assertRaisesRegex(RequestError, "停用"):
            await DomainAnalysis.accept(svc, scope, who, cmd)
        self.db.scalar.return_value = digest(cmd.model_dump())
        first = await DomainAnalysis.accept(svc, scope, who, cmd)
        self.assertEqual(first, await DomainAnalysis.accept(svc, scope, who, cmd))
        self.db.execute.assert_not_awaited()

    async def test_retired_bindings_rejected_only_on_new_execution(self) -> None:
        config = material_config()
        assert config
        binding = config.purpose_bindings["book_outline"]
        identity = uuid4()
        work = Mock(kind="ai_operation", execution_id=identity, ai_config_ref=identity)
        for key in ("book_item_match", "domain_intake_analysis@analyze"):
            legacy = config.model_copy(update={"purpose_bindings": {key: binding}})
            with (
                patch.object(store, "load", return_value=None),
                patch.object(store, "assigned_config") as choose,
            ):
                with self.assertRaisesRegex(ValueError, "retired_purpose"):
                    await store.pin(self.db, work, legacy)
                choose.assert_not_awaited()
            saved = Mock()
            with patch.object(store, "load", return_value=saved):
                self.assertIs(await store.pin(self.db, work, legacy), saved)
        self.db.execute.assert_not_awaited()

    def test_restore_excludes_only_retired_keys(self) -> None:
        previous = {
            "global": "m",
            "domain": "m",
            "materials.unit": "old",
            "materials": "old",
            "student.verify": "m",
            "student.follow": "m",
        }
        change = model_management.Change(
            revision=2,
            actor=uuid4(),
            created_at=datetime.now(UTC),
            summary="恢复",
            details="旧配置",
            previous=previous,
        )
        self.assertEqual(change.previous, {"global": "m", "domain": "m"})
        self.assertIn("materials.unit", previous)

    async def test_old_writes_cannot_reach_material_or_classification(self) -> None:
        service = Mock(engine=self.engine)
        who, scope, item = uuid4(), uuid4(), uuid4()
        command = Mock(request_id=str(uuid4()))
        command.model_dump.return_value = {"message": "4/5÷2"}
        for module, submit in [
            (adoption, adoption.MaterialAdoptions.decide),
            (intake, intake.MaterialIntake.submit),
        ]:
            with patch.object(
                module, "claim_request", AsyncMock(return_value=Mock(result_ref=None))
            ):
                with self.assertRaisesRegex(RequestError, "停用"):
                    await submit(service, Mock(), scope, command)
        self.db.execute.return_value = Mock(one_or_none=Mock(return_value=None))
        with self.assertRaisesRegex(RequestError, "停用"):
            await instance_management.InstanceManagement.save(service, scope, who, command)
        with self.assertRaisesRegex(RequestError, "停用"):
            await intake_processing.IntakeProcessing.process(service, scope, item, who, command)
        self.assertEqual(self.db.execute.await_count, 2)
        self.assertTrue(all("SELECT" in str(c.args[0]) for c in self.db.execute.await_args_list))
