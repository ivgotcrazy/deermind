"""基准角色与接触记录按学生实际看到的整卡核对。"""

from unittest import TestCase

from deermind.spaces.domain.runtime_anchors import normalized, roles


class RuntimeAnchors(TestCase):
    def test_roles(self) -> None:
        self.assertEqual(roles("independent"), ("independent",))
        self.assertEqual(roles("transfer"), ("A", "B", "C"))
        self.assertEqual(roles("understanding"), ())
        self.assertEqual(roles(None), ())

    def test_formatting(self) -> None:
        self.assertEqual(normalized("第 1 问 4/5 ÷ 3=\n？"), normalized("第1问 4/5÷3=？"))
        self.assertNotEqual(normalized("4/5 ÷ 3"), normalized("4/5 ÷ 2"))
