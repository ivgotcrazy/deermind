"""按教材任务生成四个角色的基准题。只接收本步骤允许的材料和完整的逐项结论。"""

import hashlib
import json
import re
from fractions import Fraction
from typing import Literal

from deermind.abstractions.encoding import canonical_json
from deermind.abstractions.events import FactModel
from deermind.abstractions.question import question_type
from deermind.foundation.system.public.errors import RequestError
from deermind.product.public.anchors import (
    ROLES,
    Anchor,
    AnchorAudit,
    Assessment,
    Card,
    Choice,
    Role,
    Solve,
)
from deermind.product.public.material_editions import ContentNode, ModelTask, TeachingModel
from deermind.spaces.domain.public import CardQuestion, QuestionCard
from deermind.spaces.domain.question_matching.public import answers_match, duplicate_keys
from pydantic import JsonValue


class Step(FactModel):
    task: str
    role: Role
    purpose: Literal[
        "anchor_generate", "anchor_solve", "anchor_review", "anchor_types", "anchor_counter"
    ]
    prompt: str


RULES = "QBS1-ABC1-review4"


def signature(value: object) -> str:
    return hashlib.sha256(canonical_json(value).encode()).hexdigest()


def approval_key(a: Anchor) -> str:
    """任务语义、完整题卡与本次复核共同确定管理员看过的内容。"""
    return signature(
        a.model_dump(
            mode="json",
            include={
                "task",
                "role",
                "fingerprint",
                "attempt",
                "initial",
                "counter",
                "card",
                "blind",
                "audit",
                "reason",
            },
        )
    )


def confirmed(a: Anchor) -> bool:
    return bool(
        a.requires_confirmation
        and a.reviewer
        and a.approval == approval_key(a)
        and (not a.reason.strip() or a.approval_note.strip())
    )


def context(
    model: TeachingModel, task: ModelTask, nodes: list[ContentNode], *, prompt: bool = False
) -> dict[str, object]:
    from deermind.product.materials.retrieval import passage

    keys = {task.knowledge_key, *(k.knowledge_key for k in task.related_knowledge)}
    refs = set(task.source_nodes + task.reuse_nodes)
    # 与教材版本回读顺序一致，输入枚举顺序不改变命题依据或确认签名。
    linked = sorted(
        (n for n in nodes if n.node_id in refs),
        key=lambda n: (n.parent_id.int if n.parent_id else -1, n.sibling_order, n.node_id),
    )
    excerpts = [(str(n.node_id), passage(n)) for n in linked]
    return dict(
        goal=task.description,
        requirements=[r.model_dump() for r in task.published_requirements()],
        scope=[(k.meaning, k.applicability) for k in model.knowledge if k.key in keys],
        sources=(
            [
                {"node": key, "text": body[:600], "truncated": len(body) > 600}
                for key, body in excerpts
            ]
            if prompt
            else [(key, body[:600]) for key, body in excerpts]
        ),
        **({} if prompt else {"rule": RULES}),
    )


def reconcile(model: TeachingModel, nodes: list[ContentNode], old: list[Anchor]) -> list[Anchor]:
    """只复用相同教学语义及参照。改目标保留旧卡重新审核，不复用旧判断。"""
    lookup = {(r.task, r.role): r for r in old}
    result: list[Anchor] = []
    for t in model.tasks:
        base = signature(context(model, t, nodes))
        anchor = lookup.get((t.key, "independent"))
        profile = t.assessment_requirements
        for role in ROLES:
            prior = lookup.get((t.key, role))
            fp = (
                base
                if role == "independent"
                else signature(
                    [
                        base,
                        role,
                        profile.transfer_constraint if profile else None,
                        visible(anchor.card)
                        if anchor and anchor.card and anchor.fingerprint == base
                        else None,
                    ]
                )
            )
            if (
                profile
                and prior
                and prior.status != "stale"
                and prior.fingerprint == fp
                and prior.requires_confirmation
                and (prior.status != "accepted" or confirmed(prior))
            ):
                result.append(prior)
                continue
            row = Anchor(
                task=t.key,
                role=role,
                fingerprint=fp,
                applicability=None if role == "independent" else "pending",
                requires_confirmation=True,
                card=prior.card if prior else None,
                blind=prior.blind if prior else None,
                attempt=(prior.attempt + 1) if prior and prior.card else 1,
            )
            if prior and prior.replacement_revision is not None and role != "independent":
                # 换套只换卡片和参照，不重新裁决已发布的类型。
                row = row.model_copy(
                    update={
                        "applicability": prior.applicability,
                        "replacement_revision": prior.replacement_revision,
                        "status": "excluded" if prior.applicability == "excluded" else "waiting",
                        "initial": prior.initial,
                        "counter": prior.counter,
                        "reason": prior.reason,
                        "reviewer": prior.reviewer,
                        "type_basis": prior.type_basis,
                        "card": None,
                        "blind": None,
                    }
                )
            if (
                not profile
                or not t.description.strip()
                or not t.capability_requirements
                or not t.source_nodes
            ):
                row = row.model_copy(
                    update={
                        "status": "stale",
                        "reason": "请补全任务目标、能力要求、评估要求和来源。",
                    }
                )
            result.append(row)
    return result


