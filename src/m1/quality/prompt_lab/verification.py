"""阶段 3B 第一节的可重复离线对照，原图和回执仅在进程内使用。"""

import json
from base64 import b64encode
from collections.abc import Sequence
from datetime import UTC, datetime
from hashlib import sha256
from io import BytesIO
from pathlib import Path
from typing import Any
from unittest.mock import AsyncMock, Mock
from uuid import UUID

from deermind.abstractions.ai.contracts import CallHandle, ExecutionConfig, PromptCallInput
from deermind.abstractions.encoding import canonical_json
from deermind.abstractions.events import Ref
from deermind.abstractions.executions import RunInput
from deermind.abstractions.hashing import digest
from deermind.abstractions.question import ResponseItem
from deermind.abstractions.task_supply import TaskSupplyRequested
from deermind.bootstrap import book_operation as book
from deermind.bootstrap import notebook_proof as proof
from deermind.bootstrap import recognition
from deermind.bootstrap import student_operation as student
from deermind.bootstrap import supply_operation as supply
from deermind.bootstrap.material_operation import anchor_input, material_config
from deermind.bootstrap.notebook_models import notebook_config, notebook_input
from deermind.bootstrap.question_images import student_material
from deermind.infrastructure.ai.agent import Purpose
from deermind.infrastructure.ai.execution import pin_content
from deermind.product.materials import anchors
from deermind.product.notebook.candidates import assemble
from deermind.product.notebook.public import LocalEdit, RecognitionCandidateRef, RecognizeImage
from deermind.product.notebook.recognition import (
    OriginalCandidate,
    OriginalRecognition,
    OriginalUnit,
)
from deermind.product.public.anchors import ROLES, AnchorAudit, Card, Finding, Part, Solve
from deermind.product.public.material_editions import (
    CapabilityRequirement,
    DraftAssessment,
    ModelTask,
    TeachingModel,
)
from deermind.spaces.domain.bank_queries import BankSupplyUnit
from deermind.spaces.domain.generated_tasks import (
    GeneratedQuestion,
    GeneratedQuestions,
    GeneratedUnit,
    IndependentAnswer,
    IndependentSolutions,
    QualityChecks,
    QuestionCheck,
    RequirementCheck,
    SolvedResponse,
    SolvedUnit,
)
from deermind.spaces.domain.item_bank.public import ProofAnswers
from deermind.spaces.domain.public import CardPicture, CardQuestion, QuestionCard, TaskRef
from deermind.spaces.domain.supply_generation import Basis
from deermind.spaces.interaction import greetings, memory_steps
from deermind.spaces.interaction.answer_feedback import AnswerContext, check_feedback
from deermind.spaces.interaction.grading import grade_items
from deermind.spaces.interaction.public import AnswerPart, ResponseAnswer
from deermind.spaces.interaction.reply_candidate import ReplyCandidate
from deermind.spaces.interaction.student_context import feedback_context
from PIL import Image
from pydantic import BaseModel, JsonValue
from pydantic_ai.exceptions import UnexpectedModelBehavior
from pydantic_ai.messages import UserContent

from .assembly import Offline, differences, library, prepare
from .transport import lab_profile

PAGES = {
    "005.jpg": "af39fbc15f1ee1cbf4387ce8362d8261f6b0c048159512eaf2ad37d56be5021e",
    "006.jpg": "7240391229e32c68eb92a24c925d5959bf5099993aef8e414ae13f64dd4f431b",
}
SEPARATOR = "\n本轮输入（JSON）\n"


def require(ok: bool, case: str) -> None:
    if not ok:
        raise ValueError("离线对照未通过 " + case)


def pictures(root: Path) -> list[bytes]:
    photos: list[bytes] = []
    for name, expected in PAGES.items():
        data = (root / name).read_bytes()
        require(sha256(data).hexdigest() == expected, name)
        # 两张真实页图缩略后只用于测试附件位置，不冒充真实学生笔迹。
        with Image.open(BytesIO(data)) as image:
            image.thumbnail((256, 360))
            buffer = BytesIO()
            image.save(buffer, format="JPEG")
            photos.append(buffer.getvalue())
    return photos


def run_for(purpose: Purpose) -> RunInput:
    return RunInput(
        execution_id=UUID(int=2),
        attempt_id=UUID(int=3),
        input_ref=Ref(owner="lab", type="section_one", id=str(UUID(int=4)), version=1),
        implementation_ref=purpose.contract_ref,
        ai_config_ref=None,
        deadline_at=datetime(2099, 1, 1, tzinfo=UTC),
    )


