"""知识范围冲突不能借排除或合并跳过复核。旧版判断保留当时的判据。"""

import unittest
from uuid import uuid4

from deermind.product.materials.knowledge_admission import (
    CRITERIA,
    CandidateResponse,
    CheckResponse,
    decide,
)
from deermind.product.public.material_editions import (
    KnowledgeAdmission,
    ModelKnowledge,
    TaskAdmission,
)


class AdmissionRubricTests(unittest.TestCase):
    def test_teaching_evidence_conflicts_with_prerequisite_only(self) -> None:
        kc = ModelKnowledge(
            key="groups",
            name="每份不足一个单位时的份数",
            meaning="总量除以每份量表示所含份数。",
            applicability="每份量大于零且小于一个单位。",
        )
        sources = {"n1": uuid4(), "n2": uuid4()}
        for direct in ("S1", "S2"):
            for merge in (False, True):
                with self.subTest(direct=direct, merge=merge):
                    checks = [
                        CheckResponse(
                            code=c.code,
                            verdict="fail" if c.code in {"S1", "S2", "S3", "S4"} else "pass",
                            reason="只用到了已知的关系。",
                            sources=["n1"],
                        )
                        for c in CRITERIA
                    ]
                    for index, c in enumerate(checks):
                        if c.code == direct:
                            checks[index] = CheckResponse(
                                code=direct,
                                verdict="pass",
                                reason="教材示范了每份不足一张时如何数份数。",
                                sources=["n2"],
                            )
                        if merge and c.code == "R2":
                            checks[index] = CheckResponse(
                                code="R2",
                                verdict="fail",
                                reason="与原有求份数的命题相同。",
                                sources=["n1"],
                            )
                    row = CandidateResponse(
                        key=kc.key,
                        outcome="merge" if merge else "exclude",
                        reason="求份数是前提知识。",
                        merge_key="earlier" if merge else None,
                        checks=checks,
                    )
                    decision = decide(kc, row, row, sources, True)
                    self.assertEqual(decision.outcome, "pending")
                    self.assertIsNone(decision.merge_key)
                    self.assertIn("S3", decision.reason)
                    self.assertIn(direct, decision.reason)

    def test_historical_criteria_survive_readback(self) -> None:
        for record in (KnowledgeAdmission, TaskAdmission):
            snapshot = {
                "version": 1,
                "criteria": [
                    {
                        "code": "D1",
                        "group": "定义" if record is KnowledgeAdmission else "能力定义",
                        "title": "首版标准",
                        "question": "首版问题",
                    }
                ],
                "decisions": [],
            }
            with self.subTest(record=record):
                self.assertEqual(record.model_validate(snapshot).model_dump(), snapshot)
