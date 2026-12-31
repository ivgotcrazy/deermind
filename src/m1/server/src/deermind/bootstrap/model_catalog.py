"""业务步骤的唯一登记处。左侧标识供管理端使用，右侧调用位置只供装配层使用。"""

from dataclasses import dataclass
from typing import Literal
from uuid import UUID

from deermind.abstractions.ai.contracts import ModelProfile
from deermind.abstractions.events import Ref
from deermind.bootstrap.book_operation import EXTRACTION_LIMITS
from deermind.bootstrap.model_config import model_profile
from deermind.foundation.ai.routing import Route
from deermind.foundation.system.public.errors import RequestError
from pydantic import BaseModel, ConfigDict, Field, SecretStr


@dataclass(frozen=True)
class Step:
    scene: str
    key: str
    label: str
    calls: tuple[str, ...]
    image: bool = False


SCENES = {
    "pages": "教材解析",
    "items": "教材原题入库",
    "notebook": "错题本",
    "domain": "领域模型提炼",
    "anchors": "基准题建设",
    "supply": "选题与补题",
    "student": "学生交互",
    "evaluation": "学习评价",
    "materials": "资料与辅助分析",
}
STEPS = (
    Step("pages", "outline", "原页初读", ("book_outline",), True),
    Step("pages", "read", "页面复读", ("book_page_review",), True),
    Step("pages", "proof", "内容校对", ("book_page_proof",), True),
    Step("pages", "inventory", "原文清点", ("book_source_inventory",), True),
    Step("pages", "compare", "原文对照", ("book_source_compare",), True),
    Step("pages", "crop", "局部裁图复读", ("book_source_crops",), True),
    Step("items", "original", "读取原题", ("book_question_read",), True),
    Step("items", "review", "核对原题", ("book_question_check",), True),
    Step("notebook", "recognize", "识别原题", ("notebook_recognize",), True),
    Step("notebook", "solve", "原题独立求解", ("notebook_solve",), True),
    Step("notebook", "review", "原题判据核验", ("notebook_review",), True),
    Step("domain", "intent", "教学意图识别", ("book_section_intent",)),
    Step("domain", "knowledge", "知识提炼（KC）", ("book_section_kc",)),
    Step("domain", "application", "知识运用任务提炼", ("book_section_application",)),
    Step("domain", "merge_knowledge", "知识去重", ("book_kc_pair",)),
    Step("domain", "merge_application", "运用任务去重", ("book_application_pair",)),
    Step("domain", "understanding", "知识理解任务生成", ("book_kc_understanding",)),
    Step("domain", "use", "预期运用知识判断", ("book_teaching_use",)),
    Step("domain", "dependency", "任务前置依赖判断", ("book_prerequisite",)),
    Step("domain", "overlap", "理解要求重叠检查", ("book_understanding_overlap",)),
    Step("anchors", "types", "迁移类型适用性判断", ("anchor_types",)),
    Step("anchors", "counter", "迁移类型反向核查", ("anchor_counter",)),
    Step("anchors", "generate", "基准题生成", ("anchor_generate",)),
    Step("anchors", "solve", "独立解题", ("anchor_solve",)),
    Step("anchors", "review", "基准题复核", ("anchor_review",)),
    # 题库候选按批次编号，使用用途默认值。临时题的复核有固定步骤标识。
    Step("supply", "bank", "题库候选复核", ("check_supply",), True),
    Step("supply", "generate", "临时题生成", ("generate_supply",)),
    Step("supply", "solve", "临时题独立解题", ("solve_supply",)),
    Step("supply", "check", "临时题复核", ("check_supply@check_candidates",)),
    Step("student", "reply", "学生消息与作答反馈", ("student_conversation",), True),
    Step("student", "verify", "教学检查", ("student_conversation@verify_teaching",)),
    Step("student", "help", "检测求助后回复", ("student_conversation@post_detection_help",), True),
    Step("student", "follow", "评价后跟进", ("student_conversation@answer_mastery",)),
    Step("student", "greeting", "成长寄语", ("growth_greeting",)),
    Step("student", "summary", "活动摘要", ("student_conversation@activity_summary",)),
    Step("evaluation", "answer", "作答证据判读", ("interpret_submission",), True),
    Step("evaluation", "teaching", "教学证据判读", ("interpret_teaching",), True),
    Step("materials", "extract", "资料内容提取", ("material_extraction",), True),
    Step("materials", "intake", "领域资料分析", ("domain_intake_analysis",)),
    Step("materials", "match", "材料配题", ("book_item_match",)),
    Step("materials", "check", "配题核验", ("book_item_match_check",)),
    Step("materials", "assessment", "评价草稿分析", ("book_assessment",)),
    Step(
        "materials",
        "unit",
        "整单元教学分析",
        (
            "book_teaching",
            "book_unit_evidence",
            "book_unit_outline",
            "book_unit_draft",
            "book_unit_review",
            "book_unit_amend",
            "book_kc_catalog",
            "book_kc_judge",
            "book_task_judge",
            "book_unit_coverage",
        ),
    ),
)


