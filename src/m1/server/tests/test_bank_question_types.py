"""四类整题的结构、发布资格、公开投影、命中粒度与客观盲解。"""

import unittest
from itertools import combinations
from unittest.mock import AsyncMock, Mock, patch
from uuid import uuid4

from deermind.abstractions.question import ResponseItem
from deermind.abstractions.retrieval import Hit, Result, Source
from deermind.product.materials.anchors import blind_error, visible
from deermind.product.public.anchors import Card, Solve
from deermind.spaces.domain.bank_queries import select_bank_units
from deermind.spaces.domain.item_bank.public import BankItemContent, BankUnit
from pydantic import ValidationError


def item(*units: dict[str, object], **extra: object) -> BankItemContent:
    return BankItemContent.model_validate(
        {
            "title": "分数",
            "statement": "",
            "structured": True,
            "source": {"kind": "manual"},
            "units": list(units),
            **extra,
        }
    )


def unit(key: str, *methods: str) -> dict[str, object]:
    responses: list[dict[str, object]] = []
    for method in methods:
        options = (
            [{"key": "left", "text": "1/2"}, {"key": "right", "text": "3/4"}]
            if method in {"single", "multiple"}
            else []
        )
        responses.append({"key": method, "kind": method, "options": options})
    return {
        "key": key,
        "prompt": "请作答" + ("{{blank}}" if "blank" in methods else ""),
        "responses": responses,
        "answer_basis": "私有判据",
        "solutions": [{"origin": "teacher", "content": "解法"}],
    }


class BankCardTests(unittest.TestCase):
    def test_response_label_is_optional_and_has_no_effect_on_answer_keys(self) -> None:
        raw: dict[str, object] = {"key": "r1", "kind": "boolean", "options": []}
        self.assertEqual(ResponseItem.model_validate(raw).model_dump(), raw)
        row = ResponseItem.model_validate({**raw, "label": " 判断对错 "})
        self.assertEqual(row.label, "判断对错")
        self.assertTrue(row.accepts(False))
        self.assertFalse(row.accepts("错误"))
        with self.assertRaises(ValidationError):
            ResponseItem.model_validate({**raw, "label": "字" * 81})

    def test_all_31_nonempty_sets_and_readonly_classification(self) -> None:
        methods = ("single", "multiple", "blank", "free", "boolean")
        exceptions: dict[tuple[str, ...], str] = {
            ("boolean",): "judge",
            ("blank",): "fill",
            ("single",): "choice",
            ("multiple",): "choice",
            ("single", "multiple"): "choice",
        }
        for n in range(1, 6):
            for variants in combinations(methods, n):
                with self.subTest(variants=variants):
                    obj = item(*(unit(m, m) for m in variants), question_type="judge")
                    expected = exceptions.get(variants, "solution")
                    self.assertEqual(obj.question_type, expected)
                    self.assertEqual(obj.card().question_type, expected)
        mixed = item(unit("mixed", "boolean", "free"))
        self.assertEqual(mixed.question_type, "solution")
        self.assertEqual(len(mixed.card().questions[0].responses), 2)

    def test_incomplete_is_not_free_and_approval_checks_every_unit(self) -> None:
        missing = item(unit("first", "boolean"), unit("last"))
        self.assertIsNone(missing.question_type)
        with self.assertRaises(ValueError):
            missing.card()
        boolean = {**unit("first", "boolean"), "answer_key": {"boolean": False}}
        complete = item(boolean)
        complete.check_ready()
        public = complete.card().model_dump_json()
        for hidden in ["answer", "私有判据", "解法", "solutions"]:
            self.assertNotIn(hidden, public)
        incomplete = item(boolean, unit("last", "single"))
        self.assertTrue(incomplete.text_presentable())
        with self.assertRaisesRegex(ValueError, "第 2 问"):
            incomplete.check_ready()
        self.assertFalse(
            item(
                boolean, {**boolean, "key": "next", "requires_source_image": True}
            ).text_presentable()
        )

    def test_bad_options_stale_keys_and_slots_are_rejected(self) -> None:
        for kind, wrong in [
            ("single", "gone"),
            ("multiple", []),
            ("multiple", ["left", "left"]),
            ("boolean", 0),
            ("boolean", "false"),
        ]:
            with self.subTest(kind=kind, value=wrong), self.assertRaises(ValidationError):
                item({**unit("1", kind), "answer_key": {kind: wrong}})
        for prompt in ["填空", "{{blank}}{{blank}}", "{{other}}"]:
            with self.subTest(prompt=prompt), self.assertRaises(ValidationError):
                item({**unit("1", "blank"), "prompt": prompt})
        with self.assertRaises(ValidationError):
            ResponseItem(key="one", kind="single")
        with self.assertRaises(ValidationError):
            BankUnit.model_validate(unit("1", "free", "free"))

    def test_answer_capacity_reserves_empty_confirmations(self) -> None:
        oversized = item(
            *(
                {
                    **unit(str(uuid4()), "boolean"),
                    "responses": [{"key": str(uuid4()), "kind": "boolean"}],
                }
                for _ in range(100)
            )
        )
        with self.assertRaisesRegex(ValueError, "24000"):
            oversized.card()

    def test_blind_checks_boolean_and_choices_inside_mixed_question(self) -> None:
        part = unit("1", "multiple", "boolean", "free")
        card = Card.model_validate(
            {
                "title": "分数",
                "stem": "",
                "parts": [
                    {
                        "prompt": "先判断，再选择并说明。",
                        "responses": part["responses"],
                        "answer_key": {"multiple": ["left", "right"], "boolean": False},
                        "basis": "依据",
                        "solution": "解法",
                        "answer": "正确答案",
                    }
                ],
            }
        )
        self.assertNotIn("answer_key", str(visible(card)))
        valid = {"multiple": ["right", "left"], "boolean": False, "free": "说明"}
        self.assertEqual(
            blind_error(
                card,
                Solve.model_validate({"answers": ["说明"], "responses": {"1": valid}, "issue": ""}),
            ),
            "",
        )
        invalid: list[dict[str, object]] = [
            {"boolean": True},
            {"multiple": ["left", "left"]},
            {"multiple": []},
            {"free": ""},
            {"extra": "left"},
        ]
        for change in invalid:
            blind = Solve.model_validate(
                {"answers": ["说明"], "responses": {"1": {**valid, **change}}, "issue": ""}
            )
            self.assertIn("第 1 问", blind_error(card, blind))


