"""把各 Operation 的固定提示词引用映射到所属包内的资源。"""

from deermind.bootstrap.book_operation import (
    ANCHORS,
    ASSESS_V8,
    CHECK_QUESTION,
    EXTRACTION_PURPOSES,
    ITEM_MATCH,
    ITEM_MATCH_CHECK,
    KC_CATALOG,
    KC_JUDGE,
    OUTLINE,
    PAGE_PROOF,
    PAGE_REVIEW,
    READ_QUESTION,
    SOURCE_COMPARE,
    SOURCE_CROPS,
    SOURCE_INVENTORY,
    TASK_JUDGE,
    UNIT_AMEND,
    UNIT_COVERAGE,
    UNIT_DRAFT,
    UNIT_EVIDENCE,
    UNIT_OUTLINE,
    UNIT_REVIEW,
)
from deermind.bootstrap.book_operation import TEACHING as BOOK_TEACHING
from deermind.bootstrap.domain_operation import PURPOSE as ANALYSIS
from deermind.bootstrap.evaluation_operation import PURPOSE as SUBMISSION
from deermind.bootstrap.evaluation_operation import TEACHING
from deermind.bootstrap.material_operation import PURPOSE as EXTRACTION
from deermind.bootstrap.notebook_proof import REVIEW as NOTEBOOK_REVIEW
from deermind.bootstrap.notebook_proof import SOLVE as NOTEBOOK_SOLVE
from deermind.bootstrap.recognition import PURPOSE as RECOGNITION
from deermind.bootstrap.student_operation import GREETING
from deermind.bootstrap.student_operation import PURPOSE as CONVERSATION
from deermind.bootstrap.supply_operation import CHECK, GENERATE, SOLVE
from deermind.foundation.ai.prompts import PromptLibrary, PromptSource


def prompt_sources() -> list[PromptSource]:
    """登记用途允许读取的提示词来源和片段，供固定版本的工作恢复。"""
    return [
        PromptSource("deermind.spaces.interaction", GREETING.prompt_ref),
        PromptSource(
            "deermind.product.notebook",
            RECOGNITION.prompt_ref,
            parts=("instructions", "split", "reread", "edit", "supplement"),
            paragraphs_from=2,
        ),
        PromptSource("deermind.spaces.domain.item_bank", NOTEBOOK_SOLVE.prompt_ref),
        PromptSource("deermind.spaces.domain.item_bank", NOTEBOOK_REVIEW.prompt_ref),
        *(
            PromptSource(
                "deermind.product.materials",
                p.prompt_ref,
                parts=("instructions", "independent", "A", "B", "C")
                if p.name in {"anchor_generate", "anchor_review"}
                else ("instructions",),
                paragraphs_from=1,
            )
            for p in ANCHORS
        ),
        *(PromptSource("deermind.product.materials", p.prompt_ref) for p in EXTRACTION_PURPOSES),
        PromptSource("deermind.product.materials", EXTRACTION.prompt_ref),
        PromptSource("deermind.product.materials", OUTLINE.prompt_ref),
        PromptSource("deermind.product.materials", READ_QUESTION.prompt_ref),
        PromptSource("deermind.product.materials", CHECK_QUESTION.prompt_ref),
        PromptSource("deermind.product.materials", PAGE_REVIEW.prompt_ref),
        PromptSource("deermind.product.materials", PAGE_PROOF.prompt_ref),
        PromptSource("deermind.product.materials", SOURCE_INVENTORY.prompt_ref),
        PromptSource("deermind.product.materials", SOURCE_COMPARE.prompt_ref),
        PromptSource("deermind.product.materials", SOURCE_CROPS.prompt_ref),
        PromptSource("deermind.product.materials", BOOK_TEACHING.prompt_ref),
        PromptSource("deermind.product.materials", UNIT_EVIDENCE.prompt_ref),
        PromptSource("deermind.product.materials", UNIT_OUTLINE.prompt_ref),
        PromptSource("deermind.product.materials", UNIT_DRAFT.prompt_ref),
        PromptSource("deermind.product.materials", UNIT_AMEND.prompt_ref),
        PromptSource("deermind.product.materials", UNIT_REVIEW.prompt_ref),
        PromptSource("deermind.product.materials", KC_CATALOG.prompt_ref),
        PromptSource("deermind.product.materials", KC_JUDGE.prompt_ref),
        PromptSource("deermind.product.materials", TASK_JUDGE.prompt_ref),
        PromptSource("deermind.product.materials", UNIT_COVERAGE.prompt_ref),
        PromptSource("deermind.product.materials", ITEM_MATCH.prompt_ref),
        PromptSource("deermind.product.materials", ITEM_MATCH_CHECK.prompt_ref),
        PromptSource("deermind.spaces.evaluation", ASSESS_V8.prompt_ref),
        PromptSource(
            "deermind.spaces.domain",
            ANALYSIS.prompt_ref,
            ("instructions", "extract", "compare"),
            paragraphs_from=6,
        ),
        PromptSource(
            "deermind.spaces.domain",
            GENERATE.prompt_ref,
            (
                "instructions",
                "practice",
                "similar",
                "method",
                "assessment",
                "independent",
                "understanding",
                "transfer",
                "A",
                "B",
                "C",
            ),
            paragraphs_from=21,
        ),
        PromptSource("deermind.spaces.domain", SOLVE.prompt_ref),
        PromptSource(
            "deermind.spaces.domain",
            CHECK.prompt_ref,
            (
                "instructions",
                "practice",
                "similar",
                "method",
                "assessment",
                "independent",
                "understanding",
                "transfer",
                "A",
                "B",
                "C",
                "bank",
                "generated",
            ),
            paragraphs_from=24,
        ),
        PromptSource(
            "deermind.spaces.interaction",
            CONVERSATION.prompt_ref,
            ("instructions", "after_round", "summary", "feedback"),
            historical_parts=("after_evaluation", "check_teaching"),
            paragraphs_from=26,
        ),
        PromptSource("deermind.spaces.evaluation", SUBMISSION.prompt_ref),
        PromptSource("deermind.spaces.evaluation", TEACHING.prompt_ref),
    ]


def configure_prompts() -> PromptLibrary:
    return PromptLibrary(prompt_sources())
