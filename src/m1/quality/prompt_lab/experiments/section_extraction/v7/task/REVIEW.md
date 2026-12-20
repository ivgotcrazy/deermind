# Task Prompt v7 字段变更与离线核对

> **版本** v0.1 · 2026-12-20 · Prompt Lab 评审稿<br>
> **维护与评审** Codex 编写并自查，待用户评审。依据[专项 A-21](../../../../../../../../doc/mvp/m1/design/model/Domain_Model_Extraction.md#decisions)、[设计文档规范](../../../../../../../../doc/top/DeerMind_Design_Document_Standard_v1.1.md)和[Prompt 编写规范](../../../../../../../../doc/mvp/m1/engineering/standards/Prompt_Standard.md)。<br>
> **修订说明** 能力要求使用专名。沿用 [v6 的四步流程和判据分工](../../v6/task/REVIEW.md)，不改评估要求。

| 位置 | v7 |
| --- | --- |
| [指令](instructions.md) | Task 的能力要求填入 `capability_requirements`。理解专项保留 `understanding_requirements` |
| [输出结构](output.schema.json) | `items[].capability_requirements` 必填且至少一条。条目仍为 `id`、`source_nodes`、`necessity`、`result` |
| [实验配置](experiment.json) | 版本 7，出处校验改为 `nodes[].id` 对应 `items[].capability_requirements[].source_nodes[]`。其余四组引用、模型和预算不变 |

## 离线自查

第一单元四节的[原始实验](../../UNIT1_PRO_HIGH.md)保留原样。只在内存中把 13 项 Task 的旧键 `requirements` 改成新键，共 25 条要求。逐节用原输入核对输出结构和五组引用，全部通过。只给旧键、新旧键并存、缺失新键或空数组均被拒绝。将某条要求的出处替换为本节以外的编号，引用检查拒绝该结果。

本次只验证字段、结构和引用，未调用模型。v5 结果仍按旧版读取，对照时仅映射字段名，不会自动纠正原有提炼内容。后续使用 v7 须重新预览，正式系统的读写变更见[专项第 8 章](../../../../../../../../doc/mvp/m1/design/model/Domain_Model_Extraction.md#engineering)。
