# M1 学生交互实施设计 · 数据与数据库变更

> **文档性质** M1 学生交互工程设计分册<br>
> **版本** v0.8<br>
> **状态** 已有课程索引和基准引用。学生侧变更为实施设计，真实联调按[整体规划](../../Delivery_Plan.md#m1-roadmap)验收。<br>
> **上游依据与基线** [学生交互实施设计](Student_Interaction_Implementation.md)工作稿，专项基线及迁移版本见下文。<br>
> **维护与评审** Codex 编写及自检，产品负责人评审。<br>
> **写作规范** [设计文档规范 v1.1](../../../../../top/DeerMind_Design_Document_Standard_v1.1.md)、[系统设计文档规范 v1.0](../../../../../top/DeerMind_System_Design_Writing_Standard.md)<br>
> **更新日期** 2026-12-26<br>
> **修订说明** 补充练习余量、检测备选、按项照片范围和迟到反馈的归属。<br>
> **查阅路径**：[系统总册](../../System_Design.md) · [工程目录](../../README.md)。本册列出拟议的数据结构变更。对照对应工程基线核实落地情况。 [学生交互实施](Student_Interaction_Implementation.md) · [数据库总册](../../Database_Design.md) · [实施与验收](../../Delivery_Plan.md#m1-roadmap)。

---

业务依据为[交互活动 v0.121 §8.11–16](../../../design/interaction/Interaction_Activities.md#811-原型通过后哪些设计还不能直接实施)、[§10–11](../../../design/interaction/Interaction_Activities.md#10-从原型到正式系统的实施设计)和[检索 v0.45 §14](../../../design/Retrieval_Scenarios.md#retrieval-implementation)。

迁移链已到 [0059 基准题](../../../../../../src/m1/server/migrations/versions/0059_anchors.py)，前一版为 [0058 课程检索](../../../../../../src/m1/server/migrations/versions/0058_course_retrieval.py)。本册标明可复用结构，其余新增字段、约束及运行参数为设计提案。客户端字段见[交互合同](Student_Interaction_Contracts.md)，模型输入与依据见[AI 分册](Student_Interaction_AI.md)。

## 1. 数据归属与约定

[数据库总册](../../Database_Design.md)保留公共约定。未变字段沿用[产品](../../database/Business_Product.md)、[交互](../../database/Business_Interaction.md)、[领域](../../database/Business_Domain.md)、[评价](../../database/Business_Evaluation.md)和[运行](../../database/Business_Runtime.md)分册。实施验证通过后再统一修订数据字典。

| 所有者 | 本次修改或新增 | 写入责任 |
| --- | --- | --- |
| product | 目标、空间采用和课程就绪依据移除指引 | 核对本人空间、目标与采用版本，维护请求收据 |
| interaction | 当前路径、活动及消息、两层记忆、题单、题卡、帮助、图片和原答 | 记录实际发生的交互，决定当前允许的操作 |
| domain | 示范、只反馈练习的供题请求与实例允许无 Task，新增题目派生关系 | 固定题版、供题检查及生成来源 |
| evaluation | 扩充评价输入内的逐问依据 | 独立核验资格，写入评价结果，沿用掌握度算法 |
| runtime | 复用事实、文件、执行记录，扩展已有课程检索表及更新机制 | 提供事务及文件能力，System 保障交接，Retrieval 在独立事务按所有者提供的片段更新检索数据 |

本册省略表名前缀时均指 `interaction`。字段默认非空，`?` 表示可空。标识用 `uuid`，序号和修订用 `bigint`，修订从 1 开始。时间用 `timestamptz`，按服务端时钟写入。`jsonb` 中的引用由所属模块校验对象、版本和范围。跨空间拼接即使单个外键存在也须拒绝。

以第 8 页身高题为例，教材位置解释当时看的材料，`task_use_id` 区分昨天和今天的两次出题，`unit_key` 指向本次求爸爸身高的一问。查昨天的照片要沿昨天的用题和提交取原件，不能用当前题版替换。

**事实与当前值。** 业务事件携带可重放的数据和原件引用。身份、修订、消息、提交等记录只追加，保留 `source_event_id uuid` 及其索引。当前指针、题单进度和检索表可更新。凭据与未交图片登记是运行数据。页面布局、阅读位置和本地草稿不写成活动事实。

## 2. 空库初始化与指引移除

沿用迁移链，在届时最新版本（本次核对到 0059）后追加正向迁移。下列步骤针对本次空库，不改旧迁移文件，不设计存量转换或兼容读取。基线见[0025](../../../../../../src/m1/server/migrations/versions/0025_activity_configs.py)、[0047](../../../../../../src/m1/server/migrations/versions/0047_course_catalog.py)和[0049](../../../../../../src/m1/server/migrations/versions/0049_activity_guides.py)。

1. 从 `activities` 和 `context_bundles` 各移除 `num_nonnulls(config_ref,guide_ref)=1` 检查、两条外键以及 `config_ref`、`guide_ref` 两列。移除历史查询按指引过滤的条件。
2. 去掉 `product.learning_target_version.activity_guides`、`product.space_adoption.use_activity_guides`。不再把指引写进目标基准、就绪检查、课程快照或其摘要。保留采用的教材、已发布模型、目标范围与评价依据。
3. 删除 `product.activity_guide`、`config_heads`、`resolved_configs`，再删除 `blueprint_revisions`、`rule_revisions`、`strategy_revisions`、`binding_revisions`。逐项核对引用，不使用级联删除。同步撤销专用事件写入、投影、权限和装配。
4. [上下文和决策](../../../../../../src/m1/server/migrations/versions/0030_teaching_decisions.py)保留 `run_ref`、材料、遗漏、提议、验证结果与实际动作。`purpose text` 表示这次执行用途。用执行引用追到内置 Prompt 的实际版本和片段顺序。允许由触发事件产生决策，模型未参与时 `ai_candidate_ref` 为空。

应用角色仅获必要的查询、插入和指定列更新权。删除临时数据及撤销检索记录限于专用操作。只给迁移或维护角色建表、安装扩展和置换投影的权限。核对数据库角色可执行的语句和代码内的模块写入白名单，两者分别验收。

## 3. 当前活动、消息与教学现场

### 3.1 当前路径

沿用[活动历史 0029](../../../../../../src/m1/server/migrations/versions/0029_activity_history.py#L52)和[交互事实](../../../../../../src/m1/server/src/deermind/spaces/interaction/conversation_facts.py#L105)。

| 表 | 字段或约束变化 | 读取与校验 |
| --- | --- | --- |
| `space_runtime` | 保留主键 `scope_id`、`current_leaf_ref` 及同空间外键。增加 `path_revision bigint DEFAULT 0` | 0 只允许未初始化且无叶节点。正数必须有当前叶节点。路径、当前教学现场或允许回应的对象改变时同事务递增。`turn_epoch` 仍用于排除旧输入工作 |
| `activities` | `type text` 仅 `teaching / free_chat / detection`。`first_message_ref uuid?`。增加 `background jsonb?`，含简述、来源及必要材料 | 保留根、父、空间和采用引用。仅教学可作父活动。只可附着到本树当前节点，创建后不能换父或换根 |
| `activity_revisions` | 增加 `teaching jsonb?`、`pending_response jsonb?`，扩充 `return_point jsonb?` | 仅教学有教学内容。保留 `(activity_id,revision)` 主键，`activity_heads` 指向最新修订。每次追加核对前一修订 |
| `space_runtime` | 增加 `home_suggestion_ref uuid?` 指向 `decision_records.decision_id` | 同空间最多一条在用建议。决策保存理由、入口和依据版本。依据失效即撤下，迟到结果须复核依据。刷新仅回读 |

首次明确进入空间时，缺少运行行则先按主键插入，冲突时读取已有行。锁定后只在修订为 0 时创建无消息的空交谈与首条路径修订。重复进入和普通查询都不另开活动。路径变更事件保存新叶节点和路径修订，推荐变更另存决策引用或撤销原因，不能只更新运行表。

每棵树至多有一个待续叶节点。由叶沿 `parent_id` 追到根，未结束的祖先依次等待子活动。切换主线时将原教学叶改为 `paused`，保留上层 `waiting_child`。关闭临时交谈时先记父教学去向。根交谈结束后不再恢复。检测没有暂停状态。结束且无下一去向时同事务新建空交谈。

### 3.2 消息只归属一次

- `inputs.input jsonb` 增加入口、预期路径修订、操作目标及修订、所回应建议或待办引用、教材定位。定位固定教材版、页、节点或归一化矩形。矩形四边在 [0,1] 内且宽高为正。
- `messages` 保留 `UNIQUE(scope_id,message_seq)`。`message_assignments.message_id` 仍为主键。投影在同一事务写消息和唯一归属，检查消息与活动同空间且与事件中的活动一致。仅有外键不能保证每条消息都有归属，提交前须检查本次新增消息无缺项。
- 首页每次新发送均另建交谈，含独立阅读首次提问。原话在受理时归属。活动内请求转移仍归原活动，教师回复在实际保存时归目标活动。静默仅存决定和处理结果。没有真实消息不插占位文字。
- 首消息为空时，经归属表按最小 `message_seq` 定位。沿用根分页和子活动索引，增设 `activities(scope_id,root_id,activity_id)`。按根去重后，依根开始时间和根编号倒序分页。回看不改变顺序。首页和记录使用同一断点。

### 3.3 教学修订的最少内容

| 位置 | JSON 成员及含义 | 提交约束 |
| --- | --- | --- |
| `teaching` | `purpose` 非空文字，说明本次要做到什么程度。`plan` 可空，有计划时按顺序列步骤键及内容，`current_step` 可空 | 当前步骤必须在计划中。调整只改变后续安排，已完成部分按历史修订和实际交互查回 |
| `teaching` | `task_use_ref` 可空，`agreements` 列有效约定及原话出处，`resume_context` 记接回时的结果和未解决问题 | 约定和续答位置立即写入。已交题不能重新成为待答题。题卡提交后仍可等待对讲解的确认 |
| `pending_response` | 唯一回应键、待回应消息片段或题卡引用、允许选择的动作及目标 | 按活动修订消费一次。学生改口或活动关闭即失效。等待学生不增设活动状态。即时回应字段不依赖记忆提取 |
| `return_point` | 沿用父活动修订、节点，增加约定去向和同意依据引用 | 只对返回所需内容赋值。显式请求、采纳建议和无需确认的转移分别记实际依据，不伪造同意 |

## 4. 活动记忆与学习空间记忆

活动沿用[0037](../../../../../../src/m1/server/migrations/versions/0037_interaction_memory.py)的 `memory_revisions`、`memory_heads`。按空间、活动和 `entries / summary` 分头保存。摘要仅压缩上下文。空间记忆按条更新，不借空交谈存放。

| 新增表或列 | 字段 | 约束与索引 |
| --- | --- | --- |
| `space_memory_revisions` | `scope_id uuid, memory_id uuid, revision bigint, state text, content jsonb, basis_message_seq bigint, created_at timestamptz, source_event_id uuid` | 主键 `(scope_id,memory_id,revision)`。状态限 `open / resolved / withdrawn`。依据序号为正。按空间和依据序号索引 |
| `space_memory_heads` | `scope_id uuid, memory_id uuid, revision bigint` | 主键 `(scope_id,memory_id)`，三列联合外键指向同一空间同一条目修订 |
| `space_runtime` | `memory_through_seq bigint DEFAULT 0` | 指向已按顺序处理完的连续消息上界，不超过 `last_message_seq`，不能用最近一条已提取记忆替代 |

扩充[记忆条目](../../../../../../src/m1/server/src/deermind/spaces/interaction/memory_facts.py#L36)的自然语言内容、适用情形、来源消息与片段、解决或撤回依据。空间条目以 `memory_id` 定位，活动内沿用 `entry_id`。修改须比对旧修订并追加下一版。解决或作废后退出当前查找，保留原修订。

实际交流保存后，按空间顺序处理已结束的交互。记录来源、处理上界和无变化或变更结果。一次事务追加条目、切换头、登记记忆变更的可靠投递并推进连续上界。检索处理器在提交后读取当前修订。无变化只推进处理上界，不触发索引更新。仅程序回执跳过提取。失败保留待处理区间，不得越过尚未处理的原话。

新一轮先到时，按权限补读尚未处理的相关原话。过期结果不能覆盖新约定，须重读后再判。子活动只带入必要背景，父活动按返回依据接回。不通过记忆改写教学计划、原话或评价。

## 5. 供题、派生关系和实际出示

### 5.1 供题及题库

- 调整[供题事件](../../../../../../src/m1/server/src/deermind/abstractions/task_supply.py#L15)及[题目实例](../../../../../../src/m1/server/src/deermind/spaces/domain/public.py#L923)的结构校验。课程场景必带 `course_id`、用途和用题需求。示范、只反馈练习允许 `task_ref`、`assessment_constraints_ref` 为空，方法、方面引用可为空列表。正式评价必须精确指向目标内一个 Task 版本及一个启用方面，取题和采用时均校验。 指定题型和数量的练习在首次索题前以原输入及修订保存各项要求。计划引用同一需求，按需求项与已出示的不同用题 ID 计算剩余量。只计该项的有效练习出示，改口或取消后拒绝旧修订结果。
- 调整 `domain.object_version.content` 的实例载荷与供题输入工件。[供题批次](../../../../../../src/m1/server/migrations/versions/0031_task_supply.py)按触发事件唯一。`items` 保留首选整题实例、来源题版与核验，缺口写 `unfilled`。检测批次另以有序 `alternative_refs` 指向本组合已核验的备选整卡及依据。备选不计供题数量、已采用题或接触。有取证意图时按已发布的目标及 Task 固定依据。独立与迁移记录实际卡指纹、有效基准角色、修订、题版及同构证据。迁移另存独立参照和相对它的变化，接触记录单独核对。复用 0059 的 `domain.anchor_reference` 查发布引用，`product.anchor_batch` 和 `product.anchor_history` 中的草稿和审核记录不能代替有效引用。按[联合设计 §3](../Joint_Implementation_Design.md#L45)核对发布历史。
- 新增 `domain.item_derivations`，只记录明确基于某道原题生成的事实。沿用[题库](../../../../../../src/m1/server/migrations/versions/0052_course_item_bank.py#L16)的 `generated_from` 作生成去重依据，不能用它代替原题版。

| 派生关系字段 | 约束 |
| --- | --- |
| `course_id uuid, item_id uuid, version bigint, origin_item_id uuid, origin_version bigint` | 主键 `(item_id,version)`。两端分别以课程和题号引用 `domain.bank_entry`，以题号和版本引用 `domain.object_version`。禁止自指 |
| `kind text, change_note text, source_event_id uuid` | 以来源整题题版建立派生关系。`kind` 限 `isomorphic / transfer`。变化说明非空。派生类型只记相对原题的变化，不决定当次计分方面。按 `(course_id,origin_item_id,origin_version,kind)` 索引 |

[生成落库](../../../../../../src/m1/server/src/deermind/spaces/domain/supply_generation.py#L524)针对运行时临时题，在当次核验通过并采用时幂等登记题版、待核验状态和确有的派生关系。经管理员确认的基准题随模型发布即为已核验。来源跟随生成时的版本。后续修订按题目身份追溯，复用须通过题库核验并核对当前供选版的整题内容。原题可对应多个派生题。跨学生仅共享题目，不附带作答、记忆或评价。

### 5.2 一次用题

沿用[0032](../../../../../../src/m1/server/migrations/versions/0032_teaching_tasks.py#L13)。`task_uses.task_use_id` 标识一次实际发题，同题再次出示生成新编号。待选候选和已准备的题单均不生成用题。保留 `provided_message_ref`，发题消息和题卡同事务写入。将原 `method_conditions` 中混存的判定材料和目标拆成下列两列，方法依据随反馈材料保存。同步调整[评价取材](../../../../../../src/m1/server/src/deermind/spaces/interaction/evaluation_basis.py#L125)，移除旧字段和多目标读取。

| 变更 | 数据与约束 |
| --- | --- |
| `task_uses.statement jsonb` | 将[原载荷](../../../../../../src/m1/server/src/deermind/spaces/interaction/teaching_questions.py#L218)的 `question_card` 归入题面。固定整题题型、当时可见的公共题干、原顺序的全部小问、公开作答配置和配图。小问键沿用 `questions[].key`，本卡唯一。增设 `(scope_id,activity_id,prepared_at)` 索引 |
| `task_uses.feedback_basis jsonb` | 记录题版、判定材料、核验引用及反馈时机。私有解法和答案不进入学生题面 |
| `task_uses.assessment_target jsonb?` | 为空时不取证。非空时含目标项、Task 版本、方面及依据引用。检测必须有目标，示范不得有目标。保留检测轮次和题项引用的成对约束 |
| `help_facts` | 沿用[0035](../../../../../../src/m1/server/migrations/versions/0035_detection_help.py)两阶段。`provided` 须指实际回复片段，影响待答题时逐卡登记 `task_use_id`。增加 `unit_keys text[]` 指明范围，整题列全部实际键。尚不能定位的片段保留原话与疑因。保留按使用、阶段与时间的索引 |

以发题事实固定实际提供的可见范围，客户端[显示回执](../../../../../../src/m1/server/migrations/versions/0036_teaching_provision.py#L41)只补充呈现情况。按本空间当次用题查齐整题接触，核对原题版、规范化可见内容哈希及原文（统一运算符旁排版空白，保留图表布局）、有序图片和已给步骤。整题出示后即使只答左问仍记整题已见，右问漏答单列。旧记录按当时实际展示的范围核对。按空间、学生和 Task 读取最近实际出示的迁移评价类型作为轮换依据。题单准备和只反馈练习不推进轮换。

求助请求与实际帮助分开。补讲返回仍引用原用题。提交按范围事件序号取齐发题至受理间的相关帮助，保留可能相关但尚未分类的片段供评价逐段核对。中性说明不影响独立资格。确有实质帮助或核对后仍存疑仅反馈。提交后讲评不改变此前的帮助依据。

## 6. 逐问原答与图片

### 6.1 上传和原件

新增 `answer_images`。登记、流式写入、读取均复核账号、空间、题卡和检测页权限。上传登记引用实际小问，只允许同次用题的其他实际小问复用。

| 字段 | 约束与用途 |
| --- | --- |
| `image_id uuid, request_id text, account_id uuid, scope_id uuid, task_use_ref uuid, unit_key text` | `image_id` 主键。`UNIQUE(scope_id,request_id)` 防重复登记。题卡外键指 `task_uses.task_use_id`。核对账号是空间本人，登记的小问在本卡内 |
| `media_type text, byte_count bigint, sha256 text, staged_key text?, expires_at timestamptz?, status text` | 大小为正，摘要限 64 位小写十六进制。暂存位置由服务端生成且唯一。`pending / ready / bound / expired`。仅前两种状态要求非空到期时间并按 `expires_at` 建部分索引 |
| `submission_id uuid?, file_ref uuid?` | 同时为空或同时有值。绑定时分别引用 `submissions` 与 `runtime.file_objects`，不再过期。按 `(task_use_ref,image_id)`、非空 `submission_id` 索引 |

1. 登记拟上传文件的类型、长度和摘要。事务外限流写入隔离暂存区，校验实际摘要、解码、尺寸及用途。成功后锁行复核有效性再转 `ready`。同编号同内容重传返回原状态，不覆盖其他字节。
2. 提交前在事务外把已核验文件准备到受保护的不可变位置并验证可读。提交事务锁定本卡所用图片，复核摘要、归属及未过期、未绑定状态。复用[文件登记](../../../../../../src/m1/server/migrations/versions/0003_file_objects.py)中的 `fact` 类别，登记文件、写原答、转 `bound` 同成同败。正文记录 `image_id` 和 `file_ref`，不存访问令牌、永久链接或图片字节。
3. 共用一图只登记一份原件。事务失败后先查收据，未登记的孤立字节经核对无引用、无进行中提交后清理。清理任务锁定过期暂存行并复核未绑定，再标记过期、回收字节。仅移除某一问的草稿引用不能删图。
4. 原答与历史读取从提交取文件引用，已绑定图片关系可由提交内的附件清单恢复。管理员的事件读取权不包含照片读取权。按[合同 §7](Student_Interaction_Contracts.md#71-图片入口)试行 JPEG、PNG 每张最多 32 MiB、2400 万像素，每题最多 6 张不同照片，未绑定件自登记起暂存 24 小时。过期后重新登记，已绑定原件不适用临时期限。

### 6.2 整题只交一次

保留 `submissions.submission_id` 主键。原约束 `UNIQUE(source_input_ref,task_use_ref)` 允许换输入再次提交，改为 `UNIQUE(task_use_ref)`。校验使用、活动、空间、采用版及轮次一致。`round_ref` 在表中对应 `round_id`。同请求重试只回读原提交，另一个请求不得覆盖原答。

| 位置 | 保存内容 |
| --- | --- |
| `answer.parts[]` | 按冻结整卡顺序保存每问的原始作答项值和本问照片引用 `image_ids` 和可选的 `image_targets` 映射。键、值类型及校验沿用[题型专项工程设计 §4.2](../Question_Types_Implementation.md)，不能用显示序号替代键 |
| `answer` 的附件和留空信息 | 附件清单按图去重并保留文件引用、摘要、类型、长度及来源小问。保存确认的空缺位置及对应提交摘要，摘要覆盖每问的照片范围。共用原图不能覆盖各问自己的关联。回显仅返回合同内字段 |
| `help_basis jsonb` | 保存截至受理的用题、帮助片段、依据上界及核对结果。依据读取不全时保留原因，不能推定独立完成 |

全空拒绝。部分留空须确认同一快照及空缺位置。漏答和已答内容错误分别记录。上传中、失败或外题图片均拒绝，学生明确移除后重新校验。提交、收据、关轮及进度同事务完成。未登记反馈执行时回执的 `feedback_runtime_ref` 为 `null`。`answer_feedback` 仍按 `(submission_id,run_ref)` 去重，程序核对的客观结论按原提交和问键固定。反馈失败只重做反馈，迟到结果须匹配原检测、原轮和用题，不能更改当前进度或再发提交事件。

[评价输入](../../../../../../src/m1/server/migrations/versions/0038_evaluation_input.py)按空间和触发事件唯一，输入内固定提交、小问、作答项原值及相关附件引用。选择和判断从该项原值回读，不从摘要解析选项或布尔值。照片证据按提交时的问及范围校验，原件加载失败先恢复读取。无法辨认与明确未满足分别判定。沿用[评价顺序](../../../../../../src/m1/server/src/deermind/spaces/evaluation/sequence.py#L16)，无资格也要结束该项处理，不新增掌握证据。晚到评价只补原题结果。

## 7. 题单、轮次和检测页面

### 7.1 准备与确认

保留[题单三表](../../../../../../src/m1/server/migrations/versions/0033_detection_plans.py)和[轮次两表](../../../../../../src/m1/server/migrations/versions/0034_detection_rounds.py)。准备期间使用原活动身份。确认后 `detection_id` 等于新检测的 `activities.activity_id`，不得改写原来源。

| 对象 | 字段及约束变化 |
| --- | --- |
| `detection_plans` | 受理时以 `plan_id` 作为 `preparation_id`，保留 `activity_id` 指来源活动。增加 `source_input_ref uuid UNIQUE` 指首次准备输入。按 `(scope_id,activity_id,created_at)` 查原准备 |
| `space_runtime` | 新增 `preparation_ref uuid?` 指当前有效准备的 `inputs.input_id`。输入载荷固定 `preparation_id`、正整数修订、原准备引用、来源修订及选择范围。每次改范围登记新输入并推进修订，锁内核对前一引用 |
| `plan_revisions` | 保留 `(plan_id,revision)` 主键。增加 `source_revision bigint, requested_scope jsonb, selection_basis jsonb`，记录来源活动修订、学生原话、明确限定、目标交集和取舍依据 |
| `plan_revisions.items` | 有序数组，`item_id text` 在本版内唯一。每项固定一项 Task 版本、一个已启用方面及最终选中的整题引用。按本版顺序从供题批次选择，保存选中题及其核验引用，备选只在准备记录中回读。迁移保留本次所选类型以便重试复用，不拆分掌握概率。按任务与方面去重，保持复测沿用原方面。缺口写 `gaps`，不进入题量 |
| `plan_progress` | 增加 `detection_id uuid? UNIQUE, progress_revision bigint, system_unmeasured_items jsonb DEFAULT []`。保留 `(plan_id,plan_revision)` 主键和 `cancelled_items`。外键引用检测活动，应用校验同空间和类型 |
| `detection_rounds` | `activity_id` 等于进度中的检测编号。沿用 `UNIQUE(plan_id,plan_revision,item_id)` 和 `UNIQUE(task_use_ref)`。按 `activity_id` 索引。题卡到轮次外键仍延迟到提交时检查 |
| `round_revisions` | `state` 收窄为 `open / closed`。仅提交关闭时 `submission_ref` 非空。按 `round_id` 为 `state='closed'` 建唯一部分索引，禁止两次关闭。关闭后禁止追加修订 |

准备意图登记后释放数据库锁，供题在事务外完成。未完请求保留同一学生的交互占用，准备成功或失败后释放。按当前准备输入及其 `input_results` 读取 `preparing / ready / unavailable`。未完成或无题时 `plan_ref` 为空，缺口随处理结果保存。可开测时才追加 `plan_revisions` 和 `prepared` 进度，`plan_ref={plan_id,revision}` 沿用本次准备编号及修订，允许跳过未成单的修订。文字确认用 `confirmation_ref` 指向已采纳的决策，决策必须引用学生原话和所确认的题单版本。

预览后取消或改口立即清空或替换 `preparation_ref`，已备妥时将旧进度置 `cancelled / superseded`。迟到结果只能补原处理记录。确认锁定仍有效的准备输入和对应题单，同时核对所选题、采用版、来源和缺口。确认后清空准备指针。

开测把 `confirmed_by_input`、`detection_id` 一次写定，建立检测、原页凭据、首轮和首张题卡，置 `confirmed`。首轮失败全部撤销。增加 `plan_progress(plan_id) WHERE detection_id IS NOT NULL` 唯一索引，防止换版重复开测。结束后新检测使用新题单。

### 7.2 按题项核算

每次推进对比预期 `progress_revision` 并递增。同一时间仅有一个 `current_round_ref`，指向本版当前开放轮次。关轮后清空，仍有余题时等学生明确继续。通过题项结果集合定位下一项，不按已开轮数推算。

| 最终结果 | 唯一依据 |
| --- | --- |
| 已提交 `submitted` | 关闭轮次指向原提交。等待评价仍属已提交 |
| 已跳过 `skipped` | 已确认跳过的关闭轮次，无提交 |
| 系统未测 `system_unassessed` | `system_unmeasured_items` 按 `item_id` 记录失败依据和原因。未开轮不出示，已开轮须同步关闭，保留原用题 |
| 中断未测 `interrupted` | `cancelled_items` 仅列确认中断时尚无结果的题项和原因。当前有开放轮次则同步关闭 |

四组键均须来自本版且互斥，结束时并集等于全部确认题项。进度数组内的键由投影器逐项验重。系统未测或中断所对应的关闭轮次只作佐证。全部处理完为 `finished`，中断余项为 `cancelled`。已开测和准备期取消通过 `detection_id` 区分。整单结果消息保留检测和题单引用，按题项原顺序合并评价结果。迟到评价不重写原消息或进度。

### 7.3 同空间只允许一个检测页面写入

新增运行表 `detection_pages`，仅保留有效检测。`scope_id uuid` 为主键，`detection_id uuid UNIQUE`，联合外键指 `activities(scope_id,activity_id)`。`page_generation bigint` 为正，`credential_hash bytea` 为 32 字节摘要，`updated_at timestamptz` 只用于排查。页面明文凭据不进数据库、收据、事件、日志或工作流参数。摘要只留在运行表。

- 首次开测由原页生成随机凭据，服务端存绑定账号、空间、检测及代次的摘要和代次 1。开测与换代收据只给检测编号、进度及代次，不能授权。检测页相关读取、上传和写操作分别校验本人、空间、有效检测、代次和摘要。
- 刷新换代须核验原页接续条件，以旧代次及摘要作条件，原子换入新摘要并递增。影响零行则拒绝。响应遗失以原请求号查结果，再以新凭据核验。断网重连且仍在同一文档时沿用有效代次。
- 不能仅凭复制的浏览器缓存区分原页与新页。依据不充分时不授予续答。其他窗口只读占用提示及允许的收据，可以携带检测编号和所见进度修订明确确认中断，不能借此读题或接管。
- 关轮、提交、换代和中断遵循同一锁序。终结检测的事务删除凭据行。失联、超时或单次卸载通知都不能自动中断。重放后若检测尚未结束但凭据丢失，只允许重新核对或明确中断，不自动签发。

## 8. 可重建的检索表

### 8.1 一张表同时承载文本和待编码状态

[0058](../../../../../../src/m1/server/migrations/versions/0058_course_retrieval.py)已在业务库定义 `runtime.retrieval_entries`，一张表保存检索片段和编码状态。另一张 `runtime.retrieval_updates` 按 `owner, scope_id` 合并教材或题库的刷新安排，保留事件、重试和错误。表内现有范围仅为课程，下表将个人范围列作拟扩展项。沿用[检索底座](../../foundations/Retrieval_Foundation_Design.md)，部署前复验 pgvector、恢复环境和权限。

| 字段 | 定义 |
| --- | --- |
| `entry_id uuid` | 主键，供领取和稳定排序使用 |
| `scope_kind text, scope_id uuid, object_kind text` | 0058 仅允许 `course` 下的 `material / kc / task / item`。接入空间记忆和学习历史前须同步扩展两项检查约束，新增 `learning_space` 范围并从源记录核定归属 |
| `source_key text, version_key text, part_key text` | 三者非空，分别标识对象、采用版或当次发生、命中片段。与上述范围、类型共六列唯一。可变对象使用稳定身份，当前修订另存 |
| `source_revision bigint, source_refs jsonb, occurred_at timestamptz` | 保存来源修订或同范围事件序号、可回读引用及业务时间。历史时间不采用编码完成时间 |
| `usage text, search_text text, expressions text[], context jsonb` | 区分公开题面、私有答案、解法、记忆、原答等用途。保留可查文本、规范化完整算式、必要前文、图意及原件定位。无算式用空数组 |
| `content_hash text, model_key text?, embedding vector(512)?` | SHA-256 十六进制摘要覆盖实际编码内容和处理规则。模型键固定编码器、量化文件、分词器、归一化与查询指令版本 |
| `status text, next_attempt_at timestamptz?, attempts integer DEFAULT 0, error_kind text?` | 状态限 `text_only / pending / processing / ready / failed`。次数非负，错误只存类别。失败仍可按文字查找 |
| `lease_id uuid?, lease_until timestamptz?` | 仅处理中两列同时非空，领取身份每次新建，过期可重领 |

约束要求仅 `ready` 持有向量，仅 `pending` 有下次领取时间，仅 `text_only` 不带模型键。撤销或权限改变后，查询与采用立即排除失效来源，订阅处理器异步清理派生行。旧题停用不删除学生个人空间的实际出示记录。

- 现有课程索引 `(scope_id,version_key,object_kind,usage)`。拟为个人范围补充 `(scope_id,object_kind,occurred_at DESC,entry_id)` 并区分范围。现有 [search](../../../../../../src/m1/server/src/deermind/foundation/retrieval/index.py#L110)以课程和获授权的来源清单限定版本、修订、片段及用途，再比较文字、完整算式和同模型向量。个人检索还须限定本人、空间和时间。
- 待处理部分索引 `(next_attempt_at,entry_id)`，过期领取部分索引 `(lease_until,entry_id)`。不为每个状态单建队列表。

### 8.2 从业务数据生成索引

| 来源 | 唯一位置和变更范围 |
| --- | --- |
| 教材、KC、Task | 教材按内容版、节点及可独立查找的设问、推导等定位。KC 和 Task 各按模型版及对象一条，返回时补读完整定义。提炼改版后核对知识出处、任务类型、能力要求与正式启用方面。未发布候选仅在有权的执行范围内比较 |
| 题库 | 按题版、小问键、用途和解法键区分，答案与题面隔离。题面、作答项配置或图意变化按题版更新检索片段。当前答案与解法均只索引文本 |
| 空间记忆 | 每条有效记忆及适用情形一条，修订替换，办结或撤销即移除。活动上下文按引用读取 |
| 交互与题卡 | 按活动和来源输入或触发事件合并本次师生对话。无关联则保留单条。跨活动不合并。按实际出示的整卡记录接触，保留小问定位。原答按提交和小问另存引用，迟到反馈保留自己的时间 |

课内来源的 `version_key` 包含完整版本身份，不能只用版号。`part_key` 含用途，避免题面与答案互相覆盖。当前题版、权限及检测期间的材料限制在查找和采用时均校验。查全帮助、接触、目标集合或证据时直接走业务关系，不能按排名截断。

### 8.3 提交后构建、异步编码与失败

1. [课程刷新](../../../../../../src/m1/server/src/deermind/bootstrap/retrieval.py#L36)消费已登记的安排，按教材回读同课教材、KC 和 Task，按题库回读该课供选版。[replace](../../../../../../src/m1/server/src/deermind/foundation/retrieval/index.py#L24)取得完整权威快照后按课程和来源组替换，清理失效行。相同文本与模型可复用有效向量，旧修订的领取失效。来源更新失败不撤销原业务。按[检索底座 §3](../../foundations/Retrieval_Foundation_Design.md)核对缺口。个人历史和记忆的更新、授权与清理仍待接入。
2. [现有 Worker](../../../../../../src/m1/server/src/deermind/foundation/retrieval/worker.py#L75)先处理课程刷新，再由 `encode_one` 按到期时间和主键以 `FOR UPDATE SKIP LOCKED` 逐条领取到期或租约过期的记录。设置领取身份、到期时间并计次，提交后在事件循环外编码。
3. 回写先由所属模块在短事务中核对该来源及修订仍可索引，再用 `entry_id + lease_id + source_revision + content_hash + model_key` 及未过期的处理状态作条件。即使撤销事件还未消费、索引行未改，来源已失效也要丢弃。条件更新影响零行同样丢弃。错误回写执行相同校验。个人访问权变化只收窄本人可见范围，不清除其他学生仍能使用的课程索引。
4. 当前单路编码，租约 60 秒，编码错误在尝试不足 3 次时等 15 秒再排队，来源失效或达到 3 次时标记 `failed`。来源刷新单独重试，失败时累计次数，前两次间隔 10 秒。后台每批最多 8 条、批间优先响应即时查询属后续试验，记录积压、延迟、内存和过期重领率。
5. 拟试验即时查找优先，在确需语义时最多补算已写入且授权范围内最近 1 条可领取记录，沿用相同领取与回写检查。模型不可用或仍缺向量时有安全通道则返回不完整结果，否则报告失败。不得以未命中证明学生从未接触。

## 9. 事务、重放和删除边界

### 9.1 共同提交顺序

1. 先核对身份、空间与采用范围。沿用[请求收据](../../../../../../src/m1/server/migrations/versions/0002_atomic_facts.py#L93)的主体、动作、范围及请求号唯一键。摘要覆盖入口、目标和预期修订、选择范围、原答及留空确认。排除凭据及传输重试信息。`inputs` 另有空间内请求号唯一约束，跨动作不得借用同一输入号。
2. 学生交互命令按[联合设计 §6.1](../Joint_Implementation_Design.md#L174)先取账号级短事务互斥，再锁本次空间的 `space_runtime` 行，再锁题单进度、原页、轮次及需要的图片行，批量按主键顺序。重查收据及对象修订。对新操作，仅按账号核对本人各空间的未完输入、准备中请求与有效检测占用。受理、终态释放和开测交接使用同一锁序，拒绝冲突只返回占用提示。后台检索、记忆和原提交评价不占学生交互名额。相同请求只回读获准内容，同号换内容拒绝。已结束的操作不得因补读再执行。涉及多个事件范围时沿用[有序加锁](../../../../../../src/m1/server/src/deermind/spaces/domain/supply_generation.py#L457)。
3. 在同一连接[追加事件并安排交接](../../../../../../src/m1/server/src/deermind/foundation/system/events/store.py#L144)，再按顺序写业务投影、当前指针、收据和后续工作。上述步骤失败整体回滚。提交后才通知并异步建立检索文本和向量。模型、文件传输、向量计算和等待供题都在写事务外执行，迟到结果必须复核来源。
4. [投影收据](../../../../../../src/m1/server/src/deermind/foundation/system/projections/receipts.py#L17)按投影器、代次和事件唯一。先校验事件中登记的记录类型和来源，成功后才登记完成。客户端实时通知缺失、乱序或重复时，按原请求与当前允许动作补读。

### 9.2 重建与清理

| 情形 | 操作与保护边界 |
| --- | --- |
| 本次空库切换 | 仅在阶段七、联合批次 5 隔离演练通过后按[专项 §11.4](../../../design/interaction/Interaction_Activities.md#114-一次性重建与发布检查)停写并停止消费。清空指定 K3s 实例的全部 M1 旧业务数据，含上传副本、附件、索引、缓存、待执行工作和消息。保留集群外教材原件、实验成果、配置、密钥及其他应用。日常启动和迁移不得触发清空 |
| 业务投影损坏 | 按[公共重建规则](../../foundations/System_Foundation_Design.md#26-历史补读实时接续与重建)冻结范围上界，白名单投影器按范围事件序号在隔离代次重建。核对记录、外键和最终状态后按依赖顺序原子替换并合并在线收据与进度。失败保留原投影 |
| 检索表损坏 | 维护窗口暂停相应写入、索引消费及领取，等待在途事务结束。课程用[已有整课重建](../../../../../../src/m1/server/src/deermind/bootstrap/retrieval.py#L46)按教材和题库快照在同一事务内重建并核对，失败回滚。个人记忆和历史的重建待接入。重新核对来源、授权、未结工作后恢复消费与补算，不重放业务命令 |
| 模型变更 | 同维模型切换时停旧领取、保留文本、改模型键并清空旧向量及租约。仅需编码的行重新排队。维度变化需另行迁移并复验 |
| 日常失效 | 撤销建议、停用题目、作废记忆只改变当前有效范围。活动关闭保留历史与原件。删除未交暂存图前核对引用。已交原图、原答和已保存反馈不得随草稿或索引清理 |

业务重放不调用模型、不发布原业务请求、不重复开测、交题或更新概率。重建期间不写在线检索表。凭据、原页写入权、未提交草稿与可执行工作不能由历史重放生成。

## 10. 数据验收

阶段七按[四专项结项表](../../Delivery_Plan.md#m1-closeout)从学生提交及评价事实核对读模型和检索采纳。阶段八在整册恢复后复查附件引用、重复投递、跨空间隔离与掌握变更，保留恢复前后同一事实的对照。

| 反例 | 核对方法与通过条件 |
| --- | --- |
| 同一学生在两个空间同时发起交互，其中一处正在准备题单 | 同一时刻只受理一次推进。拒绝方不获另一空间内容。准备结束后可重新发起。原请求重查不另执行 |
| 首页发送后响应丢失，重发又触发补讲 | 一个输入、一条学生消息、一个归属。补讲首条教师消息属于新活动。无孤立消息或重复创建的根 |
| 身高题两问共用一图，第二窗口换号交卷 | 一次使用只有一份提交。两个小问可回读同一原件。换账号、换题或过期凭据均不能读写。提交失败重试不丢原图 |
| 题单第二项未开轮失败，提交与中断并发 | 无虚构曝光。题项互斥且总数守恒。重放后的原答、进度和结果一致，原页写入权不增加 |
| 八折题停用后旧向量返回，或偏好撤回后 Worker 重启 | 旧回写无效，授权内原历史可回看。未消费事件时按引用仍可查原答和附件，已写文本可按文字查。重建前后按来源键核对有效集合 |
| 无 Task 示范、受助练习与独立提交连续发生 | 前两者不更新掌握度，后者按原触发只处理一次。对照范围序号、触发收据及评价进度检查无遗漏或阻塞 |

以上均为实施后的验收要求。本册只完成迁移、代码和设计对照，未执行迁移、清库、模型调用或部署。

## 修订记录

| 版本 | 日期 | 变更 |
| --- | --- | --- |
| v0.3 | 2026-12-16 | 改为可靠交接后异步写入检索行，分开记忆提交、文本构建和向量领取。 |
| v0.4 | 2026-12-20 | 迁移基线移至 0059，分清已有课程检索、基准引用和待接入的个人检索、供题与出示事实，校正重建边界。 |
| v0.5 | 2026-12-20 | 归入 engineering/implementation/student_interaction，补充职责与相关分册，更新引用。 |
| v0.6 | 2026-12-22 | 同步交互和检索依据，明确联验与整册复验所需的事实证据。 |
| v0.7 | 2026-12-26 | 派生关系只引用原题版，保留整题出示快照、问内各项原答、按问照片和留空确认。 |
| v0.8 | 2026-12-26 | 补充练习余量、检测备选、按项照片范围和迟到反馈的归属。 |
