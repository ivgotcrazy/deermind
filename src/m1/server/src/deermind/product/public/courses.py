"""课程检查、版本发布和学习空间采用快照的公开合同。"""

from datetime import date, datetime
from decimal import Decimal
from typing import Annotated, Literal, Protocol
from uuid import UUID

from deermind.abstractions.event_reading import EventFilter
from deermind.abstractions.events import FactModel, Ref
from deermind.foundation.system.files.uploads import JsonUUID
from deermind.foundation.system.public.errors import Issue
from deermind.product.public.authentication import AccountView
from deermind.product.public.catalog import ActivityGuide
from deermind.product.public.chapter_associations import ChapterAssociationView
from deermind.product.public.learning_targets import GoalItem, TargetRef
from deermind.product.public.materials import RequestId, Revision
from deermind.spaces.domain.public import KnowledgeRef
from deermind.spaces.evaluation.public import GoalEvaluation, ItemDecision
from pydantic import BeforeValidator, Field, JsonValue


def _learning_day(value: object) -> object:
    """只转换 HTTP 日历日期，数字和日期时间仍由严格校验拒绝。"""
    if isinstance(value, str):
        day = date.fromisoformat(value)
        if day.isoformat() != value:
            raise ValueError("学习日期须为 YYYY-MM-DD。")
        return day
    return value


type LearningDay = Annotated[date, BeforeValidator(_learning_day)]

CHECK_COURSE = "product.check_course"
CONFIRM_COURSE = "product.confirm_course"
OPEN_SPACE = "product.open_learning_space"


class ChapterSelection(FactModel):
    chapter_id: JsonUUID
    revision: Revision
    content_refs: list[Ref]


# 教材、目标修订和章节一起构成检查输入，发布时须与应用基线复核。
class CourseCheckCommand(FactModel):
    request_id: RequestId
    textbook_id: JsonUUID
    target_ref: TargetRef
    expected_application_ref: Ref | None
    chapters: list[ChapterSelection] = Field(min_length=1)


class CourseConfirmCommand(FactModel):
    request_id: RequestId
    check_ref: Ref
    expected_application_ref: Ref | None


class ChapterSnapshot(FactModel):
    chapter_id: UUID
    revision: int
    title: str
    page_refs: list[Ref]
    content_refs: list[Ref]
    associations: list[ChapterAssociationView]


type Purpose = Literal[
    "reading", "explanation", "qa", "practice_feedback", "detection", "evaluation"
]


class PurposeCheck(FactModel):
    subject_ref: Ref
    purpose: Purpose
    status: Literal["ready", "limited", "blocked"]
    reasons: list[Issue]
    basis_refs: list[Ref]


# 缺口绑定目标项、方法版本及方面，供计算目标就绪状态时逐项回查。
class EvaluationGap(FactModel):
    item_id: UUID
    method_id: UUID | None = None
    method_version: int | None = None
    aspect_code: str
    reasons: list[str]


# 采用记录回读这份固定快照，后续修改教材或目标不会替换其中的引用。
class CourseSnapshot(FactModel):
    course_id: JsonUUID | None = None
    activity_guides: list[ActivityGuide] = Field(default_factory=list[ActivityGuide])
    extraction_id: JsonUUID | None = None
    textbook_title: str
    target_ref: TargetRef
    target_title: str
    chapters: list[ChapterSnapshot]
    activity_config_refs: list[Ref]
    readiness: list[PurposeCheck]
    items: list[GoalItem]
    evaluation_gaps: list[EvaluationGap]


class CourseCheckResult(FactModel):
    check_ref: Ref
    base_application_ref: Ref | None
    proposed_application: CourseSnapshot
    changes: list[Issue]
    readiness: list[PurposeCheck]
    can_apply: bool


class CourseCheckReceipt(FactModel):
    request_ref: UUID
    result: CourseCheckResult


class CourseApplyResult(FactModel):
    application_ref: Ref
    application_version: int
    changed: bool
    affected_spaces: list[UUID]


