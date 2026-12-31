"""装配领域定义使用的事件和文件存储。"""

from pathlib import Path
from typing import Literal
from uuid import UUID, uuid5

from deermind.bootstrap.events import event_reader, event_store
from deermind.bootstrap.notebook_proof import proof_config
from deermind.bootstrap.retrieval import local_encoder
from deermind.bootstrap.settings import Settings
from deermind.bootstrap.supply_operation import supply_config
from deermind.foundation.system.events.attachments import FactAttachments
from deermind.foundation.system.events.query import EventReader
from deermind.foundation.system.events.store import EventStore
from deermind.foundation.system.public.errors import RequestError
from deermind.infrastructure.files.local import LocalFiles
from deermind.product.materials.bank_sources import BookBankSources
from deermind.product.materials.receiving import require_empty_domain
from deermind.product.public.authentication import AccountView
from deermind.spaces.domain.definitions import DomainDefinitions
from deermind.spaces.domain.item_bank.proof import NotebookProofs
from deermind.spaces.domain.item_bank.public import (
    MistakePreparation,
    PreparationService,
    PrepareMistake,
)
from deermind.spaces.domain.supply import TaskSupply
from deermind.spaces.domain.supply_generation import GenerateSupply
from deermind.spaces.evaluation.definitions import supply_rule
from deermind.spaces.interaction.notebook import Notebook, authorize_notebook
from sqlalchemy.ext.asyncio import AsyncEngine


def configure_domain(
    engine: AsyncEngine, root: Path, *, backend: Literal["local", "pvc"]
) -> DomainDefinitions:
    """接入同一文件后端的事件读写和事实附件，以及空领域校验。"""
    files = LocalFiles(root, backend=backend)
    return DomainDefinitions(
        engine,
        event_store(),
        event_reader(engine, files),
        FactAttachments(engine, files),
        require_empty_domain,
        BookBankSources(),
    )


def configure_notebook_proofs(
    engine: AsyncEngine, settings: Settings, notebook: Notebook
) -> PreparationService:
    proofs = NotebookProofs(engine, settings.task_queue, proof_config)

    class Preparation:
        async def prepare(
            self, account: AccountView, scope: UUID, entry: UUID, command: PrepareMistake
        ) -> MistakePreparation:
            async with engine.begin() as db:
                # 预读课程，按课程、空间取锁后重查当前来源，锁外执行求解与复核。
                adopted = await notebook.conversation.authorize(db, account, scope, False)
                course = adopted.snapshot.course_id
                if not course:
                    raise RequestError(404, "not_found", "找不到学习空间。")
                await notebook.conversation.bank.protect_course(db, course)
                if await notebook.access(db, account, scope) != course:
                    raise RequestError(409, "revision_conflict", "课程已变化，请刷新错题本。")
                item = await notebook.selected(db, scope, course, entry, command.revision)
                request = uuid5(scope, f"prepare:{entry}:{command.revision}:{command.request_id}")
                return await proofs.prepare(db, course, item, request)

    return Preparation()


def configure_task_supply(
    engine: AsyncEngine,
    events: EventStore,
    reader: EventReader,
    attachments: FactAttachments,
    settings: Settings,
) -> tuple[TaskSupply, GenerateSupply]:
    """复用传入的事件服务，向供题查询和生成过程提供同一生成器。"""
    sources = BookBankSources()
    from functools import partial

    from deermind.spaces.domain.item_bank.notebook import notebook_items
    from deermind.spaces.interaction.mistake_matching import mistake_sets

    generation = GenerateSupply(
        engine,
        events,
        attachments,
        settings.task_queue,
        supply_config(),
        sources,
        mistake_sets=partial(mistake_sets, read=notebook_items),
        authorize_notebook=authorize_notebook,
    )
    encoder = local_encoder()
    return TaskSupply(
        events,
        reader,
        generation,
        sources,
        supply_rule,
        encoder,
        settings.allow_question_generation,
        authorize_notebook=authorize_notebook,
    ), generation