async def compare(
    records: dict[str, Any],
    name: str,
    config: ExecutionConfig,
    request: PromptCallInput,
    raw: str,
    *,
    step: anchors.Step | None = None,
    content: Sequence[UserContent] | None = None,
) -> BaseModel:
    """正式入口准备的请求与序列化后由 Lab 还原的请求分别跑 SDK，比较首次输出。"""
    binding = config.binding(request.purpose, request.step_key)
    if binding is None:
        raise ValueError(name)
    request = pin_content(request, content)
    expected = CallHandle(
        input=request.assemble(library().read(binding.prompt_ref, request.prompt_parts)),
        call_id=UUID(int=10),
        attempt_id=request.run.attempt_id,
        binding=binding,
        budget=config.budget,
        candidate_ref=None,
    )
    purpose, actual = prepare(
        ExecutionConfig.model_validate_json(config.model_dump_json()),
        PromptCallInput.model_validate_json(request.model_dump_json()),
        step,
    )
    left, right = Offline([raw]), Offline([raw])
    before = await left.replay(purpose, expected, content)
    after = await right.replay(purpose, actual, content)
    one, two = left.snapshot(expected, content), right.snapshot(actual, content)
    delta = differences(one, two)
    require(
        not delta and before == after and before.model_fields_set == after.model_fields_set,
        name + str(delta),
    )
    records[name] = dict(
        revision=config.revision,
        step=request.step_key,
        role=step.role if step else None,
        parts=request.prompt_parts,
        version=binding.prompt_ref.version,
        schema=binding.schema_ref.version,
        output_schema=digest(purpose.output.model_json_schema()),
        request=two,
        reference=digest(one),
        raw=digest(raw),
        fields=sorted(after.model_fields_set),
        requests=len(right.attempts),
        tools=right.tool_count,
        repairs=sum(bool(a["repair"]) for a in right.attempts),
        disposition="candidate",
        proposed_writes=0,
    )
    return after


