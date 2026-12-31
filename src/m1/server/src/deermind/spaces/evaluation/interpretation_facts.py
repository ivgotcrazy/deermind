"""评价解释和程序校验的持久记录。"""

from dataclasses import replace
from datetime import datetime
from typing import Literal
from uuid import UUID

from deermind.abstractions.encoding import canonical_json
from deermind.abstractions.events import (
    EventDraft,
    EventPayload,
    EventRegistration,
    FactModel,
    InlineContent,
    Ref,
    StoredEvent,
)
from deermind.foundation.system.projections.receipts import application
from deermind.spaces.evaluation.interpretation import CheckedEvidence, Interpretation
from pydantic import Field, JsonValue, model_validator
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncConnection

PREPARED = "EvaluationInterpretationPrepared"
TABLE = "evaluation.interpretation"


class QuestionState(FactModel):
    unit_key: str = Field(min_length=1)
    status: Literal["correct", "incorrect", "unanswered", "unknown"]


class ProgramGrade(FactModel):
    grade_ref: Ref
    feedback_event_ref: Ref
    submission_id: UUID
    units: list[QuestionState] = Field(min_length=1)

    @model_validator(mode="after")
    def verify(self) -> "ProgramGrade":
        if len({unit.unit_key for unit in self.units}) != len(self.units):
            raise ValueError("判题摘要的小问重复。")
        for ref, kind in ((self.grade_ref, "answer_feedback"), (self.feedback_event_ref, "event")):
            if (ref.owner, ref.type) != ("interaction", kind):
                raise ValueError("判题摘要的反馈引用错误。")
            UUID(ref.id)
        return self

    @classmethod
    def from_grade(cls, submission: UUID, grade: dict[str, JsonValue]) -> "ProgramGrade":
        return cls.model_validate_json(
            canonical_json(
                {
                    "grade_ref": {
                        "owner": "interaction",
                        "type": "answer_feedback",
                        "id": grade.get("feedback_id"),
                    },
                    "feedback_event_ref": {
                        "owner": "interaction",
                        "type": "event",
                        "id": grade.get("event_id"),
                    },
                    "submission_id": str(submission),
                    "units": grade.get("units"),
                }
            )
        )


# 程序核验后的解释与所用评价输入固定绑定，供掌握批次恢复读取。
class InterpretationRecord(FactModel):
    interpretation_id: UUID
    input_ref: UUID
    ai_call_ref: Ref | None
    contract_ref: Ref
    candidate: Interpretation | ProgramGrade
    validation: list[CheckedEvidence]
    created_at: datetime


class InterpretationPrepared(EventPayload):
    interpretation_ref: Ref
    evaluation_input_ref: Ref


def validate(draft: EventDraft, payload: EventPayload) -> None:
    """核对单份解释的身份、固定输入引用及所属事件。"""
    # 正文类型与记录基数须符合约定：恰好一条解释记录。
    if not isinstance(payload, InterpretationPrepared) or len(payload.records) != 1:
        raise ValueError("A prepared interpretation must carry exactly one record")
    item = payload.records[0]
    # 记录类型与内联正文不符，说明前置解码未完成。
    if item.record_type != TABLE or not isinstance(item.content, InlineContent):
        raise ValueError("The interpretation record must be decoded")
    record = InterpretationRecord.model_validate_json(canonical_json(item.content.value))
    program = isinstance(record.candidate, ProgramGrade)
    if (
        draft.schema_version != item.schema_version
        or program != (item.schema_version == 2)
        or program != (record.contract_ref.id == "submission_grade_v2")
        or (program and (record.ai_call_ref is not None or record.contract_ref.type != "rule"))
        or (not program and record.ai_call_ref is None and record.contract_ref.id != "M1-GRADE-02")
    ):
        raise ValueError("评价解释的合同与判题摘要不符。")
    # 主体、记录编号、解释标识与输入引用必须与事件身份逐项一致。
    if (
        payload.interpretation_ref != draft.owner_ref
        or item.record_id != draft.owner_ref.id
        or str(record.interpretation_id) != item.record_id
        or str(record.input_ref) != payload.evaluation_input_ref.id
    ):
        raise ValueError("The interpretation record does not match its event")


REGISTRATION = EventRegistration(
    PREPARED,
    1,
    "evaluation",
    "learning_space",
    InterpretationPrepared,
    validate,
    {(TABLE, 1): InterpretationRecord},
)


PROGRAM_REGISTRATION = replace(
    REGISTRATION, schema_version=2, record_models={(TABLE, 2): InterpretationRecord}
)


async def project(db: AsyncConnection, event: StoredEvent) -> None:
    """保存程序核验后的解释记录，供掌握更新按同一输入回读。"""
    async with application(db, TABLE, 1, event.draft.event_id) as needed:
        # 事件已投影过，重复应用直接返回。
        if not needed:
            return
        value = event.payload.records[0].content
        # 投影前正文仍须是已解码内联内容。
        if not isinstance(value, InlineContent):
            raise ValueError("The interpretation record is not decoded")
        await db.execute(
            text(
                "INSERT INTO evaluation.interpretation SELECT * FROM "
                "jsonb_populate_record(NULL::evaluation.interpretation, CAST(:body AS jsonb))"
            ),
            {"body": canonical_json({**value.value, "source_event_id": str(event.draft.event_id)})},
        )
