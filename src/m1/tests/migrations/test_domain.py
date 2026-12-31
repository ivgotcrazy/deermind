"""真实 PostgreSQL 与生产 API 的领域根保存、归属和回滚验证。"""

import asyncio
import tempfile
from collections.abc import Generator
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager
from datetime import datetime
from unittest.mock import patch
from uuid import UUID, uuid4

from alembic import command
from deermind.abstractions.delivery import Acceptance, EventNotice
from deermind.abstractions.encoding import canonical_json
from deermind.abstractions.event_reading import EventPartRef
from deermind.abstractions.events import Ref, StoredEvent
from deermind.abstractions.material_intake import CandidateRef, IntakeSource
from deermind.bootstrap.courses import configure_goals
from deermind.entrypoints.api.app import create_app
from deermind.entrypoints.maintenance.database import migration_config, upgrade
from deermind.foundation.system.public.errors import ErrorDetail
from deermind.infrastructure.database.connection import EXPECTED_REVISION
from deermind.product.public.authentication import SessionView
from deermind.product.public.learning_targets import TargetView
from deermind.product.public.material_editions import Edition, TeachingModel
from deermind.spaces.domain.intake_processing import IntakeProcessing
from fastapi import FastAPI
from fastapi.testclient import TestClient
from httpx2 import Response
from pydantic import JsonValue
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncConnection, AsyncEngine
from test_account_usage import PASSWORD
from test_database import DatabaseTestCase
from test_realtime_integration import session_headers
from usage_browser import seed

_ORIGIN = "http://127.0.0.1"
_LIST = "/api/m1/domains"
_SAVE = "/api/m1/domain-definitions"
_RECEIPT = "/api/m1/requests/receipt"
_ACTION = "domain.save_definition"


def _body(request_id: UUID, name: str) -> dict[str, JsonValue]:
    return {
        "request_id": str(request_id),
        "object_kind": "domain",
        "action": "create",
        "definition": {"name": name, "remark": "领域备注", "coverage": None, "description": None},
        "change_note": "首次登记领域",
    }


def _content(text_value: str, *, with_formula: bool = False) -> dict[str, JsonValue]:
    spans: list[JsonValue] = [{"type": "text", "text": text_value}]
    if with_formula:
        spans.append(
            {"type": "math", "expression": {"op": "number", "value": "4", "cancel_to": []}}
        )
    return {
        "schema_version": "1",
        "role": "definition",
        "blocks": [
            {
                "type": "paragraph",
                "block_id": "p-1",
                "payload": {"spans": spans},
                "provenance": {"source_refs": [], "transformation": "generated"},
            },
        ],
        "data_tables": [],
        "source_refs": [],
    }


def _login(client: TestClient, identifier: str) -> SessionView:
    response = client.post(
        "/api/m1/auth/sign-in",
        headers={"Origin": _ORIGIN},
        json={"login_identifier": identifier, "password": PASSWORD},
    )
    response.raise_for_status()
    response = client.get("/api/m1/auth/session")
    return SessionView.model_validate_json(response.raise_for_status().content)


def _save(client: TestClient, session: SessionView, body: dict[str, JsonValue]) -> Response:
    return client.post(_SAVE, headers={"Origin": _ORIGIN, **session_headers(session)}, json=body)


def _receipt(
    client: TestClient, session: SessionView, request_id: UUID, owner_id: UUID
) -> Response:
    return client.get(
        _RECEIPT,
        headers=session_headers(session),
        params={
            "action": _ACTION,
            "resource_kind": "account",
            "resource_id": str(owner_id),
            "request_id": str(request_id),
        },
    )