async def anchors_check(records: dict[str, Any], config: ExecutionConfig) -> None:
    task = ModelTask(
        key="t",
        name="分数除以正整数",
        description="计算平均分后每份有多少张纸",
        chapter_id=UUID(int=5),
        source_nodes=[UUID(int=6)],
        task_type="knowledge_application",
        knowledge_key=None,
        capability_requirements=[CapabilityRequirement(id="R1", text="列式并算出每份的量")],
        assessment_requirements=DraftAssessment(understanding=None, transfer_constraint=None),
    )
    model = TeachingModel(knowledge=[], tasks=[task])
    card = Card(
        title="平均分纸",
        stem="把4/5张纸平均分给2人。",
        parts=[
            Part(
                prompt="每人分到多少张纸？",
                answer="2/5张",
                basis="私有判据：每份的量",
                solution="4/5÷2=2/5",
                responses=[ResponseItem(key="r1", kind="free")],
                answer_key={},
            )
        ],
    )
    solve = Solve(answers=["2/5张"], responses={"1": {"r1": "2/5张"}}, issue="")
    base = anchors.reconcile(model, [], [])
    require(anchors.next_step(model, [], base, role="A") is None, "A1 未确认参照")
    for role in ROLES:
        rows = base.copy()
        if role != "independent":
            # 构造已确认参照与适用分支，不在业务库签名或推断第一节一定适用。
            ref = rows[0].model_copy(
                update={"status": "accepted", "card": card, "blind": solve, "reviewer": "offline"}
            )
            rows[0] = ref.model_copy(update={"approval": anchors.approval_key(ref)})
            rows = [
                rows[0],
                *(r.model_copy(update={"applicability": "applicable"}) for r in rows[1:]),
            ]
        audit = AnchorAudit(
            change=None,
            issue="" if role == "independent" else "与独立题重复",
            findings=[
                Finding(code=c, verdict="pass", evidence="要求算出每份的量")
                for c in anchors.checks(task, role, card)
            ],
        )
        for seq, (purpose, result) in enumerate(
            zip(book.ANCHORS[:3], (card, solve, audit), strict=True), 1
        ):
            step = anchors.next_step(model, [], rows, role=role)
            if not step or step.purpose != purpose.name or step.role != role:
                raise ValueError("A1 业务步骤不符 " + role)
            request = anchor_input(run_for(purpose), step.purpose, step.role, step.prompt, str(seq))
            if seq == 2:
                require(
                    json.loads(step.prompt) == {**anchors.visible(card), "question_count": 1}
                    and "私有判据" not in step.prompt
                    and "2/5张" not in step.prompt,
                    "A2 盲解泄露",
                )
            name = step.purpose + "." + role
            parsed = await compare(
                records, name, config, request, result.model_dump_json(), step=step
            )
            rows = anchors.apply_step(model, rows, step, parsed.model_dump_json())
            records[name].update(disposition="adopt", proposed_writes=1)
            records[name]["next"] = next(r.status for r in rows if r.role == role)
        require(
            records["anchor_review." + role]["next"]
            == ("confirmation" if role == "independent" else "review"),
            "A1 人工确认或重复题复核",
        )

    # A3 使用同一任务和已签名参照。反查只收到 C，不给出初判意见。
    ref = base[0].model_copy(
        update={"status": "accepted", "card": card, "blind": solve, "reviewer": "offline"}
    )
    rows = [ref.model_copy(update={"approval": anchors.approval_key(ref)}), *base[1:]]
    for index, criteria in enumerate(("C3", "G2")):
        step = anchors.next_step(model, [], rows)
        assert step
        responses = [
            dict(
                role="C",
                decision="exclude",
                constraint="计算平均分后每份有多少张纸",
                criterion=criteria,
                reason="缺少可验证的简化步骤变化",
            )
        ]
        if not index:
            responses.extend(dict(role=r, decision="uncertain", reason="暂不能判断") for r in "AB")
        else:
            require(
                json.loads(step.prompt)["roles"] == ["C"] and "缺少可验证" not in step.prompt,
                "A3 反查泄露",
            )
        request = anchor_input(
            run_for(book.ANCHORS[3 + index]), step.purpose, step.role, step.prompt, str(index)
        )
        parsed = await compare(
            records,
            step.purpose,
            config,
            request,
            canonical_json({"choices": responses}),
            step=step,
        )
        rows = anchors.apply_step(model, rows, step, parsed.model_dump_json())
        records[step.purpose].update(disposition="adopt", proposed_writes=1, next=rows[3].status)
    require(rows[3].status == "excluded" and rows[1].status == "waiting", "A3 排除归属")


