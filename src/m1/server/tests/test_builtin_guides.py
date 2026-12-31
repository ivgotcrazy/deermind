"""目标只选择任务，课程安装使用程序内置的三种活动指引。"""

from unittest import TestCase

from deermind.abstractions.events import Ref
from deermind.product.public.catalog import default_guides
from deermind.product.public.learning_targets import CreateTarget, ReviseTarget, TargetView
from deermind.spaces.interaction.guide_flow import guide_config


class GuideTests(TestCase):
    def test_defaults_are_fixed_and_client_cannot_choose(self) -> None:
        for cls in (CreateTarget, ReviseTarget, TargetView):
            self.assertNotIn("activity_guides", cls.model_fields)
        guides = default_guides()
        self.assertEqual(guides, default_guides())
        self.assertEqual([g.activity for g in guides], ["explanation", "chat", "detection"])
        self.assertEqual(len({g.id for g in guides}), 3)
        for guide in guides:
            ref = Ref(
                owner="product", type="activity_guide", id=str(guide.id), revision=guide.version
            )
            for kind in ("explanation", "free_chat", "detection"):
                config = guide_config(kind, guide, ref)
                self.assertEqual(
                    config is not None, guide.activity == ("chat" if kind == "free_chat" else kind)
                )
