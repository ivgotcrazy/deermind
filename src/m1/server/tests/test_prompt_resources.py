"""按固定版本读取 Prompt，核对各片段按声明顺序组合。"""

import re
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch

from deermind.abstractions.ai.calls import AIRejected
from deermind.abstractions.events import Ref
from deermind.bootstrap.evaluation_operation import PURPOSE, TEACHING
from deermind.bootstrap.material_operation import PURPOSE as MATERIAL
from deermind.bootstrap.prompts import configure_prompts
from deermind.bootstrap.student_operation import PURPOSE as STUDENT
from deermind.foundation.ai.prompts import PromptLibrary, PromptSource
from deermind.spaces.domain.public import RichContent
from deermind.spaces.domain.rich_content import MathExpression
from pydantic import TypeAdapter


class PromptResourceTests(TestCase):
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
        for part in ("after_round", "after_evaluation", "summary", "check_teaching"):
            self.assertEqual(prompts.read(old, [part]), prompts.read(STUDENT.prompt_ref, [part]))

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
