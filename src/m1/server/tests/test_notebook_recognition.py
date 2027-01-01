"""错题上传测试只使用合成图片、原题公开字段和隔离数据库行，不发送模型请求。"""

from base64 import b64encode
from collections.abc import AsyncIterator
from hashlib import sha256
from io import BytesIO
from unittest import IsolatedAsyncioTestCase
from unittest.mock import AsyncMock
from uuid import uuid4

from deermind.abstractions.question import ResponseItem, ResponseOption
from deermind.bootstrap.notebook_models import notebook_config
from deermind.bootstrap.notebook_proof import proof_config, proof_input
from deermind.bootstrap.recognition import PURPOSE, model_image
from deermind.foundation.system.public.errors import RequestError
from deermind.infrastructure.files.originals import question_crop
from deermind.product.notebook.candidates import Position, assemble, input_region, page_box
from deermind.product.notebook.public import LocalEdit, RecognitionCandidateRef, RecognizeImage
from deermind.product.notebook.recognition import (
    OriginalCandidate,
    OriginalPicture,
    OriginalRecognition,
    OriginalUnit,
)
from deermind.product.notebook.service import collect
from PIL import Image
from pydantic import ValidationError
from sqlalchemy import create_engine, text
from sqlalchemy.ext.asyncio import AsyncConnection


def question() -> OriginalCandidate:
    return OriginalCandidate(
        box=[0, 0, 1000, 500],
        title="求商",
        stem="",
        units=[
            OriginalUnit(
                prompt="4/5 ÷ 2 = {{r1}}",
                draw=False,
                responses=[ResponseItem(key="r1", kind="blank")],
            )
        ],
        pictures=[],
        gaps=[],
        scope_decision="in_course",
        reason="练习分数除法。",
    )


def read(
    item: OriginalCandidate, command: RecognizeImage | None = None, old: Position | None = None
) -> Position:
    output = OriginalRecognition(candidates=[item], issues=[])
    cmd = command or RecognizeImage(request_id=uuid4(), image_id=uuid4())
    return assemble(uuid4(), cmd, old, output, lambda _: "")[0]


def change(old: Position, edit: LocalEdit) -> RecognizeImage:
    return RecognizeImage(
        request_id=uuid4(),
        image_id=old.view.image_id,
        replaces=RecognitionCandidateRef(
            candidate_id=old.view.candidate_id, revision=old.view.revision
        ),
        edits=[edit],
    )


