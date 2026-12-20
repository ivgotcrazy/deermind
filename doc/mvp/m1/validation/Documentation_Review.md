# M1 课程模型与评价文档自查记录

> **版本**：v0.2<br>
> **文档性质**：版本清单、规则交叉检查及既有证据覆盖范围<br>
> **状态**：文档与仓库静态核对完成，待评审<br>
> **上游依据与基线**：决定登记 §140、工作区修订前快照和第一单元重建记录<br>
> **维护责任**：Codex 维护本批对照结果，产品取舍由用户确认<br>
> **评审记录**：本批尚未进行用户评审<br>
> **写作规范**：[设计文档规范 v1.1](../../../top/DeerMind_Design_Document_Standard_v1.1.md)<br>
> **更新日期**：2026-12-20<br>
> **修订说明**：同步设计文档路径，保留原验证范围、版本及结论。<br>

**结论**　课程归属、任务定义、题目用途、单次评价和掌握度已有统一的现行定义。原来分散在专项讨论、旧原型及交付记录中的规则，按适用版本标明。共检查 50 份 Markdown，修订 39 份已有文档，新增本记录和[设计与实现差异清单](Design_Implementation_Gaps.md)，保留 9 份原文。文档审阅和产品验收分别进行。

- **主线**　[决定 §140](../../DECISIONS.md#m1-course-assessment)说明取舍，[PRD](../PRD.md)规定产品范围，[内容与模型规格](../design/Content_and_Model_Reference.md)统一业务定义，[交互规格](../design/interaction/Interaction_Design.md)规定两端行为。
- **交付**　[工程目录](../engineering/README.md)分配模块和契约责任，[实施计划 §1.12](../engineering/Delivery_Plan.md#112-课程能力题库与评价)记录批次，[验证计划](Validation_Plan.md)规定如何验收。本轮新发现的问题查差异编号 G01–G08。
- **证据边界**　本次复核工作区及已有记录。未启动服务、重跑解析、登录集群或补录学生作答。下文涉及 K3s 的数据均来自此前的走查，不能推断任意时刻的线上状态。

## 1. 自查方法与结果

| 检查 | 做法 | 结果 |
| --- | --- | --- |
| 文档边界 | 枚举 `doc/mvp/m1` 下的 Markdown，加上 MVP 入口、决定登记和 M1 源码入口 | 47 份 M1 目录文档与 3 份关联入口。只改适用的文档，另 9 份见 §5 |
| 版本 | 以本轮开始时的工作区内容为基准，对照页头、日期和最后一条修订记录 | 原有版本的 38 份逐份递增。源码入口首次登记 v0.1，两个新报告均为 v0.1。课程数据版本及 Helm 修订另记 |
| 编号 | 对照 PRD 需求编号、验收表和课程验证场景 | M1-R01–19 在 19 个验收编号中都有归属。R19 对应 A18，学习用时已后置。A19 保留整册验收。V-T01–15 为本批课程验证场景 |
| 定义与判据 | 对照[提炼清单](../../archive/2026-12-20-m1-design/Domain_Model_Revision_Checklist.md#criteria)与[知识规则 L35–72](../../../../src/m1/server/src/deermind/product/materials/knowledge_admission.py)、[任务规则 L29–60](../../../../src/m1/server/src/deermind/product/materials/task_admission.py) | 知识 13 项、任务 12 项编号及顺序一致。复查不适用条件、两轮理由、出处、缺项与合并。实际逐条判断质量仍需看样本 |
| 契约与数据 | 核对模块分册、仓库 OpenAPI、[迁移目录](../../../../src/m1/server/migrations/versions)与[数据库总册](../engineering/Database_Design.md) | 六个业务 schema 加迁移记录合计 122 表、1,152 列。9 个 HTTP 核心示例做结构核对。依据查询的可空键与实际序列化另见 G04。未查线上数据库 |
| 文件结构 | 检查相对文件链接、标题锚点和显式锚点，反查目录外引用，核对表格列数、围栏和 JSON | 本批本地引用、锚点、各表列数和围栏通过。71 个 JSON 代码块可解析。另查目录外 87 处指向本批的锚点。未测试外网可达性或逐图渲染 |
| 源码保护 | 比较本轮前后 `src/m1` 中 2,277 个源码、测试、脚本和配置等文件的路径与内容指纹，检查文档差异中的空白错误 | 指纹相同。本轮没有修改可执行文件、部署配置、生成合同或测试数据。工作区原有改动予以保留 |

## 2. 横向核对过的业务规则

| 从哪里查起 | 向下核对到哪里 | 修订中纠正或澄清的内容 |
| --- | --- | --- |
| D01 原件与教材 | 教材专题、工作台、版本发布、题库来源 | 讲解、原理、练习和小问保留必要语义。教材原页疑点与模型发布阻断项分开。自动稿和人工核对稿分别计数 |
| D02 知识与任务 | 领域模型、准入规则、审核详情 | 课程独享模型与题库。同版知识任务与 KC 一一对应，综合任务经前置任务表达依赖。Task 写名称、描述、完成要求、评估要求。题内解法不变成 Task 的固定方法 |
| D02 题库与供题 | 题目核验、学生预览、Domain 供题和存储 | 区分入库、核验、当前可供版、当次适用性、实际出示和作答。教材原题缺判据可用于非评价，正式评价检查所选单元。临时题在被采纳时登记，重复生成不得绕过核验 |
| D03 评估与目标 | 评估标准、目标草稿与发布、空间快照 | 同一模型可有多套标准，每套每项任务一份 Claim。学习目标选择整项任务，不能裁剪。新版本不改写旧空间 |
| D04 讲解与练习 | 教学活动、实际呈现、帮助、提交和反馈 | 学生通过对话控制意图，讲解中可练习。能否取证取决于出示内容、资格和提交。多轮检测不得提前给出干扰后续独立作答的解答 |
| D05 提交与评价 | 单题核对、证据、概率、消息和恢复 | 只对本次一个 Task 的一个方面更新一次。理解另出原理专问。迁移只改变指定条件，完成要求保持完整。局部正确可反馈，不跨题拼接或连带更新前置任务 |
| D06 保持与追溯 | 查询投影、复测提示、活动回看及后台证据 | 各计分方面随时间衰减。保持本身不计分。通用主动任务和现有复测卡区分。分开处理待评价、未观测、答错与技术缺口 |

**典型冲突的复核。** 原有材料曾把教学机会直接写成学习转移，也曾允许一次局部表现分别为多个任务取证。现行规则已同步到主规格、总体设计、评价与交互流程和事件表。挪到历史说明的 `method_id`、旧学习转移、预配关系及模型试验只解释原版本，不能作为新功能的验收要求。

**数值反算。** 依[正式公式](../design/Content_and_Model_Reference.md#418-概率计算学习转移与共享参数)独立复算。先验 0.50，失误率 0.15，猜中率 0.25。无时间间隔的两次正证得到 0.772727 和 0.920382，随后三天无新观测得到 0.893046。三项 98%、97%、75% 的均值恰为 90%，Task 达标。目标内另有未达标任务时整体仍未达标。核对了[作答更新 L80–114](../../../../src/m1/server/src/deermind/spaces/evaluation/mastery.py)及[查询计算 L155–207](../../../../src/m1/server/src/deermind/spaces/evaluation/goal_calculation.py)。这些算例只验证规则和算术，无法证明参数已校准。

## 3. 第一单元证据与复验范围

[修订 322 的重建记录](../../../../src/m1/deploy/environments/local-wsl/evidence/task-assessment/course-bank-rebuild.md)明确，9 张原件覆盖印刷第 2–10 页，自动稿 101 个节点、4 个 KC、6 个 Task。人工核对后发布 105 个节点、6 个 KC、8 个 Task，共 22 条完成要求及 8 份 Claim。8 项均评独立，其中 3 项启用理解、2 项启用迁移。未将这些数目固定为下一批的提炼配额。

独立汇总[逐题 CSV](../../../../src/m1/deploy/environments/local-wsl/evidence/task-assessment/course-bank-inspected.csv)的唯一题目编号，得到教材 32、手工 1、系统生成 9，共 42 道，3 道已核验、39 道待核验。核对记录合计 68 张小问题卡、60 处教材裁图。第一轮 37 道与第二份题单生成后 42 道属于不同截点。重置前 7 个 Task、35 道题的静态匹配结果只作历史分析。

下表中的“记录”均可回查[管理端走查](../../../../src/m1/deploy/environments/local-wsl/evidence/task-assessment/course-bank-ui-review.md)、[学生端走查](../../../../src/m1/deploy/environments/local-wsl/evidence/task-assessment/student-page-review.md)或[前批运行记录](../../../../src/m1/deploy/environments/local-wsl/evidence/fraction-chapter/task-runtime-assessment.md)。一项已有样本不代表该项所有反例都通过。

| 验证编号 | 本轮能核对到的证据 | 下次仍需覆盖 |
| --- | --- | --- |
| V-T01 | 首稿、逐页核对和发布数量。首次解析曾因跨页父节点失败，之后重跑 | 自动稿遗漏、裁图质量、人工耗时与全册分母 |
| V-T02 | 逐条标准、自动提炼数和人工修订后的范围可区分 | 对每一条原始判断独立复判，统计“八折”等前提的误收、遗漏和错误合并 |
| V-T03 | 一个发布目标选两项完整任务、四种活动指引 | 无库存发布、非法裁剪、跨套混用及旧空间保护 |
| V-T04 | 教材原题自动收录、手工题与逐问补判据，管理端核验 | 全版本重投、并发停用与在供版本交替的完整组合 |
| V-T05 | 首轮一题来自题库，四题临时生成。既有独立数据库并发记录 | 跨课反例、重复生成及 [差异清单 §4](Design_Implementation_Gaps.md#4-仍需证据的事项) 的条件矛盾题 |
| V-T06 | 能预览单问。必需图片未呈现时保护性拦截 | 多问联合与完整图题，见 G05、G06 |
| V-T07 | 代码有讲解练习取证入口。重建后的五题均属正式检测 | 同版讲解练习独立提交、受助与未提交对照 |
| V-T08 | 两道理解专问有提交与判定 | 正确计算但机理错误、只复述口诀与证据不足的同题对照 |
| V-T09 | 学生把 24 ÷ (1/5) 算成 100，迁移记反证 | 换条件后完整作答的正例和漏答反例 |
| V-T10 | 旧批次有重复提交记录。本批次第二份题单恢复后仍待确认 | 同版并发提交、连续阻塞后的按序恢复，不能用题单恢复代替 |
| V-T11 | 复算两次正证和三天衰减 | 后续工程回归对照同刻查询和迟到提交 |
| V-T12 | 先验、未测、均值及多个任务的规则与计算路径一致 | 真实空间的未测、部分测量、舍入临界值与混合达标 |
| V-T13 | 已有固定到期时点、暂缓和指定方面检测记录 | 真实跨日、跨端和通用主动任务，见 G07 |
| V-T14 | 首轮五份提交与评价可回看，第二次仅恢复题单 | 判据版本直达、原页指代、实际 HTTP 响应，见 G02–G04 |
| V-T15 | 有解析重跑与重新登录后恢复原请求的记录 | 模型超时、取证不确定、恢复中再次失败及重复消息 |

## 4. 本轮修订清单

以下版本按各册自己的序列递增。路径相对 `doc/mvp/m1`，其他目录显示仓库路径。两个新增报告为本记录和[差异清单](Design_Implementation_Gaps.md)，均从 v0.1 开始。

### 产品与设计

| 文件 | 之前 | 本次 | 修订重点 |
| --- | --- | --- | --- |
| [PRD.md](../PRD.md) | v0.32 | v0.33 | 统一课程归属、Task 级评价、题库复用及学习空间验收。 |
| [README.md](../README.md) | v0.79 | v0.80 | 以课程与任务为入口，区分原型、第一单元实测与尚待验证范围。 |
| [prototype/README.md](../prototype/README.md) | v0.8 | v0.9 | 标明原型对应的旧业务规则、模拟数据和历史采集范围。 |
| [design/Capability_Model_and_Item_Bank.md](../../archive/2026-12-20-m1-design/Capability_Model_and_Item_Bank.md) | v0.36 | v0.37 | 将本轮决定移交正式规格，标明各轮方案与验收的适用日期。 |
| [design/Content_and_Model_Reference.md](../design/Content_and_Model_Reference.md) | v0.32 | v0.33 | 以课程私有题库、任务级 Claim、单题观测和实时掌握度重写主规格，保留历史入口。 |
| [design/Domain_Model_Revision_Checklist.md](../../archive/2026-12-20-m1-design/Domain_Model_Revision_Checklist.md) | v0.4 | v0.5 | 列明 13 项知识、12 项任务标准及发布检查，分隔历史模型验收记录。 |
| [design/Interaction_Design.md](../design/interaction/Interaction_Design.md) | v0.31 | v0.32 | 明确工作台、题库、评估、目标、学习、复测及回看的现行交互和历史截图范围。 |
| [design/Material_Content_and_Learning_Map.md](../design/model/Material_Content_and_Learning_Map.md) | v0.32 | v0.33 | 统一课程、内容版本、知识任务、学习地图和题库的来源关系。 |
| [design/README.md](../design/README.md) | v0.52 | v0.53 | 明确业务、交互、提炼与历史试点各自的维护位置。 |
| [doc/mvp/README.md](../../README.md) | v0.99 | v0.100 | 校正 M1 阅读入口和历史原型的适用范围。 |
| [doc/mvp/DECISIONS.md](../../DECISIONS.md) | v0.139 | v0.140 | 登记 §140，统一课程模型、供题、评价及旧规则适用范围。 |

### 工程总册、业务和客户端

| 文件 | 之前 | 本次 | 修订重点 |
| --- | --- | --- | --- |
| [engineering/AI_Foundation_Design.md](../engineering/foundations/AI_Foundation_Design.md) | v0.37 | v0.38 | 区分教材复核、动态供题与证据判定的模型输入和程序边界，标记首轮预算。 |
| [engineering/API_and_Message_Design.md](../engineering/API_and_Message_Design.md) | v0.6 | v0.7 | 串联教材、题库、任务评价和复测合同，校准已接线回执、协议及生成物位置。 |
| [engineering/Client_Design.md](../engineering/modules/Client_Design.md) | v0.69 | v0.70 | 核对前端目录、业务入口、供题核验、评价回看、恢复和兼容范围。 |
| [engineering/Database_Design.md](../engineering/Database_Design.md) | v0.25 | v0.26 | 对齐课程题库、任务评价与复测的数据关系，补齐至迁移 0054 的变更。 |
| [engineering/Delivery_Plan.md](../engineering/Delivery_Plan.md) | v0.180 | v0.181 | 区分重置后的第一单元试点、前批验证和旧配题试验，按新模型明确 E02 至 E07 的验收边界。 |
| [engineering/Domain_Space_Design.md](../engineering/modules/Domain_Space_Design.md) | v0.30 | v0.31 | 明确课程成员、任务先修、题库核验及运行时按方面供题，标出旧实例合同适用范围 |
| [engineering/Evaluation_Space_Design.md](../engineering/modules/Evaluation_Space_Design.md) | v0.35 | v0.36 | 明确整套 Claim、按单次作答取证、实时衰减、任务均值与主动复测 |
| [engineering/Interaction_Space_Design.md](../engineering/modules/Interaction_Space_Design.md) | v0.37 | v0.38 | 按固定活动指引、任务级练习与检测、复测建议及作答恢复修订交互流程 |
| [engineering/Product_Application_Design.md](../engineering/modules/Product_Application_Design.md) | v0.47 | v0.48 | 修订课程工作台、整项任务选择、目标检查与发布、空间采用和复测交接 |
| [engineering/README.md](../engineering/README.md) | v0.118 | v0.119 | 校准本轮输入版本、课程业务、历史操作与运行事件目录。 |
| [engineering/Source_Organization.md](../engineering/architecture/Source_Organization.md) | v0.18 | v0.19 | 对齐教材处理、独立题库、任务先修及评估定义的源码职责。 |
| [engineering/System_Design.md](../engineering/System_Design.md) | v0.62 | v0.63 | 修订教材与模型时序、学习目标快照、动态用题、单项证据和保持复测。 |
| [engineering/System_Foundation_Design.md](../engineering/foundations/System_Foundation_Design.md) | v0.66 | v0.67 | 按 Task 单次观测说明公共结果键，保留批次与等待语义。 |

### 接口、消息与数据分册

| 文件 | 之前 | 本次 | 修订重点 |
| --- | --- | --- | --- |
| [engineering/database/Business_Domain.md](../engineering/database/Business_Domain.md) | v0.11 | v0.12 | 补齐课程题库两张表，区分核验版本、供题快照和历史配题。 |
| [engineering/database/Business_Evaluation.md](../engineering/database/Business_Evaluation.md) | v0.7 | v0.8 | 对齐任务级 Claim、0053 分项唯一约束及证据去重，区分历史与实时概率。 |
| [engineering/database/Business_Interaction.md](../engineering/database/Business_Interaction.md) | v0.9 | v0.10 | 明确题单、出示快照和作答的评价范围及历史兼容字段。 |
| [engineering/database/Business_Product.md](../engineering/database/Business_Product.md) | v0.17 | v0.18 | 对齐版本生成状态、任务与目标快照，登记历史配题工作表。 |
| [engineering/database/Business_Runtime.md](../engineering/database/Business_Runtime.md) | v0.13 | v0.14 | 登记课程题库事件作用域，按本册字段表复核列数。 |
| [engineering/contracts/Domain_API.md](../engineering/contracts/Domain_API.md) | v0.14 | v0.15 | 记录课程题库的核验、待核验修订与运行时选题，标出旧配题命令的限制。 |
| [engineering/contracts/Evaluation_API.md](../engineering/contracts/Evaluation_API.md) | v0.9 | v0.10 | 明确评估标准、Task 级 Claim 及按方面取证，区分现行查询和历史接口草案。 |
| [engineering/contracts/Event_Facts.md](../engineering/contracts/Event_Facts.md) | v0.23 | v0.24 | 补齐课程题库、教材发布、整套 Claim 与按次出示的事实及投影边界。 |
| [engineering/contracts/Event_Messages.md](../engineering/contracts/Event_Messages.md) | v0.22 | v0.23 | 登记课程题库、活动指引和评估标准事实，对齐动态用题与作答事件。 |
| [engineering/contracts/Interaction_API.md](../engineering/contracts/Interaction_API.md) | v0.10 | v0.11 | 补齐复测、重试与已提交答案回看，修订作答回执及题卡可见内容。 |
| [engineering/contracts/Product_API.md](../engineering/contracts/Product_API.md) | v0.18 | v0.19 | 对齐教材审核、目标整选 Task、当前掌握度、复测建议及空间教材读取。 |
| [engineering/contracts/Runtime_Protocols.md](../engineering/contracts/Runtime_Protocols.md) | v0.9 | v0.10 | 对齐课程题库、目标、作答和复测的请求收据范围，区分 WebSocket 声明与已接线动作。 |

### 验证与工程入口

| 文件 | 之前 | 本次 | 修订重点 |
| --- | --- | --- | --- |
| [validation/README.md](README.md) | v0.9 | v0.10 | 增加文档自查、实现差异与第一单元验收入口。 |
| [validation/Validation_Plan.md](Validation_Plan.md) | v0.10 | v0.11 | 增加 V-T01 至 V-T15 课程场景，更新证据资格、实时衰减、试点与真实学习验证边界。 |
| [src/m1/README.md](../../../../src/m1/README.md) | 无版本 | v0.1 | 补登记本文版本，更新课程试点和验收入口。 |

## 5. 复核后保持原文的九份文件

| 范围 | 处理理由 |
| --- | --- |
| [编码](../engineering/standards/Coding_Standard.md)、[注释](../engineering/standards/Comment_Conventions.md)、[部署基础设施](../engineering/architecture/Infrastructure_and_Deployment_Design.md) | 本轮没有调整工程规范、网络入口或部署拓扑 |
| [AI 数据表](../engineering/database/Business_AI.md)、[Temporal](../engineering/database/Temporal.md)、[Temporal 查询库](../engineering/database/Temporal_Visibility.md) | 业务语义修订未改变这些分册的表定义。供应商和用途约束见 AI 底座 |
| [早期四例试验](Content_Representation_Trial.md)、[第一单元纸面推演](../../archive/2026-12-20-m1-design/Fraction_Division_Task_Assessment_Trial.md)、[阅读样板](../design/visual-sample/reading-focus/README.md) | 保留当时的输入、假设和画面。现行判断由本文开头所列规格及本轮证据确定 |

后续变更先在负责的规格中维护规则，再依次核对界面、服务、合同、存储和验收。若实现尚未跟上，将差异登记到独立清单。保留早期运行的原始证据，不通过改写历史记录消除差异。

## 修订记录

| 版本 | 日期 | 修改 |
| --- | --- | --- |
| v0.1 | 2026-12-11 | 首次记录现行文档、两端与后端交叉复核、验证场景及版本范围。 |
| v0.2 | 2026-12-20 | 同步设计文档路径，保留原验证范围、版本及结论。 |
