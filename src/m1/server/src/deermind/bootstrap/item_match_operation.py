"""使用既有教材模型运行时分批比对，模型调用和写入事务互相隔离。"""

from uuid import UUID

from deermind.abstractions.encoding import canonical_json
from deermind.abstractions.executions import RunInput
from deermind.foundation.ai.execution import Calls
from deermind.foundation.system.executions import store
from deermind.product.materials.item_match_check import (
    TargetCheckBatch,
    checked_assignments,
    target_check_prompt,
)
from deermind.product.materials.item_matching import (
    ItemMatchBatch,
    assignments,
    match_prompt,
    prepare_tasks,
    task_batches,
    verified_assignments,
)
from deermind.product.materials.matching_jobs import ItemMatching
from deermind.product.public.material_editions import ModelTask, TeachingModel
from deermind.spaces.domain.item_bank.public import BankItemView
from deermind.spaces.domain.public import BankTaskAssignment
from sqlalchemy import text
from temporalio import activity


def comparison_batches(
    item: BankItemView, tasks: list[ModelTask]
) -> list[tuple[BankItemView, list[ModelTask]]]:
    """大题按小问分组，并在每一组保留共享材料和本课程全部能力。"""
    units = item.content.units
    return [
        (
            item.model_copy(
                update={"content": item.content.model_copy(update={"units": units[i : i + 4]})}
            ),
            batch,
        )
        for i in range(0, len(units), 4)
        for batch in task_batches(prepare_tasks(tasks))
    ]


class MatchActivities:
    def __init__(self, matching: ItemMatching, calls: Calls) -> None:
        self.matching = matching
        self.calls = calls

    @activity.defn(name="material.item_match_prompts")
    async def prompts(self, body: str, review: bool = False) -> list[str]:
        run = RunInput.model_validate_json(body)
        async with self.matching.editions.engine.begin() as db:
            _, edition, item = await self.matching.inputs(db, run)
            assert isinstance(edition.teaching, TeachingModel)
            return [
                match_prompt(part.content, batch, review=review)
                for part, batch in comparison_batches(item, edition.teaching.tasks)
            ]

    @activity.defn(name="material.item_match_validate")
    async def validate(self, body: str, index: int, key: str) -> str:
        """在写入前核验本批。不完整的覆盖矩阵或无法定位的题面引文只修复本批。"""
        run = RunInput.model_validate_json(body)
        raw = canonical_json(await self.calls.candidate_content(run, UUID(key)))
        async with self.matching.editions.engine.begin() as db:
            _, edition, item = await self.matching.inputs(db, run)
            assert isinstance(edition.teaching, TeachingModel)
            part, batch = comparison_batches(item, edition.teaching.tasks)[index]
            try:
                valid = assignments(part, batch, ItemMatchBatch.model_validate_json(raw))
                return "matched" if valid else "empty"
            except ValueError as exc:
                return str(exc)[:600]

    async def candidates(
        self, run: RunInput, index: int, key: str
    ) -> tuple[BankItemView, list[ModelTask], list[BankTaskAssignment]]:
        raw = canonical_json(await self.calls.candidate_content(run, UUID(key)))
        async with self.matching.editions.engine.begin() as db:
            _, edition, item = await self.matching.inputs(db, run)
        assert isinstance(edition.teaching, TeachingModel)
        part, batch = comparison_batches(item, edition.teaching.tasks)[index]
        return part, batch, assignments(part, batch, ItemMatchBatch.model_validate_json(raw))

    @activity.defn(name="material.item_target_prompts")
    async def target_prompts(self, body: str, index: int, key: str) -> list[str]:
        part, batch, links = await self.candidates(RunInput.model_validate_json(body), index, key)
        return [
            target_check_prompt(part.content, batch, links[n : n + 3])
            for n in range(0, len(links), 3)
        ]

    async def read_check(self, run: RunInput, check_key: str) -> TargetCheckBatch:
        raw = canonical_json(await self.calls.candidate_content(run, UUID(check_key)))
        return TargetCheckBatch.model_validate_json(raw)

    @activity.defn(name="material.item_target_validate")
    async def target_validate(
        self, body: str, index: int, key: str, part_no: int, check_key: str
    ) -> str:
        run = RunInput.model_validate_json(body)
        item, batch, links = await self.candidates(run, index, key)
        try:
            checked_assignments(
                item,
                batch,
                links[part_no * 3 : (part_no + 1) * 3],
                await self.read_check(run, check_key),
            )
        except ValueError as exc:
            return str(exc)[:600]
        return "valid"

    @activity.defn(name="material.item_target_save")
    async def save_checked(self, body: str, keys: list[str], check_keys: list[list[str]]) -> None:
        run = RunInput.model_validate_json(body)
        # 提交成功而活动回执丢失时，重放不能再次读取已经关闭的工作。
        async with self.matching.editions.engine.begin() as db:
            work = await store.lock_owned(db, self.matching.registry, run.execution_id)
            if work.state == "completed":
                return
        matches: list[BankTaskAssignment] = []
        for index, (key, checks) in enumerate(zip(keys, check_keys, strict=True)):
            part, batch, links = await self.candidates(run, index, key)
            for start, check_key in zip(range(0, len(links), 3), checks, strict=True):
                matches.extend(
                    checked_assignments(
                        part, batch, links[start : start + 3], await self.read_check(run, check_key)
                    )
                )
        async with self.matching.editions.engine.begin() as db:
            await self.matching.apply(db, run, matches)

    @activity.defn(name="material.item_match_error")
    async def report_error(self, body: str, reason: str) -> None:
        run = RunInput.model_validate_json(body)
        async with self.matching.editions.engine.begin() as db:
            await store.active(db, self.matching.registry, run, "finish")
            await db.execute(
                text("UPDATE product.item_match_job SET error=:reason WHERE job_id=:job"),
                {"reason": reason[:600], "job": UUID(run.input_ref.id)},
            )

    @activity.defn(name="material.item_match_save")
    async def save(self, body: str, keys: list[str], reviews: list[str] | None = None) -> None:
        run = RunInput.model_validate_json(body)
        saved = [
            ItemMatchBatch.model_validate_json(
                canonical_json(await self.calls.candidate_content(run, UUID(key)))
            )
            for key in keys
        ]
        reviewed = [
            ItemMatchBatch.model_validate_json(
                canonical_json(await self.calls.candidate_content(run, UUID(key)))
            )
            if key
            else None
            for key in (reviews or [])
        ]
        async with self.matching.editions.engine.begin() as db:
            work = await store.lock_owned(db, self.matching.registry, run.execution_id)
            if work.state == "completed":
                return
            _, edition, item = await self.matching.inputs(db, run)
            assert isinstance(edition.teaching, TeachingModel)
            matches: list[BankTaskAssignment] = []
            for i, ((part, batch), output) in enumerate(
                zip(comparison_batches(item, edition.teaching.tasks), saved, strict=True)
            ):
                matches.extend(
                    verified_assignments(part, batch, output, reviewed[i])
                    if reviews is not None
                    else assignments(part, batch, output)
                )
            await self.matching.apply(db, run, matches)