async def supply_check(records: dict[str, Any]) -> None:
    """用第一节同一计算材料构造各类传输，不把构造的适用性作为教学结论。"""
    config = supply.supply_config()
    if not config:
        raise ValueError("未启用供题配置")
    uid = UUID(int=42)
    ref = Ref(owner="domain", type="task", id=str(uid), version=1)
    req = TaskSupplyRequested(
        request_ref=ref,
        supply_input_ref=ref,
        domain_id=uid,
        course_id=uid,
        activity_ref=None,
        purpose="practice",
        task_ref=ref,
        allowed_method_refs=[],
        assessment_constraints_ref=ref,
        assessment_constraints=None,
        method_source_refs=[],
        exposure_refs=[],
        exposed_instances=[],
        count=1,
        records=[],
    )
    q = GeneratedQuestion(
        title="分纸",
        stem="把4/5张纸平均分给2人。",
        units=[
            GeneratedUnit(
                prompt="每人分到多少张？",
                responses=[ResponseItem(kind="free", key="r1")],
                answer="2/5",
                answer_basis="每人2/5张",
                answer_key={},
                solution="4/5÷2=2/5",
            )
        ],
    )
    proposed = GeneratedQuestions(questions=[q])
    answers = IndependentSolutions(
        results=[
            IndependentAnswer(
                question_number=1,
                solvable=True,
                units=[
                    SolvedUnit(
                        unit_key="1", responses=[SolvedResponse(response_key="r1", value="2/5")]
                    )
                ],
                reasoning="平均分成两份",
            )
        ]
    )
    unit = BankSupplyUnit(
        item_id=uid,
        item_version=1,
        unit_key="1",
        title=q.title,
        solution=q.method_body,
        statement=q.stem,
        prompt=q.units[0].prompt,
        card=q.card(),
        answer_basis=q.answer_basis,
        unit_bases={"1": q.answer_basis},
        generated_from=None,
    )
    for aspect in ("practice", "independent", "transfer", "understanding"):
        formal = aspect != "practice"
        claim = Ref(owner="evaluation", type="claim", id=str(uid), revision=1, path=aspect)
        fixed = (
            req.model_copy(update={"claim_aspects": [claim], "purpose": "assessment"})
            if formal
            else req
        )
        ref_card: JsonValue = {
            "stem": "把3/5张纸平均分成两份。",
            "questions": [{"prompt": "每份多少？"}],
        }
        basis = Basis(
            scope_id=uid,
            trigger_event_id=uid,
            requested=fixed,
            task=TaskRef(kind="task", object_id=uid, version=1),
            methods=[],
            existing=[],
            remaining=1,
            seen_statements=[],
            method_text=[],
            bank_units=[unit],
            task_text={
                "name": "分纸",
                "capability_requirements": [{"id": "R1", "text": "算出每份数量"}],
                "assessment_requirements": {
                    "understanding": {"requirements": [{"id": "U1", "text": "说明每份的含义"}]}
                },
            },
            anchor_refs=dict[str, JsonValue](independent=ref_card, A=ref_card)
            if aspect == "transfer"
            else dict[str, JsonValue](independent=ref_card)
            if aspect == "independent"
            else {},
        )
        checks = QualityChecks(
            checks=[
                QuestionCheck(
                    question_number=1,
                    judgment="pass" if not formal else "unknown",
                    reason="固定回放",
                    extra_required=False,
                    requirements=[
                        RequirementCheck(id=k, mandatory=False, bypassable=True, lines=[])
                        for k in sorted(basis.coverage_ids())
                    ],
                )
            ]
        )
        bank, _ = supply.bank_prompt(basis, 0)
        calls = [
            (
                supply.GENERATE,
                "generate_candidates",
                canonical_json(basis.question_context()),
                proposed.model_dump_json(),
            ),
            (
                supply.CHECK,
                "check_candidates",
                supply.review_prompt(basis, proposed, answers),
                checks.model_dump_json(),
            ),
        ]
        if aspect != "understanding":
            calls.append((supply.CHECK, "check_bank_0_0", bank, checks.model_dump_json()))
        if aspect == "practice":
            calls.append(
                (
                    supply.SOLVE,
                    "solve_candidates",
                    supply.blind_prompt(proposed),
                    answers.model_dump_json(),
                )
            )
        for purpose, step, prompt, raw in calls:
            request = supply.supply_input(run_for(purpose), purpose, step, "replay", prompt, [ref])
            name = step + "." + aspect
            await compare(records, name, config, request, raw)
            records[name].update(disposition="contract_only", proposed_writes=0)


def grading_sample(
    mixed: bool, answer: str
) -> tuple[QuestionCard, dict[str, JsonValue], list[AnswerPart]]:
    key = "q2" if mixed else "q1"
    questions = [
        CardQuestion(
            key=key, prompt="每人分到多少张？", responses=[ResponseItem(key="r1", kind="free")]
        )
    ]
    parts = [AnswerPart(unit_key=key, responses=[ResponseAnswer(key="r1", value=answer)])]
    conditions: dict[str, JsonValue] = {"unit_bases": {key: "每人得到2/5张纸。"}}
    if mixed:
        questions.insert(
            0,
            CardQuestion(
                key="q1",
                prompt="平均分为2份，对吗？",
                responses=[ResponseItem(key="r1", kind="boolean")],
            ),
        )
        parts.insert(0, AnswerPart(unit_key="q1", responses=[ResponseAnswer(key="r1", value=True)]))
        conditions["answer_key"] = {"q1": {"r1": True}}
        parts[1] = parts[1].model_copy(
            update={
                "image_ids": [UUID(int=7), UUID(int=8)],
                "image_targets": {UUID(int=n): ["r1"] for n in (7, 8)},
            }
        )
    return (
        QuestionCard(question_type="solution", stem="把4/5张纸平均分给2人。", questions=questions),
        conditions,
        parts,
    )


