"""第一节错题的局部更正、按题隔离与重做终止合同。"""

import json
from base64 import b64encode
from io import BytesIO
from unittest import IsolatedAsyncioTestCase
from unittest.mock import AsyncMock, MagicMock, Mock, patch
from uuid import UUID, uuid4, uuid5

from deermind.bootstrap import notebook_proof as proof
from deermind.product.notebook.candidates import Position, assemble
from deermind.product.notebook.public import LocalEdit, RecognitionCandidateRef, RecognizeImage
from deermind.product.notebook.recognition import (
    OriginalCandidate,
    OriginalPicture,
    OriginalRecognition,
)
from deermind.spaces.domain.item_bank import proof as bank
from deermind.spaces.domain.item_bank.proof_answers import FixedQuestion
from PIL import Image
from test_notebook_proof_bank import ANSWERS, CONTENT, COURSE, ITEM_VIEW, REQ, REVIEW
from test_notebook_recognition import change, question

from quality.prompt_lab.verification import run_for


def image(label: str) -> OriginalPicture:
    return OriginalPicture(unit=1, description=label, box=[0, 0, 100, 100], usage="required")


def jpeg(color: str) -> str:
    stream = BytesIO()
    Image.new("RGB", (32, 32), color).save(stream, "JPEG")
    return b64encode(stream.getvalue()).decode()


def initial() -> Position:
    item = question().model_copy(update={"pictures": [image("甲图"), image("乙图")]})
    return assemble(
        uuid4(),
        RecognizeImage(request_id=uuid4(), image_id=uuid4()),
        None,
        OriginalRecognition(candidates=[item], issues=[]),
        Mock(side_effect=[jpeg("blue"), jpeg("green")]),
    )[0]


def patch_photo(old: Position, item: OriginalCandidate) -> Position:
    cmd = RecognizeImage(
        request_id=uuid4(),
        image_id=uuid4(),
        replaces=RecognitionCandidateRef(candidate_id=old.view.candidate_id, revision=1),
    )
    return assemble(
        uuid4(),
        cmd,
        old.replacement(cmd),
        OriginalRecognition(candidates=[item], issues=[]),
        lambda _: jpeg("white"),
    )[0]