class CourseApplyReceipt(FactModel):
    request_ref: UUID
    result: CourseApplyResult


class CourseOption(FactModel):
    course_id: UUID
    course_name: str
    textbook_id: UUID
    textbook_title: str
    target_ref: TargetRef
    target_title: str
    application_ref: Ref
    application_version: int


class CourseOptions(FactModel):
    items: list[CourseOption]
    next_cursor: str | None


# 创建按学生选中的已发布应用版本核对；进入既有空间沿用其采用记录。
class CreateSpace(FactModel):
    request_id: RequestId
    action: Literal["create"]
    textbook_id: JsonUUID
    target_id: JsonUUID
    expected_application_ref: Ref


class EnterSpace(FactModel):
    request_id: RequestId
    action: Literal["enter"]
    space_id: JsonUUID


type SpaceCommand = Annotated[CreateSpace | EnterSpace, Field(discriminator="action")]


class SpaceRow(FactModel):
    space_id: UUID
    student_id: UUID
    student_name: str
    student_login: str | None = None
    last_studied_at: datetime | None = None
    textbook_id: UUID
    textbook_title: str
    target_id: UUID
    target_title: str
    target_revision: int
    application_ref: Ref
    application_version: int
    created_at: datetime


class SpaceList(FactModel):
    items: list[SpaceRow]
    next_cursor: str | None
    recent_space_id: UUID | None


# 应用引用标识课程发布版本，目标依据引用用于绑定对该空间的评价。
class AdoptionView(FactModel):
    adoption_ref: Ref
    application_ref: Ref
    application_version: int
    target_basis_ref: Ref
    snapshot: CourseSnapshot


class SpaceWorkspace(FactModel):
    space: SpaceRow
    adoption: AdoptionView
    study_methods: list[str] = Field(default_factory=list[str])


class SpaceOpenResult(SpaceWorkspace):
    created: bool
    entry_event_ref: UUID


class SpaceReceipt(FactModel):
    request_ref: UUID
    result: SpaceOpenResult


class ApplicationHead(FactModel):
    readiness: list[PurposeCheck] = Field(default_factory=list[PurposeCheck])
    application_ref: Ref | None
    application_version: int | None
    target_revision: int | None


class RetestSuggestion(FactModel):
    request_id: UUID
    goal_item_id: UUID
    aspect_code: str
    title: str


class GrowthDay(FactModel):
    day: date
    credited: bool
    roots: list[UUID]


class GrowthBadge(FactModel):
    badge: str
    category: Literal["days", "redo", "ability"]
    threshold: int
    count: int
    earned_at: datetime | None
    pending: bool


class ChallengeView(FactModel):
    day: date
    status: Literal["prepare", "empty", "ready", "doing", "done", "invalid"]
    challenge_ref: UUID | None = None
    topic: str | None = None
    activity_id: UUID | None = None


class LearningGrowth(FactModel):
    as_of: datetime
    day: date
    days: int
    today: bool
    month: str
    calendar: list[GrowthDay]
    badges: list[GrowthBadge]
    greeting: str | None = None
    challenge: ChallengeView | None = None


class ShowBadges(FactModel):
    request_id: RequestId
    badges: list[Annotated[str, Field(pattern=r"^(days|redo|ability)-(1|3|5|10|30)$")]] = Field(
        min_length=1, max_length=12
    )


class BadgeReceipt(FactModel):
    request_ref: UUID
    badges: list[str]


class DeferRetest(FactModel):
    request_id: RequestId
    reminder_id: JsonUUID
    day: LearningDay


class DeferredRetest(FactModel):
    request_ref: UUID
    deferred_on: date


class KnowledgeProgress(FactModel):
    """只引用本次目标结果中的任务，未测或资料不全时不发布均值。"""

    knowledge_ref: KnowledgeRef
    name: str
    item_ids: list[UUID]
    met_count: int
    selected_count: int
    mean: Decimal | None
    status: Literal[
        "met", "needs_strengthening", "untested", "partial", "unavailable", "pending", "failed"
    ]
    retest_item_ids: list[UUID]


