"""冻结候选逐步回放，覆盖真实提炼顺序与失败分支，无外发。"""

import json
import unittest
from datetime import UTC, datetime
from unittest.mock import patch
from uuid import uuid4

from deermind.bootstrap.book_operation import EXTRACTION_PURPOSES
from deermind.bootstrap.material_operation import material_config
from deermind.bootstrap.prompts import configure_prompts
from deermind.foundation.system.public.errors import RequestError
from deermind.product.materials.extraction import Draft, advance
from deermind.product.materials.section_extraction import Extraction, Request
from deermind.product.materials.teaching_model import build_teaching
from deermind.product.public.material_editions import ContentNode, Edition
from pydantic import JsonValue


def encode(_: str) -> list[float]:
    return [1.0]


class PipelineTests(unittest.TestCase):
    def setUp(self) -> None:
        chapter = ContentNode(
            node_id=uuid4(),
            parent_id=None,
            node_kind="section",
            sibling_order=1,
            content={"text": "除法"},
            covered_page_ids=[],
        )
        node = chapter.model_copy(
            update=dict(
                node_id=uuid4(),
                parent_id=chapter.node_id,
                node_kind="example",
                content={"text": "分数除以2，等于乘1/2。"},
            )
        )
        self.source = Edition(
            edition_id=uuid4(),
            textbook_id=uuid4(),
            kind="tree",
            number=1,
            tree_id=None,
            status="published",
            revision=1,
            created_at=datetime.now(UTC),
            pages=[],
            nodes=[chapter, node],
            entries=[],
        )
        self.identity = uuid4()
        self.answers: list[dict[str, JsonValue]] = [
            {
                "intents": [
                    {
                        "basis": ["直接讲授"],
                        "reason": "n2 建立联系",
                        "description": "用倒数计算",
                        "source_nodes": ["n2"],
                    }
                ]
            },
            {
                "reservations": [],
                "items": [
                    {
                        "name": "分数除法",
                        "id": "K1",
                        "intent_ids": ["I1"],
                        "source_nodes": ["n2"],
                        "meaning": "乘除数的倒数",
                        "conditions": "除数非零",
                        "basis": "n2",
                    }
                ],
            },
            {
                "reservations": [],
                "items": [
                    {
                        "name": "计算",
                        "id": "T1",
                        "intent_ids": ["I1"],
                        "source_nodes": ["n2"],
                        "basis": "n2",
                        "description": "计算分数除法",
                        "partial": "错误结果",
                        "alternatives": "无",
                        "understanding_goal": "说明依据",
                        "understanding_requirements": ["说明倒数作用"],
                        "transfer_constraint": "无",
                        "capability_requirements": [
                            {
                                "id": "R1",
                                "result": "正确计算",
                                "source_nodes": ["n2"],
                                "necessity": "必要",
                            }
                        ],
                    }
                ],
            },
            {
                "items": [
                    {
                        "kc_id": "n1.kc.K1",
                        "correction": "",
                        "capability_requirements": [
                            {"result": "说明倒数作用", "source_nodes": ["n2"]}
                        ],
                    }
                ]
            },
            {
                "actions": [
                    {
                        "id": "A1",
                        "action": "乘倒数",
                        "basis": "任务指定",
                        "requirement_ids": ["R1"],
                        "source_nodes": ["n2"],
                    }
                ],
                "decisions": [
                    {
                        "kc_id": "n1.kc.K1",
                        "decision": "关联",
                        "action_ids": ["A1"],
                        "reason": "教材演示",
                    }
                ],
            },
            self.edge("n1.task.T1", True),
            self.edge("understand.n1.kc.K1", False),
            {
                "checks": [
                    {
                        "candidate_id": "understand.n1.kc.K1",
                        "covered": ["understanding.1"],
                        "uncovered": [],
                        "reason": "完全覆盖",
                        "proofs": [
                            {
                                "requirement_id": "understanding.1",
                                "candidate_requirement_id": "R1",
                                "basis": "倒数作用",
                                "contradicted": False,
                            }
                        ],
                    }
                ]
            },
        ]

    @staticmethod
    def edge(key: str, taught: bool) -> dict[str, JsonValue]:
        return {
            "steps": [
                {
                    "id": "S1",
                    "action": "计算",
                    "node_ids": ["n2"],
                    "taught": taught,
                    "used": True,
                    "why": "用于 R1",
                }
            ],
            "checks": [
                {"candidate_id": key, "step_ids": ["S1"], "match": "一致", "why": "使用已有方法"}
            ],
        }

    def test_registered_flash_prompts(self) -> None:
        prompts = configure_prompts()
        with patch.dict(
            "os.environ",
            M1_MATERIAL_MODEL_ENABLED="true",
            M1_MODEL_PROVIDER="deepseek",
            M1_DEEPSEEK_MODEL="deepseek-flash",
        ):
            config = material_config()
        assert config
        self.assertEqual(len(EXTRACTION_PURPOSES), 9)
        for purpose in EXTRACTION_PURPOSES:
            binding = config.purpose_bindings[purpose.name]
            self.assertEqual(binding.profile.model, "deepseek-flash")
            self.assertTrue(prompts.read(binding.prompt_ref, ["instructions"]).strip())
            self.assertEqual(binding.schema_ref, purpose.schema_ref)
            self.assertIn(binding.max_output_tokens, (2048, 4096, 65536))

    def test_citations_use_only_frozen_nodes_in_scope(self) -> None:
        state = Extraction(self.identity, self.source, [])
        allowed = [self.source.nodes[1].node_id]
        self.assertEqual(state.cite(["2", "n2"], allowed), allowed)
        self.assertEqual(state.cite(["2"], allowed), allowed)
        for invalid in (["1"], ["n2", "3"], ["R2"], ["n2", "n2"], [], ["02"]):
            with self.subTest(invalid=invalid), self.assertRaises(ValueError):
                state.cite(invalid, allowed)

    def test_replay_and_freeze(self) -> None:
        purposes = [
            "section_intent",
            "section_kc",
            "section_application",
            "kc_understanding",
            "teaching_use",
            "prerequisite",
            "prerequisite",
            "understanding_overlap",
        ]
        for i, name in enumerate(purposes):
            step = advance(self.identity, self.source, self.answers[:i], encode)
            assert isinstance(step, Request)
            self.assertEqual(step.purpose, "book_" + name)
            if i == 2:
                alternate = advance(
                    self.identity,
                    self.source,
                    [self.answers[0], {"reservations": [], "items": []}],
                    encode,
                )
                self.assertEqual(step, alternate)
                self.assertEqual(
                    set(json.loads(step.prompt)), {"unit", "section", "nodes", "intents"}
                )
        draft = advance(self.identity, self.source, self.answers, encode)
        assert isinstance(draft, Draft)
        self.assertEqual(draft, advance(self.identity, self.source, self.answers, encode))
        first, second = draft.model.tasks
        self.assertFalse(first.prerequisites)
        self.assertEqual(second.prerequisites[0].task_key, first.key)
        self.assertEqual(second.related_knowledge[0].knowledge_key, first.knowledge_key)
        assert second.assessment_requirements
        self.assertIsNone(second.assessment_requirements.understanding)
        build_teaching(self.identity, draft.model, self.source.nodes)
        with self.assertRaises(ValueError):
            advance(self.identity, self.source, [*self.answers, {}], encode)

    def test_cycle_and_pending_binding(self) -> None:
        self.answers[5] = self.edge("n1.task.T1", False)
        draft = advance(self.identity, self.source, self.answers, encode)
        assert isinstance(draft, Draft)
        self.assertEqual(len(draft.reviews), 2)
        self.assertFalse(any(t.prerequisites for t in draft.model.tasks))
        self.answers[3] = {
            "items": [{"kc_id": "n1.kc.K1", "correction": "需核对", "capability_requirements": []}]
        }
        unpaired = advance(self.identity, self.source, self.answers[:5], encode)
        assert isinstance(unpaired, Draft)
        self.assertEqual(unpaired.reviews[0].candidate_key, "n1.kc.K1")
        with self.assertRaises(RequestError):
            build_teaching(self.identity, unpaired.model, self.source.nodes)

    def test_mismatched_relation_ids_block_only_the_affected_group(self) -> None:
        self.answers[4] = {
            "actions": [],
            "decisions": [
                {"kc_id": "n1.kc.KC1", "decision": "不关联", "action_ids": [], "reason": "无关"}
            ],
        }
        self.answers[6] = self.edge("unknown", False)
        draft = advance(self.identity, self.source, self.answers, encode)
        assert isinstance(draft, Draft)
        self.assertEqual([f.category for f in draft.reviews], ["knowledge_use", "prerequisite"])
        for finding in draft.reviews:
            self.assertEqual(finding.kind, "model")
            self.assertEqual(finding.task_keys, ["n1.task.T1"])
            self.assertIsNone(finding.resolution)
            self.assertTrue(finding.node_ids)
        self.assertFalse(draft.model.tasks[1].related_knowledge)
        self.assertFalse(draft.model.tasks[1].prerequisites)
        self.assertNotIn("unknown", draft.model.model_dump_json())

    def test_relation_uses_text_not_container(self) -> None:
        node = self.source.nodes[1]
        self.source.nodes.append(
            node.model_copy(
                update=dict(
                    node_id=uuid4(), node_kind="group", sibling_order=2, content={"text": "填一填"}
                )
            )
        )
        answers = json.loads(json.dumps(self.answers))
        answers[0]["intents"][0]["source_nodes"].append("n3")
        answers[2]["items"][0]["source_nodes"].append("n3")
        answers[4]["actions"][0]["source_nodes"].append("n3")
        answers[6]["steps"][0]["node_ids"].append("n3")
        draft = advance(self.identity, self.source, answers, encode)
        assert isinstance(draft, Draft)
        task = draft.model.tasks[1]
        for edge in [task.related_knowledge[0], task.prerequisites[0]]:
            self.assertEqual(edge.source_nodes, [node.node_id])
        build_teaching(self.identity, draft.model, self.source.nodes)
        answers[4]["actions"][0]["source_nodes"] = ["n3"]
        answers[6]["steps"][0]["node_ids"] = ["n3"]
        draft = advance(self.identity, self.source, answers, encode)
        assert isinstance(draft, Draft)
        self.assertEqual([f.category for f in draft.reviews], ["knowledge_use", "prerequisite"])

    def test_missing_or_invalid_citations(self) -> None:
        self.answers[4] = {"actions": [], "decisions": []}
        with self.assertRaisesRegex(ValueError, "候选编号"):
            advance(self.identity, self.source, self.answers, encode)
        self.answers[0] = {
            "intents": [
                {
                    "basis": ["直接讲授"],
                    "reason": "教材",
                    "description": "测试",
                    "source_nodes": ["n9"],
                }
            ]
        }
        with self.assertRaisesRegex(ValueError, "原文出处"):
            advance(self.identity, self.source, self.answers, encode)

    def test_merge_needs_complete_provenance_and_both_checks(self) -> None:
        from deermind.product.materials.extraction_merge import compare

        draft = advance(self.identity, self.source, self.answers, encode)
        assert isinstance(draft, Draft)
        a = draft.model.tasks[1]
        b = a.model_copy(update={"key": "other"})
        decision: dict[str, JsonValue] = dict(
            a_nodes=["n2"],
            b_nodes=["2"],
            a_target="画图",
            b_target="画图",
            conflict="无",
            issue="无",
            witness="画图并说明",
            relation="甲更窄",
            special_reason="仅换数字",
            accepts_original=True,
            preserves_required=True,
            requirements=[dict(a_ids=["R1"], b_ids=["R1"], result="表示每份")],
        )
        for first, second in [
            ("是", "是"),
            ("是", "否"),
            ("否", "是"),
            ("否", "否"),
            ("否", "不确定"),
        ]:
            record: dict[str, JsonValue] = dict(decision, dedicated=first, extension=second)
            state = Extraction(self.identity, self.source, [record])
            result = compare(state, a, b)
            if (first, second) in [("是", "是"), ("否", "不确定")]:
                self.assertIsNone(result)
            else:
                assert result
                self.assertEqual(result[0], b.key)
                self.assertEqual(
                    result[1][0].source_nodes, a.capability_requirements[0].source_nodes
                )
        invalid: list[tuple[str, JsonValue]] = [
            ("requirements", []),
            ("preserves_required", False),
            ("accepts_original", False),
            ("a_nodes", ["n20"]),
        ]
        for key, value in invalid:
            record = dict(decision, dedicated="不适用", extension="不适用", relation="相同")
            record[str(key)] = value
            state = Extraction(self.identity, self.source, [record])
            self.assertIsNone(compare(state, a, b))
            self.assertTrue(state.reviews)

    def test_partial_or_unknown_overlap_keeps_understanding(self) -> None:
        variants: tuple[JsonValue, ...] = (
            [
                dict(
                    candidate_id="understand.n1.kc.K1",
                    covered=["understanding.1"],
                    uncovered=[],
                    reason="声称完全覆盖",
                    proofs=[],
                )
            ],
            [],
            [
                {
                    "candidate_id": "understand.n1.kc.K1",
                    "covered": [],
                    "uncovered": ["understanding.1"],
                    "proofs": [],
                    "reason": "范围不同",
                }
            ],
            [
                {
                    "candidate_id": "unrelated",
                    "covered": ["understanding.1"],
                    "uncovered": [],
                    "proofs": [],
                    "reason": "无关",
                }
            ],
        )
        for checks in variants:
            draft = advance(
                self.identity, self.source, [*self.answers[:-1], {"checks": checks}], encode
            )
            assert isinstance(draft, Draft)
            assessment = draft.model.tasks[1].assessment_requirements
            assert assessment
            self.assertIsNotNone(assessment.understanding)

    def test_lab_replay_stops_at_first_input_difference(self) -> None:
        from quality.prompt_lab.extraction import Snapshot, Step, replay

        prompts = configure_prompts()
        refs = {p.name: p.prompt_ref for p in EXTRACTION_PURPOSES}
        snapshot = Snapshot(identity=self.identity, source=self.source, steps=[])
        for i, answer in enumerate(self.answers):
            step = advance(self.identity, self.source, self.answers[:i], encode)
            assert isinstance(step, Request)
            snapshot.steps.append(
                Step(
                    purpose=step.purpose,
                    prompt=step.prompt,
                    instructions=prompts.read(refs[step.purpose], ["instructions"]),
                    response=answer,
                )
            )
        self.assertEqual(
            replay(snapshot, encode), advance(self.identity, self.source, self.answers, encode)
        )
        from pathlib import Path
        from tempfile import TemporaryDirectory

        from quality.prompt_lab.workbench import compare, report, trace

        before = trace(snapshot, encode)
        self.assertFalse(before["problem"])
        self.assertEqual(compare(before, before), dict(differences=[], changes={}))
        with self.assertRaises(ValueError):
            compare(before, {**before, "identity": "other"})
        with TemporaryDirectory() as folder:
            target = Path(folder) / "test.html"
            source = Path(folder) / "snapshot.json"
            dirty = snapshot.model_copy(deep=True)
            dirty.steps[2] = dirty.steps[2].model_copy(
                update={"instructions": "</script><script>alert(1)</script>"}
            )
            source.write_text(dirty.model_dump_json(), encoding="utf8")
            self.assertEqual(report(source, None, target, encode), 1)
            self.assertNotIn("</script><script>alert", target.read_text(encoding="utf8"))
            with self.assertRaises(ValueError):
                report(source, None, target, encode)
        snapshot.steps[2] = snapshot.steps[2].model_copy(update={"prompt": "{}"})
        with self.assertRaisesRegex(ValueError, "第 3 步 book_section_application 业务输入变化"):
            replay(snapshot, encode)
        after = trace(snapshot, encode)
        self.assertEqual(compare(before, after)["differences"], [dict(step=3, field="业务输入")])
        self.assertFalse(after["objects"])
        del snapshot.steps[2:]
        with self.assertRaisesRegex(ValueError, "第 3 步 book_section_application 缺少响应"):
            replay(snapshot, encode)

    def test_intent_review_reopens_when_its_task_changes(self) -> None:
        from deermind.product.materials.teaching_reviews import recheck
        from deermind.product.public.material_editions import TeachingReview

        draft = advance(self.identity, self.source, self.answers, encode)
        assert isinstance(draft, Draft)
        before = draft.model
        task = before.tasks[-1]
        review = TeachingReview(
            key="observed",
            title="教学意图",
            detail="待核对",
            kind="model",
            category="coverage",
            task_keys=[],
            node_ids=task.source_nodes,
            intent_refs=task.intent_refs,
            resolution="kept",
            reason="教材已有要求",
        )
        self.assertEqual(recheck([review], before, before)[0].resolution, "kept")
        changed = task.model_copy(update={"description": "能力范围已改变"})
        after = before.model_copy(update={"tasks": [*before.tasks[:-1], changed]})
        self.assertIsNone(recheck([review], after, before)[0].resolution)

    def test_anchors_require_resolved_model_before_writing_a_batch(self) -> None:
        import asyncio
        from unittest.mock import AsyncMock

        from deermind.product.materials import anchor_jobs
        from deermind.product.public.material_editions import TeachingReview

        draft = advance(self.identity, self.source, self.answers, encode)
        assert isinstance(draft, Draft)
        finding = TeachingReview(
            key="source",
            title="依据待核对",
            detail="核对内容",
            kind="model",
            category="coverage",
            task_keys=[],
            node_ids=[],
        )
        edition = self.source.model_copy(
            update={
                "edition_id": self.identity,
                "tree_id": self.source.edition_id,
                "kind": "extraction",
                "status": "draft",
                "teaching": draft.model,
                "reviews": [finding],
            }
        )
        db = AsyncMock()

        async def read(check: bool) -> None:
            with patch.object(anchor_jobs, "read_edition", side_effect=[edition, self.source]):
                await anchor_jobs.inputs(
                    db, self.source.textbook_id, self.identity, require_ready=check
                )

        asyncio.run(read(False))
        with self.assertRaisesRegex(RequestError, "核对"):
            asyncio.run(read(True))
        db.execute.assert_not_awaited()
        edition.reviews[0] = finding.model_copy(update={"kind": "note"})
        asyncio.run(read(True))
