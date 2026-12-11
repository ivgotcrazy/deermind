# M1 验证准备与结果

> **版本**：v0.10<br>
> **文档性质**：验证计划、证据和报告的后续交付位置<br>
> **状态**：课程能力与动态供题规则已确认，本批规格待评审<br>
> **上游依据与基线**：MVP 决定登记 §140、M1 产品需求及本轮课程试点记录<br>
> **维护责任**：Codex主导整理；用户决定关键产品取舍<br>
> **评审记录**：本批文档待用户评审，历次结论见修订记录及决定登记。<br>
> **写作规范**：[设计文档规范 v1.1](../../../top/DeerMind_Design_Document_Standard_v1.1.md)<br>
> **更新日期**：2026-12-11<br>
> **修订说明**：增加文档自查、实现差异与第一单元验收入口。<br>

---

本目录围绕[PRD](../PRD.md)和详细规格共同形成的产品承诺，规定如何取得证据并记录真实结果。设计阶段随[M1业务包](../README.md#2-六个产品设计工作包)明确验收场景、正反例和观察条件；真实运行的样本、分母及停止条件在运行前确定，不等待全部产品文档写完才考虑如何验证。既有质量要求和已确认约束仍需承接，不因重建目录自动降级；详见[决定登记](../../DECISIONS.md)。

## 1. 按需要建立的输出

| 计划文件 | 内容 | 创建时机 |
| --- | --- | --- |
| [Validation_Plan.md](Validation_Plan.md) | 课程建模、两端、评价、校准与停止条件 | 验收前固定范围和预期 |
| [Documentation_Review.md](Documentation_Review.md) | 文档版本、规则、覆盖与检查结果 | 本轮自查 |
| [Design_Implementation_Gaps.md](Design_Implementation_Gaps.md) | 设计与实现逐项对照、影响与复验方式 | 本轮独立列出 |
| `Validation_Report.md` | 实际输入输出、成功与失败、人工投入、限制和阶段判断建议 | 有真实执行证据后创建 |

案例与原始运行资产可以继续放在`src/`相应目录，由计划和报告引用准确版本。开发参考、独立评测和真实学生效果分开，不把mock或结构校验转为语义准确率。

## 2. 有限验证原则

确定性机制与语义质量分别检查，网络故障单列并按预定规则重试；实现问题及时修复，语义不足如实记录，核心设计问题才回到产品决定。不无限扩充同一轮样例。工程可用、内部质量和真实学习价值分别给结论，历史Gate不自动承接为新阶段通过。

第一单元的[自动与人工结果](../../../../src/m1/deploy/environments/local-wsl/evidence/task-assessment/course-bank-rebuild.md)、[后台页面](../../../../src/m1/deploy/environments/local-wsl/evidence/task-assessment/course-bank-ui-review.md)和[学生端走查](../../../../src/m1/deploy/environments/local-wsl/evidence/task-assessment/student-page-review.md)来自实际环境的合成账号。复测到期使用固定时钟。整册覆盖、自然延迟效果及学生学习收益按验证计划另取证。

历史[内容表达试验](Content_Representation_Trial.md)保留原输入与结论。此前七项能力的[纸面推演](../design/Fraction_Division_Task_Assessment_Trial.md)只用于查阅设计反例。

## 修订记录

| 版本 | 日期 | 修改 |
| :--- | :--- | :--- |
| v0.9 | 2026-11-14 | 同步现行引用与文档导航；不改变其余模型或历史结论。本轮仅改文档；完整记录见MVP决定登记§69。 |
| v0.10 | 2026-12-11 | 增加文档自查、实现差异与第一单元验收入口。 |
