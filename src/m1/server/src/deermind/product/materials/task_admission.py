"""冻结任务的逐项教学判断。独立两轮都覆盖该标准时才认定依据齐全。"""

from collections import Counter
from uuid import UUID

from deermind.abstractions.events import FactModel
from deermind.product.materials.knowledge_admission import CheckResponse
from deermind.product.materials.teaching_reviews import pending_review
from deermind.product.materials.unit_teaching import UnitDraft, UnitPlan, UnitTask
from deermind.product.public.material_editions import (
    AdmissionAnswer,
    CapabilityTask,
    ReviewFinding,
    TaskAdmission,
    TaskCriterion,
    TaskDecision,
    TeachingModel,
    TeachingReview,
)


def criterion(code: str, title: str, question: str) -> TaskCriterion:
    group = {"D": "能力定义", "S": "教学范围", "E": "达标要求", "G": "任务粒度"}
    return TaskCriterion.model_validate(
        dict(code=code, group=group[code[0]], title=title, question=question)
    )


CRITERIA = [
    criterion("D1", "能力目标明确", "学生能对哪一类对象做什么，以达到什么结果？"),
    criterion("D2", "适用范围明确", "任务成立需要哪些条件？哪种相近情形超出这个任务？"),
    criterion("D3", "能力可跨题复用", "换一道表面情境不同的题，哪些核心表现与达标要求仍然适用？"),
    criterion("S1", "有直接教学依据", "教材在哪里示范、引导、归纳或明确要求学生展示这项能力？"),
    criterion(
        "S2",
        "教学目标与解题前提可区分",
        "哪项证据表明本单元在教或深化这项能力，而非仅在解题时用到？",
    ),
    criterion(
        "S3",
        "每项必备要求均有依据",
        "各条必备要求分别由哪些教学内容支持？例题的一种做法是否被误列为必需？",
    ),
    criterion("E1", "学生表现可观察", "学生交出什么答案、说明或作品，可以直接核对哪些表现？"),
    criterion(
        "E2", "每项要求确属必要", "逐项删去一个要求，学生仍有可能充分展示同一能力吗？举出判断依据。"
    ),
    criterion("E3", "整体达标边界可判", "怎样区分完整达标和部分完成？给出可区分的作答表现。"),
    criterion("G1", "同一能力合并", "与最接近的任务相比，是否只是换了题目、情境、数值或教材表述？"),
    criterion(
        "G2",
        "独立能力才拆分",
        "能否出现一项能力已展示而另一项尚未展示的表现？本任务是否混入独立目标？",
    ),
    criterion(
        "G3",
        "综合任务具有整体目标",
        "综合任务要求学生整合哪些能力，完成哪一个可独立判定的整体成果？",
    ),
]


class TaskResponse(FactModel):
    key: str
    checks: list[CheckResponse]


class TaskJudgments(FactModel):
    tasks: list[TaskResponse]


def schedule(drafts: list[UnitDraft]) -> list[tuple[int, list[UnitTask]]]:
    """每批至多两个任务，给两轮各自的十二条具体应答留足输出空间。"""
    return [
        (unit, draft.tasks[i : i + 2])
        for unit, draft in enumerate(drafts)
        for i in range(0, len(draft.tasks), 2)
    ]


def answers(
    batch: TaskJudgments, key: str, knowledge: bool, sources: dict[str, UUID]
) -> list[AdmissionAnswer]:
    rows = [r for r in batch.tasks if r.key == key]
    checks = rows[0].checks if len(rows) == 1 else []
    counts = Counter(r.code for r in checks)
    by_code = {r.code: r for r in checks}
    result: list[AdmissionAnswer] = []
    for criterion in CRITERIA:
        code = criterion.code
        check = by_code.get(code)
        ids = (
            list(dict.fromkeys(sources[s] for s in check.sources if s in sources)) if check else []
        )
        issue = ""
        if len(rows) != 1 or counts[code] != 1:
            issue = "该轮没有返回唯一的一条应答。"
        elif check and (not check.sources or any(s not in sources for s in check.sources)):
            issue = "该轮未提供完整且可定位的本单元教材出处。"
        elif check and not check.reason.strip():
            issue = "该轮未说明判断理由。"
        elif check and check.verdict == "na" and not (code == "G3" and knowledge):
            issue = "该轮答为「不适用」，但该标准对本任务适用。"
        reason = check.reason.strip() if check else ""
        if issue:
            reason = issue + (" 模型原答：" + reason if reason else "")
        result.append(
            AdmissionAnswer(
                code=code,
                verdict=check.verdict if check and not issue else "uncertain",
                reason=reason,
                node_ids=ids,
            )
        )
    return result


def finalize(
    edition: UUID,
    model: TeachingModel,
    drafts: list[UnitDraft],
    plans: list[UnitPlan],
    labels: dict[UUID, str],
    rounds: list[TaskJudgments],
) -> tuple[TaskAdmission, list[TeachingReview]]:
    batches = schedule(drafts)
    if len(rounds) != 2 * len(batches):
        raise ValueError("任务逐项提炼与独立复核轮次不完整。")
    decisions: dict[str, TaskDecision] = {}
    findings: list[TeachingReview] = []
    tasks = {t.key: t for t in model.tasks}
    for i, (unit, batch) in enumerate(batches):
        sources = {
            labels[n.node_id]: n.node_id for ns in plans[unit].chapters().values() for n in ns
        }
        for proposed in batch:
            task = tasks.get(proposed.key)
            if task is None:
                continue  # 配对知识已在知识入选阶段被排除。
            first, review = [
                answers(r, task.key, task.task_type == "knowledge", sources)
                for r in rounds[2 * i : 2 * i + 2]
            ]
            disputed = [
                a.code
                for a, b in zip(first, review, strict=True)
                if a.verdict != b.verdict or b.verdict not in {"pass", "na"}
            ]
            snapshot = CapabilityTask.model_validate(task.model_dump(exclude={"methods"}))
            decisions[task.key] = TaskDecision(
                task=snapshot, extraction=first, review=review, disputed_codes=disputed
            )
            if disputed:
                originals = list(
                    dict.fromkeys(
                        n for a in first + review if a.code in disputed for n in a.node_ids
                    )
                )
                review_item = pending_review(
                    edition,
                    ReviewFinding(
                        title=f"核对《{task.name}》的提炼依据",
                        detail="请对照两轮判断和教材出处，核实"
                        + "、".join(c.title for c in CRITERIA if c.code in disputed)
                        + "。",
                        kind="model",
                        node_ids=originals,
                        task_keys=[task.key],
                    ),
                )
                findings.append(review_item.model_copy(update={"task_criteria": disputed}))
    if set(decisions) != tasks.keys():
        raise ValueError("入选任务与本次提炼依据不一致。")
    return TaskAdmission(version=1, criteria=CRITERIA, decisions=list(decisions.values())), findings