def public_card(card: Card) -> QuestionCard:
    """基准题的问键从 1 起，与发布时的题版一致。盲解只见完整公开投影。"""
    return QuestionCard(
        stem=card.stem,
        question_type=question_type({r.kind for p in card.parts for r in p.responses}),
        questions=[
            CardQuestion(key=str(i), prompt=p.prompt, responses=p.responses, draw=p.draw)
            for i, p in enumerate(card.parts, 1)
        ],
    )


def visible(card: Card) -> dict[str, object]:
    return public_card(card).model_dump(mode="json")


def blind_error(card: Card, blind: Solve) -> str:
    if blind.blocked:
        return "盲解受阻：" + blind.issue
    expected = {str(i): part.answer_key for i, part in enumerate(card.parts, 1)}
    if answers_match(public_card(card), expected, blind.responses):
        return ""
    for key, part in zip(expected, card.parts, strict=True):
        single = public_card(card.model_copy(update={"parts": [part]}))
        if not answers_match(single, {"1": expected[key]}, {"1": blind.responses.get(key, {})}):
            return f"第 {key} 问盲解作答项不完整或与客观答案不一致，请对照后修订。"
    return "盲解包含多余的小问，请重新盲解。"


def checks(t: ModelTask, role: Role, card: Card) -> list[str]:
    codes = [f"Q{i}" for i in range(1, 7)] + [f"B{i}" for i in range(1, 6)]
    codes.extend("要求" + r.id for r in t.capability_requirements)
    codes.extend(f"删问{i}" for i in range(1, len(card.parts) + 1))
    if role == "independent":
        return codes + ["S1", "S2", "S3", "S4"]
    return (
        codes
        + [f"G{i}" for i in range(1, 7)]
        + [f"类型{role}{i}" for i in range(1, {"A": 4, "B": 5, "C": 6}[role])]
    )


def next_step(
    model: TeachingModel,
    nodes: list[ContentNode],
    rows: list[Anchor],
    task: str | None = None,
    role: Role | None = None,
) -> Step | None:
    for t in model.tasks:
        if task and task != t.key:
            continue
        group = {r.role: r for r in rows if r.task == t.key}
        ref = group["independent"]
        ctx = context(model, t, nodes, prompt=True)
        for k in ROLES:
            a = group[k]
            if a.status != "waiting" or (role and role != k):
                continue
            if k != "independent":
                if ref.status != "accepted" or not ref.card or not confirmed(ref):
                    break
                ctx.update(
                    reference=visible(ref.card),
                    constraint=t.assessment_requirements.transfer_constraint
                    if t.assessment_requirements
                    else None,
                )
                first = [
                    s.role
                    for s in group.values()
                    if s.role != "independent"
                    and s.status == "waiting"
                    and not s.initial
                    and s.applicability != "applicable"
                ]
                reverse = [
                    s.role
                    for s in group.values()
                    if s.status == "waiting"
                    and s.applicability != "applicable"
                    and s.initial
                    and s.initial.decision == "exclude"
                    and not s.counter
                ]
                if first or reverse:
                    return Step(
                        task=t.key,
                        role=k,
                        purpose="anchor_types" if first else "anchor_counter",
                        prompt=canonical_json({**ctx, "roles": first or reverse}),
                    )
            if not a.card:
                if k != "independent":
                    choice = a.counter or a.initial
                    if choice and choice.decision == "try":
                        ctx["change"] = choice.reason
                return Step(
                    task=t.key,
                    role=k,
                    purpose="anchor_generate",
                    prompt=canonical_json({**ctx, "role": k, "avoid": a.reason}),
                )
            if not a.blind:
                return Step(
                    task=t.key,
                    role=k,
                    purpose="anchor_solve",
                    prompt=canonical_json({**visible(a.card), "question_count": len(a.card.parts)}),
                )
            if k != "independent":
                ctx["change_required_for_pass"] = {
                    "kind": CHANGE_KINDS[k],
                    "quote": "原样摘录仅在 card 学生题面中出现的新条件",
                    "test": "对照操作及改动前的答案",
                    "consequence": "改动后的答案和结论",
                }
            return Step(
                task=t.key,
                role=k,
                purpose="anchor_review",
                prompt=canonical_json(
                    {
                        **ctx,
                        "role": k,
                        "card": a.card.model_dump(),
                        "blind": a.blind.model_dump(),
                        "codes": checks(t, k, a.card),
                    }
                ),
            )
    return None