async def submission_input(
    card: QuestionCard,
    conditions: dict[str, JsonValue],
    parts: list[AnswerPart],
    photos: list[bytes],
) -> str:
    """只替换已提交附件的存储端口。引用、标签、取图和分流由正式函数计算。"""
    initial = grade_items(card, conditions, parts)
    ids = [img for part in parts for img in part.image_ids]
    source = Mock()
    source.registry.by_id = AsyncMock(
        side_effect=[
            Mock(
                category="fact",
                source_refs=[Ref(owner="interaction", type="answer_image", id=str(img))],
                media_type="image/jpeg",
            )
            for img in ids[: len(photos)]
        ]
        + [None]
    )
    source.files.read.side_effect = photos
    saved = AnswerContext(
        UUID(int=10),
        UUID(int=11),
        run_for(student.PURPOSE).input_ref,
        {
            "parts": [part.model_dump(mode="json") for part in parts],
            "program_results": [r.model_dump(mode="json") for r in initial.results],
            "grading_version": 2,
            "review_keys": list(initial.review_keys),
            "review_targets": [dict(target) for target in initial.targets],
            "attachments": [
                {"image_id": str(img), "file_ref": str(UUID(int=100 + n))}
                for n, img in enumerate(ids)
            ],
        },
        {**conditions, "question_card": card.model_dump(mode="json")},
        "section-one",
        UUID(int=12),
    )
    return await student_material(source, feedback_context(saved, {}))


async def students(
    records: dict[str, Any], config: ExecutionConfig, photos: list[bytes]
) -> dict[str, Any]:
    run = run_for(student.PURPOSE)
    chat = ReplyCandidate(
        intent="clarify", wording="你指的是哪道题？", topic="平均分"
    ).model_dump_json(exclude_unset=True)
    message = SEPARATOR + '{"text":"为什么这样分？"}'
    for name, header in (
        ("missing", {}),
        ("given", {"question": "把4/5张纸平均分给2人。"}),
        (
            "selected",
            {
                "readable_materials": [
                    {
                        "kind": "course",
                        "label": "分数除以整数",
                        "reference": {"owner": "domain", "type": "task", "id": "t"},
                    }
                ]
            },
        ),
        ("after_round", {"mode": "post_detection_help"}),
    ):
        _, request, content = student.reply_input(
            run,
            canonical_json({"mode": "conversation", **header}) + message,
            after_round=name == "after_round",
        )
        await compare(records, name, config, request, chat, content=content)
        if name == "selected":
            stripped = request.model_copy(update={"tool_grants": []})
            await compare(records, "no_tool", config, stripped, chat)
            binding = config.purpose_bindings[student.PURPOSE.name]
            high = binding.model_copy(update={"profile": lab_profile(binding.profile, "high")})
            await compare(
                records,
                "high",
                config.model_copy(update={"purpose_bindings": {student.PURPOSE.name: high}}),
                request,
                chat,
            )
    summary = memory_steps.SummaryMaterial(
        activity=run.input_ref,
        previous=None,
        covered_through=6,
        covered_refs=[
            Ref(owner="interaction", type="message", id=str(UUID(int=n))) for n in range(1, 7)
        ],
        older=[{"role": "student", "parts": ["为什么这样分？"]} for _ in range(6)],
        earlier_summary=None,
    )
    await compare(
        records,
        "summary",
        config,
        student.summary_input(run, summary.model_dump_json()),
        ReplyCandidate(
            intent="memory_summary", topic="平均分", wording="学生问每份是多少。"
        ).model_dump_json(exclude_unset=True),
    )
    for name in ("right", "wrong", "mixed", "swapped"):
        mixed = name in {"mixed", "swapped"}
        card, conditions, parts = grading_sample(mixed, "2/3" if name == "wrong" else "2/5")
        initial = grade_items(card, conditions, parts)
        body = await submission_input(
            card, conditions, parts, (photos if name == "mixed" else photos[::-1]) if mixed else []
        )
        _, req, content = student.reply_input(run, body)
        raw = canonical_json(
            dict(
                intent="feedback",
                topic="分数除法",
                wording="每人分到2/5张。",
                response_results=[
                    dict(
                        **initial.targets[0],
                        result="wrong" if name == "wrong" else "correct",
                        reason="4/5÷2=2/5",
                    )
                ],
            )
        )
        value = await compare(records, name, config, req, raw, content=content)
        if not isinstance(value, ReplyCandidate):
            raise ValueError(name)
        check_feedback(True, value)
        grade = grade_items(card, conditions, parts, value.response_results)
        records[name].update(grade=grade.judgement, disposition="adopt", proposed_writes=1)
        require(grade.judgement == ("not_met" if name == "wrong" else "met"), name)
    changes: dict[str, Any] = {}
    for a, b, key in (
        ("selected", "no_tool", "sdk.1.tools"),
        ("selected", "high", "sdk.1.thinking"),
        ("mixed", "swapped", "sdk.1.messages"),
    ):
        changed = differences(records[a]["request"], records[b]["request"])
        allowed = {
            "no_tool": {"agent.1.parameters", "input.tool_grants", "sdk.1.tools"},
            "high": {"agent.1.thinking", "binding", "sdk.1.reasoning_effort", "sdk.1.thinking"},
            "swapped": {"agent.1.messages", "input.media", "media", "sdk.1.messages"},
        }
        require(set(changed) == allowed[b], key + str(changed))
        if b == "swapped":
            require(records[a]["request"]["input"] != records[b]["request"]["input"], "M2 固定附件")
            require("media" in changed, "M2 附件清单")
        changes[b] = changed
    return changes


