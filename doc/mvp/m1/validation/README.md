# M1 验证准备与结果

> **版本**：v0.51<br>
> **文档性质**：验证计划、证据和报告的后续交付位置<br>
> **状态**：质量增量评审待用户确认。UI 阶段 8 与 M1 第一单元联合验收均未签收，整册与真机仍待验证。<br>
> **上游依据与基线**：MVP 决定登记 §140、M1 产品需求及本轮课程试点记录<br>
> **维护责任**：Codex主导整理；用户决定关键产品取舍<br>
> **评审记录**：第一单元合稿及离线抽样通过阶段一评审。测试环境基准题已逐张确认，错题本工程验证待用户评审。真实学生学习效果尚待取证。<br>
> **写作规范**：[设计文档规范 v1.1](../../../top/DeerMind_Design_Document_Standard_v1.1.md)<br>
> **更新日期**：2026-12-31<br>
> **修订说明**：同步评价质量业务、工程复审与总评审版本。<br>

---

从[交付计划](../engineering/Delivery_Plan.md#m1-roadmap)定位阶段，从[产品](../design/README.md)和[工程](../engineering/README.md)目录核对规则。下表按用途区分验收方法和已有结果。报告中引用的版本按运行或审查当时读取，后续导航调整不改变结论。

## 1. 按需要建立的输出

### 本轮设计与验收口径

| 计划与记录 | 内容 | 适用范围或状态 |
| --- | --- | --- |
| [M1 UI 和交互优化专项](ui-review/README.md) | [本地工作台](ui-review/index.html#global)、[定稿](ui-review/Stage5_Joint_Review.md#freeze)、[交接](../engineering/implementation/UI_Interaction_Implementation.md#checkpoint) | 原环境 418，阶段 7 分项证据已交接。362 行为历史原环境记录，阶段 8 同版复验待完成 |
| [M1 产品与技术质量优化专项](M1_Quality_Review.md) | [逐项变化](M1_Quality_Review.md#delta)、[现场与离线对照](M1_Quality_Review.md#new-evidence)、[原问题](Implementation_Issues.md#inventory) | v0.16 对照 445261d、418 测试库和 412 首轮记录。正式检测题源与评价流程已确认，未进入实施 |
| [M1 评价质量优化专项](M1_Assessment_Quality.md) | [正式检测题源](M1_Assessment_Quality.md#formal-sources) · [小问划分](M1_Assessment_Quality.md#question-boundary) · [混合作答判题](M1_Assessment_Quality.md#mixed-grading) · [整题评价与大米题](M1_Assessment_Quality.md#whole-verdict) · [组卷](M1_Assessment_Quality.md#allocation) · [基准题审核](M1_Assessment_Quality.md#transfer-review) · [六项追溯](M1_Assessment_Quality.md#transfer-audit) · [工程设计与批次](../engineering/implementation/Assessment_Quality_Implementation.md) | v0.9，[四项补充决定](M1_Assessment_Quality.md#final-decisions)已确认，工程 v0.2 已通过评审，见[分批进度及验收边界](Assessment_Quality_Progress.md) |
| [题型联验](../engineering/implementation/Question_Types_Implementation.md#L267) · [错题本联验](../engineering/implementation/Mistake_Notebook_Implementation.md#L552) | 整题供选、分问作答、反馈、错题收录与使用、生成图片补验 | 各自保留测试环境、设备和样本限制 |
| [M1 实施问题与优化跟踪清单](Implementation_Issues.md) | 按问题编号追溯样本、影响、处置、复验条件和证据 | 四专项及第一单元联验，含[暂缓项](Implementation_Issues.md#deferred)和[待验证项](Implementation_Issues.md#verification) |
| [阶段二实施与验证记录](Stage2_Implementation.md) | 正式开发批次、复验依据与遗留项 | 隔离环境已通过 |
| [阶段三实施与验证记录](Stage3_Implementation.md) | 基准确认、发布、诊断回放及索引 | 隔离通过 |
| [阶段四实施与验证记录](Stage4_Implementation.md) | 目标采用、学生交互、学习记录及原件回放 | 隔离验证中 |
| [阶段五实施与验证记录](Stage5_Implementation.md) | 练习、逐问作答和评价 | 隔离验证中 |
| [阶段六实施与验证记录](Stage6_Implementation.md) | 检测、讲评与复测 | 隔离验证中 |
| [阶段七实施与验证记录](Stage7_Implementation.md) | 第一单元联合验收和重建 | 进行中 |
| [阶段七检索复验](Stage7_Retrieval.md) | 32 项材料、10 个小问、2 个无对应题的请求及分数写法对照 | 已记录差异 |
| [阶段七基准题核对记录](Stage7_Anchors.md) | 正式任务与 Claim、120 个位置的状态、处理依据和题目引用 | 本轮裁决已记录 |
| [本轮设计基线审查](Design_Baseline_Review.md) | 14 份设计的职责、版本、证据及未落地项 | 阶段一文档自查，未作部署验收 |
| [Validation_Plan.md](Validation_Plan.md#joint-evidence) | 四专项分项留证、第一单元联验与整册交接 | [整体签收](../engineering/Delivery_Plan.md#m1-closeout)待实施和验证 |
| [KC 与 Task 提炼验收](KC_Task_Acceptance.md) | 阶段二原稿、人工处置与修订成稿，正式调用统一使用 Flash | 待正式验证。审核率与模型正确率暂不设门槛 |
| [独立基准题验收标准与优化退出机制](Independent_Anchor_Acceptance.md) | 第一单元参考裁决、缺陷分级、样本分母、停止与降级条件 | 整合验证前固定，结果另记 |
| `Validation_Report.md` | 实际输入输出、成功与失败、人工投入、限制和阶段判断建议 | 有真实执行证据后创建 |

### 第一单元本地合稿与离线抽样

| 计划与记录 | 内容 | 适用范围或状态 |
| --- | --- | --- |
| [第一单元领域模型整体复核](Unit1_Model_Review.md) | 本地合稿、10 组问题、20 项任务及三种作答对照 | 本地合稿已通过评审，正式发布与学生评价待验 |
| [第一单元独立基准题抽样](Unit1_Anchor_Sample.md) | 四项首稿、盲解、复核和人工修订对照 | 首稿均需修改，四张修订卡可用于后续离线试验 |
| [第一单元迁移与同构对照](Unit1_Transfer_Sample.md) | 12 张首稿、4 张同构对照、7 份人工变式与 Prompt 核查 | 2 张误放，保留人工 A、B 对照。C 暂无合格正例 |
| [第一单元基准题 Prompt 升版对照](Unit1_Prompt_Comparison.md) | 18 张固定复核卡、两轮命题、盲解与类型判断 | 独立题部分改善，迁移仍有误放。仅保留实验版本 |
| [第一单元供题与判读抽样](Unit1_Runtime_Sample.md) | 同构首稿、接触排重、缺题、同题异答和帮助 | 六份作答结论符合预设，空格绕过排重、渠道与解法核验需复验 |

### 前批试验与实施记录

| 计划与记录 | 内容 | 适用范围或状态 |
| --- | --- | --- |
| [独立基准题整合复核记录](Independent_Anchor_Integration_01.md) | 第一单元 10 张历史卡与 5 组受控条件的逐题结果和漏判分析 | 首轮整合回归，未通过 |
| [第 0 批技术验证](Batch_0_Technical_Validation.md)及[测量记录](Batch_0_Measurements.json) | 数据库恢复、Worker 争用、检测原页与照片、图题盲解，含改前对照 | 正式实施决策前 |
| [第 1a 批课程与草稿](Batch_1a_Course_Retrieval.md) | 第一单元原题入库、课程范围、故障恢复、草稿合同及发布限制 | 第 1b 批前 |
| [第 1b 批基准题与发布](Batch_1b_Anchors.md)及[逐题记录](Batch_1b_Measurements.json) | 生成、核验、发布、故障回滚及替换，整单元仍有争议 | 第 1c 批前 |
| [原文档自查](Documentation_Review.md)及[实现差异](Design_Implementation_Gaps.md) | 原规格与当时实现的逐项对照 | 前批记录 |

案例与原始运行资产可以继续放在`src/`相应目录，由计划和报告引用准确版本。开发参考、独立评测和真实学生效果分开，不把mock或结构校验转为语义准确率。

## 2. 有限验证原则

确定性机制与语义质量分别检查，网络故障单列并按预定规则重试；实现问题及时修复，语义不足如实记录，核心设计问题才回到产品决定。不无限扩充同一轮样例。工程可用、内部质量和真实学习价值分别给结论，历史Gate不自动承接为新阶段通过。

第一单元的[自动与人工结果](../../../../src/m1/deploy/environments/local-wsl/evidence/task-assessment/course-bank-rebuild.md)、[后台页面](../../../../src/m1/deploy/environments/local-wsl/evidence/task-assessment/course-bank-ui-review.md)和[学生端走查](../../../../src/m1/deploy/environments/local-wsl/evidence/task-assessment/student-page-review.md)来自实际环境的合成账号。复测到期使用固定时钟。整册覆盖、自然延迟效果及学生学习收益按验证计划另取证。

历史[内容表达试验](Content_Representation_Trial.md)保留原输入与结论。此前七项能力的[纸面推演](../../archive/2026-12-20-m1-design/Fraction_Division_Task_Assessment_Trial.md)只用于查阅设计反例。

## 修订记录

| 版本 | 日期 | 修改 |
| :--- | :--- | :--- |
| v0.9 | 2026-11-14 | 同步现行引用与文档导航；不改变其余模型或历史结论。本轮仅改文档；完整记录见MVP决定登记§69。 |
| v0.10 | 2026-12-11 | 增加文档自查、实现差异与第一单元验收入口。 |
| v0.12 | 2026-12-16 | 增加课程检索与草稿的实现验证记录。 |
| v0.11 | 2026-12-16 | 登记第 0 批四项技术验证和未关闭条件。 |
| v0.13 | 2026-12-16 | 增加第 1b 批基准题的验收结果和逐题对照。 |
| v0.14 | 2026-12-17 | 增加独立基准题验收与优化退出规则。首轮整合回归仍有严重误放，未进入未见验收。 |
| v0.15 | 2026-12-17 | 增加 KC 与 Task 辅助建模试行验收与管理员记录入口。 |
| v0.16 | 2026-12-17 | 取消管理员工作量测试，按审核项比例和成稿质量验收。 |
| v0.17 | 2026-12-20 | 登记第一单元领域模型合稿与逐项复核依据。 |
| v0.18 | 2026-12-20 | 同步第一单元候选稿评审，新增四项独立基准题抽样。 |
| v0.19 | 2026-12-20 | 登记第一单元迁移与同构对照及基准题 Prompt 规范核对。 |
| v0.20 | 2026-12-20 | 增加基准题 Prompt 升版对照、反例及离线裁决结果。 |
| v0.21 | 2026-12-20 | 增加运行时供题与判读离线抽样。 |
| v0.22 | 2026-12-20 | 登记本轮设计基线审查及自动稿验收口径，标明前批差异记录。 |
| v0.23 | 2026-12-20 | 按设计与验证关系组织入口，分清阶段验收、离线样本及历史实测。 |
| v0.24 | 2026-12-20 | 标明阶段一评审通过与正式自动稿验收的区别。 |
| v0.25 | 2026-12-22 | 增加阶段七联验与阶段八签收入口，标明本轮审核率后置。 |
| v0.26 | 2026-12-22 | 登记阶段二首批本地验证和未覆盖项。 |
| v0.33 | 2026-12-22 | 更新阶段七重建状态及检索回归记录。 |
| v0.34 | 2026-12-22 | 增加第一单元正式基准引用、学生同日联验、停止条件与遗留项。 |
| v0.35 | 2026-12-23 | 增加本轮实施问题与优化跟踪清单，保留各阶段原始结论。 |
| v0.36 | 2026-12-27 | 补入质量优化专项、题型和错题本联验，标明当前评审范围。 |
| v0.37 | 2026-12-27 | 登记 UI 和交互优化子专项的阶段 0 交付。 |
| v0.38 | 2026-12-27 | 登记 UI 和交互子专项阶段 1 的评审资料。 |
| v0.39 | 2026-12-30 | UI 专项阶段 5 定稿，阶段 6 工程方案独立评审。 |
| v0.40 | 2026-12-30 | 更新 UI 阶段 6 评审入口与跨批验证依据。 |
| v0.41 | 2026-12-30 | 同步 UI 阶段 6 评审通过和阶段 7 实施进度，正式验收仍待完成。 |
| v0.42 | 2026-12-31 | 同步第 418 版核查、质量增量评审与 UI 同版待验范围。 |
| v0.43 | 2026-12-31 | 新增评价质量专项与讨论用例入口。 |
| v0.44 | 2026-12-31 | 更新评价质量专项题源决定与判题讨论入口。 |
| v0.45 | 2026-12-31 | 更新评价质量专项判题规则、对照用例和待讨论事项入口。 |
| v0.46 | 2026-12-31 | 更新混合作答判题决定与小问划分讨论入口。 |
| v0.47 | 2026-12-31 | 更新检测题小问划分与组卷讨论入口。 |
| v0.48 | 2026-12-31 | 更新组卷规则与迁移类型复查讨论入口。 |
| v0.49 | 2026-12-31 | 更新评价质量专项与总评审，增加迁移审核规则和第一单元六项追溯入口。 |
| v0.50 | 2026-12-31 | 衔接评价质量实施设计及用例，区分现有证据和待实施验收。 |
| v0.51 | 2026-12-31 | 同步评价质量业务、工程复审与总评审版本。 |
