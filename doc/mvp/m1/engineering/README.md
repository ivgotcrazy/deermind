# M1 工程设计

> **版本** v0.159<br>
> **状态** Prompt 架构阶段 0–6 已评审通过，专项已收尾，验收限第一单元第一节。评价质量阶段收尾，教学反馈接续 D02。UI 阶段 8 与整单元联合验收仍未签收。<br>
> **维护与评审**：Codex 编写及自检，用户审阅<br>
> **写作规范**：[系统设计文档规范 v1.0](../../../top/DeerMind_System_Design_Writing_Standard.md)<br>
> **更新日期**：2027-01-01<br>
> **修订说明**：Prompt 架构阶段 6 评审通过，按第一节范围收尾，教学反馈专项接续 D02。<br>

从[系统总体设计](System_Design.md)了解两端、业务模块与共用底座怎样协作。从[实施与交付计划 §1.13](Delivery_Plan.md#m1-roadmap)查本轮进度、验证证据和下一项验收。业务规则见[产品设计](../design/README.md)。

**工程交接**　[UI 工程规划 v0.9](implementation/UI_Interaction_Implementation.md#checkpoint)登记标签 `m1-ui-checkpoint-1`、原环境 418 及 F58–F63 分项结果。按[批次](implementation/UI_Interaction_Implementation.md#batches)和[验收条件](implementation/UI_Interaction_Implementation.md#acceptance)补验。[质量专项](../validation/M1_Quality_Review.md#delta)按子专项推进。已通过 [Prompt 架构阶段 6 工程交接 v0.16](implementation/Prompt_Architecture_Implementation.md#phase6)、[12 项处理](../validation/M1_Prompt_Architecture.md#review-trace)、[重建边界](implementation/Prompt_Architecture_Implementation.md#section-reset)和[按批试算](implementation/Prompt_Architecture_Implementation.md#workload)。

## 1. 文档分工

### 本轮实施与验收

| 要解决的问题 | 维护位置 |
| --- | --- |
| 如何确保 Prompt 实验能复现正式调用 | [工程设计](implementation/Prompt_Architecture_Implementation.md) · [基线](implementation/Prompt_Architecture_Implementation.md#baseline) · [分批交付](implementation/Prompt_Architecture_Implementation.md#delivery) · [验收标准](implementation/Prompt_Architecture_Implementation.md#gate) |
| 正式检测如何供题、判题和更新掌握度 | [评价质量专项工程设计](implementation/Assessment_Quality_Implementation.md)落实[五项业务决定](../validation/M1_Assessment_Quality.md#decisions)，含[交付批次](implementation/Assessment_Quality_Implementation.md#delivery)和[验收用例](implementation/Assessment_Quality_Implementation.md#tests)。[v0.2 复审对应表](implementation/Assessment_Quality_Implementation.md#review)已确认，见[实施记录](../validation/Assessment_Quality_Progress.md) |
| 怎样确认四个专项全部完成 | [八阶段与专项签收](Delivery_Plan.md#m1-closeout)列交付条件，[联合交接](implementation/Joint_Implementation_Design.md#104-专项交接与结项)列失败处置，[验证计划](../validation/Validation_Plan.md#joint-evidence)列留证方式 |
| 怎样从教材生成可核对的模型草稿 | [提炼实施设计](implementation/Domain_Model_Extraction_Implementation.md)落实[裁决分工](../design/model/Domain_Model_Extraction.md#q6)，覆盖正式执行、人工复验、检索与 Lab 回放 |
| 教材怎样变成可发布的课程，学生作答怎样进入评价 | [联合实施设计](implementation/Joint_Implementation_Design.md)维护跨模块依赖、发布事务和联合验收。第 9 节将业务阶段对应到工程批次 |
| 题型怎样贯通建题、供题、判题及错题本 | [题型专项工程设计](implementation/Question_Types_Implementation.md)记录题卡、供选与提交合同。按[九项评审用例](implementation/Question_Types_Implementation.md#review-cases)核对[联合实测](implementation/Question_Types_Implementation.md#question-types-live)，通过后交接[错题本第 0 阶段](../design/interaction/Mistake_Notebook.md#stage-0) |
| 错题怎样入本、重做和影响选题 | [错题本工程设计](implementation/Mistake_Notebook_Implementation.md)说明题库与个人来源的边界、[题库重建](implementation/Mistake_Notebook_Implementation.md#rebuild)、[六阶段交付与 42 项场景验收](implementation/Mistake_Notebook_Implementation.md#plan)。学生端以[原型 v0.2](../design/visual-sample/mistake-notebook-v0.2/index.html)为准，执行进度见[交付计划](Delivery_Plan.md#mistake-notebook-plan) |
| 学生怎样开始、继续学习，怎样作答、检测和恢复 | [学生交互实施](implementation/student_interaction/Student_Interaction_Implementation.md)维护流程和验收。配套分册分别列出[接口与消息](implementation/student_interaction/Student_Interaction_Contracts.md)、[数据与数据库](implementation/student_interaction/Student_Interaction_Data.md)、[AI 执行与 Prompt](implementation/student_interaction/Student_Interaction_AI.md)的拟议变更 |
| 哪些规则改变了工程要求 | 从[领域模型提炼](../design/model/Domain_Model_Extraction.md#engineering)、[基准题](../design/items/Independent_Anchor_Items.md)、[交互活动](../design/interaction/Interaction_Activities.md)和[检索场景](../design/Retrieval_Scenarios.md)查业务依据。[设计基线审查](../validation/Design_Baseline_Review.md)列出与现有实现的差异 |
| 怎样复查模型输入、原始响应和判断结果 | [Prompt Lab](tools/Prompt_Lab.md#lab-batches)按五批交付正式快照、共享裁决、局部执行、诊断工作台与图文全流程。[工具说明](../../../../src/m1/quality/prompt_lab/README.md)维护命令用法。正式教学独立运行 |

### 架构、模块与共用底座

| 目录 | 分册与职责 |
| --- | --- |
| `architecture/` | [源码组织](architecture/Source_Organization.md)维护代码依赖、测试和工程资产。[基础设施与部署](architecture/Infrastructure_and_Deployment_Design.md)维护外部服务、启动、配置、观测与维护 |
| `modules/` | [产品业务](modules/Product_Application_Design.md)管理身份、教材、目标和学习空间。[客户端](modules/Client_Design.md)维护学生端与管理端的页面状态、渲染和恢复 |
| `modules/` | [领域空间](modules/Domain_Space_Design.md)维护课程定义、题库和用题核验。[交互空间](modules/Interaction_Space_Design.md)组织教学、检测和主动任务。[评估空间](modules/Evaluation_Space_Design.md)判定证据、更新掌握度和目标结果 |
| `foundations/` | [公共运行](foundations/System_Foundation_Design.md)负责接入、事件、派发与恢复，[§6.1](foundations/System_Foundation_Design.md#61-必记日志与存储)给出日志示例。[AI 底座](foundations/AI_Foundation_Design.md)管理模型与工具执行。[检索底座](foundations/Retrieval_Foundation_Design.md)维护派生索引、编码和候选检索 |

### 接口、存储与工程规范

| 入口 | 查什么 |
| --- | --- |
| [API 与消息总册](API_and_Message_Design.md)及 [contracts/](contracts/) | 公开请求、响应与运行协议。[事件消息](contracts/Event_Messages.md)定义信封和动作字段，[事件正文](contracts/Event_Facts.md)定义完整事实及来源。已接入的 HTTP 接口按[生成的 OpenAPI](../../../../src/m1/contracts/generated/http/openapi.json)和处理入口核实 |
| [数据库总册](Database_Design.md)及 [database/](database/) | 分库、存储规则和数据字典。表、字段、物理约束、索引与关系图由数据库分册维护，业务含义与事务边界由所属模块维护 |
| `standards/` | [编程规范](standards/Coding_Standard.md)与[后端注释规范](standards/Comment_Conventions.md)用于编码和审阅。[Prompt 规范](standards/Prompt_Standard.md)与[复核规则规范](standards/Review_Rule_Standard.md)用于设计、升版和样例验收 |

查前批实现时，按下文 §5–7 定位 AI Operation、跨模块事件和普通处理，再按[实施计划](Delivery_Plan.md)中的 E01–E07 编号核对[环境与交付记录](../../../../src/m1/deploy/environments/local-wsl/README.md)。新版流程通过业务验收后再同步既有设计分册。

快速查阅前批索引　[AI Operation](#5-m1-operation总目录) · [跨模块事件](#6-跨模块事件目录) · [普通业务处理](#7-普通业务处理目录)。

正式前端采用 Vue 3、TypeScript 和 Vite。学生端使用 shadcn-vue 和 Tailwind CSS，管理端使用 Element Plus。两个入口共享生成的 HTTP 合同。

编码、脚本及配置统一遵循[编程规范](standards/Coding_Standard.md)，通过`src/m1/scripts/check.sh`及`test.sh`检查。工具检查后仍逐文件review可读性和失败边界。

## 2. 设计输入与历史参考

| 前批基线输入 | 当时版本与作用（链接定位当前修订） |
| --- | --- |
| [PRD](../PRD.md) | v0.33 · M1 业务需求及验收范围 |
| [内容与模型规格](../design/Content_and_Model_Reference.md) | v0.34 · 课程版本、单题评价、实时概率及保持 |
| [交互规格](../design/interaction/Interaction_Design.md)及[原型](../prototype/README.md) | 交互 v0.32 · 两端课程流程。原型按历史试验查阅 |
| [验证计划](../validation/Validation_Plan.md) | v0.12 · 逐项验收、样本边界和效果验证 |

前批教材内容、领域模型、评估标准及目标的发布链见[工作台专题](../design/model/Material_Content_and_Learning_Map.md)。旧方法字段、实例归类、静态配题和独立保持判据仅按历史适用范围解读。技术标识可继续出现于接口或迁移。当前业务是否接受某种写入须看服务端规则。

分层依据见[已确认方向](../../DECISIONS.md#31-m1系统设计首轮实现草案)；领域与评价语义分别参考[Domain v1.8](../../../concept-design/DeerMind_Domain_Space_Design_v1.8.md)、[Evaluation v1.11](../../../concept-design/DeerMind_Evaluation_Space_Design_v1.11.md)，AI 执行边界参考[AI Native 原则](../../../top/DeerMind_AI_Native_Architecture_Principles_v0.7.md)。具体 M1 规则以产品输入和后续已确认决定为准。

旧工程稿已进入[归档](../../archive/2026-11-11-before-swdd/README.md)，含精确原文 ZIP、SHA-256 清单和可读副本。旧稿只供参考；重建时未直接复制旧稿正文，后续确认的选型与职责按各次决定登记更新。旧稿中的 Python、数据库、框架、调度和代码目录均不因归档或重建获得批准。

## 3. 本轮必须承接的实现与复测要求

下表是前批产品规则与工程设计的对应索引。本轮变更按[联合实施设计](implementation/Joint_Implementation_Design.md)和[基线审查](../validation/Design_Baseline_Review.md)核对。字段、算法和异常在责任文档中展开，不在此另写一套合同。

| 产品输入 | 主要设计位置 | 需要写出的工程内容 |
| --- | --- | --- |
| PRD R01、R17：身份与必要确认 | [产品业务](modules/Product_Application_Design.md)、[公共运行](foundations/System_Foundation_Design.md) | 预置账号、简单登录、固定两角色及必要确认；本人空间隔离与后台授权，不建设完整权限平台 |
| R02–03 教材 | [产品业务](modules/Product_Application_Design.md)、[AI 底座](foundations/AI_Foundation_Design.md) | 原件和版本、结构化解析、独立核对、树内修订及发布收题 |
| R04 模型 | [Domain](modules/Domain_Space_Design.md)、[产品业务](modules/Product_Application_Design.md) | KC 与任务准入、来源、配对、任务依赖和发布隔离 |
| R05、R08、R10 标准与选用 | [Evaluation](modules/Evaluation_Space_Design.md)、[产品业务](modules/Product_Application_Design.md) | 整套标准、完整任务、配置冻结、空间按发布版本选用 |
| R06、R11–13、R16：活动与检测 | [Interaction](modules/Interaction_Space_Design.md)、[客户端](modules/Client_Design.md) | 四类配置及活动森林、busy与停止、整条回复、先关轮再帮助、正式提供事实及恢复 |
| R07：题目准备与运行供题 | [Domain](modules/Domain_Space_Design.md)、[Interaction](modules/Interaction_Space_Design.md) | 题库版本独立核验。按用途、方面及接触记录检索和检查，生成题当次采用后自动登记待核验 |
| R14、内容§4.16–4.21：Evidence、概率与目标 | [Evaluation](modules/Evaluation_Space_Design.md) | 证据资格与防重、启用方面同刻均值、目标结果和衰减后的复测需要 |
| 事件唯一事实源（登记§96） | [事件正文](contracts/Event_Facts.md)、[公共运行§2](foundations/System_Foundation_Design.md#2-全局事件的追加与查询)、[数据库](Database_Design.md) | 完整事实、生产者共同事务投影、订阅和历史接续、无副作用重建；消息和结果不能是独立事实源 |
| R09、R14、交互§3：运行及依据追溯 | [Evaluation](modules/Evaluation_Space_Design.md)、[公共运行](foundations/System_Foundation_Design.md)、[产品业务](modules/Product_Application_Design.md) | 原始事件、派生依据和结果的授权查询；事件只追加 |
| R15 主动任务 | [互动](modules/Interaction_Space_Design.md)、[产品业务](modules/Product_Application_Design.md) | 对照通用 E06 计划及已接入的到期查询，核查暂缓和指定方面复测 |
| R18、验证§1–3：AI 与质量 | [总体§6.6](System_Design.md#66-已确认的读取工具与越权边界)、[AI 底座](foundations/AI_Foundation_Design.md)、[公共运行](foundations/System_Foundation_Design.md#5-授权执行与访问隔离)、[实施计划](Delivery_Plan.md) | Operation选材、工具及业务校验，底座通用授权与越权拦截；识别、失败和成本沿基础设施设计；确定性、接线、交互及语义验证分开 |

整册教材建模是 M1 交付范围，以第一单元“分数除法”验证当前课程流程，保留“增加四分之一”作为讲解示例。R19／A18的学习用时功能整体后置，不再分派M1工程章节。Evolution、错误评价纠正、历史重算和跨版本演进按现有决定后置，正常失败重试、事件时间、保持及主动任务时间条件仍需设计。

## 4. 推进与审阅

以下保留 E01–E07 的设计和审阅安排，当前阶段按[交付计划](Delivery_Plan.md#m1-roadmap)推进。

[总体主流程](System_Design.md#4-主流程的跨模块协作)、[已确认选择](System_Design.md#721-已确认的总体选择)和[收口检查](System_Design.md#722-总体收口检查)作为模块设计输入，不在此复制技术选型和确认状态。详细设计按模块展开对象、处理、接口和存储；具体模型、量化验收及跨模块机制未决仍由原责任文档承接，不能在编码时无记录地决定。

| 顺序 | 讨论范围 | 本轮要形成的输出 |
| --- | --- | --- |
| 1：已形成主流程边界 | 初始化、教材准备与领域融合、课程选用、学习检测、评价及教学接续 | 明确谁发起、各模块处理什么、读取和保存什么、如何传递事件及返回结果；核对AI取材、依赖等待和关键业务分支 |
| 2：作为输入 | [总体收口检查](System_Design.md#722-总体收口检查) | 保留未决及验证责任，不重复以总体未确认阻塞已获准的详细设计 |
| 3：当前 | 模块详细设计接收与实施准备 | 按[计划§2—3](Delivery_Plan.md#2-开工门槛)接收E01合同与所需候选；开发进度只在计划§1维护 |

总体当前状态只在§7.2维护；[收口检查](System_Design.md#722-总体收口检查)承接详细设计与验证事项，量化验收由责任文档提出、用户确认，见[实施计划§4.4](Delivery_Plan.md#44-量化验收的提出与确认)。原有Operation及字段不因索引补齐而自动获批。

E01—E07 继续表达已确认的实现顺序，见[原决定](../../DECISIONS.md#27-m1主流程简化与工程实施顺序)；设计文档交叉推进，不按九本文件逐本写完。每轮说明实际交付、当前未决和下一步，不把目录稿算作方案完成。

前批 E01 先审阅[小增量与进度规则](Delivery_Plan.md#12-小增量的执行与进度规则)，再按[计划§3](Delivery_Plan.md#3-待确认清单)接收E01-01所需配置。事件共同验收见[计划§4.2](Delivery_Plan.md#42-各增量必须覆盖的场景)；各功能随所属小增量验证，不延至整阶段评审。

## 5. M1 Operation总目录

本节及 §6–7 供定位前批工程机制。提纲和逐项判断是原有流程。本轮按[提炼实施设计](implementation/Domain_Model_Extraction_Implementation.md)核实正式接入范围。

**Operation封装一项AI业务能力。** 它由所属业务模块或Space组织上下文、模型与工具调用、业务步骤及结果校验。普通查询、保存、活动控制和确定性计算通过API或消息处理，不因多步骤、异步执行或使用Temporal而成为Operation。

API和消息承载两类请求：普通入口直接调用相应处理器；AI入口才派发Operation。一次AI能力可以复用已有结果或走确定性分支，不要求每次调用LLM。内部函数、单次模型调用和摘要步骤不逐个登记Operation。下列名称用于合同定位，不预定HTTP路径或新增前端入口；具体接口仍待审。

### 5.1 产品业务

| Operation | AI业务能力 | 合同位置 |
| --- | --- | --- |
| `product.converse_material_assistant` | 教材内容及原页核对、模型草稿与教学依据。旧教材对话沿原业务身份追溯 | [§3.4](modules/Product_Application_Design.md#34-productconverse_material_assistant持续对话解析与纠错) |

### 5.2 Domain

| Operation | AI业务能力 | 合同位置 |
| --- | --- | --- |
| `domain.extract_template` | 历史入口 · 定义提取：从具体题目或解法抽取Task／Solution候选（沿用技术标识） | [§3.2](modules/Domain_Space_Design.md#32-domainextract_template) |
| `domain.supply_task` | 智能供题：按用途选题，不足时生成、核验并保存新题 | [§5.2](modules/Domain_Space_Design.md#52-domainsupply_task) |
| `domain.classify_instance` | 历史入口 · 实例归类：判断具体题目或解法是否符合所选Task／Solution，给出依据和缺口 | [Domain§5.3](modules/Domain_Space_Design.md#53-domainclassify_instance) |

### 5.3 Interaction

| Operation | AI业务能力 | 合同位置 |
| --- | --- | --- |
| `interaction.handle_input` | 学习交流：理解输入，组织讲解、答疑及当题反馈，提出合法活动动作 | [§3.3](modules/Interaction_Space_Design.md#33-handle_input处理一次学生交流) |
| `interaction.prepare_detection` | 检测准备：结合目标与已有表现提出题单安排，取得可用题并说明覆盖 | [§4.1](modules/Interaction_Space_Design.md#41-prepare_detection准备本次检测) |
| `interaction.check_proactive_task` | 通用主动任务规划。当前课程复测由目标查询派生 | [§5.1](modules/Interaction_Space_Design.md#51-check_proactive_task核对主动任务) |

### 5.4 Evaluation

| Operation | AI业务能力 | 合同位置 |
| --- | --- | --- |
| `evaluation.evaluate_submission` | 按实际作答和指定任务方面判据提出证据，程序核对资格并更新 | [§2](modules/Evaluation_Space_Design.md#2-原始事实到evidence) |
| `evaluation.apply_learning_opportunity` | 教学机会及旧预测记录。新 Task 不因讲解本身变更掌握概率 | [§3](modules/Evaluation_Space_Design.md#3-belief分项与数值更新) |

### 5.5 目录与执行框架的对应

<a id="55-覆盖与底座接口"></a>

上方仅列AI能力；普通查询、保存、控制和确定性处理见[§7独立目录](#7-普通业务处理目录)。与Worker的逐项映射见[公共运行§3.3.1](foundations/System_Foundation_Design.md#331-入口与worker注册对应)；共享队列不增加AI能力或改变普通入口分类。

- 普通入口直接处理；需要AI能力时才安排对应Operation，不先运行万能Agent再决定是否需要AI。
- 聊天内检测准备复用prepare_detection实现，沿handle_input原Execution；独立检测入口可直接派发prepare_detection，不新增Operation。
- 同一个AI Operation可包含确定性函数、授权查询、模型调用及跨Space异步等待。Worker执行业务代码，Temporal保障持久执行，Pydantic AI承接模型和工具调用。
- `submit_answer`只保存原始作答；AI当题反馈由`handle_input`承接已保存作答，不再次提交答案。`continue_after_result`是恢复原执行的普通回调，不是新的AI能力。
- `reassess_target`是确定性消息处理，不调用LLM、不创建AI OperationRun；作答解释内部的目标计算复用同一函数，不另建任务。
- 公共结果、等待、订阅、授权和回传服务于两类处理。结果生产方可以是ai_operation或handler，均绑定Execution及有效attempt；同步API收据不伪造后台执行。键与发布约束见公共运行§1.1—1.2。

调用方及资源边界见[总体§6.6.1](System_Design.md#661-最小调用授权矩阵)。评价原文读取见[Interaction§2.3](modules/Interaction_Space_Design.md#23-评价原文的授权读取边界)，通过内部只读适配器承接答题区、聊天及附件，不新增AI Operation。新增AI能力或普通公开入口均须更新相应目录和所属合同；[§3](#3-本轮必须承接的实现与复测要求)继续承接产品规则覆盖。

## 6. 跨模块事件目录

本节保留类型和主流程用途索引；正式信封、逐事件字段及模块内部事实统一维护于[事件消息分册](contracts/Event_Messages.md)。业务保存条件仍由各模块负责。

本目录登记主流程的事件含义、生产方、使用方和关联事实，作为图与模块合同的共同索引。**业务含义归生产模块，公共信封与投递机制归公共运行。** 现行75类事件及动作字段已登记。正文类型、数量和条件见[事件正文§3.2](contracts/Event_Facts.md#32-事件携带记录与条件)。具体订阅实现按处理器登记。

“触发处理”表示消费方因事实开展工作；“结果通知”只提示可授权读取；“查询取证／留痕”不新增订阅任务。生产方不读取使用方等待条件，是否等待、期限及超时仍归使用方；无等待者也保留正式事实。

### 6.1 触发处理与结果交接

| 事件或事实 | 何时产生／生产方 | 使用方与用途 | 关联事实与唯一合同位置 |
| --- | --- | --- | --- |
| `DomainIntakeRequested` | 产品业务提交已采用的知识、题目或解法 | Domain普通消息处理`receive_intake` | 导入、章节、已采用候选及所选内容；[产品业务§3.6](modules/Product_Application_Design.md#36-productsubmit_domain_intake提交已采用内容到领域)、[Domain§2.2](modules/Domain_Space_Design.md#22-domainreceive_intake) |
| `DomainIntakeReceived` | Domain整批接收并保存待入库组 | Product读取intake_receipt，outcome=received；不表示已入库 | 原提交事件、处理组和接收结果；[Domain§2.2](modules/Domain_Space_Design.md#22-domainreceive_intake) |
| `DomainIntakeRejected` | Domain确认来源失效或父题缺失等业务原因，整批拒收 | Product读取intake_receipt，outcome=rejected，结束等待并展示原因；技术故障不发此事件 | 原提交事件、候选及原因；同上。重复投递读取原决定，补齐后须明确提交新请求 |
| `MaterialCandidatesAdopted` | 产品业务采用教材修正候选 | Domain核对受影响待办的来源是否仍有效；不改已入库定义 | 导入、采用内容及替代关系；[产品业务§3.5](modules/Product_Application_Design.md#35-productdecide_material_candidate采用或不采用候选)、[Domain§2](modules/Domain_Space_Design.md#2-定义维护与教材内容入库) |
| `MaterialImportDeleted` | 产品业务删除未完成导入 | Domain标记相应未入库来源失效，保留已入库内容 | 导入及受影响来源；[产品业务§3.3](modules/Product_Application_Design.md#33-productdelete_material_import删除未完成导入)、[Domain§2](modules/Domain_Space_Design.md#2-定义维护与教材内容入库) |
| `LearningTargetApplied` | Product在新空间首次采用时产生；旧采用变化的事实仍保留 | Evaluation普通处理reassess_target，只重新对照已有状态 | scope_id（学习空间）、adoption_ref、application_ref、target_basis_ref；[Product§6.1](modules/Product_Application_Design.md#61-写入事件与跨模块交接)、[Evaluation§4](modules/Evaluation_Space_Design.md#4-学习目标达成计算) |
| `LearningSpaceEntered` | Product接受学生实际进入；同请求一次，重连／查询除外 | Interaction的check_proactive_task；不自动开测、不触发评价 | 空间及进入时采用引用、request_ref；[Product§5.1](modules/Product_Application_Design.md#51-productopen_learning_space创建或进入个人空间)、[Interaction§5.1](modules/Interaction_Space_Design.md#51-check_proactive_task核对主动任务) |
| `ActivityChanged` | Interaction保存活动及路径修订 | 普通接入核对固定修订，仅结束事实触发check_proactive_task；其他变化只供查询，不能直接加分 | 活动、修订、父子返回位置及来源；[Interaction§2.5](modules/Interaction_Space_Design.md#25-活动运行与返回)、[§5.3](modules/Interaction_Space_Design.md#53-主动任务的依据和生命周期) |
| `TaskSupplyRequested` | Interaction形成例题、练习或检测供题要求 | Domain触发`supply_task`，统一筛选及补足题目 | 当前活动、Task、Claim 方面、用途、条件和接触事实；[Interaction§3.11](modules/Interaction_Space_Design.md#311-讲解例题与形成性练习的供题)、[§4.1](modules/Interaction_Space_Design.md#41-prepare_detection准备本次检测)、[Domain§5.2](modules/Domain_Space_Design.md#52-domainsupply_task) |
| `DomainTaskSupplyCompleted` | Domain完成供题处理并保存批次；可有未满足项 | Interaction读取批次并复核使用条件，不自动开测 | 原供题事件、批次、实例及未满足项；[Domain§5.2](modules/Domain_Space_Design.md#52-domainsupply_task) |
| `AnswerSubmitted` | Interaction接受实际作答并固定当时条件 | Evaluation触发`evaluate_submission`；不等当题判题 | 本次题目使用、作答、活动／轮及内容引用，当时目标／教材采用依据与存在时的题单引用；[Interaction§4.2](modules/Interaction_Space_Design.md#42-submit_answer提交实际作答)、[Evaluation§2](modules/Evaluation_Space_Design.md#2-原始事实到evidence) |
| `TeachingOpportunityClosed` | Interaction收束服务端正式提供的教学段，不等显示回执 | Evaluation触发`apply_learning_opportunity`，再判断资格 | 机会身份、正式内容、目的、收束及采用引用；[Interaction§3.7](modules/Interaction_Space_Design.md#37-帮助与教学机会的服务端事实)、[Evaluation§3](modules/Evaluation_Space_Design.md#3-belief分项与数值更新) |
| `BeliefEvaluationCompleted` | Evaluation提交一批Evidence及更新／未更新结果 | Evaluation按固定采用另算目标；Interaction按需要授权读取或接续；主动任务按后续增量接入 | 原始触发、input_ref、Evidence／修订、snapshot_ref、result_ref及原因；[Evaluation§6.5](modules/Evaluation_Space_Design.md#65-事件与结果交接)、[Interaction§5.3](modules/Interaction_Space_Design.md#53-主动任务的依据和生命周期)；目标达成以目标结果为准 |
| `GoalEvaluationCompleted` | Evaluation保存本次目标计算结果，含历史／未推进结果 | Interaction核对当前依据后接续或检查主动任务；Product授权查询并组织展示 | 触发、目标及快照、结果引用、是否推进当前；[Evaluation§6.5](modules/Evaluation_Space_Design.md#65-事件与结果交接)、[Interaction§5.3](modules/Interaction_Space_Design.md#53-主动任务的依据和生命周期)；两类评价通知不重复创建同依据任务 |

### 6.2 查询取证与业务留痕

| 事件或事实 | 生产方与含义 | 使用方式与关联事实 | 合同位置 |
| --- | --- | --- | --- |
| `LearningTargetSaved` | 产品业务保存共享目标定义 | 查询定义及采用依据；不针对个人空间，不触发目标重评 | [产品业务§4.2](modules/Product_Application_Design.md#42-productsave_learning_target维护目标定义) |
| `CourseApplied` | 产品业务确认应用教材与目标组合；不新增课程实体 | 查询组合采用及使用限制；不是个人目标重评触发 | [产品业务§4.3](modules/Product_Application_Design.md#43-productapply_course检查并应用教材与目标组合) |
| `LearningSpaceCreated` | 产品业务创建个人学习空间 | 查询空间、所属学生及首次采用；初始目标对照由同次提交的`LearningTargetApplied`触发 | [产品业务§5.1](modules/Product_Application_Design.md#51-productopen_learning_space创建或进入个人空间) |
| `LearningSpaceAdoptionChanged` | 既有空间过去发生的采用变化 | 保留历史追溯；当前发布流程不生成 | [产品业务§4.3](modules/Product_Application_Design.md#43-productapply_course检查并应用教材与目标组合) |
| `DomainDefinitionSaved` | Domain保存定义 | 查询定义及实际依据，不自动重新评价历史作答 | [Domain§2.1](modules/Domain_Space_Design.md#21-domainsave_definition) |
| `DomainIntakeSourceInvalidated` | Domain确认未入库来源已被替代或删除 | 教材与待办查询来源失效结果；不撤销已入库对象 | [Domain§2.2](modules/Domain_Space_Design.md#22-domainreceive_intake) |
| `DomainIntakeItemProcessed` | Domain处理入库项 | 教材可查询处理结果及关联对象；不自动建立章节关联 | [Domain§2.3](modules/Domain_Space_Design.md#23-domainprocess_intake) |
| `DomainTemplateCandidatePrepared` | 历史入口 · Domain形成Task／Solution候选 | 管理员核对候选及来源，不等于正式定义已保存 | [Domain§3.2](modules/Domain_Space_Design.md#32-domainextract_template) |
| `DomainAnalysisInputFixed` | Domain固定题目或解法、父题及所选定义版本 | 后台处理和管理员核验使用同一份输入 | [事件正文](contracts/Event_Messages.md#domaintemplatecandidateprepared) |
| `DomainInstanceSaved` | 历史入口 · Domain保存题目、题内参考及定义关系 | 查询题目、题内参考、Task／Solution及来源；不等于学生已见题 | [Domain§5.1](modules/Domain_Space_Design.md#51-domainsave_instance) |
| `DomainKCTestPathConfirmed` | 历史入口 · Domain确认已有版本的KC直接检验路径 | 查询内容就绪依据；不产生个人评价、不自动改章节关联 | [Domain§4.3](modules/Domain_Space_Design.md#43-kc直接检验路径的准备与确认)、[§6.6](modules/Domain_Space_Design.md#66-http请求响应与分页) |
| `DomainKCTestPathNotReady` | Domain记录有效引用组合的检验依据不足 | 查询固定版本的问题和不足示例 | [事件正文](contracts/Event_Messages.md#domainkctestpathnotready) |
| `ActivityConfigSaved` | Interaction保存活动配置 | 查询蓝图、规则及推荐策略的实际依据 | [Interaction§1.1](modules/Interaction_Space_Design.md#11-manage_activity_config维护活动配置) |
| `DetectionPlanCancelled` | Interaction 在开轮前或两轮之间结束检测 | 保存取消的题目与原因 | [事件字段](contracts/Event_Messages.md#detectionplancancelled) |
| `DetectionPlanPrepared` | Interaction保存可确认题单 | 查询计划、覆盖及反馈安排；不是开测或作答事件 | [Interaction§4.1](modules/Interaction_Space_Design.md#41-prepare_detection准备本次检测) |
| `TaskUseCreated` | Interaction固定并正式提供本次题面 | Evaluation沿作答读取当时题面、条件和采用引用；不代表浏览器已阅读 | [Interaction§4.3、§6.5](modules/Interaction_Space_Design.md#43-计划题目使用与提交记录) |
| `PresentationRecorded` | Interaction保存客户端显示报告 | 只供显示追溯；缺失或迟到不影响评价 | [Interaction§3.4](modules/Interaction_Space_Design.md#34-record_presentation记录内容呈现) |
| `HelpHandled` | Interaction提交帮助分类／轮处置或正式帮助内容 | Evaluation沿作答读取提交前正式帮助；请求与提供分开留痕 | [Interaction§3.7、§6.5](modules/Interaction_Space_Design.md#37-帮助与教学机会的服务端事实) |
| `ChatMessageRecorded` | Interaction保存正式消息 | 查询消息与事件的引用；不等于新的作答或机会 | [Interaction§6.5](modules/Interaction_Space_Design.md#65-本space的事件载荷) |
| `InteractionInputStopped` | Interaction停止当前回复并废止提交令牌 | 查询停止及已有结果；不撤销作答或评价 | [Interaction§3.6](modules/Interaction_Space_Design.md#36-停止本次回复) |
| `DetectionRoundClosed` | Interaction记录检测轮结束 | 查询提交、求助或结束原因；不是第二次作答评价触发 | [Interaction§2.1／4.2](modules/Interaction_Space_Design.md#21-control_activity控制活动与检测开始) |
| `AnswerFeedbackPrepared` | Interaction保存当题判断及反馈 | 用于反馈和追溯，M1不作为Evaluation的语义Evidence输入 | [Interaction§6.1](modules/Interaction_Space_Design.md#61-提交事实由evaluation订阅处理) |
| `ProactiveTaskChanged`／`ProactiveTaskResponded` | Interaction提出任务或处理学生响应 | 查询建议依据、接受／暂缓／拒绝及提醒记录，不直接改Belief | [Interaction§5](modules/Interaction_Space_Design.md#5-主动任务的触发与接续) |
| `ProactiveTaskPrompted` | Interaction在安全时点保存正式提示 | 查询提示发生及消息引用；不触发接受、活动执行或概率更新 | [Interaction§5.4／6.5](modules/Interaction_Space_Design.md#54-提示接受与返回) |
| `ClaimDefinitionChanged` | Evaluation保存Claim及判据定义 | 按模型版本读取任务级方面规则。保存草稿不改变个人状态 | [Evaluation§1](modules/Evaluation_Space_Design.md#1-claim方法判据与评价方面) |

账号、上传、候选和运行留痕统一登记于事件合同；本目录索引生产方和用途。事件保存当时完整事实，大正文使用固定附件，NATS只传通知。登记不表示向浏览器推送完整事件；客户端仍按授权查询业务视图。

`apply_course`发布课程版本；首次创建空间时登记`LearningTargetApplied`。Evaluation按§6.1的作答、教学机会两类事实启动AI Operation，目标采用事实启动普通目标对照处理，不同时订阅上述保存、应用和空间留痕事件重算同一目标。需交接但未被可靠承接的失败按[总体§6.5.1](System_Design.md#651-自动重试结束后的收尾责任)处理；没有订阅用途的留痕不记“无人消费故障”。

### 6.3 完整事实与运行留痕补充

正文和类型化字段在[事件消息](contracts/Event_Messages.md#41-补齐的事实类型schema_version1)与[事件正文](contracts/Event_Facts.md)维护。下表是当时补齐的 27 类事实责任索引。现行事件总数以 §6 为准。

| 事件 | 生产方 / 范围 | 事实及用途 |
| --- | --- | --- |
| `MaterialOriginalsRemoved` | product / material_import | 移除当前原件登记，保留变更事实 |
| `AssessmentModelSaved` | evaluation / extraction | 保存整套草稿或发布快照；目标引用同一发布套 |
| `MaterialEditionSaved` | product / textbook | 教材内容树或提炼保存完整快照，Product 同步更新本版投影。发布树后可由管理员启动提炼。 |
| `MaterialCandidatePrepared` | product / material_import | 助手保存一批候选；核对或继续修正另存新候选；按授权查询/投影，不默认触发AI |
| `MaterialIntakeStatusUpdated` | product / material_import | 消费Domain接收/拒绝事件后保存教材侧状态；Product消费Domain结果后生成教材状态 |
| `ApplicationChecked` | product / course_application | 保存教材/目标应用检查结果；按授权查询/投影，不默认触发AI |
| `AccountSignedOut` | product / account | 确认退出或使旧登录失效；按授权查询/投影，不默认触发AI |
| `DomainClassificationPrepared` | domain / domain | 保存题目或解法归类候选；按授权查询/投影，不默认触发AI |
| `InteractionInputAccepted` | interaction / learning_space | 接受学生输入，先于AI处理；按授权查询/投影，不默认触发AI |
| `InteractionInputCompleted` | interaction / learning_space | 本次处理完成或明确失败；按授权查询/投影，不默认触发AI |
| `MessageAssigned` | interaction / learning_space | 正式确定消息所属活动；按授权查询/投影，不默认触发AI |
| `DetectionRoundStarted` | interaction / learning_space | 学生确认题单后开始一轮；按授权查询/投影，不默认触发AI |
| `TeachingOpportunityStarted` | interaction / learning_space | 创建稳定教学机会；按授权查询/投影，不默认触发AI |
| `InteractionDecisionRecorded` | interaction / learning_space | 保存允许/拒绝的活动决策；按授权查询/投影，不默认触发AI |
| `InteractionContextPrepared` | interaction / learning_space | 固定本次AI上下文；按授权查询/投影，不默认触发AI |
| `InteractionMemorySaved` | interaction / learning_space | 保存一版记忆或摘要；按授权查询/投影，不默认触发AI |
| `ProactiveCheckCompleted` | interaction / learning_space | 完成一次主动任务必要性检查；按授权查询/投影，不默认触发AI |
| `EvaluationInputPrepared` | evaluation / learning_space | 固定本次取证材料；按授权查询/投影，不默认触发AI |
| `EvaluationInterpretationPrepared` | evaluation / learning_space | 保存解释候选与校验结论；按授权查询/投影，不默认触发AI |
| `GoalCalculationPrepared` | evaluation / learning_space | 固定目标计算依据；按授权查询/投影，不默认触发AI |
| `AIConfigurationPinned` | ai / execution | 工作受理时固定模型配置；按授权查询/投影，不默认触发AI |
| `AICallChanged` | ai / execution | AI调用开始、完成、失败或获准恢复；按授权查询/投影，不默认触发AI |
| `ModelRequestChanged` | ai / execution | 模型请求预约或取得结果；按授权查询/投影，不默认触发AI |
| `ToolActionChanged` | ai / execution | 工具调用获准/拒绝或完成；按授权查询/投影，不默认触发AI |
| `AICandidatePrepared` | ai / execution | 保存通过结构校验的技术候选；按授权查询/投影，不默认触发AI |
| `ExecutionStateChanged` | runtime / execution | 工作受理、尝试开始、停止、失败、完成或恢复；按授权查询/投影，不默认触发AI |
| `WaitStateChanged` | runtime / execution | 登记等待、匹配、到期、取消或处理接续；按授权查询/投影，不默认触发AI |
| `DeliveryStateChanged` | runtime / event_delivery | 交接安排、确认承接或失败/获准重送；按授权查询/投影，不默认触发AI |
| `FileReceived` | runtime / file | 文件完整保存且校验通过；按授权查询/投影，不默认触发AI |
| `ProjectionRebuildFinished` | runtime / maintenance | 维护重建完成或明确失败；按授权查询/投影，不默认触发AI |

## 7. 普通业务处理目录

以下31项普通处理保留原有业务责任，其中30项从原Operation目录移出，KC路径确认已另行登记。认证会话读取、退出及连接订阅是技术子接口，不另列AI能力。标识只是对应合同的处理名称，不统一包装为Agent或OperationRun。Domain的API与消息端口见其§6，其余接线按模块细化；并非每项都对浏览器开放。

| 普通处理 | 完成的工作 | 合同位置 |
| --- | --- | --- |
| `product.save_trial_account` | 初始化或维护试用账号、角色和关系 | [产品业务§2.1](modules/Product_Application_Design.md#21-productsave_trial_account初始化或维护试用账号) |
| `product.record_usage_confirmation` | 留存必要使用确认 | [§2.2](modules/Product_Application_Design.md#22-productrecord_usage_confirmation记录必要首次确认) |
| `product.sign_in` | 验证原账号并建立登录身份 | [§2.3](modules/Product_Application_Design.md#23-productsign_in登录原账号) |
| `product.recover_account` | 管理员协助恢复原账号访问 | [§2.4](modules/Product_Application_Design.md#24-productrecover_account管理员协助找回) |
| `product.receive_material` | 上传整册或补充材料，保留页序及原件 | [§3.1](modules/Product_Application_Design.md#31-productreceive_material接收整批或补充材料) |
| `product.save_material_metadata` | 维护书名、领域和版本来源等基本信息 | [§3.2](modules/Product_Application_Design.md#32-productsave_material_metadata补录教材基本信息) |
| `product.delete_material_import` | 删除未完成导入，不删除已生效模型 | [§3.3](modules/Product_Application_Design.md#33-productdelete_material_import删除未完成导入) |
| `product.decide_material_candidate` | 核对后采用或放弃候选 | [§3.5](modules/Product_Application_Design.md#35-productdecide_material_candidate采用或不采用候选) |
| `product.submit_domain_intake` | 分别提交知识、题目、解法供领域处理 | [§3.6](modules/Product_Application_Design.md#36-productsubmit_domain_intake提交已采用内容到领域) |
| `product.save_chapter_association` | 历史入口 · 为章节添加、编辑或取消Task及方法采用 | [§4.1](modules/Product_Application_Design.md#41-productsave_chapter_association添加编辑或取消章节关联) |
| `product.save_learning_target` | 同课同版整选 Task，带入并校验所有启用方面 | [§4.2](modules/Product_Application_Design.md#42-productsave_learning_target维护目标定义) |
| `product.apply_course` | 检查准备情况并确认应用教材与目标组合 | [§4.3](modules/Product_Application_Design.md#43-productapply_course检查并应用教材与目标组合) |
| `product.open_learning_space` | 选用可用组合创建空间，或进入既有空间 | [§5.1](modules/Product_Application_Design.md#51-productopen_learning_space创建或进入个人空间) |
| `product.query_product_view` | 按资源与权限读取教材、目标、空间等视图 | [§5.2](modules/Product_Application_Design.md#52-productquery_product_view按权限读取业务视图) |
| `domain.save_definition` | 新建、追加修订或软删除定义；保留全部历史版本 | [Domain§2.1](modules/Domain_Space_Design.md#21-domainsave_definition) |
| `domain.receive_intake` | 幂等接收教材提交的待入库内容 | [§2.2](modules/Domain_Space_Design.md#22-domainreceive_intake) |
| `domain.process_intake` | 历史入口 · 添加／复用KC，关联实例或移除待入库项 | [§2.3](modules/Domain_Space_Design.md#23-domainprocess_intake) |
| `domain.confirm_kc_path` | 历史入口 · 确认已有KC／Task／Solution版本的直接检验路径，追加内容就绪依据 | [Domain§4.3](modules/Domain_Space_Design.md#43-kc直接检验路径的准备与确认)、[§6.6](modules/Domain_Space_Design.md#66-http请求响应与分页) |
| `domain.query_dependencies` | 按明确版本读取知识任务配对和任务前置依赖，历史方法沿原版解释 | [§4.2](modules/Domain_Space_Design.md#42-domainquery_dependencies) |
| `domain.save_instance` | 检查归属后保存题目／参考的新版本，或软删除题目 | [§5.1](modules/Domain_Space_Design.md#51-domainsave_instance) |
| `domain.query_content` | 查询已有定义、实例、候选与待入库内容 | [§6.1](modules/Domain_Space_Design.md#61-domainquery_content) |
| `interaction.manage_activity_config` | 维护四类活动蓝图、规则与推荐策略 | [Interaction§1.1](modules/Interaction_Space_Design.md#11-manage_activity_config维护活动配置) |
| `interaction.control_activity` | 开始、暂停、继续、结束及切换活动；停止本次回复 | [§2.1](modules/Interaction_Space_Design.md#21-control_activity控制活动与检测开始) |
| `interaction.query_conversation` | 读取当前活动、活动目录和聊天历史 | [§2.2](modules/Interaction_Space_Design.md#22-query_conversation查询当前交流和历史) |
| `interaction.record_presentation` | 记录客户端显示报告，不触发评价 | [§3.4](modules/Interaction_Space_Design.md#34-record_presentation记录内容呈现) |
| `interaction.submit_answer` | 保存当轮作答及当时的检测条件 | [§4.2](modules/Interaction_Space_Design.md#42-submit_answer提交实际作答) |
| `interaction.respond_proactive_task` | 通用主动任务的计划接口。学生复测通过检测准备入口发起 | [§5.2](modules/Interaction_Space_Design.md#52-respond_proactive_task响应主动任务) |
| `interaction.continue_after_result` | 结果就绪后检查当前活动并接续 | [§6.4](modules/Interaction_Space_Design.md#64-continue_after_result结果就绪后接续) |
| `evaluation.manage_claim` | 按 Task 版本维护一个 Claim 的启用方面和判据 | [Evaluation§1](modules/Evaluation_Space_Design.md#1-claim方法判据与评价方面) |
| `evaluation.reassess_target` | 目标采用变化后仅重新派生目标结果 | [§4](modules/Evaluation_Space_Design.md#4-学习目标达成计算) |
| `evaluation.query_basis` | 沿目标、Belief、Evidence查询原始依据 | [§5](modules/Evaluation_Space_Design.md#5-评价数据与公开接口) |

普通处理同样执行授权、业务校验、提交防重和事件留痕；普通异步工作的失败及恢复要求不取消。查询和短事务可直接在API执行，需要后台处理的普通工作也可交Worker，是否需要Temporal持久执行按恢复要求设计，不因此改名为Operation。

[Operation目录](#5-m1-operation总目录)有9项AI能力，本节另列31项普通处理。其中`domain.classify_instance`从原`save_instance`已包含的AI归类步骤中分出：归类产生检查结论，普通保存处理验证所用内容仍有效后提交实例。没有增加一项用户操作，也不新增实例管理页面。

此前评价候选范围和KC路径修订见[决定登记§69](../../DECISIONS.md#69-评价候选范围与kc直接检验路径补齐)。领域旧技术名称与本批详细设计字段的对应见[旧清单 §9](../../archive/2026-12-20-m1-design/Domain_Model_Revision_Checklist.md#9-评审修订与待迁移名称)；不把旧字段名或Operation标识当成模型结构。

## 修订记录

| 版本 | 日期 | 修改 |
| :--- | :--- | :--- |
| v0.48 | 2026-11-14 | 同步现行版本及产品规则到工程责任；链接候选范围、KC路径及迁移登记。本轮仅改文档；完整记录见MVP决定登记§69。 |
| v0.49 | 2026-11-14 | 转入模块详细设计，登记Domain v0.9、产品业务v0.14和客户端v0.12；更新入库、内容、版本及审阅入口，Operation和事件目录数量不变。变更清单与自检见MVP决定登记§70。 |
| v0.50 | 2026-11-14 | 登记Domain v0.10存储／接口及同库事务，更新相关版本和下一步；9项AI Operation不变，普通处理增补KC路径确认及其留痕事件，见MVP决定登记§71。 |
| v0.51 | 2026-11-14 | 更新Product详细设计审阅路径、关联模块版本及后续安排；AI Operation仍9项、普通入口31项。教材内部工具及保护端口不另登记业务能力，见决定登记§72。 |
| v0.52 | 2026-11-15 | 登记目标应用和学生选用交付，补进入事件及跨模块读取；AI Operation仍9项、普通入口31项，见MVP决定登记§73。 |
| v0.53 | 2026-11-15 | 更新Evaluation审阅入口、版本与目标计算事件目录；本批只修订文档，见MVP决定登记§74。 |
| v0.54 | 2026-11-15 | 更新评价取材审阅入口、版本及Belief事件目录；本批仅修订文档，见MVP决定登记§75。 |
| v0.55 | 2026-11-15 | 同步事件目录、版本、审阅入口及后续安排。本批仅修订文档，见MVP决定登记§76。 |
| v0.56 | 2026-11-15 | 同步版本、事件登记、规则归属与本批审阅入口。仅修订文档，见MVP决定登记§77。 |
| v0.57 | 2026-11-15 | 同步现行版本、运行合同与审阅入口。仅修订文档，见MVP决定登记§78。 |
| v0.58 | 2026-11-15 | 同步AI底座交付、工程版本及审阅入口。仅修订文档，见MVP决定登记§79。 |
| v0.59 | 2026-11-15 | 同步认证与客户端详细设计入口及版本。仅修订文档，见MVP决定登记§80。 |
| v0.60 | 2026-11-15 | 同步存储部署、迁移与备份恢复详细稿及后续事项。仅修订文档，见MVP决定登记§81。 |
| v0.61 | 2026-11-15 | 同步本批模型接线交付、决定和后续顺序。仅修订文档，见MVP决定登记§82。 |
| v0.62 | 2026-11-15 | 更新本批合同审阅入口、版本和后续顺序。仅修订文档，见MVP决定登记§83。 |
| v0.63 | 2026-11-15 | 同步首轮模型、测试环境、部署入口和候选审阅顺序。仅修订文档，见MVP决定登记§84。 |
| v0.64 | 2026-11-15 | 更新部署草案审阅入口、当前版本和后续计划。仅修订文档，见MVP决定登记§85。 |
| v0.65 | 2026-11-15 | 同步恢复决定、预算草案入口及当前工程版本。仅修订文档，见MVP决定登记§86。 |
| v0.66 | 2026-11-15 | 同步材料容量与保留决定、审阅入口及当前工程版本。仅修订文档，见MVP决定登记§87。 |
| v0.67 | 2026-11-15 | 同步日志简化、剩余设计顺序及当前工程版本。仅修订文档，见MVP决定登记§88。 |
| v0.68 | 2026-11-15 | 同步Worker注册入口及当前工程版本。仅修订文档，见MVP决定登记§89。 |
| v0.69 | 2026-11-15 | 同步参数审阅入口及当前工程版本。仅修订文档，见MVP决定登记§90。 |
| v0.70 | 2026-11-15 | 同步主流程检查结论、审阅入口及现行版本。仅修订文档，见MVP决定登记§91。 |
| v0.71 | 2026-11-15 | 同步数据库总目录、完整字段及关系图；维护字段与处理合同的单一职责，物理设计待审阅。仅文档修订，见MVP决定登记§92。 |
| v0.72 | 2026-11-15 | 物理表定义集中到数据库分册；模块保留流程、接口和事务规则。保持同库schema划分，未改原型或编码。见MVP决定登记§93。 |
| v0.73 | 2026-11-15 | 集中API与消息传输合同，模块保留业务语义和处理规则；字段与入口待审，未编码。见[MVP决定登记§94](../../DECISIONS.md#94-api与消息设计分册及唯一维护位置)。 |
| v0.74 | 2026-11-15 | 落实API与数据库评审，统一相关文档口径。见MVP决定登记§95。 |
| v0.75 | 2026-11-15 | 统一事件事实源、正文来源及查询投影，承接同事务写入与按需订阅；见MVP决定登记§96。本轮仅修改文档。 |
| v0.76 | 2026-11-15 | 同步工程目录、职责依赖、Vue客户端及OpenAPI生成边界。仅文档修订，见MVP决定登记§97。 |
| v0.77 | 2026-11-15 | 补齐事件正文、记录映射、状态或读取边界；容量及保留候选仍待确认。仅文档修订，见MVP决定登记§98。 |
| v0.79 | 2026-11-15 | 清理已删除历史摘录的引用；开发进度仍由实施计划维护 |
| v0.80 | 2026-11-15 | 同步E01—E07小增量及逐项验证、用户评审的实施入口；进度仍只在Delivery_Plan维护 |
| v0.81 | 2026-11-15 | 同步前端技术选择、重新设计边界及视觉方向/样板评审入口 |
| v0.82 | 2026-11-15 | 同步专注阅读方向和两端样板的评审入口 |
| v0.83 | 2026-11-15 | 同步前端工程结构优先、视觉优化后置及样板参考边界 |
| v0.84 | 2026-11-15 | 同步E01-01工程入口和局部配置接收，进度唯一引用实施计划 |
| v0.85 | 2026-11-15 | 同步E01-02部署与自检入口，见决定登记§106 |
| v0.86 | 2026-11-15 | 登记编程规范及整改评审入口，见决定登记§107 |
| v0.87 | 2026-11-15 | 增加统一日志审阅入口及本轮版本登记；见决定登记§108 |
| v0.88 | 2026-11-15 | 对齐业界依据、可读性整改与人工review入口；见决定登记§109 |
| v0.89 | 2026-11-15 | 登记E01-03应用骨架、依赖与自检入口，见决定登记§110 |
| v0.90 | 2026-11-16 | 登记E01-04迁移与数据库接线，进度归实施计划 |
| v0.91 | 2026-11-16 | 登记E01-05原子保存交付，状态继续归实施计划 |
| v0.92 | 2026-11-16 | 登记E01-06文件及附件交付与Q06确认 |
| v0.93 | 2026-11-16 | 登记E01-07授权查询交付并同步进度入口 |
| v0.94 | 2026-11-16 | 登记E01-08受控重建交付及文档入口 |
| v0.95 | 2026-11-16 | 登记E01-09登录、生成类型与自检入口 |
| v0.96 | 2026-11-16 | 增加E01-10账号维护与首次确认交付入口 |
| v0.97 | 2026-11-16 | 增加E01-11公共收据、错误和客户端交付入口 |
| v0.98 | 2026-11-16 | 增加E01-12事件交接及故障恢复复核入口 |
| v0.99 | 2026-11-16 | 登记E01-13执行恢复、部署与验证入口 |
| v0.100 | 2026-11-16 | 登记业务拥有投影与重建的补修入口 |
| v0.101 | 2026-11-16 | 增加E01-14结果等待、恢复及验证入口 |
| v0.102 | 2026-11-16 | 登记E01-15受控模型调用及接线验证入口 |
| v0.103 | 2026-11-17 | 登记独立抽象层整改及评审入口 |
| v0.104 | 2026-11-22 | 更新当前重建命令及验证入口 |
| v0.105 | 2026-11-22 | 关联事件读取现行合同与回归记录 |
| v0.106 | 2026-11-22 | 统一 E01-08 交付入口 |
| v0.107 | 2026-11-22 | 登记 E01-16 载荷交付入口 |
| v0.108 | 2026-11-22 | 登记 KC 检验依据不足事实及查询责任 |
| v0.109 | 2026-11-22 | 登记教材分析输入及领域和章节事实的追溯入口 |
| v0.110 | 2026-11-23 | 同步产品规格版本和 Task 正文范围的工程依据 |
| v0.111 | 2026-11-23 | 登记掌握完成事件到目标计算、Interaction 等待与读取的边界 |
| v0.112 | 2026-11-24 | 登记固定版本空间的有效触发与历史采用事件 |
| v0.113 | 2026-11-25 | 登记后端存量代码注释规范细则（Comment_Conventions.md） |
| v0.114 | 2026-11-27 | 登记整本教材版本事件及目标、空间的固定引用。 |
| v0.115 | 2026-11-28 | 登记移除教材原件、保存整套评价标准及教材提炼版本所有权 |
| v0.116 | 2026-11-28 | 同步教材领域模型 v1.8 及提炼工作台入口 |
| v0.117 | 2026-11-29 | 登记聊天暂停与恢复检测轮、结束未完成题单的事件 |
| v0.118 | 2026-11-30 | 更新后端注释规范的适用范围与索引 |
| v0.119 | 2026-12-11 | 校准本轮输入版本、课程业务、历史操作与运行事件目录。 |
| v0.120 | 2026-12-11 | 同步教材提炼、单元覆盖复核和验证计划的版本与职责。 |
| v0.121 | 2026-12-12 | 登记 Prompt 编写与升版规范、AI 底座兼容规则和第一单元对照。 |
| v0.122 | 2026-12-16 | 登记三专项联合实施设计及学生交互分册 v0.2。 |
| v0.123 | 2026-12-16 | 登记第三个公共底座、联合设计评审和学生交互四份分册。 |
| v0.124 | 2026-12-17 | 登记 Prompt Lab 第一阶段专项评审稿。 |
| v0.125 | 2026-12-19 | 对齐整体规划、四专项交付边界和工程批次入口。 |
| v0.126 | 2026-12-20 | 登记复核规则设计规范 v1.0 评审稿。 |
| v0.127 | 2026-12-20 | 登记 Prompt 设计、编写与验证规范 v0.3 评审稿。 |
| v0.128 | 2026-12-20 | 区分本轮联合设计、原工程分册与已验证路径，补充三项公共底座的分工入口。 |
| v0.129 | 2026-12-20 | 按架构、模块、底座、实施、规范和工具重组导航，保留操作与事件索引。 |
| v0.130 | 2026-12-20 | 增加阶段二提炼实施分册与验收入口。 |
| v0.131 | 2026-12-22 | 增加四专项工程验收和 Prompt Lab 五批交付入口。 |
| v0.132 | 2026-12-22 | 同步阶段二正式开发状态及验证入口。 |
| v0.133 | 2026-12-26 | 增加题型专项工程设计、验证和错题本交接入口。 |
| v0.134 | 2026-12-26 | 更新题型工程设计与评审验收入口。 |
| v0.135 | 2026-12-26 | 更新题型联合验收和错题本交接入口。 |
| v0.136 | 2026-12-26 | 增加错题本工程设计与验收入口，区分原型通过、工程待评审和题型待签收。 |
| v0.137 | 2026-12-26 | 更新错题本修订稿状态和 42 项场景验收入口。 |
| v0.138 | 2026-12-26 | 错题本工程设计与实施规划获批。登记题型验收交接与测试环境逐题确认授权。 |
| v0.139 | 2026-12-27 | 更新题库切换、正式检测收录和读图验证记录。实拍样本待验。 |
| v0.140 | 2026-12-27 | 登记错题本上传、讲练、选题及三屏联合验收，实拍待验。 |
| v0.141 | 2026-12-27 | 记录错题本阶段 5 两张生成图的真实链路验收及实拍测试边界。 |
| v0.142 | 2026-12-30 | UI 专项阶段 5 定稿，阶段 6 工程方案独立评审。 |
| v0.143 | 2026-12-30 | 更新两端 UI 工程评审入口，增加恢复与批次交接定位。 |
| v0.144 | 2026-12-30 | 同步 UI 阶段 6 评审通过和阶段 7 实施进度，正式验收仍待完成。 |
| v0.145 | 2026-12-31 | 同步 UI 工程交接、原环境版本与质量专项责任边界。 |
| v0.146 | 2026-12-31 | 同步质量专项入口，按原编号追踪。 |
| v0.147 | 2026-12-31 | 增加评价质量专项实施设计入口，关联业务依据与分批验收。 |
| v0.148 | 2026-12-31 | 更新评价质量工程修订和验收入口。 |
| v0.149 | 2027-01-01 | Prompt 架构阶段 2 评审通过，阶段 3 工程设计与验证准备待评审。 |
| v0.150 | 2027-01-01 | Prompt 架构 3A 原 12 项意见已修订，备份后仅按第一节重建，待复审。 |
| v0.151 | 2027-01-01 | Prompt 架构 3A 已通过，3B 完成第一节离线对照，待评审。未重置环境、未付费。 |
| v0.152 | 2027-01-01 | 3B 已通过。登记 4.1 公共路径、第一节重建、学生实测、预算与验收边界。 |
| v0.153 | 2027-01-01 | 4.1 评审通过。登记 4.2 基准题与供题改造、第一节对照、预算及剩余验收。 |
| v0.154 | 2027-01-01 | 4.2 评审通过。登记 4.3 错题本改造、第一节对照、成本及原 K3s 验证。 |
| v0.155 | 2027-01-01 | 4.3 评审通过。登记 4.4 教材与领域模型改造、第一节对照、保留项及原 K3s 结果。 |
| v0.156 | 2027-01-01 | 4.4 评审通过。登记 4.5 历史用途退出、配置切换和第一节零外发验证。 |
| v0.157 | 2027-01-01 | 4.5 评审通过。登记阶段 5 第一节联合验收、两项修复、成本和未验证范围。 |
| v0.158 | 2027-01-01 | 阶段 5 评审通过。阶段 6 核对第一节采用版本、验证边界和教学反馈交接，待评审。 |
| v0.159 | 2027-01-01 | Prompt 架构阶段 6 评审通过，按第一节范围收尾，教学反馈专项接续 D02。 |