async def negative_controls(config: ExecutionConfig) -> dict[str, Any]:
    """同一待判项只变一处。记录拟采用和拒绝，不执行写入或替换学生语义。"""
    card, conditions, parts = grading_sample(False, "2/5")
    body = await submission_input(card, conditions, parts, [])
    _, req, _ = student.reply_input(run_for(student.PURPOSE), body)
    purpose, handle = prepare(config, req)
    entry = dict(unit_key="q1", response_key="r1", result="correct", reason="4/5÷2=2/5")
    raw: dict[str, Any] = dict(
        intent="feedback",
        topic="平均分",
        wording="每人分得2/5张。",
        response_results=[entry],
    )
    wrong = {**raw, "response_results": [dict(entry, response_key="other")]}
    controls: dict[str, Any] = {}
    cases: tuple[tuple[str, dict[str, Any]], ...] = (
        ("retired_declaration", {**raw, "external_help": None}),
        ("missing", {k: v for k, v in raw.items() if k != "response_results"}),
        ("empty", {**raw, "response_results": []}),
        ("duplicate", {**raw, "response_results": [entry, entry]}),
        ("wrong_key", wrong),
        ("repair_then_wrong_key", wrong),
    )
    for name, payload in cases:
        repair = True
        replies = [
            "{}" if name == "repair_then_wrong_key" else canonical_json(payload),
            canonical_json(payload),
        ]
        trace = Offline(replies)
        try:
            await trace.replay(purpose, handle)
        except UnexpectedModelBehavior:
            controls[name] = dict(
                disposition="reject",
                reason="首次解析或唯一修正未通过",
                fields=sorted(payload),
                requests=len(trace.attempts),
                repairs=sum(bool(a["repair"]) for a in trace.attempts),
                proposed_writes=0,
            )
            require(
                controls[name]["repairs"] == int(repair) and len(trace.attempts) == len(replies),
                name,
            )
        else:
            raise ValueError("未拦截错误候选 " + name)
    require(not greetings.fact_prompt(None), "无事实")
    controls["no_fact"] = dict(disposition="skip", requests=0, proposed_writes=0)
    return controls


