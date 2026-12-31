"""从空间的参与和首次达标记录读取日历、徽章。"""

from datetime import date, datetime
from uuid import UUID
from zoneinfo import ZoneInfo

from deermind.foundation.system.public.errors import RequestError
from deermind.product.public.courses import ChallengeView, GrowthBadge, GrowthDay, LearningGrowth
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncConnection

LEARNING_ZONE = ZoneInfo("Asia/Shanghai")


def month_start(month: str | None, day: date) -> date:
    if not month:
        return day.replace(day=1)
    try:
        return date.fromisoformat(month + "-01")
    except ValueError as error:
        raise RequestError(422, "invalid_month", "请选择有效的月份。") from error


async def badges(db: AsyncConnection, scope: UUID) -> list[GrowthBadge]:
    rows = await db.execute(
        text("""
        WITH capacity AS (
            SELECT count(DISTINCT i->'task_ref') AS total
            FROM product.learning_space s
            JOIN product.space_adoption a ON a.adoption_id=s.current_adoption_ref
            JOIN product.target_basis b ON b.basis_id=a.target_basis_ref
            CROSS JOIN LATERAL jsonb_array_elements(b.normalized_basis->'items') i
            WHERE s.space_id=:scope AND i#>>'{task_ref,object_id}' IS NOT NULL
        ), tiers(category,level) AS (VALUES
            ('days',1),('days',5),('days',10),('days',30),
            ('redo',1),('redo',3),('redo',5),('redo',10),
            ('ability',1),('ability',3),('ability',5),('ability',10)
        ), marks AS (
            SELECT category,position,stamp,max(position) OVER (PARTITION BY category) AS total
            FROM product.growth_milestones WHERE space_id=:scope
        )
        SELECT t.category,t.level,coalesce(max(m.total) OVER (PARTITION BY t.category),0) AS amount,
               m.stamp,n.badge IS NULL AS unseen
        FROM tiers t LEFT JOIN marks m ON m.category=t.category AND m.position=t.level
        LEFT JOIN product.badge_notice n ON n.space_id=:scope
            AND n.badge=t.category||'-'||t.level
        WHERE t.category!='ability' OR t.level<=(SELECT total FROM capacity) OR m.stamp IS NOT NULL
        ORDER BY t.category,t.level
    """),
        {"scope": scope},
    )
    result: list[GrowthBadge] = []
    for row in rows:
        amount = row.amount
        result.append(
            GrowthBadge(
                badge=f"{row.category}-{row.level}",
                category=row.category,
                threshold=row.level,
                count=amount,
                earned_at=row.stamp,
                pending=row.unseen and row.stamp is not None,
            )
        )
    return result


async def challenge(db: AsyncConnection, scope: UUID, day: date) -> ChallengeView | None:
    row = (
        (
            await db.execute(
                text("""
        SELECT day,status,challenge_ref,topic,activity_id,checked_at
        FROM product.challenge_summary WHERE scope_id=:scope AND day=:day
    """),
                {"scope": scope, "day": day},
            )
        )
        .mappings()
        .one_or_none()
    )
    if row is None or row["status"] == "empty":
        newer = await db.scalar(
            text("""
            SELECT EXISTS(SELECT 1 FROM product.participation
                WHERE space_id=:scope AND credited_at IS NOT NULL
                 AND (CAST(:stamp AS timestamptz) IS NULL OR last_at>:stamp))
        """),
            {"scope": scope, "stamp": row["checked_at"] if row else None},
        )
        if newer:
            return ChallengeView(day=day, status="prepare")
    if not row:
        return None
    return ChallengeView(
        day=row["day"],
        status=row["status"],
        challenge_ref=row["challenge_ref"],
        topic=row["topic"],
        activity_id=row["activity_id"],
    )


async def read(
    db: AsyncConnection, scope: UUID, now: datetime, month: str | None
) -> LearningGrowth:
    day = now.astimezone(LEARNING_ZONE).date()
    start = month_start(month, day)
    rows = await db.execute(
        text("""
        SELECT day,bool_or(credited_at IS NOT NULL) AS credited,
               array_agg(root_id ORDER BY last_at DESC,root_id) AS roots
        FROM product.participation WHERE space_id=:scope AND day>=:start
          AND day<CAST(:start AS date)+interval '1 month'
        GROUP BY day ORDER BY day
    """),
        {"scope": scope, "start": start},
    )
    calendar = [GrowthDay(day=r.day, credited=r.credited, roots=r.roots) for r in rows]
    milestones = await badges(db, scope)
    today = await db.scalar(
        text("""
        SELECT EXISTS (SELECT 1 FROM product.participation
          WHERE space_id=:scope AND day=:day AND credited_at IS NOT NULL)
    """),
        {"scope": scope, "day": day},
    )
    greeting = await db.scalar(
        text(
            "SELECT message FROM interaction.greeting WHERE space_id=:scope "
            "AND written_at>CAST(:now AS timestamptz) - interval '7 days'"
        ),
        {"scope": scope, "now": now},
    )
    return LearningGrowth(
        greeting=greeting,
        as_of=now,
        day=day,
        days=next(b.count for b in milestones if b.category == "days"),
        today=bool(today),
        month=start.isoformat()[:7],
        calendar=calendar,
        badges=milestones,
        challenge=await challenge(db, scope, day),
    )
