"""教材读题只能按本问已有的独立答案消除确定的冗余，不能代填或纠正答案。"""

from unittest import TestCase
from uuid import uuid4

from deermind.abstractions.question import ResponseItem
from deermind.product.materials.question_reading import QuestionReading, ReadingUnit, assemble
from deermind.spaces.domain.item_bank.public import BankItemContent, TextbookOrigin


def blanks(prompt: str, answer: str, *values: str) -> ReadingUnit:
    items = [ResponseItem(key=f"r{i}", kind="blank") for i in range(1, len(values) + 1)]
    return ReadingUnit(
        prompt=prompt,
        responses=items,
        answer_key={item.key: value for item, value in zip(items, values, strict=True)},
        draw=False,
        needs_picture=False,
        answer=answer,
        basis="各空按题面顺序核对，说明需符合数量关系。",
        solutions=["按题面逐项计算或比较。"],
        from_book=False,
    )


def read(*units: ReadingUnit) -> QuestionReading:
    return QuestionReading(stem="完成以下各题。", units=list(units), issues=[], pictures=[])


class QuestionReadingKeys(TestCase):
    def setUp(self) -> None:
        self.old = BankItemContent(
            title="教材练习",
            statement="完成以下各题。",
            source=TextbookOrigin(
                kind="textbook", tree_id=uuid4(), node_ids=[uuid4()], page_ids=[uuid4()]
            ),
        )

    def test_empty_parentheses_follow_the_order_of_blank_responses(self) -> None:
        unit = blanks(
            "填一填：(　)×5=1/2，(　)×2=5/9，4×(　)=1/4。", "1/10，5/18，1/16", "", "", ""
        )
        unit = unit.model_copy(update={"answer_key": {}})
        card = assemble(self.old, read(unit), [])
        self.assertEqual(card.units[0].prompt, "填一填：{{r1}}×5=1/2，{{r2}}×2=5/9，4×{{r3}}=1/4。")
        self.assertEqual(card.units[0].answer, unit.answer)
        self.assertEqual(card.units[0].answer_key, {})
        for prompt in ("（ ）×5=1/2", "（）+（）+（）+{{r3}}", "（）+（）+（）+□"):
            mixed = unit.model_copy(update={"prompt": prompt})
            self.assertEqual(read(mixed).units[0].prompt, prompt)

    def test_redundant_keys_match_complete_local_answer(self) -> None:
        slots = "、".join("{{r" + str(n) + "}}" for n in range(1, 7))
        comparisons = blanks(
            "比较大小并说明。按①至⑥的顺序填写：" + slots + "。",
            "①<；②=；③>；④<；⑤=；⑥>。",
            *"<=><=>",
        )
        equations = blanks(
            "算一算：\n1/2÷1/4={{r1}}，1/2÷1/8={{r2}}，1/2÷1/16={{r3}}。\n说明理由。",
            "1/2÷1/4=2，1/2÷1/8=4，1/2÷1/16=8。",
            "2",
            "4",
            "8",
        )
        for unit in (comparisons, equations):
            unit.responses.append(ResponseItem(key="r7", kind="free"))
        plain = blanks("按顺序填：" + slots, "依次填：<、>、>、=、<、<。", *"<>>=<<")
        original = [comparisons, equations, plain]
        draft = read(*original)
        self.assertTrue(all(not u.answer_key for u in draft.units))
        reread = QuestionReading.model_validate_json(draft.model_dump_json())
        self.assertEqual(draft, reread)
        result = assemble(self.old, reread, [])
        for before, after in zip(original, result.units, strict=True):
            self.assertTrue(before.answer_key)
            self.assertEqual(after.answer_key, {})
            self.assertEqual(after.responses, before.responses)
            self.assertEqual(after.answer, before.answer)
            self.assertEqual(after.answer_basis, before.basis)
            self.assertEqual(after.solutions[0].content, before.solutions[0])
            after.check_basis()

    def test_single_missing_slot_is_local_and_idempotent(self) -> None:
        unit = blanks("计算：8×1/4", "2", "2")
        unit.answer_key.clear()
        result = assemble(self.old, read(*([unit] * 8)), [])
        self.assertEqual([u.prompt for u in result.units], ["计算：8×1/4 {{r1}}"] * 8)
        self.assertEqual(unit.prompt, "计算：8×1/4")
        for prompt in ("填{{other}}", "填{{r1}}和{{r1}}", "填□", "填{{r1}"):
            with self.subTest(prompt=prompt), self.assertRaises(ValueError):
                assemble(self.old, read(unit.model_copy(update={"prompt": prompt})), [])
        unit.responses.append(ResponseItem(key="r2", kind="free"))
        with self.assertRaises(ValueError):
            assemble(self.old, read(unit), [])

    def test_conflicting_or_incomplete_keys_are_not_discarded(self) -> None:
        first = blanks("填{{r1}}、{{r2}}", "依次填：<、>。", "<", ">")
        other = blanks("填{{r1}}、{{r2}}", "依次填：>、<。", ">", "<")
        for key in (
            {"r1": "<"},
            {"r1": "<", "r3": ">"},
            {"r1": True, "r2": ">"},
            other.answer_key,
        ):
            with self.subTest(key=key), self.assertRaises(ValueError):
                assemble(self.old, read(first.model_copy(update={"answer_key": key}), other), [])
        for bad in (
            blanks("填{{r2}}、{{r1}}", "依次填：<、>。", "<", ">"),
            blanks("1/2÷1/4={{r1}}", "1/2÷1/8=2。", "2"),
            blanks("填{{r1}}、{{r2}}", "依次填：<。", "<", ">"),
        ):
            with self.subTest(bad=bad.prompt), self.assertRaises(ValueError):
                assemble(self.old, read(bad), [])

    def test_objective_keys_keep_original_validation(self) -> None:
        unit = blanks("填{{r1}}、{{r2}}", "依次填：<、>。", "<", ">")
        unit.responses.append(ResponseItem(key="r3", kind="boolean"))
        with self.assertRaises(ValueError):
            assemble(self.old, read(unit), [])
        unit.answer_key.clear()
        pending = assemble(self.old, read(unit), [])
        with self.assertRaisesRegex(ValueError, "缺少作答项"):
            pending.units[0].check_basis()
        unit.answer_key["r3"] = False
        clean = assemble(self.old, read(unit), [])
        self.assertEqual(clean.units[0].answer_key, {"r3": False})
        clean.units[0].check_basis()
