"""装配领域定义使用的事件和文件存储。"""

from pathlib import Path
from typing import Literal

from deermind.bootstrap.events import event_reader, event_store
from deermind.bootstrap.settings import Settings
from deermind.bootstrap.supply_operation import supply_config
from deermind.foundation.system.events.attachments import FactAttachments
from deermind.foundation.system.events.query import EventReader
from deermind.foundation.system.events.store import EventStore
from deermind.infrastructure.files.local import LocalFiles
from deermind.product.materials.bank_sources import BookBankSources
from deermind.product.materials.receiving import require_empty_domain
from deermind.spaces.domain.definitions import DomainDefinitions
from deermind.spaces.domain.supply import TaskSupply
from deermind.spaces.domain.supply_generation import GenerateSupply
from deermind.spaces.evaluation.definitions import supply_rule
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


def configure_task_supply(
    engine: AsyncEngine,
    events: EventStore,
    reader: EventReader,
    attachments: FactAttachments,
    settings: Settings,
) -> tuple[TaskSupply, GenerateSupply]:
    """复用传入的事件服务，向供题查询和生成过程提供同一生成器。"""
    sources = BookBankSources()
    generation = GenerateSupply(
        engine, events, attachments, settings.task_queue, supply_config(), sources
    )
    return TaskSupply(events, reader, generation, sources, supply_rule), generation
