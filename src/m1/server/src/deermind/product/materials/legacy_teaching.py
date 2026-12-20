"""仅供已受理的整批提炼和旧单元草稿回放，避免新版教学关系进入旧输出工具。"""

from typing import Literal

from deermind.abstractions.events import FactModel
from deermind.abstractions.material_intake import JsonUUID
from deermind.product.materials.edition_proposals import TeachingReuse
from deermind.product.public.material_editions import (
    ModelKnowledge,
    ReviewFinding,
    normalize_requirements,
)
from deermind.product.public.materials import Name
from deermind.spaces.domain.public import CompletionRequirement, TaskAssessmentRequirements
from pydantic import Field, model_validator


class TeachingDependency(FactModel):
    """旧前置关系只要求理由。"""

    task_key: Name
    reason: Name


class CapabilityTask(FactModel):
    """保留 v12 的任务字段及默认值。"""

    key: Name
    name: Name
    task_type: Literal["knowledge", "composite"]
    knowledge_key: Name | None
    chapter_id: JsonUUID
    source_nodes: list[JsonUUID]
    description: str
    expected_output: str = ""
    completion_conditions: str = ""
    requirements: list[CompletionRequirement] = Field(default_factory=list[CompletionRequirement])
    assessment_requirements: TaskAssessmentRequirements | None = None
    insufficient_example: str = ""
    prerequisites: list[TeachingDependency] = Field(default_factory=list[TeachingDependency])
    reuse_nodes: list[JsonUUID] = Field(default_factory=list[JsonUUID])

    @model_validator(mode="before")
    @classmethod
    def numbered_conditions(cls, value: object) -> object:
        """按原合同把分条完成要求同步到文字字段。"""
        return normalize_requirements(value)


class PairedTeachingBatch(FactModel):
    """生成阶段直接返回缺失的配对键，由本次模型调用的修正额度处理。"""

    knowledge: list[ModelKnowledge]
    tasks: list[CapabilityTask]
    reuse: list[TeachingReuse] = Field(default_factory=list[TeachingReuse])
    gaps: list[ReviewFinding]

    @model_validator(mode="after")
    def check_pairs(self) -> "PairedTeachingBatch":
        concepts = {k.key for k in self.knowledge}
        paired = [t.knowledge_key for t in self.tasks if t.task_type == "knowledge"]
        missing = sorted(concepts.difference(paired))
        if missing or set(paired) != concepts or len(paired) != len(concepts):
            raise ValueError(
                f"本批知识与直接知识任务须一一对应。缺少任务的知识键：{missing}。"
                "若已有任务直接检验该知识，请校正其类型和知识键；逐项核对重复或多余的配对。"
            )
        if any(t.assessment_requirements is None for t in self.tasks):
            raise ValueError("每项任务须明确理解和迁移的评估要求；不启用的方面填 null。")
        return self