# pending 表示当前依据尚无结果，evaluation_processing 单独反映评价执行进度。
class SpaceGoalView(FactModel):
    target_basis_ref: Ref
    target_title: str
    domain_id: UUID
    extraction_id: UUID | None
    calculated_at: datetime
    knowledge_groups: list[KnowledgeProgress]
    composite_item_ids: list[UUID]
    incomplete_item_ids: list[UUID]
    pending: bool
    current: GoalEvaluation | None
    previous_week: list[ItemDecision] | None = None
    evaluation_processing: Literal["pending", "failed"] | None = None
    retest: RetestSuggestion | None = None
    due_retests: list[RetestSuggestion] = Field(default_factory=list[RetestSuggestion])
    learning_day: date | None = None
    deferred_on: date | None = None


class SpaceChapterContent(FactModel):
    items: list[dict[str, JsonValue]]


class CourseCheckService(Protocol):
    """将目标、章节和活动配置固定为可回读的课程检查结果。"""

    async def head(self, textbook: UUID, target: UUID) -> ApplicationHead: ...

    async def check(self, principal: UUID, command: CourseCheckCommand) -> CourseCheckReceipt:
        """核对所选版本并保存阻断项，供确认发布时复核。"""
        ...


class CourseApplyService(Protocol):
    """根据已保存的课程检查发布课程版本。"""

    async def confirm(self, principal: UUID, command: CourseConfirmCommand) -> CourseApplyReceipt:
        """复核检查所依据的应用版本，重复的确认请求可读回原结果。"""
        ...


class LearningSpaceService(Protocol):
    """按学生空间的采用记录读取工作区、目标和课程内容。"""

    async def open(self, account: AccountView, command: SpaceCommand) -> SpaceReceipt:
        """创建或进入学生的课程空间并登记进入事实，相同请求重放原收据。"""
        ...

    async def options(
        self,
        account: AccountView,
        domain: UUID | None,
        cursor: str | None,
        limit: int,
    ) -> CourseOptions: ...

    async def list_spaces(
        self,
        account: AccountView,
        student: UUID | None,
        textbook: UUID | None,
        target: UUID | None,
        name: str,
        cursor: str | None,
        limit: int,
        *,
        keyword: str = "",
        space_id: UUID | None = None,
    ) -> SpaceList: ...
    async def current_adoption(self, account: AccountView, space_id: UUID) -> AdoptionView: ...
    async def workspace(self, account: AccountView, space_id: UUID) -> SpaceWorkspace:
        """刷新工作区视图，只有显式进入空间才登记进入事实。"""
        ...

    async def growth(
        self, account: AccountView, space_id: UUID, month: str | None
    ) -> LearningGrowth: ...

    async def show_badges(
        self, account: AccountView, space_id: UUID, command: ShowBadges
    ) -> BadgeReceipt: ...

    async def defer_retest(
        self, account: AccountView, space_id: UUID, command: DeferRetest
    ) -> DeferredRetest: ...

    async def current_goal(self, account: AccountView, space_id: UUID) -> SpaceGoalView:
        """返回当前采用的目标依据、已发布判断和在办评价状态。"""
        ...

    async def chapter_content(
        self,
        account: AccountView,
        scope: UUID,
        chapter: UUID,
    ) -> list[dict[str, JsonValue]]: ...

    async def list_events(
        self,
        scope: UUID,
        event_types: tuple[str, ...],
        after: int,
        upper: int | None,
        limit: int,
        *,
        filters: EventFilter | None = None,
        descending: bool = False,
        offset: int | None = None,
    ) -> dict[str, JsonValue]:
        """调用方先取得该空间的查询权限，续页传回首屏的事件上界。"""
        ...

    async def event_detail(self, scope: UUID, event: UUID) -> dict[str, JsonValue]:
        """从已获准查询的空间展开指定事件的公开业务字段。"""
        ...
