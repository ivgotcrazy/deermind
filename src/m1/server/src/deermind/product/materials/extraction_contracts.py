"""教材提炼各步的独立输出合同。短编号只在本次输入的范围内有效。"""

from typing import Literal

from deermind.abstractions.events import FactModel
from deermind.product.public.materials import Name
from pydantic import Field, StrictBool


class Intention(FactModel):
    description: str = Field(pattern=r"\S")
    basis: list[Literal["直接讲授", "专门示范", "引导发现", "明确训练", "建立联系"]] = Field(
        min_length=1
    )
    reason: str = Field(pattern=r"\S")
    source_nodes: list[str] = Field(min_length=1)


class SectionIntents(FactModel):
    intents: list[Intention]


class Reservation(FactModel):
    intent_ids: list[str]
    source_nodes: list[str]
    claim: str
    reason: str


class Extracted(FactModel):
    id: Name
    intent_ids: list[str] = Field(min_length=1)
    source_nodes: list[str] = Field(min_length=1)
    basis: str
    name: Name


class Concept(Extracted):
    meaning: str = Field(pattern=r"\S")
    conditions: str = Field(pattern=r"\S")


class SectionKnowledge(FactModel):
    reservations: list[Reservation]
    items: list[Concept]


class Result(FactModel):
    result: str = Field(pattern=r"\S")
    source_nodes: list[str] = Field(min_length=1)


class Requirement(Result):
    id: str = Field(pattern=r"^R[1-9][0-9]*$")
    necessity: str


class Application(Extracted):
    description: str = Field(pattern=r"\S")
    capability_requirements: list[Requirement] = Field(min_length=1)
    alternatives: str
    partial: str
    understanding_goal: str
    understanding_requirements: list[str]
    transfer_constraint: str


class SectionApplications(FactModel):
    reservations: list[Reservation]
    items: list[Application]


class KnowledgeMatch(FactModel):
    pair_id: str
    scope: Literal["相同", "甲更窄", "乙更窄", "互不包含", "不确定"]
    scope_reason: str
    core: Literal["一致", "不一致", "不确定", "不适用"]
    core_reason: str
    extra: Literal["有", "无", "不确定", "不适用"]
    extra_reason: str
    a_nodes: list[str]
    b_nodes: list[str]


class KnowledgeComparison(FactModel):
    results: list[KnowledgeMatch] = Field(min_length=1, max_length=1)


class MergedRequirement(FactModel):
    a_ids: list[str]
    b_ids: list[str]
    result: str


class ApplicationComparison(FactModel):
    accepts_original: StrictBool
    preserves_required: StrictBool
    requirements: list[MergedRequirement]
    a_target: str
    b_target: str
    a_nodes: list[str]
    b_nodes: list[str]
    conflict: Literal["有", "无", "不确定"]
    issue: str
    witness: str
    relation: Literal["相同", "甲更窄", "乙更窄", "不同", "不确定"]
    dedicated: Literal["是", "否", "不确定", "不适用"]
    extension: Literal["是", "否", "不确定", "不适用"]
    special_reason: str


class Understanding(FactModel):
    kc_id: str
    capability_requirements: list[Result]
    correction: str


class UnderstandingBatch(FactModel):
    items: list[Understanding]


class Action(FactModel):
    id: str
    action: str
    basis: Literal["任务指定", "教材示范或推荐"]
    requirement_ids: list[str]
    source_nodes: list[str]


class UseDecision(FactModel):
    kc_id: str
    action_ids: list[str]
    decision: Literal["关联", "不关联", "证据不足"]
    reason: str


class TeachingUses(FactModel):
    actions: list[Action]
    decisions: list[UseDecision]


class Step(FactModel):
    id: str
    action: str
    node_ids: list[str]
    taught: bool
    used: bool
    why: str


class Check(FactModel):
    candidate_id: str
    step_ids: list[str]
    match: Literal["一致", "对象不符", "行为不符", "范围不符", "无对应", "证据不足"]
    why: str


class Dependencies(FactModel):
    steps: list[Step]
    checks: list[Check]


class CoverageProof(FactModel):
    requirement_id: str
    candidate_requirement_id: str
    basis: str
    contradicted: StrictBool


class Overlap(FactModel):
    proofs: list[CoverageProof]
    candidate_id: str
    covered: list[str]
    uncovered: list[str]
    reason: str


class OverlapChecks(FactModel):
    checks: list[Overlap]
