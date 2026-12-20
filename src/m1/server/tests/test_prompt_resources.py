"""按固定版本读取 Prompt，核对各片段按声明顺序组合。"""

import json
import re
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import Mock, patch

from deermind.abstractions.ai.calls import AIRejected
from deermind.abstractions.events import Ref
from deermind.bootstrap.book_operation import KC_JUDGE, TASK_JUDGE
from deermind.bootstrap.domain_operation import PURPOSE as INTAKE
from deermind.bootstrap.evaluation_operation import PURPOSE, TEACHING
from deermind.bootstrap.material_operation import PURPOSE as MATERIAL
from deermind.bootstrap.material_operation import MaterialWorkflow, material_activities
from deermind.bootstrap.prompts import configure_prompts, prompt_sources
from deermind.bootstrap.student_operation import PURPOSE as STUDENT
from deermind.foundation.ai.prompts import PromptLibrary, PromptSource
from deermind.product.materials.knowledge_admission import CRITERIA as KNOWLEDGE
from deermind.product.materials.task_admission import CRITERIA as TASKS
from deermind.spaces.domain.public import RichContent
from deermind.spaces.domain.rich_content import MathExpression
from pydantic import TypeAdapter


class PromptResourceTests(TestCase):
    def test_material_agents_have_distinct_worker_names(self) -> None:
        with patch.multiple(
            MaterialWorkflow,
            agent=None,
            book_agents={},
            prior_book_agents={},
            __pydantic_ai_agents__=[],
            create=True,
        ):
            material_activities(Mock(), Mock(), {})
            names = [agent.name for agent in MaterialWorkflow.__pydantic_ai_agents__]
            self.assertEqual(len(names), len(set(names)))

    def test_registered_versions_have_complete_readable_snapshots(self) -> None:
        prompts = configure_prompts()
        for source in prompt_sources():
            ref = source.default
            directory = (
                Path(__file__).parents[1]
                / "src"
                / Path(*source.package.split("."))
                / "prompts"
                / ref.id
            )
            latest = max(int(p.name[1:]) for p in directory.glob("v[0-9]*") if p.is_dir())
            with self.subTest(prompt=ref.id):
                self.assertEqual(latest, ref.version)
                self.assertEqual(
                    {p.stem for p in (directory / f"v{latest}").glob("*.md")}, set(source.parts)
                )
                for part in source.parts:
                    text = prompts.read(ref, [part])
                    self.assertTrue(text.startswith("# "), part)
                    self.assertEqual(text, text.strip(), part)
                    self.assertEqual(text.count("\x60\x60\x60") % 2, 0)
                    for example in re.findall(r"\x60{3}json\n(.*?)\n\x60{3}", text, re.DOTALL):
                        json.loads(example)

    def test_figure_rules_are_pinned_and_shared(self) -> None:
        prompts = configure_prompts()
        for source in prompt_sources():
            ref = source.default
            if ref.id not in {
                "book_outline",
                "book_page_review",
                "book_page_proof",
                "book_source_inventory",
                "book_source_compare",
            }:
                continue
            assert ref.version is not None
            before = {"book_source_compare": 4, "book_source_inventory": 5}.get(
                ref.id, ref.version - 1
            )
            old = ref.model_copy(update={"version": before})
            self.assertNotIn("图像范围按教学信息确定", prompts.read(old, ["instructions"]))
            text = prompts.read(ref, ["instructions"])
            self.assertNotIn("<!-- shared:", text)
            for i in range(1, 6):
                self.assertEqual(text.count(f"- I{i} "), 1)

    def test_material_examples_validate_as_the_types_sent_to_the_model(self) -> None:
        # 示例也随正式合同校验，避免教给模型的公式或图形无法保存。
        instructions = configure_prompts().read(MATERIAL.prompt_ref, ["instructions"])
        formula, diagram = re.findall(r"```json\n(.*?)\n```", instructions, re.DOTALL)
        expression = TypeAdapter(MathExpression).validate_json(formula)
        self.assertEqual(expression.op, "divide")
        content = RichContent.model_validate_json(diagram)
        self.assertEqual(content.blocks[0].type, "diagram")

    def test_evaluation_prompt_resources_are_packaged_with_the_operation(self) -> None:
        prompts = configure_prompts()
        self.assertIn("method_source", prompts.read(PURPOSE.prompt_ref, ["instructions"]))
        self.assertIn("教学机会", prompts.read(TEACHING.prompt_ref, ["instructions"]))

    def test_student_prompt_binds_first_turn_practice_and_preserves_pinned_replies(self) -> None:
        prompts = configure_prompts()
        latest = prompts.read(STUDENT.prompt_ref, ["instructions"])
        self.assertIn("question.purpose=practice", latest)
        self.assertIn("intent=detection", latest)
        self.assertIn("placement=continue", latest)
        old = STUDENT.prompt_ref.model_copy(update={"version": 24})
        self.assertNotEqual(prompts.read(old, ["instructions"]), latest)
        previous = STUDENT.prompt_ref.model_copy(update={"version": 25})
        for part in ("after_round", "after_evaluation", "summary", "check_teaching"):
            self.assertEqual(prompts.read(old, [part]), prompts.read(previous, [part]))

    def test_multi_part_boundaries_are_pinned_to_the_accepted_version(self) -> None:
        prompts = configure_prompts()
        for purpose, version, part in (
            (STUDENT, 25, "after_round"),
            (INTAKE, 5, "extract"),
            (INTAKE, 5, "compare"),
        ):
            ref = purpose.prompt_ref
            old = ref.model_copy(update={"version": version})
            for which, separator in [(old, ""), (ref, "\n\n")]:
                with self.subTest(prompt=which.id, version=which.version, part=part):
                    parts = ["instructions", part]
                    self.assertEqual(
                        prompts.read(which, parts),
                        separator.join(prompts.read(which, [p]) for p in parts),
                    )

    def test_judges_follow_the_runtime_criteria_in_order(self) -> None:
        prompts = configure_prompts()
        for purpose, criteria in ((KC_JUDGE, KNOWLEDGE), (TASK_JUDGE, TASKS)):
            text = prompts.read(purpose.prompt_ref, ["instructions"])
            self.assertEqual(
                re.findall(r"^### ([DSERG]\d+) (.+)$", text, re.MULTILINE),
                [(c.code, c.title) for c in criteria],
            )
            for verdict in ("pass", "fail", "uncertain", "na"):
                self.assertRegex(text, rf"\b{verdict}\b")

    def test_default_version_does_not_replace_an_accepted_version(self) -> None:
        first = Ref(owner="evaluation", type="prompt", id="answer", version=1)
        second = first.model_copy(update={"version": 2})
        with (
            TemporaryDirectory() as directory,
            patch("deermind.foundation.ai.prompts.files", return_value=Path(directory)),
        ):
            for number, text in ((1, "old"), (2, "new")):
                path = Path(directory) / "prompts" / "answer" / f"v{number}"
                path.mkdir(parents=True)
                (path / "instructions.md").write_text(f"{text}\n", encoding="utf-8")
                (path / "follow_up.md").write_text("\nfollow-up\n", encoding="utf-8")
            prompts = PromptLibrary(
                [PromptSource("fixture", second, ("instructions", "follow_up"))]
            )
            self.assertEqual(prompts.read(first, ["instructions", "follow_up"]), "old\nfollow-up")
            self.assertEqual(prompts.read(second, ["instructions"]), "new")
            with self.assertRaisesRegex(AIRejected, "configuration_unavailable"):
                prompts.read(first.model_copy(update={"version": 3}), ["instructions"])
            with self.assertRaisesRegex(AIRejected, "configuration_unavailable"):
                prompts.read(first, ["../instructions"])