def wrong_arithmetic(value: str) -> bool:
    """仅校验独立的算式或数值比较，带变量和近似值交由逐项审核。"""
    for statement in re.split(r"[。；，、\n]", value):
        pair = re.fullmatch(
            r"([0-9]+(?:/[0-9]+)?)([<>＜＞])([0-9]+(?:/[0-9]+)?)",
            statement.replace(" ", "").strip(),
        )
        if pair:
            left, sign, right = pair.groups()
            try:
                a, b = Fraction(left), Fraction(right)
            except (ZeroDivisionError, ValueError):
                return True
            if not (a < b if sign in "<＜" else a > b):
                return True
    match = re.fullmatch(
        r"(\d+(?:/\d+)?)([×÷])(\d+(?:/\d+)?)=(\d+(?:/\d+)?)", value.replace(" ", "").rstrip("。")
    )
    if not match:
        return False
    x, op, y, z = match.groups()
    try:
        return (Fraction(x) * Fraction(y) if op == "×" else Fraction(x) / Fraction(y)) != Fraction(
            z
        )
    except (ZeroDivisionError, ValueError):
        return True


def card_blocker(card: Card) -> str:
    """文本基准卡没有附件通道，只拦确定错误和明确引用的缺失底图。"""
    if any(p.prompt.strip() in card.stem for p in card.parts):
        return "公共题干含重复设问"
    if any(wrong_arithmetic(v) for p in card.parts for v in (p.answer, p.solution)):
        return "参考算式不成立"
    for i, part in enumerate(card.parts, 1):
        if not part.draw and re.search(
            r"(?:^|[，。；、])(?:请|先|请先)?(?:自己|自行)?(?:画图|画一画|画出|画一个|画一张|涂一涂)",
            part.prompt,
        ):
            return f"第 {i} 问需要作图。请启用画图作答，或修订设问。"
    for text in [card.stem, *(p.prompt for p in card.parts)]:
        if re.search(
            r"(?:各有|附有|配有|已给出|在(?:所给|给出|下方|下面)的)(?:[一二三两\d]+[幅张个])?"
            r"(?:方格图|圆形图|底图|线段图|示意图)|!\[[^\]]*\]\(",
            text,
        ):
            return "题面引用了未附带的图。请补全可见条件，或明确要求学生自行画图。"
    return ""


CHANGE_KINDS = {"A": "representation", "B": "distractor", "C": "input_class"}


def scope_error(model: TeachingModel, task: ModelTask, card: Card) -> str:
    """仅对直接考查知识明确限定正数的数值除式提示冲突。"""
    scope = next((k.applicability for k in model.knowledge if k.key == task.knowledge_key), "")
    if "正数" not in scope:
        return ""
    number = r"[-−]?\s*\d+(?:\.\d+)?(?:/\d+)?"
    expr = rf"(?<![\d./])({number})\s*[）)]?\s*÷\s*[（(]?\s*({number})(?![\d./])"
    for s in [card.stem, *(p.prompt for p in card.parts)]:
        for match in re.finditer(expr, s):
            for name, value in zip(("被除数", "除数"), match.groups(), strict=True):
                if not re.search(rf"(?<!被){name}(?:为|是|须为)正数", scope):
                    continue
                try:
                    if Fraction(value.replace("−", "-").replace(" ", "")) > 0:
                        continue
                except (ZeroDivisionError, ValueError):
                    pass
                return f"请核对 {match[0].strip()}，知识适用条件要求{name}为正数。"
    return ""


