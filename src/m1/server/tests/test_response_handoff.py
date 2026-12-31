"""整题的图片、编码及练习取消边界。不依赖真实图片、模型调用和共享数据。"""

from hashlib import sha256
from types import SimpleNamespace
from unittest import IsolatedAsyncioTestCase, TestCase
from unittest.mock import AsyncMock, MagicMock, patch
from uuid import uuid4

from deermind.abstractions.encoding import canonical_json
from deermind.abstractions.events import Ref
from deermind.product.materials.question_reading import QuestionReading, assemble
from deermind.spaces.domain.item_bank.public import BankItemContent, TextbookOrigin
from deermind.spaces.domain.public import QuestionCard
from deermind.spaces.interaction import student_turns
from deermind.spaces.interaction.practice_requests import explicit_requests, next_request
from deermind.spaces.interaction.public import AnswerInput

USE = Ref(owner="interaction", type="task_use", id="abc")
SLOTS = [{"key": k, "kind": "blank"} for k in "ab"]


def signed(first: str | None, second: str | None, **photos: object) -> AnswerInput:
    """按服务端原始协议计算摘要，和客户端固定向量交叉核对。"""
    row = {
        "unit_key": "q",
        "responses": [{"key": "a", "value": first}, {"key": "b", "value": second}],
        **photos,
    }
    draft = AnswerInput.model_validate({"parts": [row]})
    blanks = [{"unit_key": "q", "response_key": k} for k in draft.parts[0].missing]
    payload: dict[str, object] = {
        "parts": draft.model_dump(mode="json")["parts"],
        "confirmed_blanks": blanks,
    }
    if blanks:
        data = {**payload, "task_use_ref": USE.model_dump(mode="json", exclude_none=True)}
        payload["confirmed_digest"] = sha256(canonical_json(data).encode()).hexdigest()
    return AnswerInput.model_validate(payload)


class ResponseHandoff(TestCase):
    def setUp(self) -> None:
        self.card = QuestionCard.model_validate(
            {
                "stem": "按顺序填空",
                "question_type": "fill",
                "questions": [{"key": "q", "prompt": "{{a}}、{{b}}", "responses": SLOTS}],
            }
        )

    def test_photo_range_change_invalidates_confirmation(self) -> None:
        image = str(uuid4())
        one = signed(None, None, image_ids=[image], image_targets={image: ["a"]})
        one.check_card(USE, self.card)
        self.assertEqual(one.parts[0].missing, ["b"])
        whole = signed(None, None, image_ids=[image])
        whole.check_card(USE, self.card)
        self.assertEqual(whole.parts[0].missing, [])
        with self.assertRaisesRegex(ValueError, "留空"):
            one.model_copy(update={"parts": whole.parts}).check_card(USE, self.card)
        with self.assertRaisesRegex(ValueError, "范围无效"):
            signed(None, None, image_ids=[image], image_targets={image: ["outside"]}).check_card(
                USE, self.card
            )

    def test_default_fields_and_utf8_boundary(self) -> None:
        sample = signed("0", None)
        self.assertEqual(sample, signed("0", None, image_ids=[], image_targets={}))
        self.assertEqual(
            sample.confirmed_digest,
            "c2214a14bf77e3d50eb65a0238e1c287a43fac765cb0461810ec009cbb934eed",
        )
        self.assertEqual(len(sample.model_dump_json().encode()), 268)
        for second in ("1", None):
            # JSON 转义占六字节，避免先碰到字符上限。
            overhead = len(signed("0", second).model_dump_json().encode()) - 1
            count, rest = divmod(24000 - overhead, 6)
            text = "\x01" * count + "0" * rest
            answer = signed(text, second)
            answer.check_card(USE, self.card)
            self.assertEqual(len(answer.model_dump_json().encode()), 24000)
            with self.assertRaisesRegex(ValueError, "24000"):
                signed(text + "1", second)

    def test_diagram_issue_blocks_even_with_valid_slots(self) -> None:
        origin = TextbookOrigin(
            kind="textbook", tree_id=uuid4(), node_ids=[uuid4()], page_ids=[uuid4()]
        )
        old = BankItemContent(title="按图填商", statement="按图填商", source=origin)
        for prompt, issues in (
            ("① {{a}}、② {{b}}", []),
            ("从左到右填空：{{a}}、{{b}}", []),
            ("填空：{{a}}、{{b}}", ["图中两处空格先后不明确"]),
        ):
            checked = QuestionReading.model_validate(
                {
                    "stem": "按图填商",
                    "issues": issues,
                    "units": [
                        {
                            "prompt": prompt,
                            "responses": SLOTS,
                            "answer_key": {},
                            "draw": False,
                            "needs_picture": True,
                            "answer": "2/5、1/6",
                            "basis": "两个商都正确",
                            "solutions": ["4/5÷2=2/5，5/6÷5=1/6"],
                            "from_book": False,
                        }
                    ],
                    "pictures": [
                        {
                            "page": 1,
                            "unit": 1,
                            "usage": "required",
                            "description": "横向两个算式",
                            "box": [20, 20, 980, 450],
                        }
                    ],
                }
            )
            content = assemble(old, checked, ["/9j/" + "A" * 20])
            self.assertEqual(content.missing_materials, issues)
            self.assertEqual(content.text_presentable(), not issues)
            if issues:
                with self.assertRaisesRegex(ValueError, "缺失材料"):
                    content.check_ready()
            else:
                content.check_ready()
                self.assertEqual(content.card().questions[0].prompt, prompt)


