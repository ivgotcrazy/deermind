"""学习空间约定必须来自本人的明确原话。"""

from unittest import TestCase
from uuid import uuid4

from deermind.spaces.interaction.conversation_facts import ref
from deermind.spaces.interaction.memory_facts import Remember, space_change


class TestPreferences(TestCase):
    def test_durable_only_and_exact_quotes(self) -> None:
        text = "以后请先举个例子。"
        proposal = Remember(type="explicit_preference", quote=text, scope="space")
        source = ref("input", uuid4())
        self.assertIsNone(space_change(proposal, "这一次先举例", source, []))
        self.assertIsNone(
            space_change(proposal.model_copy(update={"scope": "activity"}), text, source, [])
        )
        first = space_change(proposal, text, source, [])
        assert first
        self.assertEqual(first.text, text)
        self.assertIsNone(space_change(proposal, text, source, [first]))
        end = Remember(
            type="explicit_preference", quote="不用再先举例", scope="space", resolves=first.entry_id
        )
        self.assertIsNone(space_change(end, "请先举例", source, [first]))
        self.assertIsNone(space_change(end, end.quote, source, []))
        closed = space_change(end, end.quote, source, [first])
        assert closed
        self.assertEqual(closed.state, "resolved")
        self.assertEqual(closed.entry_id, first.entry_id)