def change_error(a: Anchor, ref: Anchor, audit: AnchorAudit) -> str:
    """变化必须来自本卡可见信息。核对逐字出处和实验结果，不用标题、答案或模型的角色标签作证。"""
    if a.role == "independent":
        return ""
    proof = audit.change
    if not proof or proof.kind != CHANGE_KINDS[a.role] or not a.card or not ref.card:
        return "未给出本类型的具体变化和对照试验，需复核。"

    def quoted(card: Card) -> bool:
        values = [card.stem]
        for part in card.parts:
            values.append(part.prompt)
            for response in part.responses:
                values.append(response.label)
                values.extend(o.text for o in response.options)
        return bool(proof.quote.strip()) and any(proof.quote.strip() in phrase for phrase in values)

    if not quoted(a.card) or quoted(ref.card):
        return "变化依据没有对应到新题独有的题面内容，请对照独立题检查。"
    if proof.test.strip() == proof.consequence.strip():
        return "缺少可核对的对照试验结果。"
    return ""


def exclusion_valid(choice: Choice, task: dict[str, JsonValue]) -> bool:
    """排除必须能定位到任务原文，不能拿参照题或其他类型的规则作证。"""
    limit = {"A": 3, "B": 4, "C": 5}[choice.role]
    if not choice.constraint or not re.fullmatch(
        rf"G[1-5]|{choice.role}[1-{limit}]", choice.criterion or ""
    ):
        return False
    fields = [task.get("goal"), task.get("constraint")]
    requirements = task.get("requirements")
    if isinstance(requirements, list):
        fields.extend(r.get("text") for r in requirements if isinstance(r, dict))
    return any(isinstance(text, str) and choice.constraint.strip() in text for text in fields)


def validate_result(prompt: str, result: Assessment | Solve | AnchorAudit | Card) -> None:
    """在第一次解析和业务提交两处共用，错误内容留给审核，结构错误才允许纠正。"""
    data = json.loads(prompt)
    if isinstance(result, Assessment):
        if sorted(c.role for c in result.choices) != sorted(data["roles"]):
            raise ValueError("迁移类型缺项或重复")
        for c in result.choices:
            if c.decision == "exclude" and not exclusion_valid(c, data):
                raise ValueError("排除须引用任务原文和同类型有效条款")
    elif isinstance(result, Solve):
        expected = {q["key"]: {r["key"] for r in q["responses"]} for q in data["questions"]}
        if result.blocked and (not result.issue.strip() or result.blocked.keys() - expected.keys()):
            raise ValueError("受阻须指明原问键和原因")
        if result.responses.keys() - expected.keys() or (
            not result.blocked and len(result.answers) != len(expected)
        ):
            raise ValueError("盲解须按问作答")
        for key, items in expected.items():
            blocked = result.blocked.get(key, [])
            if key in result.blocked and (not blocked or len(set(blocked)) != len(blocked)):
                raise ValueError("受阻项为空或重复")
            if set(result.responses.get(key, {})) | set(blocked) != items:
                raise ValueError("作答项遗漏或错配")
    elif isinstance(result, AnchorAudit):
        if sorted(f.code for f in result.findings) != sorted(data["codes"]):
            raise ValueError("审核编号应严格等于" + canonical_json(data["codes"]))
        if (
            data["role"] != "independent"
            and not result.change
            and not result.issue.strip()
            and all(f.verdict == "pass" for f in result.findings)
        ):
            raise ValueError("迁移通过必须有变化证据")


