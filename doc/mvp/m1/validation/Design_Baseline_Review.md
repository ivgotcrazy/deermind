# M1 第一单元设计基线审查

> **版本** v0.4 · 2026-12-22<br>
> **状态** 阶段一验证及问题处置已通过评审，提炼 P3 设计待评审。<br>
> **范围** 12 份主设计、2 份关联设计。另核对实施计划、提炼验收、目录和原始证据。<br>
> **维护** Codex 记录本次审查。后续进度只更新[实施与交付计划 §1.13](../engineering/Delivery_Plan.md#m1-roadmap)及对应验证记录。<br>
> **修订说明**：注明原评审口径与新实施范围的差异，保留阶段一版本和历史结论。<br>
> **版本说明**：下表保留自查时的 14 份版本。链接按新目录定位，最新职责见[产品目录](../design/README.md)与[工程目录](../engineering/README.md)。

**结论**　设计可以作为阶段二讨论的输入。第一单元本地合稿已通过评审。正式自动稿审核比例未知，新流程尚未完成整单元发布和学生端联验。2026-12-20 阶段一通过，进入[提炼实施设计](../engineering/implementation/Domain_Model_Extraction_Implementation.md)。下表是设计整理时的基线，不代表此后新增分册已经获批。

## 1. 本次纠正了哪些会影响实施的分歧

| 原有分歧 | 统一后的判断 | 如何验证 |
| --- | --- | --- |
| 联合设计要求逐项独立复核，验收仍按缺轮判失败 | 取消独立提纲。按节识别教学意图和对应节点，KC 与知识运用任务分路提炼、各自归并。原 13、12 条按职责使用。按 A-34 暂停单项独立自动复核、自动修正，保留程序检查和人工整体核对 | 用第 3 页追查图示能力是否有承接，用第 5 页区分法则和推导。业务必需步骤中断记未验证 |
| 用到某个知识就视为直接考查，旧前置方向限制仍在 | 每个保留的 KC 生成一项知识理解任务，按来源绑定。知识运用任务另记教学运用关系。两类任务均可作前置，须有依据且全图无环 | [合稿](Unit1_Model_Review.md)中只选 n34.A2 不能得到 K07 的掌握结论。允许 n34.A1 作为 U07 的前置，反向再连成环须拦截 |
| 能力要求、题面作答指令、理解专问混用 | 独立和迁移检验同一组能力要求。知识理解任务不再单设理解。知识运用任务有独立的理解增量时才能单设。理解专问按全部理解要求整体判断 | n33.T1 要能自行确定所乘的数，不额外要求背诵通则。合稿 9 项运用均未单设理解，专项判读使用独立构造样本 |
| 把自动检查通过、类型排除和管理员确认混为一项 | 每张拟采用的独立题与迁移题都要管理员确认。只有初判不适用的类型才反向复核。两轮都有充分排除依据才可自动排除，人工排除也须逐类留证 | [迁移样本](Unit1_Transfer_Sample.md)中程序接受的两张首稿均应退回。A、B、C 全部有据排除才能关闭迁移。生成失败或本轮缺 C 正例都不能据此关闭 |
| 离线实验、隔离部署、正式验收混在一起 | 评审状态按证据所属版本和范围记录。阶段二在人工修改前冻结自动稿。阶段三逐张确认题卡，另行计数 | 见[提炼验收 §3](KC_Task_Acceptance.md#3-审核项比例)。原评审采用审核比例门槛。按 12 月 22 日[整体规划](../engineering/Delivery_Plan.md#m1-closeout)，本轮保留原稿及无绑定缺口，不按比例放行 |

## 2. 逐份核对结果

前四份分别维护四个专项。基准题和迁移类型贯穿提炼、发布与用题。工程分册维护各自的实现约定，联合设计维护交接条件。最后两份关联设计限定任务与评价语义。下表版本固定为本次审查时的快照。

| 序号 | 文档 | 负责的决定 | 证据和未完成部分 |
| --- | --- | --- | --- |
| 01 | [领域模型提炼 v0.39](../design/model/Domain_Model_Extraction.md) | 意图、两路提炼、归并、按 KC 生成理解任务、关联校正 | 本地合稿已评审。第 8 章仅为工程设计大纲 |
| 02 | [交互活动 v0.118](../design/interaction/Interaction_Activities.md) | 学习入口、活动树、教学计划、检测、记忆与恢复 | 原型已评审。当前任务、基准题和学生空间尚未联调 |
| 03 | [检索专项 v0.42](../design/Retrieval_Scenarios.md) | 42 个场景的授权、精确读取、取全和候选选择 | 已有局部近邻与课程实验。真实采纳、个人隔离及故障降级待验 |
| 04 | [Prompt Lab v0.5](../engineering/tools/Prompt_Lab.md#lab-progress) | 单步探索、正式快照、共享裁决与局部回放 | E1、E2 离线验证，E3 已用于第一单元。重复性与正式多步等价尚未证明 |
| 05 | [基准题 v0.21](../design/items/Independent_Anchor_Items.md) | 生成、盲解、复核、确认、替换及使用 | [独立题抽样](Unit1_Anchor_Sample.md)四张首稿都经修订，修订卡仅供离线参照 |
| 06 | [迁移类型库 v0.7](../design/items/Transfer_Type_Library.md) | A 跨表征解读、B 干扰信息辨别、C 输入类别变化 | A、B 有人工样例，C 正例待验。各任务的迁移开关仍待正式建题 |
| 07 | [检索底座 v0.2](../engineering/foundations/Retrieval_Foundation_Design.md) | 业务交接、索引、编码、查询、追踪及恢复 | [1a](Batch_1a_Course_Retrieval.md)验证部分课程路径。个人检索、真实消息投递和负载仍待验 |
| 08 | [联合实施设计 v0.9](../engineering/implementation/Joint_Implementation_Design.md#9-执行次序和退出条件) | 跨专项合同、发布事务、依赖顺序和退出条件 | [批次 0](Batch_0_Technical_Validation.md)及[1b](Batch_1b_Anchors.md)只证明所列场景，不能跳过正式草稿验收 |
| 09 | [学生交互实施 v0.4](../engineering/implementation/student_interaction/Student_Interaction_Implementation.md) | 业务流程、页面与联验用例 | 以身高题验证第二问、换题检测和回看原答，待实机贯通 |
| 10 | [客户端合同 v0.4](../engineering/implementation/student_interaction/Student_Interaction_Contracts.md) | 受理、检测原页、图片、回执及重试 | 浏览器试验不能代替电脑和平板的真实复制、重进和相机验证 |
| 11 | [数据与数据库 v0.4](../engineering/implementation/student_interaction/Student_Interaction_Data.md) | 活动、作答、接触、评价事实与派生索引 | 0058、0059 已有课程索引和基准题存储，学生事实及个人检索待接入 |
| 12 | [AI 执行 v0.4](../engineering/implementation/student_interaction/Student_Interaction_AI.md) | 教学决策、供题、判读、工具和执行约束 | 已核对现行绑定。实验升版不能代替正式接线、预算和重试验证 |
| 13 | [知识与任务关系 v0.4](../design/model/KC_Task_Relationships.md) | 两类任务、三种关系、KC 掌握归属 | 合稿已核对关系，前置自动建议仍有误连、漏连及环，需保留人工调整 |
| 14 | [Task、Claim 与评价 v0.23](../design/model/Task_Claim_Assessment.md) | 领域模型定义考什么，发布时派生 Claim，评价模块判证据并更新掌握度 | 已有发布派生。新字段、确认和实际取证路径待联验 |

## 3. 设计与当前实现的差异

| 验证阶段 | 当前证据 | 实施时必须证明 |
| --- | --- | --- |
| 二 · 提炼 | [正式入口](../../../../src/m1/server/src/deermind/bootstrap/book_operation.py#L117)仍注册取证、提纲、旧草稿与判断用途。[领域合同](../../../../src/m1/server/src/deermind/spaces/domain/public.py#L299)仍用旧任务分类和 `requirements`，[前置校验](../../../../src/m1/server/src/deermind/product/materials/teaching_model.py#L100)仍有限制 | 以 `capability_requirements` 贯穿新任务的保存、回读、建题和评价。分清题目作答要求与理解要求。管理员可定位引用、修改关系，成环不能发布 |
| 二 · 正式回放 | 六份判读中的四份尾随多余闭括号。通用入口报错，原响应按[正式解析配置](../../../../src/m1/server/src/deermind/bootstrap/evaluation_operation.py#L289)重放后成功 | 同一用途、同一输入及原始响应，正式流程与回放产生相同裁决。只改某节 KC 时能标记受影响的下游，不误重跑另一条独立支路 |
| 二至四 · 检索 | [任务索引](../../../../src/m1/server/src/deermind/product/materials/retrieval.py#L118)仍读取旧完成条件。已有[课程索引](../../../../src/m1/server/src/deermind/foundation/retrieval/index.py#L24)和[逐条编码](../../../../src/m1/server/src/deermind/foundation/retrieval/worker.py#L75) | 修订后按当前版本追平，确认能力要求可找回。查全不受候选数截断。跨空间拒绝，检索失败不能推定无题或未受帮助 |
| 三 · 发布 | [确认范围](../../../../src/m1/server/src/deermind/product/materials/anchors.py#L102)仅强制第一单元独立题，[其他路径](../../../../src/m1/server/src/deermind/product/materials/anchors.py#L387)仍可能自动接受。[升版对照](Unit1_Prompt_Comparison.md)仍有漏判 | 即使自动检查通过，未确认或确认失效也要挡发布。每类有结论，确认绑定角色、任务和当前整卡。沿用[发布时派生](../../../../src/m1/server/src/deermind/product/materials/editions.py#L555)，任一步失败整体回滚 |
| 四至六 · 教学与评价 | [供题合同](../../../../src/m1/server/src/deermind/abstractions/task_supply.py#L26)仍强制 Task。[离线抽样](Unit1_Runtime_Sample.md)同构首稿 4/6 可用，排版空格可绕过排重，渠道与解法核验存在缺口 | 无 Task 可示范或只反馈。取证须有目标内 Task 和一个启用方面。分开核对独立参照、所选迁移类型参照及个人接触史。验证无图像渠道不发自绘题，解法错误、受助或重复作答不误更新 |

## 4. 阶段一评审决定与后续交接

1. **阶段一评审通过。** 已核对[供题及判读抽样](Unit1_Runtime_Sample.md)的反例与处置。六份合成作答和八次帮助、接触对照仅说明这批样本的判断，不能证明真实学生端或整单元达标。
2. **P3 先定职责。** 按[提炼专项 Q6](../design/model/Domain_Model_Extraction.md#q6)列出模型建议、程序可直接判定、须人工处理和必须停止的情况。优先用一条成环前置、一份引用越界和一项无明确归属的缺口检验分工。
3. **再展开 Q7。** 按[第 8 章](../design/model/Domain_Model_Extraction.md#engineering)交付影响分析、模块职责、数据与接口、工作流、Prompt、管理端、追踪及部署恢复设计，同步明确 Lab 的共享边界与快照范围。评审通过后再改正式代码。

本轮保留旧记录、历史规格和实验原件。旧版本的部署状态按当时记录解释。现有 K3s 只在[阶段七](../engineering/Delivery_Plan.md#unit1-joint)隔离演练通过后重建，保留集群外教材源文件和实验成果。

## 5. 本轮自查证据

- **来源与数量。** 核对本地合稿文件及 42 份输入的摘要，全部与复核记录一致。四节共 22 条意图，11 个 KC、11 个知识理解任务、9 个知识运用任务、31 条能力要求。逐任务检查通过、未通过、证据不足三类纸面判例均有记录，共 60 例。原始快照仍保留生成时的“待评审”标记，后续评审决定见[合稿记录](Unit1_Model_Review.md)。
- **关系与反例。** 核实 11 条直接考查、19 条教学运用、8 条前置。按前置排序覆盖全部 20 项任务。在内存副本给 n34.A1 增加前置 n34.A2 后能检出环，未写回原稿。此项只验证示例，正式管理端的拦截和定位待验。
- **文档检查。** 核对版本与修订记录、本地路径、章节锚点、行号范围和表格列数。9 个 JSON 示例可解析，9 张 Mermaid 图在本机浏览器中均生成了有效尺寸的 SVG。未运行收费实验、写入业务数据或重新部署。

## 修订记录

| 版本 | 日期 | 变更 |
| --- | --- | --- |
| v0.1 | 2026-12-20 | 核对本轮 14 份设计，登记证据、实现差异和阶段二设计输入。 |
| v0.2 | 2026-12-20 | 更新分册导航和关联引用，区分当前设计与交付基线。 |
| v0.3 | 2026-12-20 | 记录阶段一通过范围及 P3 交接，保留原审查版本清单。 |
| v0.4 | 2026-12-22 | 注明原评审口径与新实施范围的差异，保留阶段一版本和历史结论。 |
