"""向其他模块提供已发布的评价结果及固定快照引用。"""

from collections.abc import Sequence
from uuid import UUID

from deermind.abstractions.events import Ref
from deermind.abstractions.executions import Execution
from deermind.abstractions.waits import Match, Publication, ResultKey
from deermind.foundation.system.waits.results import ResultPolicy, publication
from deermind.spaces.evaluation import mastery_facts
from deermind.spaces.evaluation.goal_results import GoalResults
from deermind.spaces.evaluation.public import STANDARD_ASPECTS, ClaimRef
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


async def answer_result(
    db: AsyncConnection,
    scope: UUID,
    adoption: UUID,
    submission: UUID,
    trigger: UUID,
    allowed: set[tuple[UUID, int]],
    aspects: list[str],
) -> tuple[dict[str, JsonValue], list[Ref]]:
    """仅按原提交的触发事件查正式发布。没有关联证据时不借用当前掌握快照。"""
    unavailable: tuple[dict[str, JsonValue], list[Ref]] = ({"state": "无法核实"}, [])
    row = (
        await db.execute(
            text("""
        SELECT i.input_id,c.outcome,c.event_id,x.state
        FROM evaluation.evaluation_input i
        LEFT JOIN evaluation.answer_completion c ON c.input_id=i.input_id
            AND c.submission_id=i.source_id AND c.scope_id=i.scope_id
        LEFT JOIN runtime.executions x ON x.scope_id=i.scope_id AND x.owner='evaluation'
            AND x.input_ref->>'id'=i.trigger_event_id::text
        WHERE i.scope_id=:scope AND i.source_id=:submission AND i.trigger_event_id=:trigger
            AND i.source_kind='answer' AND i.input#>>'{adoption_ref,id}'=:adoption
    """),
            dict(scope=scope, submission=submission, trigger=trigger, adoption=str(adoption)),
        )
    ).one_or_none()
    if not row:
        return unavailable
    if row.outcome == "failed" or row.state == "failed":
        return {"state": "评价失败"}, []
    if row.outcome == "invalid":
        return {"state": "未纳入评价"}, []
    saved = await find_result(db, scope, trigger)
    if saved is None and not row.outcome and row.state in (None, "accepted", "running", "waiting"):
        return {"state": "处理中"}, []
    if not saved or row.event_id != saved.event_id or row.outcome not in ("updated", "unchanged"):
        return unavailable
    snapshot = await db.scalar(
        text("""SELECT snapshot_id FROM evaluation.mastery_snapshot
        WHERE scope_id=:scope AND source_event_id=:event"""),
        dict(scope=scope, event=saved.event_id),
    )
    if (
        not snapshot
        or not saved.result_ref
        or saved.result_ref != mastery_facts.ref("mastery_snapshot", snapshot)
    ):
        return unavailable
    rows = (
        await db.execute(
            text("""
        SELECT e.claim_id,e.claim_revision,e.aspect_code,e.qualification,e.verdict,
            b.p_current_after,old.p_current_after AS prior
        FROM evaluation.evidence e
        LEFT JOIN evaluation.belief_revision b ON b.evidence_ref=e.evidence_id
            AND b.trigger_event_id=:trigger AND b.scope_id=e.scope_id
        LEFT JOIN evaluation.belief_revision old ON old.belief_revision_id=b.previous_revision_id
            AND (old.scope_id,old.claim_id,old.claim_revision,old.aspect_code)=
                (e.scope_id,e.claim_id,e.claim_revision,e.aspect_code)
            AND old.method_id IS NOT DISTINCT FROM e.method_id
            AND old.method_version IS NOT DISTINCT FROM e.method_version
            AND EXISTS (SELECT 1 FROM evaluation.evaluation_input p
                JOIN evaluation.mastery_snapshot s ON s.scope_id=p.scope_id
                 AND s.source_event_id=old.source_event_id
                WHERE p.scope_id=e.scope_id AND p.trigger_event_id=old.trigger_event_id
                AND p.input#>>'{adoption_ref,id}'=:adoption)
        WHERE e.scope_id=:scope AND e.input_ref=:input AND e.source_kind='answer'
          AND e.source_id=:submission AND e.source_event_id=:event
        ORDER BY e.aspect_code,e.evidence_id
    """),
            dict(
                scope=scope,
                input=row.input_id,
                trigger=trigger,
                submission=submission,
                event=saved.event_id,
                adoption=str(adoption),
            ),
        )
    ).all()
    evidence: list[JsonValue] = []
    for item in rows:
        if (item.claim_id, item.claim_revision) not in allowed or item.aspect_code not in aspects:
            continue
        detail: dict[str, JsonValue] = {
            "aspect": STANDARD_ASPECTS.get(item.aspect_code, item.aspect_code),
            "qualification": item.qualification,
            "verdict": item.verdict,
        }
        if item.p_current_after is not None:
            detail["probability"] = float(item.p_current_after)
            if item.prior is not None:
                detail["previous_probability"] = float(item.prior)
        evidence.append(detail)
    if not evidence:
        return unavailable
    return {"state": "已发布", "revision": row.outcome, "evidence": evidence}, [saved.result_ref]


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
