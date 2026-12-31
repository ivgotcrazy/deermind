"""为 API 与 Worker 装配课程核验、学习空间和固定采用版本的评价读取。"""

from uuid import UUID

from deermind.abstractions.events import Ref
from deermind.bootstrap.settings import Settings
from deermind.bootstrap.student_materials import StudentMaterialSources, read_study_method_name
from deermind.bootstrap.student_operation import student_config
from deermind.foundation.system.events.attachments import FactAttachments
from deermind.infrastructure.files.answer_pictures import inspect_photo
from deermind.infrastructure.files.local import LocalFiles
from deermind.product.learning.course_applications import CourseApplications
from deermind.product.learning.course_checks import CourseChecks
from deermind.product.learning.course_spaces import CourseSpaces
from deermind.product.learning.targets import TargetDefinitions
from deermind.product.notebook.intake import Intake
from deermind.product.persistence import receipts
from deermind.product.public.authentication import AccountView
from deermind.product.public.courses import AdoptionView, CourseSnapshot
from deermind.spaces.domain.challenge_stock import challenge_stock
from deermind.spaces.domain.course_readiness import check_methods
from deermind.spaces.domain.supply import TaskSupply
from deermind.spaces.evaluation.goal_results import GoalResults
from deermind.spaces.evaluation.publication import MasteryPublication
from deermind.spaces.interaction.answer_images import AnswerImages
from deermind.spaces.interaction.configurations import ActivityConfigs
from deermind.spaces.interaction.conversation import Conversation
from deermind.spaces.interaction.conversation_facts import ACCEPTED, COMPLETED
from deermind.spaces.interaction.guide_flow import guide_config
from deermind.spaces.interaction.notebook import Notebook
from deermind.spaces.interaction.public import ActivityType, ConfigView
from deermind.spaces.interaction.rounds import DetectionRounds
from deermind.spaces.interaction.student_turns import StudentTurns
from deermind.spaces.interaction.uploads import UploadNotebook
from pydantic import JsonValue
from sqlalchemy.ext.asyncio import AsyncConnection

STUDENT_VIEWS = {
    (event_type, "learning_space"): frozenset({"conversation", "activity_tree"})
    for event_type in (ACCEPTED, COMPLETED)
}


def configure_answer_images(conversation: Conversation, settings: Settings) -> AnswerImages:
    storage = LocalFiles(settings.files_root, backend=settings.files_backend)
    return AnswerImages(conversation, inspect_photo, storage.discard_staged)


def configure_rounds(turns: StudentTurns) -> DetectionRounds:
    """接入活动配置和固定题面读取，供检测轮使用。"""
    return DetectionRounds(turns.conversation, turns.activity_config, TaskSupply.read_for_delivery)


def configure_courses(
    targets: TargetDefinitions,
) -> tuple[CourseChecks, CourseSpaces, CourseApplications]:
    """将目标、固定配置和方法核验连接到课程检查、空间和确认服务。"""
    checks = CourseChecks(targets, check_methods)
    spaces = CourseSpaces(
        checks,
        GoalResults.current,
        GoalResults.at_time,
        GoalResults.progress,
        read_study_method_name,
    )
    return checks, spaces, CourseApplications(checks)


def configure_goals(targets: TargetDefinitions) -> GoalResults:
    """由学习空间提供固定采用版本及依据保护，供目标判断保存结果。"""
    _checks, spaces, _applications = configure_courses(targets)
    return GoalResults(
        targets.materials.events,
        targets.materials.reader,
        spaces.fixed_adoption,
        spaces.protect_basis,
    )


def configure_conversation(spaces: CourseSpaces, configs: ActivityConfigs) -> Conversation:
    """由 Product 核对空间归属及采用，Interaction 保存活动和消息。"""

    async def authorize(
        db: AsyncConnection, account: AccountView, scope: UUID, lock: bool
    ) -> AdoptionView:
        space = await spaces.row(db, scope, lock=lock)
        spaces.authorize(account, space)
        return await spaces.adopted(db, await spaces.adoption(db, space.current_adoption_ref))

    return Conversation(
        spaces.engine,
        configs.events,
        configs.reader,
        receipts,
        authorize,
        configs.attachments,
        spaces.materials.domain.bank,
        spaces.fixed_adoption,
    )


def configure_notebook(conversation: Conversation) -> Notebook:
    return Notebook(conversation)


def configure_intake(spaces: CourseSpaces, notebook: Notebook) -> Intake:
    return Intake(spaces, notebook.conversation.bank, UploadNotebook(notebook))


def configure_student_turns(
    spaces: CourseSpaces,
    conversation: Conversation,
    attachments: FactAttachments,
    settings: Settings,
) -> StudentTurns:
    """以空间固定的采用版本提供活动配置、掌握度和可补读材料。"""

    async def current_adoption(db: AsyncConnection, scope: UUID, lock: bool) -> UUID:
        return (await spaces.row(db, scope, lock=lock)).current_adoption_ref

    async def activity_config(
        scope: UUID, adoption_id: UUID, kind: ActivityType, fixed_id: UUID | None
    ) -> tuple[ConfigView | None, CourseSnapshot]:
        async with spaces.engine.connect() as db:
            adopted = await spaces.fixed_adoption(db, scope, adoption_id)
        guides = {
            r.id: r for r in adopted.snapshot.activity_config_refs if r.type == "activity_guide"
        }
        for guide in adopted.snapshot.activity_guides:
            reference = guides.get(str(guide.id))
            if reference and (fixed_id is None or fixed_id == guide.id):
                config = guide_config(kind, guide, reference)
                if config is not None:
                    return config, adopted.snapshot
        return None, adopted.snapshot

    publications = MasteryPublication(spaces.engine)

    async def read_mastery(scope: UUID, adoption: UUID, pinned: Ref | None) -> dict[str, JsonValue]:
        async with spaces.engine.connect() as db:
            selected = await spaces.fixed_adoption(db, scope, adoption)
        return await publications.read(
            scope, [item.claim_ref for item in selected.snapshot.items], pinned
        )

    sources = StudentMaterialSources(spaces, publications)
    return StudentTurns(
        conversation,
        current_adoption,
        attachments,
        settings.task_queue,
        student_config(),
        activity_config,
        spaces.read_quoted_content,
        read_mastery,
        sources.catalogue,
        sources.read,
        TaskSupply.read_for_delivery,
        sources.check_page,
        sources.page_image,
        spaces.current_goal,
        (GoalResults.current, challenge_stock),
    )