class RecognitionTests(IsolatedAsyncioTestCase):
    async def test_upload_declared_count_chunks_and_digest(self) -> None:
        """分块实收、声明长度、摘要三者独立生效。"""

        async def chunks(data: bytes) -> AsyncIterator[bytes]:
            yield data[:1]
            yield data[1:]

        engine = create_engine("sqlite://")
        self.addCleanup(engine.dispose)
        with engine.connect() as db:
            row = (
                db.execute(
                    text("SELECT 2 AS size, 'image/png' AS media,:digest AS digest"),
                    dict(digest=sha256(b"ab").hexdigest()),
                )
                .mappings()
                .one()
            )
        self.assertEqual(await collect(row, "image/png", chunks(b"ab"), None), b"ab")
        for data, declared in ((b"abc", None), (b"ab", 3), (b"ab", 0), (b"a", 1), (b"ac", 2)):
            with self.subTest(data=data, declared=declared), self.assertRaises(RequestError):
                await collect(row, "image/png", chunks(data), declared)
        with self.assertRaises(RequestError):
            await collect(row, "image/jpeg", chunks(b"ab"), 2)

    def test_split_after_crop_is_in_page_coordinates(self) -> None:
        """拆错时只替换原候选，新增问有自己的编号。"""
        source = read(question())
        cmd = RecognizeImage(
            request_id=uuid4(),
            image_id=source.view.image_id,
            replaces=RecognitionCandidateRef(candidate_id=source.view.candidate_id, revision=1),
            region=[100, 100, 900, 900],
        )
        candidates = assemble(
            uuid4(),
            cmd,
            source.replacement(cmd),
            OriginalRecognition(
                candidates=[
                    question(),
                    question().model_copy(update={"box": [0, 500, 1000, 1000]}),
                ],
                issues=[],
            ),
            lambda _: "",
        )
        first, second = [x.view for x in candidates]
        self.assertEqual(
            (first.candidate_id, first.revision, first.box),
            (source.view.candidate_id, 2, [100, 100, 900, 500]),
        )
        self.assertNotEqual(second.candidate_id, first.candidate_id)
        self.assertEqual(second.box, [100, 500, 900, 900])
        self.assertEqual(page_box([1, 1, 5, 8], [1, 1, 2, 2]), [1, 1, 2, 2])
        with self.assertRaises(ValidationError):
            RecognizeImage(request_id=uuid4(), image_id=uuid4(), region=[0, 0, 0, 900])

    def test_retry_crops_the_original_and_new_photo_supplements_only_one(self) -> None:
        old = read(question())
        retry = RecognizeImage(
            request_id=uuid4(),
            image_id=old.view.image_id,
            replaces=RecognitionCandidateRef(candidate_id=old.view.candidate_id, revision=1),
        )
        self.assertEqual(input_region(retry, old), old.view.box)
        supplement = retry.model_copy(update={"image_id": uuid4(), "region": [100, 200, 900, 950]})
        self.assertEqual(input_region(supplement, old), supplement.region)
        with self.assertRaises(ValueError):
            assemble(
                uuid4(),
                supplement,
                old.replacement(supplement),
                OriginalRecognition(candidates=[question(), question()], issues=[]),
                lambda _: "",
            )

    def test_forbidden_edits_and_replays(self) -> None:
        source = read(question())
        for edit in (
            LocalEdit(field="stem", value="增设条件"),
            LocalEdit(field="prompt", unit_key="2", value="新增一问"),
            LocalEdit(field="prompt", unit_key="1", value="失去空位"),
            LocalEdit(field="option", unit_key="1", response_key="r1", option_key="o1", value="3"),
        ):
            with self.subTest(edit=edit), self.assertRaises(RequestError):
                source.replacement(change(source, edit))
        cmd = change(source, LocalEdit(field="prompt", unit_key="1", value="2/3 ÷ 2 = {{r1}}"))
        pending = source.replacement(cmd)
        self.assertEqual(pending.view.state, "running")
        with self.assertRaises(RequestError):
            pending.replacement(cmd)
        confirmed = source.model_copy(
            update={"view": source.view.model_copy(update={"state": "confirmed"})}
        )
        with self.assertRaises(RequestError):
            confirmed.replacement(cmd)
        with self.assertRaises(ValidationError):
            RecognizeImage.model_validate({**cmd.model_dump(), "edits": [*cmd.edits, *cmd.edits]})

    def test_ignore_attempt_to_undo_edit_and_recheck_scope(self) -> None:
        source = read(question())
        edit = LocalEdit(field="prompt", unit_key="1", value="2/3 ÷ 2 = {{r1}}")
        cmd = change(source, edit)
        updated = read(question(), cmd, source.replacement(cmd))
        self.assertEqual(updated.view.clean().card.questions[0].prompt, edit.value)
        self.assertEqual(updated.view.scope_decision, "uncertain")
        self.assertTrue(updated.view.changes)
        self.assertEqual(source.view.clean().card.questions[0].prompt, "4/5 ÷ 2 = {{r1}}")
        self.assertEqual(updated.view.clean().card.question_type, "fill")
        new_edit = edit.model_copy(update={"value": "3/7 ÷ 2 = {{r1}}"})
        again = change(updated, new_edit)
        revised = read(question(), again, updated.replacement(again))
        self.assertEqual(revised.draft.edits, [new_edit])
        self.assertEqual(revised.view.clean().card.questions[0].prompt, new_edit.value)

    def test_option_edit_does_not_change_other_options(self) -> None:
        item = question()
        item.units[0] = OriginalUnit(
            prompt="请选择",
            draw=False,
            responses=[
                ResponseItem(
                    key="r1",
                    kind="single",
                    options=[
                        ResponseOption(key="o1", text="1/2"),
                        ResponseOption(key="o2", text="1/4"),
                    ],
                )
            ],
        )
        source = read(item)
        cmd = change(
            source,
            LocalEdit(
                field="option", unit_key="1", response_key="r1", option_key="o2", value="1/3"
            ),
        )
        card = read(item, cmd, source.replacement(cmd)).view.clean().card
        self.assertEqual([o.text for o in card.questions[0].responses[0].options], ["1/2", "1/3"])

    def test_incomplete_and_malformed_candidates_cannot_be_confirmed(self) -> None:
        incomplete = read(question().model_copy(update={"gaps": ["必要配图缺失"]}))
        with self.assertRaises(ValueError):
            incomplete.view.clean()
        bad = question()
        bad.units[0] = bad.units[0].model_copy(update={"prompt": "这里没有占位"})
        good, broken = assemble(
            uuid4(),
            RecognizeImage(request_id=uuid4(), image_id=uuid4()),
            None,
            OriginalRecognition(candidates=[question(), bad], issues=[]),
            lambda _: "",
        )
        self.assertIsNotNone(good.view.clean())
        self.assertTrue(broken.view.gaps)
        with self.assertRaises(ValueError):
            broken.view.clean()

    def test_single_prompt_copied_into_stem(self) -> None:
        """单问完全重复才去掉公共题干，局部重合和多问仍需核对。"""
        prompt = "看图列式计算。这条绳子全长多少米？"
        unit = OriginalUnit(
            prompt=prompt, draw=False, responses=[ResponseItem(key="r1", kind="free")]
        )
        item = question().model_copy(update={"stem": prompt, "units": [unit]})
        result = read(item)
        self.assertEqual(result.view.gaps, [])
        self.assertEqual(result.draft.original.stem, "")
        self.assertEqual(result.view.clean().card.questions[0].prompt, prompt)
        self.assertEqual(item.stem, prompt)
        self.assertTrue(read(item.model_copy(update={"stem": "仔细读题。" + prompt})).view.gaps)
        self.assertTrue(
            read(item.model_copy(update={"units": [unit, question().units[0]]})).view.gaps
        )

    def test_local_image_mapping_and_supplement(self) -> None:
        """补拍文字不丢原图，独立求解收到净图但题面文本里没有 JPEG。"""
        stream = BytesIO()
        Image.new("RGB", (100, 200)).save(stream, "PNG")
        image = model_image(stream.getvalue(), [0, 500, 1000, 1000])
        with Image.open(BytesIO(image)) as photo:
            self.assertEqual(photo.size, (100, 100))
        item = question()
        item.pictures.append(
            OriginalPicture(box=[20, 30, 450, 450], unit=1, usage="required", description="方格图")
        )
        old = assemble(
            uuid4(),
            RecognizeImage(request_id=uuid4(), image_id=uuid4()),
            None,
            OriginalRecognition(candidates=[item], issues=[]),
            lambda box: b64encode(question_crop(image, box)).decode(),
        )[0]
        cmd = RecognizeImage(
            request_id=uuid4(),
            image_id=uuid4(),
            replaces=RecognitionCandidateRef(candidate_id=old.view.candidate_id, revision=1),
        )
        updated = read(question(), cmd, old.replacement(cmd))
        self.assertEqual(updated.view.picture_descriptions, ["方格图"])
        prompt, picture = proof_input(updated.view.clean().card, None)
        self.assertEqual(picture, old.view.clean().card.questions[0].pictures[0].jpeg)
        self.assertIn("第1问图1", prompt)
        self.assertNotIn(picture, prompt)
        self.assertNotIn("proposed", prompt)
        with self.assertRaises(ValidationError):
            OriginalCandidate.model_validate({**item.model_dump(), "box": [0, 0, 200, 200]})

    async def test_routes_inherit_and_pin_visual_capacity(self) -> None:
        """已有管理配置没有 notebook.* 分配时走显式继承，图片能力不足即拒绝。"""
        model = dict(
            name="Flash",
            model="deepseek-flash",
            provider="default",
            image=True,
            thinking="disabled",
            output=5000,
            timeout=123,
        )
        db = AsyncMock(spec=AsyncConnection)
        db.scalar.return_value = dict(
            providers={
                "default": dict(name="测试", adapter="openai_chat", url="https://example.org")
            },
            models={"flash": model},
            assignments={"global": "flash"},
            locked=[],
        )
        config = await notebook_config(db, (PURPOSE,))
        route = config.purpose_bindings[PURPOSE.name]
        self.assertEqual(route.profile.model, "deepseek-flash")
        self.assertEqual(route.profile.timeout_seconds, 123)
        self.assertEqual(route.max_output_tokens, 5000)
        self.assertEqual(
            (route.routing_step, route.routing_source), ("notebook.recognize", "global")
        )
        self.assertEqual(config.budget.max_model_requests, 1)
        self.assertEqual((await proof_config(db)).budget.max_model_requests, 2)
        model["image"] = False
        with self.assertRaises(RequestError):
            await notebook_config(db, (PURPOSE,))