class PracticeHandoff(IsolatedAsyncioTestCase):
    async def test_home_list_follows_first_delivered_card(self) -> None:
        scope, source, activity = uuid4(), uuid4(), uuid4()
        rows = MagicMock()
        rows.one_or_none.return_value = SimpleNamespace(
            input_id=source,
            revision=1,
            requirements=[r.model_dump() for r in explicit_requests("两道填空、三道判断")],
        )
        db = AsyncMock()
        db.execute.return_value = rows
        for entry, delivered, expected in (
            (None, 0, 2),
            (None, 0, 2),
            (activity, 1, 1),
            (activity, 1, 1),
            (None, 1, 0),
        ):
            rows.all.return_value = [SimpleNamespace(slot="0", used=delivered)] if delivered else []
            pending = await next_request(db, scope, entry)
            if not expected:
                self.assertIsNone(pending)
            else:
                assert pending
                self.assertEqual((pending[1].question_type, pending[1].count), ("fill", expected))

    async def test_cancelled_request_blocks_late_card(self) -> None:
        """供题已启动，学生取消清单后，旧卡不能在提交回复时出示。"""
        service = MagicMock()
        service.engine.connect.return_value = AsyncMock()
        service.engine.begin.return_value = AsyncMock()
        service._interpret = AsyncMock(return_value=("completed", "练习"))
        service.engine.begin.return_value.__aenter__.return_value.scalar.return_value = None
        work = SimpleNamespace(
            scope_id=uuid4(), state="running", input_ref=SimpleNamespace(id=str(uuid4()))
        )
        position = SimpleNamespace(
            current_activity=SimpleNamespace(type="free_chat"), current_round=None
        )
        candidate = MagicMock(intent="free_chat", teaching=None, memory=None, cancel_practice=False)
        candidate.question.redo = False
        source = Ref(
            owner="interaction", type="practice_request", id=str(uuid4()), path="0", version=1
        )
        card = MagicMock(practice_request=source)
        card.part.purpose = "practice"
        with (
            patch.object(student_turns.store, "load", return_value=work),
            patch.object(student_turns.store, "authorization"),
            patch.object(student_turns.store, "lock_owned", return_value=work),
            patch.object(student_turns.store, "active", return_value=work),
            patch.object(student_turns.history, "current", return_value=position),
            patch.object(student_turns, "next_request", side_effect=[(source, None), None]) as read,
            patch.object(student_turns, "complete_turn") as complete,
        ):
            for expected in ("completed", "blocked"):
                await student_turns.StudentTurns.finish(
                    service, MagicMock(), candidate, uuid4(), card
                )
                assert complete.await_args
                outcome, reply = complete.await_args.args[-2:]
                self.assertEqual(outcome, expected)
                self.assertIs(reply.content, card if expected == "completed" else None)
            self.assertEqual(read.await_count, 2)
