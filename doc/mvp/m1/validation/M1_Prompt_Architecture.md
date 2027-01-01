# M1 Prompt 架构与组装机制优化专项

> **版本** v0.48 · 2027-01-01<br>
> **状态** Prompt 架构阶段 0–6 已评审通过，专项已收尾，验收限第一单元第一节。<br>
> **上游** [M1 产品与技术质量优化专项](M1_Quality_Review.md) · [教学反馈质量优化专项](M1_Teaching_Feedback_Quality.md)<br>
> **相关规范** [Prompt 规范](../engineering/standards/Prompt_Standard.md) · [AI 底座](../engineering/foundations/AI_Foundation_Design.md) · [Prompt Lab](../engineering/tools/Prompt_Lab.md)<br>
> **基线** main `89b9b7e` 的正式实现及 2027-01-01 本地工作区的 Prompt Lab。Codex 维护，产品负责人评审。<br>

**评审路径**　[交接结论](#handoff) · [正式采用表](M1_Prompt_Inventory.md#adopted) · [阶段 5 联合验收](../engineering/implementation/Prompt_Architecture_Implementation.md#phase5) · [工程交接与保留样例](../engineering/implementation/Prompt_Architecture_Implementation.md#phase6) · [下一专项](M1_Teaching_Feedback_Quality.md#resume)。

**过程索引**　[3B 验证结果](../engineering/implementation/Prompt_Architecture_Implementation.md#offline-results)、[第一节与备份边界](#section-run)、[阶段 3 评审整改表](#review-trace)、[预算与采用](../engineering/implementation/Prompt_Architecture_Implementation.md#workload)、[整题复核与评价](#whole-question-evaluation)、[检测定位](#detection-reference)、[业务收尾](#branch-finish)、[首次解析校验](#first-parse)、[共用调用实现的决定](#shared-call)、[工程设计与验证准备](../engineering/implementation/Prompt_Architecture_Implementation.md)、[基线差距](../engineering/implementation/Prompt_Architecture_Implementation.md#baseline)和[验收标准](../engineering/implementation/Prompt_Architecture_Implementation.md#gate)。业务依据见[阶段 2 整体复查](#stage2-review)、[五处跨批衔接](#stage2-joints)和[第八批退出边界](#materials-adoption)。八批证据见[资料与辅助分析](#stage2-materials)、[领域模型提炼](#stage2-domain)、[学生交互与教学反馈](#stage2-student)、[基准题建设](#stage2-anchors)、[选题与补题](#stage2-supply)、[错题本](#stage2-notebook)、[教材原题入库](#stage2-items)和[教材解析](#stage2-pages)。设计依据见[阶段 1 结论](#call-unit)、[整体复查](#stage1-review)和[阶段计划](#plan)。核对基线可查[逐用途清单](M1_Prompt_Inventory.md#index)、[调用关系](#flows)和[离线证据](#validation)。

<a id="summary"></a>
## 1. 阶段 0 结论

**本专项要保证每次调用获得足够且获准使用的事实，遵守当前职责，返回程序能正确判断和采用的结果。** 保留现有加载器、版本绑定和授权机制。优先核对业务输入与输出是否匹配，再决定是否分拆指令。普通讲解、检测中发言和书写题反馈目前共用长指令，摘要和评价跟进已可独立选片。

另一个容易忽略的事实是，**相同的 Prompt 版本也可能向模型提出不同要求**。例如课程题库候选复核和临时生成题复核共用 check_supply v23。前者可以带图片，后者带独立解答。题库候选序号出错后，工作流还会在原输入前加一句纠正指令。只审 Markdown 无法还原一次实际请求。

| 维度 | 离线核对结果 | 对后续工作的影响 |
|---|---|---|
| 后台配置 | 9 个场景、42 个业务步骤，16 步要求模型支持图片 | 保留按业务步骤选模型的方式，不要求管理员选指令片段 |
| 调用映射 | 51 个调用键对应 46 个用途，另有 1 个已登记但无当前路由 | 一个步骤可映射多个用途，一个用途也可由多个步骤共用 |
| 47 个登记用途 | 阶段 0 初分 31 个现行、4 个辅助、10 个旧提炼路径、2 个停用。[第八批复查](#materials-evidence)将其中 2 个配题用途从辅助改列旧路 | 逐项盘点全部用途，改造前先区分现行与追溯范围 |
| 文件和片段 | 正式目录 456 份 Markdown，默认版涉及 61 份直接文件和 9 份共享片段，其余 386 份属于其他版本 | 文件数、用途数和调用次数不能互换 |
| 组装 | 43 个单片用途，4 个多片用途。按默认版本整理出 58 组静态指令 | 单片也可引用公共规则，或依赖代码传入动态要求 |
| 工具覆盖 | Lab 当前正式用途入口可直接读取 35 个用途，覆盖 41 组静态指令 | 余下 12 个用途不能用该入口直接选择。可构造文本实验的单独验证，真实流程仍有集成验证责任 |

<a id="scope"></a>
### 1.1 专项目标与边界

**每个业务分支都应能回答五个问题。** 这次由谁做什么，依据哪些事实，允许看什么和做什么，必须返回什么，程序怎样验证并采用。以一次模型调用为起点，沿同一业务操作追到最终结果。还要核对哪些条件下应跳过调用。

| 范围 | 本专项交付 | 边界 |
|---|---|---|
| 全量审视 | 为 47 个用途标明现行分支或保留原因。对有变更的分支核对输入、权限、输出、校验和采用结果 | 不按用途数量设拆分指标，历史分支不做无收益的内容优化 |
| 组装与校验 | 使用调用前已有事实选择规则和必要材料。指出哪些字段由结构约束，哪些须在首次解析后、序列化前检查，哪些条件由业务程序裁决 | 不额外调用模型做路由，不改变评价规则、教学目标、授权范围或题源政策 |
| 实验可信度与恢复 | 按指令、请求、业务结果三层比对，核实旧版和在途执行能否恢复。优先复用现有 Lab 和记录 | 不新建通用日志平台，不以实验样本通过代替真实业务验收 |
| 跨专项交接 | 教学复核缺依据、漏填被掩盖进入本专项的调用契约检查。业务侧的实际影响和整改另按[质量专项](M1_Quality_Review.md#decision)跟踪 | D02 数学表达与 D04 原答绑定、教学归因仍由[教学反馈专项](M1_Teaching_Feedback_Quality.md#d02-lab)处理。D03 只按原条件重开 |

阶段 0 交付限于文档与离线核对，不改正式代码、Prompt、模型配置或 Lab，不发起外部推理或部署。后续方案、工具修改和业务改造按[阶段计划](#plan)分别评审、授权。

<a id="assembly"></a>
## 2. 模型实际收到的内容从哪里来

```mermaid
flowchart TD
  A["业务事件和已保存状态"] --> B["确认本次职责、用途和执行步骤"]
  B --> C["取受理时模型、版本、输出契约和预算，确定适用规则与片段"]
  C --> D["读取所选片段，展开版本化共享规则"]
  A --> E["业务模块准备事实、活动指引、上下文、图片和可读材料"]
  E --> F["整理本轮输入和可用工具"]
  D --> G["构建模型请求"]
  F --> G
  C --> G
  G --> H["模型返回工具调用或结构化候选"]
  H -->|"获准读取且预算允许"| I["核对授权并返回工具结果"]
  I --> G
  H -->|"提交候选"| J["核对原始业务字段、解析结果与保存内容"]
  J --> L["检查业务规则与采用条件"]
  L -->|"特定失败允许修正"| B
  L --> K["采用、转人工、跳过或结束"]
```

图示为审查范围，原始字段校验是否生效需逐项核实。图中分支依用途启用。工作流可能先准备事实再发起调用。一次业务操作可完全不调用模型，也可能触发多次调用。工具返回和修正请求都可能改变模型下一次看到的内容。

| 组成 | 谁负责 | 本次核对到的行为 |
|---|---|---|
| 业务步骤与模型 | [配置目录](../../../../src/m1/server/src/deermind/bootstrap/model_catalog.py) · [绑定选择](../../../../src/m1/server/src/deermind/abstractions/ai/contracts.py#L95) | 模型按步骤、场景、全局默认依次取值。调用优先查 `用途@执行步骤`，再退到用途。运行时用已绑定的配置。配置步骤名可与实际 step_key 不同 |
| 用途和允许片段 | [用途注册](../../../../src/m1/server/src/deermind/bootstrap/prompts.py#L41) · [指令加载](../../../../src/m1/server/src/deermind/foundation/ai/prompts.py#L21) | 以 owner、type、id 查来源，按版本取目录。拒绝空片段列表、未登记片段、缺失或空正文。构造时读一遍全部默认片段，检查可读性 |
| 静态组合 | [全部选片规则](M1_Prompt_Inventory.md#parts) · [共享关系](M1_Prompt_Inventory.md#shared) | 运行时按给定顺序读文件，展开同包显式锁版的单层共享标记。基准题从 v1、领域资料分析从 v6、学生交互从 v26 开始用空行拼接，保留旧版分隔方式。写作时另有 8 条规则复制到正文 |
| 本轮输入 | [调用组装](../../../../src/m1/server/src/deermind/foundation/ai/execution.py#L66) · [领域资料例外](../../../../src/m1/server/src/deermind/bootstrap/domain_operation.py#L129) | 通常传用途、片段名和动态材料。领域资料分析在 prepare 先取正文，再传 CallInput。两条路径共用底层加载器，追踪位置不同 |
| 动态行为指引 | [默认活动指引](../../../../src/m1/server/src/deermind/product/public/catalog.py#L44) · [学生上下文](../../../../src/m1/server/src/deermind/spaces/interaction/student_context.py#L105) | 默认教学、自由交谈、检测指引，按场景提供的教学规则、策略、转移、历史和当前提问都会影响决策。原始材料须与可执行指引区分 |
| 图片和工具 | [材料目录](../../../../src/m1/server/src/deermind/spaces/interaction/learning_materials.py#L78) · [工具定义](../../../../src/m1/server/src/deermind/bootstrap/student_tools.py#L26) · [授权](../../../../src/m1/server/src/deermind/infrastructure/ai/agent.py#L73) | 活动原文、课程资料、已发布掌握状态分别对应 activity、course、published 三类读取工具。模型先见编号、名称和可选摘录，完整引用留在调用记录。可用工具受绑定与本轮授权共同限制。按需补入的结果、题图、学生照片均须独立核对 |
| 输出和预算 | [Agent](../../../../src/m1/server/src/deermind/infrastructure/ai/agent.py#L147) · [模型适配](../../../../src/m1/server/src/deermind/infrastructure/ai/models.py#L227) | 结构化输出契约、工具描述、模型、思考设置、输出上限都会影响结果和成本。片段字符数不能直接推算实际 token 或节省比例 |
| 补充指令 | [配题](../../../../src/m1/server/src/deermind/bootstrap/material_operation.py#L316) · [供题](../../../../src/m1/server/src/deermind/bootstrap/supply_operation.py#L165) · [评价](../../../../src/m1/server/src/deermind/bootstrap/evaluation_operation.py#L215) | 序号错、证据引用不合规等特定分支会重组输入。追查时应保留触发原因和实际使用的那次输入，避免只对比首次请求 |

<a id="records"></a>
### 2.1 优先复用的证据

| 要回答的问题 | 已有来源 | 还要核对什么 |
|---|---|---|
| 业务交给模型什么 | [调用输入与绑定摘要](../../../../src/m1/server/src/deermind/foundation/ai/execution.py#L84)固定组合后的 instructions、本轮 prompt、材料引用和授权工具。同键复用会检查摘要 | [调用结构](../../../../src/m1/server/src/deermind/abstractions/ai/contracts.py#L120)转换后没有单列选片名和顺序，须结合受理版本及工作流查选片原因 |
| 每次模型请求包含什么 | [请求附件](../../../../src/m1/server/src/deermind/infrastructure/ai/models.py#L131)保存消息、请求参数、模型、思考档、温度和上限，按调用、尝试、轮次和传输序号关联 | 这是供应商适配前的内部请求。[适配器](../../../../src/m1/server/src/deermind/infrastructure/ai/models.py#L208)仍可转换参数。核实图片顺序、工具回合和重试，不能宣称与最终 HTTP 请求逐字相同 |
| 模型返回什么，程序采用什么 | [响应记录](../../../../src/m1/server/src/deermind/infrastructure/ai/models.py#L245)、[保存候选](../../../../src/m1/server/src/deermind/infrastructure/ai/execution.py#L115)和[业务读取](https://github.com/ivgotcrazy/deermind/blob/89b9b7e42fe400474397175d643657ed6816b62a/src/m1/server/src/deermind/bootstrap/student_operation.py#L874)分层核对 | 可用响应已移除推理片段。候选可能补默认值，业务还会复核或拒绝。按需比对原始业务字段、解析结果和最终事实 |

先按已有引用定位首次差异。不能由现有证据恢复时标为未知，只评估补记必要的版本、片段顺序或分支依据。不得为定位问题复制完整作答、图片或第二套请求记录。

<a id="flows"></a>
## 3. 九个业务场景的调用关系（实施前）

下面按业务执行顺序说明。每个标题可跳转到相应的用途、版本、输出契约和指令文件。箭头表示结果传递或处理先后，不承诺每次必调，也不表示后一步自动获得前一步全部输入。

### 3.1 [教材解析](M1_Prompt_Inventory.md#pages)

[新建内容树](../../../../src/m1/server/src/deermind/product/materials/assistant.py#L486)打开复读、校对和原文清点。按页处理，前页目录和末尾题目可进入下页输入。程序准备原图、缩放图、连通区域和候选裁图。

- 独立清点 book_source_inventory 先读原页。book_outline 初读 → book_page_review 对着原页和初稿复读 → book_page_proof 核对复读结果和实际裁图。
- 当前新流程校对、调框后有实际裁图时，book_source_crops 按页盲读全部编号图。book_source_compare 对照独立清单与修订后节点。程序汇总节点、差异和核对项。前面的清点可供校对和对照使用。
- [页间材料](../../../../src/m1/server/src/deermind/bootstrap/book_operation.py#L884)与[页内工作流](../../../../src/m1/server/src/deermind/bootstrap/material_operation.py#L541)都含指令。只重放正文会丢失图的用途、编号及读图顺序。

### 3.2 [教材原题入库](M1_Prompt_Inventory.md#items)

[原题工作流](../../../../src/m1/server/src/deermind/bootstrap/material_operation.py#L237)依次调用 book_question_read → book_question_check。第二次取得原题材料及初读候选，要求独立核算后对照并返回完整题卡。它能看到候选，不能按完全盲解统计。结果交题库核验，未在这里给学生判分。

### 3.3 [领域模型提炼](M1_Prompt_Inventory.md#domain)

[新作业](../../../../src/m1/server/src/deermind/bootstrap/book_operation.py#L808)采用 [分节提炼流程](../../../../src/m1/server/src/deermind/product/materials/extraction.py#L34)。

1. [每节](../../../../src/m1/server/src/deermind/product/materials/section_extraction.py)先用 book_section_intent 识别意图和出处，再分别提炼 book_section_kc 与 book_section_application。两者共享意图依据。
2. [同单元候选比较](../../../../src/m1/server/src/deermind/product/materials/extraction_merge.py)按需调用 book_kc_pair、book_application_pair。程序处理比较结果，随后按归并后的知识生成 book_kc_understanding。
3. [关系判断](../../../../src/m1/server/src/deermind/product/materials/extraction_relations.py)依次处理运用任务引用知识 book_teaching_use、前置依赖 book_prerequisite。程序隔离循环，再对有相应理解要求和候选的任务运行 book_understanding_overlap。结束时检查可保存性。

### 3.4 [基准题建设](M1_Prompt_Inventory.md#anchors)

[按任务和角色推进](../../../../src/m1/server/src/deermind/product/materials/anchors.py#L207)。独立题先走 anchor_generate → anchor_solve → anchor_review。**盲解只提供可见题面和问数**。复核需要任务、题卡、独立解答及检查项。程序和审核流程承担后续裁决。

独立题确认后，anchor_types 评估待判迁移类型，初判排除项按需交 anchor_counter 反查。适用类型再走生成、盲解、复核。生成与复核分别按独立、A 表征、B 干扰、C 输入类别选择一份角色片段。迁移变更指令也写在 [生成输入](../../../../src/m1/server/src/deermind/product/materials/anchors.py#L257) 里。角色片段不能改变盲解的可见范围。

### 3.5 [选题与补题](M1_Prompt_Inventory.md#supply)

[业务层](../../../../src/m1/server/src/deermind/spaces/domain/supply.py#L384)先决定可用题源、评价范围、基准和缺额。下列是工作流能力，各入口仍受这些条件限制。 举例说，理解专项会跳过这里的课程题库检索。可评价的题库候选还要通过[生成来源、题版及核验记录检查](../../../../src/m1/server/src/deermind/spaces/domain/bank_queries.py#L248)，不能用练习题的检索结果代替。

- [题库路径](../../../../src/m1/server/src/deermind/bootstrap/supply_operation.py#L117)按窗口取候选 → check_supply，可附图。编号错误有纠正分支。程序采用符合条件的题，满足需求即可结束。
- [补题路径](../../../../src/m1/server/src/deermind/bootstrap/supply_operation.py#L192)在仍有缺额且允许生成时进入 generate_supply → solve_supply → check_supply。程序先给盲解看编号和题卡，再把依据、盲解和候选交复核，最后决定能否供题。见[两次输入的差别](../../../../src/m1/server/src/deermind/bootstrap/supply_operation.py#L332)。
- 两条路径共享指令正文，配置键分别是 check_supply 与 check_supply@check_candidates。验证要分开做。

### 3.6 [错题本](M1_Prompt_Inventory.md#notebook)

[照片识别](../../../../src/m1/server/src/deermind/bootstrap/recognition.py#L74)使用 notebook_recognize，输入包括图片、课程目录、知识与任务名称，修正时按条件附上次候选和编辑信息。学生确认、归属处理由业务控制。[答案核验作业](../../../../src/m1/server/src/deermind/bootstrap/notebook_proof.py#L89)顺序为 notebook_solve → notebook_review → 保存核验结果。两类作业分开触发。正式检测错题有现成题目，不能把上传识别当成每次收录的必经步骤。

### 3.7 [学生交互](M1_Prompt_Inventory.md#student)

以下为实施前路径。新请求将取消[教学规则复核](#retire-teaching-check)和[独立评价跟进](#mastery-input)，普通对话与求助后的讲解保留。

这是建议最先做组装验证的场景。[工作流](../../../../src/m1/server/src/deermind/bootstrap/student_operation.py#L217)有 6 个后台步骤，使用两个用途。growth_greeting 单独生成首页寄语。其余 5 步均绑定 student_conversation v43 和 ReplyCandidate v23，选片和输入不同。

| 学生正在做什么 | 程序已经知道什么 | 实际发给模型的指令 | 下游处理 |
|---|---|---|---|
| 普通提问、讲解、请求练习 | mode 为 conversation，能取得当前活动和本轮材料。学生的真实意图可能未知 | 主指令全文，按需附材料目录与工具 | 返回候选后再决定回复、活动转移、准备检测或供题 |
| 提交程序可判的作答 | program_feedback | 跳过本次模型反馈 | [直接提交处理](../../../../src/m1/server/src/deermind/bootstrap/student_operation.py#L251)，保留这条零调用路径 |
| 需要模型反馈的作答 | answer_feedback，题目和作答已经确定 | 同一主指令，按需附图 | 提交作答反馈后返回，不能引发新活动 |
| 检测中发消息 | detection_message，已知当前检测事实，尚不知道是求助还是询问评价 | 同一主指令 | 先尝试评价跟进，再按条件处理求助 |
| 已确认检测后求助 | post_detection_help，检测轮已关闭 | 主指令加 after_round | 生成辅导候选，禁止重复分类求助 |
| 需要按已发布评价跟进 | 已有评价结果和后续问题 | 仅 after_evaluation | 按本次评价回复，不再走供题分支 |
| 需要压缩旧消息 | 已有历史及摘要材料 | 仅 summary | 更新活动摘要，不能推进教学 |
| 讲解候选的规则编号未满足要求 | 命中教学上下文和规则检查条件 | 仅 check_teaching | 交回教学流程核对，不能据此承诺数学正确 |

**一个可复查的例子。** 学生问「这两个分率能连乘吗」。程序知道是当前对话，却未必知道学生正在请求讲解、质疑上一步或更换话题。它把 [主指令](../../../../src/m1/server/src/deermind/spaces/interaction/prompts/student_conversation/v43/instructions.md) 和本轮上下文交给模型，候选返回后才有意图。若按最终意图提前删除其他规则，会形成循环依赖。提交书写题时则已经明确是作答反馈，可以优先试验按该条件收窄指令。

[教学检查触发器](https://github.com/ivgotcrazy/deermind/blob/89b9b7e42fe400474397175d643657ed6816b62a/src/m1/server/src/deermind/bootstrap/student_operation.py#L529)只对带教学信息的讲解候选、可选定的教学上下文和规则编号缺漏、重复等条件起作用。即使检查片段中有数值核对要求，未触发时也不会执行。这解释了为什么不能把「有检查 Prompt」等同于「每次讲解都经过复算」。

### 3.8 [学习评价](M1_Prompt_Inventory.md#evaluation)

[评价作业](../../../../src/m1/server/src/deermind/bootstrap/evaluation_operation.py#L315)先查检查点。当前正式检测作答有 round_ref 时直接保存相应结果，不做第二次作答证据 LLM 判读。interpret_submission 虽在来源表中，当前[评价绑定](../../../../src/m1/server/src/deermind/bootstrap/evaluation_operation.py#L64)只启用 interpret_teaching。非作答来源有可解释候选且无检查点时，再取得历史、组装材料与图像，必要时处理引用纠正。掌握度的发布由评价流程负责。作答判题、教学证据解释、评价后对学生的回复分属三处。

### 3.9 [资料与辅助分析](M1_Prompt_Inventory.md#materials)

以下为实施前基线。该场景的 15 个用途已确认[全部退出正式业务流程](#stage2-materials)。

| 入口 | 内部关系与边界 |
|---|---|
| [资料提取](../../../../src/m1/server/src/deermind/bootstrap/material_operation.py#L566) | 没有对应版本任务模式时由 material_extraction 处理资料页。不要和 book_outline 的内容树链重复计数 |
| [领域资料分析](../../../../src/m1/server/src/deermind/bootstrap/domain_operation.py#L129) | domain_intake_analysis 在 extract 和 compare 中二选一。位置表、候选键和材料来自业务输入，与按节 KC 提炼分开 |
| [配题](../../../../src/m1/server/src/deermind/bootstrap/material_operation.py#L270) | [旧分支](#materials-fifteen)按作业版本分流。v3 初筛 → 程序校验 → 每批至多 3 个候选目标独立核验。未找到新作业入口及活动注册 |
| [评价草稿](../../../../src/m1/server/src/deermind/product/materials/assistant.py#L379) | book_assessment 仍有历史工作流和配置映射，新 assess 请求返回 409，评价随领域模型派生 |
| [整单元旧入口](../../../../src/m1/server/src/deermind/bootstrap/book_operation.py#L808) | 分节标志优先。缺少该标志时，旧分章路径使用 book_teaching。旧 unit_teaching 路径为取证 → 可选提纲 → 草稿 → 复核或紧凑修订，按条件接知识目录、知识准入、任务准入及覆盖检查。共 10 个用途共享一个配置步骤。不得把 review 和 amend 画成每次串行执行 |

<a id="issues"></a>
## 4. 问题、影响与处理建议

<a id="review"></a>
### 4.1 六个关键问题和三个补充问题

下表是评审后的处理清单。P01–P08 沿用初版编号，原始观察见[第 4.4 节](#observations)。同一项可以涉及多个观察，不重复派发改造。**离线复现表示已经找到能触发差异的输入，线上发生频率和学生影响仍未测定。**

| 评审项 | 已有证据与风险 | 本专项处理与验收去向 |
|---|---|---|
| 关键 1　审视完整调用 | P01、P02、P04。静态指令和业务输入分散，最终采用还取决于程序 | 阶段 1 定义[调用边界](#scope)，阶段 2 逐用途标明必需事实、禁止信息和结果使用者。缺一项不能将该分支列为可验证 |
| 关键 2　复核缺少依据 | P04、P08。[反例 A](#review-input) 中，变更题目和近期消息未改变复核输入 | 阶段 2 已确认[取消当前教学规则复核调用](#retire-teaching-check)。阶段 4–5 核对新请求零调用、活动约束仍生效，教学内容正确性另由教学反馈专项验证 |
| 关键 3　漏填被默认值掩盖 | P07。[反例 B](#review-output) 中，漏填与明确填空经保存后无法区分 | 旧例保留用于验证信息丢失。新判题无外部帮助判读职责，按[已确认边界](#grading-help)验证。其他用途按各自契约检查必填字段 |
| 关键 4　Lab 对照失真 | P05。[反例 C](#lab-cases) 覆盖旧版合同、基准题角色、公共规则展开 | 阶段 3 须先验证实验能否重现基线。不满足条件的对照不用于切换。阶段 4 只对已核实的分支做实验 |
| 关键 5　组装适用条件 | P01、P03、P06。按文件长短决定拆分会误伤简单用途 | 阶段 2 用[四条判据](#selection)逐项选择保留或改造，每个改造项给出最小变更与预期收益 |
| 关键 6　成功和停止条件 | P01–P08。样本未退化仍可能增加维护成本 | 阶段 3 冻结样本、预算和收益证据。阶段 4–5 按[采用条件](#acceptance)裁决，阶段 6 核对保留与回退记录 |
| 补充 1　历史选片 | P03、P07。[反例 D](#history-case) 显示旧文件可能配上新选片方式 | 阶段 3 识别受影响旧版，阶段 4–5 覆盖新执行、在途恢复和回退。无法恢复时禁止强换版本 |
| 补充 2　规范与实现偏差 | P02、P06。规范旧指向已失效，对话指令列出的指引种类多于默认实际提供种类 | 本版先修订[规范的资料来源](../engineering/standards/Prompt_Standard.md#assembly-source)。阶段 2 对照采用快照，阶段 4 按需修正文案并升版，阶段 6 合验 |
| 补充 3　复用执行记录 | P02、P05。[已有证据](#records)可复查输入、模型请求和候选，尚需区分调用原因与传输内容 | 阶段 1 先用一条调用定位差异，阶段 3 只为无法还原且影响裁决的缺项设计补充记录，不重复存正文 |

### 4.2 反例、责任和处置边界

<a id="review-input"></a>
**A　复核能否判断题意。** [首次请求](../../../../src/m1/server/src/deermind/spaces/interaction/student_context.py#L392)可带原题、引用、图片和近期消息。[复核组装](https://github.com/ivgotcrazy/deermind/blob/89b9b7e42fe400474397175d643657ed6816b62a/src/m1/server/src/deermind/bootstrap/student_operation.py#L529)只取选中的教学上下文、活动指引、规则编号、候选草稿和本轮原话。[复核调用](../../../../src/m1/server/src/deermind/bootstrap/student_operation.py#L412)不再提供读材料工具。

固定追问、同一草稿及触发复核的规则，分别只换题目、只换近期消息、两者都换，四份非空复核输入相同。学生只说「为什么」时，草稿若已把原题读错，[复核指令](../../../../src/m1/server/src/deermind/spaces/interaction/prompts/student_conversation/v43/check_teaching.md)要求的数值修正可能没有独立依据。不能把这个结果当作 D02 的成因证明。

**设计要求**　若只校验规则引用，允许输入不随原题变化。若要核对数值或解释，必须提供该判断需要的已授权原题、作答或对话片段。材料缺失时缩小复核范围，不能凭草稿断言原题或改写数值。不得为此无差别传入全部历史。D04 的具体原答绑定与错误归因仍在[教学反馈专项](M1_Teaching_Feedback_Quality.md#submission-reference)处理。

<a id="review-output"></a>
**B　未填与明确填空。** [作答反馈指令](../../../../src/m1/server/src/deermind/spaces/interaction/prompts/student_conversation/v43/instructions.md#L15)要求显式返回 external_help。两份其余字段完全相同的有效候选，一份缺该字段，一份填 null。[候选模型](https://github.com/ivgotcrazy/deermind/blob/89b9b7e42fe400474397175d643657ed6816b62a/src/m1/server/src/deermind/spaces/interaction/reply_candidate.py#L72)初次解析可区分，经[序列化](../../../../src/m1/server/src/deermind/infrastructure/ai/execution.py#L115)后两个对象内容相同，[重新读取](https://github.com/ivgotcrazy/deermind/blob/89b9b7e42fe400474397175d643657ed6816b62a/src/m1/server/src/deermind/bootstrap/student_operation.py#L874)时都显示字段已提供。因此[业务检查](../../../../src/m1/server/src/deermind/spaces/interaction/answer_feedback.py#L161)单靠字段存在性无法还原模型是否漏报。实验覆盖解析、序列化和再解析，未向数据库写入作答，也未证明某次掌握度更新错误。

**设计要求**　核对受影响分支的必填、禁填、可空字段和覆盖范围，检查原始候选、补值及业务采用。此例描述 v43 的行为。阶段 2 已确认[取消外部帮助判读](#grading-help)，后续不为该字段增加必填检查、补报或重试。

<a id="lab-cases"></a>
**C　指令能读出来，实验仍可能选错。** 以下通过 [Lab 指令入口](../../../../src/m1/quality/prompt_lab/runner.py#L83)做内存对照，不调用外部模型。

| 用例 | 当前观察 | 阶段 3 必须能给出的判断 |
|---|---|---|
| 指定 book_source_compare v4 | [历史定义](../../../../src/m1/server/src/deermind/bootstrap/book_operation.py#L116)为 LegacyPageComparison v2。Lab 切换到 v4 正文，仍取 PageComparison v3 | 旧版复现须与历史输出合同相符。故意用旧正文配新合同可以做单因素实验，但须标明改变的条件 |
| 迁移题与独立题 | anchor_generate 省略选片参数时与 independent 正文相同，与 A 不同。[独立题样本入口](../../../../src/m1/quality/prompt_lab/anchors.py#L86)专用于独立题 | 独立题及 A、B、C 各核对输入角色与实际选片。未知或错配不能默认判为迁移题已验证 |
| 指定自定义正文 | 直接读取 v6 的 [instructions.md](../../../../src/m1/server/src/deermind/product/materials/prompts/anchor_generate/v6/instructions.md)仍含共享标记，也没有自动附加角色片段 | 正式等价实验必须核对展开后的全文。未展开或缺片段仅能作为探索材料，不得据此判定正式版本优劣 |

单独指定版本和 [重放已有实验](../../../../src/m1/quality/prompt_lab/__main__.py#L210)是两个入口。后者会检查原记录的输出结构签名，不能把第一行反例推及所有重放。现有普通文本导入限制见[工具边界](../engineering/tools/Prompt_Lab.md#assembly-validation)。

<a id="history-case"></a>
**D　旧正文和新版选片。** 用相同的 anchor_generate v1 引用读取。按[旧版选片](../../../../src/m1/server/src/deermind/bootstrap/book_operation.py#L163)只取 instructions 成功。套用[当前默认组合](../../../../src/m1/server/src/deermind/bootstrap/material_operation.py#L369)再加 independent，加载器拒绝并返回 configuration_unavailable。此例手工组合了新旧条件，未证明真实在途工作流发生过失败。优先复用已保存候选，确需重组时核对受理版本、片段顺序、公共规则、输出合同、工具和分隔方式。

**补充 2 的具体偏差。** [对话 v43](../../../../src/m1/server/src/deermind/spaces/interaction/prompts/student_conversation/v43/instructions.md#L91)列有 question 指引，[默认定义](../../../../src/m1/server/src/deermind/product/public/catalog.py#L44)实际生成 explanation、chat、detection。核验要以[被采用的课程快照](../../../../src/m1/server/src/deermind/spaces/interaction/student_context.py#L121)为准。此处只登记描述差异，不推断历史空间必然缺少指引，不新增答疑活动。

<a id="selection"></a>
### 4.3 什么情况下值得组装

| 可验证的事实 | 最小处理 | 反例或限制 |
|---|---|---|
| 多个用途执行同一判据，边界与含义一致 | 复用固定版本规则，列出全部使用者 | 命题与复核动作不同，不能把命题者的自评交给盲解 |
| 业务在调用前能确定互斥分支 | 由程序选择分支所需片段 | 普通对话的意图尚未确定，不能用最终意图倒推选片，也不增加一次分类调用 |
| 规则相同，所需事实随业务变化 | 按本次对象、权限和材料可用性组装输入 | 不能为了方便把答案、无关历史和未授权材料一并传入 |
| 职责单一且无可证实的冲突或冗余 | 保留原指令和调用方式 | 不因文件长度、格式统一或片段数量要求拆分 |

先判断该调用是否真的发生，再判断规则和材料各自是否需要变化。多条判据同时适用时分别说明依据，只做能验证收益的部分。分支去向见[清单中的评审方法](M1_Prompt_Inventory.md#disposition)。

<a id="observations"></a>
### 4.4 初版观察与风险编号

**原有观察保留，执行顺序以第 6 节为准。** 下列优先级用于安排分析。没有证据证明长指令就是 D02 的根因。

| 编号 | 已核对的事实 | 实际风险或影响 | 建议与验证方式 |
|---|---|---|---|
| P01 优先 | v43 主指令有 18 个二级标题，加载后 8,583 个字符。普通交互、检测消息与模型作答反馈共用全文 | 明确只处理作答时仍携带计划、活动转移、选题等职责。是否导致错误尚待验证 | 先按已知 mode 比较。普通对话保留必要的意图判断。分别核对漏规则、误切换、判题和成本 |
| P02 优先 | 同一任务的要求可能写在正文、共享规则、代码和本轮材料四处。例见 [迁移类型指令](../../../../src/m1/server/src/deermind/product/materials/anchors.py#L257) 和 [原页校对补充指令](../../../../src/m1/server/src/deermind/bootstrap/material_operation.py#L656) | 只给正文升版可能漏掉实际生效的规则。只看用途版本也无法定位差异 | 逐次能查到选片、固定指令来源、动态依据、输出契约、图片顺序、授权工具及修正分支。先利用现有记录，核实缺项后再设计 |
| P03 优先 | 加载器校验单片是否合法，启动预读全部允许片段。实际选择由调用方决定 | 单片合法不能证明组合正确。例如生成题同时传 A 与 B，或求助只传 after_round。[离线反例](#negative)已验证加载器接受这两种组合，未核实线上是否发生 | 以现有 58 组为基线，分别验证顺序、必选、互斥和独立片段。先用确定性测试，不增加模型调用 |
| P04 优先 | 同名用途可接受不同材料，盲解与复核的可见范围相反。材料工具另有授权检查 | 共享上下文若夹带参考答案、未授权材料或已结束活动的指令，会改变业务结果 | 对盲解、检测进行中、检测后求助、补题复核各设一对「必须有／不得有」的输入检查 |
| P05 优先 | 35 个 Lab 可读用途包含 12 个旧用途（含第八批核实的旧配题 2 个）及已停用的评价草稿。现行 31 个中 22 个可直接读取，其余 9 个分布在错题本、供题、学生交互和学习评价 | 简单用 35 除以 47 会高估现行业务的验证范围。即使可读也可能无法还原图片和工具 | 按场景和分支分派实验与 K3s 验证。对照模型实际可见请求，不能只比 Markdown |
| P06 随批处理 | 写作期快照与运行时共享并存。book_outline 同时依赖两者，快照工具只检查最大版本的单文件用途 | 只改一处规则或只跑一种检查，会漏掉另一种影响。当前快照检查通过 | 分开列出引用者和复制者。改规则时按受影响用途验证，无需一次性合并两种机制 |
| P07 随批处理 | 后台仍登记旧整单元步骤和已停用入口。学生摘要、教学检查、跟进共用回复契约 | 配置可见性、实际使用、契约适配度容易混淆。单独拆输出结构又会引入兼容和回放成本 | 历史分支先标明范围并保留固定版本。只有证实共享契约造成错误或明显成本，才评估拆分 |
| P08 转回教学反馈 | [D02 对照](M1_Teaching_Feedback_Quality.md#d02-lab)有答案数字正确、解释错误的结果。12 份完整回答中另有 5 份尝试用分数图表示 15/32，超过[客户端上限](../../../../src/m1/clients/src/student/features/conversation/tutorMarkdown.ts#L90) 24 | 结构合规、动作获准不保证讲解正确或图示能显示。输出中出现越界图示与实际页面表现需分别核实 | 保留数学正反例和图示边界样本。组装阶段检查既有约束仍在，数学表达改进和学生实际反馈另行验证 |

**暂不做的事**　不按文件长度统一拆分，不让模型再决定一次应该加载哪些规则，不把重复出现的相似句子一律抽成公共规则，不新建后台 Prompt 编辑器，不清理旧版本。优先利用已存在的业务状态、版本加载器和测试工具。若一次改造只增加文件数量且无法证明运行行为更容易核对，建议保留原样。

<a id="validation"></a>
## 5. 验证如何分工

### 5.1 阶段 0 已完成的离线核对

| 检查 | 本次结果 | 证明范围 |
|---|---|---|
| 从目录反查注册表 | 456 份均归入已登记用途或共享片段。47 个默认版本与各自目录最高版本一致，默认引用文件缺失 0 | 只说明本次仓库状态，不能改成运行时自动取最高版本 |
| 从调用目录反查用途 | 42 步展开 51 个键，去掉步骤后缀得到 46 个用途。唯一未映射项为 interpret_submission | 已核实配置差异，未据此推算真实调用量 |
| 正式加载器读取 | 58 组静态指令均可读取，无空正文、未展开共享标记 | 按清单组合逐组读取，未运行工作流，不证明其他组合会被拒绝 |
| Lab 指令对照 | 35 个直接可选用途的 41 组正文逐字一致 | 仅核对显式选片后的指令，不含本轮输入、图片、工具、输出质量 |
| 写作期快照 | [快照检查](../../../../src/m1/quality/prompt_snapshots.py)无参数执行通过 | 仅覆盖登记的 8 条规则和 14 个最新单文件用途 |

**复核办法**　在 src/m1 的服务端 Python 环境加载 [prompt_sources 与 configure_prompts](../../../../src/m1/server/src/deermind/bootstrap/prompts.py)，以 [清单第 3 节](M1_Prompt_Inventory.md#parts)的组合逐个执行 read。用 [STEPS](../../../../src/m1/server/src/deermind/bootstrap/model_catalog.py) 的 calls 拆出用途前缀比集合。在本地启用材料模型配置以枚举 Lab 用途，对可选项按相同片段执行 `runner.instructions(key, "current", None, parts)`，逐字比较返回正文。另运行 `python -B quality/prompt_snapshots.py`。上述读取不需要发起推理请求。

<a id="negative"></a>
**反例自查。** 直接调用同一个 PromptLibrary.read，绕过工作流选片，不向模型发送请求。以下组合偏离当前业务调用约定，最后一项是未登记名称的对照。

| 用途 | 手工传给加载器的片段顺序 | 实际返回 |
|---|---|---|
| anchor_generate v6 | instructions → A → B | 同时展开两种迁移角色，3,386 字符 |
| student_conversation v43 | after_round | 缺少主指令仍读出 139 字符 |
| domain_intake_analysis v6 | compare → instructions | 顺序颠倒仍读出 645 字符 |
| student_conversation v43 | instructions → instructions | 同一正文重复，17,166 字符加两个换行，共 17,168 字符 |
| student_conversation v43 | invalid | 拒绝，AIRejected |

这些结果说明加载器只保证片段可读且名称在允许范围内。当前业务代码通过固定调用顺序避开这些组合。后续若选片条件增加，优先在业务组装处用测试约束实际组合，公共加载器无需理解每条教学规则。

<a id="trust"></a>
### 5.2 对照实验开始前的三个检查

先用**未修改的正式基线**核对实验入口，排除工具差异，再比新版。阶段 0 仅验证了指定的 41 组静态指令相同。每份实验记录注明实际通过哪一层，后两层不能由第一层推断。

| 层次 | 怎么验证 | 不通过时 |
|---|---|---|
| 指令一致 | 同一用途、受理版本、角色和片段顺序，比较公共规则展开、分隔和最终正文。覆盖[反例 C、D](#lab-cases)及[无效组合](#negative) | 找出漏片、错版或错配。只保留为探索证据 |
| 请求一致 | 固定同一业务输入及引用，比较本轮消息、上下文、图片顺序、工具和授权、输出合同与结构、模型和推理档、温度、上限、超时及重试。内部请求与实际发出层分开比较 | 仅有内部证据时标明范围。不能还原的条件列入现有 K3s 验证，不用删图、删工具的请求代替 |
| 业务结果一致 | 将相同响应交给正式解析、校验和业务处理，比较接受、拒绝、修正、降级或跳过，以及最终落账和学生可见结果。核对漏字段、显式空值、越权与失败分支 | 相同响应得到不同裁决时先定位处理差异。无法在 Lab 验证的部分交集成验证，验收前不切换 |

在计划里列清允许变化项。只移动文件时要求组装结果相同。按模式删减规则时允许指定正文变化。若同时改变合同与内容，只能评价整体结果。能在 Lab 验证的部分须做对照，确实不能覆盖的分支必须有现有 K3s 的对应场景、基线与结果判据。无需为了某个场景补齐所有 Lab 功能。

### 5.3 各场景验证分工

| 范围 | 先在本地或 Prompt Lab 对照 | 需要到现有 K3s 补验 |
|---|---|---|
| 教材原页、教材题、错题上传 | 复用本轮第一节页面快照检查输入编号、图片顺序和候选传递。能独立还原的文本子步骤单测 | 原图、框选、复读、题图与裁图、学生确认、审核保存。离线回放不代表重新识别成功 |
| 领域提炼与基准题 | 固定本轮第一节新建的意图、节点、任务、题卡等输入，逐步骤比。独立和 A/B/C 分开，盲解核对不含答案 | 本节内的传递、程序合并与循环处理、候选采用和审核。跨节行为不签收 |
| 供题和评价 | 固定题源、可见题卡、作答渠道及评价要求，分别对照选题、补题、解题和复核。可构造样本时用 Lab 单独测 | 核对正式检测与练习题源、判题、评价发布、无模型调用路径及真实重试 |
| 学生交互、寄语 | 按已知 mode 准备正反例。以本节新例走共用实现，先确认最终请求与正式路径一致 | 多轮历史、工具授权、图像、检测求助前后边界、正常对话查评价、摘要、寄语及渲染 |
| 退出与历史路径 | 验证新作业不再绑定和调用，保留已有版本读取和回放用例，退出项不做付费对照 | 按[退出范围](#materials-adoption)核实旧入口、现行作业、历史在途恢复及回退 |

[Lab 操作说明](../../../../src/m1/quality/prompt_lab/README.md#L127)区分指令加载、结构校验和业务验证。正式用途入口没有学生会话的一键复现功能。D02 使用正式上下文构造器配合 Lab 底层调用，说明部分文本场景可以单独测。若同一业务场景无法复现真实输入，不以简化实验替代集成验收。

<a id="acceptance"></a>
### 5.4 采用条件与停止规则

**每项改造须同时满足全部底线和至少一项可验证收益。** 对未改用途只核对影响范围和回归结果。阶段 3 逐项确定基线、期望变化、最接近的正反例、重复上限与费用预算，不能在看到结果后修改过关标准。

| 底线 | 验收证据 |
|---|---|
| 事实和规则齐全 | 对照每个分支的必需、可选、禁止信息。材料不足时缩小职责或明确拒绝，不凭空补充 |
| 权限不扩大 | 盲解无答案、检测中不泄题、无关材料不可读，工具授权及可执行动作不扩大 |
| 业务结果不劣化 | 固定输入逐例看原始候选、校验与最终采用。无新增明确错误，已有关键硬约束必须满足。新错不能用其他题的改善抵消 |
| 不增加非必要调用 | 分开记录业务调用、工具回合、格式修正和重试。纯程序路径保持零模型调用，不为组装引入模型路由 |
| 历史可读、在途可恢复 | 受影响的旧请求、已保存候选、新执行、恢复和回退逐项核实。记录哪些直接复用、哪些需重新组装 |
| 受影响流程通过 | 在 Lab 核对所有可覆盖场景，按第 5.3 节补验真实流程和异常路径，留下环境、版本、用例和结论 |

**收益如何证明。** 每项提前选定下列至少一类，在相同边界下给出改造前后的证据。

- **规则和输入。** 用相互冲突的规则或明确无关的输入举例，证明冲突消失或无关内容移除，且必需内容仍在。
- **成本和维护。** 在相同模型、思考档、温度、上限、超时和重试策略下，报告每次业务完成的实际 token、耗时、截断与失败，或证明同一规则的独立维护点减少。不能用字符数估算节省，也不能只统计成功响应。
- **定位和拦截。** 用一条实际记录还原原先不可追溯的指令和材料来源，或用同一对正反例证明原先漏过的错误现在可被确定性检查拦截，正常路径仍通过。

**停止和回退。** 出现硬约束违反立即停止该项切换。出现新的疑似错误先查请求差异，只在预算内复核。无法证明不劣化、无可验证收益或预算用尽时，保留原方案，记录样本、影响和重开条件。无法在 Lab 验证的路径可在测试环境运行候选，验证完成前不得作为已采用方案。阻断主线的错误单独上报，不用放宽工程要求换取通过。

<a id="plan"></a>
## 6. 阶段安排和返回条件

| 阶段 | 交付与进入下一阶段的条件 | 状态 |
|---|---|---|
| 0 现状盘点 | 本文和[逐用途清单](M1_Prompt_Inventory.md)覆盖现状、六个关键问题、三个补充问题、证据边界和责任去向。确认范围、阶段与采用条件后进入阶段 1 | 已通过 |
| 1 调用与组装设计 | 明确业务职责、事实、权限、规则、输出和采用。沿现有记录推演下表三个场景，确认谁选片、谁校验以及缺少信息如何处理 | [设计结论](#call-unit)及[整体复查](#stage1-review)已通过 |
| 2 逐用途审视 | 47 个用途各有去向。变更项列出分支、必要及禁止信息、输出字段、依赖、预期收益和验证路线。旧路与停用项注明追溯依据，不强制重构 | 已审视 47/47。[第一批](#stage2-student)三项优先议题已确认，第二批[迁移类型排除](#anchors-types)和[盲解分流](#anchors-solve)已确认，第三批[整题逐项复核](#supply-whole)和[临时题失败处理](#supply-failure)已确认，第四批[错题局部更正](#notebook-recognize)和[求解失败分流](#notebook-solve)已确认，第五批[原题与讲解材料的边界](#items-boundary)和[复核变更提醒](#items-changes)已确认，第六批[初读对照方案](#pages-adoption)和[裁图异常处理](#pages-exceptions)已确认，第七批[同目标 Task 的能力要求合并](#domain-same-task)、[特例取舍](#domain-special-task)和[预期运用知识](#domain-use)已确认，第八批[全部退出](#stage2-materials)已确认。[整体复查](#stage2-review)已通过 |
| 3 工程设计与验证准备 | 先核验基线，评审工具缺口、工程边界、批次、预算和回退。获准后补齐必要能力并复验。三个代表场景均须有可执行路径。可测部分通过[三层检查](#trust)中对应层次，其余列明 K3s 基线与补验用例，方可进入阶段 4 | [设计与验证准备](../engineering/implementation/Prompt_Architecture_Implementation.md)已按[原评审意见](#review-trace)修订并通过。[工具补齐与复验](../engineering/implementation/Prompt_Architecture_Implementation.md#offline-results)已通过 |
| 4 分批改造与对照 | 每批先复现基线，再改造、升版并验证。对所有 Lab 可测分支完成新旧对照，检查程序回归，记录通过、保留原状或待集成验证。对照失真时先回阶段 3 | 4.1–4.5 已评审通过 |
| 5 现有 K3s 验收 | 在原测试环境核对 API、Worker 的实际版本，补齐多轮、工具、图像、持久化及恢复回退。按[采用条件](#acceptance)逐项确认采用或回退，未验证项不能签收 | [第一节分项结果](../engineering/implementation/Prompt_Architecture_Implementation.md#phase5)已通过 |
| 6 收尾与交接 | 同步规范、清单、实验与回退记录，按下表交接未解决问题。明确每项最终去向，恢复 D02、D04，D03 沿原条件重开 | [交接结论](#handoff)已通过 |

**后续批次的准入要求**　先在三个代表场景跑通对照办法。每批开始前，再对本批涉及的其他分支执行同样的基线检查。历史合同错配、角色不符、公共规则遗漏必须能被识别并阻止错误对照。无需在阶段 3 一次性适配所有历史版本。

### 6.1 三个代表场景

| 场景 | 设计推演与验证重点 | 最低证据 |
|---|---|---|
| 学生作答反馈与普通对话 | 已知 mode 时收窄职责，未知意图时保留综合判断，混合作答只判指定项 | 对比普通追问、主观作答、混合与纯客观作答。加入反例 A、B 和检测中求助，核实跳过、缺证据与权限边界 |
| 基准题生成、盲解与复核 | 同一任务对照独立及 A、B、C，明确不同角色的可见信息 | 角色与指令相符，盲解不见答案，复核有判断依据。错误组合可拦截，受影响的旧版有可验证的读取和恢复路径 |
| 成长寄语 | 检查单一职责调用能否维持简单 | 保留现有调用作对照。无需分拆时不增加调用、输入、配置或新的维护点 |

### 6.2 交接清单

| 事项 | 本专项负责 | 返回业务专项时保留 |
|---|---|---|
| 教学复核依据 | 取消教学规则复核调用，保留教学指引和程序校验，确认没有二次改写 | [D02、D04](M1_Teaching_Feedback_Quality.md#d02-lab)的题面、学生原答和教学归因样例。不得将架构验收当成教学质量问题关闭 |
| 作答帮助依据 | 新判题不要求模型识别外部帮助。旧版漏填反例只作追溯。验证新请求不消费外部帮助判读，系统实际提供帮助的记录仍能核实 | 与[评价质量专项](M1_Assessment_Quality.md#whole-verdict)同步，既有判题和掌握历史不重算 |
| 工具与规范 | 向 Lab 记录三个反例的复验状态，注明可支持及保留限制。核对活动指引与采用版本 | 只交接仍有缺口的分支、影响及重开条件，避免同一问题在多个文档分别定规则 |

<a id="call-unit"></a>
## 7. 阶段 1 设计结论

### 7.1 一次模型调用的职责与边界

**一次逻辑调用负责一项能独立交付结果的业务任务。** 这里的任务指本次交给模型的工作，与领域模型中的 Task 分开。程序能直接完成的判断由程序处理。每次调用先回答以下四个问题。

| 问题 | 以混合作答判题为例 |
|---|---|
| 处理目标是什么 | 判断程序指定的书写作答项是否满足判题依据 |
| 依据哪些输入 | 题面、必要配图、判题依据、学生原答与待判项标识 |
| 职责到哪里为止 | 只判指定项，不改判程序已判的客观项，不更新掌握度 |
| 交付什么，交给谁 | 按标识返回逐项结论和理由，由程序核对后汇总。全部可由程序判定时跳过模型 |

**默认合在一次调用中完成。** 普通教学对话中，理解学生的疑问、选择讲法和组织回复共同服务于本轮回应。即使指令来自多个片段，也无需把每个思考步骤单独交给模型。

| 需要拆开的情形 | 实际边界 |
|---|---|
| 信息必须隔离 | 基准题生成后，盲解者只看学生可见的题面和材料。复核者再对照任务要求、题卡与独立解答 |
| 中间必须由程序作决定 | 检测中先识别求助。程序确认该轮检测已结束后，才允许进入讲解 |
| 需要独立查证 | 教材原题提取与原页复核分开，复核者依据原页检查提取结果。重复提取一遍不能替代查证 |

**调用按业务职责划分，Prompt 片段按规则的适用范围组织。** 同一调用可以组装多个片段，不按文件数、推理步骤数或重试次数划分业务职责。

<a id="composition"></a>
### 7.2 Prompt 的组成与组织

从五个方面设计一次调用。简单用途可以写在一份指令中，无需对应五个文件或五段固定标题。

| 组成 | 要说清楚的内容 | 以作答反馈为例 |
|---|---|---|
| 职责定义 | 本次目标、允许与禁止的动作 | 只判指定项，不调整掌握度 |
| 知识与规则 | 判断依据和适用边界 | 判题依据的使用规则、等价作答如何处理 |
| 处理逻辑 | 依次核对什么，缺证时怎么办 | 逐项对照学生原答与判据，区分未作答和材料缺失 |
| 动态上下文 | 本次实际对象、状态和事实材料 | 发题时的题卡、逐问判据、本次原答与待判项 |
| 输出约束 | 交付哪些内容，如何与输入对应 | 按作答项标识返回结论和理由 |

**指令按三种方式组织。** 主 Prompt 说明该职责的目标、处理逻辑和输出。公共规则片段提供多个使用者都遵守的标准。场景片段只在程序调用前已经知道适用条件时按需加载。例如基准题生成只选独立、A、B、C 中对应的一种。普通对话尚不清楚学生意图时保留综合判断，不额外调用模型选片。把本次材料与指令分开提供。成长寄语等简单用途可保留单份主 Prompt。

<a id="reuse"></a>
### 7.3 公共规则的提取与粒度

**同时满足三项才提取。** 已有至少两个 Prompt 要使用这条规则。它们对规则的定义、适用条件和判断标准完全一致。规则改变时，所有使用者都应同步修订。仅有文字相似或预想将来复用时，保留在各自的主 Prompt 中。

**以能独立理解和执行的完整规则为最小单位。** 定义、判断标准、必要正反例和例外保持在一起。若多条规则总是一起使用、一起修改，可以合成一个片段。已有单独使用或独立修改的实际需求时再拆开。

| 场景 | 复用边界 |
|---|---|
| 基准题生成与复核 | 两者共用 B4「不得代做」的判定口径和正反例。怎样出题、怎样查证分别写。若 B1～B5 总是共同使用和修订，可合为一片 |
| 日常教学、错题讲解与作答反馈 | 可以共用适龄表达、尊重学生和数学排版规则。是否直接给答案、是否继续引导由各场景决定 |
| KC 与 Task 提炼 | 两者都涉及粒度和去重，但判断对象与成立条件不同，分别维护 |

M1 优先在业务模块内共享，出现实际跨模块需求时再提升到系统级。公共片段不再嵌套引用其他公共片段。评审时应能找到规则的唯一维护位置，列出全部使用者及受影响的版本。同步修订沿用版本绑定，不覆盖历史调用。

<a id="context"></a>
### 7.4 动态上下文和事实材料的组装

**先确定这次判断需要哪些事实，再决定如何取得。** 按调用职责从四类信息中选取材料。处理对象说明这次处理什么，业务状态说明当前处于哪一步，事实依据支撑具体判断，历史上下文补充此前发生的事。无需每次都传齐四类。

业务模块针对每种调用职责，在代码中写明材料的来源、用途、可见范围和缺失处理。公共组装机制按定义组织材料、去重、排序、处理缺失与容量限制。AI 底座执行工具授权检查、调用模型并记录实际请求。M1 不增加配置平台。

**程序主动提供为主，授权工具按需获取为辅。** 依次判断以下三个问题。

1. **允许使用吗？** 未获授权或职责要求隔离的材料属于禁止项。直接输入和工具都不得提供。
2. **调用前能确定具体材料吗？** 无法提前定位时，允许模型在明确需求后通过已授权工具查找。某项判断必须依赖该事实时，取得依据后才能下结论。
3. **缺失会影响当前判断吗？** 已能定位且必需的材料由程序主动提供。只改善效果的可选材料按相关性和容量取舍，需要时再查。

| 场景 | 程序主动提供 | 工具与判断边界 |
|---|---|---|
| KC 提炼、基准题生成 | 前者提供教学意图与关联教材，后者提供 Task、能力要求及相应教材依据 | 原则上由程序备齐，无需模型自行查找 |
| 基准题盲解 | 学生可见的完整题面、小问、选项和必要配图 | 不开放额外检索，隔离参考答案、解法和命题者自评 |
| 学生作答判题 | 本次题卡、判据、参考答案、学生原答和待判项 | 按提交记录取材，不用历史表现替代本次作答 |
| 日常教学、自由交谈 | 本轮消息、必要的空间信息与近期对话。教学时补充目的、计划、进度和活动记忆 | 理解问题后再按需查教材、知识、题目或相关学习记录 |
| 指定材料讲解 | 学生引用的教材选区或指定错题的完整内容 | 直接使用已定位的材料，需要对照或拓展时再检索 |

**只阻止缺少依据的判断。** 例如学生问「我刚才为什么做错了」，需要对应题目、实际作答、已有判题结果及依据。无法取得原答时，若题面完整仍可讲解解法，但不能断言学生在哪一步出错。工具取回失败也遵守同一原则。容量不足时先舍弃可选材料，仍不足就缩小处理范围或明确报告材料不完整，禁止静默截断必需材料。

<a id="call-validation"></a>
### 7.5 调用前后的校验

**调用前检查本次任务能否执行，调用后检查返回的候选能否采用。** 只检查当前分支适用的条件，复用现有校验。调用前有缺项时，程序先尝试补齐或调整。仍不满足时，按[材料缺失规则](#context)阻止调用或缩小职责范围。调用后未通过校验的候选不得直接进入业务流程。

| 时机 | 检查项 | 具体判断与示例 |
|---|---|---|
| 调用前 | 指令完整性 | 核对受理版本、片段组合与顺序。生成 A 类迁移题时，不能选 B 类或同时选两类 |
| 调用前 | 材料完整性 | 必需材料齐全，且与当前对象和版本一致。判题时将本次提交与发题时的题卡对应 |
| 调用前 | 权限与隔离 | 检查实际输入和工具授权。盲解既不带参考答案，也不能通过工具读到答案 |
| 调用前 | 执行条件 | 核对模型能力和容量。需要直接读取手写图片时，模型必须支持视觉输入 |
| 调用后 | 输出结构 | 检查响应是否完整、格式能否解析、字段存在性、类型和枚举值。区分必填、可空与禁填 |
| 调用后 | 输出完整性 | 对照待处理清单检查是否遗漏。要求判断三项，不能只交付两项 |
| 调用后 | 输入输出一致性 | 按标识逐项核对，拒绝重复、虚构或越权改判。返回三条也可能只覆盖两项 |
| 调用后 | 业务约束 | 采用前核对当前业务状态和程序可判定的规则。检测仍在进行时，不能直接启动教学活动 |

**在信息丢失前校验。** 对本次职责需要区分的字段，按[首次解析校验决定](#first-parse)，在首次解析时或解析后、序列化前区分漏填和显式空值。保存和回读不能把漏填变成合格结果。[阶段 0 反例 B](#review-output)用于说明旧版机制，新判题按[阶段 2 决定](#grading-help)取消该字段的业务用途。

**按职责分工。** AI 底座检查模型能力、容量、响应状态和通用格式。Prompt 组装机制核对指令组合、必需与禁止材料，并明确本次分支的输出结构要求。业务模块核对对象对应关系、业务约束和最终采用资格。能直接验算的结果由程序检查。KC 提炼是否合理、讲解是否准确、题目是否有教学价值、学生思路分析是否正确，由相应业务按需复核，不统一追加 LLM 复核。

<a id="failure-handling"></a>
### 7.6 失败处理与停止条件

**先定位失败原因，再判断再次调用能否改善结果。** 程序能依据已有事实确定修复方式时，直接修复并重新校验，不调用模型。例如可以按本次提交标识补取缺失的题卡，不能用默认值代替模型漏报的判断。

| 处理方式 | 允许条件 | 示例与处理 |
|---|---|---|
| 自动重试 | 临时技术故障，未取得可复用结果，原请求仍有效且可以安全重发 | 网络超时、短期限流或服务暂时不可用。保留原请求和调用身份，不重复写入业务结果 |
| 模型修正 | 程序能指出具体错误，现有材料足够，修正后能重新校验 | 待判项 A、B、C 只返回 A、B。明确指出缺少 C，要求按原范围完整返回，重新执行全部相关校验。参见[题库候选编号纠正](../../../../src/m1/server/src/deermind/bootstrap/supply_operation.py#L164) |
| 直接终止 | 当前条件无法满足，重发也无法消除原因 | 必需材料无法取得、模型不支持所需图片、权限不足或账户余额不足。按[缺证边界](#context)停止受影响的判断，记录原因 |
| 转人工处理 | 存在专业判断争议，且该业务已有人工审核流程 | 基准题复核不通过，保留原题、依据和争议点交管理员审核，不自动重新生成。教材解析争议沿用已有核对流程 |

无法明确指出并验证错误时，不以「重新思考」为由重复调用。KC 提炼遗漏、教学解释错误等内容质量问题交所属业务处理，不统一增加模型复核或人工队列。

**次数与预算。** M1 每次逻辑调用默认最多追加一次临时故障重试、一次模型修正。业务可以禁用修正。沿用[分层重试与全局协调](../engineering/foundations/System_Foundation_Design.md#34-分层重试与全局协调)，各层共用原有剩余时间和 Token 预算，不逐层叠加次数，修正也计入用量。达到对应上限或耗尽预算即停止，保留已有结果与失败原因。已有有效候选时，业务写入失败只恢复接收或提交，不重复推理。

**技术失败不产生业务结论。** 判题服务失败时保留学生原答，提示判题暂未完成。不得据此判为未通过或证据不足，不更新掌握概率，也不要求学生修改答案来解决服务故障。

<a id="purpose"></a>
### 7.7 统一调用定义与现有机制

**扩展现有 [Purpose](../../../../src/m1/server/src/deermind/infrastructure/ai/agent.py#L31)，不另建一套调用定义。** 保留用途标识、用途合同、Prompt 引用、输出结构引用和候选类型。由用途关联四项规则，可直接连接所属模块已有的处理函数。下表为设计目标，当前实现尚未统一。

| 规则 | 负责什么 | 以 A 类迁移基准题生成为例 |
|---|---|---|
| 指令组装 | 按已知分支和受理版本确定片段及顺序 | 当前版取通用指令和 A 类片段 |
| 输入构建 | 将业务提供的对象整理成本次材料 | 组合 Task、教材依据、已确认独立题的公开题面和迁移约束 |
| 调用前校验 | 核对职责、分支、材料与授权是否相符 | 角色须与所选片段一致，不能缺参照题 |
| 调用后校验 | 核对本次输出中能直接检查的内容 | 检查题卡、小问、作答项之间的对应关系，交还候选 |

业务流程决定是否调用、读取哪些源数据、怎样推进下一步及何时写入结果。调用定义处理交给它的材料，不查询数据库，不负责盲解调度、审核或发布。[PromptSource](../../../../src/m1/server/src/deermind/foundation/ai/prompts.py#L13)继续登记资源。[PurposeBinding、ExecutionConfig 和 PromptCallInput](../../../../src/m1/server/src/deermind/abstractions/ai/contracts.py#L72)分别固定用途绑定、执行配置与预算，传递本次输入。模型选择、权限执行、传输、预算和重试沿用 AI 底座。

**正式验证与探索分开。** 正式系统和 Prompt Lab 的正式验证共用上述四项规则。Lab 提供冻结的业务材料，对比候选与可离线执行的业务判断，不提交正式业务结果。探索模式允许替换指令、输入或输出结构，标明变化条件。按[三层检查](#trust)说明实际验证范围，工具、图片或状态变化未能复现的部分交 K3s 补验。

**沿用现有版本机制。** 主指令或场景片段修改时升所属用途的 Prompt 版本。公共规则先升版，采用新版的用途同步升版并固定引用。输出结构独立升版。既有调用按受理绑定恢复，不能以当前默认组合替代旧版。优先通过[已有记录](#records)追溯选片、材料、模型设置、候选与最终采用结果。

<a id="stage1-review"></a>
## 8. 阶段 1 整体复查（评审通过）

本轮用现有实现、阶段 0 离线反例和留存的 Lab 请求推演设计。未改正式代码，未重新调用模型或运行 K3s。以下边界与第 7 节一并通过评审。

### 8.1 三个代表场景

| 场景 | 调用前如何选择 | 输出、缺失与采用 |
|---|---|---|
| 学生对话与作答 | [业务程序](../../../../src/m1/server/src/deermind/bootstrap/student_operation.py#L238)先按提交与当前状态分流。纯客观作答跳过模型。书写或混合题只判指定项。普通追问保留意图判断，检测中求助须待程序确认关闭后才讲解 | 核对作答标识、原始必填字段和必要图片。材料丢失不能当成学生漏答。按[第一批决定](#retire-teaching-check)取消教学规则复核，原题缺失时不猜题。业务采用前再看本轮状态，不允许迟到回复开启新活动 |
| 基准题生成、盲解、复核 | [建题流程](../../../../src/m1/server/src/deermind/product/materials/anchors.py#L207)确定独立或 A/B/C。生成与复核按版本各取对应片段。独立题未确认时不生成迁移题。盲解只传学生可见题卡与问数，无工具 | [业务程序](../../../../src/m1/server/src/deermind/product/materials/anchors.py#L432)核对盲解、检查项编号及类型要求。正确报告缺图属于有效发现，不能要求模型猜答案。复核发现内容争议交已有审核流程，回执格式错误才按修正规则处理 |
| 成长寄语 | [已有流程](../../../../src/m1/server/src/deermind/bootstrap/student_operation.py#L222)没有本批事实时跳过模型，有事实时仅给可用表达，保留单份指令、无工具、零修正 | [保存时](../../../../src/m1/server/src/deermind/spaces/interaction/greetings.py#L138)核对当前批次和允许表达。即使结构合法，批次过期或措辞越界也不写入。不增加选片、额外复核或配置 |

**现有记录能定位到哪一步。** 重读 [D03 留存的六次对照](M1_Teaching_Feedback_Quality.md#d03-lab)。每次记录的请求与各自预览一致，逐项结果从原始响应到解析候选均未改变。例如 `wrong-r01` 中 q1/r1 返回 wrong，记录的整题判定为 incorrect。六份原始响应均明确返回 `external_help: null`，而解析候选还补了其他默认字段。[反例 B](#review-output)表明，若仅保留补值后的候选，就无法区分该字段原来是漏填还是显式为空。这组记录只能证明重建样本的路径，不能还原历史线上错因。

### 8.2 需要收紧的边界

| 发现 | 建议与交接 |
|---|---|
| 同一用途可能有多种职责。普通对话与作答反馈都能走 `student_conversation / reply`，同一题目生成用途也有四种角色 | 阶段 2 按实际有差异的分支审视。直接使用已有 mode、role 和版本选规则。必须区分却缺值时拒绝猜测。单一用途沿用默认行为，不强制新增分支或四个空函数 |
| 调用校验和业务采用容易重复。模型返回时有效的结果，写入时可能已过期 | 只依赖本次输入与候选的检查由正式系统和 Lab 共享。依赖最新授权、活动、批次的检查留给执行及写入方。通用格式校验复用底座，避免在 Purpose 再写一套 |
| 只对比文本可能漏掉实际图片。作答图片经[单独的消息参数](../../../../src/m1/server/src/deermind/bootstrap/student_operation.py#L504)传入，正式执行[要求工作流环境](../../../../src/m1/server/src/deermind/infrastructure/ai/execution.py#L88) | 阶段 3 共用组装与候选校验函数，不让 Lab 启动正式工作流。核对实际图片与作答项顺序、工具授权和有效参数。另用相同正文、不同图片作反例。仅组装或校验代码变化也要能追溯到实现修订及原绑定，无法还原时标明差异 |
| [底座格式修正](../../../../src/m1/server/src/deermind/infrastructure/ai/models.py#L154)与[业务编号纠正](../../../../src/m1/server/src/deermind/bootstrap/supply_operation.py#L164)分别触发。换调用键后存在对同一交付重复修正的风险 | 阶段 3 用「首次格式错，修正后编号错」验证同一逻辑调用不再追加修正。传输重试单独计数，仍受原总预算约束。有效返回空匹配、发现题目错误均不消耗修正机会 |

**阶段交接。** 阶段 2 沿用[47 个用途清单](M1_Prompt_Inventory.md#disposition)记录差异。教学复核的职责与取舍见[第一批建议](#student-priority)。

<a id="stage2-student"></a>
## 9. 阶段 2 第一批 · 学生交互与教学反馈（三项优先议题已确认）

**已确认取消教学规则复核调用和 LLM 对外部帮助的判断。评价问题纳入正常教师对话，按需查询结果。** 不增加意图分类调用。以下配置数量为实施前基线，取消两个步骤不减少登记用途数。

本批覆盖[学生交互](M1_Prompt_Inventory.md#student)两个用途的现有六个配置步骤。把 `reply` 按三种实际模型请求展开，共八条模型路径，另核对程序判题的跳过路径。同时检查[评价侧](M1_Prompt_Inventory.md#evaluation)一条现行和一条停用路径。合计 4/47 个用途已给建议，现行配置见[采用表](M1_Prompt_Inventory.md#adopted)。下文“现状”取自工作区，除明确标为已确认的决定外，其余为评审建议。

<a id="student-evidence"></a>
### 9.1 先看三组可重复的反例

| 反例与复现方法 | 观察结果 | 能够判定的范围 |
|---|---|---|
| 教学草稿写「取 1/2」。模拟一个要求 r1 的节点（默认配置无此规则），草稿少报 r1。构造一份补齐 r1、意图和定位不变、却改写成「取 1/3」的复核回复 | [复核入口](https://github.com/ivgotcrazy/deermind/blob/89b9b7e42fe400474397175d643657ed6816b62a/src/m1/server/src/deermind/bootstrap/student_operation.py#L529)接受缺号草稿。[合并处](https://github.com/ivgotcrazy/deermind/blob/89b9b7e42fe400474397175d643657ed6816b62a/src/m1/server/src/deermind/bootstrap/student_operation.py#L883)把 1/3 交给后续业务处理。对照组的 r1 齐全时，无论报告满足或违反都不触发补报 | 证明补报能改变讲解。下游仍有[教学决策](../../../../src/m1/server/src/deermind/spaces/interaction/teaching_flow.py#L58)，未证明学生收到错解，也不能据此归因 D02 |
| 取 [D03 留存实验](M1_Teaching_Feedback_Quality.md#d03-lab)的 Flash 正误样本各三份。逐份保留原始响应，再只删除 `external_help` | 原件均显式填 null。六对在初次解析时都可区分，在补默认值导出后全部相同。以原样本重算，三份判对、三份判错，讲评均取相应项的 reason。每份再分别漏掉或重复判题项，程序都拒绝 | [原始字段](#review-output)有确定的检查缺口。六份真实响应没有漏填，也没有复现 D03。null 表示无受助声明，不能证明学生确实独立作答 |
| 学生仅问「这次检测改变了我的掌握情况吗」。模拟轮次、采用版本和评价快照匹配，在固定题中分别放答案、判据、解法、配图四个标记 | [跟进逻辑](../../../../src/m1/server/src/deermind/spaces/interaction/mastery_wait.py#L129)调用[通用组装](../../../../src/m1/server/src/deermind/spaces/interaction/student_context.py#L388)，模式为 `post_detection_help`，四个标记均出现在正文。[指令](../../../../src/m1/server/src/deermind/spaces/interaction/prompts/student_conversation/v43/after_evaluation.md)仅要求解释评价 | 证明组装带入无关题卡内容。用的是模拟存储和图片标记，未证明实际图片作为视觉附件发送或答案展示给学生 |

**验证边界**　本轮只读加载正式程序，在内存替代数据库与写入端，复用本地 `d03-v43/flash` 的 right、wrong 各三份历史实验响应。另运行 11 个相关测试模块共 52 项，均通过。未调用在线模型、未写业务数据、未跑 K3s。这些结果用来确定改造目标，不能替代候选版本对照。

<a id="student-priority"></a>
### 9.2 优先处理三处边界

<a id="retire-teaching-check"></a>
**① 取消当前教学规则复核调用 `verify_teaching`（已在 4.1 实施）。**

- **现状。** 仅讲解候选有匹配的教学上下文且规则编号缺失、多出或重复时触发。输入有选中的规则、活动指引、剔除规则及转移条件的草稿和本轮输入。没有独立原题、完整对话和读图工具。[现行指令](../../../../src/m1/server/src/deermind/spaces/interaction/prompts/student_conversation/v43/check_teaching.md)却要求必要时重写、纠正数值和检查讲解详略。编号齐全的错误讲解根本不会走这里。
- **决定依据。** [学习目标](../../../../src/m1/server/src/deermind/product/learning/readiness.py#L46)采用内置活动指引。[运行时](../../../../src/m1/server/src/deermind/bootstrap/courses.py#L126)按采用快照解析，[生成的配置](../../../../src/m1/server/src/deermind/spaces/interaction/guide_flow.py#L80)中 `rule_ids` 与 `rules` 均为空。自然语言指引没有逐条编号。正常空列表无需复核，模型凭空多报编号反而会触发复核。第 9.1 节的 r1 用于验证程序边界，不能当作默认教学中漏报了真实规则的证据。撤回原先保留一次补报的建议。
- **实施边界。** 新请求取消该步骤和 `check_teaching` 选片，移除逐条报规则编号的指令。同步处理[模型配置目录](../../../../src/m1/server/src/deermind/bootstrap/model_catalog.py#L67)及调用绑定，不让管理端继续配置已取消的步骤。原契约若保留 `teaching.rules`，按空列表传递。异常编号由程序拦截，不追加模型改写。保留内置教学指引与[活动状态、允许动作和转移校验](../../../../src/m1/server/src/deermind/spaces/interaction/teaching_flow.py#L58)。不影响教学证据判读、判题、题目审核及已有版本的追溯和在途恢复。讲解准确性和原答绑定仍归 D02、D04。

<a id="grading-help"></a>
**② 作答反馈 `reply / answer_feedback`，取消 LLM 对外部帮助的判断（已在 4.1 实施）。**

- **决定。** M1 只记录系统能确认的帮助行为。区分学生提出求助与系统实际提供实质帮助，按[提交时固定的帮助记录](../../../../src/m1/server/src/deermind/spaces/interaction/help_facts.py#L192)和原有资格规则处理。学生原话仍保留在原答中，不从文字或照片提取外援声明，不据此推断独立或受助。没有系统记录也不能证明学生在系统外未获帮助。
- **实施边界。** 新判题不要求、不校验、不消费模型的 `external_help` 及其派生受助结论，不为漏报追加调用。程序判题和模型判题采用相同事实来源。系统帮助记录确有缺失时保留现行资格保护。原有判题、评价和掌握历史不追溯改写。以下旧例说明决定背景，组装调整见[工程设计](../engineering/implementation/Prompt_Architecture_Implementation.md#implementation)。

- **现状。** [提交分流](../../../../src/m1/server/src/deermind/spaces/interaction/student_context.py#L124)先看待判项。纯程序可判的提交走 `program_feedback`，跳过本次模型。其余请求带整份主指令。六份留存输入头尾均重复 `review_targets` 和 `review_keys`。[程序](../../../../src/m1/server/src/deermind/spaces/interaction/answer_feedback.py#L156)重新核对客观初判，再按逐项结果生成结论与反馈。
- **信息丢在哪里。** 留存的 `right-r01` 将「9/20 > 3/10，因为 3/10 = 6/20」判对，并明确返回 `external_help: null`。只删除这个字段再回放，首次解析仍能区分漏填和显式空值，[导出保存](../../../../src/m1/server/src/deermind/infrastructure/ai/execution.py#L115)后两者相同。[回读](https://github.com/ivgotcrazy/deermind/blob/89b9b7e42fe400474397175d643657ed6816b62a/src/m1/server/src/deermind/bootstrap/student_operation.py#L874)时两者都显示已填，均可能按无受助声明处理。原答和对错仍在。若用于正式检测，[评价程序](../../../../src/m1/server/src/deermind/spaces/evaluation/interpretation.py#L772)还会检查其他独立作答条件。不能由此断言历史评价有误。
- **建议输入。** 仅组装输入边界、[逐项判题](../../../../src/m1/server/src/deermind/spaces/interaction/prompts/student_conversation/v43/instructions.md#L9)和必要输出规则。程序从同一作答快照提供题卡、同问判据、答案、原始作答和唯一一份待判清单。保留题干、同问各项的必要关联和[图片顺序](../../../../src/m1/server/src/deermind/bootstrap/question_images.py#L50)。正式检测只带对应指引。去掉开活动、出题、教学计划和记忆写入指令，无工具。已交图片丢失先恢复材料，图在但辨认不清才允许报 unclear。
- **建议输出。** `intent=feedback`，每对 `unit_key + response_key` 恰好一条 result 和有依据的 reason。例「判断并解释」只分配 why 时，不得改判判断项。保留正确、错误、漏项、明确不会和不可辨的区分。最终讲评取[逐项归并](../../../../src/m1/server/src/deermind/spaces/interaction/grading.py#L157)，不采纳模型自拟总判或第二段相反的结论。随堂练习不入能力评价，正式检测不追加二次判读。

<a id="mastery-input"></a>
**③ 取消独立评价跟进调用，纳入正常教师对话（已在 4.1 实施）。**

- **现状。** [跟进步骤](../../../../src/m1/server/src/deermind/bootstrap/student_operation.py#L303)已单独选片、无工具，输入仍走检测后讲解。题目答案不能说明掌握度升降。 [等待程序](../../../../src/m1/server/src/deermind/spaces/interaction/mastery_wait.py#L129)固定本次提交对应的快照，却以 `post_close=True` 复用讲题上下文。[调用方](../../../../src/m1/server/src/deermind/bootstrap/courses.py#L139)传入学习目标的全部能力引用，[读取器](../../../../src/m1/server/src/deermind/spaces/evaluation/publication.py#L80)返回快照中匹配的各项。单份[当前状态](../../../../src/m1/server/src/deermind/spaces/evaluation/mastery_facts.py#L86)没有前后对比值。
- **决定。** 学生问评价时，由 AI 教师在正常对话中按需调用授权的只读工具。程序负责定位、核对和返回评价事实，教师负责解释。新请求不再单独执行 `answer_mastery`，不选 `after_evaluation`，不靠 `use_latest_evaluation` 触发等待或另发一条跟进消息。同步移除新配置中的独立步骤，保留评价计算、结果发布、历史追溯和在途恢复。工具返回后模型仍可能继续生成回复，验收分别统计业务调用、工具回合与实际模型请求。
- **查询边界。** 「我现在掌握了吗」查所问能力及方面的已发布状态。「刚才这次检测怎么样」按[检测活动](#detection-reference)确定整场范围，再核对本空间、采用版本及场内各次提交，沿用[提交与发布结果的关联](../../../../src/m1/server/src/deermind/spaces/evaluation/publication.py#L53)，不能用上一份已发布结果替代。「比之前进步了吗」只采用同一对象可核实的前后变化，单份状态不能证明升降。仅返回所需评价事实，不顺带传原题、答案、解法、图片或全部能力。解释单题对错沿用原判题和讲评路径。
- **异常与权限。** 本次仍在处理就如实说明，未评价、缺比较依据或查询失败分别说明，指代不清时先澄清。检测作答期间不开放讲题或评价查询。整次检测结束后即使仍停留在检测页，也要能在原对话中查本次评价，无需重新提问或另开教学活动。不得借此扩大材料权限、更新掌握状态或重新发题。
- **工程核对。** 优先复用 `read_published_state`。当前[目录](../../../../src/m1/server/src/deermind/bootstrap/student_materials.py#L185)按顺序提供最多 8 个状态引用，[读取](../../../../src/m1/server/src/deermind/bootstrap/student_materials.py#L341)按获准引用返回掌握快照或目标判断。现有能力不足以保证查到刚结束的检测、目录外的目标能力和[前后变化](../../../../src/m1/server/src/deermind/spaces/evaluation/mastery_facts.py#L66)。阶段 3 核对按问题定位、授权、结果状态及变化依据，同时调整[检测消息分流](../../../../src/m1/server/src/deermind/spaces/interaction/student_context.py#L137)与[主指令限制](../../../../src/m1/server/src/deermind/spaces/interaction/prompts/student_conversation/v43/instructions.md#L110)。不默认放开整个目录。

<a id="student-branches"></a>
### 9.3 其余五条学生路径和两个评价用途

[主指令](../../../../src/m1/server/src/deermind/spaces/interaction/prompts/student_conversation/v43/instructions.md)含 18 个小节。现状普通消息、作答反馈和检测消息均载入 8,583 个字符，求助后讲解载入 8,724 个字符。这个差异只能说明选片情况。不能用长度推断模型一定受干扰或已经节省费用。

| 分支 | 现状和具体问题 | 最小建议与验证收益 |
|---|---|---|
| ④ 普通交互 `reply / conversation` | 「我想试一试」可能承接上一轮讲解。程序知道当前活动、输入和引用对象，尚不知学生到底是在请求练习、正式检测还是追问。过早删掉用题与范围规则会误路由 | 保留请求识别、教学计划和转移、课程范围、用题及输出约束。移除仅用于提交判题、检测中发言和关轮后辅导的三个段落。保留自然语言提及错题的处理。程序已知点选了错题时才加入该对象的操作细则。验证同一句话带前文和不带前文时均不擅自启动正式检测 |
| ⑤ 检测消息 `reply / detection_message` | [输入](../../../../src/m1/server/src/deermind/spaces/interaction/student_context.py#L137)有轮次状态、活动控制、检测指引和本轮话语，开放且允许时附题面。指令要求重述题面，但[开放轮最终回复](../../../../src/m1/server/src/deermind/spaces/interaction/student_turns.py#L290)指向上方题卡 | 保留控制、重看、实质求助、评价追问和已关轮问候的区分。重看只指向题卡，不生成解法。作答期间不开放答案、判据、教学计划或查询工具。求助需 `detection_help` 及可核对的 `help_quote`，整次检测结束后的评价追问按[正常教师对话](#mastery-input)处理，不触发求助关轮。未获[原话和轮次确认](../../../../src/m1/server/src/deermind/spaces/interaction/detection_help.py#L20)不能关轮讲解 |
| ⑥ 求助后的讲解 `post_detection_help` | [主指令与 after_round 同发](../../../../src/m1/server/src/deermind/bootstrap/student_operation.py#L269)。两处规定讲解位置，主指令还让模型重新选意图。[兼容处理](../../../../src/m1/server/src/deermind/bootstrap/student_operation.py#L514)能把带教学内容的 detection_help 转成 explanation，单看最终回复会漏掉原始偏差 | 已关轮才选[辅导片段](../../../../src/m1/server/src/deermind/spaces/interaction/prompts/student_conversation/v43/after_round.md)和必要讲解、排版、规则。传固定原题、必要图、当前求助和目标入口规则，只读获准材料。返回 explanation、child、原话定位、教学内容，question 留空。不重复分类、关闭或发题。缺原题不猜题，缺原答不诊断。原始与归并后意图分别核验 |
| ⑦ [活动摘要](../../../../src/m1/server/src/deermind/spaces/interaction/prompts/student_conversation/v43/summary.md) | 已独立选片。[历史足一窗](../../../../src/m1/server/src/deermind/spaces/interaction/memory_steps.py#L29)才取同一讲解或已有答疑活动较早六条和旧摘要，排除本轮。短指令未提共用契约要求的 topic | 维持独立，无工具。明确 memory_summary、短主题、正文 1–768 字，不写掌握结论或其他动作。窗口不足、超出现有限制则跳过。保存前核对活动和前摘要版本。失败保留原消息，不阻塞主回复。只补输出说明，无需再拆片 |
| ⑧ [成长寄语](../../../../src/m1/server/src/deermind/spaces/interaction/prompts/growth_greeting/v1/instructions.md) | 已按批次提供确认事实和允许表达，只消费 wording。无本批材料时跳过 | 保留 v1 单片、无工具、零模型修正。核对过期批次和[允许表达](../../../../src/m1/server/src/deermind/spaces/interaction/greetings.py#L138)。现有连续去尾标点会放过「这次你把错题做对了。！」，后续可用允许句加空、一个句号或一个叹号精确匹配。仅属程序检查，不为此改 Prompt |
| [教学证据判读 v5](../../../../src/m1/server/src/deermind/spaces/evaluation/prompts/interpret_teaching/v5/instructions.md) | 独立评价作业。已有检查点、正式轮次直接结算或无可判候选时不新增判读。它判断教师是否提供教学机会，不能用来给学生判对错 | 保留单片，按[原候选和材料编号](../../../../src/m1/server/src/deermind/spaces/evaluation/interpretation.py#L186)给定义、相关历史、教学原文及所需图片，无自由检索。逐字核对教学引文，只有反馈或题面不能算已教。无依据允许 unknown 或 unattributed。保留 execution_checks、covered_scopes 为空及 declared_external_help 为 null 的约束。[教学引文修正](../../../../src/m1/server/src/deermind/bootstrap/evaluation_operation.py#L210)保留材料原号，与底座共用限额。候选范围越界不套用旧作答纠正规则，不追加判题 |
| [作答证据旧判读 v9](../../../../src/m1/server/src/deermind/spaces/evaluation/prompts/interpret_submission/v9/instructions.md) | [正式检测已有直接结算分支](../../../../src/m1/server/src/deermind/bootstrap/evaluation_operation.py#L315)，无该用途的现行配置步骤 | 仅保留来源、旧版指令和契约供追溯。正式检测回归检查调用次数为零，不重新启用，不按现行反馈改写旧版 |

**普通交互的三条材料规则。** [本轮明确引用](../../../../src/m1/server/src/deermind/spaces/interaction/student_context.py#L162)优先按已选对象和版本提供，点错题讲解不能据此假定学生当时怎么答。学生只说「刚才为什么错」而无法定位原答时，询问具体一步或仅讲题面。教材范围太大时保留目录及缺失说明，按[已有读取授权](../../../../src/m1/server/src/deermind/spaces/interaction/learning_materials.py#L78)补取所需内容。回答依赖的图不可用时说明限制。图片本身可读、仅讲解图示无法表达时，改用等式或文字。例如 [D02](M1_Teaching_Feedback_Quality.md#d02-lab) 的 15/32 超出分数图分母上限 24，不能为画图变更数学结果。

<a id="student-adoption"></a>
### 9.4 如何组装，如何证明有改进

1. **先按实际步骤，再看已有模式。** 专项步骤直接取自己的指令。只有 `reply` 需要继续分流。程序判题提前返回，其余三种模式各取对应片段。未知模式不能默认进入普通聊天。普通交互和结束检测后的讲解可共用讲解排版、教学约束。只在面向学生且约束相同的分支复用输入安全与表达规则。保留受理时的活动指引版本，不把当前默认指引补到历史请求中。
2. **先复用 [ReplyCandidate v23](../../../../src/m1/server/src/deermind/spaces/interaction/reply_candidate.py#L50)。** 各路径都写清 intent、wording 和 1–48 字 topic 的用途。判题、摘要等只接收其职责内的有效字段。无关字段按契约留空或保持默认，不得执行附带动作。仅对需要区分漏报和显式空值的字段在补值前检查。保留单独的 Greeting 和 Interpretation。无需新增后台选项或八套契约。
3. **把改动分开验证。** 先用原始响应验证程序拦截及采用边界，再固定材料比较选片，最后改变重复或无关材料。保证能区分换了指令、换了输入和程序改变采用方式的影响。判题、检测作答期间、摘要和寄语不开放评价工具。正常教师对话仅按本轮授权查询，区分当前状态和本次检测结果。

| 后续对照对象 | Lab 或离线正反例与通过条件 | 现有 K3s 补验 |
|---|---|---|
| 普通交流与取材 | 「只解释这一步」与「详细演示」、练习与指定章节正式检测、点选错题与找不到原答、D02 连续与并列关系。核对片段、权限、指代和图示上限，不能把 64 人与 40 人混用 | 实际教材框选、能力与错题引用，读图与无权限，活动切换、发题及晚到回复 |
| 判题与讲评 | 现有六份原始响应，另加混合题、整问漏答、问内漏项、跨项照片、同文换图。逐项比键、结果、理由和最终反馈。只改变外援自述时不改变资格。只求助与系统已提供实质帮助分开验。新判题没有外援字段也不重试。纯程序判题零调用 | 图片到达顺序和绑定、失败恢复、晚到提交、正式检测只结算一次、练习不改掌握状态 |
| 取消教学规则复核 | 正常空规则、虚构编号、当前节点禁止的动作。新请求均不调用 verify_teaching，不发生二次改写，非法动作仍被拦截 | 普通讲解、关轮后辅导均查调用记录及活动转移、供题和记忆。检查后台无新配置入口，历史可读、在途可恢复 |
| 检测分流与辅导 | 「再看题面」「给个提示」「这道题对吗」。无效引文不关轮，辅导原始回复不再申请求助 | 检测中不泄题、不开放评价查询，关轮后讲解不重复关轮 |
| 对话查询评价 | 普通问候不查。当前掌握、本次检测和前后变化分别取证，工具结果不含无关题卡。上一份已发布而本次未完成时只提示处理中。缺比较依据不报升降 | 在末轮关闭和回到普通对话后分别追问。测目录外能力、未评价、结果迟到或失败、切换轮次及采用版本。核实不串用旧结果、不重复回复、新请求独立跟进调用为零 |
| 摘要、寄语与教学判读 | 摘要窗口边界、过长和历史指令，寄语无事实及越界措辞，教学材料跳号、伪造引文和只有反馈的反例。原编号仍可核对，不虚构教学或学生表现 | 保存时更新摘要、寄语批次过期、评价检查点恢复和旧作答判读零调用 |

**采用和回退。** 按[三层检查](#trust)和[采用条件](#acceptance)记录实际请求、原始候选、业务采用、调用数、费用与耗时。固定模型、思考档及其余参数。仅能读指令的路径先补实验能力或转 K3s，不能签为已通过。将来修改任一 v43 片段时整体升 student_conversation 版本，关联分支均回归。未改契约不另升结构版。发生新增硬错误、没有可证实收益或预算用尽，停止该项切换，新请求恢复原实现与绑定，在途按原受理版本恢复，不覆盖历史结果。

**后续安排。** 本批三项优先议题已确认。其余分支的选片、契约、工具授权和回归样例交阶段 3 细化。基准题建设见[第二批](#stage2-anchors)。教学反馈专项仍暂停，本次未关闭 D02、D04，D03 沿原条件重开。

<a id="stage2-anchors"></a>
## 10. 阶段 2 第二批 · 基准题建设（两项优先议题已确认）

**建议保留五个用途，不新增模型调用。** 优先解决三件事。排除一种迁移要有能核对的依据。盲解发现题目无法作答时，要把真正的原因交给管理员。程序已经能确定的题目错误，要在继续调用模型前拦住。除已确认的迁移类型排除和盲解分流规则外，其余为设计建议。沿用[已确认的审核边界](M1_Assessment_Quality.md#transfer-review)，未修改正式指令、结构或运行逻辑。

**实际顺序。** [五个默认版本](../../../../src/m1/server/src/deermind/bootstrap/book_operation.py#L164)共用建题步骤，按[当前任务状态](../../../../src/m1/server/src/deermind/product/materials/anchors.py#L207)选用途，均无需查询工具。

1. 每个 Task 先生成独立题，盲解、复核后经管理员确认，才有迁移参照。
2. 初判一次处理当前任务的所有待判类型。仅初判排除的类型再合并做一次反向核查。初判或反查找到可行构造、仍不确定，都进入试做。两轮均排除才自动排除该类型。
3. 每个要尝试的类型各走一次生成、盲解、复核和人工确认。正常新建一项任务、每张题都走完且无重试时，模型调用为独立题 3 次、初判 1 次、有排除项时反查 1 次、每张迁移题 3 次。三个类型都可直接尝试时共 13 次。提前发现错误可少走后续步骤。

<a id="anchors-evidence"></a>
### 10.1 事实与反例

**第一单元历史记录。** [六处 A 类裁决](M1_Assessment_Quality.md#transfer-audit)初判均建议尝试，不能用它们证明两轮自动排除曾经误判。1A 盲解已经指出缺可操作的图，7A 盲解和复核都发现没有涂色。22A 把表中的「÷2」直接当成「2」代入，掩盖了题面歧义。29A 遮住图仍能用文字求解。这些记录适合检验不同环节，不能据此计算现版模型的错误率。现有[人工排除](../../../../src/m1/server/src/deermind/product/materials/anchor_jobs.py#L153)已经限制可用条款，并禁止以题卡缺陷 G6 排除类型。

**本次离线复现。** 用[现有测试数据](../../../../src/m1/server/tests/test_anchors.py#L44)构造模型回执，调用正式函数，未请求模型、未发布数据。以下证明程序接受什么，不代表模型实际出错频率。

| 输入或操作 | 当前可复现的结果 | 影响 |
|---|---|---|
| 独立题已确认。A、B、C 初判全选排除，理由均为「这次题目漏画了图」。反查也全选排除，写「还没想好」 | 两轮业务输入相同，反查没有看到前轮理由。[结果处理](../../../../src/m1/server/src/deermind/product/materials/anchors.py#L408)将三类排除，[发布检查](../../../../src/m1/server/src/deermind/product/materials/anchor_release.py#L42)返回该任务迁移关闭 | 反查隔离有效，但自动排除只检查编号、决定和非空文字，缺少与人工排除一致的依据检查 |
| A 尝试、B 排除、C 不确定。反查 B 仍不确定 | 步骤的 role 是 A，实际请求 roles 只有 B。B、C 生成时收到的 change 分别是「没想好」「还不知道」 | 按单个 role 选反查规则或归属失败会指错对象。不确定的说明也被放进构造建议 |
| 判断题「请观察下图。图中涂色部分占 3/8，对吗？」无图。盲解报告缺图 | 不填布尔值时主因显示「作答项不完整或与客观答案不一致」，原 issue 仍在盲解记录里。填入与答案键相同的 true，保留同一句缺图报告，却能继续走复核 | 是否猜中会改变流程，下一步复核不等于通过 |
| 故事书 24 本，占总数 3/8。把参考解法改成 24÷3/8=65，盲解答 64，模拟复核给全通过 | [现有算式检查](../../../../src/m1/server/src/deermind/product/materials/anchors.py#L333)可以直接判错，流程仍先调度盲解、复核，最终才拦截 | 若生成后立即采用同一检查，这个用例可省两次调用 |
| 对 A 类只把 24 本改成 27 本，变化证据填「27本」，试验和结果分别填「甲」「乙」 | [变化证据检查](../../../../src/m1/server/src/deermind/product/materials/anchors.py#L377)单独返回无格式错误 | 能核对引用出处，无法证明表征变化成立。仍须复核与人工确认 |

<a id="anchors-types"></a>
### 10.2 初判和反查（排除规则已在 4.2 实施）

**① 适用性初判 · anchor_types v3。** [初判指令](../../../../src/m1/server/src/deermind/product/materials/prompts/anchor_types/v3/instructions.md)已经区分能构造、无法构造和暂时没有思路。主要缺口在[返回结构](../../../../src/m1/server/src/deermind/product/public/anchors.py#L69)。每类一条 choice。尝试时给一个可检验的构造，不确定时写尚缺哪项依据。**只有能说明保留 Task 要求就必然与迁移规则冲突，才允许排除。** 一次构造失败、题卡缺图、暂时想不到都不足以排除。

仅在选择排除时提供以下三项依据。初判与反查使用同一标准。

| 模型提供 | 程序校验 |
|---|---|
| Task 约束 | 引用能在本次输入的任务目标、能力要求或迁移补充约束中定位。不能把某张题的写法当作任务限制 |
| 冲突规则 | 编号属于 G1–G5 或当前类型的有效条款。拒绝 G6、其他类型和不存在的编号 |
| 冲突原因 | 有完整的冲突说明，指出保留哪项要求就无法满足哪条规则。程序检查必填内容，逻辑是否成立由两轮模型独立判断 |

**例。** 如果 Task 明确限定必须给出完整算式、学生只需直接计算，则可引用类型 B4。学生完全可以忽略干扰条件，要求自行筛选算式所需的数据又改变了任务。若仅独立题给出了算式，Task 允许学生从情境中列式，就不能据这张题排除 B。

**② 反向核查 · anchor_counter v2。** [反查指令](../../../../src/m1/server/src/deermind/product/materials/prompts/anchor_counter/v2/instructions.md)保留独立入口。只给待查类型、相同的任务依据、独立题可见内容和迁移限制，继续隐藏初判理由。先尝试举出一个符合约束的反例。程序按类型分别裁决，不加第三轮。

| 初判 | 独立反查 | 处理 |
|---|---|---|
| 尝试或不确定 | 跳过 | 进入试做 |
| 排除 | 尝试或不确定 | 进入试做，保留反例或疑点 |
| 排除 | 排除 | 两轮依据各自通过程序校验才自动排除，无需引用同一条款 |

任一轮依据校验失败，按已有格式纠正规则处理，仍失败不得计为排除。三类均有有效排除结论才关闭该任务的迁移评价。程序无法仅凭编号保证理由正确，须保留两轮原始依据供追溯。

**组装建议（阶段 2 记录）。** 两者继续按任务批量处理。初判一般需要 A、B、C，反查可能只需要其中一类。现版二者都加载三类规则。若按需选片，以请求 roles 为准，稳定排序并保留共同边界。优先修正[格式纠正耗尽后的归属](../../../../src/m1/server/src/deermind/product/materials/anchor_jobs.py#L542)，仅标记实际待判集合，不能误伤其他角色。选片收益小就保留全量短片段，不为此拆成三次调用。

<a id="anchors-card"></a>
### 10.3 生成、盲解与复核

**③ 基准题生成 · anchor_generate v6。** 保留一份通用指令加一份角色片段，输出 Card。输入只取任务目标、必备成果、知识范围、必要教材片段、角色及已有修订意见。迁移另带独立题公开内容、补充约束，只有 try 传可行构造建议，不传前轮私有解答、判据和未经证实的结论。将[业务输入](../../../../src/m1/server/src/deermind/product/materials/anchors.py#L257)里的固定 instruction 移回角色片段，避免同一类型维护两份指令。

| 分支 | 建议与验证例 |
|---|---|
| [独立](../../../../src/m1/server/src/deermind/product/materials/prompts/anchor_generate/v6/independent.md) | 沿用最少必要小问。将「不强制另写关系式、答语」限定为任务未明确要求时的默认做法。若只要求列式计算，算式可体现关系。若明确要求写出等量关系，不能用正确商代替 |
| [A 表征](../../../../src/m1/server/src/deermind/product/materials/prompts/anchor_generate/v6/A.md) | 保留短表格、等分条和图例约束。交付前遮住图表，若选项或文字仍给全了关系，变化不成立。要求在原图上操作时，必须有实际可用的底图。允许自绘且符合任务时，明确自绘并给够条件 |
| [B 干扰](../../../../src/m1/server/src/deermind/product/materials/prompts/anchor_generate/v6/B.md) | 现版把「同一部分量与两个不同整体」写成必选，范围窄于[类型 B 规则](../../../../src/m1/server/src/deermind/product/materials/prompts/_shared/anchor_noise/v1/instructions.md)。降为示例。通用要求是两个同类条件竞争同一位置，误选会得到合理但不同的结果。直接给出完整算式的题，即便加了干扰数字也不合格 |
| [C 输入类别](../../../../src/m1/server/src/deermind/product/materials/prompts/anchor_generate/v6/C.md) | 保留原简化法首次失效和换回恢复检验。统一 G4 与类型 C 的表述。若任务要求按分数单位个数平均分，允许两种输入且原卡未涉及细分，4/5÷2 换成 4/5÷3 需要检查能否直接平分原单位个数。换成 4/5÷4 仍能直接平分。前者还须通过其余条件，不能只看数字变没变 |

**程序先处理已知错误。** 生成后及人工修订后复用确定性检查。参考算式明确不成立、明确引用不存在的附件，保留题卡和原因转人工。实测公共题干重复完整设问会抛 ValueError，现有[统一纠正路径](../../../../src/m1/server/src/deermind/product/materials/anchor_jobs.py#L539)给原请求追加错误提示，未附原卡，可能重新命题。建议这类已取得题卡的内容错误也保留原卡，不能借格式修正重出题。仅结构缺失、编号错误等可定位的格式问题沿用限次纠正。

<a id="anchors-solve"></a>
**④ 独立解题 · anchor_solve v3（分流规则已在 4.2 实施）。** [盲解指令](../../../../src/m1/server/src/deermind/product/materials/prompts/anchor_solve/v3/instructions.md)同时要求每项必答、判断项只能给布尔值和无法确定时不猜。盲解仍只接收学生可见题面和题数，不传任务、角色、答案、复核意见或工具。能答时原样交齐 answers 和按键 responses。确实无法作答时，在对应问保留能确定的部分，用 issue 指出问、项和缺失条件，允许省略受阻的值。

| 盲解结果 | 后续处理 |
|---|---|
| 能完整作答，无疑点 | 按原流程复核 |
| 能完整作答，有疑点 | 带上疑点继续复核。不能仅因 issue 非空就转人工 |
| 缺图、条件不足或矛盾等导致任一必答项无法完成 | 整张题跳过当次模型复核，保留原卡、可完成的作答和具体受阻原因，直接转人工。即使碰巧填对也不能消除报告 |

**人工处理。** 确有问题时，管理员修订题卡后重新盲解。确认误报时，管理员保留原题，主动发起重新盲解。两条路径都要在能够完整作答后再复核、逐卡确认。仍无法作答就留待人工处理，不自动循环、不重出题、不据此排除迁移类型，也不增加专门判断误报的模型调用。

**工程设计注意。** [当前编辑逻辑](../../../../src/m1/server/src/deermind/product/materials/anchor_jobs.py#L187)会在学生可见题面相同时复用盲解。上述两条恢复路径须重新执行盲解，不得将上次受阻回执当作新结果。建议通过受阻作答项的键区分无法作答与普通疑点，保留原始记录供核对。

**其他异常。** 无报告却漏键按格式处理。完整作答与客观答案不符交人工核对，不将答案键发回盲解要求改对。用「缺底图须涂色」「已给足条件请自行画图」「图例记号冲突」三例分别验证，防止把自绘误判成缺图。

**⑤ 基准题复核 · anchor_review v7。** [复核](../../../../src/m1/server/src/deermind/product/materials/prompts/anchor_review/v7/instructions.md)能同时看到答案、解法、判据和盲解，适合核对差异、尝试绕过必备判断。真正隔离答案的独立解题由上一步完成。保留完整任务依据、角色、卡、盲解和程序生成的 codes，迁移再给公开参照与约束。不给初判理由和命题思路。保留 findings、issue 和迁移变化证据 change，不另设一次复核。

- **统一学生可见内容。** [共享 Q2](../../../../src/m1/server/src/deermind/product/materials/prompts/_shared/anchor_quality/v1/instructions.md)只提题干和设问，复核正文还看选项与空位。生成、盲解和复核都按同一公开题面核对，包括作答项标签、选项、图例和作图要求。私有解法不能替学生补条件。沿用要求编号和真实小问序号，不按设问里的文字序号删问。
- **统一判据，分开操作。** [通用迁移条件](../../../../src/m1/server/src/deermind/product/materials/prompts/_shared/anchor_transfer/v1/instructions.md)与[复核顺序](../../../../src/m1/server/src/deermind/product/materials/prompts/_shared/anchor_proof/v1/instructions.md)对 G1–G6 共用一份定义。复核片段只补如何试验和交证据。[B 类复核](../../../../src/m1/server/src/deermind/product/materials/prompts/anchor_review/v7/B.md)的打乱顺序明确写「类型B4」，避免与通用 B4「不得代做」混用。程序提供所需类型和返回结构，固定试验说明退出动态输入。
- **证据必须能重做。** A 遮住图表，B 分别替换干扰和有效条件，C 做同类、跨类、换回对照。要求写出具体答案或缺失的必要信息。程序核对编号、原文引用和必填项，语义争议由管理员裁决。若已明确发现无有效变化，保留具体失败证据，不能仅提示补 change。硬错误阻止确认，其余争议沿用人工核实与说明，模型全通过仍须逐卡确认。

<a id="anchors-adoption"></a>
### 10.4 实施边界与验证

1. **现有检查。** 已离线读取五个默认用途的 11 种指令组合，未见未展开的共享标记。正式基准题测试模块 19 项通过。单要求、单小问时独立、A、B、C 分别生成 17、22、23、24 个检查编号。测试通过只证明现有行为，未验证建议版效果。
2. **先验证程序。** 重放 10.1 的构造回执并加对照。两轮依据充分但条款不同仍可排除。引用不存在的约束、跨类型条款、G6、缺少原因或漏报均不能排除。反查有反例或不确定进入试做。仅 B 反查失败不能改动 A、C。硬错误后续盲解和复核均为零。缺图时不猜答，当次复核调用为零。自绘条件充分时正常推进，可答但有疑点时复核应收到疑点。分别验证修订后重跑和误报原题重跑，均须产生新盲解记录，成功后补齐复核，持续受阻不得自动循环。人工退题不改类型，修订后按原范围重新核验。以状态、原因、调用数和审核凭据为准。
3. **再验证模型。** [当前专用 Lab 入口](../../../../src/m1/quality/prompt_lab/anchors.py#L83)按独立题核验，不能据此宣称覆盖迁移。先核对正式选片、输入、输出结构与纠正路径。已对齐的分支用相同模型、推理设置、事实和固定上游回执逐步对照，保留第一单元六例及可答、自绘、有效迁移等正例。未对齐的分支在现有 K3s 验证，覆盖反查子集、修订、发布与替换。新增误排、漏拦、正确题误退或泄露答案均逐例查明，不能用总通过率抵消。
4. **保持已有记录有效。** [任务上下文](../../../../src/m1/server/src/deermind/product/materials/anchors.py#L72)每个教材节点截取前 600 字，且参与复用签名。只在模型输入中标明截断，不能据片段缺文判定任务禁止。选片或措辞调整不改业务签名。若变更排除依据或盲解结构，联动新版本、历史读取、发布检查及人工审核展示。旧记录沿原版本回读，不补造依据。已发布任务换题仍[保持迁移类型集合](../../../../src/m1/server/src/deermind/product/materials/anchor_release.py#L78)。回退时按原版本成套恢复指令、组装和读取规则，不混用新旧回执。

**本批交接。** 两项优先议题均已确认。确定性错误前移、共用判据、按角色选片、受阻项表示与重跑入口交阶段 3 工程设计核对。[第三批](#stage2-supply)核对正式检测和随堂练习的供题条件与失败处理。

<a id="stage2-supply"></a>
## 11. 阶段 2 第三批 · 选题与补题（两项优先议题已确认）

**建议保留三个用途和四个调用位置，不增加模型调用。** 优先处理正式检测的证据错配、错题只练一步被误拦、空候选或盲解失败仍继续调用。除已确认的[整题逐项复核](#supply-whole)和[临时题失败处理](#supply-failure)外，其余为评审建议，未修改正式代码、Prompt、配置或题库。

### 11.1 先分清哪些题需要调用模型

[正式检测](M1_Assessment_Quality.md#formal-sources)和[练习](../design/interaction/Mistake_Notebook.md#L140)沿用已确认的题源边界。[正式入口](../../../../src/m1/server/src/deermind/spaces/interaction/detection_plans.py#L474)按每次请求一道题，[教学入口](../../../../src/m1/server/src/deermind/spaces/interaction/teaching_questions.py#L224)不带评价方面。模型不负责决定学生是否参与评价。

| 场景 | 当前路径与应保留的限制 |
|---|---|
| 例题、随堂练习 | 按教学主题及指定动作选题。例题有示范，练习让学生作答。可只练一个步骤，不写能力评价证据。明确的练习题型是硬条件 |
| 指定原题 | [重做](../../../../src/m1/server/src/deermind/spaces/domain/supply.py#L419)先核实原题资格，能直接重做就沿用原题。另练新题才走查库和补题，默认同构，允许学生明确改题型或只练其中一步。仍出一道完整新题 |
| 独立、迁移 | [已确认基准](../../../../src/m1/server/src/deermind/spaces/domain/runtime_anchors.py#L95)有效且未见时可直接使用，不经过这三个 Prompt。需要换题时只查[同任务、同方面、同基准链的合格检测生成题](../../../../src/m1/server/src/deermind/spaces/domain/bank_queries.py#L237)，缺额再按指定参照生成。缺少必要基准不能改用普通题。检测题型仅作偏好 |
| 理解、保持 | 理解直接围绕理解目标及全部理解要求命题，跳过普通题库和基准。保持复测沿用到期的原评价方面，不单设保持命题规则 |

[现行工作流](../../../../src/m1/server/src/deermind/bootstrap/supply_operation.py#L117)按窗口复核题库候选，够用即止。检索完整且允许生成时才补缺额。一次补题依次调用生成、盲解、生成题复核。题库复核可带图片，生成题不附额外图片。两个复核位置使用同一正文，但模型配置和材料不同。三个用途均无工具。

<a id="supply-evidence"></a>
### 11.2 哪些问题已经复现

[第一单元已有记录](Assessment_Quality_Progress.md#L73)中，「仿照智慧老人的方法说明 4÷2=4×1/2」再次检测时未取得合格新题，未降级使用普通题，也未产生评价。记录能证明当次缺题，无法锁定是哪一步淘汰了候选。下表另用本地构造数据直接调用正式校验函数，或用固定回执替代模型和外部活动运行工作流。未连数据库、未请求模型、未向学生发题。

| 反例与对照 | 实际观察 | 能得出的结论 |
|---|---|---|
| 只给「计算 18÷(3/4)」。练习只要求计算，检测要求画图和计算 | 模拟 pass 且无覆盖依据，练习收下 1 题，检测收下 0 题。把 R1 画图、R2 计算都指向同一计算行和同一问，检测采用函数收下 1 题。明确写出绕过画图的办法后收下 0 题 | 练习与检测已有分流。但可定位的行号不能证明语义覆盖。此例未要求画图，不能一概禁止同一行支持多项要求 |
| 「故事书 12 本，占总数的 3/4」。第 1 问列式，第 2 问计算。R1、R2 题面行分别固定为 L2、L3 | 对应判据按 1、2 返回，收下 1 题。仅交换为 2、1，仍收下 1 题。改成 2、3 则收下 0 题 | [覆盖校验](../../../../src/m1/server/src/deermind/spaces/domain/supply_generation.py#L226)能抓住不存在的小问编号，但仅检查所有判据合起来覆盖哪些小问，未逐项核对引用和判据归属 |
| 正式复核只交题号、通过、理由、覆盖行和判据键，省略 unrelated_required 和 bypass | [回执模型](../../../../src/m1/server/src/deermind/spaces/domain/generated_tasks.py#L176)补成空数组和 null，序列化再读后，两字段都显示已提供。上述纯计算反例显式填空也会被接受 | 漏报与错误判断是两个独立问题。强制交齐字段只解决漏报 |
| 原错题两问，先列式再计算。学生未指定题型。分别尝试一问完整新题 | 「只练计算」接受。「只做计算这一步」给同一道计算题却拒绝。「只练列式」给列式题也拒绝。默认同构拒绝缩成计算题，符合预期 | [格式检查](../../../../src/m1/server/src/deermind/spaces/domain/supply_generation.py#L282)只为特定计算措辞放宽原结构。即使复核通过也可能被拦截 |
| 固定生成回执为空数组，或只给一道缺图题且盲解明确返回 solvable=false | 两次都调度生成、盲解、复核后才进入模拟提交。缺图回执单独执行 accepts 得到 false。题库一窗满足需求的对照仅调度题库复核 | 可分别省下 2 次、1 次模型调用。缺图题已有最终拦截，不应据此声称学生收到了缺图题 |
| 混合批次第 1 题盲解失败、第 2 题成功 | 两题的盲解校验分别为假、真。[编号检查](../../../../src/m1/server/src/deermind/spaces/domain/generated_tasks.py#L222)只收到第 2 题通过时返回空集，补齐第 1 题失败后返回第 2 题 | 若提前过滤，程序必须保留原题号和淘汰记录。不能直接删题后沿用整批编号校验 |

<a id="supply-check"></a>
### 11.3 ① 候选复核 · check_supply v23

**按题源提供复核材料。** [当前指令](../../../../src/m1/server/src/deermind/spaces/domain/prompts/check_supply/v23/instructions.md#L1)开头只概括四个输出字段，正式检测的额外要求在末尾。题库路径没有盲解，正文却无条件要求逐题检查 independent.results。生成题路径又缺少题库入口已有的显式编号清单。建议保留同一用途，程序按来源和本次教学或检测目的选片。

| 分支 | 复核材料和操作 | 不应出现 |
|---|---|---|
| [题库候选](../../../../src/m1/server/src/deermind/bootstrap/supply_operation.py#L118) | 每窗沿用题号清单，按题号、问键和图号提供公开题卡及实图。先按公开内容试做，再按问核对答案、判据与解法。当前[题库读取](../../../../src/m1/server/src/deermind/spaces/domain/bank_queries.py#L288)有逐问判据，但请求合并为整段，解法还会把多种解法拼在一起。保留问键并按问分组，不能靠换行猜归属 | 不要求盲解回执。候选图不能当作原错题的配图，其他候选不能当作已见历史 |
| [生成题](../../../../src/m1/server/src/deermind/bootstrap/supply_operation.py#L333) | 带原题号和待核清单，给同一公开题卡、逐问私有答案与判据、同题盲解。逐项对照差异，复算有争议的步骤，允许等价解法 | 不再把公开题卡、含重复题面的完整生成对象、拼接题面同时交给模型。保留能定位到公开内容的行号，不把题名和私有答案当成覆盖依据 |

<a id="supply-whole"></a>
**正式检测按整题逐项复核（4.2 已实施）。** 对需要供题复核的候选，模型阅读完整学生题面、全部小问和各问实际判据。按本次评价方面的每条必备要求分别给出明确结论，允许一问承担多项要求，也允许多问共同完成一项要求。取消能力要求与小问的显式映射，后续不再要求输出或校验 rubric_keys。保留题卡内小问、作答项、参考答案和判据的原有归属，逐问判题、整题评价规则不变。

1. **完整覆盖。** 学生完成整题时，是否必须实际展示每项要求？不能用题名或参考解中的做法填补题面缺口。
2. **判据一致。** 对每项要求反问一次，学生能否没有做到这一项却满足整道题的全部判据？找到具体反例就拒绝。
3. **不额外要求。** 整题是否强制学生展示本次范围之外的其他能力？若因此可能出现目标能力全部达标却被判错，拒绝该题。

例如要求「画图、计算」，合为一问或分成两问均可。题面要求画图但判据只看结果，应拒绝。若另加必答的法则推导，也应拒绝。解法中可选的拓展说明不算额外要求。

**程序采用。** 逐题核对必备要求编号齐全、无重复、结论显式给出。仅全部满足、没有额外必答要求且通用质量核验通过时可选。保留可追溯的题面依据，引用行号只用于核实出处，不据此还原要求与小问的映射。漏字段或编号错走[既有纠正规则](#failure-handling)，不得用默认值补成通过。明确不合格或无法确认则不选。练习不要求整项能力覆盖。实施时同步核对[供题采用](../../../../src/m1/server/src/deermind/spaces/domain/supply_generation.py#L226)、证据快照和[评价采用端](../../../../src/m1/server/src/deermind/spaces/evaluation/inputs.py#L177)，保留题源、任务版本、方面和证据检查。11.2 的编号对调反例仅用于说明旧实现，新验收检查实际判据能否漏掉必备表现。

<a id="supply-generate"></a>
### 11.4 ② 临时题生成 · generate_supply v20

**只组装这一次要出的题。** [当前指令](../../../../src/m1/server/src/deermind/spaces/domain/prompts/generate_supply/v20/instructions.md)同时包含点名错题、常规教学、三种检测、非课程方法型请求和材料限制。[question_context](../../../../src/m1/server/src/deermind/spaces/domain/supply_generation.py#L116)已按评价方面裁剪部分 Task 字段，但普通练习仍带全部能力要求，另有内部引用、接触记录标识和执行标识。建议保留完整业务快照供程序查验，只把下列相关内容交给模型。生成和复核使用同一份本次要求。

| 分支 | 留给模型的关键材料与规则 |
|---|---|
| 例题、普通练习 | 主题、必要知识边界、指定动作、作答方式和缺额。明确只练一步时，保留理解该步所需的条件，其他能力要求不当作必交清单。没有 Task 时只按课程和本次明确主题出题。非课程方法型请求单独带允许方法 |
| 指定错题另练 | 带公开原题、必要图示说明及本次要求。默认同构、仅改题型、只练一步共用一份规则。只练一步还可以指定题型。无法从图示说明恢复必要关系时允许返回空候选，不猜图、不传原始作答 |
| 独立 | 任务目标、全部能力要求、当前判据、独立基准和已见题。保持参照的小问数、必答产出及能力边界，保留合理的不同解法 |
| 迁移 | 在独立所需事实基础上带已选的一个迁移参照和补充约束。[角色已经由程序确定](../../../../src/m1/server/src/deermind/spaces/domain/runtime_anchors.py#L97)。[生成](../../../../src/m1/server/src/deermind/spaces/domain/prompts/generate_supply/v20/instructions.md#L72)与[复核](../../../../src/m1/server/src/deermind/spaces/domain/prompts/check_supply/v23/instructions.md#L80)都写了约束为空可自主选择变化，容易与末段指定类型冲突。明确空约束仅表示无额外限制。对照独立题验证目标变化，对照迁移基准保持同类变化。相对迁移基准只换数字仍可能是合格同构题 |
| 理解 | 保留任务背景、理解目标、全部理解要求、当前判据和排重材料。不带独立或迁移基准，不追加操作类要求 |

**只练一步的建议。** 沿用[错题本决定](../design/interaction/Mistake_Notebook.md#L140)。在已有教学请求中一次明确学生点名的步骤及原话，查库、生成、复核和最终格式校验均使用这项事实，不另调模型，也不继续扩写「只练计算」的正则。只有能从原题定位且学生明确要求的步骤才允许改变原问数或作答方式。未指定时维持默认同构。指定题型、作图或小问数的明确要求仍需核对。核对「只练列式」时，直接给算式让学生求值仍应拒绝。

**材料与输出。** 生成只返回 GeneratedQuestions，程序从作答项推导整题题型。按本轮缺额约束数量。已见题继续按完整记录排重，传给模型的可读题面与程序的精确比对键分开。参照题、学生已见题和当批已选未展示题要区分。[题库筛选后](../../../../src/m1/server/src/deermind/bootstrap/supply_operation.py#L313)会更新缺额并附已选题，[生成题复核](../../../../src/m1/server/src/deermind/bootstrap/supply_operation.py#L336)重新读取原始依据。当前两个学生入口一次请求一道题，多题补缺时再验证生成与复核使用相同的剩余需求，不能把当批已选写成学生接触事实。

<a id="supply-solve"></a>
### 11.5 ③ 临时题独立解题 · solve_supply v5

**保留真正独立的盲解。** [现有指令](../../../../src/m1/server/src/deermind/spaces/domain/prompts/solve_supply/v5/instructions.md)与[可见题卡](../../../../src/m1/server/src/deermind/spaces/domain/generated_tasks.py#L84)隔离了参考答案。只给题号和公开题卡，不给 Task、基准、评价目的、命题答案、判据、其他学生记录或工具。保留图表出处、纠错题前提、混合作答和小问键检查。按原题号返回 solvable、units 和 reasoning。

- 能作答时每问每项必须齐全。无法作答时明确指出受阻问、作答项和原因，允许缺少无法确定的答案，不能要求布尔项猜值。无报告却漏报作答项属于格式问题。程序能核对的选项、布尔值、单项纯数值按[已有规则](../../../../src/m1/server/src/deermind/spaces/domain/generated_tasks.py#L145)处理。等值分数允许通过，多空和开放答案的语义继续交复核。

<a id="supply-failure"></a>
**临时题盲解或复核失败处理（4.2 已实施）。** 适用于本次供题新生成的候选。题库候选不足时仍可按原规则首次补题。基准题沿用[人工审核流程](#anchors-solve)。

| 情况 | 处理 |
|---|---|
| 盲解明确无法作答、可确定的客观答案冲突、复核不通过或无法确认合格 | 直接淘汰当题，保留同批其他合格题。盲解已淘汰的题跳过复核。质量失败不转人工、不自动重新生成，不入库、不发给学生 |
| 模型输出格式错误、必要字段或题号漏报 | 程序能修复的直接修复并复验。需要模型修正时，同一逻辑调用最多修正一次，仍不完整就停止采用受影响的结果。明确报告无法作答时允许缺少受阻项的答案 |
| 网络超时、服务暂时不可用等技术故障 | 沿用[已有重试上限与总预算](#failure-handling)，只重试失败步骤。已有可复用结果就恢复处理，不重新命题 |

**缺题反馈。** 随堂练习提示暂时没有合适的题，允许继续学习。正式检测明确提示缺题，缺少的题不计学生答错、不产生评价，不借用普通练习题补位。后台通过已有调用记录追溯失败题目、失败环节及原因，不进入人工审核队列。后续按真实缺题率评估是否值得引入重新生成机制。

- **由程序减少无效调用。** 当前[生成后直接调度两步](../../../../src/m1/server/src/deermind/bootstrap/supply_operation.py#L206)，[提交时才检查盲解](../../../../src/m1/server/src/deermind/bootstrap/supply_operation.py#L408)。建议空候选跳过两步，盲解无合格候选跳过复核。混合批次只发送待复核题号，程序按原题号合并淘汰记录和模型结论，再校验整批。提交时仍核对资格、停用、基准链与重复。调整[提交入口](../../../../src/m1/server/src/deermind/bootstrap/supply_operation.py#L384)对复核引用的要求，允许无候选的真实结束记录，不伪造复核通过或写入未采用题。

<a id="supply-adoption"></a>
### 11.6 复用、验证与交接

**复用边界。** 生成与复核共用练习动作、题型、小问、材料和检测要求的定义。沿用[既有作答渠道规则](../../../../src/m1/quality/prompt_rules/channel.md)的单一维护来源，避免同一内容再维护一份。与基准题可共享学生可见范围、给定底图与自绘的区分、不得代做、等价解法和所选 A/B/C 类型的定义。基准题是否适用、最小必要问数、人工裁决不进入运行时。两类盲解的输出结构和失败去向仍分别维护。

| 顺序 | 验证重点 | 采用条件 |
|---|---|---|
| 1 验证整题逐项复核 | 同一目标用一问多项、分问和跨问三种组织，另测缺画图要求、判据漏查画图、额外强制推导、漏报要求、图片与题号错配 | 合法组织均可通过，无须要求与小问映射。缺项、可绕过或额外强制要求均不采用。漏报不能默认通过，练习不产生能力证据 |
| 2 再统一请求 | 同一原题测试默认同构、改题型、只练列式、两种只练计算说法。独立、理解、迁移各做正反例。迁移补充限制为空时固定 A，混入 B 作对照 | 同义请求在查库与生成结果一致。指定练习不可被整项要求挤掉。正式检测不得降低能力要求、换类型或借用练习题 |
| 3 最后验证调用与提交 | 空候选、全部或部分不可答、复核拒绝或无法确认、编号漏报、超时恢复、重放及题目停用。对照[当前入库流程](../../../../src/m1/server/src/deermind/spaces/domain/supply_generation.py#L732) | 空候选后续调用 0 次，全不可答后续复核 0 次。质量失败自动重出和转人工均为 0 次。格式修正最多 1 次，技术重试不重复写入。保留原题号、失败原因与合格题。缺题可见且不产生该题评价 |

**本次证据。** 读取三个正式默认版本，执行[供题测试](../../../../src/m1/server/tests/test_task_supply.py)和[整题测试](../../../../src/m1/server/tests/test_whole_supply.py)，合计 23 项通过。工作流反例替代了外部调用与最终提交，只证明调度和本地函数行为。未证明线上误判率、实际耗时或新方案效果。

**后续验证。** 三个用途在[清单](M1_Prompt_Inventory.md#supply)中均需另接。Prompt Lab 可对齐正式请求、选片和输出校验后再用同一模型、推理设置、候选和上游回执逐项比较。题库实图、两种复核配置、未调用路径、重试、事务及评价写入在现有 K3s 验证。比较实际采用题、错误放行与误退、淘汰原因和调用次数。回退按分支恢复原版本、材料和回执读取，保留历史题版与供题依据。

**本批交接。** 两项优先议题已确认。错题只练一步沿用既有业务决定。来源与用途选片、指定步骤传递、逐项复核回执、混合批次题号和缺题留痕交阶段 3 工程设计。[第四批](#stage2-notebook)接续审视错题原题识别、独立求解和判据核验。

<a id="stage2-notebook"></a>
## 12. 阶段 2 第四批 · 错题本（两项优先议题已确认）

**建议保留[三个用途](M1_Prompt_Inventory.md#notebook)，不增加模型调用。** 优先解决补图或改字时丢失原图、同页坏题拖累好题。重做时提前停止已确定不可用的求解，核验集中检查答案、推导和判据之间的矛盾。[局部更正](#notebook-recognize)与[求解失败分流](#notebook-solve)已确认，其余为工程建议。本节保留当时 v1，正式采用见[4.3](../engineering/implementation/Prompt_Architecture_Implementation.md#phase43)。

### 12.1 哪些操作会用到这三个 Prompt

| 学生操作 | 实际调用与边界 |
|---|---|
| 上传、重新框选、更正或补图 | 每次识别请求用 notebook_recognize 还原原题和判断课程归属。学生勾选并确认。[收录程序](../../../../src/m1/server/src/deermind/product/notebook/intake.py#L206)拒绝超出课程或不完整的题，完整但归属不清的转归属审核。学生确认不代表答案已核验 |
| 正式检测错题自动收录、回看、讲解或照着练 | 检测已有题版，不走拍照识别。回看和讲解不依赖本批求解。照着练走[选题与补题](#stage2-supply)，不能把同构新题当成重做原题 |
| 点名重做原题 | [先核对本人有效收录、题版和现有判据](../../../../src/m1/server/src/deermind/spaces/domain/item_bank/proof.py#L98)。可靠判据可复用，冲突则拦截。仅缺判据时调用 notebook_solve → notebook_review。同题版在途工作复用，同一请求轮询不重新发起。核验成功不改变公共供选状态，不更新掌握度 |

<a id="notebook-evidence"></a>
### 12.2 已有记录与离线反例

[既有 K3s 验收](../engineering/implementation/Mistake_Notebook_Implementation.md#L591)用的是生成图片。多题页正确分开了彩带题和大米题，未带入手写答案。绳子图题在更正文字后重裁截掉图底。第 412 版解决了初识和重新框选时的单问逐字重复，底部「？米」裁切仍需回归。此次没有重新上传或调用模型。

本次运行错题本 5 个测试模块，44 个用例通过。另用[识别样例](../../../../src/m1/server/tests/test_notebook_recognition.py#L32)和[判据样例](../../../../src/m1/server/tests/test_notebook_proof_bank.py#L44)构造固定返回，调用正式校验、组装和核验函数，替代工作流中的外部调用。结果说明程序能否处理给定输入，不能据此估算模型出错频率。

| 对照输入 | 本次实测 | 影响 |
|---|---|---|
| 第一题正常，第二题报告缺图。再把第二题改成题框下沿 900、配图下沿 901 | 前组能生成两条候选，第二题带缺口。后组在 [OriginalRecognition 校验](../../../../src/m1/server/src/deermind/product/notebook/recognition.py#L43)时整批失败，尚未进入逐题组装 | 模型遵守缺口规则时可以保留好题。结构出错时只改指令无法保证隔离 |
| 同一小问有甲乙两图。补图结果分别返回零张图、仅新乙图 | [合并后](../../../../src/m1/server/src/deermind/product/notebook/candidates.py#L108)前者保留甲乙，后者只剩新乙，缺口与变更提示均为空，能得到净题卡 | 同一位置的整组图被替换。程序未发现甲图缺失，后续求解也看不到甲图 |
| 求解返回某问 answers 为空，模拟核验通过 | [工作流](../../../../src/m1/server/src/deermind/bootstrap/notebook_proof.py#L88)仍请求核验，最终因作答项不齐拒绝。求解请求不含 proposed，核验才含 proposed | 这次核验无法改变结论，可省一次调用 |
| 「4 ÷ 2 = 3，对不对？请说明理由。」正确判断为假。仅把候选判断改成真，理由、解法仍说明原式错误，模拟核验通过 | [最终校验](../../../../src/m1/server/src/deermind/spaces/domain/item_bank/proof_answers.py#L42)在没有权威答案时接受了真值。提供已核验的假值或让核验拒绝，均能拦住 | 仅凭类型正确、核验同意，无法排除语义矛盾。这是模拟误放行，未发现真实学生因此被判错的证据 |

<a id="notebook-recognize"></a>
### 12.3 notebook_recognize v1 · 先保住学生已经核对的题面

**已确认。** 学生指定改哪里，就只改哪里。改数字或文字时保留原配图，不重新裁图，不改其他题干、小问或选项。补图只影响明确对应的位置，无法确认替换哪张图时保留原稿，提示重新框选或补拍完整题目。学生主动重新框选时才按新范围重新分题。

[现有指令](../../../../src/m1/server/src/deermind/product/notebook/prompts/notebook_recognize/v1/instructions.md)已有整题划分、改错题原文、作答项、必要配图、缺口和归属规则。保留一次识别同时给出归属建议。主要问题在于[材料组装](../../../../src/m1/server/src/deermind/bootstrap/recognition.py#L147)只发送当前图片，旧候选去掉了整题坐标，却仍含旧图坐标。模型还要自行区分同图重读和换图补拍。

| 程序根据[图片、框选与更正](../../../../src/m1/server/src/deermind/product/notebook/candidates.py#L79)选择分支 | 本次给模型的材料和任务 | 程序保底 |
|---|---|---|
| 初识或同图重新框选 | 只按当前可见区域分题，可返回多题。用当前图千分坐标标注题框、公共图和小问图 | 逐题校验后才裁图。保留初识与重框的单问逐字去重，不合并仅部分相似的文字 |
| 同图重读或局部改字 | 明示只核对这一题。给原题结构、已锁定文字和本次操作。改字时仅核对改动对题面完整性、作答位置与归属的影响 | 纯改字保留原图字节，不重裁。小问顺序、图文对应发生变化时停止套用旧位置，提示学生重新核对或框选 |
| 换图补拍 | 给旧题文字、已有图片所属位置与说明、待补缺口和本次新图。删去旧图坐标。仅标出能明确归到原题的新内容 | 其他位置保留。目标位置为空可补入。已有多图又无法明确替换对象时保留原稿，提示重拍完整题目。禁止按组静默覆盖，也不盲目追加重复图片 |

- **隔离单题错误。** 对能分出候选的返回，在整批解析时把题框越界、配图引用不存在小问等单题错误留到逐题严格校验，保留原序号，错误题不裁图、不入库、提示重框。整批无法解析或补图混入多题仍停止。不得将越界框自动截短后通过。
- **区分缺口和归属。** 沿用 OriginalRecognition，gaps 指出哪一问缺什么，issues 说明整图无法识别的原因。归属只给固定课程目录、KC 与 Task 名称，reason 简述原题所求与课程内容的关系。证据不足用 uncertain。不得把学生批注当题设，或把题目给出的待辨错算式删掉。禁止带入个人进度、历史答案和诊断。
- **复用边界。** 复用题型、作答项和图片归属规则。分题、笔迹剔除、课程归属及局部修正只供识别使用。后两步只收确认后的净题，不再解释照片。

<a id="notebook-solve"></a>
### 12.4 notebook_solve v1 · 无法求解时提前结束

**已确认。** 求解已明确指出缺少必要条件、配图不清或条件矛盾，导致任一小问无法可靠作答时，直接结束本次整题重做准备，跳过核验。向学生说明具体原因和补救方式，例如「第 2 问的图中看不清长度，暂时不能重做，请补拍清晰的图片」。仅缺少现成参考答案时仍正常求解。超时或返回格式错误按技术失败处理，不据此断言题目缺条件。

[现有指令](../../../../src/m1/server/src/deermind/spaces/domain/item_bank/prompts/notebook_solve/v1/instructions.md)既要求覆盖全部作答项，也允许无法求解时留空。建议明确例外优先，沿用 ProofAnswers，不增加状态字段。

1. **先核材料。** [组装](../../../../src/m1/server/src/deermind/bootstrap/notebook_proof.py#L56)只发净题、图片顺序和实图。保留公共图在前、小问图在后。同问多图现为重复的「第 1 问材料」，建议按已有顺序标为「第 1 问图 1、图 2」，核验沿用同一份。不给候选答案、学生作答或审核意见。
2. **再按问求解。** 每问保留原键。缺必要图、条件矛盾或读数不清时，该问 answers 返回空数组，在 solution、basis 指明具体缺口，不编答案。其他问正常返回。可解时按键逐项给值，说明关键推导及可接受的等价解。只共享盲解的可见材料和不补条件规则，重做专有的答案键与判据留在本用途。
3. **程序先检查再送核验。** 复用最终校验中的小问与作答项完整性、值类型和已知客观答案冲突检查。任一问确定不可用就跳过核验。[保存流程](../../../../src/m1/server/src/deermind/spaces/domain/item_bank/proof.py#L184)需支持仅有求解记录的拒绝结果，结束在途工作，保留失败原因，不虚构核验引用。结构无法解析、超时按阶段 1 技术失败规则处理。保存成功前仍核对有效题版与最新判据。

沿用[重做规则](../design/interaction/Mistake_Notebook.md#L143)，明确说明暂时不能重做的原因，允许回看与就明确内容提问。不发半道题，不改发同构题，不删除收录记录。

<a id="notebook-review"></a>
### 12.5 notebook_review v1 · 核对求解结果能否用于判题

[现有指令](../../../../src/m1/server/src/deermind/spaces/domain/item_bank/prompts/notebook_review/v1/instructions.md)已要求独立核算、给出事实。模型同一请求可见 proposed，仍可能被候选带偏。[ProofReview](../../../../src/m1/server/src/deermind/spaces/domain/item_bank/public.py#L480)只要求每问有键、布尔结论和非空理由。建议保留一次交叉核验，不再增加一次盲解。

| 核验顺序 | 具体判断 | 可核对的理由示例 |
|---|---|---|
| 按题面验算 | 用等式、代入或图上标注确定结果，按作答位置回查选项文字、判断值或空位 | 4 ÷ 2 = 2，原式不成立，判断项应为假 |
| 比对同问各项 | 判断与说明、答案与解法是否一致。前问结果被后问引用时只按题中给出的关系核对 | r 给真，why 说明原式错误，两项冲突，拒绝 |
| 反查判据 | 原题要求的成果能否漏掉，合法替代解法是否会被错拒 | 必须说明理由时不能只核对判断值。只要求计算时，不能强制列方程 |

沿用每问 accepted 与 reason，理由优先写决定结论的等式、对应位置或反例。任一项冲突或无法确认则该问拒绝，不代改。程序按键检查每问一次且全部通过，不从自然语言强猜数学对错。保留无已核验答案时两轮模型可能同错的风险。先用矛盾样本验证，暂不扩展输出契约。核验不负责检测能力覆盖、学生判题或公共上架。

<a id="notebook-adoption"></a>
### 12.6 验证与交接

| 验证位置 | 对照与采用条件 |
|---|---|
| 离线程序 | 同页两题一好一坏，坏题不裁图且好题可选。改字前后原图一致。补乙图不丢甲图，无法定位时保留原稿。重做复用已有判据时零调用，确定不可用时仅求解一次，可用候选才核验。拒绝后轮询有终态，停用或题版变化不能写入 |
| Prompt Lab 能还原的请求 | 三个用途当前均需另接。固定题面、模型和推理设置对比原版与候选版。覆盖改错原文与手写批改、缺图与可自绘、判断与理由一致或冲突、方法等价与额外要求。核对是否仍能放行正确答案、拦住矛盾。无法还原实际图片和顺序时不以文本代替图片验收 |
| 现有 K3s | 回放多题页与绳子题，核对局部更正、补拍、重框、跨题误框、确认、归属待审核和正式收录。验证首次重做、再次复用、不可重做的提示和回看，以及核验后公共供选状态不变。生成图片与真实拍摄分开记录 |

**本批交接。** 两项优先议题已确认。同页单题错误隔离、图片顺序、核验时答案与解法的一致性检查及失败记录交阶段 3 工程设计。[第五批](#stage2-items)接续审视教材原题入库。

<a id="stage2-items"></a>
## 13. 阶段 2 第五批 · 教材原题入库（两项优先议题已确认）

**建议保留两次调用。初读还原教材，复核对照原页找差异，程序检查最终保存的内容。** 不增加第三轮模型，不让复核代替管理员核验。优先解决两件事，防止把教师可以追问的内容加成学生必答项，防止复核漏问或更改裁图后无提示地进入待核验题版。[原题与讲解材料的边界](#items-boundary)和[复核变更提醒](#items-changes)已确认，其余为建议。未修改正式实现、指令或数据。

### 13.1 现有职责和调用边界

[内容树生成原题草稿](../../../../src/m1/server/src/deermind/spaces/domain/item_bank/candidates.py#L184)已经包含原文、题源和选区。这里审视的是[结构化解析工作流](../../../../src/m1/server/src/deermind/bootstrap/material_operation.py#L237)，不能把每次查看或核验教材题都算成两次模型调用。

| 步骤 | 实际能看到什么 | 结果怎样使用 |
|---|---|---|
| [book_question_read v3](../../../../src/m1/server/src/deermind/product/materials/prompts/book_question_read/v3/instructions.md) | 题名、历史文字、原设问、选区和带标尺的完整原页，可能同时看见邻题、提示及原解 | 输出完整 QuestionReading v2，含逐问答案、判据、解法、配图框和疑点 |
| [book_question_check v3](../../../../src/m1/server/src/deermind/product/materials/prompts/book_question_check/v3/instructions.md) | 同一批原始材料，加完整初读候选和成功裁出的图。可以看到初读答案 | 再输出完整 QuestionReading v2。[保存时](../../../../src/m1/server/src/deermind/bootstrap/question_operation.py#L71)只读取第二轮候选，按最后的框重裁 |
| [程序与管理员](../../../../src/m1/server/src/deermind/spaces/domain/item_bank/service.py#L200) | 程序核对题源、修订号、组装结构，管理员核对原题和学生题卡 | 保存修订不等于核验通过。[核验入口](../../../../src/m1/server/src/deermind/spaces/domain/item_bank/service.py#L91)拦截已有缺口和不完整配置。核验后仍遵守[教材原题的使用范围](M1_Assessment_Quality.md#formal-sources) |

两份指令逐行比较，初读 18 个非空行、复核 19 个，16 行完全相同。复核多了原页对照和复算指令，但缺少对最终改动的检查。共同标准值得复用，分别保留“怎样还原”和“怎样查错”的操作步骤。复核能看见候选，不能当作盲解。

<a id="items-evidence"></a>
### 13.2 第一单元证据

**历史记录。** [第一单元验收](../engineering/implementation/Mistake_Notebook_Implementation.md#L427)记录首轮第 16、17、28 题把填空答案放进客观答案键，第 29 题缺空位。第二轮 30 题完成，16、17 仍失败，最终经人工修订。不能据此认定第二次失败仍是同一原因。

**本次核对。** 用本地验收快照 `.artifacts/notebook/review-32/questions.jsonl` 及配套原页、裁图核对 32 道待核验草稿、54 问、9 幅图。按快照序号称呼各题。逐题校验图片摘要，将最终题版还原为候选后用正式裁图与组装函数重建，32 题与快照字段一致，均通过 check_ready。另运行 test_question_cards、test_question_reading_keys、test_response_handoff，共 17 项通过。以下原页抽查可以确认最终差异，单凭快照无法定位哪一轮首次引入差异。

| 样例 | 对照原页与快照 | 判断与用途 |
|---|---|---|
| 第 4 题，书页 3 练一练第 1 题 | 原页只写一次画、涂、列式的共同要求，左右分别求 4/7 的一半与五等分后的一份。草稿保留两问两张底图，但共同指令在题干和两问各出现一次 | 保留两问各自的底图和结果，共同指令写一次。不能因去重删掉小问独有条件 |
| 第 11、12 题，书页 5 试一试 | 上题要求看懂黑板方法并交流，题卡又要求说明每一步依据。下题要求用智慧老人的方法说明 4÷2，题卡仅保留了这个称呼，未展示所指方法 | 上题只作讲解参考，不单独入题库。下题有明确的论证对象，保留为解答题。下题须检查学生单独看到这一题能否知道所指方法。可以引用上方原有示范，不能泄露下方 4÷2 的现成解答。示范归属无法确认则标疑点 |
| 第 16、17 题，书页 6 练一练第 4、5 题 | 人工修订后分别为六空加说明、三空加说明。第 17 题明确要求结合分数图，图上有 1/4、1/8、1/16 等标注 | 历史草稿保留作对照。按新口径保留六个比较符号和三个商，开放交流不另设必答项。第 17 题的分数图可供讲解，是否为作答必需按保留的要求判断 |
| 第 27、29 题，书页 10 第 3、5 题 | 第 27 题用五个商观察变化，草稿为一问，判据同时要求指出商与被除数的关系。第 29 题是八道独立计算，草稿为八问 | 第 27 题保留五个计算结果，观察和分享留给讲解，不将某一发现写入判据。第 29 题保留八个独立计算 |

**离线反例。** 下表人为改变候选，调用正式函数，不发模型请求、不写库。模拟管理员提交仅运行 plan_change 的业务检查，不代表线上已发生误审。

| 对照操作 | 实际结果 | 应改位置 |
|---|---|---|
| 第 4、22 题各删掉第二问和对应材料，分别保留、清空第二问缺失提示 | 有提示时核验被拦截，清空时剩余一问都能通过检查。第 22 题只剩求妈妈身高，求爸爸身高消失 | [工作流](../../../../src/m1/server/src/deermind/bootstrap/material_operation.py#L237)须比较两轮变化。两轮都漏问还需回原页核对 |
| 第 4 题第一张图改为全页框，第二张不动 | [裁图函数](../../../../src/m1/server/src/deermind/infrastructure/files/originals.py#L147)拒绝超过 80% 的框。[复核输入](../../../../src/m1/server/src/deermind/bootstrap/question_operation.py#L118)列两框却只附第二幅裁图，缺少明确对应编号。原样保留坏框到保存时会报缺口 | 复核前显式标记缺图和实际附件位置，保留原编号 |
| 第 4 题复核输出把两框各向右移动 100 个千分坐标单位 | [重新裁图](../../../../src/m1/server/src/deermind/bootstrap/question_operation.py#L129)后像素已变，仍无缺口，模拟核验可通过。复核看到的是旧裁图 | 最终图发生变化时给管理员看新图，不能把旧图的复核结果套到新图 |
| 在原题条件不足的候选中保留 issues，留空答案、判据和解法 | [ReadingUnit](../../../../src/m1/server/src/deermind/product/materials/question_reading.py#L19)的三个字段均报错。指令要求不猜，结构却强制写满 | 让未解出的问可以保存缺口，禁止用占位答案凑齐结构 |
| 在第 17 题私有答案之外重复填入三枚填空答案键。再只给私有答案追加一句说明 | 原格式可消除冗余，追加后不再匹配，[题库校验](../../../../src/m1/server/src/deermind/abstractions/question.py#L77)拒绝填空键 | 指令明确列出允许的键。不能靠继续扩写文本特例保证正确 |
| 构造公共题干「请检查14÷2=7是否正确。」和设问「4÷2」。另造题干含 150 厘米、必要图说明含 5 厘米 | [子串删除](../../../../src/m1/server/src/deermind/product/materials/question_reading.py#L96)将前者改成「请检查1=7是否正确。」。[数字匹配](../../../../src/m1/server/src/deermind/product/materials/question_reading.py#L154)将后者的必要图降为辅助图。两例均通过结构检查 | 禁止按局部字符串静默改题或降低图片必要性。保留冲突，交管理员对照 |

<a id="items-read"></a>
### 13.3 初读 · 还原学生实际拿到的题

<a id="items-boundary"></a>
**原题与讲解材料的边界（已确认）。** 初读和复核都先判断教材是否明确要求学生交付能独立判断对错或完成情况的成果。先看原文要求学生交什么，再判断依据什么核对，不能只按「观察」「说一说」「交流」等词取舍。

- 只有观察、思考、交流或分享，且未指定可核对的成果时，保留为讲解参考，不单独生成题卡。第 11 题「看懂方法并交流」不能改成逐步说明依据。
- 同时有明确成果和开放交流时，只提取明确成果。第 16 题保留填比较符号，第 27 题保留计算。交流内容不设小问或作答项，也不能写成判题必须满足的条件。学生完成明确要求后，不能因未分享而判错。
- 明确指定了要说明的对象和可核对的结论时，保留说明要求。例如第 12 题要求用指定方法说明 4÷2＝4×1/2，学生只写结果不足以完成任务。原题省略或原图模糊导致要求读不清时保留疑点，不据此删题。

**工程衔接建议。** 现行 [QuestionReading](../../../../src/m1/server/src/deermind/product/materials/question_reading.py#L83) 至少需要一问。纯讲解材料应允许明确结束为「仅供讲解」，可回查原节点，不造空问、不当解析失败。与缺图、缺条件的待核对题分开。具体返回和已有草稿处理交阶段 3 设计，不改历史题版。

1. **先定位。** 保留原页标尺、页序、题名和带角色的选区。历史文字和旧设问只帮助定位、找漏项，原页优先。没有选区仍可用题名和原文定位，无法唯一定位时报告页码和疑点。不要带入 Task、学生历史、管理员裁决或上个题版的私有答案。原页自带原解时，先分清题设、示范与答案。
2. **按原题组织。** 合并 v3 两段重复的分问指令，遵守[题型规范](../design/items/Question_Types.md#L78)。原书明确分列的独立问题分别保留，同一问题的连续动作不拆。先剔除仅供交流的要求，再按保留的成果分问。独立计算逐式分问，共同完成一项明确论证的步骤保留在同一问。公共要求写一次，不增加教学追问。先还原学生题卡，再写私有解法。
3. **按作答项填字段。** 只将 single、multiple、boolean 的键写进 answer_key。blank 只在设问中放同键空位，参考值按空位顺序保留在私有答案。free 也不写入 answer_key。第 17 题保留三个空位，answer_key 仍为 `{}`。同问先判断再说明时，只放判断键。按原书或系统实际来源标明解法，混合来源无法分清时不把系统补算冒充原解。
4. **保留无法确认的部分。** 题面可辨但暂时求不出时，保留题面、作答项、定位和具体缺口，允许该问私有答案、判据及解法缺省。程序强制补上可定位的阻断提示，管理员补齐前不能通过。题目本身无法定位时停止该题，不编造设问。建议沿用[题库已有的草稿与通过条件](../../../../src/m1/server/src/deermind/spaces/domain/item_bank/public.py#L112)，仅调整模型输出契约与装配，不另建草稿模型。

**与错题本的区别。** 教材初读漏了标注，第二轮仍可查原页补齐，值得保留复核机会。错题重做只有固定净题，缺失材料无法靠同一来源补回，沿用[第四批结论](#notebook-solve)。原页文件本身不可用时先恢复材料，不靠模型猜。

<a id="items-check"></a>
### 13.4 复核 · 对照原页，检查最后给学生的版本

**建议继续返回完整题卡。** 两轮使用同一题卡结构，便于现有程序装配。复核先按原页核对要求与可见材料，再对照初读候选和裁图，最后核算答案、判据与合法替代解法。只改有原页或可复算事实支持的错误，其余原样保留。程序计算两轮差异，无需模型再返回一份修改清单。以下按[六段式规范](../engineering/standards/Review_Rule_Standard.md#template)列出两条重点规则的设计建议。

| 组成 | 教材原题 R1 · 漏掉或增加作答要求 | 教材原题 R2 · 配图不支持作答或泄露解答 |
|---|---|---|
| 检查目标 | 找漏问、漏动作或把建议升为必答。允许不改变要求的改写与合并 | 找错图、缺标注、缺底图或含答案的图。教材指定阅读的推导可以保留 |
| 适用条件 | 原页可定位的每道题，逐问及逐项检查。邻题、另行生成的练习排除 | 所有候选图、原题明确引用的图文和画涂底图，即使初读未附图也检查。纯文字且无图文引用时不适用 |
| 检查依据 | 原题明确要求、可见原题号与空位、公共指令、学生题卡、私有判据。历史文字只供定位 | 原页指定位置、实际裁图、所属问、用途及学生最终可见文字。附件缺失不得按描述假定可见 |
| 执行步骤 | 从原页逐项找作答位置，再从判据逐项反查原题依据。用只完成原要求的答案检查是否会被额外拒绝 | 逐图核原页与裁图，检查标注、单位、边缘和已填答案。遮图后检查缺少的条件、原题指定的观察对象或操作底图 |
| 裁决规则 | 漏项、无依据必答项为错误。要求保持则通过。范围不明标出原页和疑问。任何未解决项都保留在 issues | 错绑、缺必要材料或带入答案为错误。完整且用途正确才通过。看不清时标出页、问和图号，不断言已核清 |
| 验证样例 | 第 22 题两问齐全通过，去掉爸爸一问失败。第 27 题只要求计算通过，额外强制分享观察结果失败。相邻题不适用，原题号被截且范围不清则待核对 | 第 4 题两张画涂底图齐全通过，缺一张失败。第 12 题可引用第 11 题的示范，直接给出本题推导失败。纯算式无图不适用，标注模糊待核对 |

<a id="items-changes"></a>
**复核变更提醒（已确认）。** 程序比较初读候选与复核后实际提交给管理员的题卡，只提醒以下三类变化，不额外调用模型。

| 类别 | 提醒条件 | 对照示例 |
|---|---|---|
| 题目结构 | 增减小问、增减作答项或改变作答方式 | 第 22 题从两问变成一问，标出被删的「爸爸的身高是多少厘米」 |
| 配图 | 增删必要配图、重新裁图或改变配图归属 | 第 4 题的底图改绑到另一问，或复核后重裁，展示前后实际图片及所属问 |
| 答案 | M1 只比较[结构化客观答案](../../../../src/m1/server/src/deermind/abstractions/question.py#L77)，覆盖单选、多选和判断 | 同一判断项由真改为假时提醒。多选仅返回顺序改变、所选集合相同，无需提醒 |

在现有管理员核验页的对应位置标记变化，可查看修改前后内容。普通文字润色、排版和补充解法不提醒。以文字保存的计算结果、填空和自由作答答案仍由管理员正常核对。没有提醒不能证明两轮都读对了。

保留一次整题核验，不设逐项确认或额外审核流程。变化本身不阻止核验，缺失必要材料、作答配置不完整等仍按原规则拦截。

**程序复验建议。** 复核材料列明每张图的候选序号、页序、所属问、用途和实际附件序号，失败项保留位置和原因。保留两轮候选引用。若结构变化使前后作答项无法一一对应，提示结构变化，避免按位置错比答案。保留来源、版本及并发保护。禁止按子串删题干或凭相同数字改判图的用途。

<a id="items-adoption"></a>
### 13.5 共享范围、验证与交接

- **组装。** 两个用途在教材模块共用原题划分、学生可见范围、配图用途、作答项与私有答案规则。与[错题本](#stage2-notebook)仅共用含义一致的原题分问、空位与选项、读图与自绘区别。教材有辅助图和原解，上传有笔迹剔除与课程归属。两者的输出字段、证据来源和失败处理分别维护。初读与复核各自保留执行顺序。共享是为防规则漂移，不预设节省输入 Token。
- **离线验证。** 用上表正反例验证未解草稿可保存且不可核验、普通题仍能通过、图号不串位、第二问消失与裁图变化可见、题干数字和必需图不被改掉。补测作答方式变化、判断值翻转应提醒，多选顺序调整、文字润色和仅补解法不提醒。核对两轮之外的新增模型调用为零。第 16、17 题的人工修订仅用来核对结果，不能作为模型基线。
- **Prompt Lab。** [verify-questions](../../../../src/m1/quality/prompt_lab/questions.py#L33)需要匹配的原件、完整两轮记录和预期题版，可核对文本、图像顺序和最终装配。本次快照重建不等同于该回放。正式对照时固定原页、模型和推理设置，先固定初读比较复核，再固定原始输入比较初读，最后联跑。按题记录新增误改、遗漏、额外必答、裁图和判据错误。沿用[采用条件](#acceptance)，历史题版不按新指令重写。
- **现有 K3s。** 补验管理员看到的差异、缺口修订、核验前后的选用限制、学生实际题卡与私有答案隔离、并发修订保护。若候选版破坏原题或泄题，停止切换，保留原版本并记录样例。指令与输出契约变更同步升版。

**本批交接。** [原题与讲解材料的边界](#items-boundary)和[复核变更提醒](#items-changes)均已确认。纯讲解材料与未解草稿的处理、两轮结果对照、裁图校验和回归安排交阶段 3 工程设计。[第六批](#stage2-pages)接续审视教材解析。

<a id="stage2-pages"></a>
## 14. 阶段 2 第六批 · 教材解析（两项优先议题已确认）

**最值得验证的是把两次建树减为一次。最先要修的是程序对裁图读数的校验。** 清点保留一份独立的原页记录，校对修草稿，最终对照查修完后还缺什么。三者各有用途。裁图盲读只在有实际裁图时调用。已确认[初读对照方案](#pages-adoption)和[裁图异常处理](#pages-exceptions)，其余为评审建议，尚未修改正式 Prompt 和工作流。

### 14.1 一页教材实际经过什么处理

按[新建内容树的执行顺序](../../../../src/m1/server/src/deermind/bootstrap/material_operation.py#L579)列出，指令、输出合同与版本见[六个用途](M1_Prompt_Inventory.md#pages)。这里负责保留教材内容。观察、交流和演示都可以进入内容树，能否作为独立原题留给[教材原题入库](#items-boundary)决定。

| 顺序与用途 | 现有输入、产物和用途 | 建议及边界 |
|---|---|---|
| ① 原文清点 book_source_inventory v7 | 仅看原页及放大图，列出原话、数值、图示、位置和看不清的内容。清单交给④⑥ | **保留独立清点。** 不给初稿、目录推断或答案。不要求再建层级。纯图无标注时 literals 留空，必要印刷标注据实摘录。既要可检索又必须保留图时，分别核对正文和图。不能让建树结果反过来决定核对范围 |
| ② 原页初读 book_outline v10 | 原页、前页目录和末尾栏目或题目 → 一版带层级的节点、正文及图框。③④都读初稿，程序也用它补缺 | **首选减掉的独立调用，先做对照。** ③已有建树能力。保留前页材料、续题规则和程序对图的处理。若取消初读造成漏题、漏条件或归属退化，保留原路径 |
| ③ 页面复读 book_page_review v12 | 再看原页、初稿、连通区域和可选 V 编号图，输出 PageReading。程序据此建节点，区分题干、小问、解法和说明 | **保留为主解析。** 只负责忠实还原结构、文字和选图，明确续栏目和续题两种标记。V 图是候选区域，不能据此宣称最终裁图完整。删去在此处要求核验实际成图的指令。若取消②，直接读原页，不给①作为抄本 |
| ④ 内容校对 book_page_proof v8 | 看原页、初稿、独立清单、合并后的节点和当时实际裁图，提出已有节点的局部修订 | **保留，收窄到能落实的修订。** 只给有原页依据的漏文、错文、类型、归属、角色或图框修正。能由原页核实的条件才可补写。整题缺失不能借邻题或虚构节点补齐，交⑥提示。优先试去掉重复初稿，不删除实际节点与图 |
| ⑤ 局部裁图复读 book_source_crops v3 | 校对和程序调框以后，只看节点编号拼图，逐图输出 visible 和 cut_off。无图跳过，有图一页一次 | **保留条件调用。** 只报告可见内容、截断和疑点，不给整页、题干或清单。图外人物是否影响教学含义交⑥判断。程序按应发送的裁图编号核齐读数，执行[异常处理规则](#pages-exceptions) |
| ⑥ 原文对照 book_source_compare v6 | 原页、独立清单、修订后的节点、最终裁图和可用读数 → 按清单返回对应节点、依据、差异及参考框修正建议 | **保留最终对照。** 使用⑤的独立读数，有出入再看图说明具体差异。已看整页的模型再抄一次不能充当另一份独立证据。只报告问题，不重写内容树。程序裁决编号、原文引用、图框和待核对状态 |

正常完成的 N 页中，C 页有最终裁图，现行新流程成功路径为 **5N + C** 次模型调用，不含重试、历史重放或缺页分支。若②可以省去且有图页数相同，则为 **4N + C**。以[第一单元历史回放](Stage4_Implementation.md#L34)的 9 页、54 组已采用响应为参照，理论上可减为 45 次。省去约 17% 的调用，费用与耗时要另外实测。历史重放还原了 79 个节点和 145 个核对项，只能证明重放一致。

<a id="pages-evidence"></a>
### 14.2 哪些工作真的重复

**初读与复读都在生成整页内容。** [合并逻辑](../../../../src/m1/server/src/deermind/product/materials/page_reading.py#L363)以复读为主，直接从初稿找回的主要有两类，分别是同一行图示与算式的范围、同题图中遗漏的数值标注。初稿还可能帮助模型在复读时发现遗漏，单看程序无法估计这部分收益。

- 本次离线构造同题两稿。初稿多出「图中标注：人造卫星每秒约运行5.2千米」和另一道完整练习。合并后补回了 5.2，另一整题没有自动恢复。给[校对程序](../../../../src/m1/server/src/deermind/product/materials/page_reading.py#L275)明确的补文指令，也能补回该标注。尚未证明模型在没有初稿时会自行发现它。
- 独立清点不宜合到建树里。若主解析漏掉整道题，清单仍可让对照报告缺失。若清单也漏掉，程序只遍历已有清单项，全部对上也不能证明原页完整。验收需直接核对原页。

**校对与最终对照检查的是两个版本。** 例如[第一单元人工核对记录](Stage2_Implementation.md#L91)中，第 4 页把小长方形个数写成了长，第 7 页线段图漏了斜线和括注，第 10 页两组算式已录入却被提示缺失。这些分别是错文、缺图示和误报，记录不能证明由哪轮引入。即使校对给出了正确的新图框，也要等程序实际裁好后才能看见效果。合并④⑥会让模型在看到新图前就替它作保证。无图页也可能错录表格或归错解法，暂不按有无图跳过④。

**盲读与对照重复看图，但可见信息不同。** 比如第 5 页纸板旁的男孩，盲读只能说纸板上的推导是否看全。需对照原页才能知道男孩只是展示者，还是手指或发言指明了关键一步。只有前者可建议收回误含装饰的参考边，程序核实独立读数后才能采用。修正的是核对参考范围，不改变实际教材裁图。

<a id="pages-checks"></a>
### 14.3 程序先保证模型拿到完整材料、核对结论不受顺序影响

本次运行 test_material_editions 和 test_material_source_checks，已有 69 项通过。另用内存构造输入调用现有函数，以下两处可以复现。未调用线上模型，未重跑历史整册或修改教材数据。

| 场景 | 实际结果 | 建议验收规则 |
|---|---|---|
| 校对前同页 25 个不同大小的节点图框 | 使用 [Prompt Lab 拼图函数](../../../../src/m1/quality/prompt_lab/originals.py#L43)和[正式拼图实现](../../../../src/m1/server/src/deermind/infrastructure/files/page_ink.py#L180)，校对前一张拼图只有 24 个编号，最小图缺失。校对后两张拼图共 25 个编号 | [校对前后](../../../../src/m1/server/src/deermind/bootstrap/material_operation.py#L863)都按现有每组 18 张的方式分组，同一次请求收齐各组。发送前核对节点清单。候选 V 图允许筛选，标为实际节点的图必须齐全 |
| 同一节点框完全覆盖参考框，对照返回 figure，不申请缩框 | [普通配图核对](../../../../src/m1/server/src/deermind/product/materials/source_checks.py#L384)在读数为空或只返回别的编号时仍可判图已覆盖。两条读数依次为「截断、完整」时判已覆盖，反序则待核对。[按编号建字典](../../../../src/m1/server/src/deermind/product/materials/source_checks.py#L174)时后项覆盖前项 | 对本次应盲读的节点，必须恰有一条同编号有效读数。缺失、重复或明确截断的对应图不能自动通过，未知编号不得顶替，其他有效节点照常核对。沿用待核对入口，不增加模型调用。无图页和历史未启用盲读的记录分开处理 |

<a id="pages-exceptions"></a>
**裁图识别异常处理（已确认）。** 程序逐张检查本次应盲读的最终裁图。每个编号恰有一条有效读数，且未报告教学信息被截断，才进入正常对照。识别结果缺失、无效、同编号返回多条（包括相互矛盾的读数）或明确截断教学信息时，只将对应图标为「待核对」。不得按返回顺序挑一条，也不得用其他编号或最终对照的判断代替缺失的独立证据。

- 其余图片照常处理，整页继续解析。对上述异常不自动重识别，不增加 LLM 调用。无图页无需盲读。
- 管理员沿用[现有核对流程](../../../../src/m1/server/src/deermind/product/materials/source_checks.py#L492)，对照原页后确认原图正确，或调整裁图并完成核对。仍有未处理项时不允许发布该版教材。
- 验收时以一页五张图为例。仅一张缺读、重复或明确截断时，只有该图转待核对。颠倒矛盾读数的顺序，结果应保持不变。确认原图和调整裁图两条路径都要验证发布限制。

另有两处建议统一。原文对照要求逐边处理所有偏差，程序允许千分坐标 12 以内的定位偏差。让程序算偏差，模型判断是否丢失教学信息。即使偏差很小，确定截断也应提示。沿用[缩小参考范围的独立证据要求](../../../../src/m1/server/src/deermind/product/materials/source_checks.py#L135)，校验只收回确认误含装饰的边。另需检查[下页使用的目录与末三项](../../../../src/m1/server/src/deermind/bootstrap/book_operation.py#L893)，当前取自校对前复读结果。前页题目类型或归属修正影响续题判断时，应使用修订后的上下文，保留原有长度限制。

<a id="pages-adoption"></a>
### 14.4 原页初读的对照验证（4.4 暂缓，保留初读）

**阶段 2 原方案，整单元实验已延后。** 本轮只用第一节并保留正式初读，见[范围调整](#section-run)。原方案在第一单元采用相同原页对比现行流程与取消初读后的流程。重点核对第 2 页两种解法中示意图与算式的对应关系、第 10 页第 7 题两个气泡中的 5.2 km 和 2/3。它们是验证用例，尚无取消初读导致遗漏的实测结论。只有确认质量未下降，才考虑在正式流程中取消初读。

1. **先固定基线。** 用同一次解析的原件和完整记录做 [verify-originals](../../../../src/m1/quality/prompt_lab/originals.py#L57)。旧版按旧顺序回放，保留初读与复读衔接、图片顺序、节点和出处校验。新路径显式区分调用顺序，不能靠忽略缺失初稿通过回放。先处理上表两处程序问题，两组共用相同修正。
2. **只改变初稿的使用。** 对照组走现行六个用途。先固定复读和合并结果，仅移除④中的初稿全文。再以此为基线，实验组取消②及其在③和程序合并中的输入，③直接解析原页，保留①④⑤⑥。固定教材、图像、模型、推理设置和其他规则，不能把旧复读输出当作取消初读后的新结果。先比较易错页和相邻续页，未退化再连跑第一单元。
3. **按原页判定。** 对比整题、小问、原有解法、图中条件与单位、表格留白、连续图、跨页归属，分别记录新增漏项、误改、漏报和误报。检查最终内容树、管理员看到的核对位置及下游原题引用。新增关键遗漏或误放行就保留现行路径，不能用调用减少抵消。结果相当时再比较调用数、Token、耗时和人工核对项，按[采用条件](#acceptance)决定。
4. **规则复用保持小范围。** 五个读整页的用途继续共享 figure_scope，盲读不引入整页上下文。保留学生作答留白可共用一句，角色、标题等初读去留确定后再看是否仍有多个使用者。无需新增调度模型、复核的复核或按页难度分类。

**本批交接。** 两项优先议题已确认，暂无其他需要产品决策的问题。[4.4](../engineering/implementation/Prompt_Architecture_Implementation.md#phase44)保留初读，去除实验暂缓。密集页拼图、图框偏差、跨页上下文和异常回归用例交阶段 3 工程设计。[第七批](#stage2-domain)接续审视领域模型提炼。

<a id="stage2-domain"></a>
## 15. 阶段 2 第七批 · 领域模型提炼（三项优先议题已确认）

**建议保留九项职责，先修材料传递和结果采用，再决定能否精简输出。** 本轮最值得优先处理的是运用任务合并时丢掉另一方的要求，以及关系判断时混用教材出处。两处都可能改变后续教学、出题和评价依据。[同目标 Task 的能力要求合并](#domain-same-task)、[特例取舍](#domain-special-task)和[预期运用知识](#domain-use)已确认，其余为评审建议，未改正式代码、指令和数据。

<a id="domain-evidence"></a>
### 15.1 本次核对依据

逐项核对[正式用途与合同](../../../../src/m1/server/src/deermind/bootstrap/book_operation.py#L144)、[九份指令](M1_Prompt_Inventory.md#domain)、[实际工作流](../../../../src/m1/server/src/deermind/bootstrap/material_operation.py#L484)和[组装顺序](../../../../src/m1/server/src/deermind/product/materials/extraction.py#L35)。只统计当前按节提炼路径。旧的教学取证、提纲、整单元草稿等入口归资料与辅助分析批次另查。

复用[第一单元 Flash 历史验收记录](Stage2_Implementation.md#L99)对应的本地快照 `src/m1/.artifacts/stage2-flash/live`。本次用本地编码器和 [Prompt Lab 的 verify-extraction](../../../../src/m1/quality/prompt_lab/extraction.py#L31) 对照 capture.json 与 extractoriginal.json。76 步用途、指令、业务输入全部匹配，复算的自动稿及 25 条核对记录均一致。test_extraction_pipeline 的 11 项测试通过。另对若干已保存响应做单项改动，观察程序取舍。未重新调用模型，实验只能证明程序如何处理这些输入。

- 4 节形成 19 项意图、7 项 KC 候选和 16 项运用任务候选。归并后 6 项 KC、6 项知识理解任务、15 项知识运用任务。自动稿有 18 条教学运用关系、2 条前置关系，21 条说明和 4 条待核对。下文编号仅在这份快照内有效。
- 自动稿不等于人工修订稿。历史 76 步对应 79 次模型请求。任务去重 25 步和前置判断 21 步共占 46/76，值得先查重复材料。不能据此推算费用占比。第九个用途在本次记录中没有触发，单列构造样本验证。
- 同一单元的旧实验、冻结合稿和本次真实自动稿分开使用。不能用不同轮次的 KC 或 Task 数量作为判定提炼优劣的依据。

<a id="domain-nine"></a>
### 15.2 九个用途逐项去向

| 用途与实际步数 | 必要性与职责边界 | 当前材料和具体调整建议 |
|---|---|---|
| ① 教学意图识别 book_section_intent，4 | **保留。** 两条提炼支路共享本节希望学生学到什么。只识别目标与依据，不在此决定独立立项 | 输入为整节文字节点、父子编号、页码和单元背景。内容树有 54 个节点带裁图引用，当前调用不带图片。保留文字已能表达的事实，决定性图示未转述时标明证据缺口。专门演示的不同方法应能从意图中辨认，区分教材示范和学生被明确要求独立使用 |
| ② 知识提炼 book_section_kc，4 | **保留。** 只回答学生应理解的关系、原理和成立条件。节内划分定义，④处理已成形的候选对 | 与③同读整节原文及带理由的意图，不读任务草稿。复用证据说明，保留本步特有的抽象和边界反例。将适用条件落实到对应结论，不能让同一 KC 中的不同结论共用过宽条件。不能借取舍说明补救正文 |
| ③ 知识运用任务提炼 book_section_application，4 | **保留独立分支。** 从教学意图找能自主完成的工作。只提出运用中额外的理解要求，⑨才有真实的理解任务可供对照 | 专门示范可以支持按方法做，不自动要求自行发现、证明或每题必用。能力要求保留跨题可核对的表现，去掉原题数字清单。保留允许的做法、必要性自检和存疑出处，试验缩短无需传入后续步骤的例子 |
| ④ KC 去重 book_kc_pair，2 | **保留逐对比较。** 相似度只筛选，同义、特例和独有解释按含义判断。不能从同一答案推断知识相同 | 同单元按现有 0.85 筛选。每次实际只有 P1 一对。去掉指令中要求遍历多对和处理顺序的冗余表述，保留两侧定义、条件、教材和分侧引用校验。程序核对范围、内涵、特例三项能否同时成立，不推断传递关系 |
| ⑤ 运用任务去重 book_application_pair，25 | **保留，优先修正。** 同节、跨节分别取最近的一项。比较两边合格表现能否互换，不能沿用④的知识判据 | 已有两份定义、要求、可选方法与教材。缺少可供程序核实的要求去向。按[已确认的规则](#domain-same-task)归纳同目标任务的能力要求，逐条保留出处。存在包含关系时按[特例规则](#domain-special-task)判断 |
| ⑥ 知识理解任务生成 book_kc_understanding，1 | **保留归并后按单元处理。** ②定义知识，⑥把认识转为可观察的理解表现。程序负责一对一绑定 | 同批 6 个 KC 共用节点表。按当前 KC 的出处和条件取证。能用原例说明就不要求再造一般推导，不指定作图等答题形式。发现定义或证据不足时用已有 correction 说明，保留待补任务，不能改写 KC |
| ⑦ 预期运用知识 book_teaching_use，15 | **保留每个运用任务一次。** 51 个候选判断。按[两种依据](#domain-use)判断任务要求和教材对本任务或同类任务的示范，不推导学生必须先掌握什么 | 候选由共同意图、共同节点、每条意图语义前三名及直属解答命中取并集。只给候选 KC 编号、含义、条件等必要定义。可引用的教材原文与只供比较的候选分开，避免误引。见[第 46、55 步](#domain-context) |
| ⑧ 任务前置依赖 book_prerequisite，21 | **保留自动建议。** 171 个候选判断。判断教学步骤是否直接调用已有能力，不能将⑦的知识关联直接变成前置关系 | 同节、共同 KC 和语义前两名入围。补候选的必要适用条件、自主程度，去掉无关栏目。对实际调用的步骤单列当前要求编号，校验编号、步骤与正文出处。继续排除当前正在培养的步骤并隔离循环，保留管理员调整 |
| ⑨ 理解要求重叠检查 book_understanding_overlap，0 | **保留条件调用。** 运用任务确有理解专项，且共同意图或出处命中知识理解任务时才查。无候选直接保留 | 只传理解目标、带编号的理解要求和候选任务的能力要求。去掉整份任务、可选解法和无对应正文的节点编号。一个候选单独覆盖全部要求才可取消。部分覆盖、拼凑覆盖、判断失败均保留 |

<a id="domain-merge"></a>
### 15.3 先解决运用任务合并时丢要求的问题

**第 23 步，两个画图任务。** 第一节 n70 明确要求画、涂、用算式表示。复习 n22 给出表示一本书的线段，要求画一画、算一算。学生在给定线段上正确标出 3/5，再等分成 3 份，标出每天读 1/5，能够完成复习要求。只凭这份作答不能证明他还会按第一份草稿要求自行画图、涂色并列出对应算式。

模型给出「相同、无冲突」，但同一份说明又说反向作答不在对方考查范围。程序将 n28.task.A6 并入 n25.task.T2。保留了复习的两个来源节点，能力要求仍用第一节的两条，复习稿的线段标注替代方式没有随之写入。**可以合并教学目标，不代表任取一份草稿就能保留双方的合格表现。** 本次只把 conflict 从「无」改为「有」，[正式归并程序](../../../../src/m1/server/src/deermind/product/materials/extraction_merge.py#L132)保留 16 项而非 15 项。没有把改变后的候选送给原先的下游响应作质量判断。

<a id="domain-same-task"></a>
**同目标 Task 的能力要求合并（已确认）。** 先回到教材核实能力目标、适用范围和自主程度。三者相同才按本规则处理。汇集双方要求作为候选，再对照目标逐条处理，保留原要求编号与教材出处的对应关系。合并后的能力要求全部必备，整体评价。

| 双方要求的关系 | 合并方式 |
|---|---|
| 含义相同 | 去重，保留双方依据 |
| 一条完整包含另一条 | 保留有教材依据的完整表述，剔除仅来自单题的形式限制 |
| 同一能力的不同实现方式 | 提取共同必备表现，等价做法列为可选，不能要求学生全部使用 |
| 互补且各自都是目标所必需 | 两项均保留。若加入后改变能力目标，停止自动合并 |

**画图示例。** 若共同目标是用图表示平均分并计算结果，合并后要求学生正确表示整体与原分数所占部分、用图表示平均分过程及每份大小、正确算出每份占整体的几分之几且与图一致。自行绘图或利用给定图形、涂色或线段标注都可接受。只有列式本身是目标的必要表现时才要求列式。若教材专门培养从零建立图形模型的能力，给定底图降低了自主要求，应分别保留。此例说明判断方法，未直接裁定原稿第 23 步应合并。

**合并前双向检查。** 原本能证明同一能力的合理作答，合并后仍能通过吗？原本必须展示的能力，合并后仍然无法绕过吗？两问都能肯定回答才允许自动合并。任一不成立或无法确定，保留原项待核。程序检查编号与要求去向，语义判断用正反例验证。

<a id="domain-special-task"></a>
**特例与通用 Task 的取舍（已确认）。** 沿用[领域设计 A-20](../design/model/Domain_Model_Extraction.md#L974)。先确认核心能力相同，特例只限定了通用任务的适用情形。若差异在于自主程度、指定方法或必须交付的成果，不能仅凭一项要求较多就认定存在包含关系。

1. 教材是否专门讲解、示范或训练了该特例，使其具有独立教学价值？
2. 扩展到通用情形是否需要新的关键判断、操作或关系？应能举出学生已会特例、却因缺少该能力而无法完成通用任务的表现。

两项均成立才分别保留，通用任务的检测要覆盖新增表现。条件已查明且至少一项不成立时，只有通用任务能完整承接特例的必要要求、允许的做法和有效出处，才能合并。包含关系或依据不清、结论矛盾、无法完整承接时，保留双方交管理员核对。

**第一单元示例。** 在乘倒数法下，除以 2 和除以其他正整数仅更换数值时合并。第一节专门教授除以正整数，扩展到一般分数除法还要会处理 2/3 这类非单位分数的倒数，可分别保留。第 29 步「填比较符号」与「比较并说明理由」先查解释是否为独立必备表现，不能直接套用特例规则。

**实施差异。** [现行程序](../../../../src/m1/server/src/deermind/product/materials/extraction_merge.py#L94)仅在两项均为否时允许合并。第 29 步返回一否一是，程序保留双方。实施时覆盖两项判断的四种组合、证据不足和无法承接的反例，不能简单改成任一为否就合并。

<a id="domain-context"></a>
### 15.4 哪些材料要补，哪些可以去掉

<a id="domain-use"></a>
**预期运用知识（已确认）。** 依据[原有教学运用规则](../design/model/Domain_Model_Extraction.md#L521)，明确跨节示范的适用范围。满足以下任一条件即可关联 KC。

1. Task 的能力要求明确要求学生运用这项知识。
2. 教材为完成本任务或同类任务明确教授、示范或推荐过这种方法。当前任务和题目可以不点名。判断同类时，核对学生要完成的核心操作或判断是否相同，题中对象、数量关系是否符合该知识的适用条件。

只有数学上可行、算式相似或同单元出现，不建立关系。可关联多项，也可不关联。关联只说明教学时可预期采用这种方法，不把可选方法改为必做要求，不推断学生实际用了哪种方法、是否已掌握，也不自动建立前置依赖。

- **关联。** 第一单元第 4 页通过 4÷1/2＝4×2、4÷1/3＝4×3 归纳乘倒数法则。第 10 页复习要求计算 4÷1/4、6÷15/8，仍是求商，均符合通则。即使只要求填商，也可以关联乘倒数法则。
- **不关联。** 若任务要求根据除数与 1 的大小判断 4/5÷2 和 4/5 的大小，学生要判断商如何变化。即使也能先乘倒数求商再比较，前述求商示范本身不足以支持这项关联。

**建议在⑦原调用中提供证据。** 当前任务原文说明要做什么，同类示范原文说明教材教过什么。程序只补有针对性的原文并列明允许引用的节点，逐项校验引用。候选 KC 的出处编号只能用于查找原文。缺少支撑时保留缺口，不凭编号补建关系。

**先补齐当前题目的直接上下文。** [材料组装](../../../../src/m1/server/src/deermind/product/materials/extraction_merge.py#L41)按指定出处取正文，⑦⑧可补直属解答，反向取题干没有同样保证。第 47 步带了 n45、n46 两个身高小问和 parent 编号，却没有 n66 的「聪聪的身高是 150 cm」。已有其他求整体的例子，不能据此断言这一次判断错了。按小问或解法的直接父题是否在 nodes 或 context 中统计，4/15 次教学运用、4/21 次前置判断至少有一处缺父题。建议只补同题的公共条件、相关小问和确有必要的解法。上下文用于理解，只有标为本次证据的正文可作引用。无须补整节，更不能借邻题凑证据。

**两条待核对的原因不同。** 分别对第 46、55 步的原响应只改一个行为的出处，在内存中调用[正式关联逻辑](../../../../src/m1/server/src/deermind/product/materials/extraction_relations.py#L79)。两次都能使该条关系由待核对变为建立。程序接受只证明引用校验通过，不能证明关系一定正确。

| 原响应 | 改动和发现 | 建议 |
|---|---|---|
| 第 46 步，判断商的大小。A3 引用 n42 和 43，实际提供 n42、n43 | 仅把 43 写回 n43，待核对消失。节级已有[同一编号的处理](../../../../src/m1/server/src/deermind/product/materials/section_extraction.py#L73)，关系校验却按原串比较。替换这一处后，后续首次发生请求变化的是第 62 步前置判断 | 在本次冻结且允许引用的教材节点中统一核对数字别名。禁止猜测业务键或放宽范围。编号修正后重新计算受影响的请求，不套用旧响应 |
| 第 55 步，计算并填商。正文只有 n16，A3 另引 n19、n49、n50、n51、n79 | 额外编号全部来自候选 KC 的出处，未提供这些原文。实验删去这些编号会建立关联，但 n16 只要求填商，未明确使用哪种算法 | 不能直接删除越界编号后放行。对照验证仅给 n16 时不凭候选出处建立关联，补入第 4 页 n51 的法则示范正文并允许引用后可关联。另用判断商大小的任务验证不会误关联 |

**先去掉明确重复，再比较效果。** [生成任务描述](../../../../src/m1/server/src/deermind/product/materials/extraction.py#L68)已追加允许的做法，[传给模型](../../../../src/m1/server/src/deermind/product/materials/extraction_merge.py#L16)时又单列 alternatives。全部 15 次运用判断和 15 次针对运用任务的前置判断均出现相同文本。两类请求只传一份，保留正式任务描述。⑧同节背景共 73 个节点出现次数，其中 57 次是栏目，部分标题本身有设问。只去掉无实质内容的目录，保留有判断价值的条件与要求。⑦⑧共享取材逻辑，分别判断用到的知识和直接调用的已有能力，不把两个问题合并。

<a id="domain-boundary"></a>
### 15.5 提炼和评价的边界

**教学意图要保留方法差异。** 第 1 步的 I2 关联了 n3 和 n59，原文分别有按分数单位平均分和先把 4/5 化为 12/15 的示范。意图描述主要写图示和列式，理由只概括为两种思路。第 3 步看见了两种做法，仍以意图未明确且练习未指定为由不单列。这里有两层判断，[意图指令](../../../../src/m1/server/src/deermind/product/materials/prompts/book_section_intent/v1/instructions.md#L24)对独立使用要求另有依据，[运用任务指令](../../../../src/m1/server/src/deermind/product/materials/prompts/book_section_application/v1/instructions.md#L32)要求完整示范也进入候选。建议意图说清教了哪些方法、教材给到哪一步。运用任务按独立教学与评价价值决定去留。示范不等于每题必用，普通练习未点名也不能单独作为排除理由。沿用一项意图可支持多个候选，无须加中间对象。

**理解任务不能换掉原关系。** 第 5 步已把乘倒数法则与商的大小比较写进同一 KC，比较条件只排除了零，未明确正数范围。第 40 步又把一般式 a÷b 的图解写成按每份 1/b 去分、得到 a×b。以 4 张饼每 1/3 张一份为例，原式得 12 份，按错误说明变成每 3 张一份，得到 4/3。原稿确有这项错位，[后续人工修订](Stage2_Implementation.md#L102)已改。建议②按结论分别写明条件，⑥用引用原例检查对象、每份量和结果能否对应。采用图示帮助核查，不能把示范强加为学生唯一答法。无需重启独立的 KC、Task 全量内容复核。

**理解专项只在有充分依据时取消。** 本次 16 个运用任务候选均未设置理解专项，不能据此判定⑨多余。用[已有测试样本](../../../../src/m1/server/tests/test_extraction_pipeline.py#L313)构造对照，返回空 checks 时保留理解专项。填写全部覆盖、未覆盖为空，却在理由中写「仍要求额外解释」时，程序仍会取消。当前[程序](../../../../src/m1/server/src/deermind/product/materials/extraction_relations.py#L241)只核对候选集合、某一行是否全覆盖和理由非空。建议逐条说明哪条候选要求作证，程序检查对应编号及覆盖完整性，不解析自由文字猜结论。语义用反例验收。缺少响应时提炼仍请求此步，不能把空 checks 的回放当作已验证故障恢复。按[既有非阻断设计](../engineering/implementation/Domain_Model_Extraction_Implementation.md#L105)补验预算耗尽、请求失败仍保留原专项并可冻结草稿。

<a id="domain-adoption"></a>
### 15.6 优先级、验证与交接

1. **优先处理能改变教材依据或任务定义的问题。** 用第 23、29 步对照要求承接和特例分留，第 46、47、55 步分别验证编号等价、补齐父题、禁止借用候选出处。回归正反例包括双向同义、只换数据、可选方法不能变必做、缺证和跨题引用。逐条还原被合并要求的去向，任何重要要求无故消失都不能采用。
2. **再验证模型判断。** 第 1、3 步先固定意图测试运用任务，再只改意图比较下游。第 5、40 步分别固定原文和 KC 测适用条件与图解。第 72 步「计算后观察」与第 74 步「采用乘倒数完成混合计算」检验是否把可选路径当成必要前置，不能仅按原稿连边作标准答案。⑨用单项全覆盖、部分覆盖、多个候选拼凑、矛盾及失败样本验证。第一单元缺真实触发时如实标明。
3. **最后精简。** 先去重复文本，后单测缩短必要性说明与未达标例。两者虽未进入正式任务字段，仍可能帮助自检。保留原推理要求及可追溯的取舍理由，按[采用条件](#acceptance)比较业务结果、输入输出 Token 与耗时。不要为减少次数直接把不同候选混判，暂不调近邻阈值、不增加全量复核调用。
4. **实施时验证整条流程。** Prompt Lab 首次请求变化即停止套用后续旧响应。按变化范围重算候选、理解任务、关系和待办。K3s 核对管理员能看到具体争议与出处、人工修订后重新校验、无环和可发布性、基准题读取最终能力要求。此轮仅评审。

**本批交接。** [同目标 Task 的能力要求合并](#domain-same-task)、[特例取舍](#domain-special-task)和[预期运用知识](#domain-use)已确认。暂无其他需要产品决策的关键问题。补齐父题与同类示范、校验出处、精简重复材料及理解专项异常处理交阶段 3 工程设计。其余 15 个用途见[资料与辅助分析](#stage2-materials)。

<a id="stage2-materials"></a>
## 16. 阶段 2 第八批 · 资料与辅助分析（全部退出已确认）

**已确认，15 个用途全部退出 M1 正式业务流程。** 包括仍有独立 API 的资料内容提取和领域资料分析、旧静态配题 2 项、旧评价草稿 1 项、旧提炼 10 项。取消这套资料入库流程，不影响现行教材解析、教材原题入库、领域模型提炼及课程题库。历史读取、已受理作业与新请求分开处理。

<a id="materials-evidence"></a>
### 16.1 怎么判断还在用

按管理端实际页面、API 受理、Worker 执行、结果采用四处追踪，再用原 K3s 的记录反查。依据为 main `89b9b7e` 和 2027-01-01 03:13 UTC 起的只读统计。仅查聚合值，未发起生成、重试或回放。

| 核查 | 发现 | 判断边界 |
|---|---|---|
| 当前测试库 | [原环境](../../../../src/m1/deploy/environments/local-wsl/application.values.yaml#L14)保留的 ai.ai_calls 覆盖 2026-12-22 至 12-31 UTC，共 553 条、29 个用途。按本批 15 个用途分别计数，逻辑调用与按 call_id 关联的 ai.model_requests 都是 0 | 不能据此推断从未使用。另有[早期单元提炼实测记录](../../../../src/m1/deploy/environments/local-wsl/evidence/fraction-chapter/prompt-governance.md#L76) |
| 作业与调用对照 | product.material_turn 仅 2 条，建树 1 次、按节提炼 1 次。book_section_intent、book_section_kc、book_section_application 各有 4 次调用。product.item_match_job 为 0 条 | 现有第一单元走按节提炼。当前管理端[生成入口](../../../../src/m1/clients/src/admin/features/materials/EditionWorkspace.vue#L426)仅发 tree 或 extract，后者不调用 material_extraction |
| 配置与执行对照 | ai.model_settings.routes 包含本批全部 15 个用途。209 份 ai.execution_configs 中有 76 份同时绑定了全部 13 个历史用途和资料提取，涵盖 38 次基准题建设、36 次原题解析和 2 次教材助手作业。领域资料分析单独配置，命中 0 份 | 按 config.purpose_bindings 的键计数，每份上述作业有 36 个用途。[教材共用配置](../../../../src/m1/server/src/deermind/bootstrap/material_operation.py#L159)连同旧用途一起冻结。去掉 13 项可减少配置冗余，不能将其折算成节省的模型调用或 Token |

<a id="materials-fifteen"></a>
### 16.2 逐项去向

[逐项指令、版本及输出合同](M1_Prompt_Inventory.md#materials)与下表同序。现状列记录本次查到的可达性，退出决定已确认，具体实施方式待工程设计。保留历史追溯包括当时的指令、合同、配置、输入引用及已存结果，历史作业能否重新执行需另验。

| 用途 | 当前入口与结果 | 退出范围与注意事项 |
|---|---|---|
| ① material_extraction v7 | **辅助 API 可达。** [教材消息](../../../../src/m1/server/src/deermind/entrypoints/api/materials.py#L290)允许[省略版本作业](../../../../src/m1/server/src/deermind/product/public/material_assistant.py#L40)。有合法页范围时分批读图，产生资料候选、局部修订或待补页结果 | 退出旧资料提案、批次修正与定点修正。保留现行按版本建树和按原题解析 |
| ② domain_intake_analysis v6 | **辅助 API 可达。** [提取定义与归类检查](../../../../src/m1/server/src/deermind/entrypoints/api/domain.py#L267)分别使用 extract、compare。手工实例也可走归类检查。保存定义提案或检查凭据 | 提取、归类两个动作全部退出。旧实例归类与课程题库手工录题分开处理 |
| ③ book_item_match v5 | **旧静态配题。** 旧作业按题内作答单元和任务批次初筛，返回可能满足的要求编号。未找到当前生产入口 | 从新配置退出。命中一项要求只表示有练习价值，不能用于正式检测资格。现行选题无需写回这套长期配题关系 |
| ④ book_item_match_check v6 | **依赖③。** [旧 v3 作业](../../../../src/m1/server/src/deermind/bootstrap/material_operation.py#L374)只复核初筛得到的目标，[每批至多 3 项](../../../../src/m1/server/src/deermind/bootstrap/item_match_operation.py#L88)，无目标不调。更早分支另有复用初筛指令的复核 | 与③一并退出。保留历史分支差异，不把两轮挤成一个调用，也不移植为临时题复核 |
| ⑤ book_assessment v8 | **新建已停用。** [新 assess 请求](../../../../src/m1/server/src/deermind/product/materials/assistant.py#L379)返回 409。当前在[发布领域模型时](../../../../src/m1/server/src/deermind/product/materials/editions.py#L729)发布配套评价 | 退出新配置。保留拒绝提示与旧结果读取。可删除拒绝之后仅供新建 assess 的准备分支，不删除当前评价派生、判题或掌握度更新 |
| ⑥ book_teaching v14 | **旧分章。** 缺少按节和旧单元标记时，旧提炼按章节批次结合前批结果输出知识与任务 | 停止新作业绑定。禁止在现行提炼失败时回退到该路径，避免同一版本混用两种任务定义 |
| ⑦ book_unit_evidence v2 | **旧单元。** 分片提取 observations，送旧提纲或草稿 | 随旧流程退出。现行按节直接识别教学意图与节点，不再增设一次取证 |
| ⑧ book_unit_outline v5 | **旧单元可选。** 将取证整理成 aims，约束后续草稿 | 随旧流程退出。已取消 Aim，不把它并入现行意图识别或强制一项目标对应一个任务 |
| ⑨ book_unit_draft v12 | **旧单元。** 依据原文、取证或提纲生成整单元 KC 与任务草稿 | 随旧流程退出。由按节独立提炼及后续关联承担，避免同时维护两套草稿 |
| ⑩ book_unit_review v7 | **旧单元常规复核。** 复核草稿，修订时交付完整结果 | 与⑪同属一个旧复核位置。保留完整结果的历史读取，不增加现行全量复核 |
| ⑪ book_unit_amend v9 | **旧单元紧凑修订。** [按标记替代⑩](../../../../src/m1/server/src/deermind/bootstrap/book_operation.py#L529)，仅交付差异，由程序还原 | 与⑩一起退出。完整稿与差异稿的还原规则不同，不能合并历史合同 |
| ⑫ book_kc_catalog v8 | **旧知识准入。** [生成对照目录](../../../../src/m1/server/src/deermind/bootstrap/book_operation.py#L572)，提供疑似背景知识与近邻候选 | 随旧准入退出。现行 KC 去重比较已提炼的候选，无须再生成一套旧目录 |
| ⑬ book_kc_judge v7 | **旧知识准入。** [两轮判断](../../../../src/m1/server/src/deermind/bootstrap/book_operation.py#L697)，交程序计算保留集 | 随旧准入退出。不要把准入裁决塞入现行 KC 两两去重。可复用错误样例做离线回归 |
| ⑭ book_task_judge v11 | **旧任务准入。** [启用时两轮检查](../../../../src/m1/server/src/deermind/bootstrap/book_operation.py#L619)，生成核对项，不直接改任务定义 | 随旧准入退出。保留已生成的核对记录。现行合并是否丢要求按[第七批规则](#domain-same-task)验证 |
| ⑮ book_unit_coverage v6 | **旧覆盖检查。** 取旧提纲、草稿和裁决后的结果找遗漏。[草稿无法组装时直接收尾](../../../../src/m1/server/src/deermind/bootstrap/book_operation.py#L623) | 随旧流程退出。保留已有问题及样例，不为没有 Aim 的现行流程重建旧提纲 |

**两处容易误判的入口。**

- 管理端仍有 MaterialAssistantPanel、DomainIntakeItems、DomainInstances、ClaimWorkspace 等组件文件，检索当前客户端未找到将这些页面挂入使用路径的引用。①②仍有[路由](../../../../src/m1/server/src/deermind/entrypoints/api/app.py#L295)、[执行登记](../../../../src/m1/server/src/deermind/entrypoints/worker/main.py#L132)和[活动实现](../../../../src/m1/server/src/deermind/entrypoints/worker/main.py#L192)。退出依据是旧建模流程已不再采用。接口仍可达，实施时须明确停止受理。
- ③④虽有[作业类](../../../../src/m1/server/src/deermind/product/materials/matching_jobs.py#L82)和[执行分支](../../../../src/m1/server/src/deermind/bootstrap/material_operation.py#L270)，但未找到当前 API 创建这类作业，[教材作业登记](../../../../src/m1/server/src/deermind/product/materials/assistant.py#L102)和[活动列表](../../../../src/m1/server/src/deermind/bootstrap/material_operation.py#L1214)均未接入。⑥至⑮则由[受理时固定的标记](../../../../src/m1/server/src/deermind/product/materials/assistant.py#L484)排除。新 extract 一律先走[按节提炼](../../../../src/m1/server/src/deermind/bootstrap/book_operation.py#L810)，不会进入后面的两条旧路。

<a id="materials-adoption"></a>
### 16.3 退出范围与实施验收

**以下记录阶段 2 的实施前依赖与建议。** 当前入口及验证见[阶段 4.5 交付](../engineering/implementation/Prompt_Architecture_Implementation.md#phase45)。 ①②有独立入口，但它们服务的是旧资料入库流程。以 4/5÷3 为例，旧流程可把原题和书上示范解法分别送入库，再从单题提出任务或方法定义、核对归属。当前先还原教材内容，按教学意图提炼 KC 与 Task，教材原题另入课程题库。没有必要继续维护两套写入路径。将来若要指定页码重新解析，可在现行教材流程内评估。

| 需要切断的入口 | 必须保留的能力 | 验收反例 |
|---|---|---|
| ① 无版本作业的资料对话、旧候选整批与定点修正 | [同一消息入口](../../../../src/m1/server/src/deermind/product/materials/assistant.py#L377)的新建内容树 tree、按节提炼 extract 及在途作业。按原请求号重放已受理结果 | 不带 edition_job 的新请求不得再创建资料候选，也不能默认改成整本解析。正常建树、发布、原题入库及提炼可继续 |
| ② 从单题提定义、旧题及解法归类、旧手工实例分类 | 保留旧记录查询与现行课程题库手工录题。核对[旧入库确认](../../../../src/m1/server/src/deermind/spaces/domain/intake_processing.py#L165)及[旧实例写入](../../../../src/m1/server/src/deermind/spaces/domain/instance_management.py#L66)的依赖 | 不能留下必须先取得新分类凭据才能完成的孤立写入口，也不能跳过原校验直接写入。旧待办按既有状态核实后处理，不自动批准或清空 |
| ③至⑮ 静态配题、独立评价草稿、分章和整单元旧提炼 | 现行选题、领域模型发布派生评价、按节提炼与[失败恢复](../../../../src/m1/server/src/deermind/product/materials/assistant.py#L1134) | 新请求和失败重试均不回落旧路。旧 assess 仍拒绝新建。现行任务定义和已发布评价不变 |

**先解除依赖，再移出配置。** 共用配置、读取和回放要分别核对。

1. [教材配置](../../../../src/m1/server/src/deermind/bootstrap/material_operation.py#L159)以 material_extraction 为模板，[供题配置](../../../../src/m1/server/src/deermind/bootstrap/supply_operation.py#L72)也从中取默认模型。先让两者直接取得原有连接、预算和默认配置，检查实际选模不变。不能把仍含九个现行提炼用途的 _UNIT_PURPOSES 整组删掉。[现行节点编号](../../../../src/m1/server/src/deermind/product/materials/section_extraction.py#L12)和[读取任务](../../../../src/m1/server/src/deermind/product/materials/editions.py#L165)仍使用旧模块中的函数。
2. 从管理员目录和新受理配置移出整个 materials 场景的 6 步、15 个用途。该场景的键与教材解析页面、教材消息接口、教材代码包分别核对。按[存量样本](#materials-evidence)，教材共用配置每份 36 项中有 14 项属于本批，另 1 项是独立配置，不能按每份减 15 计算。对照建树、按节提炼、原题入库、基准题和补题。
3. 只清理当前已失效的场景和步骤分配。原环境仅有 global，须另构造显式分配样例。[配置校验](../../../../src/m1/server/src/deermind/bootstrap/model_catalog.py#L189)拒绝未知键，[启动逻辑](../../../../src/m1/server/src/deermind/bootstrap/model_management.py#L66)也不会因目录有变化就自动刷新所有旧路由。保留未受影响的分配及历史修订，检查新建、保存、恢复和回退。新请求不得绑定退出用途，旧请求按已受理版本处理。
4. 保留[按版本读取](../../../../src/m1/server/src/deermind/foundation/ai/prompts.py#L36)所需的来源、片段、合同与历史配置。核对 [Worker](../../../../src/m1/server/src/deermind/entrypoints/worker/main.py#L192)、[旧版执行器](../../../../src/m1/server/src/deermind/bootstrap/material_operation.py#L1171)与 [Lab 枚举](../../../../src/m1/quality/prompt_lab/runner.py#L69)。历史可读不要求旧用途继续可选。退出验证以拒绝新调用、现行流程可用和历史可读为准，不为旧用途补跑模型，不删历史数据。

<a id="stage2-review"></a>
## 17. 阶段 2 整体复查（已通过）

**八批共 47 个用途均有去向，未发现需要重新决定的业务规则。** 第八批退出已在 4.5 实施。以下是跨批核对后的工程建议。最容易出错的地方是同一入口承担多项职责、不同步骤分别判断同一题，以及上游已经结束而下游还在等待。

### 17.1 清单与配置核算

核对[用途清单](M1_Prompt_Inventory.md#disposition)中每个名称及版本恰好出现一次。按[配置目录](../../../../src/m1/server/src/deermind/bootstrap/model_catalog.py#L36)静态计算，剔除 materials 和 student.verify、student.follow，再逐项对照剩余用途。下表描述已确认决定落地后的预期，保留阶段 0 的原始计数作为基线。

| 口径 | 当前 | 按已确认决定推算 |
|---|---:|---:|
| 后台场景 / 步骤 | 9 / 42 | 8 / 34。第八批减 6 步，第一批减 2 步 |
| 调用路由键 / 可路由的不同用途 | 51 / 46 | 34 / 31。教学检查、评价跟进共用 student_conversation，去掉两条调用仍保留该用途 |
| 要求图片能力的配置步骤 | 16 | 15。仅移出旧资料提取这一个图像步骤 |
| 盘点范围 | 47 | 31 个现行用途 + 15 个退出用途 + 1 个已停用的 interpret_submission。原页初读仍计入现行，实验结果出来前不扣减 |

Lab 当前可直接读指令的 35 个用途有 13 个属于本次退出范围。剩余 22 个对应现行用途，另 9 个需按实际请求构造或走集成验证。数量不能代替模型质量、费用或业务验收结果。

<a id="stage2-joints"></a>
### 17.2 五处必须一起验的衔接

| 交界 | 遗漏或冲突 | 最小处理与验收 |
|---|---|---|
| ① 旧资料退出与现行入口（第八批连到第二、三、五、六、七批） | 删除默认用途会连带影响建树、基准题和补题。只删除配置目录又会留下旧绑定和无法完成的写入口 | 按[第 16.3 节](#materials-adoption)解除依赖。与第一批两个失效步骤一起检查配置升级。旧入库请求不得启动模型，教材发布、手工录题、提炼、供题仍可用 |
| ② 教材解析、原题入库与教学意图（第六、五、七批） | [发布时已生成待核验题](../../../../src/m1/server/src/deermind/spaces/domain/item_bank/service.py#L521)，[解析结束](../../../../src/m1/server/src/deermind/bootstrap/question_operation.py#L78)仍按保存题卡收尾。只让模型返回「仅供讲解」，可能留下永远待核验的空题 | 第 11 题只交流时，内容树和教学依据保留，题库不供选、无悬空待办，重复同步不重建。第 27 题保留计算。图不清或要求不明仍待核对，不能误作纯讲解。教材图已核对也不等于学生题卡有图且未泄题 |
| ③ Task 合并、基准题与正式检测（第七、二、三批） | 直接采用基准题时跳过补题复核。若只修改 check_supply，同一能力可能出现两套合格条件。[现有检查](../../../../src/m1/server/src/deermind/spaces/domain/supply_generation.py#L226)仍强制 rubric_keys | 固定同版 Task 和本次评价方面，按[整题逐项规则](#supply-whole)检查直用基准、复用生成题、临时补题。直用沿用建题审核证据，不增加临场复核。合并后必备要求均须覆盖，可选方法不升格。保留逐问判据和作答键，练习仍可只练一步 |
| ④ 盲解中止与结果保存（第二、三、四批） | 三条流程都可能合法跳过复核。统一写「失败」会混淆题目问题和技术故障，要求必有复核回执则无法收尾 | 同一缺底图样例分别验证[基准题转人工](#anchors-solve)、[新生成临时题仅淘汰当题](#supply-failure)、[错题保留并提示补图](#notebook-solve)。均不得伪造复核结果。自绘题可继续，模型超时沿用技术失败处理。重复投递不产生第二次写入 |
| ⑤ 检测作答、讲评与评价查询（第一、三、四批） | [检测上下文](../../../../src/m1/server/src/deermind/spaces/interaction/student_context.py#L134)即便当前轮已关也可能仍走检测消息。只去掉独立跟进会导致学生留在结果页时问不到评价。取消外援判读还涉及[反馈接收](../../../../src/m1/server/src/deermind/spaces/interaction/answer_feedback.py#L156)与[评价资格](../../../../src/m1/server/src/deermind/spaces/evaluation/interpretation.py#L393) | 同一句「这次怎么样」依次测作答中、单轮结束但整场未结束、整场结束尚未发布、已发布。只在整场结束后开放本次评价查询，不串用上次结果。求助后关轮辅导保留。只改外援自述不改资格，系统实际帮助仍生效。练习及错题重做不触发正式评价 |

### 17.3 可以省掉的工作

- **退出项只做退出验证。** 不为 15 个退出用途拆片、调优或补齐付费实验。历史兼容只覆盖真实受影响的读取、在途和回退路径。
- **同一条规则只维护一次。** 复用学生可见题面、题号和作答键检查。按实际用途决定是否允许缺项、转人工或终止。只共享语义完全相同的片段，不为三条盲解流程另建统一审核服务。
- **不为每个用途做一轮全流程。** 先离线核对必要输入、越权材料、错误回执和跳过分支。按[三个代表场景](#plan)验证对照方法，再对实际改变的模型请求逐项做不劣化对照。跨批复用同一组第一单元素材，输入已改变的下游不得套用旧响应。

**阶段 2 已通过。** [原页初读](#pages-adoption)仍保留，是否取消由后续实验决定。D02、D04 继续暂停。

<a id="stage3"></a>
## 18. 阶段 3 工程设计与验证准备（3A、3B 已通过）

[工程设计](../engineering/implementation/Prompt_Architecture_Implementation.md#implementation)承接本节前的五处跨批衔接。[离线基线](../engineering/implementation/Prompt_Architecture_Implementation.md#baseline)核对现行配置、学生判题预览、基准题角色与寄语。3A 时服务端 504 项测试通过，曾复现指定旧版的合同错配和省略角色时的选片错配。3B 在固定绑定对照中拦截这两类错误。

3B 已补齐[三项验证能力](../engineering/implementation/Prompt_Architecture_Implementation.md#lab)，用第一节新样本按[用例](../engineering/implementation/Prompt_Architecture_Implementation.md#cases)复验三个代表场景，达到[阶段 3 出口](../engineering/implementation/Prompt_Architecture_Implementation.md#gate)才启动[分批改造](../engineering/implementation/Prompt_Architecture_Implementation.md#delivery)。本次只进行了工具开发、共用入口等价调整和离线验证。

<a id="shared-call"></a>
### 18.1 正式系统与 Prompt Lab 共用模型调用实现（3B 代表路径已接入，待分批推广）

正式系统从获准访问的业务状态取得事实，Lab 从冻结样本取得相同结构的事实。两者共用从业务材料准备、分支选片、指令展开、请求构建、调用前检查、模型执行到输出解析、校验和返回候选的完整实现。正式系统负责推进工作流与持久化，Lab 记录候选、拟采用结果和差异，不写正式业务。沿用现有 Purpose 和 AI 底座，不新增独立服务。

同一业务材料、受理版本、授权和有效配置应产生等价请求，相同模型返回应得到相同校验结论。实验可显式替换 Prompt、模型、思考设置、输入或模拟返回，其余条件固定。工具响应可按已授权的查询回放，无法还原的交互转现有 K3s 验证。详见[工程边界](../engineering/implementation/Prompt_Architecture_Implementation.md#shared-call)和[复验要求](../engineering/implementation/Prompt_Architecture_Implementation.md#lab)。

<a id="first-parse"></a>
### 18.2 首次解析时校验模型输出（学生链路已接入，其他批次按计划推进）

1. **始终必填。** 在输出结构中声明必填，不设默认值。允许明确返回 null、空列表或空对象时仍须提供该字段，允许哪些空值由本用途规定。
2. **仅特定场景必填。** 首次解析后、序列化前，按本次调用的实际职责和输入检查模型显式提供的字段。普通对话可省略逐项判题结果，有待判项的作答反馈必须明确返回并覆盖全部待判项。
3. **真正可选。** 只有遗漏不改变业务含义的字段才允许直接采用默认值。

正式系统与 Prompt Lab 共用[首次校验实现](../engineering/implementation/Prompt_Architecture_Implementation.md#first-parse)。不另建校验框架，不增加模型复核调用。失败按[既有处理规则](#failure-handling)分流。旧版候选不能从补值后的记录反推原响应是否漏填。

<a id="branch-finish"></a>
### 18.3 取消或跳过模型调用后的业务收尾（4.1–4.4 已实施）

1. 由业务程序依据当前状态和已有结果决定继续、跳过或结束，不增加模型判断或统一流程引擎。
2. 每条合法分支都要能结束。按规则跳过的步骤保留依据，不索要或伪造没有执行的回执。应执行却漏掉的步骤不能当作合法跳过。业务处理结束不代表题目通过。
3. 区分有效业务结论与技术故障。题目确实缺图而无法作答可以正常分流。取图失败、模型超时、程序异常按[故障规则](#failure-handling)处理，不据此淘汰、判错或评价。

同一缺底图问题在[基准题](#anchors-solve)转人工、[临时题](#supply-failure)淘汰当题、[错题重做](#notebook-solve)保留原题并提示补图。教材仅供讲解时不生成空题。撤销教学规则复核后，原回复仍经程序校验再提交。撤销独立评价跟进后，当前交互按正常路径结束，评价计算和发布继续，后续查询按[评价查询边界](#mastery-input)和[检测定位规则](#detection-reference)处理。具体提交与验收见[工程设计](../engineering/implementation/Prompt_Architecture_Implementation.md#branch-finish)。

<a id="detection-reference"></a>
### 18.4 正常对话中定位「这次检测」「上次检测」（4.1 已接入）

AI 教师在正常对话中识别学生问的是哪一次。程序用当前交互中明确关联的检测活动确定参照，按同一学习空间、同一采用版本内的检测完成顺序查询。整场检测只算一次，中断的检测不参与排序。

| 提问时的上下文 | 这次检测 | 上次检测 |
|---|---|---|
| 刚完成 B，或当前明确在讨论 B 的结果 | B | B 之前完成的 A |
| 正在回顾更早的 A，即使后来完成了 B | A | A 之前完成的一次 |
| 新的自由交谈，没有明确参照 | 先请学生确认 | 最近完成的一次 |

缺少更早记录就说明没有更早的检测。指向有歧义时先澄清。检测作答中不开放评价查询。先确定整场，再查该场已发布的事实，结果未齐时说明进度，不能拿上一场补缺。沿用[正常对话工具](#mastery-input)，不增设定位模型调用或独立跟进消息。见[工程约定与反例](../engineering/implementation/Prompt_Architecture_Implementation.md#detection-reference)。

<a id="whole-question-evaluation"></a>
### 18.5 追加决定 · 取消要求与小问的映射后如何评价（4.2 已实施）

**题目是否适合检测，在发题前确认一次。学生是否通过，在交卷后依据实际作答判定。** 两个结论分开保存和使用。

1. **出题复核。** 对需要复核的正式检测题，模型按[整题逐项复核规则](#supply-whole)核对全部要求。程序检查要求是否逐项齐全、每项是否必须完成且判据无法绕过、整题是否没有额外强制要求。取消要求与小问的显式映射，保留可核实的题面依据。
2. **学生判题。** 各问仍有自己的作答项、答案和判据。沿用程序判题与模型语义判题的分工，按作答项归入对应小问。
3. **能力评价。** 程序核实本题的复核凭据和评价资格，按原规则汇总小问结果。复核通过只说明题目可用于本次检测，不能据此判学生通过。不再调用模型分析能力要求与小问的关系。练习不参与评价。

例如要求画图并计算，题面要求画图但判据只看数值，发题前就应拒绝。若题目合格，学生在同一小问内只算对数值、漏画图，则该问未通过。见[工程交接与验收](../engineering/implementation/Prompt_Architecture_Implementation.md#whole-question-evaluation)。

<a id="review-trace"></a>
### 18.6 阶段 3 工程评审逐项回溯（3A 已通过）

依据本次对话中针对工程设计 v0.1 的原评审，按原顺序保留 5 项关键问题、4 项补充问题、3 项简化建议。与[阶段 0 的九项意见](#review)分开登记。此前讨论顺序中的第五项是[整题复核与评价](#whole-question-evaluation)，作为追加决定保留。原第 05 项「验证预算」恢复单列，原 480 次、120 元估计作废。

下表的“原状”指修订前的设计。每行已有处理方案和可查的验收位置，均未据此判定代码通过。后续在同一行追加批次、证据及采用或退回结论。意见号只用于查阅。

| 原意见 | 原状与本次处理 | 实施批次和验收依据 |
|---|---|---|
| 01 共用调用路径 | 已定。正式取数与 Lab 冻结输入分开，材料准备至候选共用，提交分开 | 3B → 4.1，[调用边界](../engineering/implementation/Prompt_Architecture_Implementation.md#shared-call)，T1–T3 对照图、工具和候选 |
| 02 首次解析丢字段来源 | 已定。结构必填优先，场景必填在首次序列化前检查，补充执行位置与旧版边界 | 3B → 4.1，[首次解析](../engineering/implementation/Prompt_Architecture_Implementation.md#first-parse)，T3、S2 对照遗漏、空值和错键 |
| 03 取消调用后无法收尾 | 已定。区分合法跳过、缺回执和故障，保留原题号 | 4.1–4.4，[提交条件](../engineering/implementation/Prompt_Architecture_Implementation.md#branch-finish)，S1–S3、A2、Q2、N2、I1，K1–K4 |
| 04 查不到整场评价 | 已有场次规则。补逐题状态来源、失败与未发布的区分、目录外能力和变化 | 4.1，[评价查询](../engineering/implementation/Prompt_Architecture_Implementation.md#detection-reference)，S3、K1 |
| 05 验证预算缺乏依据 | 原估算不足。以受影响请求和可复用证据重算，缺价格或未授权只做离线工作 | 3B 冻结，4–5 按批复算，[历史数量与试算](../engineering/implementation/Prompt_Architecture_Implementation.md#workload) |
| 06 多层重试和修正叠加 | 原有上限。补谁重发、谁修正、跨键与恢复时如何扣次数 | 3B 反例 → 4.1、4.2，[次数与恢复](../engineering/implementation/Prompt_Architecture_Implementation.md#attempt-control)，R1–R4、K5 |
| 07 删除路由后仍能调用 | 原有配置切换。补默认绑定反例、业务入口和受理版本双重限制 | 4.1、4.5，[退出与恢复](../engineering/implementation/Prompt_Architecture_Implementation.md#cutover)，X1、K5 |
| 08 图片未完整参与调用身份 | 旧设计只比实验请求。补首次准备、复用前和正式外发前的一致性检查 | 3B → 4.1，[图片与候选](../engineering/implementation/Prompt_Architecture_Implementation.md#media-identity)，M1–M3、T2、K1–K5 |
| 09 结果缺统一判法 | 原有底线。补合理差异、旧错、新错、存疑和缺证的逐例处理 | 3B 预登记，4–5 [逐例裁决](../engineering/implementation/Prompt_Architecture_Implementation.md#verdict) |
| 10 简化用途接入 | 采纳。四项职责按需实现，允许沿用默认值和既有函数 | 3B、4.1，[简单用途](../engineering/implementation/Prompt_Architecture_Implementation.md#shared-call)，G1 不增拆分和调用 |
| 11 限制 Lab 职责 | 采纳。Lab 比请求、输出和拟采用结果，真实权限、事务、并发及恢复留给原 K3s | 3B、5，[验证分工](../engineering/implementation/Prompt_Architecture_Implementation.md#lab)，T1–T3 → K1–K5 |
| 12 分开改架构和行为 | 采纳。每批先验证等价，再验证预先声明的行为变化，保留各自回退点 | 4.1–4.5，[分批交付](../engineering/implementation/Prompt_Architecture_Implementation.md#delivery) |
| 追加决定 · 整题评价 | 已确认。整题逐项复核，按作答项判题，程序汇总，不增加二次模型评价 | 4.2，[题目交接](../engineering/implementation/Prompt_Architecture_Implementation.md#whole-question-evaluation)，Q1、K2 |

**复查范围。** [47 个用途与用例](M1_Prompt_Inventory.md#test-map)逐项对照，不另起一套实验。已补齐上轮追问的次数、用途覆盖、评价状态和配置回退。3A 评审已通过，3B 的[工具结果](../engineering/implementation/Prompt_Architecture_Implementation.md#offline-results)单独评审，未授权付费或切换。

<a id="section-run"></a>
### 18.7 本轮范围调整 · 旧数据单独备份，新数据仅用第一节

**只用第一单元第一节《分数除法（一）》书页 2–3 进行这轮优化。** 覆盖全部用途的工程检查范围不缩减，实际建课、调用和端到端验证限于本节。本节以外的例子及阶段 0–2 的回放记录只保留为历史问题说明。本节没有的场景用本节材料构造程序反例，无法验证的部分单列。不得用旧结果替代或推断其他章节也通过。

- **设计期。** 不动原环境。3B 只做离线验证，不消耗模型费用。
- **实施期。** 先在重置范围外核验本节原图并单独备份旧数据，再清空原 K3s 的 M1 测试业务数据。只重建运行必需的测试身份和配置，其他业务对象从第一节重新产生。旧数据不回灌、不参与模型输入、检索、验收或回退。详见[重置与验空](../engineering/implementation/Prompt_Architecture_Implementation.md#cutover)。
- **对照期。** 现行实现与候选使用同一份新样本。本轮只为实际改变的请求做必要对照，先离线后按[清单试算](../engineering/implementation/Prompt_Architecture_Implementation.md#workload)申请开销。初读去留不因两页通过而切换。未另行决定前不扩展至其余章节。

### 18.8 阶段 3B 交付

已用第一节新样本打通正式函数至 SDK 的离线对照，能定位选片、输出合同、授权、图片及思考档差异，并在候选首次导出前检查字段和业务接收条件。详见[执行记录、未覆盖项与交接](../engineering/implementation/Prompt_Architecture_Implementation.md#offline-results)。复现旧问题不等于正式修复，3A 的分批顺序和付费授权范围不变。

### 18.9 阶段 4.1 交付

原 K3s 第 426 版部署完成。旧数据备份并验证恢复后清空，仅重建第一节，发布 2 个 KC、5 个 Task 和 15 道基准题。4 组 Flash 新旧对照结论一致。检测、跳过、历史场次追问及重交核对通过。共调用 160/160 次，估算 2.29/30 元。未取得切换前同空间端到端对照，未在原环境注入故障，K1 和 K5 未全面签收。 详见[实施和验收证据](../engineering/implementation/Prompt_Architecture_Implementation.md#phase41)。本次授权只覆盖 4.1，保留 5 项任务，不补跑其他节。

### 18.10 阶段 4.2 交付

4.1 已通过。基准题受阻保留原卡转审核，临时题受阻按原题号淘汰，其余题继续。正式检测逐条核对整题要求，评价消费本次题版的复核结果。练习不签发评价证据。42 组离线对照覆盖调用与分支，第一节同一任务的 6 组 Flash 对照共 13 次。两侧独立命题均提示倒数法则，样本不入库，不据此宣称命题质量达标。见[验证结果及未验范围](../engineering/implementation/Prompt_Architecture_Implementation.md#phase42)。

### 18.11 阶段 4.3 交付

第 12 节为改造前审视记录。当前错题识别、求解与核验均为 v2。纯改字不重裁，补拍定位不清保留原稿，单题异常不吞掉其他题。无参考答案仍可求解，明确受阻跳过核验，保留原题并提示补拍。未经逐问核验的候选不能用于重做。技术失败允许重试，已核验判据可复用。

第一节 49 组离线对照通过。8 次 Flash 实测中，v2 初稿漏一题、出现错误等式，修订后本样本通过。新旧核验都正确拒绝错误结果，但附带一条错误的画法解释。见[成本、反例与 K3s 验证边界](../engineering/implementation/Prompt_Architecture_Implementation.md#phase43)。4.3 已通过。

### 18.12 阶段 4.4 交付

原页按图隔离识别异常，校对结果传给续页。教材原题区分讲解材料和可作答题，重要差异提示核对。领域模型强化合并依据、示范引用和理解重叠检查。初读未取消。节级提炼候选把平均份数条件扩大到非零整数，未切换正式 v1。

第一节只用 Flash，39 次计入预算，含未结算预留约 0.66 元。原环境已升级至 429。画涂题仍须核对截边，计算题拆问有偏差。详见[结果、风险与保留项](../engineering/implementation/Prompt_Architecture_Implementation.md#phase44)。本批评审通过。

### 18.13 阶段 4.5 交付

[旧资料及辅助分析 15 项](#materials-fifteen)已退出正式新请求、管理端及 Prompt Lab 的正式用途选择。历史记录可读，旧请求按原回执核对。现行教材解析、课程题库手工录题、按节提炼和供题保留。原 K3s 升至 430，管理端保留 8 场景 34 步。第一节 76 项离线对照仅出现预期配置版本变化，模型外发 0 次。详见[配置差集、验证及阶段 5 待验项](../engineering/implementation/Prompt_Architecture_Implementation.md#phase45)。本批评审通过。

### 18.14 阶段 5 联合验收

原 K3s 第 432 版，限第一单元第一节。管理员发布新版教材，修复题库写入授权和多空位置绑定后，7 道原题均生成草稿，重复同步无新增。两幅截边图已按原页修订。学生使用已发布的 5 项能力完成检测、评价追问、上传错题与重做。验证配置切换、候选恢复和重复提交。56 次 Flash，估算 0.71 元。

[分项验收与证据](../engineering/implementation/Prompt_Architecture_Implementation.md#phase5)列明实测、回滚事务和前批证据。领域提炼沿用 4.4 的保留决定，未从新内容再发布领域模型。未将待核验草稿用于正式检测。阶段 5 已评审通过。

<a id="handoff"></a>
## 19. 阶段 6 · 收尾与交接

**阶段 5 已按第一节范围评审通过。阶段 6 交接已通过。** 当前交付覆盖请求组装、首次解析、业务采用与恢复。查版本看[正式清单](M1_Prompt_Inventory.md#adopted)，查部署、成本、保留样例与回退看[工程交接](../engineering/implementation/Prompt_Architecture_Implementation.md#phase6)。第 1–5 节及第 9–17 节的“当前”“现状”和历史链接均按当时的盘点或讨论时点理解。

| 交接对象 | 已落实 | 由谁接续 |
|---|---|---|
| 教学复核与讲评 | 取消规则补报和独立评价跟进。教师可按授权查询某场已发布的结果。程序校验活动与作答归属 | [教学反馈专项](M1_Teaching_Feedback_Quality.md#resume)先讨论 D02 通则的成立条件，再按 D04 核对单次作答与归因。D03 暂缓。查询一场检测成功不能证明能解释某次作答 |
| 帮助与评价资格 | 取消外援自述字段和模型判读，保留已确认的系统帮助事实。既有判题、证据与掌握度不重算 | [评价质量](M1_Assessment_Quality.md#whole-verdict)维护资格规则。出现误写时按[工程 A09](../engineering/implementation/Assessment_Quality_Implementation.md)追溯 |
| 工具与规范 | 已核查课程指引、采用版本和三类实验误配。正式业务维护调用实现，Lab 复用能离线执行的部分 | [Lab 复验状态](../engineering/tools/Prompt_Lab.md#architecture-handoff)维护可比条件。[规范](../engineering/standards/Prompt_Standard.md#release-check)维护后续变更要求。真实授权、落库和重启仍在环境验证 |

**范围限制。** 第一节结果不能外推到整单元、其他模型或全部教学正确率。保留初读和节级提炼 v1，未从新版教材再发布一套领域模型。未验证分支按工程交接表处理。本次不启动新的教学实验、付费请求或数据重建。

## 修订记录

| 版本 | 日期 | 变更 |
|---|---|---|
| v0.1 | 2027-01-01 | 建立专项及阶段 0 清单，记录现状、问题证据、待验证判断与后续顺序。 |
| v0.2 | 2027-01-01 | 纳入六个关键问题与三个补充问题，扩展到完整调用和业务采用，增加三层实验检查、收益与停止规则、分阶段验收及交接。 |
| v0.3 | 2027-01-01 | 阶段 0 评审通过。记录一次调用的基本单位、四个职责问题和三种拆分情形。 |
| v0.4 | 2027-01-01 | 确认 Prompt 的五项组成、三种指令组织方式、公共规则提取条件和拆分粒度。 |
| v0.5 | 2027-01-01 | 确认动态材料分类、组装分工、主动提供与工具获取的边界，以及缺证和容量不足时的处理。 |
| v0.6 | 2027-01-01 | 确认调用前后各四项校验、字段存在性的检查时机、职责分工及业务内容复核边界。 |
| v0.7 | 2027-01-01 | 确认程序修复优先、四种失败处理方式、重试与修正上限、结果复用及评价保护。 |
| v0.8 | 2027-01-01 | 记录统一调用定义与现有机制的分工，补充阶段 1 三场景推演、留存样本核对和待评审建议。 |
| v0.9 | 2027-01-01 | 阶段 1 评审通过。登记阶段 2 第一批学生交互与教学反馈的逐分支建议、离线反例和后续验证要求。 |
| v0.10 | 2027-01-01 | 确认取消教学规则复核调用，说明默认配置、历史边界和零调用验收。补充判题受助字段的回放依据，处理建议待确认。 |
| v0.11 | 2027-01-01 | 确认 M1 取消模型对外部帮助的判断。保留旧版反例，按系统可确认的帮助事实更新判题与验收边界。 |
| v0.12 | 2027-01-01 | 确认取消独立评价跟进调用，改由教师对话按需查询。同步检测边界、查询依据和跨轮次验收条件。 |
| v0.13 | 2027-01-01 | 完成阶段 2 第二批基准题五个用途的逐项审视，登记第一单元历史证据、离线反例和待评审建议。 |
| v0.14 | 2027-01-01 | 确认迁移类型排除的三项依据、程序校验和两轮独立裁决条件。盲解无法作答的处理待讨论。 |
| v0.15 | 2027-01-01 | 确认盲解无法作答时跳过当次复核并转人工，补齐修订、误报重跑及验收要求。 |
| v0.16 | 2027-01-01 | 审视选题与补题的三个用途和四个调用位置，登记证据错配、单步练习误拦和无效调用反例。 |
| v0.17 | 2027-01-01 | 确认正式检测按整题逐项复核，取消能力要求与小问的显式映射，保留逐问判题和整题评价。 |
| v0.18 | 2027-01-01 | 确认临时题质量失败按题淘汰，区分格式修正和技术重试，补齐缺题反馈及验收条件。 |
| v0.19 | 2027-01-01 | 补充阶段 2 第四批错题本三个用途的逐项评审、离线反例和验证安排，待评审。 |
| v0.20 | 2027-01-01 | 确认错题局部更正保留其他内容，明确无法求解时跳过核验并告知学生。 |
| v0.21 | 2027-01-01 | 补充第五批教材原题入库评审、第一单元原页抽查、程序反例及验证建议。 |
| v0.22 | 2027-01-01 | 确认按可判定的作答成果区分教材原题与讲解材料，同步调整第一单元示例和复核用例。 |
| v0.23 | 2027-01-01 | 确认教材原题复核的三类变更提醒、结构化客观答案比较范围及整题核验方式。 |
| v0.24 | 2027-01-01 | 逐项审视教材解析六个用途，记录初读简化方案、校对和最终对照的边界及裁图离线反例，待评审。 |
| v0.25 | 2027-01-01 | 确认先用 Prompt Lab 验证取消原页初读的影响，初读去留待实验决定。 |
| v0.26 | 2027-01-01 | 确认裁图识别异常按图转人工核对，整页继续解析，未核对完不发布。第六批两项优先议题已确认。 |
| v0.27 | 2027-01-01 | 审视领域模型提炼九个用途，记录第一单元 76 步回放、任务归并、上下文与证据校验问题及验证建议。 |
| v0.28 | 2027-01-01 | 记录同目标 Task 的四种能力要求合并方式、画图边界及合并前双向检查。 |
| v0.29 | 2027-01-01 | 确认特例与通用 Task 的包含关系、独立培养与扩展能力两项判断及自动合并边界。 |
| v0.30 | 2027-01-01 | 确认预期运用知识的两种依据、同类任务证据边界与验证要求，完成第七批三项优先议题讨论。 |
| v0.31 | 2027-01-01 | 逐项核对资料与辅助分析 15 个用途及原 K3s 记录，建议保留两个辅助入口，十三个历史用途退出新作业。待评审。 |
| v0.32 | 2027-01-01 | 确认第八批 15 个用途全部退出，补齐阶段 2 整体复查、跨批验收与简化建议。 |
| v0.33 | 2027-01-01 | 阶段 2 评审通过。登记阶段 3 工程设计、离线核验结果和工具补齐后的验证条件。 |
| v0.34 | 2027-01-01 | 阶段 3 评审第 1 项已确认，正式系统与 Prompt Lab 正式对照共用模型调用实现。 |
| v0.35 | 2027-01-01 | 阶段 3 评审第 2 项已确认，明确必填、场景必填和可选字段的首次解析校验规则。 |
| v0.36 | 2027-01-01 | 阶段 3 评审第 3 项已确认，明确取消或跳过模型调用后的业务收尾和技术失败边界。 |
| v0.37 | 2027-01-01 | 阶段 3 评审第 4 项已确认，明确本次与上次检测的参照、排序和查询范围。 |
| v0.38 | 2027-01-01 | 当时按讨论顺序记录整题复核与评价决定。原评审第 5 项是验证预算，编号在 v0.39 订正。 |
| v0.39 | 2027-01-01 | 回溯阶段 3 原始 12 条意见，恢复预算项编号，单列整题评价决定，限定备份清空后仅使用第一节。 |
| v0.40 | 2027-01-01 | Prompt 架构 3A 已通过，3B 完成第一节离线对照，待评审。未重置环境、未付费。 |
| v0.41 | 2027-01-01 | 3B 已通过。登记 4.1 公共路径、第一节重建、学生实测、预算与验收边界。 |
| v0.42 | 2027-01-01 | 4.1 评审通过。登记 4.2 基准题与供题改造、第一节对照、预算及剩余验收。 |
| v0.43 | 2027-01-01 | 4.2 评审通过。登记 4.3 错题本改造、第一节对照、成本及原 K3s 验证。 |
| v0.44 | 2027-01-01 | 4.3 评审通过。登记 4.4 教材与领域模型改造、第一节对照、保留项及原 K3s 结果。 |
| v0.45 | 2027-01-01 | 4.4 评审通过。登记 4.5 历史用途退出、配置切换和第一节零外发验证。 |
| v0.46 | 2027-01-01 | 4.5 评审通过。登记阶段 5 第一节联合验收、两项修复、成本和未验证范围。 |
| v0.47 | 2027-01-01 | 阶段 5 评审通过。阶段 6 核对第一节采用版本、验证边界和教学反馈交接，待评审。 |
| v0.48 | 2027-01-01 | Prompt 架构阶段 6 评审通过，按第一节范围收尾，教学反馈专项接续 D02。 |
