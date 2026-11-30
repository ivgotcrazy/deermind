"""向其他模块提供已发布的评价结果及固定快照引用。"""

from collections.abc import Sequence
from uuid import UUID

from deermind.abstractions.events import Ref
from deermind.abstractions.executions import Execution
from deermind.abstractions.waits import Match, Publication, ResultKey
from deermind.foundation.system.waits.results import ResultPolicy, publication
from deermind.spaces.evaluation import mastery_facts
from deermind.spaces.evaluation.goal_results import GoalResults
from deermind.spaces.evaluation.public import ClaimRef
from pydantic import JsonValue
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncConnection, AsyncEngine

BELIEF_RESULT = "belief_result"


def result_key(scope: UUID, trigger: UUID) -> ResultKey:
    """由空间和源触发共同标识已发布的掌握结果，等待方按同一键匹配。"""
    return ResultKey(
        scope_id=scope, trigger_event_id=trigger, producer="evaluation", result_kind=BELIEF_RESULT
    )


async def check_result(db: AsyncConnection, run: Execution, saved: Publication) -> None:
    """核对已发布的触发事件及快照引用确属本次评价执行。"""
    # 发布所依据的触发事件必须与本次执行输入一致。
    if run.input_ref.id != str(saved.trigger_event_id):
        raise PermissionError("Evaluation publication has a mismatched trigger")
    identity = await db.scalar(
        text("""
        SELECT snapshot_id FROM evaluation.mastery_snapshot
        WHERE scope_id=:scope AND source_event_id=:event
    """),
        {"scope": run.scope_id, "event": saved.event_id},
    )
    # 无已落库快照，不能以通知代替正式结果。
    if identity is None:
        raise ValueError("Evaluation publication is missing a committed snapshot")
    reference = mastery_facts.ref("mastery_snapshot", identity)
    # 结果引用与发布引用都必须指向同一份已提交快照。
    if saved.result_ref != reference or saved.publication_refs != [reference]:
        raise ValueError("Evaluation publication does not match its snapshot")


POLICY = ResultPolicy(
    producer="evaluation",
    kind=BELIEF_RESULT,
    readers=frozenset({"interaction", "evaluation", "product"}),
    check=check_result,
)


async def find_result(db: AsyncConnection, scope: UUID, trigger: UUID) -> Match | None:
    """只在指定空间、触发键的正式结果已发布时返回等待匹配。"""
    saved = await publication(db, result_key(scope, trigger))
    # 尚无正式发布，按未命中返回。
    if saved is None:
        return None
    return Match(event_id=saved.event_id, result_ref=saved.result_ref)


class MasteryPublication:
    """面向已获准空间提供固定掌握快照，只展开调用方所选条目。"""

    def __init__(self, engine: AsyncEngine) -> None:
        self.engine = engine

    @staticmethod
    async def current_reference(db: AsyncConnection, scope: UUID) -> Ref | None:
        """读取已发布的快照引用，供后续按同一版本展开。"""
        identity = await db.scalar(
            text("SELECT current_snapshot_ref FROM evaluation.mastery_head WHERE scope_id=:scope"),
            {"scope": scope},
        )
        return mastery_facts.ref("mastery_snapshot", identity) if identity is not None else None

    async def read(
        self,
        scope: UUID,
        claims: Sequence[ClaimRef],
        pinned: Ref | None = None,
    ) -> dict[str, JsonValue]:
        """读取固定或当前掌握快照中的指定条目，无已发布快照时返回未知。"""
        # 指定的固定引用必须是 evaluation 名下的掌握快照。
        if pinned is not None and (pinned.owner, pinned.type) != ("evaluation", "mastery_snapshot"):
            raise ValueError("Expected a mastery publication reference")
        async with self.engine.connect() as db:
            snapshot = await GoalResults.read_snapshot(db, scope, pinned)
        # 无可用快照，返回未知状态与空清单。
        if snapshot is None:
            return {"state": "unknown", "snapshot_ref": None, "items": []}
        keys = {(claim.claim_id, claim.revision) for claim in claims}
        # 只回传本次请求涉及的条目，不展开快照内全部内容。
        items: list[JsonValue] = [
            item.model_dump(mode="json", exclude={"source_refs", "evidence_coverage"})
            for item in snapshot.items
            if (item.claim_id, item.claim_revision) in keys
        ]
        return {
            "state": "available",
            "snapshot_ref": mastery_facts.ref("mastery_snapshot", snapshot.snapshot_id).model_dump(
                mode="json"
            ),
            "items": items,
        }
