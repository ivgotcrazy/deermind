"""学习目标的章节适用范围与评价方面条件校验。"""

from collections.abc import Callable, Mapping
from uuid import UUID, uuid4

from deermind.abstractions.events import Ref
from deermind.foundation.system.public.errors import Issue, RequestError
from deermind.product.public.chapter_associations import ChapterAssociationView
from deermind.product.public.learning_targets import (
    GoalItem,
    GoalItemDraft,
    MethodRequirement,
    TargetAspect,
    TargetAspectRef,
)
from deermind.spaces.evaluation.public import STANDARD_ASPECTS, AspectRule, ClaimView
from pydantic import JsonValue

type ConditionResolver = Callable[[AspectRule, dict[str, JsonValue]], dict[str, JsonValue]]
type MethodIdentity = tuple[UUID, int]


def allowed_methods(
    item: GoalItemDraft,
    claim: ClaimView,
    chapters: Mapping[UUID, ChapterAssociationView],
) -> dict[MethodIdentity, list[UUID]]:
    """保留方法与具体章节的对应关系，章节间采用不同方法可同时进入目标。"""
    allowed: dict[MethodIdentity, list[UUID]] = {}
    if len(set(item.chapter_refs)) != len(item.chapter_refs):
        raise RequestError(400, "invalid_reference", "目标章节不能重复。")
    for chapter in item.chapter_refs:
        found = chapters.get(chapter)
        if found is None or not found.active or found.task_ref != claim.definition.task_ref:
            # 章节未激活或其任务版本与本 Claim 不符。
            raise RequestError(
                409, "invalid_reference", "目标章节没有采用 Claim 对应的 Task 版本。"
            )
        for method in found.method_refs:
            allowed.setdefault((method.object_id, method.version), []).append(chapter)
    return allowed


def _method(
    method: MethodRequirement,
    claim: ClaimView,
    position: str,
    resolve: ConditionResolver,
) -> tuple[MethodRequirement, list[Issue]]:
    definition = next(
        (entry for entry in claim.definition.methods if entry.method_ref == method.method_ref), None
    )
    if definition is None:
        # 方法未被本 Claim 的任务定义直接采用。
        raise RequestError(409, "invalid_reference", "所选方法不属于该 Claim。")
    gaps: list[Issue] = []
    if not definition.criterion_ids:
        # 方法缺执行判据，记缺口但不阻断保存。
        gaps.append(Issue(code="missing_criteria", path=position, message="尚无执行判据。"))
    revised, missing = _aspects(method.aspects, definition.aspect_rules, claim, position, resolve)
    return method.model_copy(update={"aspects": revised}), [*gaps, *missing]


def _aspects(
    requirements: list[TargetAspect],
    rules: list[AspectRule],
    claim: ClaimView,
    position: str,
    resolve: ConditionResolver,
) -> tuple[list[TargetAspect], list[Issue]]:
    gaps: list[Issue] = []
    aspects = {item.code for item in claim.definition.aspects}
    selected = set[str]()
    revised: list[TargetAspect] = []
    for index, aspect in enumerate(requirements):
        identity = aspect.aspect_ref
        code = identity.aspect_code
        if identity.claim_ref != claim.claim_ref or code not in aspects or code in selected:
            # 方面须属于本 Claim 且不得重复。
            raise RequestError(409, "invalid_reference", "评价方面重复或不属于该 Claim 修订。")
        selected.add(code)
        rule = next((item for item in rules if item.aspect_code == code), None)
        conditions = aspect.condition_values
        if rule is None:
            if conditions:
                # 无规则支撑时不允许带条件值。
                raise RequestError(400, "invalid_condition", "没有方面规则时不能指定条件值。")
            gaps.append(
                Issue(
                    code="missing_aspect_rule",
                    path=f"{position}/aspects/{index}",
                    message="尚无本方面规则。",
                )
            )
        else:
            if code not in STANDARD_ASPECTS:
                # 非标准方面缺确定性处理依据，记缺口。
                gaps.append(
                    Issue(
                        code="unsupported_aspect",
                        path=f"{position}/aspects/{index}",
                        message="评价方面缺少确定性处理依据。",
                    )
                )
            try:
                conditions = resolve(rule, conditions)
            except ValueError as error:
                # 条件值未通过规则解析，转成 400 业务错误。
                raise RequestError(400, "invalid_condition", str(error)) from error
        revised.append(aspect.model_copy(update={"condition_values": conditions}))
    return revised, gaps


