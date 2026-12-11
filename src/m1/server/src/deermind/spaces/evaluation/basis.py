"""按固定评价结果或源事件追溯证据及其原文。"""

from collections.abc import Awaitable, Callable, Sequence
from typing import Literal
from uuid import UUID

from deermind.abstractions.encoding import canonical_json
from deermind.abstractions.event_reading import EventFilter
from deermind.abstractions.events import Ref
from deermind.foundation.system.events.query import EventReader
from deermind.foundation.system.public.errors import RequestError
from deermind.spaces.evaluation import mastery_facts as facts
from deermind.spaces.evaluation.public import (
    BasisView,
    BeliefChange,
    BeliefView,
    EvidenceQuote,
    EvidenceSummary,
    EvidenceView,
    GoalDecision,
    ItemUseReview,
    SourceExcerpt,
)
from pydantic import JsonValue
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncConnection, AsyncEngine


def _missing() -> RequestError:
    return RequestError(404, "not_found", "找不到此学习空间内的评价依据。")


class EvaluationBasis:
    """按空间核对评价结果、原始证据与来源事件的关联。"""

    def __init__(
        self,
        engine: AsyncEngine,
        reader: EventReader,
        read_use_review: Callable[[AsyncConnection, Ref], Awaitable[dict[str, JsonValue] | None]],
    ) -> None:
        self.engine, self.reader = engine, reader
        self.read_use_review = read_use_review

    @staticmethod
    async def _page(
        db: AsyncConnection, scope: UUID, references: Sequence[UUID], after: UUID | None, limit: int
    ) -> tuple[list[EvidenceSummary], str | None]:
        rows = (
            await db.execute(
                text("""
            SELECT v.definition->>'title' AS task_title,e.claim_id,e.claim_revision,
                e.method_id,e.method_version,
                e.evidence_id,e.aspect_code,e.qualification,e.verdict,e.reason,e.source_refs,
                CAST(i.input->>'occurred_at' AS timestamptz) AS occurred_at,
                CASE WHEN i.source_kind='answer' AND i.input->>'round_ref' IS NOT NULL
                     THEN 'detection' ELSE i.source_kind END AS source_activity,
                i.trigger_event_id
            FROM evaluation.evidence e
            JOIN evaluation.claim_version v ON v.claim_id=e.claim_id AND v.revision=e.claim_revision
            LEFT JOIN evaluation.evaluation_input i
                ON i.scope_id=e.scope_id AND i.input_id=e.input_ref
            WHERE e.scope_id=:scope AND evidence_id=ANY(CAST(:refs AS uuid[]))
                AND (CAST(:after AS uuid) IS NULL OR evidence_id>:after)
            ORDER BY evidence_id LIMIT :limit
        """),
                {"scope": scope, "refs": list(references), "after": after, "limit": limit + 1},
            )
        ).all()
        items: list[EvidenceSummary] = []
        # 取前 limit 条；多查一条用于判断是否还有下一页。
        for row in rows[:limit]:
            # 来源事件引用去重，保留出现顺序。
            source_events = list(dict.fromkeys(UUID(ref["event_id"]) for ref in row.source_refs))
            items.append(
                EvidenceSummary(
                    task_title=row.task_title,
                    claim_id=row.claim_id,
                    claim_revision=row.claim_revision,
                    method_id=row.method_id,
                    method_version=row.method_version,
                    evidence_ref=facts.ref("evidence", row.evidence_id),
                    occurred_at=row.occurred_at,
                    source_activity=row.source_activity,
                    # 触发事件须出现在来源事件列表中，才作为可回查的计时事件。
                    timed_event_id=row.trigger_event_id
                    if row.trigger_event_id in source_events
                    else None,
                    aspect_code=row.aspect_code,
                    qualification=row.qualification,
                    verdict=row.verdict,
                    reason=row.reason,
                    source_event_refs=source_events,
                )
            )
        # 超出本条限说明还有下一页，返回末条标识作为翻页游标。
        return items, items[-1].evidence_ref.id if len(rows) > limit else None

    async def target(
        self,
        scope: UUID,
        identity: UUID,
        item: UUID,
        after: UUID | None,
        limit: int,
        method_id: UUID | None = None,
        method_version: int | None = None,
        aspect_code: str | None = None,
    ) -> BasisView:
        """按固定目标结果、目标项及可选方法与方面分页展开关联证据。"""
        async with self.engine.connect() as db:
            row = await db.scalar(
                text("""
                SELECT result FROM evaluation.goal_evaluation
                WHERE scope_id=:scope AND goal_evaluation_id=:id
            """),
                {"scope": scope, "id": identity},
            )
            # 目标评价记录不存在，返回 404。
            if row is None:
                raise _missing()
            result = GoalDecision.model_validate_json(canonical_json(row))
            chosen = next((entry for entry in result.items if entry.item_id == item), None)
            # 目标项不在该评价结果中，同样视为依据缺失。
            if chosen is None:
                raise _missing()
            # 沿 目标项 → 解法 → 方面 三层展开，收集全部佐证引用。
            references = [
                UUID(ref.id)
                for method in chosen.methods
                if method_id is None
                or (method.method_ref.object_id, method.method_ref.version)
                == (method_id, method_version)
                for aspect in method.aspects
                if aspect_code is None or aspect.aspect_code == aspect_code
                for ref in aspect.evidence_refs
            ]
            if method_id is None:
                references.extend(
                    UUID(ref.id)
                    for aspect in chosen.aspects
                    if aspect_code is None or aspect.aspect_code == aspect_code
                    for ref in aspect.evidence_refs
                )
            items, cursor = await self._page(db, scope, references, after, limit)
        return BasisView(
            view="target",
            basis_ref=facts.ref("goal_evaluation", identity),
            items=items,
            next_cursor=cursor,
        )

    async def evidence(
        self, scope: UUID, identity: UUID, origin: UUID | None, *, include_use_review: bool = False
    ) -> BasisView:
        """回读空间内单份证据，可将原文定位限制到所选来源事件。"""
        async with self.engine.connect() as db:
            record = (
                await db.execute(
                    text("""
                SELECT to_jsonb(e)-'source_event_id' AS body, i.input->'activity_ref' AS activity,
                       i.input->'task_instance_ref' AS instance,
                       i.input->'task_use_ref' AS task_use,
                       CAST(i.input->>'occurred_at' AS timestamptz) AS occurred_at
                FROM evaluation.evidence e LEFT JOIN evaluation.evaluation_input i
                  ON i.scope_id=e.scope_id AND i.input_id=e.input_ref
                WHERE e.scope_id=:scope AND e.evidence_id=:id
            """),
                    {"scope": scope, "id": identity},
                )
            ).one_or_none()
            change = await db.scalar(
                text("""
                SELECT to_jsonb(r) FROM (
                    SELECT update_kind,p_obs_before,p_obs_after,p_current_before,p_current_after,
                        parameter_ref,algorithm_ref FROM evaluation.belief_revision
                    WHERE scope_id=:scope AND evidence_ref=:id
                ) r
            """),
                {"scope": scope, "id": identity},
            )
            review = None
            if include_use_review and record is not None and record.instance:
                review = await self.read_use_review(db, Ref.model_validate(record.instance))
        # 佐证记录不存在，返回 404。
        if record is None:
            raise _missing()
        entry = facts.EvidenceRecord.model_validate_json(canonical_json(record.body))
        excerpt = None
        # 指定了来源事件时，回读该事件下与本佐证相关的原文片段。
        if origin:
            refs = [ref for ref in entry.source_refs if ref.event_id == origin]
            # 本佐证在该事件下没有可定位的片段，视为依据缺失。
            if not refs:
                raise _missing()
            source = await self.reader.read_facts("learning_space", scope, origin, refs=refs)
            parts = source.get("items")
            # 来源事实结构不完整，判读取失败。
            if not isinstance(parts, list):
                raise ValueError("Incomplete evidence source")
            excerpt = SourceExcerpt(
                event_id=origin,
                content=[
                    {key: value for key, value in content.items() if key != "method_conditions"}
                    if isinstance(content, dict)
                    else content
                    for item in parts
                    if isinstance(item, dict)
                    for content in [item["content"]]
                ],
            )
        return BasisView(
            view="evidence",
            basis_ref=facts.ref("evidence", identity),
            evidence=EvidenceView(
                use_review=ItemUseReview.model_validate(review) if review else None,
                evidence_id=entry.evidence_id,
                task_instance_ref=Ref.model_validate(record.instance) if record.instance else None,
                task_use_ref=Ref.model_validate(record.task_use) if record.task_use else None,
                activity_ref=Ref.model_validate(record.activity) if record.activity else None,
                occurred_at=record.occurred_at,
                aspect_code=entry.aspect_code,
                qualification=entry.qualification,
                verdict=entry.verdict,
                reason=entry.reason,
                reason_codes=entry.reason_codes,
                source_refs=entry.source_refs,
                source_spans=[
                    EvidenceQuote(ref=span.ref, quote=span.quote) for span in entry.source_spans
                ],
                # 有对应信念修订记录时才回填变更前后概率，否则留空。
                belief_change=BeliefChange.model_validate(change) if change is not None else None,
            ),
            source=excerpt,
        )

    async def reference_counts(self, scope: UUID, events: list[UUID]) -> dict[str, int]:
        """按空间统计各来源事件被评价证据引用的数量。"""
        async with self.engine.connect() as db:
            rows = await db.execute(
                text("""
                SELECT id,count(*) FROM unnest(CAST(:events AS uuid[])) id
                JOIN evaluation.evidence e ON e.scope_id=:scope
                  AND e.source_refs @> jsonb_build_array(jsonb_build_object('event_id',id::text))
                GROUP BY id
            """),
                {"scope": scope, "events": events},
            )
            return {str(row.id): row[1] for row in rows}

    async def update_details(self, scope: UUID, event: UUID) -> list[dict[str, JsonValue]]:
        """读取与来源事件关联的评价变化，目标变化按该次记录固定的前一版本比较。"""
        async with self.engine.connect() as db:
            rows = await db.scalars(
                text("""
                SELECT to_jsonb(r) FROM (
                    SELECT b.claim_id,b.claim_revision,method_id,method_version,aspect_code,
                        m.name AS standard_name,m.number AS standard_number,
                        update_kind,p_obs_before,p_obs_after,p_current_before,p_current_after,
                        algorithm_ref,parameter_ref FROM evaluation.belief_revision b
                    JOIN evaluation.claim c ON c.claim_id=b.claim_id
                    LEFT JOIN evaluation.assessment_model m ON m.model_id=c.model_id
                    WHERE b.scope_id=:scope AND b.source_event_id=:event
                    ORDER BY b.claim_id,method_id,aspect_code
                ) r
            """),
                {"scope": scope, "event": event},
            )
            changes = list(rows)
            if changes:
                return changes
            # 目标派生按该事件固定的前次结果比较，不使用今天的当前结果。
            goal = await db.scalar(
                text("""
                SELECT jsonb_build_object('kind','goal','before',p.result->>'attainment',
                    'after',g.result->>'attainment','readiness',g.result->>'readiness',
                    'standard_name',m.name,'standard_number',m.number)
                FROM evaluation.goal_evaluation g
                LEFT JOIN evaluation.goal_evaluation p ON p.scope_id=g.scope_id
                    AND p.goal_evaluation_id=g.previous_current_ref
                LEFT JOIN evaluation.claim c
                    ON c.claim_id=CAST(g.result->'items'->0->'claim_ref'->>'claim_id' AS uuid)
                LEFT JOIN evaluation.assessment_model m ON m.model_id=c.model_id
                WHERE g.scope_id=:scope AND g.source_event_id=:event
            """),
                {"scope": scope, "event": event},
            )
            return [goal] if goal else []

    async def from_event(
        self, scope: UUID, event: UUID, after: UUID | None, limit: int
    ) -> BasisView:
        """沿指定空间的源事件反查相关证据，支持分页。"""
        meta = await self.reader.query_metadata(
            "learning_space", scope, filters=EventFilter(event_id=event), limit=1
        )
        # 事件元数据不存在，返回 404。
        if not meta["items"]:
            raise _missing()
        async with self.engine.connect() as db:
            references = (
                await db.scalars(
                    text("""
                SELECT e.evidence_id FROM evaluation.evidence e
                WHERE e.scope_id=:scope AND e.source_refs @> CAST(:source AS jsonb)
                AND (CAST(:after AS uuid) IS NULL OR e.evidence_id>:after)
                ORDER BY e.evidence_id LIMIT :limit
            """),
                    {
                        "scope": scope,
                        "event": event,
                        "after": after,
                        "limit": limit + 1,
                        "source": canonical_json([{"event_id": str(event)}]),
                    },
                )
            ).all()
            items, cursor = await self._page(db, scope, references, after, limit)
        return BasisView(view="event", items=items, next_cursor=cursor)

    async def belief(
        self,
        scope: UUID,
        snapshot: UUID,
        claim: UUID,
        revision: int,
        method: UUID | None,
        version: int | None,
        aspect: str,
        after: UUID | None,
        limit: int,
    ) -> BasisView:
        """按快照、Claim 与固定方法版本读取所选方面的观测及其证据。"""
        async with self.engine.connect() as db:
            row = await db.scalar(
                text("""
                SELECT to_jsonb(s)-'source_event_id' FROM evaluation.mastery_snapshot s
                WHERE scope_id=:scope AND snapshot_id=:id
            """),
                {"scope": scope, "id": snapshot},
            )
            # 掌握快照不存在，返回 404。
            if row is None:
                raise _missing()
            pinned = facts.MasterySnapshot.model_validate_json(canonical_json(row))
            key = (claim, revision, method, version, aspect)
            item = next(
                (
                    item
                    for item in pinned.items
                    if (
                        item.claim_id,
                        item.claim_revision,
                        item.method_id,
                        item.method_version,
                        item.aspect_code,
                    )
                    == key
                ),
                None,
            )
            # 快照中找不到该主张/解法/方面组合，视为依据缺失。
            if item is None:
                raise _missing()
            items, cursor = await self._page(
                db, scope, [UUID(ref.id) for ref in item.evidence_coverage], after, limit
            )
        return BasisView(
            view="belief",
            basis_ref=facts.ref("mastery_snapshot", snapshot),
            belief=BeliefView(
                p_obs=item.p_obs,
                p_current=item.p_current,
                last_observed_at=item.last_observed_at,
                belief_revision_ref=item.belief_revision_ref,
                observation_status=item.observation_status,
                unknown_reasons=item.unknown_reasons,
            ),
            items=items,
            next_cursor=cursor,
        )

    async def processing(self, scope: UUID, trigger: UUID) -> BasisView:
        """读取指定触发事件在本空间的评价处理情况。"""
        async with self.engine.connect() as db:
            row = await db.scalar(
                text("""
                SELECT x.state FROM evaluation.evaluation_input i
                LEFT JOIN runtime.executions x ON x.scope_id=i.scope_id
                    AND x.acceptance_key=i.trigger_event_id::text
                WHERE i.scope_id=:scope AND i.trigger_event_id=:trigger
            """),
                {"scope": scope, "trigger": trigger},
            )
            # 执行记录已受理，或评价输入本身已登记，均视为该触发已被接收。
            accepted = row is not None or await db.scalar(
                text("""
                SELECT 1 FROM evaluation.evaluation_input
                WHERE scope_id=:scope AND trigger_event_id=:trigger
            """),
                {"scope": scope, "trigger": trigger},
            )
        state: Literal["not_found", "pending", "completed", "failed"] = "not_found"
        if accepted:
            # 已完成记 completed；失败与取消归为 failed；其余在途状态记 pending。
            state = (
                "completed"
                if row == "completed"
                else ("failed" if row in {"failed", "cancelled"} else "pending")
            )
        return BasisView(view="processing", processing=state)