def step_limit(step: Step) -> int | None:
    """检查页提示固定的业务限制。运行时仍以受理的工作预算为准。"""
    if step.scene == "domain":
        return EXTRACTION_LIMITS.get(step.calls[0], 65_536)
    if step.scene == "student":
        return 128 if step.key == "greeting" else 2048
    if step.scene == "materials":
        if step.key == "unit":
            return None  # 旧单元分析按作业决定预算。
        if step.key == "intake":
            return 3072
    return 8192


class Setting(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    name: str = Field(min_length=1, max_length=36, pattern=r"^[^\r\n]+$")
    enabled: bool = True


class Provider(Setting):
    adapter: Literal["openai_chat", "openai_responses", "zhipu_chat"]
    url: str = Field(max_length=180)
    generation: int = 1

    @property
    def protocol(self) -> Literal["openai_chat", "openai_responses"]:
        """智谱与 DeepSeek 共享 Chat 协议，各自绑定固定服务地址。"""
        return "openai_chat" if self.adapter == "zhipu_chat" else self.adapter


class ManagedModel(Setting):
    provider: str
    model: str = Field(pattern=r"^[a-zA-Z0-9_./:-]+$", max_length=96)
    image: bool
    thinking: Literal["disabled", "provider_default", "high"]
    output: int = Field(ge=1, le=65536)
    timeout: int = Field(ge=1, le=600)


class Catalog(BaseModel):
    providers: dict[str, Provider]
    models: dict[str, ManagedModel]
    assignments: dict[str, str]
    locked: list[str]


class ModelCommand(BaseModel):
    """修改指令携带上次读取的修订号，凭据只接受写入。"""

    model_config = ConfigDict(extra="forbid")
    request_id: UUID
    revision: int = Field(ge=1)
    action: Literal["provider", "model", "assign"]
    target: str | None = None
    provider: Provider | None = None
    model: ManagedModel | None = None
    credential: SecretStr | None = Field(default=None, max_length=512)
    assignments: dict[str, str] | None = None
    note: str = Field(default="", max_length=100)
    ticket: UUID | None = None


def initial_catalog() -> tuple[Catalog, str]:
    """首次沿用部署连接及已批准的默认模型，不制造额外供应商。"""
    profile = model_profile("default")
    provider = Provider(
        name=profile.connection_ref.id.title()
        if profile.adapter == "openai_responses"
        else "DeepSeek",
        adapter=profile.adapter,
        url=profile.base_url,
    )
    model = ManagedModel(
        name="DeepSeek Flash" if provider.adapter == "openai_chat" else profile.model,
        model=profile.model,
        provider="default",
        image=True,
        thinking=profile.thinking,
        output=65536,
        timeout=160,
    )
    return Catalog(
        providers={"default": provider},
        models={"default": model},
        assignments={"global": "default"},
        locked=["default"],
    ), profile.credential_ref


def model_routes(catalog: Catalog) -> dict[str, Route]:
    """检查所有直接引用和继承后的实际结果，整批拒绝无效分配。"""
    choices = catalog.assignments
    scopes = {"global", *SCENES, *(f"{s.scene}.{s.key}" for s in STEPS)}
    if not choices.get("global") or choices.keys() - scopes:
        raise RequestError(400, "invalid_assignment", "缺少全局默认或业务步骤已变化，请刷新。")
    for identity in choices.values():
        m = catalog.models.get(identity)
        if not m or not m.enabled or not catalog.providers[m.provider].enabled:
            raise RequestError(409, "model_in_use", "模型仍有分配或已停用，请先调整分配。")
    routes: dict[str, Route] = {}
    for step in STEPS:
        key = f"{step.scene}.{step.key}"
        source = next(x for x in (key, step.scene, "global") if x in choices)
        identity = choices[source]
        m = catalog.models[identity]
        p = catalog.providers[m.provider]
        if step.image and not m.image:
            raise RequestError(400, "image_required", f"{step.label}需要支持图片输入的模型。")
        profile = ModelProfile(
            connection_ref=Ref(owner="ai", type="connection", id=m.provider, version=1),
            profile_ref=Ref(owner="ai", type="profile", id=identity, version=1),
            adapter=p.protocol,
            base_url=p.url,
            credential_ref="managed",
            model=m.model,
            thinking=m.thinking,
            temperature=0 if m.thinking == "disabled" else None,
            timeout_seconds=m.timeout,
        )
        for call in step.calls:
            routes[call] = Route(step=key, source=source, profile=profile, output=m.output)
    return routes