def prepare_item(
    item: GoalItemDraft,
    claim: ClaimView,
    chapters: Mapping[UUID, ChapterAssociationView],
    prior_item_ids: set[UUID],
    path: str,
    resolve: ConditionResolver,
) -> tuple[GoalItem, list[Issue], list[Ref]]:
    """针对固定 Claim 和章节校验目标项的方法与条件，返回规范化条目及可保留的缺口。"""
    if item.claim_ref != claim.claim_ref or (
        item.item_id is not None and item.item_id not in prior_item_ids
    ):
        # Claim 修订不符，或已有项不在本次保存范围内。
        raise RequestError(409, "invalid_reference", "目标项或 Claim 修订不属于本次保存范围。")
    allowed = allowed_methods(item, claim, chapters)
    if claim.definition.aspect_rules:
        if (
            item.methods
            or item.method_mode
            or item.task_ref not in (None, claim.definition.task_ref)
            or item.task_conditions.description.strip()
        ):
            raise RequestError(409, "invalid_reference", "所选任务与评估标准不一致。")
        rules = claim.definition.aspect_rules
        if item.aspects and (
            {a.aspect_ref.aspect_code for a in item.aspects} != {r.aspect_code for r in rules}
            or any(a.condition_values for a in item.aspects)
        ):
            raise RequestError(409, "invalid_reference", "选定任务后须采用该任务的全部评价要求。")
        selected = item.aspects or [
            TargetAspect(
                aspect_ref=TargetAspectRef(claim_ref=claim.claim_ref, aspect_code=r.aspect_code),
                condition_values={},
            )
            for r in rules
        ]
        aspects, gaps = _aspects(selected, rules, claim, path, resolve)
        saved = GoalItem(
            **item.model_dump(exclude={"item_id", "aspects", "task_ref"}),
            item_id=item.item_id or uuid4(),
            aspects=aspects,
            task_ref=claim.definition.task_ref,
        )
        return saved, gaps, [chapters[chapter].association_ref for chapter in item.chapter_refs]
    if item.aspects or item.task_ref is not None or item.method_mode is None:
        raise RequestError(409, "invalid_reference", "此版 Claim 采用方法判据。")
    identities = {
        (method.method_ref.object_id, method.method_ref.version) for method in item.methods
    }
    if len(identities) != len(item.methods) or (
        item.method_mode == "specified" and len(identities) > 1
    ):
        # 方法不得重复；指定模式只允许一种方法。
        raise RequestError(400, "invalid_reference", "指定方式需恰好一种方法，方法不能重复。")
    methods: list[MethodRequirement] = []
    gaps: list[Issue] = []
    for index, method in enumerate(item.methods):
        chapter_ids = set(method.chapter_refs)
        identity = (method.method_ref.object_id, method.method_ref.version)
        if len(chapter_ids) != len(method.chapter_refs) or not chapter_ids <= set(
            allowed.get(identity, [])
        ):
            # 章节不得重复，且必须是实际采用该方法的章节。
            raise RequestError(409, "invalid_reference", "方法只可关联实际采用该方法的章节。")
        revised, missing = _method(method, claim, f"{path}/methods/{index}", resolve)
        methods.append(revised)
        gaps.extend(missing)
    saved = GoalItem(
        item_id=item.item_id or uuid4(),
        title=item.title,
        claim_ref=claim.claim_ref,
        chapter_refs=item.chapter_refs,
        task_conditions=item.task_conditions,
        method_mode=item.method_mode,
        methods=methods,
    )
    return saved, gaps, [chapters[chapter].association_ref for chapter in item.chapter_refs]
