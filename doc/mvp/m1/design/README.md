# M1 产品设计目录

> **版本**：v0.77<br>
> **文档性质**：产品总册、主题分册与历史资产导航<br>
> **状态**：题型工程交接完成，错题本阶段 5 已用生成图验证多题与必要配图，待用户评审。阶段进度见交付计划。<br>
> **上游依据与基线**：MVP 决定登记 §140、M1 产品需求及本轮课程试点记录<br>
> **维护责任**：Codex主导整理；用户决定关键产品取舍<br>
> **评审记录**：各阶段评审范围见[实施计划](../engineering/Delivery_Plan.md#m1-roadmap)。<br>
> **写作规范**：[设计文档规范 v1.1](../../../top/DeerMind_Design_Document_Standard_v1.1.md)<br>
> **更新日期**：2026-12-27<br>
> **修订说明**：记录错题本阶段 5 两张生成图的真实链路验收及实拍测试边界。<br>

---

从[产品总体设计](Content_and_Model_Reference.md)看业务全貌。需求范围和验收场景由 [PRD](../PRD.md) 维护。跨产品、工程和验证的查阅路径见 [M1 入口](../README.md)，当前进度见[交付计划](../engineering/Delivery_Plan.md#m1-roadmap)。

提炼、检索、交互活动的业务依据见本目录。离线工具见[Prompt Lab](../engineering/tools/Prompt_Lab.md#lab-batches)。四项分别按[结项清单](../engineering/Delivery_Plan.md#m1-closeout)验收，建题与供题随课程发布和学生使用一并验证。

## 1. 共同输出及唯一维护位置

| 主题 | 查哪份文档 | 由它决定什么 |
| --- | --- | --- |
| 后台 · 模型管理 | [模型管理专项](Model_Management.md) · [交互原型](visual-sample/model-management-v0.1.html) | 供应商和模型接入、按业务场景及处理步骤分配模型、生效和恢复。[实施验证](Model_Management.md#tracking)待评审 |
| 领域模型 · 教材 | [教材内容与学习地图](model/Material_Content_and_Learning_Map.md) | 原件、内容树、范围、位置和引用依据 |
| 领域模型 · 提炼 | [领域模型提炼](model/Domain_Model_Extraction.md#overview) | 按节识别教学意图，提炼、归并、生成知识理解任务、关联并整体检查。参见[裁决表](model/Domain_Model_Extraction.md#q6)。旧标准分工见[附录 C](model/Domain_Model_Extraction.md#kc)、[附录 D](model/Domain_Model_Extraction.md#task) |
| 领域模型 · 关系 | [知识与任务](model/KC_Task_Relationships.md) | 两类任务、直接考查、教学运用、前置依赖及学习目标如何选用任务 |
| 领域模型 · 评价 | [任务、Claim 与评价](model/Task_Claim_Assessment.md) | 能力要求、评估要求、发布派生、证据资格、掌握度与保持 |
| 题库 · 供题 | [题库与供题设计](items/Item_Bank_and_Supply.md) | 课程收录、建题、当次选用、学生接触与评价的交接 |
| 题库 · 题型 | [题型专项](items/Question_Types.md) | 整题归类，小问单独表达作答信息。跟踪题型在练习、检测、渲染与提交中的使用，先于错题本实施 |
| 题库 · 发布 | [基准题](items/Independent_Anchor_Items.md) · [迁移类型库](items/Transfer_Type_Library.md) | 前者管发布和替换，后者管 A、B、C 的适用性和判断。[增补研究](items/Transfer_Type_Extensions.md)只供查证来源与取舍 |
| 交互 | [交互活动](interaction/Interaction_Activities.md) · [主流程交互](interaction/Interaction_Design.md) | 本轮教学、检测、自由交谈和学生端以活动专项为准。前批管理端流程和原型定位查主流程交互 |
| 学生端 · 错题本 | [错题本专项](interaction/Mistake_Notebook.md) · [交互原型 v0.2](visual-sample/mistake-notebook-v0.2/index.html) | 逐题核对、收录进度、原题讲解与重做、同构练习。学生端原型已通过。[工程设计与实施规划](../engineering/implementation/Mistake_Notebook_Implementation.md)已通过评审。已完成[题型交接](../engineering/Delivery_Plan.md#question-type-dependency)，[实施记录](../engineering/implementation/Mistake_Notebook_Implementation.md#notebook-live)列出逐阶段结果 |
| 跨主题检索 | [检索场景](Retrieval_Scenarios.md) | 各场景找什么、限定什么范围、怎样核实候选和处理缺失。索引及一致性归[检索底座](../engineering/foundations/Retrieval_Foundation_Design.md) |

## 2. 用一个功能说明分工

以「学生做过一道题，能否再拿来检测」为例。先查[题库与供题](items/Item_Bank_and_Supply.md)确认用途，再查[检索场景 §11](Retrieval_Scenarios.md#question-retrieval)核对个人接触、排重和缺题处理。是否有资格更新掌握度由[评价设计](model/Task_Claim_Assessment.md)决定。工程交接见[联合实施 §5–6](../engineering/implementation/Joint_Implementation_Design.md#5-检索与供题)，实际反例见[第一单元供题与判读](../validation/Unit1_Runtime_Sample.md)。

## 3. 同步推进与接收

规则改动先在上表对应的分册完成，再核对受影响的交互、工程交接与验证场景。涉及产品范围的决定回到 PRD。实验中的例子保留在对应验证记录中，原型截图标明版本和模拟范围。阶段进度只更新[交付计划](../engineering/Delivery_Plan.md#m1-roadmap)。

## 4. 当前资产状态

[本轮设计基线审查](../validation/Design_Baseline_Review.md)记录审查当时的版本及差异。[前批课程重建](../../../../src/m1/deploy/environments/local-wsl/evidence/task-assessment/course-bank-rebuild.md)保留当时两端的走查记录。追溯早期题库方案、七项能力试案、迁移初稿和旧清单，请查[归档对照](../../archive/2026-12-20-m1-design/README.md)。
**历史资产**　下表是早期原型证据，其中按方法选择、旧截图和固定时间数据仅表示对应批次。

| 原型记录 | 演示范围 |
| --- | --- |
| [教材助手截图及检查](assets/material-assistant-v0.1/review.json) | 15张独立浏览器截图与17项mock检查，覆盖持续对话、引用、候选及入库关联交接；未调用模型 |
| [此前领域模型截图](assets/domain-model-v0.1/capture-manifest.json) | 领域模型修订批次的Task、Solution、题内参考、Claim及教材交接截图；旧领域图由该批适用画面替代 |
| [领域与教材截图及检查](assets/domain-material-v0.1/review.json) | 34张浏览器截图、对象关系图、采集来源与哈希；独立浏览器，未调用模型 |
| [评估与目标截图](assets/evaluation-target-v0.1/capture-manifest.json) | 12张浏览器截图，覆盖 Claim 配置、方法判据、章节要求、分别达标及版本变化 |
| [讲解蓝图截图](assets/teaching-v0.1/capture-manifest.json) | 历史14张截图，记录当时讲解模型、三个固定情境和单轮反例；当前操作由下一行替代 |
| [四类活动截图与复核](assets/activities-v0.1/review.json) | 18张前批截图；四类配置保留，旧学生画面由下方SF系列替代；该批13项检查通过 |
| [Evaluation追溯截图及复核](assets/evaluation-trace-v0.1/review.json) | 12张浏览器截图、目标侧Evidence及来源、事件侧概率更新；图中错误评价纠正已后置M2，保留历史mock |
| [学生活动森林截图及复核](assets/student-forest-v0.1/review.json) | 13张既有截图；原有记录与示例隔离、九节点定位、书页独立浏览；该批29项检查通过 |
| [有限真实提取试验](../validation/Content_Representation_Trial.md) | 原报告保持不变；对应原型只供交互对照 |

[独立原型](../prototype/README.md)保留旧菜单、方法判据及流程截图，只用于查阅当时的交互方案。前批页面按[交互规格](interaction/Interaction_Design.md)与[课程交付记录](../engineering/Delivery_Plan.md#112-课程能力题库与评价)核对。

本轮学生端以[交互活动 §9–10](interaction/Interaction_Activities.md)和[学生交互实施](../engineering/implementation/student_interaction/Student_Interaction_Implementation.md)为准。两端的变更范围见[联合实施 §8](../engineering/implementation/Joint_Implementation_Design.md#8-页面入口和操作验收)。[早期领域概念设计](../../../concept-design/DeerMind_Domain_Space_Design_v1.8.md)仅供追溯。

此前领域模型批次的截图、逐文件版本和检查结果见[交付记录](assets/domain-model-v0.1/review.json)及[登记§68](../../DECISIONS.md#68-domain模型修订与m1原型同步)。旧截图按采集时的版本读取。

早期[闭环检查](../README.md#6-主流程闭环检查2026-11-09)按原批次保留。当前用[验证计划](../validation/Validation_Plan.md)对照课程发布、用题、评价及复测，单独报告原型、试点和真实学习效果。

按年度和批次查阅[决定登记](../../DECISIONS.md)。§140 标识课程方案的替代关系。技术契约按[工程写作规范](../../../top/DeerMind_System_Design_Writing_Standard.md)展开。

[历史登记 §69](../../DECISIONS.md#69-评价候选范围与kc直接检验路径补齐)和[原领域设计 §4](../engineering/modules/Domain_Space_Design.md#4-知识任务与前置依赖)用于追溯旧方案。本轮对每个保留的 KC 生成一个知识理解任务，按来源绑定。知识运用任务的表现不计入 KC 掌握情况。

## 修订记录

| 版本 | 日期 | 修改 |
| :--- | :--- | :--- |
| v0.42 | 2026-11-14 | 同步现行引用与文档导航；不改变其余模型或历史结论。本轮仅改文档；完整记录见MVP决定登记§69。 |
| v0.43 | 2026-11-15 | 更新规格口径及原型未修改的边界。本批仅修订文档，见MVP决定登记§76。 |
| v0.44 | 2026-11-15 | 同步产品规格版本、工程入口及资产边界。仅修订文档，见MVP决定登记§77。 |
| v0.45 | 2026-11-15 | 统一事件事实源、正文来源及查询投影，承接同事务写入与按需订阅；见MVP决定登记§96。本轮仅修改文档。 |
| v0.46 | 2026-11-23 | 同步 Task 正文及目标文字范围 |
| v0.47 | 2026-11-28 | 同步教材领域模型 v1.8 及提炼工作台入口 |
| v0.48 | 2026-12-01 | 增加领域模型调整专项入口，标明方案处于讨论阶段 |
| v0.49 | 2026-12-02 | 同步领域题库专项的实施设计评审状态与试点入口 |
| v0.50 | 2026-12-02 | 补充教材 KC 与 Task 提炼判据和实际反例的入口 |
| v0.51 | 2026-12-03 | 将课程独享领域模型和题库的取舍纳入专项目录 |
| v0.52 | 2026-12-03 | 登记《分数除法》试点，部署记录见专项 §6 |
| v0.53 | 2026-12-11 | 明确业务、交互、提炼与历史试点各自的维护位置。 |
| v0.54 | 2026-12-11 | 同步内容规格版本及筛选后单元覆盖复核入口。 |
| v0.55 | 2026-12-12 | 增加 KC 与 Task 关系调整专项入口。 |
| v0.56 | 2026-12-16 | 登记基准题专项及迁移、检索的维护分工。 |
| v0.57 | 2026-12-16 | 登记检索底座及交互、基准题与检索专项的职责和版本。 |
| v0.58 | 2026-12-18 | 增加领域模型提炼流程优化专项入口。 |
| v0.59 | 2026-12-20 | 按本轮主线更新提炼、关联、评价及发布规则的维护位置，区分历史清单。 |
| v0.60 | 2026-12-20 | 按领域模型、题库、交互和跨主题检索划分职责，补充归档与交接路径。 |
| v0.61 | 2026-12-20 | 同步阶段一评审范围及提炼裁决入口。 |
| v0.62 | 2026-12-22 | 补充四专项验收与业务设计之间的查阅路径。 |
| v0.63 | 2026-12-22 | 同步整体规划评审与阶段二开发状态。 |
| v0.64 | 2026-12-23 | 增加模型管理专项、原型和实施跟踪入口。 |
| v0.65 | 2026-12-23 | 记录模型管理上线及验收状态。 |
| v0.66 | 2026-12-23 | 增加学生端错题本专项需求评审入口。 |
| v0.67 | 2026-12-26 | 同步错题本职责调整，明确与正式评价的边界。 |
| v0.68 | 2026-12-26 | 增加错题本原型入口，更新专项评审状态。 |
| v0.69 | 2026-12-26 | 登记题型专项和错题本实施前提，阶段进度统一查交付计划。 |
| v0.70 | 2026-12-26 | 对齐题型交付状态，标明错题本业务规则和原型的覆盖范围。 |
| v0.71 | 2026-12-26 | 更新学生端错题本原型入口与评审范围。 |
| v0.72 | 2026-12-26 | 错题本原型 v0.2 评审通过，补充工程设计与交付入口。 |
| v0.73 | 2026-12-26 | 同步错题本终审修订和签收状态。 |
| v0.74 | 2026-12-26 | 错题本工程设计与实施规划获批。登记题型验收交接与测试环境逐题确认授权。 |
| v0.75 | 2026-12-27 | 更新题库切换、正式检测收录和读图验证记录。实拍样本待验。 |
| v0.76 | 2026-12-27 | 登记错题本上传、讲练、选题及三屏联合验收，实拍待验。 |
| v0.77 | 2026-12-27 | 记录错题本阶段 5 两张生成图的真实链路验收及实拍测试边界。 |
