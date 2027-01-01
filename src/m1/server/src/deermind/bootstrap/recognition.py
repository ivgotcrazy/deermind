"""学生错题每张图只受理一次结构识别，模型工作流不持有写题库或评价的端口。"""

import asyncio
import json
from base64 import b64encode
from io import BytesIO
from typing import ClassVar
from uuid import UUID

from deermind.abstractions.ai.contracts import CallHandle, ExecutionConfig
from deermind.abstractions.encoding import canonical_json
from deermind.abstractions.events import Ref
from deermind.abstractions.executions import RunInput
from deermind.bootstrap.material_operation import STEP_OPTIONS
from deermind.bootstrap.model_config import model_credential
from deermind.bootstrap.notebook_models import notebook_config, notebook_input
from deermind.bootstrap.settings import Settings
from deermind.foundation.ai.execution import Calls
from deermind.foundation.ai.tools import Tools
from deermind.foundation.system.executions import store
from deermind.foundation.system.public.errors import RequestError
from deermind.infrastructure.ai.agent import Purpose, build_agent
from deermind.infrastructure.ai.execution import execute_ai_task
from deermind.infrastructure.files.answer_pictures import for_model, inspect_photo
from deermind.infrastructure.files.local import LocalFiles
from deermind.infrastructure.files.originals import question_crop
from deermind.product.learning.course_spaces import CourseSpaces
from deermind.product.materials import anchor_jobs
from deermind.product.notebook.candidates import Position, assemble, reframe
from deermind.product.notebook.operation import WORKFLOW, RecognitionOperation, Source
from deermind.product.notebook.public import RecognizeImage
from deermind.product.notebook.recognition import OriginalRecognition
from deermind.product.notebook.service import Recognition
from deermind.product.public.authentication import AccountView
from deermind.product.public.courses import AdoptionView
from deermind.spaces.interaction.conversation import Conversation
from deermind.spaces.interaction.detection_mistakes import detection_busy
from PIL import Image, ImageOps
from pydantic import BaseModel
from pydantic_ai import Agent
from pydantic_ai.durable_exec.temporal import PydanticAIWorkflow
from sqlalchemy.ext.asyncio import AsyncConnection
from temporalio import activity, workflow
from temporalio.exceptions import ActivityError, ApplicationError

PURPOSE = Purpose(
    "notebook_recognize",
    Ref(owner="product", type="ai_purpose", id="notebook_recognize", version=1),
    Ref(owner="product", type="prompt", id="notebook_recognize", version=2),
    Ref(owner="product", type="ai_schema", id="OriginalRecognition", version=2),
    OriginalRecognition,
)


def recognition_prompt(
    course: dict[str, list[str]], command: RecognizeImage, previous: Position | None
) -> str:
    """坐标只对当前图片有效。旧图片只给出所属位置、用途与可见说明。"""
    if reframe(command, previous):
        previous = None
    mode = "split"
    prior = None
    edits = []
    if previous:
        mode = (
            "edit"
            if command.edits
            else "supplement"
            if previous.view.image_id != command.image_id
            else "reread"
        )
        revised = previous.draft.corrected(command.edits)
        edits = [e.model_dump(mode="json") for e in revised.edits]
        prior = revised.original.model_dump(
            mode="json", exclude={"scope_decision", "reason", "box", "pictures"}
        )
        prior["gaps"] = previous.view.gaps
        prior["pictures"] = []
        card = previous.view.card
        if card:
            labels = iter(previous.view.picture_descriptions)
            prior["pictures"] = [
                {"unit": i, "description": next(labels), "usage": pic.usage}
                for i, group in enumerate([card.pictures, *(q.pictures for q in card.questions)])
                for pic in group
            ]
    return canonical_json({"mode": mode, "course": course, "previous": prior, "edits": edits})


def recognition_parts(prompt: str) -> list[str]:
    mode = json.loads(prompt)["mode"]
    if mode not in ("split", "edit", "supplement", "reread"):
        raise ValueError("不支持的识别操作")
    return ["instructions", mode]


def configure_recognition(
    spaces: CourseSpaces, conversation: Conversation, settings: Settings
) -> Recognition:
    async def authorize(db: AsyncConnection, account: AccountView, scope: UUID) -> AdoptionView:
        adopted = await conversation.authorize(db, account, scope, True)
        if account.role != "student":
            raise RequestError(403, "forbidden", "只有学生可以上传错题。")
        if await detection_busy(db, scope):
            raise RequestError(409, "interaction_busy", "请先完成或结束当前检测。")
        return adopted

    async def config(db: AsyncConnection) -> ExecutionConfig:
        return await notebook_config(db, (PURPOSE,))

    files = LocalFiles(settings.files_root, backend=settings.files_backend)
    operation = RecognitionOperation(spaces.engine, settings.task_queue, files, config)
    return Recognition(operation, authorize, inspect_photo, files.discard_staged)


