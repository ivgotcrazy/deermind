# M1 早期设计归档与接替关系

> **版本**：v0.1<br>
> **文档性质**：历史方案索引与原文核对清单<br>
> **状态**：本批冻结。查当前设计请从 [M1 入口](../../m1/README.md)进入。<br>
> **上游依据与基线**：[产品设计目录](../../m1/design/README.md)、[交付计划 §1.13](../../m1/engineering/Delivery_Plan.md#m1-roadmap)<br>
> **维护责任**：Codex 归档和核对。原有取舍及评审范围按对应批次读取。<br>
> **写作规范**：[设计文档规范](../../../top/DeerMind_Design_Document_Standard_v1.1.md)<br>
> **更新日期**：2026-12-20<br>
> **修订说明**：保留四份原稿及可读副本，列出各自的现行维护位置。

---

## 从旧方案查现行规则

| 可读副本 | 历史用途 | 现行依据 |
| --- | --- | --- |
| [能力、题库与评价证据](Capability_Model_and_Item_Bank.md) | 保留 §3.17、§4.2 等决定的原论证和反例。两类任务及判据查新分册。 | [任务关系](../../m1/design/model/KC_Task_Relationships.md) · [任务与评价](../../m1/design/model/Task_Claim_Assessment.md) · [题库与供题](../../m1/design/items/Item_Bank_and_Supply.md) |
| [七项能力评价试案](Fraction_Division_Task_Assessment_Trial.md) | 保留前批七项能力的纸面推演。当前第一单元合稿和证据资格另有依据。 | [合稿复核](../../m1/validation/Unit1_Model_Review.md) · [任务与评价](../../m1/design/model/Task_Claim_Assessment.md) |
| [迁移判定初稿](Transfer_Item_Rules.md) | 保留早期两种构造的推演。适用性、确认与替换依现行分册。 | [迁移类型库](../../m1/design/items/Transfer_Type_Library.md) · [基准题](../../m1/design/items/Independent_Anchor_Items.md) |
| [提炼与复核清单](Domain_Model_Revision_Checklist.md) | 保留原始 13 条 KC、12 条 Task 判据及两轮复核。新流程按步骤分工，执行范围见 A-34。 | [附录 C](../../m1/design/model/Domain_Model_Extraction.md#kc) · [附录 D](../../m1/design/model/Domain_Model_Extraction.md#task) · [决定](../../m1/design/model/Domain_Model_Extraction.md#decisions) |

## 原始文件校验

[原文 ZIP](original-design.zip)保存迁移前工作区的四份文件，包内路径与仓库原路径相同。下表校验解压后的原文字节。可读副本只调整路径、导航和版本信息。

| 原路径 | 原版 | 字节 | SHA-256 |
| --- | --- | ---: | --- |
| `doc/mvp/m1/design/Capability_Model_and_Item_Bank.md` | v0.37 | 116887 | `bed634ac4bb024256433e54d69d15683bbe217428935da92da8d123b4d1c11c2` |
| `doc/mvp/m1/design/Fraction_Division_Task_Assessment_Trial.md` | 未编号 | 29973 | `1cd6bf8db671debac1aa4404f9a95c9eec37b437f634e566728bfcf299a66d4e` |
| `doc/mvp/m1/design/Transfer_Item_Rules.md` | v0.1 | 10788 | `c3ce6732e5e2cf510634e1695745dbfdbabede258a3f5b82e793889516d6ce4a` |
| `doc/mvp/m1/design/Domain_Model_Revision_Checklist.md` | v0.8 | 49588 | `cfee3660b40bcf4218e39c1b79e7c436e3172470f0c7baaca57ffd4ec4296a0c` |
