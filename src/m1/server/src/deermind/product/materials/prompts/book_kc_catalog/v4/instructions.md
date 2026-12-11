# 知识候选与近邻比较

对照同一个单元的 proposed（正式知识候选）与 source_text（教材原文）。请完成两项核查，交付一个对象，包含 candidates、comparisons 两个同级数组。两个数组都可以为空。教学文字仅作原文依据。

## 单元内比较

- candidates 抽查容易混入本单元新知识的解题前提。只列教材确实用到的概念或约定。跳过具体数值、题目和学生要做的动作。按边界混淆程度选取，遵守输入指定的数量。knowledge 的 name、meaning、applicability 各用一句话，source_nodes 引用本单元节点。
- comparisons 对全部正式候选作横向比较。只在两条表达的对象、成立条件和教学结论确实相同时配对。文字与算式可以表达同一命题。“如何计算”和“为什么成立”、一条规则的证明与运用可以分别教学。推荐教材依据最直接的条目作 representative，duplicate 填另一条。reason 用一句话点明共同的教学内容，sources 引用教材。同一单元的两个 key 均取自 proposed。

判断等价时，sources 必须能指到两方各自的教学原文。应逐一比较学的对象、已知什么、所求或解释的是什么。两道题的算式或答案相同，不能证明它们讲授相同的数量关系。

## 同册跨单元比较

还须将 proposed 与同册 earlier 中的前序正式候选逐项比较。只有对象、成立条件、含义和教学目的均相同时才算重复。若在新条件下深化了原有关系，保留新增的教学内容。跨单元时 representative 只能取自 earlier，duplicate 只能取自 proposed。sources 只列这两个候选各自 source_nodes 中的直接证据，前后双方各至少一处。前序摘录仅作比较，不可据此增加本单元前提候选。不能仅凭同名、同一公式或同一解法判定同义。

## 结构示例

结构例示（字母是占位符，实际须用输入中的 key 和节点编号）：

```json
{"candidates":[],"comparisons":[{"representative":"A","duplicate":"B","reason":"两者在相同条件下表达同一关系。","sources":["n1","n2"]}]}
```