@workflow.defn(name=WORKFLOW, sandboxed=False)
class RecognitionWorkflow(PydanticAIWorkflow):
    """先取本次图和课程摘要，经受控图像模型生成候选，再校验位置。"""

    agent: ClassVar[Agent[CallHandle, BaseModel]]

    @workflow.run
    async def run(self, body: str) -> str:
        run = RunInput.model_validate_json(body)
        try:
            await workflow.execute_activity("runtime.execution_started", body, **STEP_OPTIONS)
            prompt, image = await workflow.execute_activity(
                "notebook.original_input",
                body,
                result_type=list[str],
                **STEP_OPTIONS,
            )
            request, content = notebook_input(
                run, PURPOSE, [prompt, image], recognition_parts(prompt)
            )
            candidate = await execute_ai_task(self.agent, request, user_content=content)
            await workflow.execute_activity(
                "notebook.original_finish", args=[body, str(candidate)], **STEP_OPTIONS
            )
            return str(candidate)
        except (ActivityError, ApplicationError):
            await workflow.execute_activity(
                "runtime.execution_failed", args=[body, "RECOGNITION_FAILED"], **STEP_OPTIONS
            )
            raise ApplicationError("Recognition failed", non_retryable=True) from None


def model_image(data: bytes, region: list[int] | None) -> bytes:
    """用户框选可覆盖整张图，先校正 EXIF，再截局部并缩略。"""
    if not region:
        return for_model(data)
    with Image.open(BytesIO(data)) as raw:
        page = ImageOps.exif_transpose(raw)
        w, h = page.size
        x, y, r, b = region
        piece = page.crop(
            (x * w // 1000, y * h // 1000, (r * w + 999) // 1000, (b * h + 999) // 1000)
        )
        out = BytesIO()
        piece.convert("RGB").save(out, "JPEG", quality=95)
        return for_model(out.getvalue())


class RecognitionActivities:
    def __init__(self, operation: RecognitionOperation, spaces: CourseSpaces, calls: Calls) -> None:
        self.operation = operation
        self.spaces = spaces
        self.calls = calls
        RecognitionWorkflow.agent = build_agent(PURPOSE, calls, Tools(calls, []), model_credential)
        RecognitionWorkflow.__pydantic_ai_agents__ = [RecognitionWorkflow.agent]

    def image(self, source: Source) -> bytes:
        data = self.operation.files.read(source.image, max_bytes=source.image.byte_size)
        return model_image(data, source.region)

    @activity.defn(name="notebook.original_input")
    async def prepare(self, body: str) -> list[str]:
        """按固定采用版本取整门课目录与领域，不把目标范围、个人进度或历史答案送模。"""
        source = await self.operation.source(RunInput.model_validate_json(body))
        async with self.spaces.engine.connect() as db:
            space = await self.spaces.row(db, source.scope_id)
            adoption = await self.spaces.fixed_adoption(db, source.scope_id, source.adoption_id)
            edition = adoption.snapshot.extraction_id
            if edition is None or source.adoption_id != space.current_adoption_ref:
                raise ValueError("Adoption changed")
            model, nodes, _, published = await anchor_jobs.inputs(db, space.textbook_id, edition)
            if not published:
                raise ValueError("Unpublished course")
        course = {
            "目录": [
                str(n.content.get("title") or n.content.get("text"))
                for n in nodes
                if n.node_kind in {"chapter", "section"} and n.content
            ],
            "知识": [k.name for k in model.knowledge],
            "任务": [t.name for t in model.tasks],
        }
        prompt = recognition_prompt(course, source.command, source.previous)
        photo = await asyncio.to_thread(self.image, source)
        return [prompt, b64encode(photo).decode("ascii")]

    @activity.defn(name="notebook.original_finish")
    async def finish(self, body: str, key: str) -> None:
        run = RunInput.model_validate_json(body)
        async with self.spaces.engine.connect() as db:
            if (await store.load(db, run.execution_id)).state == "completed":
                return
        source = await self.operation.source(run)
        output = OriginalRecognition.model_validate(
            await self.calls.candidate_content(run, UUID(key))
        )
        photo = await asyncio.to_thread(self.image, source)

        def crop(box: list[int]) -> str:
            data = question_crop(photo, box)
            if not data:
                raise ValueError("配图过大。")
            return b64encode(data).decode("ascii")

        results = await asyncio.to_thread(
            assemble, run.execution_id, source.command, source.previous, output, crop
        )
        await self.operation.finish(run, source, results, output.issues, UUID(key))
