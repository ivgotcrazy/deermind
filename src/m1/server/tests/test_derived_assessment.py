"""领域发布与专项判定的边界。"""

import unittest
from itertools import product
from uuid import uuid4, uuid5

from deermind.abstractions.question import ResponseItem
from deermind.spaces.domain.course_supply import question_snapshot
from deermind.spaces.domain.public import (
    CardPicture,
    CardQuestion,
    CompletionRequirement,
    QuestionCard,
    TaskAssessmentRequirements,
    TaskDefinition,
    TaskRef,
)
from deermind.spaces.domain.question_matching.public import VisibleQuestion
from deermind.spaces.domain.rich_content import paragraph
from deermind.spaces.domain.supply_generation import question_lines
from deermind.spaces.evaluation.assessment_models import definitions, derive_model
from deermind.spaces.evaluation.interpretation import overall_judgement
from deermind.spaces.interaction.detection_preparation import visible_question_key


class DerivedTests(unittest.TestCase):
    def test_shown_picture_and_question_identity(self) -> None:
        ref = TaskRef(kind="task", object_id=uuid4(), version=1)
        first = CardPicture(jpeg="/9j/" + "a" * 20, usage="required")
        second = CardPicture(jpeg="/9j/" + "b" * 20, usage="required")
        example = question_snapshot(ref, "看图", "求整体", "27")

        def shown(key: str, pictures: list[CardPicture]) -> QuestionCard:
            return QuestionCard(
                question_type="solution",
                stem="看图",
                questions=[
                    CardQuestion(
                        responses=[ResponseItem(key="r1", kind="free")],
                        key=key,
                        prompt="求整体",
                        pictures=pictures,
                    )
                ],
            )

        card = shown("a", [first, second])
        other = shown("a", [second, first])

        def identity(value: QuestionCard) -> VisibleQuestion:
            return visible_question_key(example.model_copy(update={"card": value}))

        self.assertEqual(identity(card), identity(shown("b", [first, second])))
        self.assertNotEqual(identity(card), identity(other))
        self.assertEqual(set(question_lines("求整体", card, display=True)), {"L1", "P1.1", "P1.2"})
        self.assertFalse(
            question_lines("求整体", card).keys() & question_lines("求整体", other).keys()
        )
        self.assertFalse(question_lines("求整体", card).keys() & question_lines("求整体").keys())

    def test_mixed_verdict(self) -> None:
        for a, b in product(("met", "not_met", "unknown"), repeat=2):
            expected = "not_met" if "not_met" in (a, b) else "met" if a == b == "met" else "unknown"
            self.assertEqual(overall_judgement([a, b]), expected)

    def test_transfer_switch(self) -> None:
        for enabled in (True, False):
            profile = TaskAssessmentRequirements.model_validate(
                {"understanding": None, "transfer": {"enabled": enabled, "constraint": None}}
            )
            self.assertEqual("transfer" in profile.assessed_aspects(), enabled)
        with self.assertRaises(ValueError):
            TaskAssessmentRequirements.model_validate(
                {"understanding": None, "transfer": {"enabled": False, "constraint": "换图"}}
            )

    def test_six_configurations_and_shared_criteria(self) -> None:
        ref = TaskRef(kind="task", object_id=uuid4(), version=1)
        for understanding, transfer in product((True, False), (None, "", "改为给出剩余量占比")):
            profile = TaskAssessmentRequirements.model_validate(
                {
                    "understanding": {
                        "goal": "解释对应关系",
                        "requirements": [
                            {"id": "understanding.1", "text": "说出整体"},
                            {"id": "understanding.2", "text": "说明对应分率"},
                        ],
                    }
                    if understanding
                    else None,
                    "transfer": {"enabled": transfer is not None, "constraint": transfer or None},
                }
            )
            task = TaskDefinition(
                name="由部分求整体",
                responsibility=paragraph("求整体量", "definition"),
                assessment_basis="task_requirements",
                assessment_requirements=profile,
                capability_requirements=[
                    CompletionRequirement(id="R1", text="列式"),
                    CompletionRequirement(id="R2", text="求值"),
                ],
            )
            model = derive_model(uuid4(), dict([(ref, task)]))
            [(claim, body)] = definitions(
                model, uuid4(), dict([(ref, profile)]), dict([(ref, task)])
            )
            by_code = {rule.aspect_code: rule.criterion_ids for rule in body.aspect_rules}
            self.assertEqual(set(by_code), profile.assessed_aspects())
            self.assertEqual(
                by_code["independent"], [uuid5(claim.claim_id, k) for k in ("R1", "R2")]
            )
            if transfer is not None:
                self.assertEqual(by_code["transfer"], by_code["independent"])
            if understanding:
                self.assertEqual(len(by_code["understanding"]), 2)
                self.assertTrue(set(by_code["understanding"]).isdisjoint(by_code["independent"]))