class NotebookPhase43(IsolatedAsyncioTestCase):
    def test_bad_box_keeps_other_number_and_crops_nothing(self) -> None:
        bad = question().model_copy(
            update={"pictures": [image("方格").model_copy(update={"box": [0, 0, 100, 501]})]}
        )
        raw = {"candidates": [bad.model_dump(), question().model_dump()], "issues": []}
        batch = OriginalRecognition.model_validate_json(json.dumps(raw))
        crop = Mock()
        work = uuid4()
        positions = assemble(
            work, RecognizeImage(request_id=uuid4(), image_id=uuid4()), None, batch, crop
        )
        crop.assert_not_called()
        self.assertEqual([p.view.candidate_id for p in positions], [uuid5(work, "1")])
        self.assertIn("第1题", str(batch.issues))

    def test_edit_never_recrops_or_rewrites_other_text(self) -> None:
        old = initial()
        edit = LocalEdit(field="prompt", unit_key="1", value="4/5 ÷ 3 = {{r1}}")
        cmd = change(old, edit)
        unexpected = old.draft.original.model_copy(update={"stem": "擅自加条件"})
        crop = Mock(return_value=jpeg("white"))
        result = assemble(
            uuid4(),
            cmd,
            old.replacement(cmd),
            OriginalRecognition(candidates=[unexpected], issues=[]),
            crop,
        )[0]
        crop.assert_not_called()
        card = result.view.clean().card
        self.assertEqual(card.stem, "")
        self.assertEqual(card.questions[0].prompt, edit.value)
        self.assertEqual(card.questions[0].pictures, old.view.clean().card.questions[0].pictures)
        self.assertEqual(result.view.box, old.view.box)

    def test_ambiguous_or_order_change_keeps_original(self) -> None:
        old = initial()
        for item in (
            question().model_copy(update={"pictures": [image("新图")]}),
            question().model_copy(update={"units": question().units * 2}),
        ):
            new = patch_photo(old, item)
            self.assertEqual(new.view.card, old.view.card)
            self.assertTrue(new.view.gaps)
            self.assertEqual(new.view.image_id, old.view.image_id)

    async def test_unsolvable_skips_review_and_finishes(self) -> None:
        key = UUID(int=17)
        run = run_for(proof.SOLVE)
        with (
            patch.object(
                proof.workflow, "execute_activity", AsyncMock(side_effect=[None, ["{}"], [], None])
            ) as activity,
            patch.object(proof, "execute_ai_task", AsyncMock(return_value=key)) as ask,
        ):
            await proof.NotebookProofWorkflow.run(
                Mock(agents={p.name: Mock() for p in (proof.SOLVE, proof.REVIEW)}),
                run.model_dump_json(),
            )
        self.assertEqual(ask.await_count, 1)
        self.assertEqual(
            activity.await_args_list[-1].kwargs["args"], [run.model_dump_json(), str(key), None]
        )

    def test_supplement_replaces_only_identified_picture(self) -> None:
        old = initial()
        new = patch_photo(old, question().model_copy(update={"pictures": [image("乙图")]}))
        self.assertEqual(new.view.picture_descriptions, ["甲图", "乙图"])
        self.assertEqual(
            [p.jpeg for p in new.view.clean().card.questions[0].pictures],
            [jpeg("blue"), jpeg("white")],
        )
        self.assertEqual(old.view.clean().card.questions[0].pictures[1].jpeg, jpeg("green"))

    def test_first_parse_requires_exact_keys_and_block_reason(self) -> None:
        h = Mock()
        h.input.prompt = proof.proof_input(ITEM_VIEW.card, None)[0]
        proof.check_result(h, ANSWERS)
        proof.check_result(h, REVIEW)
        for units in (
            [],
            ANSWERS.units * 2,
            [ANSWERS.units[0].model_copy(update={"answers": []})],
            [ANSWERS.units[0].model_copy(update={"answers": ANSWERS.units[0].answers[:1]})],
        ):
            with self.assertRaises(ValueError):
                proof.check_result(h, ANSWERS.model_copy(update={"units": units}))
        with self.assertRaises(ValueError):
            proof.check_result(h, REVIEW.model_copy(update={"units": REVIEW.units * 2}))

    async def test_missing_diagram_ends_once_without_usable_answers(self) -> None:
        run = run_for(proof.SOLVE)
        engine = MagicMock()
        db = engine.begin.return_value.__aenter__.return_value
        db.execute = AsyncMock()
        service = bank.NotebookProofs(engine, "test", AsyncMock())
        blocked = ANSWERS.model_copy(
            update={
                "units": [
                    ANSWERS.units[0].model_copy(
                        update={
                            "answers": [],
                            "basis": "配图缺失或不清：方格被遮挡",
                            "solution": "无法判断",
                        }
                    )
                ]
            }
        )
        fixed = FixedQuestion(CONTENT, None, False)
        with (
            patch.object(bank.store, "active", AsyncMock()),
            patch.object(
                bank.store,
                "lock_owned",
                AsyncMock(return_value=Mock(state="running", execution_id=run.execution_id)),
            ),
            patch.object(service, "_fixed", AsyncMock(return_value=fixed)),
            patch.object(bank.commands, "complete", AsyncMock()) as finish,
        ):
            self.assertIsNone(await service.question(run, blocked))
            with self.assertRaises(ValueError):
                await service.save(run, ANSWERS, None, REQ, None)
            await service.save(run, blocked, None, REQ, None)
            finish.assert_awaited_once()
            db.execute.assert_awaited_once()
            row = db.execute.await_args_list[0].args[1]
            self.assertEqual(
                (row["state"], row["answers"], row["review"], row["solve"]),
                ("rejected", None, None, REQ),
            )
            self.assertIn("第1问配图缺失", row["reason"])
            self.assertIn("补拍", row["reason"])
        connection = AsyncMock()
        connection.scalar.side_effect = [1, row["reason"], 1]
        with patch.object(
            bank,
            "fixed_question",
            AsyncMock(side_effect=[fixed, FixedQuestion(CONTENT, CONTENT, False)]),
        ):
            self.assertEqual(
                (await service.prepare(connection, COURSE, ITEM_VIEW, REQ)).message, row["reason"]
            )
            self.assertEqual(await service.prepare(connection, COURSE, ITEM_VIEW, REQ), bank.READY)
        connection.execute.assert_not_awaited()
