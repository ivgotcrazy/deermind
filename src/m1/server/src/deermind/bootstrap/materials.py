"""把教材用途与已有事件、存储和领域公开查询接线。"""

import asyncio
import os
from collections.abc import Awaitable, Callable

from deermind.abstractions.ai.contracts import FLASH_REQUEST_SECONDS, Budget
from deermind.bootstrap.domain_operation import analysis_config
from deermind.bootstrap.events import event_reader, event_store
from deermind.bootstrap.material_operation import material_config
from deermind.bootstrap.settings import Settings
from deermind.foundation.system.events.attachments import FactAttachments
from deermind.foundation.system.files.uploads import FileUploads
from deermind.infrastructure.files.local import LocalFiles
from deermind.infrastructure.files.originals import inspect_original, render_original_page
from deermind.product.learning.catalog import Catalog
from deermind.product.materials.adoption import MaterialAdoptions
from deermind.product.materials.assistant import MaterialAssistant
from deermind.product.materials.chapter_associations import ChapterAssociations
from deermind.product.materials.deletion import MaterialDeletion
from deermind.product.materials.editions import MaterialEditions
from deermind.product.materials.intake import MaterialIntake
from deermind.product.materials.receiving import MaterialReceiving
from deermind.product.public.material_editions import BookPage
from deermind.spaces.domain.analysis import DomainAnalysis
from deermind.spaces.domain.instance_management import InstanceManagement
from deermind.spaces.domain.instances import chapter_methods
from deermind.spaces.domain.intake import DomainIntake
from deermind.spaces.domain.intake_processing import IntakeProcessing
from deermind.spaces.domain.public import BookDomainService
from deermind.spaces.evaluation.assessment_models import derive_and_publish
from sqlalchemy.ext.asyncio import AsyncConnection, AsyncEngine


def configure_materials(
    engine: AsyncEngine, settings: Settings, domain: BookDomainService[AsyncConnection]
) -> tuple[MaterialReceiving, FileUploads]:
    """为教材接收接入原件检查、受限上传和同一后端的事实附件。"""
    files = LocalFiles(settings.files_root, backend=settings.files_backend)
    uploads = FileUploads(engine, files, inspect_original)
    materials = MaterialReceiving(
        engine,
        domain,
        uploads,
        event_store(),
        event_reader(engine, files),
        FactAttachments(engine, files),
        lambda reference, limit: files.open_verified(reference, max_bytes=limit),
        derive_and_publish,
    )
    return materials, uploads


def configure_book_services(
    materials: MaterialReceiving,
) -> tuple[Catalog, MaterialEditions, Callable[[BookPage], Awaitable[bytes]]]:
    """把课程目录、教材版本与原页读取绑定到同一份教材服务。"""

    async def render(page: BookPage) -> bytes:
        stream, media_type, _, _ = await materials.open_original(page.source_id, page.file_id)

        def render_and_close() -> bytes:
            with stream:
                return render_original_page(stream, media_type, page.index)

        return await asyncio.to_thread(render_and_close)

    return Catalog(materials), MaterialEditions(materials), render


def extraction_limits() -> tuple[Budget, int] | None:
    raw = os.environ.get("M1_EXTRACTION_BUDGET")
    if not raw:
        return None
    budget = Budget.model_validate_json(raw)
    seconds = int(os.environ["M1_EXTRACTION_SECONDS"])
    if (
        seconds <= budget.finalize_reserve_seconds + FLASH_REQUEST_SECONDS
        or budget.max_output_tokens < 65536
        or budget.max_model_requests < 3
        or budget.max_model_requests <= budget.max_repairs
        or budget.max_input_bytes < budget.max_input_tokens
    ):
        raise ValueError("教材提炼限额不足，无法容纳必需步骤或请求收尾。")
    return budget, seconds


def configure_material_assistant(
    engine: AsyncEngine, settings: Settings, materials: MaterialReceiving
) -> MaterialAssistant:
    """在教材已有接收服务上装配助手，沿用其事件及附件访问边界。"""
    return MaterialAssistant(
        engine,
        materials,
        materials.events,
        materials.reader,
        materials.attachments,
        material_config(),
        settings.task_queue,
        extraction_limits(),
    )


def configure_material_adoptions(materials: MaterialReceiving) -> MaterialAdoptions:
    """从教材接收服务装配教材采用入口。"""
    return MaterialAdoptions(materials)


def configure_chapter_associations(materials: MaterialReceiving) -> ChapterAssociations:
    """以领域方法读取支持章节关联。"""
    return ChapterAssociations(materials, chapter_methods)


def configure_material_deletion(assistant: MaterialAssistant) -> MaterialDeletion:
    """通过教材助手的既有依赖装配删除操作。"""
    return MaterialDeletion(assistant)


def configure_material_intake(materials: MaterialReceiving) -> MaterialIntake:
    """装配教材侧提交固定来源到领域的受理服务。"""
    return MaterialIntake(materials)


def configure_intake_processing(analysis: DomainAnalysis) -> IntakeProcessing:
    """将领域分析接入待入库项的处理命令。"""
    return IntakeProcessing(analysis)


def configure_instances(analysis: DomainAnalysis) -> InstanceManagement:
    """用领域分析服务装配题目实例管理。"""
    return InstanceManagement(analysis)


def configure_domain_intake(materials: MaterialReceiving) -> DomainIntake:
    """为领域侧待办提供教材事件的读取及接收事实保存。"""
    return DomainIntake(materials.engine, materials.reader, materials.events)


def configure_domain_analysis(
    intake: DomainIntake,
    materials: MaterialReceiving,
    settings: Settings,
) -> DomainAnalysis:
    """通过教材侧校验当前来源，为领域分析装配附件和队列。"""
    return DomainAnalysis(
        intake,
        materials.attachments,
        MaterialIntake(materials).require_current_source,
        analysis_config(),
        settings.task_queue,
    )