class WholeRetrievalTests(unittest.IsolatedAsyncioTestCase):
    async def test_both_channels_hit_different_units_of_one_version(self) -> None:
        db = AsyncMock()
        identity, other, course = uuid4(), uuid4(), uuid4()
        obj = item(
            *({**unit(str(i), "boolean"), "answer_key": {"boolean": False}} for i in range(5))
        )
        db.execute.return_value = [
            Mock(
                item_id=key,
                item_version=1,
                revision=1,
                generated_from=None,
                content=obj.model_dump(mode="json"),
            )
            for key in [identity, other]
        ]
        hits = [
            Hit(Source("item", str(key), "1", 1), ("unit:3", "unit:4"), 1.0)
            for key in [identity, other]
        ]
        with patch(
            "deermind.spaces.domain.bank_queries.search", return_value=Result("complete", hits)
        ):
            formal, _ = await select_bank_units(
                db, course, can_assess=True, query="分数", excluded_ids=set(), encoder=None
            )
            self.assertEqual(formal, [])
            candidates, _ = await select_bank_units(
                db,
                course,
                can_assess=False,
                query="分数",
                excluded_ids=set(),
                encoder=None,
                limit=2,
                question_type="judge",
            )
            self.assertEqual([v.item_id for v in candidates], [identity, other])
            self.assertEqual(candidates[0].matched_keys, ["3", "4"])
            self.assertEqual(candidates[0].card, obj.card())
            self.assertEqual(len(candidates[0].answer_key), 5)
            excluded, _ = await select_bank_units(
                db,
                course,
                can_assess=False,
                query="分数",
                excluded_ids=set(),
                encoder=None,
                question_type="choice",
            )
            self.assertEqual(excluded, [])