class DomainTests(DatabaseTestCase):
    def setUp(self) -> None:
        super().setUp()
        upgrade(self.migrator)
        asyncio.run(seed(self))

    @contextmanager
    def api(self, *, extraction: bool = False) -> Generator[TestClient]:
        """以隔离库启动真实认证、路由、收据登记和服务。"""
        with tempfile.TemporaryDirectory() as directory:
            environment = {
                "M1_DB_HOST": str(self.app.host),
                "M1_DB_PORT": str(self.app.port),
                "M1_DB_NAME": self.name,
                "M1_DB_USER": "deermind_app",
                "M1_DB_PASSWORD": str(self.app.password),
                "M1_FILES_ROOT": directory,
                "M1_FILES_BACKEND": "local",
                "M1_TEMPORAL_ADDRESS": "127.0.0.1:1",
                "M1_TEMPORAL_NAMESPACE": "domain-test",
                "M1_TASK_QUEUE": "unused",
                "M1_AUTH_ORIGINS": _ORIGIN,
                "M1_AUTH_LOCAL_HTTP": "true",
                "M1_AUTH_TRUSTED_PROXIES": "",
            }
            if extraction:
                environment.update(
                    M1_MATERIAL_MODEL_ENABLED="true",
                    M1_MODEL_PROVIDER="deepseek",
                    M1_DEEPSEEK_MODEL="deepseek-flash",
                    M1_EXTRACTION_SECONDS="14400",
                    M1_EXTRACTION_BUDGET=canonical_json(
                        {
                            "max_model_requests": 112,
                            "max_tool_attempts": 0,
                            "max_repairs": 1,
                            "max_input_tokens": 160000,
                            "max_output_tokens": 65536,
                            "max_total_tokens": 1600000,
                            "max_input_bytes": 8388608,
                            "max_result_bytes": 1048576,
                            "finalize_reserve_seconds": 60,
                        }
                    ),
                )
            with (
                patch.dict("os.environ", environment, clear=True),
                TestClient(
                    create_app(),
                    base_url=_ORIGIN,
                    client=("127.0.0.1", 41000),
                    raise_server_exceptions=False,
                ) as client,
            ):
                yield client

    def persisted_counts(self) -> tuple[int, ...]:
        with self.engine.connect() as connection:
            row = connection.execute(
                text(
                    "SELECT (SELECT count(*) FROM domain.object_identity),"
                    " (SELECT count(*) FROM domain.object_version)+"
                    "(SELECT count(*) FROM domain.directory),"
                    " (SELECT count(*) FROM domain.command_receipt),"
                    " (SELECT count(*) FROM runtime.events"
                    " WHERE event_type IN ('DomainDefinitionSaved','DomainDirectorySaved')),"
                    " (SELECT count(*) FROM runtime.projection_receipts p JOIN runtime.events e"
                    " USING (event_id) WHERE e.event_type "
                    "IN ('DomainDefinitionSaved','DomainDirectorySaved')),"
                    " (SELECT count(*) FROM runtime.scope_event_heads WHERE scope_kind='domain')"
                )
            ).one()
        return tuple(row)

    def test_extraction_retry_freeze_and_receipts(self) -> None:
        self._published_flow(two_chapters=False)

    def test_course_version_keeps_spaces_and_goal_results_separate(self) -> None:
        self._published_flow(two_chapters=True)

    def _published_flow(self, *, two_chapters: bool) -> None:
        """在临时库中验证失败、幂等恢复、首稿与当前结果独立回读，全程不外发。"""
        from datetime import UTC

        from deermind.abstractions.executions import RunInput
        from deermind.foundation.system.executions import commands, store
        from deermind.foundation.system.public.receipts import ReceiptQuery
        from deermind.product.materials.assistant import MaterialAssistant
        from deermind.product.public.material_assistant import CONVERSE
        from deermind.product.public.material_editions import (
            CapabilityRequirement,
            ContentNode,
            DraftAssessment,
            Edition,
            IntentRef,
            ModelTask,
            TeachingIntent,
            TeachingModel,
            TeachingReview,
        )

        textbook, imported, source = uuid4(), uuid4(), uuid4()
        with self.api(extraction=True) as client:
            admin = _login(client, "operator")
            root = _save(client, admin, _body(uuid4(), "教学提炼恢复"))
            domain = root.raise_for_status().json()["result"]["object_ref"]["object_id"]

            with self.engine.begin() as db:
                keys = {"book": textbook, "import": imported, "domain": domain, "fact": source}
                db.execute(
                    text(
                        "INSERT INTO product.material_import "
                        "(import_id,textbook_id,status,revision,source_revision,content_revision,"
                        "created_at,updated_at,source_event_id) "
                        "VALUES (:import,:book,'active',1,1,0,now(),now(),:fact)"
                    ),
                    keys,
                )
                db.execute(
                    text(
                        "INSERT INTO product.course"
                        "(course_id,domain_id,name,deleted,source_event_id) "
                        "SELECT :book,:domain,'测试课程',false,source_event_id "
                        "FROM domain.directory WHERE object_id=:domain"
                    ),
                    keys,
                )
                db.execute(
                    text(
                        "INSERT INTO product.textbook "
                        "(textbook_id,course_id,domain_id,import_id,metadata,metadata_revision,"
                        "created_at,source_event_id) "
                        "VALUES (:book,:book,:domain,:import,"
                        "jsonb_build_object('title','分数除法'),1,now(),:fact)"
                    ),
                    keys,
                )

            app = client.app
            assert isinstance(app, FastAPI) and client.portal is not None
            assistant: MaterialAssistant = app.state.material_assistant
            actor = Ref(owner="product", type="account", id=str(admin.account.account_id))
            book_node = ContentNode(
                node_id=uuid4(),
                parent_id=None,
                node_kind="book",
                sibling_order=1,
                content={"text": "教材"},
                covered_page_ids=[],
            )
            chapter = ContentNode(
                node_id=uuid4(),
                parent_id=book_node.node_id,
                node_kind="section",
                sibling_order=1,
                content={"text": "分数除法"},
                covered_page_ids=[],
            )
            example = chapter.model_copy(
                update={
                    "node_id": uuid4(),
                    "parent_id": chapter.node_id,
                    "node_kind": "example",
                    "content": {"text": "计算 4/5÷2。"},
                }
            )
            refs = [example.node_id]
            intent = TeachingIntent(
                section_id=chapter.node_id,
                id="I1",
                description="分数除以整数",
                source_nodes=refs,
                basis=["明确训练"],
                reason="教材要求计算",
            )
            task = ModelTask(
                key="T1",
                name="计算",
                task_type="knowledge_application",
                knowledge_key=None,
                intent_refs=[IntentRef(section_id=chapter.node_id, id="I1")],
                chapter_id=chapter.node_id,
                source_nodes=refs,
                description="求商",
                assessment_requirements=DraftAssessment(
                    understanding=None, transfer_constraint=None
                ),
                capability_requirements=[
                    CapabilityRequirement(id="R1", text="正确求商", source_nodes=refs)
                ],
            )
            nodes = [book_node, chapter, example]
            intents = [intent]
            another = uuid4()
            if two_chapters:
                other = example.model_copy(update={"node_id": uuid4(), "parent_id": another})
                nodes.extend(
                    [
                        chapter.model_copy(
                            update={
                                "node_id": another,
                                "sibling_order": 2,
                                "content": {"text": "整理与复习"},
                            }
                        ),
                        other,
                    ]
                )
                intents.append(
                    intent.model_copy(
                        update={"section_id": another, "source_nodes": [other.node_id]}
                    )
                )
                task = task.model_copy(
                    update={
                        "reuse_nodes": [other.node_id],
                        "intent_refs": [*task.intent_refs, IntentRef(section_id=another, id="I1")],
                    }
                )
            model = TeachingModel(intents=intents, knowledge=[], tasks=[task])
            review = TeachingReview(
                key="Q1",
                category="prerequisite",
                title="前置待核对",
                detail="核对示例",
                kind="model",
                task_keys=["T1"],
                node_ids=refs,
            )
            tree = Edition(
                edition_id=uuid4(),
                textbook_id=textbook,
                kind="tree",
                number=1,
                status="published",
                tree_id=None,
                revision=1,
                created_at=datetime.now(UTC),
                pages=[],
                nodes=nodes,
                entries=[],
            )

            async def setup_tree() -> None:
                async with assistant.engine.begin() as db:
                    await assistant.editions.persist(db, actor, tree, uuid4())

            client.portal.call(setup_tree)
            headers = {"Origin": _ORIGIN, **session_headers(admin)}
            request = str(uuid4())
            message = {
                "request_id": request,
                "message": "提炼本书",
                "edition_job": {
                    "action": "extract",
                    "edition_id": str(tree.edition_id),
                    "revision": 1,
                },
            }
            path = f"/api/m1/material-imports/{imported}/messages"
            accepted = client.post(path, json=message, headers=headers)
            self.assertEqual(accepted.status_code, 202, accepted.text)
            self.assertEqual(
                client.post(path, json=message, headers=headers).json(), accepted.json()
            )
            execution = UUID(accepted.json()["execution_ref"])
            edition = UUID(accepted.json()["request_ref"])
            url = f"/api/m1/textbooks/{textbook}/editions/{edition}"

            async def start() -> RunInput:
                async with assistant.engine.begin() as db:
                    work = await store.load(db, execution)
                    assert work.active_attempt_id
                    attempt = await store.attempt(db, work.active_attempt_id)
                    run = RunInput(
                        execution_id=execution,
                        attempt_id=attempt.attempt_id,
                        input_ref=work.input_ref,
                        implementation_ref=work.implementation_ref,
                        ai_config_ref=work.ai_config_ref,
                        deadline_at=attempt.deadline_at,
                    )
                    await commands.start(db, assistant.registry, run)
                    return run

            async def interrupt(run: RunInput) -> None:
                async with assistant.engine.begin() as db:
                    await commands.fail(
                        db,
                        assistant.registry,
                        run,
                        Ref(owner="runtime", type="execution_failure", id="TEST"),
                    )

            def outcome() -> str:
                assert client.portal
                saved = client.portal.call(
                    assistant.receipt,
                    admin.account.account_id,
                    admin.session_id,
                    ReceiptQuery(
                        action=CONVERSE,
                        resource_kind="material_import",
                        resource_id=imported,
                        request_id=request,
                    ),
                )
                return saved.result.outcome if saved.result else saved.receipt_state

            first = client.portal.call(start)
            client.portal.call(interrupt, first)
            self.assertEqual(outcome(), "failed")
            failed = client.get(url, headers=headers).raise_for_status().json()
            self.assertEqual(failed["status"], "failed")
            self.assertIsNone(failed["teaching"])
            cmd = {
                "request_id": str(uuid4()),
                "action": "retry_extraction",
                "execution_id": str(execution),
                "revision": failed["revision"],
            }
            self.assertEqual(
                client.post(
                    url, headers=headers, json={**cmd, "execution_id": str(uuid4())}
                ).status_code,
                409,
            )
            # 原模型分配随执行固定，业务指令版本改变则不能继续旧执行。
            assert assistant.config
            changed = assistant.config.model_copy(update={"revision": "test-changed"})
            with patch.object(assistant, "config", changed):
                stale = client.post(url, headers=headers, json={**cmd, "request_id": str(uuid4())})
                self.assertEqual(stale.status_code, 409, stale.text)
                self.assertEqual(stale.json()["error"]["code"], "configuration_changed")
            # 同一个失败版本，额度耗尽或仍有未结清的请求时都不能派发新尝试。
            for count, reserved, expected in [
                (9999, 0, "budget_exhausted"),
                (1, 64, "usage_unconfirmed"),
            ]:
                with self.engine.begin() as db:
                    db.execute(
                        text(
                            "UPDATE ai.execution_usage SET request_count=:n, "
                            "reserved_input_tokens=:r WHERE execution_id=:id"
                        ),
                        {"n": count, "r": reserved, "id": execution},
                    )
                blocked = client.post(
                    url, headers=headers, json={**cmd, "request_id": str(uuid4())}
                )
                self.assertEqual(blocked.status_code, 409, blocked.text)
                self.assertIn(expected, blocked.text)
                self.assertEqual(outcome(), "failed")
                self.assertEqual(client.get(url, headers=headers).raise_for_status().json(), failed)
            with self.engine.begin() as db:
                db.execute(
                    text(
                        "UPDATE ai.execution_usage SET request_count=0, "
                        "reserved_input_tokens=0 WHERE execution_id=:id"
                    ),
                    {"id": execution},
                )
            resumed = client.post(url, headers=headers, json=cmd)
            self.assertEqual(resumed.status_code, 200, resumed.text)
            self.assertEqual(resumed.json()["status"], "processing")
            self.assertEqual(outcome(), "accepted")
            second = client.portal.call(start)
            self.assertNotEqual(first.attempt_id, second.attempt_id)
            self.assertEqual(client.post(url, headers=headers, json=cmd).json(), resumed.json())
            self.assertEqual(client.portal.call(start), second)
            draft = tree.model_copy(
                update={
                    "edition_id": edition,
                    "tree_id": tree.edition_id,
                    "kind": "extraction",
                    "status": "draft",
                    "nodes": [],
                    "teaching": model,
                    "reviews": [review],
                }
            )

            async def complete() -> None:
                await assistant.finish(second, None, [], "提炼完成", "completed", [], draft)

            client.portal.call(complete)
            self.assertEqual([outcome(), outcome()], ["completed", "completed"])
            original = client.get(url, headers=headers, params={"original": "true"})
            self.assertEqual(original.status_code, 200, original.text)
            data = original.json()
            self.assertEqual(data["extraction_execution_id"], str(execution))
            decide = {
                "action": "review_teaching",
                "request_id": str(uuid4()),
                "revision": data["revision"],
                "review_key": "Q1",
                "decision": "kept",
                "reason": "未调用前置",
            }
            accepted_review = client.post(url, headers=headers, json=decide)
            self.assertEqual(accepted_review.status_code, 200, accepted_review.text)
            self.assertEqual(
                client.get(url, headers=headers).json()["reviews"][0]["resolution"], "kept"
            )
            modified = task.model_copy(update={"description": "独立求出商"}).model_dump(
                mode="json", exclude={"methods"}
            )
            change: dict[str, JsonValue] = {
                "action": "edit_teaching",
                "request_id": str(uuid4()),
                "revision": accepted_review.json()["revision"],
                "teaching": {
                    "intents": [x.model_dump(mode="json") for x in intents],
                    "knowledge": [],
                    "tasks": [modified],
                },
            }
            saved = client.post(url, headers=headers, json=change)
            self.assertEqual(saved.status_code, 200, saved.text)
            self.assertEqual(
                client.post(
                    url, headers=headers, json={**change, "request_id": str(uuid4())}
                ).status_code,
                409,
            )
            self.assertEqual(
                client.get(url, headers=headers, params={"original": "true"}).json(), data
            )
            self.assertEqual(
                client.get(url, headers=headers).json()["revision"], data["revision"] + 2
            )
            self.assertIsNone(client.get(url, headers=headers).json()["reviews"][0]["resolution"])
            self.assertEqual(client.post(url, headers=headers, json=cmd).json(), resumed.json())

            # 重新裁决后，明确验证缺题阻断、确认失效、事务回滚与重复发布。
            kept = client.post(
                url,
                headers=headers,
                json={**decide, "revision": saved.json()["revision"], "request_id": str(uuid4())},
            )
            self.assertEqual(kept.status_code, 200, kept.text)
            revision = kept.json()["revision"]
            publish = {"action": "publish", "revision": revision, "request_id": str(uuid4())}
            self.assertEqual(client.post(url, headers=headers, json=publish).status_code, 409)
            current = TeachingModel.model_validate_json(
                canonical_json(client.get(url, headers=headers).json()["teaching"])
            )
            self._publish_with_anchors(client, admin, current, tree, edition, revision, url)

            if two_chapters:
                with self.engine.connect() as db:
                    c = db.execute(
                        text("""
                    SELECT m.model_id,c.claim_id,c.head_revision FROM evaluation.assessment_model m
                    JOIN evaluation.claim c USING(model_id) WHERE m.extraction_id=:id
                    """),
                        {"id": edition},
                    ).one()
                body: dict[str, JsonValue] = {
                    "request_id": str(uuid4()),
                    "action": "create",
                    "textbook_id": str(textbook),
                    "extraction_id": str(edition),
                    "assessment_id": str(c.model_id),
                    "title": "两章目标",
                    "items": [
                        {
                            "title": task.name,
                            "claim_ref": {"claim_id": str(c.claim_id), "revision": c.head_revision},
                            "chapter_refs": [],
                            "task_conditions": {"description": ""},
                        }
                    ],
                }
                target_url = "/api/m1/learning-targets"
                wrong = client.post(
                    target_url,
                    headers=headers,
                    json={**body, "request_id": str(uuid4()), "assessment_id": str(uuid4())},
                )
                self.assertEqual(wrong.status_code, 409, wrong.text)
                response = client.post(target_url, headers=headers, json=body)
                self.assertEqual(response.status_code, 200, response.text)
                target = TargetView.model_validate_json(
                    canonical_json(response.json()["result"]["target"])
                )
                self.assertCountEqual(target.items[0].chapter_refs, [chapter.node_id, another])
                self.assertEqual(len(target.chapter_basis_refs), 2)
                self.assertEqual(
                    [a.aspect_ref.aspect_code for a in target.items[0].aspects], ["independent"]
                )
                self._verify_delayed_goal(client, target, (chapter.node_id, another))
                operator = _login(client, "operator")
                with self.engine.connect() as db:
                    book_revision = db.scalar(
                        text("SELECT revision FROM product.material_import WHERE import_id=:id"),
                        {"id": imported},
                    )
                deletion = client.post(
                    f"/api/m1/material-imports/{imported}/delete",
                    headers={"Origin": _ORIGIN, **session_headers(operator)},
                    json={
                        "request_id": str(uuid4()),
                        "expected_revision": book_revision,
                        "confirmed_scope_ref": {
                            "owner": "product",
                            "type": "deletion_scope",
                            "id": str(imported),
                            "revision": book_revision,
                        },
                    },
                )
                self.assertEqual(deletion.status_code, 409, deletion.text)
                self.assertEqual(deletion.json()["error"]["code"], "already_applied")

    def _publish_with_anchors(
        self,
        client: TestClient,
        admin: SessionView,
        model: TeachingModel,
        tree: Edition,
        edition: UUID,
        revision: int,
        url: str,
    ) -> None:
        from deermind.abstractions.question import ResponseItem
        from deermind.product.materials import anchor_release
        from deermind.product.materials.anchor_jobs import encode
        from deermind.product.materials.anchors import checks, reconcile
        from deermind.product.public.anchors import AnchorAudit, Card, Choice, Finding, Part, Solve

        headers = {"Origin": _ORIGIN, **session_headers(admin)}
        task = model.tasks[0]
        card = Card(
            title="分数除法",
            stem="计算。",
            parts=[
                Part(
                    responses=[ResponseItem(key="r1", kind="free")],
                    answer_key={},
                    prompt="4/5÷2",
                    answer="2/5",
                    basis="得数正确",
                    solution="4/5÷2=2/5",
                )
            ],
        )
        review = AnchorAudit(
            change=None,
            issue="",
            findings=[
                Finding(code=code, verdict="pass", evidence="要求正确计算商")
                for code in checks(task, "independent", card)
            ],
        )
        rows = reconcile(model, tree.nodes, [])
        rows[0] = rows[0].model_copy(
            update={
                "card": card,
                "blind": Solve(answers=["2/5"], responses={"1": {"r1": "2/5"}}, issue=""),
                "audit": review,
                "status": "confirmation",
            }
        )
        rows = reconcile(model, tree.nodes, rows)
        for i, role in enumerate(("A", "B", "C"), 1):
            choice = Choice(
                role=role, decision="exclude", reason="在本次限定的纯算式内无法引入额外判断"
            )
            rows[i] = rows[i].model_copy(
                update={
                    "initial": choice,
                    "counter": choice,
                    "status": "excluded",
                    "reason": choice.reason,
                }
            )

        def seed_batch(identity: UUID) -> None:
            with self.engine.begin() as db:
                db.execute(
                    text(
                        "INSERT INTO product.anchor_batch(edition_id,state,results) "
                        "VALUES (:id,'finished',CAST(:data AS jsonb)) ON CONFLICT "
                        " (edition_id) DO UPDATE SET results=EXCLUDED.results"
                    ),
                    {"id": identity, "data": encode(rows)},
                )

        seed_batch(edition)
        confirm = {
            "action": "confirm",
            "role": "independent",
            "task": task.key,
            "card": card.model_dump(mode="json"),
            "revision": revision,
            "generation": 0,
            "request_id": str(uuid4()),
        }
        board = client.get(url + "/anchors", headers=headers).json()
        self.assertEqual(board["rows"][0]["status"], "confirmation", board["rows"][0])
        answer = client.post(url + "/anchors", headers=headers, json=confirm)
        self.assertIn(answer.status_code, (200, 202), answer.text)
        obsolete = client.post(
            url + "/anchors", headers=headers, json={**confirm, "request_id": str(uuid4())}
        )
        self.assertEqual(obsolete.status_code, 409, obsolete.text)
        publish = {"action": "publish", "revision": revision, "request_id": str(uuid4())}
        with patch.object(anchor_release, "bind", side_effect=RuntimeError("注入基准绑定故障")):
            rejected = client.post(url, headers=headers, json=publish)
            self.assertEqual(rejected.status_code, 500, rejected.text)
        self.assertEqual(client.get(url, headers=headers).json()["status"], "draft")
        result = client.post(url, headers=headers, json=publish)
        self.assertEqual(result.status_code, 200, result.text)
        self.assertEqual(client.get(url, headers=headers).json()["status"], "published")
        self.assertEqual(client.post(url, headers=headers, json=publish).json(), result.json())
        with self.engine.begin() as db:
            self.assertEqual(
                db.scalar(
                    text("SELECT count(*) FROM domain.anchor_reference WHERE edition_id=:id"),
                    {"id": edition},
                ),
                1,
            )
            self.assertEqual(
                db.scalar(
                    text(
                        "SELECT count(*) FROM evaluation.assessment_model "
                        "WHERE extraction_id=:id AND status='published'"
                    ),
                    {"id": edition},
                ),
                1,
            )

        # 通过题库接口停用，再将替换卡的盲解与复核夹具交给同一套管理员确认接口。
        board_url = url + "/anchors"
        live = client.get(board_url, headers=headers).json()
        old = live["rows"][0]
        self.assertEqual(old["ref_revision"], 1)
        # 第二个模型单独核验同一张题，只在盲解与复核边界注入夹具。
        copy = client.post(
            url,
            headers=headers,
            json={"request_id": str(uuid4()), "action": "copy", "revision": live["revision"]},
        )
        self.assertEqual(copy.status_code, 200, copy.text)
        sibling = copy.json()
        other = url.rsplit("/", 1)[0] + "/" + sibling["edition_id"]
        seed_batch(UUID(sibling["edition_id"]))
        approval = client.post(
            other + "/anchors",
            headers=headers,
            json={**confirm, "revision": sibling["revision"], "request_id": str(uuid4())},
        )
        self.assertIn(approval.status_code, (200, 202), approval.text)
        published = client.post(
            other,
            headers=headers,
            json={**publish, "revision": sibling["revision"], "request_id": str(uuid4())},
        )
        self.assertEqual(published.status_code, 200, published.text)
        second = client.get(other + "/anchors", headers=headers).json()
        self.assertEqual(second["rows"][0]["item_id"], old["item_id"])
        self.assertEqual(second["rows"][0]["item_version"], old["item_version"])
        self.assertFalse(second["inactive"])
        retired = client.post(
            f"/api/m1/courses/{tree.textbook_id}/items/commands",
            headers=headers,
            json={
                "request_id": str(uuid4()),
                "action": "retire",
                "item_id": old["item_id"],
                "expected_revision": 2,
                "change_note": "模拟核对后决定替换",
            },
        )
        self.assertEqual(retired.status_code, 200, retired.text)
        stopped = client.get(board_url, headers=headers).json()
        self.assertEqual(stopped["inactive"], [f"{task.key}/independent"])
        command = {
            "action": "replace",
            "task": task.key,
            "request_id": str(uuid4()),
            "revision": stopped["revision"],
            "generation": stopped["generation"],
        }
        missing = client.post(board_url, headers=headers, json=command)
        self.assertEqual(missing.status_code, 409, missing.text)
        updated = card.model_copy(
            update={
                "stem": "请计算下式。",
                "parts": [
                    Part(
                        responses=[ResponseItem(key="r1", kind="free")],
                        answer_key={},
                        prompt="6/5÷3",
                        answer="2/5",
                        basis="得数正确",
                        solution="6/5÷3=2/5",
                    )
                ],
            }
        )
        rows[0] = rows[0].model_copy(update={"card": updated, "attempt": 2})
        rows = reconcile(model, tree.nodes, rows)
        for i, role in enumerate(("A", "B", "C"), 1):
            decision = Choice(
                role=role, decision="exclude", reason="本项只计算已列好的算式，不能附加额外目标"
            )
            rows[i] = rows[i].model_copy(
                update={
                    "status": "excluded",
                    "initial": decision,
                    "counter": decision,
                    "reason": decision.reason,
                }
            )
        with self.engine.begin() as db:
            db.execute(
                text(
                    "UPDATE product.anchor_batch SET results=CAST(:data AS jsonb) "
                    "WHERE edition_id=:id"
                ),
                {"id": edition, "data": encode(rows)},
            )
        approved = client.post(
            board_url,
            headers=headers,
            json={
                **confirm,
                "request_id": str(uuid4()),
                "revision": stopped["revision"],
                "generation": stopped["generation"],
                "card": updated.model_dump(mode="json"),
            },
        )
        self.assertIn(approved.status_code, (200, 202), approved.text)
        swapped = client.post(
            board_url,
            headers=headers,
            json={**command, "request_id": str(uuid4()), "generation": stopped["generation"] + 1},
        )
        self.assertIn(swapped.status_code, (200, 202), swapped.text)
        latest = client.get(board_url, headers=headers).json()
        self.assertFalse(latest["inactive"])
        self.assertEqual(latest["rows"][0]["ref_revision"], 2)
        self.assertNotEqual(latest["rows"][0]["item_id"], old["item_id"])
        self.assertEqual(latest["revision"], stopped["revision"])
        remaining = client.get(other + "/anchors", headers=headers).json()
        self.assertEqual(remaining["inactive"], stopped["inactive"])
        self.assertEqual(remaining["rows"][0]["item_id"], old["item_id"])
        self.assertEqual(remaining["rows"][0]["ref_revision"], 1)

    def test_material_adoption_checks_only_related_pages(self) -> None:
        """同一内容基线上的候选可并存，相关变化阻止整批采用。"""
        textbook, imported, source = uuid4(), uuid4(), uuid4()
        chapters = [uuid4(), uuid4()]
        pages = [uuid4(), uuid4()]
        batches = [uuid4() for _ in range(3)]
        candidates = [uuid4() for _ in batches]
        with self.api() as client:
            admin = _login(client, "operator")
            root = _save(client, admin, _body(uuid4(), "两章候选采用范围"))
            domain = root.raise_for_status().json()["result"]["object_ref"]["object_id"]
            # 预置同一基线的候选。采用请求仍经过真实 HTTP、收据和事件事务。
            with self.engine.begin() as db:
                keys = {"book": textbook, "import": imported, "domain": domain, "fact": source}
                db.execute(
                    text(
                        "INSERT INTO product.material_import "
                        "(import_id,textbook_id,status,revision,source_revision,content_revision,"
                        "created_at,updated_at,source_event_id) "
                        "VALUES (:import,:book,'active',1,1,0,now(),now(),:fact)"
                    ),
                    keys,
                )
                db.execute(
                    text(
                        "INSERT INTO product.course"
                        "(course_id,domain_id,name,deleted,source_event_id) "
                        "SELECT :book,:domain,'测试课程',false,source_event_id "
                        "FROM domain.directory WHERE object_id=:domain"
                    ),
                    keys,
                )
                db.execute(
                    text(
                        "INSERT INTO product.textbook "
                        "(textbook_id,course_id,domain_id,import_id,metadata,metadata_revision,"
                        "created_at,source_event_id) "
                        "VALUES (:book,:book,:domain,:import,'{}',1,now(),:fact)"
                    ),
                    keys,
                )
                for batch, candidate, section in zip(batches, candidates, (0, 1, 0), strict=True):
                    turn = uuid4()
                    chapter, page = chapters[section], pages[section]
                    db.execute(
                        text(
                            "INSERT INTO product.material_turn "
                            "(request_ref,import_id,input_digest,input,state,created_at,"
                            "updated_at,source_event_id) "
                            "VALUES (:turn,:import,repeat('0',64),'{}','completed',now(),now(),"
                            ":fact)"
                        ),
                        {**keys, "turn": turn},
                    )
                    db.execute(
                        text(
                            "INSERT INTO product.material_candidate_batch "
                            "VALUES (:batch,1,:turn,CAST(:scope AS jsonb),CAST(:pages AS jsonb),"
                            "CAST(:writes AS jsonb),jsonb_build_object('complete',true),"
                            "CAST(:diff AS jsonb),"
                            "'pending',1,now(),:fact)"
                        ),
                        {
                            **keys,
                            "batch": batch,
                            "turn": turn,
                            "scope": canonical_json(
                                {"import_id": str(imported), "basis_revision": 0}
                            ),
                            "pages": canonical_json([{"source_id": str(page)}]),
                            "writes": canonical_json(
                                [{"candidate_id": str(candidate), "action": "add"}]
                            ),
                            "diff": canonical_json(
                                {
                                    "chapters": [
                                        {
                                            "chapter_id": str(chapter),
                                            "name": f"第{section + 1}章",
                                            "order": section + 1,
                                            "source_ids": [str(page)],
                                        }
                                    ]
                                }
                            ),
                        },
                    )
                    db.execute(
                        text(
                            "INSERT INTO product.material_candidate "
                            "(candidate_id,candidate_revision,batch_id,import_id,local_key,kind,"
                            "chapter_ref,body,basis_revision,created_at,source_event_id) "
                            "VALUES (:candidate,1,:batch,:import,'t1','task_instance',"
                            "CAST(:chapter AS jsonb),'{}',0,now(),:fact)"
                        ),
                        {
                            **keys,
                            "batch": batch,
                            "candidate": candidate,
                            "chapter": canonical_json({"id": str(chapter)}),
                        },
                    )

            headers = {"Origin": _ORIGIN, **session_headers(admin)}
            for batch in batches[:2]:
                adopted = client.post(
                    f"/api/m1/material-imports/{imported}/candidate-batches/{batch}/decision",
                    headers=headers,
                    json={
                        "request_id": str(uuid4()),
                        "decision": "adopt",
                        "batch_ref": {"batch_id": str(batch), "batch_revision": 1},
                        "expected_revision": 1,
                    },
                )
                self.assertEqual(adopted.status_code, 200, adopted.text)
            batch = batches[2]
            endpoint = f"/api/m1/material-imports/{imported}/candidate-batches/{batch}/decision"
            decision = {
                "request_id": str(uuid4()),
                "decision": "adopt",
                "batch_ref": {"batch_id": str(batch), "batch_revision": 1},
                "expected_revision": 1,
            }
            stale = client.post(endpoint, headers=headers, json=decision)
            self.assertEqual(stale.status_code, 409, stale.text)
            self.assertEqual(stale.json()["error"]["code"], "candidate_basis_changed")
            declined = client.post(
                endpoint, headers=headers, json={**decision, "decision": "decline"}
            )
            self.assertEqual(declined.status_code, 200, declined.text)
            self.assertEqual(declined.json()["result"]["content_revision"], 2)
            with self.engine.connect() as db:
                current = db.scalars(
                    text("SELECT candidate_id FROM product.material_content_current")
                )
                self.assertEqual(set(current), set(candidates[:2]))

    def test_same_task_can_use_different_methods_in_two_chapters(self) -> None:
        """同一 Task 的采用按章节生效，取消一章不会改变另一章。"""
        textbook, imported, source = uuid4(), uuid4(), uuid4()
        first, second = uuid4(), uuid4()
        with self.api() as client:
            admin = _login(client, "operator")
            root = _save(client, admin, _body(uuid4(), "两章的同一任务"))
            domain = root.raise_for_status().json()["result"]["object_ref"]["object_id"]
            methods = [
                _save(
                    client,
                    admin,
                    {
                        "request_id": str(uuid4()),
                        "action": "create",
                        "object_kind": "solution",
                        "domain_id": domain,
                        "definition": {"name": name},
                        "change_note": "两章可采用不同方法",
                    },
                )
                .raise_for_status()
                .json()["result"]["object_ref"]
                for name in ("逐步计算", "合并比例")
            ]
            task = (
                _save(
                    client,
                    admin,
                    {
                        "request_id": str(uuid4()),
                        "action": "create",
                        "object_kind": "task",
                        "domain_id": domain,
                        "definition": {"name": "求部分量", "method_refs": methods},
                        "change_note": "章节采用的固定任务",
                    },
                )
                .raise_for_status()
                .json()["result"]["object_ref"]
            )
            # 两章是隔离库的已采用材料夹具，关联写入通过真实 HTTP 和事实事务。
            with self.engine.begin() as db:
                values = {"book": textbook, "import": imported, "domain": domain, "fact": source}
                db.execute(
                    text(
                        "INSERT INTO product.material_import "
                        "(import_id,textbook_id,status,revision,source_revision,content_revision,"
                        "created_at,updated_at,source_event_id) "
                        "VALUES (:import,:book,'active',1,1,1,now(),now(),:fact)"
                    ),
                    values,
                )
                db.execute(
                    text(
                        "INSERT INTO product.course"
                        "(course_id,domain_id,name,deleted,source_event_id) "
                        "SELECT :book,:domain,'测试课程',false,source_event_id "
                        "FROM domain.directory WHERE object_id=:domain"
                    ),
                    values,
                )
                db.execute(
                    text(
                        "INSERT INTO product.textbook "
                        "(textbook_id,course_id,domain_id,import_id,metadata,metadata_revision,"
                        "created_at,source_event_id) "
                        "VALUES (:book,:book,:domain,:import,"
                        "jsonb_build_object('title','M1 test'),1,now(),:fact)"
                    ),
                    values,
                )
                for order, chapter in enumerate((first, second), 1):
                    db.execute(
                        text(
                            "INSERT INTO product.material_chapter "
                            "(chapter_id,textbook_id,title,sort_order,revision,catalog_basis_ref,"
                            "updated_at,source_event_id) "
                            "VALUES (:chapter,:book,:title,:position,1,'{}',now(),:fact)"
                        ),
                        {**values, "chapter": chapter, "title": f"第{order}章", "position": order},
                    )

            headers = {"Origin": _ORIGIN, **session_headers(admin)}
            paths = [
                f"/api/m1/textbooks/{textbook}/chapters/{chapter}/associations"
                for chapter in (first, second)
            ]
            relations: list[Ref] = []
            for path, method in zip(paths, methods, strict=True):
                saved = (
                    client.post(
                        path,
                        headers=headers,
                        json={
                            "request_id": str(uuid4()),
                            "action": "add",
                            "task_ref": task,
                            "method_refs": [method],
                        },
                    )
                    .raise_for_status()
                    .json()["result"]
                )
                relations.append(Ref.model_validate(saved["association_ref"]))
                self.assertEqual(saved["method_refs"], [method])
            removed = client.post(
                paths[0],
                headers=headers,
                json={
                    "request_id": str(uuid4()),
                    "action": "remove",
                    "task_ref": task,
                    "association_id": relations[0].id,
                    "expected_revision": relations[0].revision,
                },
            )
            self.assertEqual(removed.status_code, 200, removed.text)
            self.assertEqual(client.get(paths[0], headers=headers).json()["items"], [])
            remaining = client.get(paths[1], headers=headers).raise_for_status().json()["items"]
            self.assertEqual(remaining[0]["association_ref"], relations[1].model_dump(mode="json"))
            self.assertEqual(remaining[0]["method_refs"], [methods[1]])

            # 保存端已经持有教材行锁时，删除须等待这次短事务结束。
            endpoint = f"/api/m1/material-imports/{imported}/delete"
            confirmed = {
                "owner": "product",
                "type": "deletion_scope",
                "id": str(imported),
                "revision": 1,
            }
            with ThreadPoolExecutor(1) as worker:
                with self.engine.begin() as db:
                    lock = db.scalar(
                        text(
                            "SELECT import_id FROM product.material_import "
                            "WHERE import_id=:id FOR UPDATE"
                        ),
                        {"id": imported},
                    )
                    self.assertEqual(lock, imported)
                    deleting = worker.submit(
                        client.post,
                        endpoint,
                        headers=headers,
                        json={
                            "request_id": str(uuid4()),
                            "expected_revision": 1,
                            "confirmed_scope_ref": confirmed,
                        },
                    )
                    with self.assertRaises(TimeoutError):
                        deleting.result(timeout=0.2)
                self.assertEqual(deleting.result(timeout=5).status_code, 200)

            stale = client.post(
                paths[1],
                headers=headers,
                json={
                    "request_id": str(uuid4()),
                    "action": "update",
                    "task_ref": task,
                    "association_id": relations[1].id,
                    "expected_revision": 1,
                    "method_refs": [methods[0]],
                },
            )
            self.assertEqual(stale.status_code, 404, stale.text)
            domain_definition = client.get(
                f"{_LIST}/{domain}/objects/{task['object_id']}?version=1", headers=headers
            )
            self.assertEqual(domain_definition.status_code, 200, domain_definition.text)
            self.assert_material_source_invalidated(client, imported, domain)

    def assert_material_source_invalidated(
        self, client: TestClient, imported: UUID, domain_id: str
    ) -> None:
        """固定三个隔离待办，使用真实删除事件检验领域投影及重新接收。"""
        input_id = uuid4()
        pending, completed, other = uuid4(), uuid4(), uuid4()
        with self.engine.begin() as db:
            payload = db.scalar(
                text(
                    "SELECT payload FROM runtime.handoffs WHERE kind='publish' "
                    "AND payload->>'event_type'='MaterialImportDeleted' "
                    "AND payload->>'scope_id'=:id"
                ),
                {"id": str(imported)},
            )
            notice = EventNotice.model_validate_json(canonical_json(payload))
            db.execute(
                text(
                    "INSERT INTO domain.artifact "
                    "(artifact_id,domain_id,kind,payload,created_at,source_event_id) "
                    "VALUES (:input,:domain,'input','{}',now(),:event)"
                ),
                {"input": input_id, "domain": domain_id, "event": notice.event_id},
            )
            for item, origin, state in (
                (pending, imported, "pending"),
                (completed, imported, "completed"),
                (other, uuid4(), "pending"),
            ):
                candidate = uuid4()
                source = IntakeSource(
                    candidate_ref=CandidateRef(
                        candidate_id=candidate, candidate_revision=1, basis_revision=1
                    ),
                    candidate_fact=EventPartRef(
                        event_id=notice.event_id, record_id=str(candidate), path=""
                    ),
                    adoption_ref=Ref(owner="product", type="material_adoption", id=str(uuid4())),
                )
                db.execute(
                    text(
                        "INSERT INTO domain.intake_item(item_id,domain_id,candidate_key,source_ref,"
                        "input_artifact_id,kind,title,group_id,state,revision,created_at,"
                        "source_event_id) "
                        "VALUES (:id,:domain,:key,CAST(:source AS jsonb),:input,'kc','验证来源',"
                        ":id,:state,1,now(),:event)"
                    ),
                    {
                        "id": item,
                        "domain": domain_id,
                        "key": f"{origin}:{candidate}:1:1",
                        "source": source.model_dump_json(),
                        "input": input_id,
                        "state": state,
                        "event": notice.event_id,
                    },
                )

        app = client.app
        portal = client.portal
        assert isinstance(app, FastAPI) and portal is not None
        engine: AsyncEngine = app.state.database
        processing: IntakeProcessing = app.state.domain_intake_processing

        async def deliver() -> Acceptance:
            async with engine.begin() as connection:
                return await processing.invalidate_source(connection, notice)

        result = portal.call(deliver)
        self.assertEqual(result.disposition, "accepted")
        self.assertEqual([item.id for item in result.arrangement_refs], [str(pending)])
        self.assertEqual(portal.call(deliver).disposition, "ignored")

        with self.engine.connect() as db:
            rows = db.execute(
                text("SELECT item_id,state,revision FROM domain.intake_item WHERE domain_id=:id"),
                {"id": domain_id},
            )
            self.assertEqual(
                {row.item_id: (row.state, row.revision) for row in rows},
                {
                    pending: ("removed", 2),
                    completed: ("completed", 1),
                    other: ("pending", 1),
                },
            )

    def _verify_delayed_goal(
        self, client: TestClient, target: TargetView, chapters: tuple[UUID, UUID]
    ) -> None:
        def send(
            route: str,
            body: object,
            session: SessionView,
            method: str = "POST",
        ) -> dict[str, JsonValue]:
            value = client.request(
                method,
                "/api/m1" + route,
                headers={"Origin": _ORIGIN, **session_headers(session)},
                json=body,
            )
            self.assertEqual(value.status_code, 200, value.text)
            return value.json()

        def adopt(target_ref: dict[str, JsonValue], previous: JsonValue) -> dict[str, JsonValue]:
            operator = _login(client, "operator")
            chapter_data: list[dict[str, JsonValue]] = [
                {"chapter_id": str(chapter), "revision": 1, "content_refs": []}
                for chapter in chapters
            ]
            check = send(
                "/course-applications/checks",
                {
                    "request_id": str(uuid4()),
                    "textbook_id": str(target.textbook_id),
                    "target_ref": target_ref,
                    "expected_application_ref": previous,
                    "chapters": chapter_data,
                },
                operator,
            )
            result = check["result"]
            assert isinstance(result, dict)
            readiness = result["readiness"]
            assert isinstance(readiness, list)
            detection_rows = [
                row for row in readiness if isinstance(row, dict) and row["purpose"] == "detection"
            ]
            self.assertEqual(len(detection_rows), len(chapters))
            self.assertTrue(all(row["status"] == "ready" for row in detection_rows))
            applied = send(
                "/course-applications/confirmations",
                {
                    "request_id": str(uuid4()),
                    "check_ref": result["check_ref"],
                    "expected_application_ref": previous,
                },
                operator,
            )["result"]
            assert isinstance(applied, dict)
            return applied

        current = adopt(target.target_ref.model_dump(mode="json"), None)
        student = _login(client, "student")
        usage = (
            client.get("/api/m1/usage-conditions", headers=session_headers(student))
            .raise_for_status()
            .json()
        )
        send(
            "/usage-confirmations",
            {
                "request_id": str(uuid4()),
                "expected_revision": usage["revision"],
                "confirmation": {
                    "student_id": str(student.account.account_id),
                    "kind": "student_assent",
                    "notice_ref": usage["notice_ref"],
                    "source_ref": usage["source_ref"],
                    "decision": "accepted",
                },
            },
            student,
        )
        opened = send(
            "/learning-spaces/open",
            {
                "request_id": str(uuid4()),
                "action": "create",
                "textbook_id": str(target.textbook_id),
                "target_id": str(target.target_ref.target_id),
                "expected_application_ref": current["application_ref"],
            },
            student,
        )["result"]
        assert isinstance(opened, dict) and isinstance(opened["space"], dict)
        scope_id = opened["space"]["space_id"]
        assert isinstance(scope_id, str)
        self._verify_activity_forest(client, student, opened)
        self._verify_student_turn(client, student, scope_id)
        listing = client.get("/api/m1/learning-spaces", headers=session_headers(student))
        self.assertEqual(listing.raise_for_status().json()["recent_space_id"], scope_id)
        operator = _login(client, "operator")
        body = {
            "textbook_id": str(target.textbook_id),
            "title": target.title + "（另一目标）",
            "extraction_id": str(target.extraction_id),
            "assessment_id": str(target.assessment_id),
            "items": [item.model_dump(mode="json", exclude={"item_id"}) for item in target.items],
        }
        frozen = client.post(
            "/api/m1/learning-targets",
            headers={"Origin": _ORIGIN, **session_headers(operator)},
            json={
                **body,
                "action": "update",
                "target_id": str(target.target_ref.target_id),
                "expected_revision": target.target_ref.revision,
                "request_id": str(uuid4()),
            },
        )
        self.assertEqual(frozen.status_code, 409, frozen.text)
        self.assertEqual(frozen.json()["error"]["code"], "target_published")
        revised = send(
            "/learning-targets", {**body, "action": "create", "request_id": str(uuid4())}, operator
        )["result"]
        assert isinstance(revised, dict) and isinstance(revised["target"], dict)
        ref = revised["target"]["target_ref"]
        assert isinstance(ref, dict)
        updated = adopt(ref, None)
        self.assertEqual(updated["application_version"], 1)
        self.assertEqual(updated["affected_spaces"], [])
        student = _login(client, "student")
        create = {
            "action": "create",
            "textbook_id": str(target.textbook_id),
            "target_id": ref["target_id"],
            "expected_application_ref": updated["application_ref"],
        }
        newer_space = send(
            "/learning-spaces/open", {**create, "request_id": str(uuid4())}, student
        )["result"]
        again = send("/learning-spaces/open", {**create, "request_id": str(uuid4())}, student)[
            "result"
        ]
        assert isinstance(newer_space, dict) and isinstance(newer_space["space"], dict)
        assert isinstance(again, dict)
        new_scope = newer_space["space"]["space_id"]
        assert isinstance(new_scope, str)
        self.assertNotEqual(new_scope, scope_id)
        self.assertEqual(again["space"], newer_space["space"])
        self.assertFalse(again["created"])
        listing = client.get("/api/m1/learning-spaces", headers=session_headers(student))
        self.assertEqual(listing.raise_for_status().json()["recent_space_id"], new_scope)
        prior = send(
            "/learning-spaces/open",
            {"request_id": str(uuid4()), "action": "enter", "space_id": scope_id},
            student,
        )["result"]
        assert isinstance(prior, dict)
        self.assertEqual(prior["adoption"], opened["adoption"])
        listing = client.get("/api/m1/learning-spaces", headers=session_headers(student))
        self.assertEqual(listing.raise_for_status().json()["recent_space_id"], scope_id)
        with self.engine.connect() as db:
            triggers = db.execute(
                text(
                    "SELECT scope_id,event_id FROM runtime.events "
                    "WHERE scope_id IN (:older,:newer) AND event_type='LearningTargetApplied'"
                ),
                {"older": UUID(scope_id), "newer": UUID(new_scope)},
            )
            indexed = {str(row.scope_id): row.event_id for row in triggers}
        self.assertEqual(len(indexed), 2)

        async def deliver(trigger: UUID, space_id: str) -> Acceptance:
            assert isinstance(client.app, FastAPI)
            state = client.app.state
            handler = configure_goals(state.learning_targets)
            async with state.database.begin() as db:
                return await handler.receive(
                    db,
                    EventNotice(
                        delivery_id=uuid4(),
                        event_id=trigger,
                        event_type="LearningTargetApplied",
                        producer="product",
                        scope_kind="learning_space",
                        scope_id=UUID(space_id),
                        schema_version=1,
                        handoff_id=uuid4(),
                    ),
                )

        assert client.portal is not None
        newest = client.portal.call(deliver, indexed[new_scope], new_scope).arrangement_refs[0]
        oldest = client.portal.call(deliver, indexed[scope_id], scope_id).arrangement_refs[0]
        self.assertEqual(
            client.portal.call(deliver, indexed[scope_id], scope_id).arrangement_refs, [oldest]
        )
        with self.engine.connect() as db:
            rows = db.execute(
                text(
                    "SELECT goal_evaluation_id,current_state_applied "
                    "FROM evaluation.goal_evaluation "
                    "WHERE scope_id IN (:older,:newer)"
                ),
                {"older": UUID(scope_id), "newer": UUID(new_scope)},
            ).all()
        self.assertEqual(
            dict((str(row[0]), row[1]) for row in rows), {newest.id: True, oldest.id: True}
        )

    def _verify_activity_forest(
        self, client: TestClient, student: SessionView, opened: dict[str, JsonValue]
    ) -> None:
        """用实际空间验证活动命令、嵌套返回和只读历史定位。"""
        from deermind.product.public.courses import SpaceOpenResult
        from deermind.spaces.interaction.conversation import Conversation
        from deermind.spaces.interaction.public import ActivityRef

        view = SpaceOpenResult.model_validate_json(canonical_json(opened))
        scope = view.space.space_id
        path = f"/api/m1/learning-spaces/{scope}"
        headers = {"Origin": _ORIGIN, **session_headers(student)}
        app, portal = client.app, client.portal
        assert isinstance(app, FastAPI) and portal is not None
        conversation: Conversation = app.state.conversation

        def read(**query: str) -> dict[str, JsonValue]:
            return (
                client.get(f"{path}/conversation", headers=headers, params=query)
                .raise_for_status()
                .json()
            )

        def control(ref: ActivityRef, action: str) -> dict[str, JsonValue]:
            current_position = read(view="current")["current"]
            assert isinstance(current_position, dict)
            body = {
                "request_id": str(uuid4()),
                "expected_path_revision": current_position["latest_message_seq"],
                "action": action,
                "activity_ref": ref.model_dump(mode="json"),
                "expected_activity_revision": ref.revision,
            }
            first = client.post(f"{path}/activity-actions", headers=headers, json=body)
            self.assertEqual(first.status_code, 200, first.text)
            self.assertEqual(
                client.post(f"{path}/activity-actions", headers=headers, json=body).json(),
                first.json(),
            )
            receipt = client.get(
                "/api/m1/requests/receipt",
                headers=headers,
                params={
                    "action": "interaction.control_activity",
                    "resource_kind": "learning_space",
                    "resource_id": str(scope),
                    "request_id": str(body["request_id"]),
                },
            )
            self.assertEqual(receipt.status_code, 200, receipt.text)
            self.assertEqual(receipt.json()["result"], first.json()["result"])
            return first.json()

        async def begin(name: str, parent: ActivityRef | None = None) -> ActivityRef:
            # 夹具只替代尚未接线的活动启动者，运行事件仍走正式事务。
            from deermind.product.public.catalog import default_guides
            from deermind.spaces.interaction.guide_flow import guide_config

            guide = next(g for g in default_guides() if g.activity == "explanation")
            config = Ref(
                owner="product", type="activity_guide", id=str(guide.id), revision=guide.version
            )
            fixed = guide_config("explanation", guide, config)
            assert fixed is not None
            async with conversation.engine.begin() as db:
                return await conversation.begin(
                    db,
                    scope,
                    student.account.account_id,
                    view.adoption.adoption_ref,
                    config,
                    fixed.definition,
                    "explanation",
                    name,
                    view.entry_event_ref,
                    parent_id=parent.activity_id if parent else None,
                )

        current = read(view="current")["current"]
        assert isinstance(current, dict)
        self.assertEqual(current["path"], [])
        root = portal.call(begin, "第一项")
        child = portal.call(begin, "其中一轮后追问", root)
        control(child, "pause")
        self.assertEqual(
            read(view="current")["current"],
            {
                "active_input_id": None,
                "prepared_plan": None,
                "allowed_actions": [],
                "current_activity": None,
                "current_round": None,
                "latest_message_seq": 3,
                "path": [],
            },
        )
        records = (
            client.get(
                f"{path}/activity-history",
                headers=headers,
                params={"continuable": True, "learning_only": True, "keyword": "轮后追问"},
            )
            .raise_for_status()
            .json()
        )
        self.assertEqual(records["match_ids"], [str(child.activity_id)])
        resumed = child.model_copy(update={"revision": 2})
        control(resumed, "resume")
        stale = client.post(
            f"{path}/activity-actions",
            headers=headers,
            json={
                "request_id": str(uuid4()),
                "action": "finish",
                "activity_ref": child.model_dump(mode="json"),
                "expected_activity_revision": 1,
                "expected_path_revision": 4,
            },
        )
        self.assertEqual(stale.status_code, 409)
        control(child.model_copy(update={"revision": 3}), "finish")
        parent_now = read(view="current")["current"]
        assert isinstance(parent_now, dict) and isinstance(parent_now["current_activity"], dict)
        self.assertEqual(parent_now["current_activity"]["name"], "第一项")
        control(
            ActivityRef.model_validate(parent_now["current_activity"]["activity_ref"]), "finish"
        )
        next_root = portal.call(begin, "第二项")
        roots = read(view="activity_tree", limit="1")
        assert isinstance(roots["next_cursor"], str)
        older = read(view="activity_tree", limit="1", cursor=roots["next_cursor"])
        assert isinstance(older["items"], list) and isinstance(older["items"][0], dict)
        self.assertEqual(older["items"][0]["name"], "第一项")
        nested = read(view="activity_tree", activity_ref=str(root.activity_id))["items"]
        assert isinstance(nested, list) and isinstance(nested[0], dict)
        anchor = nested[0]["first_message_ref"]
        assert isinstance(anchor, str)
        page = read(view="messages", anchor_message_id=anchor)["items"]
        assert isinstance(page, list)
        self.assertTrue(
            any(isinstance(item, dict) and item["message_id"] == anchor for item in page)
        )
        current = read(view="current")["current"]
        assert isinstance(current, dict) and isinstance(current["current_activity"], dict)
        self.assertEqual(
            current["current_activity"]["activity_ref"], next_root.model_dump(mode="json")
        )
        control(next_root, "pause")
        other = portal.call(begin, "换个主题")
        previous = next_root.model_copy(update={"revision": 2})
        wrong = client.post(
            f"{path}/activity-actions",
            headers=headers,
            json={
                "request_id": str(uuid4()),
                "activity_ref": previous.model_dump(mode="json"),
                "expected_activity_revision": 2,
                "expected_path_revision": 0,
                "action": "resume",
            },
        )
        self.assertEqual(wrong.status_code, 409, wrong.text)
        control(previous, "resume")
        control(other.model_copy(update={"revision": 2}), "resume")
        control(other.model_copy(update={"revision": 3}), "finish")
        control(next_root.model_copy(update={"revision": 4}), "resume")
        control(next_root.model_copy(update={"revision": 5}), "finish")

    def _verify_student_turn(self, client: TestClient, student: SessionView, scope: str) -> None:
        """受理、忙时拒绝、停止、终态补读在同一实际空间验证。"""
        from deermind.abstractions.executions import RunInput
        from deermind.bootstrap.courses import configure_student_turns
        from deermind.bootstrap.student_operation import student_config
        from deermind.foundation.system.executions import commands, store
        from deermind.spaces.interaction.turn_requests import TurnRequests

        assert isinstance(client.app, FastAPI) and client.portal is not None
        app_state = client.app.state
        turns: TurnRequests = app_state.student_turns
        with patch.dict("os.environ", {"M1_STUDENT_MODEL_ENABLED": "true"}):
            turns.config = student_config()
        context = configure_student_turns(
            app_state.course_spaces,
            app_state.conversation,
            app_state.materials.attachments,
            app_state.settings,
        ).context_builder
        path = f"/api/m1/learning-spaces/{scope}"
        headers = {"Origin": _ORIGIN, **session_headers(student)}

        from deermind.spaces.interaction.public import CurrentConversation

        def position() -> CurrentConversation:
            response = client.get(
                f"{path}/conversation", headers=headers, params={"view": "current"}
            )
            return CurrentConversation.model_validate_json(
                canonical_json(response.raise_for_status().json()["current"])
            )

        command: dict[str, JsonValue] = {
            "request_id": str(uuid4()),
            "entry": "home",
            "expected_path_revision": position().latest_message_seq,
            "input": {"text": "你好，DeerMind。", "attachment_refs": [], "explicit_refs": []},
        }
        accepted = client.post(f"{path}/inputs", headers=headers, json=command)
        self.assertEqual(accepted.status_code, 202, accepted.text)
        self.assertEqual(
            client.post(f"{path}/inputs", headers=headers, json=command).json(),
            accepted.json(),
        )
        other = client.post(
            f"{path}/inputs", headers=headers, json={**command, "request_id": str(uuid4())}
        )
        self.assertEqual(other.status_code, 409, other.text)
        self.assertEqual(other.json()["error"]["code"], "interaction_busy")
        query = {
            "action": "interaction.handle_input",
            "resource_kind": "learning_space",
            "resource_id": scope,
            "request_id": str(command["request_id"]),
        }
        receipt = client.get("/api/m1/requests/receipt", headers=headers, params=query)
        self.assertEqual(receipt.json()["receipt_state"], "accepted", receipt.text)
        self.assertEqual(receipt.json()["execution_ref"], accepted.json()["execution_ref"])
        stop = {
            "request_id": str(uuid4()),
            "action": "stop_reply",
            "target_input_id": accepted.json()["input_id"],
        }
        stopped = client.post(f"{path}/activity-actions", headers=headers, json=stop)
        self.assertEqual(stopped.status_code, 200, stopped.text)
        self.assertEqual(stopped.json()["result"]["outcome"], "stopped")
        self.assertIsNone(stopped.json()["result"]["current"]["active_input_id"])
        self.assertEqual(
            client.post(f"{path}/activity-actions", headers=headers, json=stop).json(),
            stopped.json(),
        )
        receipt = client.get("/api/m1/requests/receipt", headers=headers, params=query)
        self.assertEqual(receipt.json()["receipt_state"], "completed", receipt.text)
        self.assertEqual(receipt.json()["result"]["outcome"], "cancelled")
        messages = client.get(f"{path}/conversation", headers=headers, params={"view": "messages"})
        self.assertEqual(messages.status_code, 200, messages.text)
        student_messages = [
            item["parts"][0]["text"]
            for item in messages.json()["items"]
            if item["role"] == "student"
        ]
        self.assertEqual(student_messages, ["你好，DeerMind。"])

        stale = client.post(
            f"{path}/inputs", headers=headers, json={**command, "request_id": str(uuid4())}
        )
        self.assertEqual(stale.status_code, 409, stale.text)
        first = position().current_activity
        assert first is not None
        self.assertEqual(first.type, "free_chat")
        self.assertEqual(
            [
                item["activity_ref"]["activity_id"]
                for item in messages.json()["items"]
                if item["role"] == "student"
            ],
            [str(first.activity_ref.activity_id)],
        )
        command["expected_path_revision"] = position().latest_message_seq
        failed_id = str(uuid4())
        next_turn = client.post(
            f"{path}/inputs", headers=headers, json={**command, "request_id": failed_id}
        )
        self.assertEqual(next_turn.status_code, 202, next_turn.text)

        async def fail(work_id: UUID) -> None:
            async with turns.engine.begin() as db:
                work = await store.load(db, work_id)
                assert work.active_attempt_id is not None
                attempt = await store.attempt(db, work.active_attempt_id)
                run = RunInput(
                    execution_id=work.execution_id,
                    attempt_id=attempt.attempt_id,
                    input_ref=work.input_ref,
                    implementation_ref=work.implementation_ref,
                    ai_config_ref=work.ai_config_ref,
                    deadline_at=attempt.deadline_at,
                )
            prepared = await context.build(run)
            self.assertIn('"context_ref"', prepared)
            async with turns.engine.begin() as db:
                await commands.fail(
                    db,
                    turns.registry,
                    run,
                    Ref(owner="runtime", type="execution_failure", id="MODEL_TEST_FAILURE"),
                )

        client.portal.call(fail, UUID(next_turn.json()["execution_ref"]))
        failed = client.get(
            "/api/m1/requests/receipt", headers=headers, params={**query, "request_id": failed_id}
        )
        self.assertEqual(failed.status_code, 200, failed.text)
        self.assertEqual(failed.json()["result"]["outcome"], "failed")
        self.assertEqual(failed.json()["result"]["message_refs"], [])
        self.assertIsNone(failed.json()["result"]["current"]["active_input_id"])

        second = position().current_activity
        assert second is not None
        self.assertNotEqual(second.root_id, first.root_id)
        old = client.post(
            f"{path}/inputs",
            headers=headers,
            json={
                **command,
                "entry": "activity",
                "activity_ref": first.activity_ref.model_dump(mode="json"),
                "request_id": str(uuid4()),
                "expected_path_revision": position().latest_message_seq,
            },
        )
        self.assertEqual(old.status_code, 409, old.text)
        command["expected_path_revision"] = position().latest_message_seq
        newer = client.post(
            f"{path}/inputs", headers=headers, json={**command, "request_id": str(uuid4())}
        )
        self.assertEqual(newer.status_code, 202, newer.text)
        stale_retry = client.post(
            f"{path}/input-retries",
            headers=headers,
            json={
                "request_id": str(uuid4()),
                "execution_ref": next_turn.json()["execution_ref"],
            },
        )
        self.assertEqual(stale_retry.status_code, 409, stale_retry.text)
        self.assertEqual(stale_retry.json()["error"]["code"], "revision_conflict")
        current = client.get(f"{path}/conversation", headers=headers, params={"view": "current"})
        self.assertEqual(current.json()["current"]["active_input_id"], newer.json()["input_id"])
        cleanup = client.post(
            f"{path}/activity-actions",
            headers=headers,
            json={**stop, "request_id": str(uuid4()), "target_input_id": newer.json()["input_id"]},
        )
        self.assertEqual(cleanup.status_code, 200, cleanup.text)

    def test_knowledge_versions_catalog_and_original_receipt(self) -> None:
        """并行提交同一旧版，仅一个生效；删除后仍保留原文与原收据。"""
        request_id = uuid4()
        with self.api() as client:
            admin = _login(client, "operator")
            headers = session_headers(admin)
            root = _save(client, admin, _body(uuid4(), "数学")).raise_for_status().json()
            other = _save(client, admin, _body(uuid4(), "物理")).raise_for_status().json()
            domain_id, other_id = (
                item["result"]["object_ref"]["object_id"] for item in (root, other)
            )
            catalog = f"{_LIST}/{domain_id}/objects"
            definition: dict[str, JsonValue] = {
                "name": "等分",
                "definition": _content("分母", with_formula=True),
                "applicability": _content("平均分"),
            }
            create: dict[str, JsonValue] = {
                "request_id": str(request_id),
                "object_kind": "kc",
                "action": "create",
                "domain_id": domain_id,
                "change_note": "登记",
                "definition": definition,
            }
            invalid: dict[str, JsonValue] = {
                **create,
                "definition": {**definition, "applicability": {}},
            }
            rejected = _save(client, admin, invalid)
            self.assertEqual(rejected.status_code, 400)
            self.assertTrue(
                any(
                    issue["path"].startswith("/definition/applicability")
                    for issue in rejected.json()["error"]["issues"]
                )
            )
            original = _save(client, admin, create).raise_for_status().json()
            ref = original["result"]["object_ref"]
            object_id = ref["object_id"]
            path = f"{catalog}/{object_id}"
            before = client.get(path, headers=headers).raise_for_status().json()["object"]
            self.assertEqual(
                before["content"]["definition"]["blocks"][0]["payload"]["spans"][1],
                {"type": "math", "expression": {"op": "number", "value": "4", "cancel_to": []}},
            )
            self.assertEqual(
                client.get(f"{_LIST}/{other_id}/objects/{object_id}", headers=headers).status_code,
                404,
            )
            _save(
                client,
                admin,
                {
                    **create,
                    "request_id": str(uuid4()),
                    "definition": {
                        **before["content"],
                        "name": "细分",
                    },
                },
            ).raise_for_status()
            page = (
                client.get(catalog, headers=headers, params={"limit": 1}).raise_for_status().json()
            )
            self.assertTrue(page["next_cursor"])
            next_page = (
                client.get(
                    catalog, headers=headers, params={"cursor": page["next_cursor"], "limit": 1}
                )
                .raise_for_status()
                .json()
            )
            self.assertNotEqual(page["items"][0]["object_ref"], next_page["items"][0]["object_ref"])
            base = {
                "object_kind": "kc",
                "action": "update",
                "object_ref": ref,
                "expected_version": 1,
                "change_note": "补充适用条件",
            }

            def revise(text_value: str) -> Response:
                return _save(
                    client,
                    admin,
                    {
                        **base,
                        "request_id": str(uuid4()),
                        "definition": {**before["content"], "applicability": _content(text_value)},
                    },
                )

            with ThreadPoolExecutor(max_workers=2) as pool:
                responses = list(pool.map(revise, ("四块", "五块")))
            self.assertEqual(sorted(response.status_code for response in responses), [200, 409])
            self.assertEqual(
                next(r for r in responses if r.status_code == 409).json()["error"]["code"],
                "version_conflict",
            )
            current = client.get(path, headers=headers).raise_for_status().json()["object"]
            self.assertEqual(current["object_ref"]["version"], 2)
            self.assertEqual(current["content"]["definition"], before["content"]["definition"])
            self.assertEqual(
                client.get(catalog, headers=headers, params={"cursor": page["next_cursor"]}).json()[
                    "error"
                ]["code"],
                "read_range_changed",
            )
            deletion = {
                **base,
                "request_id": str(uuid4()),
                "action": "soft_delete",
                "object_ref": current["object_ref"],
                "expected_version": 2,
            }
            removed = _save(client, admin, deletion).raise_for_status().json()
            self.assertEqual(removed["result"]["object_ref"]["version"], 3)
            self.assertEqual(client.get(path, headers=headers).status_code, 404)
            listing = client.get(catalog, headers=headers).raise_for_status().json()["items"]
            self.assertEqual([item["name"] for item in listing], ["细分"])
            history = client.get(path, headers=headers, params={"version": 1}).raise_for_status()
            self.assertEqual(history.json()["object"], {**before, "is_identity_deleted": True})
            replay = _receipt(client, admin, request_id, admin.account.account_id)
            self.assertEqual(replay.raise_for_status().json()["result"], original["result"])
            self.assertEqual(_save(client, admin, create).raise_for_status().json(), original)
            self.assertEqual(_save(client, admin, deletion).raise_for_status().json(), removed)
            self.assertEqual(self.persisted_counts(), (4, 6, 6, 6, 6, 2))

    def test_task_conditions_versions_and_separate_cognitive_responsibilities(self) -> None:
        """解释和计算各有身份；非法条件不保存，修订保留精确版本与原收据。"""
        with self.api() as client:
            admin = _login(client, "operator")
            headers = session_headers(admin)
            root = _save(client, admin, _body(uuid4(), "路程与速度")).raise_for_status().json()
            domain_id = root["result"]["object_ref"]["object_id"]
            catalog = f"{_LIST}/{domain_id}/objects"
            request_id = uuid4()
            definition: dict[str, JsonValue] = {
                "name": "解释匀速路程关系",
                "responsibility": _content("说明单位时间路程如何累积"),
                "expected_output": _content("说明速度、时间和路程之间的关系"),
                "completion_conditions": _content("能解释每个量的意义", with_formula=True),
                "applicability": _content("速度保持不变，行进时间 t > 0，单位相容"),
                "boundaries": _content("排除变速运动"),
            }
            create: dict[str, JsonValue] = {
                "request_id": str(request_id),
                "object_kind": "task",
                "action": "create",
                "domain_id": domain_id,
                "change_note": "定义解释责任",
                "definition": definition,
            }
            invalid_cases: tuple[tuple[str, JsonValue, str], ...] = (
                ("completion_conditions", _content("  "), "/definition/completion_conditions"),
                (
                    "applicability",
                    {**_content("条件"), "role": "statement"},
                    "/definition/applicability",
                ),
            )
            for field, value, expected_path in invalid_cases:
                rejected = _save(
                    client, admin, {**create, "definition": {**definition, field: value}}
                )
                self.assertEqual(rejected.status_code, 400)
                self.assertTrue(
                    any(
                        issue["path"].startswith(expected_path)
                        for issue in rejected.json()["error"]["issues"]
                    )
                )
            removed_field = _save(
                client, admin, {**create, "definition": {**definition, "parameters": []}}
            )
            self.assertEqual(removed_field.status_code, 400)
            self.assertEqual(self.persisted_counts(), (1,) * 6)
            explanation = _save(client, admin, create).raise_for_status().json()
            self.assertEqual(
                [gap["path"] for gap in explanation["result"]["gaps"]], ["/method_refs"]
            )
            ref = explanation["result"]["object_ref"]
            path = f"{catalog}/{ref['object_id']}"
            before = client.get(path, headers=headers).raise_for_status().json()["object"]
            spans = before["content"]["applicability"]["blocks"][0]["payload"]["spans"]
            self.assertEqual(
                spans, [{"type": "text", "text": "速度保持不变，行进时间 t > 0，单位相容"}]
            )
            self.assertNotIn("parameters", before["content"])
            calculation = (
                _save(
                    client,
                    admin,
                    {
                        **create,
                        "request_id": str(uuid4()),
                        "definition": {
                            "name": "根据匀速与时间求路程",
                            "responsibility": _content("根据给定数值计算路程"),
                        },
                    },
                )
                .raise_for_status()
                .json()
            )
            self.assertNotEqual(calculation["result"]["object_ref"]["object_id"], ref["object_id"])
            self.assertIn(
                "/completion_conditions", [g["path"] for g in calculation["result"]["gaps"]]
            )
            listing = client.get(catalog, headers=headers, params={"kinds": "task"})
            self.assertEqual(len(listing.raise_for_status().json()["items"]), 2)
            knowledge = client.get(catalog, headers=headers, params={"kinds": "kc"})
            self.assertEqual(knowledge.raise_for_status().json()["items"], [])
            revision: dict[str, JsonValue] = {
                "request_id": str(uuid4()),
                "object_kind": "task",
                "action": "update",
                "object_ref": ref,
                "expected_version": 1,
                "change_note": "补充适用条件",
                "definition": {**before["content"], "applicability": _content("全程保持匀速")},
            }
            updated = _save(client, admin, revision).raise_for_status().json()
            current_ref = updated["result"]["object_ref"]
            self.assertEqual(current_ref["version"], 2)
            stale = _save(client, admin, {**revision, "request_id": str(uuid4())})
            self.assertEqual(stale.status_code, 409)
            self.assertEqual(stale.json()["error"]["code"], "version_conflict")
            history = client.get(path, headers=headers, params={"version": 1}).raise_for_status()
            self.assertEqual(history.json()["object"], before)
            self.assertEqual(
                _receipt(client, admin, request_id, admin.account.account_id).json()["result"],
                explanation["result"],
            )
            self.assertEqual(_save(client, admin, create).raise_for_status().json(), explanation)
            removed = (
                _save(
                    client,
                    admin,
                    {
                        "request_id": str(uuid4()),
                        "object_kind": "task",
                        "action": "soft_delete",
                        "object_ref": current_ref,
                        "expected_version": 2,
                        "change_note": "移除试验定义",
                    },
                )
                .raise_for_status()
                .json()
            )
            self.assertEqual(removed["result"]["object_ref"]["version"], 3)
            self.assertEqual(client.get(path, headers=headers).status_code, 404)
            old = client.get(path, headers=headers, params={"version": 1}).raise_for_status().json()
            self.assertEqual(old["object"], {**before, "is_identity_deleted": True})
            self.assertEqual(self.persisted_counts(), (3, 5, 5, 5, 5, 1))

    def test_solution_relationships_exact_versions_scope_and_cycles(self) -> None:
        """固定版本可追溯，全量与方法过滤都不把先导知识纳入。"""
        with self.api() as client:
            admin = _login(client, "operator")
            headers = session_headers(admin)
            root = _save(client, admin, _body(uuid4(), "分数")).raise_for_status().json()
            other = _save(client, admin, _body(uuid4(), "另一领域")).raise_for_status().json()
            domain_id = root["result"]["object_ref"]["object_id"]
            other_id = other["result"]["object_ref"]["object_id"]

            def create(
                kind: str, content: dict[str, JsonValue], *, domain: str = domain_id
            ) -> Response:
                return _save(
                    client,
                    admin,
                    {
                        "request_id": str(uuid4()),
                        "object_kind": kind,
                        "action": "create",
                        "domain_id": domain,
                        "definition": content,
                        "change_note": "建立定义",
                    },
                )

            def revise(
                kind: str, ref: dict[str, JsonValue], content: dict[str, JsonValue]
            ) -> Response:
                return _save(
                    client,
                    admin,
                    {
                        "request_id": str(uuid4()),
                        "object_kind": kind,
                        "action": "update",
                        "object_ref": ref,
                        "expected_version": ref["version"],
                        "definition": content,
                        "change_note": "修订定义",
                    },
                )

            def saved(response: Response) -> dict[str, JsonValue]:
                self.assertEqual(response.status_code, 200, response.text)
                return response.json()["result"]["object_ref"]

            knowledge: dict[str, JsonValue] = {
                "name": "分数的意义",
                "definition": _content("把整体平均分成若干份"),
                "applicability": _content("可以确定参照整体"),
            }
            kc1 = saved(create("kc", knowledge))
            kc2 = saved(revise("kc", kc1, {**knowledge, "name": "分数的意义（修订）"}))
            another = saved(create("kc", {**knowledge, "name": "等量乘法"}))
            foreign = saved(create("kc", knowledge, domain=other_id))
            invalid = create("solution", {"name": "跨领域", "kc_refs": [foreign]})
            self.assertEqual(invalid.status_code, 400)
            self.assertEqual(invalid.json()["error"]["issues"][0]["path"], "/kc_refs/0")
            invalid = create("task", {"name": "直接挂KC", "kc_refs": [kc1]})
            self.assertEqual(invalid.status_code, 400)
            first = saved(
                create(
                    "solution",
                    {
                        "name": "先求增加量",
                        "key_process": _content("求出增加量再相加"),
                        "kc_refs": [kc1, another],
                    },
                )
            )
            second = saved(create("solution", {"name": "直接乘新比例", "kc_refs": [kc2]}))
            prior_kc = saved(create("kc", {**knowledge, "name": "参照整体"}))
            prior_method = saved(
                create("solution", {"name": "辨认参照整体", "kc_refs": [prior_kc]})
            )
            prior = saved(create("task", {"name": "识别参照整体", "method_refs": [prior_method]}))
            task1 = saved(create("task", {"name": "增加四分之一"}))
            link: dict[str, JsonValue] = {
                "task_ref": prior,
                "reason": "先辨认参照整体",
                "applies_to": "specified",
                "method_refs": [first],
            }
            definition: dict[str, JsonValue] = {
                "name": "增加四分之一",
                "method_refs": [first, second],
                "prerequisites": [link],
            }
            invalid = revise(
                "task",
                task1,
                {
                    **definition,
                    "prerequisites": [{**link, "task_ref": task1}],
                },
            )
            self.assertEqual(invalid.json()["error"]["code"], "dependency_cycle")
            invalid = revise(
                "task",
                task1,
                {
                    **definition,
                    "prerequisites": [{**link, "applies_to": "all"}],
                },
            )
            self.assertEqual(invalid.json()["error"]["code"], "invalid_reference")
            task2 = saved(revise("task", task1, definition))
            cycle = revise(
                "task",
                prior,
                {
                    "name": "识别参照整体",
                    "prerequisites": [
                        {"task_ref": task2, "reason": "形成回路", "applies_to": "all"}
                    ],
                },
            )
            self.assertEqual(cycle.status_code, 400)
            self.assertEqual(cycle.json()["error"]["code"], "dependency_cycle")

            route = f"{_LIST}/{domain_id}/dependencies"
            query = {"task_id": str(task2["object_id"]), "version": 2}
            full = client.get(route, headers=headers, params=query).raise_for_status().json()
            self.assertEqual(full["method_refs"], [first, second])
            self.assertCountEqual(full["kc_refs"], [kc1, kc2, another])
            versions = next(
                group for group in full["kc_sources"] if group["kc_id"] == kc1["object_id"]
            )
            self.assertCountEqual(
                versions["uses"],
                [
                    {"method_ref": first, "kc_ref": kc1},
                    {"method_ref": second, "kc_ref": kc2},
                ],
            )
            a_only = (
                client.get(
                    route,
                    headers=headers,
                    params={**query, "solution_ids": str(first["object_id"])},
                )
                .raise_for_status()
                .json()
            )
            self.assertCountEqual(a_only["kc_refs"], [kc1, another])
            self.assertEqual(a_only["prerequisites"], [link])
            b_only = (
                client.get(
                    route,
                    headers=headers,
                    params={**query, "solution_ids": str(second["object_id"])},
                )
                .raise_for_status()
                .json()
            )
            self.assertEqual(b_only["kc_refs"], [kc2])
            self.assertEqual(b_only["prerequisites"], [])
            wrong_method = client.get(
                route,
                headers=headers,
                params={**query, "solution_ids": str(prior_method["object_id"])},
            )
            self.assertEqual(wrong_method.json()["error"]["code"], "invalid_reference")
            original = (
                client.get(route, headers=headers, params={**query, "version": 1})
                .raise_for_status()
                .json()
            )
            self.assertEqual(original["method_refs"], [])

            removed = _save(
                client,
                admin,
                {
                    "request_id": str(uuid4()),
                    "object_kind": "kc",
                    "action": "soft_delete",
                    "object_ref": kc2,
                    "expected_version": 2,
                    "change_note": "保留旧引用",
                },
            )
            removed.raise_for_status()
            invalid = create("solution", {"name": "不能新用已移除的知识", "kc_refs": [kc1]})
            self.assertEqual(invalid.json()["error"]["code"], "invalid_reference")
            self.assertEqual(
                client.get(route, headers=headers, params=query).raise_for_status().json(), full
            )

        with self.engine.connect() as connection:
            self.assertEqual(
                connection.scalar(text("SELECT count(*) FROM domain.object_reference")), 9
            )
            self.assertFalse(
                connection.scalar(
                    text(
                        "SELECT has_table_privilege("
                        "'deermind_app','domain.object_reference','DELETE')"
                    )
                )
            )

    def test_kc_direct_path_records_basis_and_preserves_old_versions(self) -> None:
        """引用和只代入都无确认，确认固定三版本，原收据和依据可查。"""
        with self.api() as client:
            admin = _login(client, "operator")
            headers = session_headers(admin)
            root = _save(client, admin, _body(uuid4(), "匀速路程")).raise_for_status().json()
            root_id = root["result"]["object_ref"]["object_id"]
            paths_url = f"{_LIST}/{root_id}/kc-test-paths"
            dependencies_url = f"{_LIST}/{root_id}/dependencies"

            def create(kind: str, content: dict[str, JsonValue]) -> dict[str, JsonValue]:
                reply = _save(
                    client,
                    admin,
                    {
                        "request_id": str(uuid4()),
                        "object_kind": kind,
                        "action": "create",
                        "domain_id": root_id,
                        "definition": content,
                        "change_note": "登记",
                    },
                )
                self.assertEqual(reply.status_code, 200, reply.text)
                return reply.json()["result"]["object_ref"]

            def confirm(payload: dict[str, JsonValue]) -> Response:
                return client.post(paths_url, json=payload, headers={"Origin": _ORIGIN, **headers})

            def states(ref: dict[str, JsonValue], version: int = 1) -> list[JsonValue]:
                return (
                    client.get(
                        dependencies_url,
                        headers=headers,
                        params={"task_id": str(ref["object_id"]), "version": version},
                    )
                    .raise_for_status()
                    .json()["kc_test_paths"]
                )

            def original(request_id: str) -> dict[str, JsonValue]:
                return (
                    client.get(
                        _RECEIPT,
                        headers=headers,
                        params={
                            "action": "domain.confirm_kc_path",
                            "resource_kind": "domain",
                            "resource_id": root_id,
                            "request_id": request_id,
                        },
                    )
                    .raise_for_status()
                    .json()
                )

            kc = create(
                "kc",
                {
                    "name": "匀速路程公式为何成立",
                    "definition": _content("每单位时间经过相同路程"),
                    "applicability": _content("匀速，单位一致"),
                },
            )
            method = create(
                "solution",
                {
                    "name": "按单位时间累加",
                    "rationale": _content("同样的量重复相加"),
                    "applicability": _content("每单位时间经过相同路程"),
                    "key_process": _content("用重复累加说明乘法"),
                    "kc_refs": [kc],
                },
            )
            draft_task = create("task", {"name": "只有引用", "method_refs": [method]})
            complete: dict[str, JsonValue] = {
                "name": "解释 d=v×t",
                "method_refs": [method],
                "responsibility": _content("解释速度的含义及路程怎样累加"),
                "expected_output": _content("说明每个量的意义"),
                "completion_conditions": _content("说明匀速条件与单位"),
            }
            good = create("task", complete)
            unassociated = create("task", {**complete, "name": "未采用方法", "method_refs": []})
            reference: dict[str, JsonValue] = {
                "kc_ref": kc,
                "solution_ref": method,
                "task_ref": good,
                "observable_behavior": "解释每单位时间的路程怎样累加，并说出匀速条件。",
                "insufficient_examples": ["只把 3 和 4 代入得 12"],
            }
            self.assertEqual(states(good), [])
            detached = confirm({**reference, "request_id": str(uuid4()), "task_ref": unassociated})
            self.assertEqual(detached.status_code, 400)
            self.assertEqual(detached.json()["error"]["code"], "invalid_reference")
            missing = confirm({**reference, "request_id": str(uuid4()), "task_ref": draft_task})
            self.assertEqual(missing.status_code, 409)
            self.assertEqual(missing.json()["error"]["code"], "not_ready")
            self.assertEqual(states(draft_task), [])

            negative_id = str(uuid4())
            negative: dict[str, JsonValue] = {
                **reference,
                "request_id": negative_id,
                "not_direct_reason": "当前证据只要求代入，没有直接观察解释责任。",
            }
            rejected = confirm(negative)
            self.assertEqual(rejected.status_code, 409)
            recovered = original(negative_id)
            self.assertEqual(recovered["receipt_state"], "rejected")
            self.assertEqual(
                ErrorDetail.model_validate(recovered["error"]),
                ErrorDetail.model_validate(rejected.json()["error"]),
            )
            self.assertTrue(recovered["result_refs"])
            self.assertEqual(confirm(negative).json(), rejected.json())
            self.assertEqual(states(good), [])

            positive_id = str(uuid4())
            positive = {**reference, "request_id": positive_id}
            approved = confirm(positive).raise_for_status().json()
            self.assertEqual(original(positive_id)["result"], approved["result"])
            self.assertEqual(confirm(positive).raise_for_status().json(), approved)
            duplicate = confirm({**positive, "request_id": str(uuid4())}).raise_for_status().json()
            self.assertEqual(duplicate["result"], approved["result"])
            snapshot = states(good)
            self.assertEqual(len(snapshot), 1)

            revised = _save(
                client,
                admin,
                {
                    "request_id": str(uuid4()),
                    "object_kind": "task",
                    "action": "update",
                    "object_ref": good,
                    "expected_version": 1,
                    "definition": {**complete, "name": "解释 d=v×t（修订）"},
                    "change_note": "核对旧确认保留",
                },
            )
            revised.raise_for_status()
            self.assertEqual(states(good, 2), [])
            self.assertEqual(states(good), snapshot)

        with self.engine.connect() as connection:
            self.assertEqual(connection.scalar(text("SELECT count(*) FROM domain.kc_test_path")), 1)
            self.assertEqual(connection.scalar(text("SELECT count(*) FROM domain.artifact")), 3)
            events = connection.execute(
                text(
                    "SELECT event_type,jsonb_array_length(payload->'records') FROM runtime.events "
                    "WHERE event_type IN ('DomainKCTestPathConfirmed','DomainKCTestPathNotReady')"
                )
            ).all()
            self.assertCountEqual(
                events,
                [
                    ("DomainKCTestPathConfirmed", 2),
                    ("DomainKCTestPathNotReady", 1),
                    ("DomainKCTestPathNotReady", 1),
                ],
            )

    def test_create_list_details_replay_and_trace(self) -> None:
        first_request, second_request = uuid4(), uuid4()
        first_body = _body(first_request, "小学数学")
        second_body = _body(second_request, "基础物理")
        with self.api() as client:
            admin = _login(client, "operator")
            headers = session_headers(admin)
            self.assertEqual(client.get(_LIST, headers=headers).json(), {"items": []})
            first_response = _save(client, admin, first_body)
            second_response = _save(client, admin, second_body)
            self.assertEqual((first_response.status_code, second_response.status_code), (200, 200))
            first, second = first_response.json(), second_response.json()
            first_id = UUID(first["result"]["object_ref"]["object_id"])
            second_id = UUID(second["result"]["object_ref"]["object_id"])
            self.assertNotEqual(first_id, second_id)

            listing = client.get(_LIST, headers=headers).raise_for_status().json()["items"]
            self.assertEqual(
                {item["object_ref"]["object_id"]: item["name"] for item in listing},
                {str(first_id): "小学数学", str(second_id): "基础物理"},
            )
            for row in listing:
                self.assertNotIn("version", row["object_ref"])
                self.assertEqual(row["remark"], "领域备注")
                self.assertTrue(row["created_at"])
                self.assertFalse(row["is_deleted"])

            for reply, root, request_id, body in (
                (first, first_id, first_request, first_body),
                (second, second_id, second_request, second_body),
            ):
                ref = {"kind": "domain", "object_id": str(root)}
                self.assertEqual(reply["result"]["object_ref"], ref)
                self.assertEqual(
                    reply["result"]["content_ref"],
                    {"owner": "domain", "object_ref": ref, "path": ""},
                )
                self.assertEqual(reply["result"]["gaps"], [])
                path = f"{_LIST}/{root}/objects/{root}"
                detail = client.get(path, headers=headers).raise_for_status().json()["object"]
                history = client.get(path, headers=headers, params={"version": 1})
                self.assertEqual(history.status_code, 400)
                self.assertEqual(detail["object_ref"], ref)
                self.assertEqual(detail["content"], body["definition"])
                self.assertEqual(detail["content_ref"], reply["result"]["content_ref"])
                self.assertFalse(detail["is_identity_deleted"])
                event_id = UUID(detail["source_event_id"])
                matching = next(item for item in listing if item["object_ref"] == ref)
                self.assertEqual(matching["source_event_id"], str(event_id))
                self.assert_trace(
                    root, event_id, UUID(reply["request_ref"]), request_id, body, admin
                )
                recovered = _receipt(client, admin, request_id, admin.account.account_id)
                receipt = recovered.raise_for_status().json()
                self.assertEqual(receipt["receipt_state"], "completed")
                self.assertEqual(receipt["receipt_ref"], reply["request_ref"])
                self.assertEqual(receipt["result"], reply["result"])
                self.assertIsNone(receipt["execution_ref"])

            for root, foreign in ((first_id, second_id), (second_id, first_id)):
                missing = client.get(f"{_LIST}/{root}/objects/{uuid4()}", headers=headers)
                crossed = client.get(f"{_LIST}/{root}/objects/{foreign}", headers=headers)
                self.assertEqual(crossed.status_code, 404)
                self.assertEqual(crossed.json(), missing.json())
            self.assertEqual(_save(client, admin, first_body).raise_for_status().json(), first)
            self.assertEqual(_receipt(client, admin, first_request, uuid4()).status_code, 404)
            conflict = _save(client, admin, _body(first_request, "同键异内容"))
            self.assertEqual(conflict.status_code, 409)
            self.assertEqual(conflict.json()["error"]["code"], "request_conflict")
            self.assertEqual(
                _receipt(client, admin, first_request, admin.account.account_id).json()["result"],
                first["result"],
            )
            self.assertEqual(self.persisted_counts(), (2,) * 6)

    def assert_trace(
        self,
        root: UUID,
        event_id: UUID,
        receipt_ref: UUID,
        request_id: UUID,
        body: dict[str, JsonValue],
        creator: SessionView,
    ) -> None:
        """用数据库中的事件、身份、目录、投影及收据核对接口返回。"""
        with self.engine.connect() as connection:
            row = (
                connection.execute(
                    text(
                        "SELECT i.object_id,i.kind,i.domain_id,i.head_version,i.catalog_revision,"
                        " v.content,v.is_deleted,v.created_at,"
                        " e.actor_ref,v.source_event_id,"
                        " e.event_type,e.producer,e.scope_kind,e.scope_id,e.correlation_id,"
                        " e.source_request_id,e.scope_event_seq,e.payload,"
                        " p.projector_id,p.generation"
                        " FROM domain.object_identity i JOIN domain.directory v"
                        " ON v.object_id=i.object_id"
                        " JOIN runtime.events e ON v.source_event_id=e.event_id"
                        " JOIN runtime.projection_receipts p ON p.event_id=e.event_id"
                        " WHERE i.object_id=:id"
                    ),
                    {"id": root},
                )
                .mappings()
                .one()
            )
            own_receipt = connection.execute(
                text(
                    "SELECT receipt_id,scope_id,action,request_id FROM domain.command_receipt"
                    " WHERE receipt_id=:ref"
                ),
                {"ref": receipt_ref},
            ).one()
        self.assertEqual(
            tuple(own_receipt),
            (receipt_ref, str(creator.account.account_id), _ACTION, str(request_id)),
        )
        values = (
            row["object_id"],
            row["kind"],
            row["domain_id"],
            row["head_version"],
            row["catalog_revision"],
            row["is_deleted"],
        )
        self.assertEqual(values, (root, "domain", None, None, 1, False))
        self.assertEqual(row["content"], body["definition"])
        self.assertEqual(row["source_event_id"], event_id)
        self.assertEqual(row["event_type"], "DomainDirectorySaved")
        self.assertEqual(
            (row["producer"], row["scope_kind"], row["scope_id"]), ("domain", "domain", root)
        )
        self.assertEqual(
            (row["correlation_id"], row["source_request_id"]), (receipt_ref, str(request_id))
        )
        self.assertEqual(row["scope_event_seq"], 1)
        self.assertEqual(row["projector_id"], "domain.directory")
        self.assertEqual(row["generation"], 1)

        payload = row["payload"]
        self.assertEqual(len(payload["records"]), 1)
        record = payload["records"][0]
        self.assertEqual(record["record_type"], "domain.directory")
        self.assertEqual(record["schema_version"], 1)
        self.assertEqual(record["content"]["storage"], "inline")
        value = record["content"]["value"]
        self.assertNotIn("version", value)
        self.assertEqual(value["domain_id"], str(root))
        self.assertEqual(value["definition"], row["content"])
        self.assertFalse(value["deleted"])
        actor = Ref.model_validate(row["actor_ref"])
        self.assertEqual(actor.id, str(creator.account.account_id))
        self.assertEqual(value["change_note"], body["change_note"])
        self.assertEqual(datetime.fromisoformat(value["created_at"]), row["created_at"])

    def test_unauthorized_cannot_read_roots_or_find_receipt(self) -> None:
        request_id = uuid4()
        body = _body(request_id, "仅管理员读取")
        with self.api() as client:
            self.assertEqual(client.get(_LIST).status_code, 401)
            self.assertEqual(
                client.post(_SAVE, headers={"Origin": _ORIGIN}, json=body).status_code, 401
            )
            admin = _login(client, "operator")
            wrong_csrf = client.post(
                _SAVE,
                headers={"Origin": _ORIGIN, **session_headers(admin), "X-CSRF-Token": "wrong"},
                json=body,
            )
            self.assertEqual(wrong_csrf.status_code, 403)
            self.assertEqual(self.persisted_counts(), (0,) * 6)
            saved = _save(client, admin, body).raise_for_status().json()
            root = saved["result"]["object_ref"]["object_id"]
            admin_id = admin.account.account_id
            detail_path = f"{_LIST}/{root}/objects/{root}"
            self.assertEqual(client.get(_LIST).status_code, 403)
            self.assertEqual(client.get(detail_path).status_code, 403)
            client.cookies.clear()
            self.assertEqual(client.get(detail_path).status_code, 401)
            self.assertEqual(_receipt(client, admin, request_id, admin_id).status_code, 401)

            student = _login(client, "student")
            headers = session_headers(student)
            self.assertEqual(client.get(_LIST, headers=headers).status_code, 403)
            self.assertEqual(client.get(detail_path, headers=headers).status_code, 403)
            denied = _save(client, student, _body(uuid4(), "无权限提交"))
            self.assertEqual(denied.status_code, 403)
            protected = _receipt(client, student, request_id, admin_id)
            missing = _receipt(client, student, uuid4(), admin_id)
            self.assertEqual(protected.status_code, 404)
            self.assertEqual(protected.json(), missing.json())
            self.assertEqual(self.persisted_counts(), (1,) * 6)

    def test_large_domain_record_round_trips_through_event_attachment(self) -> None:
        request_id = uuid4()
        name = "甲" * 12_000
        body = _body(request_id, name)
        with self.api() as client:
            admin = _login(client, "operator")
            first = _save(client, admin, body).raise_for_status().json()
            root = first["result"]["object_ref"]["object_id"]
            path = f"{_LIST}/{root}/objects/{root}"
            detail = client.get(path, headers=session_headers(admin)).raise_for_status().json()
            event_id = UUID(detail["object"]["source_event_id"])
            self.assertEqual(detail["object"]["content"]["name"], name)
            self.assertEqual(_save(client, admin, body).raise_for_status().json(), first)
            receipt = _receipt(client, admin, request_id, admin.account.account_id)
            self.assertEqual(receipt.raise_for_status().json()["result"], first["result"])
            with self.engine.connect() as connection:
                attached = connection.scalar(
                    text(
                        "SELECT payload->'records'->0->'content' FROM runtime.events"
                        " WHERE event_id=:id"
                    ),
                    {"id": event_id},
                )
                self.assertEqual(attached["storage"], "file")
                sha = connection.scalar(
                    text(
                        "SELECT sha256 FROM runtime.file_objects"
                        " WHERE file_id=:id AND category='fact'"
                    ),
                    {"id": UUID(attached["file_id"])},
                )
                self.assertEqual(sha, attached["sha256"])
                self.assertEqual(
                    connection.scalar(text("SELECT count(*) FROM runtime.file_objects")), 1
                )
            self.assertEqual(self.persisted_counts(), (1,) * 6)

    def test_event_projection_and_receipt_roll_back_together(self) -> None:
        request_id = uuid4()
        submitted = _body(request_id, "事务失败后可重试")
        staged_events: list[UUID] = []

        async def fail_after_append(connection: AsyncConnection, event: StoredEvent) -> None:
            event_id = event.draft.event_id
            persisted_in_transaction = await connection.scalar(
                text("SELECT event_id FROM runtime.events WHERE event_id=:id"), {"id": event_id}
            )
            self.assertEqual(persisted_in_transaction, event_id)
            staged_events.append(event_id)
            raise RuntimeError("injected projection failure")

        with self.api() as client:
            admin = _login(client, "operator")
            with patch("deermind.spaces.domain.definitions.apply_domain_event", fail_after_append):
                failure = _save(client, admin, submitted)
            self.assertEqual(failure.status_code, 500)
            self.assertEqual(failure.json()["error"]["code"], "internal_error")
            self.assertNotIn("injected projection failure", failure.text)
            self.assertEqual(len(staged_events), 1)
            self.assertEqual(self.persisted_counts(), (0,) * 6)
            recovered = _receipt(client, admin, request_id, admin.account.account_id)
            self.assertEqual(recovered.raise_for_status().json()["receipt_state"], "not_found")
            saved = _save(client, admin, submitted).raise_for_status().json()
            root = saved["result"]["object_ref"]["object_id"]
            detail = client.get(f"{_LIST}/{root}/objects/{root}", headers=session_headers(admin))
            self.assertNotEqual(
                detail.raise_for_status().json()["object"]["source_event_id"], str(staged_events[0])
            )
            self.assertEqual(self.persisted_counts(), (1,) * 6)


