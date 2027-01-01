# M1 Prompt 架构与组装机制优化专项 · 采用清单与历史去向

> **版本** v0.37 · 2027-01-01 · 阶段 5、6 已评审通过。先查[现行 31 个用途与输出合同](#adopted)，再按需查[原 47 项](#index)与[逐项去向](#test-map)。<br>
> **所属文档** [专项正文](M1_Prompt_Architecture.md) · [调用顺序和分支](M1_Prompt_Architecture.md#flows) · [问题与建议](M1_Prompt_Architecture.md#issues) · [九项评审处理](M1_Prompt_Architecture.md#review)<br>
> **历史盘点对象** 主分支 `89b9b7e` 及本地 Prompt Lab 工作区。第 2 节链接指向本次登记的默认版本。历史执行可以固定其他版本。<br>

## 1. 如何查表

查询当前版本请先看[正式采用表](#adopted)。以下列说明供查阅实施前基线。一个用途只占一行。下表的排列便于查找，执行先后见正文。场景、步骤和图像要求来自[模型配置目录](../../../../src/m1/server/src/deermind/bootstrap/model_catalog.py)，用途、版本和片段来自[来源注册表](../../../../src/m1/server/src/deermind/bootstrap/prompts.py)及其导入的 Purpose。两者分别决定模型和指令。

- **步骤**列中 `@` 后是用于模型匹配的特定执行步骤。标「图」表示配置要求模型支持图片，具体请求是否含图取决于业务数据。
- **指令**列链接到 instructions.md。标「组合」的用途按[第 3 节](#parts)选片，部分调用单独使用其他文件。标「共享」的用途会展开[第 4 节](#shared)的版本化规则。未标记的调用读取单个文件，仍可能带有代码拼入的指令。
- **输出**列写 Schema 引用和版本，有别于实现类名时附类名。**版本**列为该用途目录实际存在的版本，未补齐缺号。**Lab** 列的「可读」仅表示 [runner.purposes](../../../../src/m1/quality/prompt_lab/runner.py#L69) 枚举该用途且能加载当前指令。「另接」需构造实验输入或走集成验证。两者均不代表已验证输出质量。
**如何解读实施前 Lab 列。** 「可读」的 35 个用途中，22 个现行、12 个旧路、1 个停用。其余 12 个用途中，9 个现行、2 个辅助、1 个停用。现行 31 个的分母不包含辅助和追溯用途。可读指令不保证历史合同、角色及共享规则正确，见[三个反例](M1_Prompt_Architecture.md#lab-cases)。


- **路径**标「现行」表示能从当前业务路径进入，具体动作可按条件跳过。「辅助」指实施前仍有独立受理和执行入口。「旧路」指仅有历史分支或当前已无发起入口。「停用」指现行逻辑明确拒绝或跳过。第八批补查[原 K3s 存量记录](M1_Prompt_Architecture.md#materials-evidence)，零调用不能单独证明停用。 此列记录实施前基线，第 6 节记录已确认去向。

<a id="index"></a>
<a id="test-map"></a>
## 2. 实施前用途全表

**4.1 增量**　以下表格保留切换前证据。学生回复使用 student_conversation v44，判题独选 feedback，摘要、普通对话与关轮后帮助按步骤选片。verify_teaching、answer_mastery 从新受理退出，检测结果由正常对话按需读取。教学证据判读使用 interpret_teaching v6，判读不再包含外援自述。成长寄语 v1 保持不变。管理端绑定从 51 减为 49，减少的是两个步骤，同名用途仍保留。

**阶段 5 增量**　[第一节联合验收](../engineering/implementation/Prompt_Architecture_Implementation.md#phase5)未改变用途或指令。新请求仅涉及 16 个用途，56 次 Flash。已撤销的两项学生调用和已退出的 15 个资料用途调用均为零。未触发的分支按原批次证据和保留决定处理。

**4.5 增量**　[资料与辅助分析](M1_Prompt_Architecture.md#materials-fifteen)的 15 个用途全部退出新业务。下表保留阶段 2 基线，历史名称和链接仅供追溯。现行目录有 8 个场景、34 个步骤、34 个绑定键和 31 个唯一用途。旧资料场景与现行教材解析相互独立。核对[差集、入口和回执](../engineering/implementation/Prompt_Architecture_Implementation.md#phase45)。

**4.4 增量**　原页 6 项中的 book_source_crops 采用 v4，book_source_compare 采用 v7，保留初读。book_question_read 与 book_question_check 均采用 v4、QuestionOutcome v3。节级意图、KC、运用任务保持 v1。book_kc_pair、book_application_pair、book_kc_understanding、book_teaching_use、book_prerequisite、book_understanding_overlap 采用 v2，其中任务比较和理解重叠输出同步 v2。见[对照及保留项](../engineering/implementation/Prompt_Architecture_Implementation.md#phase44)。

**4.3 增量**　notebook_recognize、notebook_solve、notebook_review 均为 v2，配置 notebook-2。识别输出 OriginalRecognition v2 允许程序隔离无效单题，模型仍须逐题返回完整对象。求解和核验沿用 ProofAnswers、ProofReview v1。识别按操作选择一个片段，净题求解不见参考答案。[第一节对照与限制](../engineering/implementation/Prompt_Architecture_Implementation.md#phase43)。

**4.2 增量**　初判 anchor_types v4、反查 anchor_counter v3 共享排除依据 v1。基准题生成、盲解、复核分别为 anchor_generate v7、anchor_solve v4、anchor_review v8。供题分别为 generate_supply v21、solve_supply v6、check_supply v24。教师提取本次练习动作使用 student_conversation v45。无新增管理端绑定。旧版本只作历史证据。

最右列对应[逐例验收](../engineering/implementation/Prompt_Architecture_Implementation.md#cases)与[原 K3s 补验](../engineering/implementation/Prompt_Architecture_Implementation.md#delivery)。路径列保留旧实现实际情况。仅从[第一节两页](../engineering/implementation/Prompt_Architecture_Implementation.md#section-reset)新建样本。3B 已覆盖 S1–S3、A1–A2、G1 的离线分支及公共反例。本节重建实际用到的其他用途仅作功能验证，不能代替各批对照验收。后续每个改动分支先验 T1–T3，图像分支加 M1–M3，重试与恢复加 R1–R4、K5。

学生回复、求助和摘要按 S1–S3 分开，教学检查和评价跟进另验 X1 零调用。供题复核分题库与临时题两条。基准题选片覆盖独立、A、B、C，真实成题只看本节适用类型。X1 的退出和停用不向旧用途发请求。逐用途按分支登记本轮样本、验证层次、结果和待补验，构造数据不算真实触发。

[教材解析](#pages) · [教材原题入库](#items) · [领域模型提炼](#domain) · [基准题建设](#anchors) · [选题与补题](#supply) · [错题本](#notebook) · [学生交互](#student) · [学习评价](#evaluation) · [资料与辅助分析](#materials)

<a id="pages"></a>
### 教材解析 · pages（6 步，6 个用途）

| 步骤 | 指令与默认版 | 输入 → 结果去向 | 输出 | 版本 | 路径 · Lab | 计划用例 |
|---|---|---|---|---|---|---|
| 原页初读〔图〕 `outline` | [book_outline v10](../../../../src/m1/server/src/deermind/product/materials/prompts/book_outline/v10/instructions.md) 共享 | 原页、前页目录与末尾题目 → 初读节点和层级，交给复读 | PageOutline v5<br>InitialPageOutline | [v1–10](../../../../src/m1/server/src/deermind/product/materials/prompts/book_outline) | 现行 · 可读 | P2、P3 → K4 |
| 页面复读〔图〕 `read` | [book_page_review v12](../../../../src/m1/server/src/deermind/product/materials/prompts/book_page_review/v12/instructions.md) 共享 | 原图、初读、实测区域与可选 V 编号候选图 → 复读节点及配图 | PageReading v5 | [v1–12](../../../../src/m1/server/src/deermind/product/materials/prompts/book_page_review) | 现行 · 可读 | P2、P3 → K4 |
| 内容校对〔图〕 `proof` | [book_page_proof v8](../../../../src/m1/server/src/deermind/product/materials/prompts/book_page_proof/v8/instructions.md) 共享 | 原页、初稿、独立清单、合并后节点与校对前裁图 → 校对问题及修正依据 | PageProof v3 | [v1–8](../../../../src/m1/server/src/deermind/product/materials/prompts/book_page_proof) | 现行 · 可读 | P2、P3 → K4 |
| 原文清点〔图〕 `inventory` | [book_source_inventory v7](../../../../src/m1/server/src/deermind/product/materials/prompts/book_source_inventory/v7/instructions.md) 共享 | 仅据原页清点事实 → 独立清单，供后续对照 | PageInventory v2 | [v1–7](../../../../src/m1/server/src/deermind/product/materials/prompts/book_source_inventory) | 现行 · 可读 | P1 → K4 |
| 原文对照〔图〕 `compare` | [book_source_compare v6](../../../../src/m1/server/src/deermind/product/materials/prompts/book_source_compare/v6/instructions.md) 共享 | 原页、清单、修订后节点、最终裁图与可用读数 → 差异和待核对项 | PageComparison v3 | [v1–6](../../../../src/m1/server/src/deermind/product/materials/prompts/book_source_compare) | 现行 · 可读 | P1 → K4 |
| 局部裁图复读〔图〕 `crop` | [book_source_crops v3](../../../../src/m1/server/src/deermind/product/materials/prompts/book_source_crops/v3/instructions.md) | 校对后有裁图时，按页只看带节点编号的裁图拼图 → 局部读数，补充原文对照 | CropReadings v1 | [v1–3](../../../../src/m1/server/src/deermind/product/materials/prompts/book_source_crops) | 现行 · 可读 | P1 → K4 |

<a id="items"></a>
### 教材原题入库 · items（2 步，2 个用途）

| 步骤 | 指令与默认版 | 输入 → 结果去向 | 输出 | 版本 | 路径 · Lab | 计划用例 |
|---|---|---|---|---|---|---|
| 读取原题〔图〕 `original` | [book_question_read v3](../../../../src/m1/server/src/deermind/product/materials/prompts/book_question_read/v3/instructions.md) | 指定原题的原页与材料 → 结构化题卡候选 | QuestionReading v2 | [v1–3](../../../../src/m1/server/src/deermind/product/materials/prompts/book_question_read) | 现行 · 可读 | I1、I2 → K4 |
| 核对原题〔图〕 `review` | [book_question_check v3](../../../../src/m1/server/src/deermind/product/materials/prompts/book_question_check/v3/instructions.md) | 原页、裁图与初读候选 → 完整复核题卡及疑点，交题库核验 | QuestionReading v2 | [v1–3](../../../../src/m1/server/src/deermind/product/materials/prompts/book_question_check) | 现行 · 可读 | I1、I2 → K4 |

<a id="domain"></a>
### 领域模型提炼 · domain（9 步，9 个用途）

| 步骤 | 指令与默认版 | 输入 → 结果去向 | 输出 | 版本 | 路径 · Lab | 计划用例 |
|---|---|---|---|---|---|---|
| 教学意图识别 `intent` | [book_section_intent v1](../../../../src/m1/server/src/deermind/product/materials/prompts/book_section_intent/v1/instructions.md) | 一节内容树 → 教学意图及出处，供同节两种提炼使用 | SectionIntents v1 | [v1](../../../../src/m1/server/src/deermind/product/materials/prompts/book_section_intent) | 现行 · 可读 | D1 → K4 |
| 知识提炼（KC） `knowledge` | [book_section_kc v1](../../../../src/m1/server/src/deermind/product/materials/prompts/book_section_kc/v1/instructions.md) | 意图与节点 → 本节 KC 候选 | SectionKnowledge v1 | [v1](../../../../src/m1/server/src/deermind/product/materials/prompts/book_section_kc) | 现行 · 可读 | D1 → K4 |
| 知识运用任务提炼 `application` | [book_section_application v1](../../../../src/m1/server/src/deermind/product/materials/prompts/book_section_application/v1/instructions.md) | 意图与节点 → 本节知识运用任务候选 | SectionApplications v1 | [v1](../../../../src/m1/server/src/deermind/product/materials/prompts/book_section_application) | 现行 · 可读 | D1 → K4 |
| 知识去重 `merge_knowledge` | [book_kc_pair v1](../../../../src/m1/server/src/deermind/product/materials/prompts/book_kc_pair/v1/instructions.md) | 程序筛出的同单元 KC 对 → 比较意见，供合并处理 | KnowledgeComparison v1 | [v1](../../../../src/m1/server/src/deermind/product/materials/prompts/book_kc_pair) | 现行 · 可读 | D2 → K4 |
| 运用任务去重 `merge_application` | [book_application_pair v1](../../../../src/m1/server/src/deermind/product/materials/prompts/book_application_pair/v1/instructions.md) | 同单元运用任务候选对 → 保留或合并依据 | ApplicationComparison v1 | [v1](../../../../src/m1/server/src/deermind/product/materials/prompts/book_application_pair) | 现行 · 可读 | D2 → K4 |
| 知识理解任务生成 `understanding` | [book_kc_understanding v1](../../../../src/m1/server/src/deermind/product/materials/prompts/book_kc_understanding/v1/instructions.md) | 同单元归并后的 KC、教学意图与教材节点 → 知识理解任务 | UnderstandingBatch v1 | [v1](../../../../src/m1/server/src/deermind/product/materials/prompts/book_kc_understanding) | 现行 · 可读 | D3 → K4 |
| 预期运用知识判断 `use` | [book_teaching_use v1](../../../../src/m1/server/src/deermind/product/materials/prompts/book_teaching_use/v1/instructions.md) | 运用任务、任务侧教材与意图、候选 KC → 判断预期运用关系 | TeachingUses v1 | [v1](../../../../src/m1/server/src/deermind/product/materials/prompts/book_teaching_use) | 现行 · 可读 | D3 → K4 |
| 任务前置依赖判断 `dependency` | [book_prerequisite v1](../../../../src/m1/server/src/deermind/product/materials/prompts/book_prerequisite/v1/instructions.md) | 当前任务、候选简表、相关教材及同节背景 → 前置证据，程序筛边并隔离环 | Dependencies v1 | [v1](../../../../src/m1/server/src/deermind/product/materials/prompts/book_prerequisite) | 现行 · 可读 | D3 → K4 |
| 理解要求重叠检查 `overlap` | [book_understanding_overlap v1](../../../../src/m1/server/src/deermind/product/materials/prompts/book_understanding_overlap/v1/instructions.md) | 含理解专项的运用任务与同意图或同出处的理解任务 → 重叠检查，供模型草稿处理 | OverlapChecks v1 | [v1](../../../../src/m1/server/src/deermind/product/materials/prompts/book_understanding_overlap) | 现行 · 可读 | D4 → K4 |

<a id="anchors"></a>
### 基准题建设 · anchors（5 步，5 个用途）

| 步骤 | 指令与默认版 | 输入 → 结果去向 | 输出 | 版本 | 路径 · Lab | 计划用例 |
|---|---|---|---|---|---|---|
| 迁移类型适用性判断 `types` | [anchor_types v3](../../../../src/m1/server/src/deermind/product/materials/prompts/anchor_types/v3/instructions.md) 共享 | 已确认独立题、Task、约束与待判类型 → 迁移适用意见 | Assessment v1 | [v1、v3](../../../../src/m1/server/src/deermind/product/materials/prompts/anchor_types) | 现行 · 可读 | A3 → K2 |
| 迁移类型反向核查 `counter` | [anchor_counter v2](../../../../src/m1/server/src/deermind/product/materials/prompts/anchor_counter/v2/instructions.md) 共享 | 对初判排除的类型另找可行反例 → 再判适用性 | Assessment v1 | [v1–2](../../../../src/m1/server/src/deermind/product/materials/prompts/anchor_counter) | 现行 · 可读 | A3 → K2 |
| 基准题生成 `generate` | [anchor_generate v6](../../../../src/m1/server/src/deermind/product/materials/prompts/anchor_generate/v6/instructions.md) 组合 共享 | 任务、教材依据与角色，迁移时附独立题 → 基准题候选 | Card v3 | [v1、v3–6](../../../../src/m1/server/src/deermind/product/materials/prompts/anchor_generate) | 现行 · 可读 | A1 → K2 |
| 独立解题 `solve` | [anchor_solve v3](../../../../src/m1/server/src/deermind/product/materials/prompts/anchor_solve/v3/instructions.md) | 学生可见题面、问数 → 盲解与不可答问题 | Solve v2 | [v1–3](../../../../src/m1/server/src/deermind/product/materials/prompts/anchor_solve) | 现行 · 可读 | A2 → K2 |
| 基准题复核 `review` | [anchor_review v7](../../../../src/m1/server/src/deermind/product/materials/prompts/anchor_review/v7/instructions.md) 组合 共享 | 任务、题卡、盲解及检查项 → 逐项复核，交程序和审核流程 | AnchorAudit v2 | [v1–3、v5–7](../../../../src/m1/server/src/deermind/product/materials/prompts/anchor_review) | 现行 · 可读 | A1、A2 → K2 |

<a id="supply"></a>
### 选题与补题 · supply（4 步，3 个用途）

| 步骤 | 指令与默认版 | 输入 → 结果去向 | 输出 | 版本 | 路径 · Lab | 计划用例 |
|---|---|---|---|---|---|---|
| 题库候选复核〔图〕 `bank`<br>临时题复核 `check@check_candidates` | [check_supply v23](../../../../src/m1/server/src/deermind/spaces/domain/prompts/check_supply/v23/instructions.md) | 题库候选及图片，或生成题及盲解 → 按编号核验，交程序选择 | QualityChecks v4 | [v1–23](../../../../src/m1/server/src/deermind/spaces/domain/prompts/check_supply) | 现行 · 另接 | Q1、Q2、R2 → K2 |
| 临时题生成 `generate` | [generate_supply v20](../../../../src/m1/server/src/deermind/spaces/domain/prompts/generate_supply/v20/instructions.md) | 剩余题量、用题要求与可用材料 → 临时题候选 | GeneratedQuestions v5 | [v2–20](../../../../src/m1/server/src/deermind/spaces/domain/prompts/generate_supply) | 现行 · 另接 | Q2 → K2 |
| 临时题独立解题 `solve` | [solve_supply v5](../../../../src/m1/server/src/deermind/spaces/domain/prompts/solve_supply/v5/instructions.md) | 临时题可见题卡 → 独立解答，交复核 | IndependentSolutions v3 | [v1–5](../../../../src/m1/server/src/deermind/spaces/domain/prompts/solve_supply) | 现行 · 另接 | Q2 → K2 |

<a id="notebook"></a>
### 错题本 · notebook（3 步，3 个用途）

| 步骤 | 指令与默认版 | 输入 → 结果去向 | 输出 | 版本 | 路径 · Lab | 计划用例 |
|---|---|---|---|---|---|---|
| 识别原题〔图〕 `recognize` | [notebook_recognize v1](../../../../src/m1/server/src/deermind/product/notebook/prompts/notebook_recognize/v1/instructions.md) | 上传图或框选区域 → 原题候选，供学生选择确认 | OriginalRecognition v1 | [v1](../../../../src/m1/server/src/deermind/product/notebook/prompts/notebook_recognize) | 现行 · 另接 | N1 → K3 |
| 原题独立求解〔图〕 `solve` | [notebook_solve v1](../../../../src/m1/server/src/deermind/spaces/domain/item_bank/prompts/notebook_solve/v1/instructions.md) | 重做原题且缺判据时，按确认的净题与图 → 逐问答案、解法和判据候选 | ProofAnswers v1 | [v1](../../../../src/m1/server/src/deermind/spaces/domain/item_bank/prompts/notebook_solve) | 现行 · 另接 | N2 → K3 |
| 原题判据核验〔图〕 `review` | [notebook_review v1](../../../../src/m1/server/src/deermind/spaces/domain/item_bank/prompts/notebook_review/v1/instructions.md) | 原题与求解候选 → 核验答案、判据，交业务保存 | ProofReview v1 | [v1](../../../../src/m1/server/src/deermind/spaces/domain/item_bank/prompts/notebook_review) | 现行 · 另接 | N2 → K3 |

<a id="student"></a>
### 学生交互 · student（6 步，2 个用途）

| 步骤 | 指令与默认版 | 输入 → 结果去向 | 输出 | 版本 | 路径 · Lab | 计划用例 |
|---|---|---|---|---|---|---|
| 学生消息与作答反馈〔图〕 `reply`<br>教学检查 `verify@verify_teaching`<br>检测求助后回复〔图〕 `help@post_detection_help`<br>评价后跟进 `follow@answer_mastery`<br>活动摘要 `summary@activity_summary` | [student_conversation v43](../../../../src/m1/server/src/deermind/spaces/interaction/prompts/student_conversation/v43/instructions.md) 组合 | 多种学生上下文或专项材料 → 回复、判题、跟进、摘要或检查候选 | ReplyCandidate v23 | [v14–43](../../../../src/m1/server/src/deermind/spaces/interaction/prompts/student_conversation) | 现行 · 另接 | S1–S3、X1 → K1、K5 |
| 成长寄语 `greeting` | [growth_greeting v1](../../../../src/m1/server/src/deermind/spaces/interaction/prompts/growth_greeting/v1/instructions.md) | 已选成长事实及寄语材料 → 首页寄语候选 | Greeting v1 | [v1](../../../../src/m1/server/src/deermind/spaces/interaction/prompts/growth_greeting) | 现行 · 另接 | G1 → K1 |

<a id="evaluation"></a>
### 学习评价 · evaluation（1 步，2 个用途）

| 步骤 | 指令与默认版 | 输入 → 结果去向 | 输出 | 版本 | 路径 · Lab | 计划用例 |
|---|---|---|---|---|---|---|
| 教学证据判读〔图〕 `teaching` | [interpret_teaching v5](../../../../src/m1/server/src/deermind/spaces/evaluation/prompts/interpret_teaching/v5/instructions.md) | 可解释的教学证据、定义和历史 → 证据候选及归属，交评价程序 | M1-EVIDENCE-01 v2<br>Interpretation | [v1–5](../../../../src/m1/server/src/deermind/spaces/evaluation/prompts/interpret_teaching) | 现行 · 另接 | S3 → K1 |
| 无当前配置步骤 | [interpret_submission v9](../../../../src/m1/server/src/deermind/spaces/evaluation/prompts/interpret_submission/v9/instructions.md) | 作答证据解释旧定义 → 保留契约，当前正式检测跳过此调用 | M1-EVIDENCE-01 v2<br>Interpretation | [v1–9](../../../../src/m1/server/src/deermind/spaces/evaluation/prompts/interpret_submission) | 停用 · 另接 | S3、X1 → K1、K5 |

<a id="materials"></a>
### 资料与辅助分析 · materials（6 步，15 个用途）

下表记录实施前版本。15 个用途均已确认[退出正式业务流程](M1_Prompt_Architecture.md#stage2-materials)，不计入后续现行用途的模型效果对照。

| 步骤 | 指令与默认版 | 输入 → 结果去向 | 输出 | 版本 | 路径 · Lab | 计划用例 |
|---|---|---|---|---|---|---|
| 资料内容提取〔图〕 `extract` | [material_extraction v7](../../../../src/m1/server/src/deermind/product/materials/prompts/material_extraction/v7/instructions.md) | 无版本作业的资料页、指令与可选修订范围 → 资料提案，供合并 | MaterialProposal v1 | [v1–7](../../../../src/m1/server/src/deermind/product/materials/prompts/material_extraction) | 辅助 · 另接 | X1 → K5 |
| 领域资料分析 `intake` | [domain_intake_analysis v6](../../../../src/m1/server/src/deermind/spaces/domain/prompts/domain_intake_analysis/v6/instructions.md) 组合 | 资料、既有定义和位置表 → 提炼或比对候选及证据位置 | AnalysisOutput v1 | [v5–6](../../../../src/m1/server/src/deermind/spaces/domain/prompts/domain_intake_analysis) | 辅助 · 另接 | X1 → K5 |
| 材料配题 `match` | [book_item_match v5](../../../../src/m1/server/src/deermind/product/materials/prompts/book_item_match/v5/instructions.md) | 旧作业的题内作答单元和任务批次 → 批量匹配提案，程序核对编号 | ItemMatchBatch v1 | [v1–5](../../../../src/m1/server/src/deermind/product/materials/prompts/book_item_match) | 旧路 · 可读 | X1 → K5 |
| 配题核验 `check` | [book_item_match_check v6](../../../../src/m1/server/src/deermind/product/materials/prompts/book_item_match_check/v6/instructions.md) | 匹配目标、材料与候选 → 旧 v3 作业每批至多核对 3 个目标 | TargetCheckBatch v3 | [v1–6](../../../../src/m1/server/src/deermind/product/materials/prompts/book_item_match_check) | 旧路 · 可读 | X1 → K5 |
| 评价草稿分析 `assessment` | [book_assessment v8](../../../../src/m1/server/src/deermind/spaces/evaluation/prompts/book_assessment/v8/instructions.md) | 已有任务与定义 → 旧评价草稿，当前新建入口拒绝 | AssessmentBatch v2 | [v1–8](../../../../src/m1/server/src/deermind/spaces/evaluation/prompts/book_assessment) | 停用 · 可读 | X1 → K5 |
| 整单元教学分析 `unit` | [book_teaching v14](../../../../src/m1/server/src/deermind/product/materials/prompts/book_teaching/v14/instructions.md) | 旧分章路径，章节与前批结果 → 知识与任务批次 | PairedTeachingBatch v6 | [v1–14](../../../../src/m1/server/src/deermind/product/materials/prompts/book_teaching) | 旧路 · 可读 | X1 → K5 |
| 整单元教学分析 `unit` | [book_unit_evidence v2](../../../../src/m1/server/src/deermind/product/materials/prompts/book_unit_evidence/v2/instructions.md) | 旧单元路径，教材片段 → 教学取证 | TeachingEvidence v1 | [v1–2](../../../../src/m1/server/src/deermind/product/materials/prompts/book_unit_evidence) | 旧路 · 可读 | X1 → K5 |
| 整单元教学分析 `unit` | [book_unit_outline v5](../../../../src/m1/server/src/deermind/product/materials/prompts/book_unit_outline/v5/instructions.md) | 取证和教材 → 教学提纲，供旧草稿使用 | UnitOutline v1 | [v1–5](../../../../src/m1/server/src/deermind/product/materials/prompts/book_unit_outline) | 旧路 · 可读 | X1 → K5 |
| 整单元教学分析 `unit` | [book_unit_draft v12](../../../../src/m1/server/src/deermind/product/materials/prompts/book_unit_draft/v12/instructions.md) | 教学材料与可选提纲 → 单元知识任务初稿 | KeyedUnitDraft v5 | [v1–12](../../../../src/m1/server/src/deermind/product/materials/prompts/book_unit_draft) | 旧路 · 可读 | X1 → K5 |
| 整单元教学分析 `unit` | [book_unit_review v7](../../../../src/m1/server/src/deermind/product/materials/prompts/book_unit_review/v7/instructions.md) | 草稿及依据 → 常规复核结果 | KeyedUnitReview v5 | [v1–7](../../../../src/m1/server/src/deermind/product/materials/prompts/book_unit_review) | 旧路 · 可读 | X1 → K5 |
| 整单元教学分析 `unit` | [book_unit_amend v9](../../../../src/m1/server/src/deermind/product/materials/prompts/book_unit_amend/v9/instructions.md) | 草稿及依据 → 紧凑复核与修订结果 | KeyedUnitAmendments v5 | [v1–9](../../../../src/m1/server/src/deermind/product/materials/prompts/book_unit_amend) | 旧路 · 可读 | X1 → K5 |
| 整单元教学分析 `unit` | [book_kc_catalog v8](../../../../src/m1/server/src/deermind/product/materials/prompts/book_kc_catalog/v8/instructions.md) | 教材与知识候选 → 聚焦知识目录，供准入判断 | FocusedCatalog v3 | [v1–8](../../../../src/m1/server/src/deermind/product/materials/prompts/book_kc_catalog) | 旧路 · 可读 | X1 → K5 |
| 整单元教学分析 `unit` | [book_kc_judge v7](../../../../src/m1/server/src/deermind/product/materials/prompts/book_kc_judge/v7/instructions.md) | 知识候选及依据 → 知识准入判断 | JudgmentBatch v1 | [v1–7](../../../../src/m1/server/src/deermind/product/materials/prompts/book_kc_judge) | 旧路 · 可读 | X1 → K5 |
| 整单元教学分析 `unit` | [book_task_judge v11](../../../../src/m1/server/src/deermind/product/materials/prompts/book_task_judge/v11/instructions.md) | 任务候选及证据 → 任务准入判断 | TaskJudgments v1 | [v1–11](../../../../src/m1/server/src/deermind/product/materials/prompts/book_task_judge) | 旧路 · 可读 | X1 → K5 |
| 整单元教学分析 `unit` | [book_unit_coverage v6](../../../../src/m1/server/src/deermind/product/materials/prompts/book_unit_coverage/v6/instructions.md) | 单元结果与来源 → 覆盖核对意见 | Audit v1 | [v1–6](../../../../src/m1/server/src/deermind/product/materials/prompts/book_unit_coverage) | 旧路 · 可读 | X1 → K5 |

<a id="parts"></a>
## 3. 默认版本的实际选片

以下列出的组合按顺序读取。I 代表本用途的 instructions。43 个单片用途各有一组。另 4 个用途有 15 组，共 58 组静态指令。这个数字包含旧路径，未按动态材料、图片、工具和重试展开。主表中的 47 个用途按本次追踪分为现行 31、辅助 2、旧路 12、停用 2。

**历史例外。** 版本范围只证明文件存在。anchor_generate v1 只能取 I。旧版 book_source_compare v4 需配套 LegacyPageComparison v2。恢复时先核对受理绑定、组合与输出结构，详见[历史反例](M1_Prompt_Architecture.md#history-case)和[Lab 验证要求](../engineering/tools/Prompt_Lab.md#assembly-validation)。

| 用途 | 触发条件 | 组装顺序 | 决定位置 |
|---|---|---|---|
| anchor_generate | 独立及三类迁移角色 | I ＋ [independent](../../../../src/m1/server/src/deermind/product/materials/prompts/anchor_generate/v6/independent.md)、[A](../../../../src/m1/server/src/deermind/product/materials/prompts/anchor_generate/v6/A.md)、[B](../../../../src/m1/server/src/deermind/product/materials/prompts/anchor_generate/v6/B.md)、[C](../../../../src/m1/server/src/deermind/product/materials/prompts/anchor_generate/v6/C.md) 中的一份 | [anchor_parts](../../../../src/m1/server/src/deermind/bootstrap/book_operation.py#L163)，v1 生成仅 I |
| anchor_review | 同一次建设的对应角色 | I ＋ [independent](../../../../src/m1/server/src/deermind/product/materials/prompts/anchor_review/v7/independent.md)、[A](../../../../src/m1/server/src/deermind/product/materials/prompts/anchor_review/v7/A.md)、[B](../../../../src/m1/server/src/deermind/product/materials/prompts/anchor_review/v7/B.md)、[C](../../../../src/m1/server/src/deermind/product/materials/prompts/anchor_review/v7/C.md) 中的一份 | [工作流](../../../../src/m1/server/src/deermind/bootstrap/material_operation.py#L369) |
| domain_intake_analysis | 资料提炼 / 既有定义对照 | I ＋ [extract](../../../../src/m1/server/src/deermind/spaces/domain/prompts/domain_intake_analysis/v6/extract.md) 或 I ＋ [compare](../../../../src/m1/server/src/deermind/spaces/domain/prompts/domain_intake_analysis/v6/compare.md) | [prepare](../../../../src/m1/server/src/deermind/bootstrap/domain_operation.py#L129) |
| student_conversation | 普通交互、作答反馈、检测消息 | 仅 [instructions](../../../../src/m1/server/src/deermind/spaces/interaction/prompts/student_conversation/v43/instructions.md)，用输入 mode 区分 | [主调用](../../../../src/m1/server/src/deermind/bootstrap/student_operation.py#L256) |
| 同上 | 检测求助结束后继续 | I ＋ [after_round](../../../../src/m1/server/src/deermind/spaces/interaction/prompts/student_conversation/v43/after_round.md) | [求助](../../../../src/m1/server/src/deermind/bootstrap/student_operation.py#L279) |
| 同上 | 评价后跟进 | 仅 [after_evaluation](../../../../src/m1/server/src/deermind/spaces/interaction/prompts/student_conversation/v43/after_evaluation.md) | [跟进](../../../../src/m1/server/src/deermind/bootstrap/student_operation.py#L334) |
| 同上 | 活动摘要 | 仅 [summary](../../../../src/m1/server/src/deermind/spaces/interaction/prompts/student_conversation/v43/summary.md) | [摘要](../../../../src/m1/server/src/deermind/bootstrap/student_operation.py#L355) |
| 同上 | 教学规则检查 | 仅 [check_teaching](../../../../src/m1/server/src/deermind/spaces/interaction/prompts/student_conversation/v43/check_teaching.md) | [检查](../../../../src/m1/server/src/deermind/bootstrap/student_operation.py#L415) |

<a id="shared"></a>
## 4. 共享规则的两种维护方式

**运行时引用。** 下表从默认版 61 份文件中的共享标记反查。未写后缀表示 instructions，带斜线表示仅指定片段。改变公共规则时需识别全部使用者，旧引用仍应读到原文。

| 已锁定的公共片段 | 引用位置 |
|---|---|
| [配图范围 · figure_scope/v1](../../../../src/m1/server/src/deermind/product/materials/prompts/_shared/figure_scope/v1/instructions.md) | `book_outline`、`book_page_review`、`book_page_proof`、`book_source_inventory`、`book_source_compare` |
| [适用边界 · anchor_scope/v1](../../../../src/m1/server/src/deermind/product/materials/prompts/_shared/anchor_scope/v1/instructions.md) | `anchor_types`、`anchor_counter`、`anchor_review` |
| [迁移约束 · anchor_transfer/v1](../../../../src/m1/server/src/deermind/product/materials/prompts/_shared/anchor_transfer/v1/instructions.md) | `anchor_types`、`anchor_counter`、`anchor_generate/A`、`anchor_generate/B`、`anchor_generate/C` |
| [A 表征 · anchor_repr/v1](../../../../src/m1/server/src/deermind/product/materials/prompts/_shared/anchor_repr/v1/instructions.md) | `anchor_types`、`anchor_counter`、`anchor_generate/A`、`anchor_review/A` |
| [B 干扰条件 · anchor_noise/v1](../../../../src/m1/server/src/deermind/product/materials/prompts/_shared/anchor_noise/v1/instructions.md) | `anchor_types`、`anchor_counter`、`anchor_generate/B`、`anchor_review/B` |
| [C 输入类别 · anchor_class/v1](../../../../src/m1/server/src/deermind/product/materials/prompts/_shared/anchor_class/v1/instructions.md) | `anchor_types`、`anchor_counter`、`anchor_generate/C`、`anchor_review/C` |
| [质量检查 · anchor_quality/v1](../../../../src/m1/server/src/deermind/product/materials/prompts/_shared/anchor_quality/v1/instructions.md) | `anchor_generate`、`anchor_review` |
| [独立题 · anchor_independent/v1](../../../../src/m1/server/src/deermind/product/materials/prompts/_shared/anchor_independent/v1/instructions.md) | `anchor_generate/independent`、`anchor_review/independent` |
| [迁移裁决顺序 · anchor_proof/v1](../../../../src/m1/server/src/deermind/product/materials/prompts/_shared/anchor_proof/v1/instructions.md) | `anchor_review/A`、`anchor_review/B`、`anchor_review/C` |

**写作时同步。** [快照工具](../../../../src/m1/quality/prompt_snapshots.py)按二级标题把 [8 个规则源](../../../../src/m1/quality/prompt_rules)写进新版本，运行时读成品。无参数检查各目录最大版本，一共涉及 14 个用途。以下列出完整归属，和上表可能重叠。

| 规则源 | 使用者 |
|---|---|
| neighbors | book_kc_catalog、book_kc_judge |
| task | book_unit_draft、book_unit_review、book_unit_amend、book_teaching |
| transfer | book_unit_draft、book_unit_amend、book_task_judge |
| blank | book_outline、book_page_review、book_page_proof、book_source_inventory、book_source_compare |
| picture | book_page_review、book_page_proof |
| role、title | book_page_review、book_outline |
| channel | generate_supply、check_supply |

<a id="lab"></a>
## 5. 实验材料和历史边界

服务端 47 个用途共 283 个用途版本目录，默认 47 版使用 61 份指令文件，其他 236 版共 386 份。再计 9 份公共片段，合计 456 份。非默认版按用途在第 2 节列出，可能用于历史重放或显式指定的对照。未认定这些文件可以删除。

[实验目录](../../../../src/m1/quality/prompt_lab/experiments)内另有 10 组共 57 份指令或角色片段，旁边还有 19 份 experiment.json 配置。另有 [独立题草稿](../../../../src/m1/quality/prompt_lab/independent.md) 1 份。与正式用途同名的实验副本也不进入正式计数。只统计仓库内指令文件，不计结果报告、评审材料、数据集、本机忽略目录及临时请求。

| 实验组 | 份数 | 实验场景 |
|---|---:|---|
| [anchor_cards](../../../../src/m1/quality/prompt_lab/experiments/anchor_cards) | 32 | 生成、盲解、复核和迁移判定，含角色与共享片段 |
| [isomorphic_supply](../../../../src/m1/quality/prompt_lab/experiments/isomorphic_supply) | 1 | 同构供题 |
| [teaching_intent](../../../../src/m1/quality/prompt_lab/experiments/teaching_intent) | 1 | 教学意图 |
| [section_extraction](../../../../src/m1/quality/prompt_lab/experiments/section_extraction) | 15 | 分节 KC 与 Task 多版对照 |
| [kc_pair](../../../../src/m1/quality/prompt_lab/experiments/kc_pair) | 1 | 知识去重 |
| [task_pair](../../../../src/m1/quality/prompt_lab/experiments/task_pair) | 1 | 任务去重 |
| [kc_understanding](../../../../src/m1/quality/prompt_lab/experiments/kc_understanding) | 1 | 理解任务生成 |
| [task_kc_use](../../../../src/m1/quality/prompt_lab/experiments/task_kc_use) | 2 | 运用任务与 KC 的关系 |
| [task_prerequisite](../../../../src/m1/quality/prompt_lab/experiments/task_prerequisite) | 2 | 任务前置依赖 |
| [kc_review](../../../../src/m1/quality/prompt_lab/experiments/kc_review) | 1 | 知识复核探索 |

<a id="disposition"></a>
## 6. 从静态清单到分支评审

本表保留阶段 0 登记范围，按[组装判据](M1_Prompt_Architecture.md#selection)在阶段 2 逐项确定去向。一个用途可能同时包含无需改动与需要调整的分支。优先复用上表中的用途、版本和链接，只补充影响判断的信息。

| 评审对象 | 需要记录的最少信息 |
|---|---|
| 所有登记用途 | 当前入口、触发和跳过条件、调用前能确定的事实、保留或改造的理由。旧路与停用项注明历史读取依赖 |
| 受影响分支 | 要求模型完成什么，所需和禁止的事实、片段与工具，缺少依据时如何处理，哪些原始字段必须保留，谁校验和采用 |
| 拟改造项 | 变更点与不变项、影响的调用者、至少一项可验证收益、指令与请求对照办法、业务正反例、K3s 补验和回退路径 |

**第一批（4/47，三项优先议题已确认）。** 基线版本与调用关系仍见上表。具体取舍和验证仅在[正文第 9 节](M1_Prompt_Architecture.md#stage2-student)维护。

| 用途 | 分支去向 |
|---|---|
| student_conversation v43 | 已确认[取消教学规则复核调用](M1_Prompt_Architecture.md#retire-teaching-check)、[取消外部帮助判读](M1_Prompt_Architecture.md#grading-help)和[取消独立评价跟进调用](M1_Prompt_Architecture.md#mastery-input)。教师在普通对话中按需查询评价。上表仍为实施前基线，其他组装建议交工程设计核对 |
| growth_greeting v1 | [保留单片](M1_Prompt_Architecture.md#student-branches)，只核对允许表达与批次 |
| interpret_teaching v5 | [维持独立判读](M1_Prompt_Architecture.md#student-branches)，核实教学引文、材料原编号和修正次数 |
| interpret_submission v9 | [只留追溯](M1_Prompt_Architecture.md#student-branches)，当前正式检测不调用 |

**第二批（新增 5 个，累计 9/47，迁移类型排除和盲解分流已确认）。** 保留五个用途。其余为建议，正式版本沿用[建题基线](#anchors)。另见[离线反例](M1_Prompt_Architecture.md#anchors-evidence)和[验证要求](M1_Prompt_Architecture.md#anchors-adoption)。

| 用途 | 分支去向 |
|---|---|
| anchor_types v3 | [批量初判](M1_Prompt_Architecture.md#anchors-types)，已确认排除时引用真实任务约束、有效条款并说明必然冲突 |
| anchor_counter v2 | [独立反查](M1_Prompt_Architecture.md#anchors-types)，已确认仅两轮均排除且依据各自校验通过才自动排除，任一轮不确定就试做 |
| anchor_generate v6 | [独立及 A/B/C](M1_Prompt_Architecture.md#anchors-card)保留角色选片，区分候选构造和未决理由，确定性错误提前拦截 |
| anchor_solve v3 | [盲解分流](M1_Prompt_Architecture.md#anchors-solve)已确认。可答但存疑时带疑点复核。无法作答时跳过当次复核转人工，修订或确认误报后重新盲解，成功后再复核 |
| anchor_review v7 | [核对差异和变化依据](M1_Prompt_Architecture.md#anchors-card)，统一可见范围及判据，保留人工确认 |

**第三批（新增 3 个，累计 12/47，整题逐项复核与临时题失败处理已确认）。** 保留[三个用途和四个调用位置](#supply)。其余为建议，另见[离线反例](M1_Prompt_Architecture.md#supply-evidence)和[验证要求](M1_Prompt_Architecture.md#supply-adoption)。

| 用途 | 分支去向 |
|---|---|
| check_supply v23 | [复核按来源选片](M1_Prompt_Architecture.md#supply-check)。题库带实图和逐问依据，生成题带同题盲解。已确认[正式检测按整题逐项复核](M1_Prompt_Architecture.md#supply-whole)，取消能力要求与小问的显式映射 |
| generate_supply v20 | [按本次教学或检测目的组装](M1_Prompt_Architecture.md#supply-generate)。统一错题只练一步的执行口径，迁移使用已选参照，空候选停止后续调用 |
| solve_supply v5 | [仅按公开题卡盲解](M1_Prompt_Architecture.md#supply-solve)。已确认[临时题失败处理](M1_Prompt_Architecture.md#supply-failure)，盲解或复核确认的质量问题按题淘汰，不送人工、不自动重出，保留其他合格题 |

**第四批（新增 3 个，累计 15/47，局部更正与求解失败分流已确认）。** 保留[三个用途](#notebook)，区分照片识别与首次重做准备。另见[离线反例](M1_Prompt_Architecture.md#notebook-evidence)和[验证安排](M1_Prompt_Architecture.md#notebook-adoption)。

| 用途 | 分支去向 |
|---|---|
| notebook_recognize v1 | 已确认[只更正指定内容](M1_Prompt_Architecture.md#notebook-recognize)，改字不重裁，补图不覆盖无关配图。建议按操作组装材料并隔离单题错误 |
| notebook_solve v1 | 已确认[明确无法求解时跳过核验](M1_Prompt_Architecture.md#notebook-solve)，告知学生具体原因，保留原题。建议将答案结构校验前移 |
| notebook_review v1 | [按问核验判据](M1_Prompt_Architecture.md#notebook-review)。核对图文、答案与解法一致性及等价解边界。全部通过才可用于原题重做，不改变公共供选状态 |

**第五批（新增 2 个，累计 17/47，两项优先议题已确认）。** 保留[教材原题入库](#items)两轮调用，区分原页还原和差异复核。见[第一单元证据](M1_Prompt_Architecture.md#items-evidence)及[验证安排](M1_Prompt_Architecture.md#items-adoption)。

| 用途 | 分支去向 |
|---|---|
| book_question_read v3 | 已确认[按可判定的成果区分原题与讲解材料](M1_Prompt_Architecture.md#items-boundary)。[初读](M1_Prompt_Architecture.md#items-read)只提炼明确的作答要求。公共指令只写一次，区分独立小问和同问作答项。保留未确认的缺口，不强制编写答案 |
| book_question_check v3 | [按原页反查要求和实际配图](M1_Prompt_Architecture.md#items-check)。开放交流不得升为必答项。复算答案、核对判据。已确认[复核变更提醒](M1_Prompt_Architecture.md#items-changes)，程序比较题目结构、配图和结构化客观答案，保留一次整题核验 |

**第六批（新增 6 个，累计 23/47，两项优先议题已确认）。** 按[教材解析实际顺序](M1_Prompt_Architecture.md#stage2-pages)列出。另见[离线反例](M1_Prompt_Architecture.md#pages-checks)及[验证安排](M1_Prompt_Architecture.md#pages-adoption)。

| 用途 | 分支去向 |
|---|---|
| book_source_inventory v7 | 保持独立，按原页列出需检索的文字与需保留的图示，不接收草稿 |
| book_outline v10 | 已确认先用 [Prompt Lab 对照验证](M1_Prompt_Architecture.md#pages-adoption)取消初读的影响。实验待开展，现行流程和旧回放保留 |
| book_page_review v12 | 作为主解析，明确续题、图文和解法归属，候选图不作最终裁图证明 |
| book_page_proof v8 | 只修已有节点，按编号提供完整校样，先验证去掉重复初稿全文 |
| book_source_crops v3 | 有实际裁图才调用，每页一次。已确认[裁图异常处理](M1_Prompt_Architecture.md#pages-exceptions)，缺读、无效、重复或明确截断教学信息时只将对应图转待核对，不重识别，不中断整页解析 |
| book_source_compare v6 | 按清单核对修后内容，引用独立读数，不再整页重抄或改树，程序检查覆盖和证据，保留裁图异常核对项，未处理完不得发布 |

**第七批（新增 9 个，累计 32/47，三项优先议题已确认）。** 见[逐项审视](M1_Prompt_Architecture.md#domain-nine)、[第一单元回放](M1_Prompt_Architecture.md#domain-evidence)和[验证安排](M1_Prompt_Architecture.md#domain-adoption)。其余为建议，正式版本未变。

| 用途 | 分支去向 |
|---|---|
| book_section_intent v1 | 保留按节识别，记录示范方法、已给条件及学生自主工作。文字无法确定的图示留缺口 |
| book_section_kc v1 | 保留独立分支，核实每个结论的成立条件，取舍说明不能代替正式定义 |
| book_section_application v1 | 保留独立分支，区分教材教过的方法、可选做法和固定必备表现 |
| book_kc_pair v1 | 保留按对判断，统一单对指令，核实范围、内涵与特例 |
| book_application_pair v1 | 已确认[同目标 Task 的合并规则](M1_Prompt_Architecture.md#domain-same-task)。逐条归纳能力要求与可选做法，合并前双向检查。已确认[特例取舍](M1_Prompt_Architecture.md#domain-special-task)，先确认包含关系，只有独立培养与扩展新增能力均成立才分留，无法完整承接时不自动合并 |
| book_kc_understanding v1 | 按保留 KC 生成，逐项追溯教材，区分原例与一般条件，有实质问题保留绑定缺口 |
| book_teaching_use v1 | 已确认[预期运用知识的两种依据](M1_Prompt_Architecture.md#domain-use)。任务明确要求，或教材为本任务或同类任务明确教授、示范或推荐。仅有可行解法不关联。建议补父题、直属解答和必要的同类示范原文，隔离候选 KC 出处编号 |
| book_prerequisite v1 | 保留自动建议，精简栏目背景，按任务要求核实直接调用及教学角色，程序隔离循环 |
| book_understanding_overlap v1 | 仅启用且有候选时判断。单项完整覆盖才取消理解专项，未知或失败时保留 |

<a id="materials-review"></a>
**第八批（新增 15 个，累计 47/47，全部退出已确认）。** [逐项判断](M1_Prompt_Architecture.md#materials-fifteen)、[证据](M1_Prompt_Architecture.md#materials-evidence)和[实施边界](M1_Prompt_Architecture.md#materials-adoption)。包括实施前辅助 2 个、旧路 12 个和停用 1 个。与第一批只留追溯的 interpret_submission 分开计数。

| 用途 | 建议 |
|---|---|
| material_extraction v7 | 退出无版本作业的资料提取与修正。保留现行建树、原题入库及按节提炼 |
| domain_intake_analysis v6 | 退出旧提取定义、归类检查和手工实例分类。保留课程题库手工录题 |
| book_item_match v5 | 静态配题初筛退出新配置，保留现行任务整理函数 |
| book_item_match_check v6 | 随静态配题退出，保留旧核验结果 |
| book_assessment v8 | 移出新配置，保留新建拒绝提示和随领域模型发布的评价 |
| book_teaching v14 | 旧分章提炼退出，按节提炼失败不回退到它 |
| book_unit_evidence v2 | 旧取证退出，保留现行共用的教材节点编号 |
| book_unit_outline v5 | 旧提纲退出，不恢复 Aim |
| book_unit_draft v12 | 旧整单元草稿退出，沿用按节独立提炼 |
| book_unit_review v7 | 旧常规复核退出，保留完整稿读取 |
| book_unit_amend v9 | 旧紧凑修订退出，保留差异稿还原 |
| book_kc_catalog v8 | 旧知识目录退出，不增加现行 KC 去重的候选来源 |
| book_kc_judge v7 | 旧知识准入退出，反例留作离线验证 |
| book_task_judge v11 | 旧任务准入退出，保留历史核对项 |
| book_unit_coverage v6 | 旧覆盖检查退出，不为此重建提纲 |

**维护办法**　变更正式用途时，先核对默认版、步骤、选片和共享规则，再按正文的验证分工补一条去向。实验转正式需重新登记正式版本，不能让运行服务依赖实验目录。

<a id="adopted"></a>
## 7. 阶段 6 · 正式采用版本

**查现行版本用下表，查改造前的证据用[第 2 节](#index)。** 逐项读取[正式步骤](../../../../src/m1/server/src/deermind/bootstrap/model_catalog.py)和[用途登记](../../../../src/m1/server/src/deermind/bootstrap/prompts.py)，以正式 Purpose 的 prompt_ref 和 schema_ref 为准。第一节原 K3s 第 432 版，模型设置修订 7。版本列按「实施前 → 当前」展示，不变时只列一次。输出引用有独立版本号。指令链接指向主文件，实际选片与请求分支见[交付记录](../engineering/implementation/Prompt_Architecture_Implementation.md#phase6)。

47 个登记用途中，31 个可用于新请求（23 个主指令升版、8 个沿用），另有[15 个资料及辅助用途](#materials)退出，interpret_submission 继续停用。保留资源供历史读取。学生对话删除的是 verify_teaching 和 answer_mastery 两个步骤，未删除 student_conversation 用途。check_supply 对应两个步骤，student_conversation 对应三个步骤，故 31 个用途对应 34 步。表内版本适用于当前新受理，恢复已有工作读取原快照。

| 场景与步骤 | 用途及 Prompt 版本 | 输出引用 | 实施与验证 |
|---|---|---|---|
| 教材解析 · outline | [book_outline v10](../../../../src/m1/server/src/deermind/product/materials/prompts/book_outline/v10/instructions.md) | PageOutline v5 | [4.4](../engineering/implementation/Prompt_Architecture_Implementation.md#phase44) |
| 教材解析 · read | [book_page_review v12](../../../../src/m1/server/src/deermind/product/materials/prompts/book_page_review/v12/instructions.md) | PageReading v5 | [4.4](../engineering/implementation/Prompt_Architecture_Implementation.md#phase44) |
| 教材解析 · proof | [book_page_proof v8](../../../../src/m1/server/src/deermind/product/materials/prompts/book_page_proof/v8/instructions.md) | PageProof v3 | [4.4](../engineering/implementation/Prompt_Architecture_Implementation.md#phase44) |
| 教材解析 · inventory | [book_source_inventory v7](../../../../src/m1/server/src/deermind/product/materials/prompts/book_source_inventory/v7/instructions.md) | PageInventory v2 | [4.4](../engineering/implementation/Prompt_Architecture_Implementation.md#phase44) |
| 教材解析 · compare | [book_source_compare v6 → v7](../../../../src/m1/server/src/deermind/product/materials/prompts/book_source_compare/v7/instructions.md) | PageComparison v3 | [4.4](../engineering/implementation/Prompt_Architecture_Implementation.md#phase44) |
| 教材解析 · crop | [book_source_crops v3 → v4](../../../../src/m1/server/src/deermind/product/materials/prompts/book_source_crops/v4/instructions.md) | CropReadings v1 | [4.4](../engineering/implementation/Prompt_Architecture_Implementation.md#phase44) |
| 教材原题 · original | [book_question_read v3 → v4](../../../../src/m1/server/src/deermind/product/materials/prompts/book_question_read/v4/instructions.md) | QuestionOutcome v3 | [4.4](../engineering/implementation/Prompt_Architecture_Implementation.md#phase44) |
| 教材原题 · review | [book_question_check v3 → v4](../../../../src/m1/server/src/deermind/product/materials/prompts/book_question_check/v4/instructions.md) | QuestionOutcome v3 | [4.4](../engineering/implementation/Prompt_Architecture_Implementation.md#phase44) |
| 错题本 · recognize | [notebook_recognize v1 → v2](../../../../src/m1/server/src/deermind/product/notebook/prompts/notebook_recognize/v2/instructions.md) | OriginalRecognition v2 | [4.3](../engineering/implementation/Prompt_Architecture_Implementation.md#phase43) |
| 错题本 · solve | [notebook_solve v1 → v2](../../../../src/m1/server/src/deermind/spaces/domain/item_bank/prompts/notebook_solve/v2/instructions.md) | ProofAnswers v1 | [4.3](../engineering/implementation/Prompt_Architecture_Implementation.md#phase43) |
| 错题本 · review | [notebook_review v1 → v2](../../../../src/m1/server/src/deermind/spaces/domain/item_bank/prompts/notebook_review/v2/instructions.md) | ProofReview v1 | [4.3](../engineering/implementation/Prompt_Architecture_Implementation.md#phase43) |
| 领域模型 · intent | [book_section_intent v1](../../../../src/m1/server/src/deermind/product/materials/prompts/book_section_intent/v1/instructions.md) | SectionIntents v1 | [4.4](../engineering/implementation/Prompt_Architecture_Implementation.md#phase44) |
| 领域模型 · knowledge | [book_section_kc v1](../../../../src/m1/server/src/deermind/product/materials/prompts/book_section_kc/v1/instructions.md) | SectionKnowledge v1 | [4.4](../engineering/implementation/Prompt_Architecture_Implementation.md#phase44) |
| 领域模型 · application | [book_section_application v1](../../../../src/m1/server/src/deermind/product/materials/prompts/book_section_application/v1/instructions.md) | SectionApplications v1 | [4.4](../engineering/implementation/Prompt_Architecture_Implementation.md#phase44) |
| 领域模型 · merge_knowledge | [book_kc_pair v1 → v2](../../../../src/m1/server/src/deermind/product/materials/prompts/book_kc_pair/v2/instructions.md) | KnowledgeComparison v1 | [4.4](../engineering/implementation/Prompt_Architecture_Implementation.md#phase44) |
| 领域模型 · merge_application | [book_application_pair v1 → v2](../../../../src/m1/server/src/deermind/product/materials/prompts/book_application_pair/v2/instructions.md) | ApplicationComparison v2 | [4.4](../engineering/implementation/Prompt_Architecture_Implementation.md#phase44) |
| 领域模型 · understanding | [book_kc_understanding v1 → v2](../../../../src/m1/server/src/deermind/product/materials/prompts/book_kc_understanding/v2/instructions.md) | UnderstandingBatch v1 | [4.4](../engineering/implementation/Prompt_Architecture_Implementation.md#phase44) |
| 领域模型 · use | [book_teaching_use v1 → v2](../../../../src/m1/server/src/deermind/product/materials/prompts/book_teaching_use/v2/instructions.md) | TeachingUses v1 | [4.4](../engineering/implementation/Prompt_Architecture_Implementation.md#phase44) |
| 领域模型 · dependency | [book_prerequisite v1 → v2](../../../../src/m1/server/src/deermind/product/materials/prompts/book_prerequisite/v2/instructions.md) | Dependencies v1 | [4.4](../engineering/implementation/Prompt_Architecture_Implementation.md#phase44) |
| 领域模型 · overlap | [book_understanding_overlap v1 → v2](../../../../src/m1/server/src/deermind/product/materials/prompts/book_understanding_overlap/v2/instructions.md) | OverlapChecks v2 | [4.4](../engineering/implementation/Prompt_Architecture_Implementation.md#phase44) |
| 基准题 · types | [anchor_types v3 → v4](../../../../src/m1/server/src/deermind/product/materials/prompts/anchor_types/v4/instructions.md) | Assessment v2 | [4.2](../engineering/implementation/Prompt_Architecture_Implementation.md#phase42) |
| 基准题 · counter | [anchor_counter v2 → v3](../../../../src/m1/server/src/deermind/product/materials/prompts/anchor_counter/v3/instructions.md) | Assessment v2 | [4.2](../engineering/implementation/Prompt_Architecture_Implementation.md#phase42) |
| 基准题 · generate | [anchor_generate v6 → v7](../../../../src/m1/server/src/deermind/product/materials/prompts/anchor_generate/v7/instructions.md) | Card v3 | [4.2](../engineering/implementation/Prompt_Architecture_Implementation.md#phase42) |
| 基准题 · solve | [anchor_solve v3 → v4](../../../../src/m1/server/src/deermind/product/materials/prompts/anchor_solve/v4/instructions.md) | Solve v3 | [4.2](../engineering/implementation/Prompt_Architecture_Implementation.md#phase42) |
| 基准题 · review | [anchor_review v7 → v8](../../../../src/m1/server/src/deermind/product/materials/prompts/anchor_review/v8/instructions.md) | AnchorAudit v2 | [4.2](../engineering/implementation/Prompt_Architecture_Implementation.md#phase42) |
| 选题补题 · bank、check | [check_supply v23 → v24](../../../../src/m1/server/src/deermind/spaces/domain/prompts/check_supply/v24/instructions.md) | QualityChecks v5 | [4.2](../engineering/implementation/Prompt_Architecture_Implementation.md#phase42) |
| 选题补题 · generate | [generate_supply v20 → v21](../../../../src/m1/server/src/deermind/spaces/domain/prompts/generate_supply/v21/instructions.md) | GeneratedQuestions v5 | [4.2](../engineering/implementation/Prompt_Architecture_Implementation.md#phase42) |
| 选题补题 · solve | [solve_supply v5 → v6](../../../../src/m1/server/src/deermind/spaces/domain/prompts/solve_supply/v6/instructions.md) | IndependentSolutions v3 | [4.2](../engineering/implementation/Prompt_Architecture_Implementation.md#phase42) |
| 学生交互 · reply、help、summary | [student_conversation v43 → v45](../../../../src/m1/server/src/deermind/spaces/interaction/prompts/student_conversation/v45/instructions.md) | ReplyCandidate v25 | [4.1](../engineering/implementation/Prompt_Architecture_Implementation.md#phase41)、[4.2](../engineering/implementation/Prompt_Architecture_Implementation.md#phase42) |
| 学生交互 · greeting | [growth_greeting v1](../../../../src/m1/server/src/deermind/spaces/interaction/prompts/growth_greeting/v1/instructions.md) | Greeting v1 | [4.1](../engineering/implementation/Prompt_Architecture_Implementation.md#phase41) |
| 学习评价 · teaching | [interpret_teaching v5 → v6](../../../../src/m1/server/src/deermind/spaces/evaluation/prompts/interpret_teaching/v6/instructions.md) | TeachingInterpretation v1 | [4.1](../engineering/implementation/Prompt_Architecture_Implementation.md#phase41) |

**读表限制。** 采用版本只说明正式运行选择。第 5 阶段实际调用其中 16 个用途，其他用途按分支查看离线、前批实测或暂缓记录。三项节级提炼继续 v1。旧版独立题的选片、指令和输出结构不得由当前表反推。

## 修订记录

| 版本 | 日期 | 变更 |
|---|---|---|
| v0.1 | 2027-01-01 | 建立阶段 0 逐用途、版本、选片、共享关系和实验清单。 |
| v0.2 | 2027-01-01 | 区分指令可读与实验可信度，补充旧版例外和分支评审方法，保留原始登记清单。 |
| v0.3 | 2027-01-01 | 登记阶段 2 第一批四个用途的建议去向，正式版本和基线清单未变。 |
| v0.4 | 2027-01-01 | 登记教学规则复核取消决定，保留 v43 调用清单作为实施前基线。 |
| v0.5 | 2027-01-01 | 同步判题取消外部帮助判读的决定，保留阶段 0 基线。 |
| v0.6 | 2027-01-01 | 登记取消独立评价跟进调用和教师按需查询的决定，保留正式基线。 |
| v0.7 | 2027-01-01 | 登记阶段 2 第二批五个基准题用途的建议与验证入口，累计审视 9/47。 |
| v0.8 | 2027-01-01 | 同步初判、反查的排除依据与裁决条件，保留现行版本记录。 |
| v0.9 | 2027-01-01 | 登记盲解分流、人工修订与误报重跑的确认结论。 |
| v0.10 | 2027-01-01 | 登记选题与补题三个用途的评审建议、离线证据与验证要求，累计审视 12/47。 |
| v0.11 | 2027-01-01 | 更新正式检测的整题逐项复核决定，保留现行用途和版本基线。 |
| v0.12 | 2027-01-01 | 同步临时题淘汰、修正与重试规则，标记第三批两项优先议题已确认。 |
| v0.13 | 2027-01-01 | 明确原题求解触发条件，登记错题本三个用途的建议去向，累计审视 15/47。 |
| v0.14 | 2027-01-01 | 同步错题局部更正和求解失败分流的确认结论。 |
| v0.15 | 2027-01-01 | 登记教材原题初读和复核的建议去向，累计审视 17/47。 |
| v0.16 | 2027-01-01 | 同步教材原题与讲解材料的划分规则，复核变更提醒待讨论。 |
| v0.17 | 2027-01-01 | 同步教材原题复核变更提醒的确认结论，标记第五批两项优先议题已确认。 |
| v0.18 | 2027-01-01 | 登记教材解析六个用途的建议去向，区分候选图、校对前裁图和最终裁图，累计审视 23/47。 |
| v0.19 | 2027-01-01 | 同步原页初读验证方案，现行用途保留，待对照实验后决定去留。 |
| v0.20 | 2027-01-01 | 同步裁图异常处理与最终对照的职责，标记第六批两项优先议题已确认。 |
| v0.21 | 2027-01-01 | 补充领域模型提炼九个用途的材料边界和建议去向，累计审视 32/47。 |
| v0.22 | 2027-01-01 | 同步知识运用任务同目标合并规则，区分待讨论的特例与通用任务。 |
| v0.23 | 2027-01-01 | 同步特例与通用 Task 的取舍及待核条件。 |
| v0.24 | 2027-01-01 | 同步预期运用知识的判断依据与第七批进度。 |
| v0.25 | 2027-01-01 | 补齐第八批逐项去向，依据实际入口将两项静态配题从辅助改列旧路。 |
| v0.26 | 2027-01-01 | 同步第八批 15 个用途全部退出，区分实施前基线和阶段 2 去向。 |
| v0.27 | 2027-01-01 | Prompt 架构阶段 2 评审通过，阶段 3 工程设计与验证准备待评审。 |
| v0.28 | 2027-01-01 | 新增 47 个用途的用例、补验位置与第一节验证边界，保留现行版本列。 |
| v0.29 | 2027-01-01 | Prompt 架构 3A 已通过，3B 完成第一节离线对照，待评审。未重置环境、未付费。 |
| v0.30 | 2027-01-01 | 3B 已通过。登记 4.1 公共路径、第一节重建、学生实测、预算与验收边界。 |
| v0.31 | 2027-01-01 | 4.1 评审通过。登记 4.2 基准题与供题改造、第一节对照、预算及剩余验收。 |
| v0.32 | 2027-01-01 | 4.2 评审通过。登记 4.3 错题本改造、第一节对照、成本及原 K3s 验证。 |
| v0.33 | 2027-01-01 | 4.3 评审通过。登记 4.4 教材与领域模型改造、第一节对照、保留项及原 K3s 结果。 |
| v0.34 | 2027-01-01 | 4.4 评审通过。登记 4.5 历史用途退出、配置切换和第一节零外发验证。 |
| v0.35 | 2027-01-01 | 4.5 评审通过。登记阶段 5 第一节联合验收、两项修复、成本和未验证范围。 |
| v0.36 | 2027-01-01 | 阶段 5 评审通过。阶段 6 核对第一节采用版本、验证边界和教学反馈交接，待评审。 |
| v0.37 | 2027-01-01 | Prompt 架构阶段 6 评审通过，按第一节范围收尾，教学反馈专项接续 D02。 |