async def notebook_check(records: dict[str, Any], photos: list[bytes]) -> None:
    """同一题面分别构造四种识别操作和可解、缺图、核验回执，不触发真实受理。"""
    db = AsyncMock()
    db.scalar.return_value = dict(
        providers={
            "default": dict(name="测试", adapter="openai_chat", url="https://api.deepseek.com")
        },
        models={
            "flash": dict(
                name="Flash",
                model="deepseek-flash",
                provider="default",
                image=True,
                thinking="disabled",
                output=5000,
                timeout=123,
            )
        },
        assignments={"global": "flash"},
        locked=[],
    )
    config = await notebook_config(db, (recognition.PURPOSE,))
    run = run_for(recognition.PURPOSE)
    source = OriginalCandidate(
        box=[0, 0, 1000, 1000],
        title="分纸",
        stem="",
        units=[
            OriginalUnit(
                prompt="4/5 ÷ 2", draw=False, responses=[ResponseItem(key="r1", kind="free")]
            )
        ],
        pictures=[],
        gaps=[],
        scope_decision="in_course",
        reason="分数除以整数",
    )
    batch = OriginalRecognition(candidates=[source], issues=[])
    first = RecognizeImage(request_id=UUID(int=8), image_id=UUID(int=9))
    saved = assemble(run.execution_id, first, None, batch, lambda _: "")[0]
    retry = first.model_copy(
        update={
            "replaces": RecognitionCandidateRef(candidate_id=saved.view.candidate_id, revision=1)
        }
    )
    edit = LocalEdit(field="prompt", unit_key="1", value="4/5 ÷ 3")
    for mode, cmd in (
        ("split", first),
        ("reread", retry),
        ("edit", retry.model_copy(update={"edits": [edit]})),
        ("supplement", retry.model_copy(update={"image_id": UUID(int=10)})),
    ):
        previous = saved if cmd.replaces else None
        prompt = recognition.recognition_prompt({"目录": ["分数除法（一）"]}, cmd, previous)
        request, content = notebook_input(
            run,
            recognition.PURPOSE,
            [prompt, b64encode(photos[int(mode == "supplement")]).decode()],
            recognition.recognition_parts(prompt),
        )
        require(
            request.prompt_parts == ["instructions", mode] and '"box"' not in prompt, "错题识别材料"
        )
        await compare(
            records, "recognize." + mode, config, request, batch.model_dump_json(), content=content
        )
    config = await proof.proof_config(db)
    card = saved.view.clean().card
    solved = ProofAnswers.model_validate(
        dict(
            units=[
                dict(
                    key="1",
                    answers=[dict(key="r1", value="2/5")],
                    solution="4/5÷2=2/5",
                    basis="等值分数均可",
                )
            ]
        )
    )
    for label, purpose, result in (
        ("solve", proof.SOLVE, solved.model_dump_json()),
        (
            "blocked",
            proof.SOLVE,
            canonical_json(
                {
                    "units": [
                        dict(
                            key="1",
                            answers=[],
                            solution="无法读图",
                            basis="配图缺失或不清：缺少原图",
                        )
                    ]
                }
            ),
        ),
        (
            "review",
            proof.REVIEW,
            canonical_json({"units": [dict(key="1", accepted=True, reason="4/5÷2=2/5")]}),
        ),
    ):
        images = [CardPicture(usage="required", jpeg=b64encode(p).decode()) for p in photos]
        unit = card.questions[0].model_copy(update={"pictures": images})
        question = card.model_copy(update={"questions": [unit]})
        if label == "blocked":
            question = card.model_copy(
                update={
                    "questions": [
                        card.questions[0].model_copy(update={"prompt": "看图写出每份是多少"})
                    ]
                }
            )
        material = proof.proof_input(question, solved if purpose == proof.REVIEW else None)
        request, content = notebook_input(run_for(purpose), purpose, material, ["instructions"])
        expected = [] if label == "blocked" else ["第1问图1", "第1问图2"]
        require(
            json.loads(request.prompt)["image_order"] == expected
            and len(content) == 1 + len(expected)
            and "jpeg" not in request.prompt,
            "净图次序",
        )
        require(("proposed" in request.prompt) == (purpose == proof.REVIEW), "错题求解材料")
        await compare(records, "notebook." + label, config, request, result, content=content)


async def verify(pages: Path, output: Path) -> int:
    photos = pictures(pages)
    config, student_config = material_config(), student.student_config()
    if not config or not student_config:
        raise ValueError("未启用本地模型配置")
    records: dict[str, Any] = {}
    await anchors_check(records, config)
    await supply_check(records)
    await notebook_check(records, photos)
    changes = await students(records, student_config, photos)
    for kind, phrases in greetings.FACTS.items():
        request = student.greeting_input(run_for(student.GREETING), greetings.fact_prompt(kind))
        result = await compare(
            records,
            "greeting." + kind,
            student.greeting_config(),
            request,
            canonical_json({"wording": phrases[0]}),
        )
        require(
            isinstance(result, greetings.Greeting)
            and greetings.supported(kind, result.wording)
            and not greetings.supported(kind, "你已经学完了全部内容"),
            kind,
        )
        records["greeting." + kind].update(disposition="adopt", proposed_writes=1)
    controls = await negative_controls(student_config)
    output.parent.mkdir(parents=True, exist_ok=True)
    report = dict(
        section="分数除法（一）",
        source="constructed",
        pages=PAGES,
        transport="mock",
        external_requests=0,
        records=records,
        changes=changes,
        controls=controls,
    )
    with output.open("x", encoding="utf8") as f:
        json.dump(report, f, ensure_ascii=False, indent=2, sort_keys=True)
    print(f"离线对照 {len(records)} 组，外发 0 次。{output}")
    return 0
