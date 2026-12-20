"""第 1a 批课程检索的失败边界。"""

import unittest

from deermind.abstractions.retrieval import Fragment, Source
from deermind.foundation.retrieval.ranking import expressions, rank
from deermind.product.public.material_editions import DraftAssessment
from pydantic import ValidationError


class CourseRetrievalTest(unittest.TestCase):
    def test_constraints_are_not_activation(self) -> None:
        a = DraftAssessment(understanding=None, transfer_constraint=None)
        self.assertIsNone(a.transfer_constraint)
        for value in (" ", {"enabled": False}):
            with self.assertRaises(ValidationError):
                DraftAssessment.model_validate(
                    {"understanding": None, "transfer_constraint": value}
                )
        with self.assertRaises(ValidationError):
            DraftAssessment.model_validate({"understanding": None, "transfer": {"enabled": True}})

    def test_whole_expression(self) -> None:
        self.assertEqual(expressions("计算 14/7 ÷ 2，和 4/7 ÷ 3"), ["14/7÷2", "4/7÷3"])
        a = Source("item", "a", "1", 1)
        b = Source("item", "b", "1", 1)
        self.assertEqual(
            rank("4/7÷2", [(a, Fragment("q", "question", "14/7 ÷ 2"), None)], 8)[0], []
        )
        rows: list[tuple[Source, Fragment, float | None]] = [
            (a, Fragment("q1", "question", "4/7÷2"), None),
            (a, Fragment("q2", "question", "4/7÷2"), None),
            (b, Fragment("q1", "question", "4/7÷2"), None),
        ]
        self.assertEqual([hit.source.key for hit in rank("4/7÷2", rows, 8)[0]], ["a", "b"])

    def test_shared_chapter_title_cannot_flood_a_window(self) -> None:
        rows: list[tuple[Source, Fragment, float | None]] = [
            (Source("material", str(i), "1", 1), Fragment("node", "material", "分数除法"), None)
            for i in range(9)
        ]
        hits, more = rank("分数", rows[::-1], 2)
        self.assertTrue(more)
        self.assertEqual([h.source.key for h in hits], ["0", "1"])
        self.assertEqual([h.text_rank for h in hits], [1, 1])

    def test_two_channels_dont_double_count_fragments(self) -> None:
        a = Source("item", "a", "1", 1)
        b = Source("item", "b", "1", 1)
        f = Fragment("q", "question", "身高")
        rows: list[tuple[Source, Fragment, float | None]] = [
            (a, f, None),
            (b, f, 0.2),
            (b, Fragment("q2", "question", "妈妈"), 0.1),
        ]
        hits, more = rank("身高", rows, 8)
        self.assertFalse(more)
        hit = hits[0]
        self.assertEqual(hit.source, b)
        self.assertAlmostEqual(hit.score, 2 / 61)
        self.assertEqual(set(hit.parts), {"q", "q2"})