class DomainMigrationTests(DatabaseTestCase):
    def test_upgrade_0011_preserves_existing_history_and_accounts(self) -> None:
        config = migration_config()
        with self.engine.begin() as connection:
            config.attributes["connection"] = connection
            command.upgrade(config, "0011_ai_calls")
        asyncio.run(seed(self))
        facts = text("SELECT event_id,event_type,payload FROM runtime.events ORDER BY event_id")
        accounts = text(
            "SELECT account_id,login_identifier,role FROM product.accounts ORDER BY account_id"
        )
        with self.engine.connect() as connection:
            self.assertIsNone(
                connection.scalar(text("SELECT to_regclass('domain.object_identity')"))
            )
            old_events = connection.execute(facts).all()
            old_accounts = connection.execute(accounts).all()
        self.assertTrue(old_events)
        self.assertEqual(len(old_accounts), 2)

        self.assertEqual(upgrade(self.migrator), "0011_ai_calls")
        with self.engine.connect() as connection:
            self.assertEqual(
                connection.scalar(text("SELECT version_num FROM public.alembic_version")),
                EXPECTED_REVISION,
            )
            self.assertEqual(connection.execute(facts).all(), old_events)
            self.assertEqual(connection.execute(accounts).all(), old_accounts)
            count = connection.scalar(text("SELECT count(*) FROM domain.object_identity"))
            self.assertEqual(count, 0)