def apply_step(model: TeachingModel, rows: list[Anchor], step: Step, raw: str) -> list[Anchor]:
    """无效响应抛错交给格式修复机制，不把请求失败或输出缺项记作排除。"""
    group = {r.role: r for r in rows if r.task == step.task}
    t = next(t for t in model.tasks if t.key == step.task)
    a = group[step.role]
    if step.purpose in {"anchor_types", "anchor_counter"}:
        assessment = Assessment.model_validate_json(raw)
        validate_result(step.prompt, assessment)
        for c in assessment.choices:
            row = group[c.role]
            reverse = step.purpose == "anchor_counter"
            row = row.model_copy(update={"counter" if reverse else "initial": c})
            if reverse and c.decision == "exclude":
                if (
                    not row.initial
                    or row.initial.role != c.role
                    or row.initial.decision != "exclude"
                    or not exclusion_valid(row.initial, json.loads(step.prompt))
                ):
                    raise ValueError("缺少同类型有效初判")
                row = row.model_copy(
                    update={
                        "status": "excluded",
                        "applicability": "excluded",
                        "reason": c.reason,
                        "card": None,
                        "blind": None,
                    }
                )
            group[c.role] = row
    elif step.purpose == "anchor_generate":
        card = Card.model_validate_json(raw)
        blocker = card_blocker(card) or scope_error(model, t, card)
        group[a.role] = a.model_copy(
            update={"card": card, "status": "review", "reason": blocker}
            if blocker
            else {"card": card}
        )
    elif step.purpose == "anchor_solve":
        solved = Solve.model_validate_json(raw)
        assert a.card
        validate_result(step.prompt, solved)
        mismatch = blind_error(a.card, solved)
        group[a.role] = a.model_copy(
            update={"blind": solved, "status": "review", "reason": mismatch}
            if mismatch
            else {"blind": solved}
        )
    else:
        assert a.card and a.blind
        audit = AnchorAudit.model_validate_json(raw)
        validate_result(step.prompt, audit)
        failed = [f for f in audit.findings if f.verdict == "fail"]
        uncertain = [f for f in audit.findings if f.verdict == "uncertain"]
        blocker = (
            blind_error(a.card, a.blind) or card_blocker(a.card) or scope_error(model, t, a.card)
        )
        if len(a.blind.answers) != len(a.card.parts):
            blocker = blocker or "逐问盲解不完整，请修订后重新盲解。"
        reason = audit.issue.strip() or a.blind.issue.strip()
        if not reason and (failed or uncertain):
            reason = (failed or uncertain)[0].evidence
        if any(
            x.role != a.role
            and x.status == "accepted"
            and x.card
            and duplicate_keys(public_card(x.card)) & duplicate_keys(public_card(a.card))
            for x in group.values()
        ):
            blocker = "题干和设问与已有基准完全重复，必须改变指定类型的条件。"
        reason = blocker or reason
        if not reason and a.role != "independent" and not audit.change:
            raise ValueError(
                "通过的迁移题必须填写 change 对象，参照 change_required_for_pass 的字段逐项填写，"
                "缺少变化应判 G4 fail。"
            )
        blocker = blocker or change_error(a, group["independent"], audit)
        reason = blocker or reason
        status = "review" if blocker else "confirmation"
        group[a.role] = a.model_copy(update={"audit": audit, "status": status, "reason": reason})
    return [group[r.role] if r.task == step.task else r for r in rows]


def decisions(rows: list[Anchor], keys: list[str]) -> dict[str, bool]:
    result: dict[str, bool] = {}
    if len(rows) != 4 * len(keys) or {(r.task, r.role) for r in rows} != {
        (k, r) for k in keys for r in ROLES
    }:
        raise RequestError(409, "anchors_required", "请为每项任务核对独立和三种迁移基准。")
    for k in keys:
        used: set[str] = set()
        for a in (x for x in rows if x.task == k):
            if (
                a.role != "independent"
                and a.status == "accepted"
                and a.applicability != "applicable"
            ):
                raise RequestError(409, "anchors_required", "请先确认该迁移类型适用。")
            if (
                a.status == "excluded"
                and a.applicability == "excluded"
                and a.role != "independent"
                and (a.replacement_revision is not None or a.reason.strip())
                and (
                    a.replacement_revision is not None
                    or (a.reviewer and a.type_basis)
                    or (
                        a.initial
                        and a.initial.decision == "exclude"
                        and a.counter
                        and a.counter.decision == "exclude"
                    )
                )
            ):
                continue
            if (
                a.status != "accepted"
                or not a.card
                or card_blocker(a.card)
                or not a.blind
                or blind_error(a.card, a.blind)
                or not a.audit
                or not a.audit.findings
                or not confirmed(a)
            ):
                raise RequestError(409, "anchors_required", f"{k} · {a.role} 尚未核验通过。")
            fingerprints = duplicate_keys(public_card(a.card))
            if fingerprints & used:
                raise RequestError(409, "duplicate_anchor", "同一张卡不能兼任多个基准角色。")
            used.update(fingerprints)
        result[k] = any(
            a.task == k and a.role != "independent" and a.status == "accepted" for a in rows
        )
    return result
