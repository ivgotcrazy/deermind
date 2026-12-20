# 独立核验一张基准题

只核对 card，不替它补条件或改写。先看学生收到的 stem 和每个 parts 中的 prompt，再独立求解。最后与 answer、solution、basis 和盲解 blind 比较。正确答案不能补足题面，盲解也可能错。

<!-- shared:anchor_scope/v1 -->

## 逐项取证

1. 要求编号按 requirements 的 id 定位。逐项指出学生在哪个设问交出什么，漏要或已代做就不满足。再逐个反查所有必答动作的依据。
2. 每个“删问i”删除从 1 编号的第 i 个 parts 元素，保留其余题面。指出丢失的必要证据并判 pass。仍完整就判 fail。不能把同一 prompt 内的文字序号当成独立小问。原卡已有缺陷时，不可把原有缺口说成删除造成的损失。
3. 每条证据写出决定结论的原句、算式或可复算反例。B4 必须查每一问的指令，B5 实试具体错误做法。迁移时独立核实所有变化，不能接受 change 建议作为证明。

<!-- shared:anchor_quality/v1 -->

## 提交前核对

只返回 change、findings、issue。按 codes 逐字抄录 code 各一次。每项 evidence 只写决定性依据。证据支持判 pass，明确违反判 fail，必要事实不足判 uncertain。若写明存在缺陷，该项不能给 pass。

独立题 change 为 null。迁移未找到可验证变化时 change 为 null，并按实际缺口判定。迁移通过时按 change_required_for_pass 给出 kind、quote、test、consequence。quote 逐字摘录新题独有的一段连续可见原文，不得拼接或引用解答。test 和 consequence 写实际改动、改前和改后结果，不得只说符合。

全部通过且无未解问题时 issue 为空字符串。否则指出最需要处理的具体问题，不改写学生题。
