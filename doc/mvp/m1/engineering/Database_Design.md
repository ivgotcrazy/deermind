# M1 数据库设计

> **版本**：v0.27<br>
> **状态**：业务字典含规划表和历史兼容表，实际部署范围见交付记录<br>
> **维护与评审**：Codex 编写及自检，用户审阅<br>
> **更新日期**：2026-12-20<br>
> **修订说明**：更新分册导航和关联引用，区分当前设计与交付基线。<br>
> **查阅路径**：[系统总册](System_Design.md) · [工程目录](README.md)。本册及 database/ 维护存储基线。学生端拟议变更另查实施分册。 [学生交互数据](implementation/student_interaction/Student_Interaction_Data.md) · [接口总册](API_and_Message_Design.md)。

本册核对到 [0054_task_item_matching](../../../../src/m1/server/migrations/versions/0054_task_item_matching.py)。下列表数和列数按设计字典统计，包含旧版兼容结构与规划表。部署状态见[实施与交付计划](Delivery_Plan.md)。

**一个PostgreSQL实例，三个数据库。** `deermind`保存业务与应用运行数据；`temporal`、`temporal_visibility`由Temporal管理。业务库内部按责任划分schema，schema不是独立数据库，也不等于独立服务。

模块文档维护接口、业务载荷、读写流程和事务边界；数据库分册维护表、物理字段、约束、索引及表关系；本册维护分库总览、公共存储规则和导航。模块通过链接引用分册，不再复制物理表定义。

用户确认M1继续采用同库分schema，数据库拆分留后续阶段；本轮沿用共同短事务并明确先追加事件、再同步投影，不增加拆库设计。字段稿仍待审阅。E01-02已建立三个数据库及隔离账号，并运行官方Temporal Schema工具；E01-04交付六个模块schema与迁移记录表；E01-05增加五张事实、投影及收据表；E01-06增加runtime.file_objects；E01-08增加projection_offsets与projection_rebuilds；E01-13以0008_execution增加executions、execution_authorizations、execution_attempts、step_results；E01-14以0010_waits_results增加结果与等待五表；其余规划表按所属增量迁移。实际部署及验证见[迁移交付](../../../../src/m1/deploy/environments/local-wsl/E01-04-database.md)。

## 1. 库与账号

| 数据库 | 内容 | 表数 | 管理方与账号边界 | 字段字典 |
| --- | --- | --- | --- | --- |
| `deermind` | 业务、事件、运行、文件元数据及AI调用 | 122 | 各模块维护各自schema；运行账号与迁移账号分开 | 本册§2及六个分册 |
| `temporal` | Workflow历史、执行、任务队列及组件元数据 | 40 | Temporal专用账号，官方Schema工具升级 | [执行库](database/Temporal.md) |
| `temporal_visibility` | Workflow检索视图及Schema记录 | 3 | Temporal查询库专用账号，官方工具升级 | [查询库](database/Temporal_Visibility.md) |

后两个库的表数按已确认Server v1.32.2的官方工具逐版迁移结果核对；执行库含迁移保留的`cluster_metadata`历史表，包含各自两张Schema管理表；正式接收版本改变时更新附录，当前已安装版本与验证记录见[基础组件说明](../../../../src/m1/deploy/environments/local-wsl/E01-02-components.md)。PostgreSQL自带的`postgres`维护库、`template0/1`及系统目录不算应用数据库。

```mermaid
flowchart LR
    API["API / Worker"] --> B["deermind · 业务账号"]
    TS["Temporal Server"] --> H["temporal · 执行账号"]
    TS --> V["temporal_visibility · 查询账号"]
    MIG["部署迁移步骤"] --> B
    TOOL["Temporal官方Schema工具"] --> H
    TOOL --> V
    subgraph PG["一个PostgreSQL实例"]
      B
      H
      V
    end
    API --> N["NATS JetStream · 投递副本"]
    API --> F["文件隔离层 · local-path PVC"]
```

NATS、教材原件、派生图片和大载荷不是SQL表。文件字节经隔离层保存，`runtime.file_objects`登记位置与hash。Temporal内部History不是空间事件；消息队列副本也不替代`runtime.events`。Pod日志不写业务数据库。

## 2. 业务库表目录

| schema | 表数 / 列数 | 内容与完整字典 |
| --- | --- | --- |
| `product` | 34 / 307 | [产品业务](database/Business_Product.md) |
| `domain` | 11 / 112 | [领域空间](database/Business_Domain.md) |
| `interaction` | 35 / 308 | [交互空间](database/Business_Interaction.md) |
| `evaluation` | 14 / 136 | [评估空间](database/Business_Evaluation.md) |
| `runtime` | 20 / 211 | [公共运行及文件登记](database/Business_Runtime.md) |
| `ai` | 7 / 77 | [AI调用](database/Business_AI.md) |
| `public` | 1 / 1 | Alembic迁移记录，见§5 |

各分册逐表列出字段，不省略“通用字段”。JSONB只用于有既定结构的快照、内容、材料清单；可查询的身份、状态、顺序、时间和幂等键单列。表数包含版本、事实、当前索引和运行收据，不能将这些记录都合并成一个可覆盖的“状态表”。

### 2.1 业务库跨模块关系图

下图以实线表示数据库外键，虚线表示运行时逻辑引用。课程可以先建立，再绑定一本有效教材。新模型按任务与知识建模，题库独立归属课程。历史章节关联与定义导入链路详见分册。

```mermaid
erDiagram
    product_accounts ||..o{ product_learning_space : student_id
    product_textbook ||..o{ product_learning_space : textbook_id
    product_learning_target ||..o{ product_learning_space : target_id
    product_learning_space ||..o{ product_space_adoption : adoption_history
    product_course_application ||..o{ product_space_adoption : application_ref
    product_target_basis ||..o{ product_space_adoption : target_basis_ref
    product_textbook ||--o{ product_material_edition : textbook_id
    product_material_edition ||--o{ evaluation_assessment_model : extraction_id
    evaluation_assessment_model |o--o{ evaluation_claim : model_id
    evaluation_assessment_model |o--o{ product_learning_target_version : assessment_id
    product_material_edition |o--o{ domain_object_identity : source_edition_id
    product_course ||--o{ product_textbook : course_id
    product_course ||--o{ domain_bank_entry : course_id
    domain_object_identity ||--o{ domain_object_version : versions
    domain_object_identity ||--o| domain_bank_entry : item_id
    domain_object_version |o..o| domain_bank_entry : selected_version
    domain_object_version ||..o{ domain_object_reference : task_knowledge_and_prerequisites
    domain_object_version ||..o{ domain_supply_batch : checked_item_version
    domain_supply_batch ||..o{ interaction_task_uses : use_check_ref
    domain_object_version ||..o{ evaluation_claim : task_version
    evaluation_claim ||..o{ evaluation_claim_version : revisions
    evaluation_claim_version ||..o{ product_learning_target_version : selected_claims
    product_textbook ||..o{ product_material_import : import
    product_material_import ||..o{ product_material_candidate : parsed_content
    product_material_candidate ||..o{ product_material_intake_submission : adopted_sources
    product_material_intake_submission ||..o{ domain_intake_item : intake
    domain_intake_item ||..o{ domain_object_version : saved_definition_or_instance
    product_learning_space ||..o{ interaction_activities : activity_forest
    interaction_activities ||..o{ interaction_activities : parent_activity
    interaction_activities ||..o{ interaction_messages : assignment
    interaction_activities ||..o{ interaction_task_uses : question_use
    evaluation_claim_version ||..o{ interaction_task_uses : assessment_targets
    interaction_task_uses ||..o{ interaction_submissions : student_answer
    runtime_events ||..o{ interaction_messages : source_event_id
    runtime_events ||..o{ interaction_submissions : AnswerSubmitted
    runtime_events ||..o{ evaluation_evaluation_input : trigger
    evaluation_evaluation_input ||..o{ evaluation_evidence : qualified_evidence
    evaluation_evidence ||..o{ evaluation_belief_revision : numeric_update
    evaluation_belief_revision ||..o{ evaluation_mastery_snapshot : publication
    evaluation_mastery_snapshot ||..o{ evaluation_goal_evaluation : calculation_basis
    product_target_basis ||..o{ evaluation_goal_evaluation : target_basis
    runtime_events |o--o{ runtime_projection_rebuilds : maintenance_result
    runtime_events ||..o{ runtime_executions : accepted_work
    runtime_executions ||..o{ runtime_execution_attempts : attempts
    runtime_executions ||..o{ runtime_step_results : saved_steps
    runtime_executions ||..o{ ai_ai_calls : ai_steps
    ai_ai_calls ||..o{ ai_ai_candidates : checked_output
    runtime_file_objects ||..o{ product_material_source : original_file
```

### 2.2 关键关系及检查位置

| 关系 | 基数及版本 | 保存时由谁检查 |
| --- | --- | --- |
| 账号→学习空间 | 学生1:N；学生+课程应用版本唯一 | Product检查学生身份；重复选择同一发布版本复用原空间 |
| 教材→领域 | N:1稳定Domain身份 | Product经Domain公开端口检查；导入后不改归属 |
| 领域身份→版本 | 1:N精确版本，头指向其中一版 | Domain；草稿、新版、软删除均不覆盖历史 |
| 课程→教材、题库 | 课程锁下只允许一本有效教材，题库按 course_id 隔离 | 已发布教材内容是领域模型的提炼来源，也是收录原题的依据 |
| Task→KC、先修 Task | 知识任务直接引用 KC，前置依赖指向任务版本 | Domain 保存对应关系，解法随题目版本保存 |
| 题库→本次用题 | 目录保存可复用版本。供题时核对单元、Task 与所需评估方面 | 核验通过的临时题可用于当次，供题与待核验条目同事务落库。再次选择只看管理员核验的版本 |
| Task→Claim→目标项 | 同一标准内，每个 Task 精确版本对应一个 Claim。一个目标内同一 Task 只选一次 | Evaluation 持有判据，Product 固定完整章节范围及全部启用方面 |
| 课程应用→空间采用 | 1:N；同教材、同target_id内追加采用，当前指针可换 | Product核对应用与空间身份；换target_id进入另一空间，不修改旧应用、不重算旧作答 |
| 活动→消息、题目使用、作答 | 同空间；消息通过assignment唯一归属 | Interaction；学生作答不能只凭原题ID串联 |
| 原始事件→Evidence | 一事实可形成多个有独立依据的分项；来源去重 | Evaluation只在授权原文和Task候选范围内提取 |
| Evidence→Belief | 每Evidence至多一次数值处理；分项键固定 | Evaluation按空间事件顺序处理；无依据不传播概率 |
| Belief→目标结果 | 当前视图按同一时刻计算。Task 取启用方面的概率均值，目标再汇总各 Task 判断 | Evaluation 保存计算依据。保持驱动衰减与复测，查询不写观测 |
| Execution→Attempt→Step | 工作1:N尝试；已保存Step跨尝试复用 | Runtime；副作用仍由业务所有者幂等提交 |
| 业务引用→文件 | N:1固定file_id/hash；读取授权不随文件ID授予 | 基础设施登记文件，业务所有者校验来源及用途 |

## 3. 字段通则与JSON结构

以下是本批物理设计草案；不更改客户端已有的不透明ID合同。Domain已选uuid；其他应用内部ID统一使用uuid以便关联，生成算法留代码实现确定。外部请求键、Temporal Workflow ID、工具发生键保留text，不强转uuid。

| 项 | 定义 |
| --- | --- |
| 学习空间身份 | 当作用范围是learning_space时，各schema的scope_id与product.learning_space.space_id同值，不另生成或映射；其他范围按各自资源身份解释 |
| 空值 | 表中“可空”指SQL NULL；未知不得用0、空字符串、空数组冒充。JSON内部未知也使用显式null及原因 |
| 默认值 | “无”表示没有业务默认值，写入方明确提供；可空字段可明确写NULL。程序分配ID、时间、修订，不用默认now掩盖业务发生时刻 |
| 版本与序号 | version、revision、publication_seq为正整数；明确允许0的初始游标除外。递增在所属头行锁内分配，记录及指针同事务提交 |
| 时间 | 业务库timestamptz，服务端保存UTC；界面按北京时间显示。发生时间、记录时间、客户端报告时间分开；未知保持间隔不得猜测。Temporal官方timestamp不改类型 |
| 概率 | double precision且有限、0到1；NULL观测概率表示尚无合格观测，不等于0。参数/算法引用随更新记录保存，全局阈值沿Evaluation合同 |
| 字符串和枚举 | 名称、键非空；固定枚举以CHECK约束。长度/请求体上限引用原接口合同，不以物理text表示无业务限额 |
| 散列 | SHA-256为64位小写十六进制；散列命中仍比较关键规范化输入，不接受同键不同内容 |
| 外键 | 分册标FK的列使用同schema外键，NO ACTION，不级联删除。身份与首版本、当前指针等循环关系DEFERRABLE INITIALLY DEFERRED，在一次提交检查 |
| 跨schema关系 | 保留所有者明确接口和短事务校验；本稿不引入跨schema数据库外键。已有精确历史引用只读；M1无正式记录物理删除，不能借此绕过引用保护 |
| JSON内容 | 按所属Schema校验；顺序保存在数组，显示精度保存在字符串，不依赖对象键顺序 |
| JSON引用 | JSON内引用由所有者验证存在、归属、精确修订和可用性；数组内重复身份拒绝；不能仅靠JSON类型校验声称关系合法 |
| source_event_id | 事实投影的反向来源；逻辑引用runtime.events，正文以record_type与行主键定位。所有者投影器维护，不接受客户端写入；重建不分配新业务ID |
| 当前索引 | 允许更新的头、进度及缓存只指向已保存历史；不是另一份权威正文。写当前值同时保存支撑记录 |
| 索引 | 主键及UQ由数据库保证；复合版本引用建对应复合键。只对已列的过滤/排序/去重建索引；日志不落库、JSON不全部加GIN |

JSON字段不是未设计的占位。下表定义跨分册简称，具体业务载荷字段由各责任文档的既有结构表维护；物理列行直接给出该合同位置，不再另写一份容易漂移的正文。

| 类型 | 最小结构与规则 | 维护位置 |
| --- | --- | --- |
| EventPartRef | event_id、record_id或null、JSON Pointer path；完整定义见事件正文合同§2 | [事件正文](contracts/Event_Facts.md) |
| Ref | 跨模块持久引用含owner、type、id；引用版本记录必须有version或revision；引用内容片段另有path。所有者专用ObjectRef、ResultKey等沿各自结构，不强行改成同一JSON形状 | 各模块公开读取合同 |
| ObjectRef | kind、object_id、version；对象类型与目标版本一致 | [Domain§1.1](modules/Domain_Space_Design.md) |
| ResultKey | scope_id、trigger_event_id、producer、result_kind；四者一起比较，不能只用correlation_id | [公共运行§3](foundations/System_Foundation_Design.md) |
| Issue | code:string、path:string、message:string；空数组表示无检查问题，不代替未知结论 | [Domain§1.2](modules/Domain_Space_Design.md) |
| ArtifactValue | 小内容 `{storage:"inline", value:<schema_ref校验的对象>}`；大内容 `{storage:"file", file_id, sha256, media_type}`；恰选一种，hash对应规范化解码内容的规则须随Schema固定 | [AI§4.2、§6.3](foundations/AI_Foundation_Design.md)及[基础设施§2](architecture/Infrastructure_and_Deployment_Design.md) |
| RichContent | schema_version:string及有稳定ID的有序块；文字、公式、表格、图形和来源；每类必备字段、坐标/数据及渲染规则沿原合同 | [Domain§1.4](modules/Domain_Space_Design.md) |
| 领域载荷 | domain、task、kc 与 bank_item 共用版本表。题内解法绑定作答单元。solution 与 task_instance 保留历史版本 | [领域字典](database/Business_Domain.md) |
| 解析候选与采用集合 | 固定scope、read_set、write_set、coverage；候选KC/题目/解法各有正文、父题绑定和出处；批内键由程序分配 | [产品业务§3](modules/Product_Application_Design.md) |
| GoalItem / ApplicationSnapshot | 固定 Task、Claim 修订、章节、启用方面和活动指引。保留采用时教材与目标版本 | [产品字典](database/Business_Product.md#22-productlearning_target_version) |
| 活动配置 | 新空间保存采用的指引版本。活动和上下文在 guide_ref 与历史蓝图 config_ref 中择一 | [交互字典](database/Business_Interaction.md) |
| 消息parts | part_id、type；按type分别保存text、RichContent、文件引用、task_use或活动通知；学生原文不可覆盖 | [Interaction§2.4](modules/Interaction_Space_Design.md) |
| Evidence及解释 | execution_checks、aspect_judgement、condition_facts、source_spans、reason、limitations；资格由程序核对后保存 | [Evaluation§2.3—2.4](modules/Evaluation_Space_Design.md) |
| 发布快照 / 目标结果 | 分项键、概率、更新引用、覆盖/未完成状态；目标结果固定目标依据与所用快照 | [Evaluation§4—6](modules/Evaluation_Space_Design.md) |
| 事件payload | 以event_type+schema_version登记精确载荷，不允许携带脚本或任意工具授权；完整正文及固定事件附件；原文不从投影表反查 | [事件目录](README.md#6-跨模块事件目录)及[公共运行§2.4](foundations/System_Foundation_Design.md) |
| 运行/模型配置 | 输入、权限、期限、结果身份以及固定模型配置；只保存credential_ref，不保存密钥或Cookie | [公共运行](foundations/System_Foundation_Design.md)、[AI底座](foundations/AI_Foundation_Design.md) |

事件正文与表业务字段的映射、写入主键和A/S方式统一见[事件正文§3](contracts/Event_Facts.md#3-事实正文与投影登记)。投影器先校验逐事件记录集合，不能把payload里的对象ID当成“查询行必已存在”。教材turn只保存业务结果，实时running/waiting经控制视图组合；不设P表中间态免留痕规则。事件内联/附件候选限额见[基础设施§6.4.1](architecture/Infrastructure_and_Deployment_Design.md#641-事实载荷与保留候选)，不会改变消息parts的SQL/JSON结构。

### 3.1 事实、投影与控制数据

P为事件正文的业务投影，D为由事实生成的当前索引，C为运行控制/秘密/文件支持；E为正式事件。P表字段是正文DTO v1的复用定义，source_event_id由投影器注入；不是从业务表反向采集日志。D不独立保存历史。C不纳入业务投影重建，重要运行变化仍留事件；秘密不进入事件。

| 表 | 类别 | 说明 |
| --- | --- | --- |
| [ai.execution_configs](database/Business_AI.md#1-aiexecution_configs) | P | 完整正文及产生事件见事件正文§3 |
| [ai.ai_calls](database/Business_AI.md#2-aiai_calls) | P | 完整正文及产生事件见事件正文§3 |
| [ai.ai_call_attempts](database/Business_AI.md#3-aiai_call_attempts) | P | 完整正文及产生事件见事件正文§3 |
| [ai.execution_usage](database/Business_AI.md#4-aiexecution_usage) | C | 沿原模块恢复；不重放业务副作用 |
| [ai.model_requests](database/Business_AI.md#5-aimodel_requests) | P | 完整正文及产生事件见事件正文§3 |
| [ai.tool_actions](database/Business_AI.md#6-aitool_actions) | P | 完整正文及产生事件见事件正文§3 |
| [ai.ai_candidates](database/Business_AI.md#7-aiai_candidates) | P | 完整正文及产生事件见事件正文§3 |
| [domain.object_identity](database/Business_Domain.md#1-domainobject_identity) | D | 来源与重建见事件正文§3.1 |
| [domain.object_version](database/Business_Domain.md#2-domainobject_version) | P | 完整正文及产生事件见事件正文§3 |
| [domain.object_reference](database/Business_Domain.md#3-domainobject_reference) | D | 来源与重建见事件正文§3.1 |
| [domain.intake_submission](database/Business_Domain.md#4-domainintake_submission) | P | 完整正文及产生事件见事件正文§3 |
| [domain.intake_item](database/Business_Domain.md#5-domainintake_item) | P | 完整正文及产生事件见事件正文§3 |
| [domain.artifact](database/Business_Domain.md#6-domainartifact) | P | 完整正文及产生事件见事件正文§3 |
| [domain.kc_test_path](database/Business_Domain.md#7-domainkc_test_path) | P | 完整正文及产生事件见事件正文§3 |
| [domain.supply_batch](database/Business_Domain.md#8-domainsupply_batch) | P | 完整正文及产生事件见事件正文§3 |
| [domain.command_receipt](database/Business_Domain.md#9-domaincommand_receipt) | C | 沿原模块恢复；不重放业务副作用 |
| [domain.bank_entry](database/Business_Domain.md#10-domainbank_entry) | D | 按 CourseItemBankChanged 生成目录和供选指针 |
| [domain.item_task_link](database/Business_Domain.md#11-domainitem_task_link) | D | 旧版关联决定的投影，运行时选题不读取 |
| [evaluation.assessment_model](database/Business_Evaluation.md#assessment_model) | P | AssessmentModelSaved 保存整套评估标准 |
| [evaluation.claim](database/Business_Evaluation.md#1-evaluationclaim) | D | 来源与重建见事件正文§3.1 |
| [evaluation.claim_version](database/Business_Evaluation.md#2-evaluationclaim_version) | P | 完整正文及产生事件见事件正文§3 |
| [evaluation.evaluation_input](database/Business_Evaluation.md#3-evaluationevaluation_input) | P | 完整正文及产生事件见事件正文§3 |
| [evaluation.interpretation](database/Business_Evaluation.md#4-evaluationinterpretation) | P | 完整正文及产生事件见事件正文§3 |
| [evaluation.evidence](database/Business_Evaluation.md#5-evaluationevidence) | P | 完整正文及产生事件见事件正文§3 |
| [evaluation.belief_revision](database/Business_Evaluation.md#6-evaluationbelief_revision) | P | 完整正文及产生事件见事件正文§3 |
| [evaluation.belief_current](database/Business_Evaluation.md#7-evaluationbelief_current) | D | 来源与重建见事件正文§3.1 |
| [evaluation.mastery_snapshot](database/Business_Evaluation.md#8-evaluationmastery_snapshot) | P | 完整正文及产生事件见事件正文§3 |
| [evaluation.mastery_head](database/Business_Evaluation.md#9-evaluationmastery_head) | D | 来源与重建见事件正文§3.1 |
| [evaluation.goal_calculation_input](database/Business_Evaluation.md#10-evaluationgoal_calculation_input) | P | 完整正文及产生事件见事件正文§3 |
| [evaluation.goal_evaluation](database/Business_Evaluation.md#11-evaluationgoal_evaluation) | P | 完整正文及产生事件见事件正文§3 |
| [evaluation.goal_current](database/Business_Evaluation.md#12-evaluationgoal_current) | D | 来源与重建见事件正文§3.1 |
| [evaluation.evaluation_progress](database/Business_Evaluation.md#13-evaluationevaluation_progress) | C | 沿原模块恢复；不重放业务副作用 |
| [interaction.inputs](database/Business_Interaction.md#1-interactioninputs) | P | 完整正文及产生事件见事件正文§3 |
| [interaction.input_results](database/Business_Interaction.md#2-interactioninput_results) | P | 完整正文及产生事件见事件正文§3 |
| [interaction.space_runtime](database/Business_Interaction.md#3-interactionspace_runtime) | C | 沿原模块恢复；不重放业务副作用 |
| [interaction.messages](database/Business_Interaction.md#4-interactionmessages) | P | 完整正文及产生事件见事件正文§3 |
| [interaction.message_assignments](database/Business_Interaction.md#5-interactionmessage_assignments) | P | 完整正文及产生事件见事件正文§3 |
| [interaction.activities](database/Business_Interaction.md#6-interactionactivities) | P | 完整正文及产生事件见事件正文§3 |
| [interaction.activity_revisions](database/Business_Interaction.md#7-interactionactivity_revisions) | P | 完整正文及产生事件见事件正文§3 |
| [interaction.activity_heads](database/Business_Interaction.md#8-interactionactivity_heads) | D | 来源与重建见事件正文§3.1 |
| [interaction.detection_plans](database/Business_Interaction.md#9-interactiondetection_plans) | P | 完整正文及产生事件见事件正文§3 |
| [interaction.plan_revisions](database/Business_Interaction.md#10-interactionplan_revisions) | P | 完整正文及产生事件见事件正文§3 |
| [interaction.plan_progress](database/Business_Interaction.md#11-interactionplan_progress) | P | 完整正文及产生事件见事件正文§3 |
| [interaction.detection_rounds](database/Business_Interaction.md#12-interactiondetection_rounds) | P | 完整正文及产生事件见事件正文§3 |
| [interaction.round_revisions](database/Business_Interaction.md#13-interactionround_revisions) | P | 完整正文及产生事件见事件正文§3 |
| [interaction.task_uses](database/Business_Interaction.md#14-interactiontask_uses) | P | 完整正文及产生事件见事件正文§3 |
| [interaction.submissions](database/Business_Interaction.md#15-interactionsubmissions) | P | 完整正文及产生事件见事件正文§3 |
| [interaction.answer_feedback](database/Business_Interaction.md#16-interactionanswer_feedback) | P | 完整正文及产生事件见事件正文§3 |
| [interaction.help_facts](database/Business_Interaction.md#17-interactionhelp_facts) | P | 完整正文及产生事件见事件正文§3 |
| [interaction.presentations](database/Business_Interaction.md#18-interactionpresentations) | P | 完整正文及产生事件见事件正文§3 |
| [interaction.teaching_opportunities](database/Business_Interaction.md#19-interactionteaching_opportunities) | P | 完整正文及产生事件见事件正文§3 |
| [interaction.opportunity_closures](database/Business_Interaction.md#20-interactionopportunity_closures) | P | 完整正文及产生事件见事件正文§3 |
| [interaction.blueprint_revisions](database/Business_Interaction.md#21-interactionblueprint_revisions) | P | 完整正文及产生事件见事件正文§3 |
| [interaction.rule_revisions](database/Business_Interaction.md#22-interactionrule_revisions) | P | 完整正文及产生事件见事件正文§3 |
| [interaction.strategy_revisions](database/Business_Interaction.md#23-interactionstrategy_revisions) | P | 完整正文及产生事件见事件正文§3 |
| [interaction.binding_revisions](database/Business_Interaction.md#24-interactionbinding_revisions) | P | 完整正文及产生事件见事件正文§3 |
| [interaction.resolved_configs](database/Business_Interaction.md#25-interactionresolved_configs) | P | 完整正文及产生事件见事件正文§3 |
| [interaction.config_heads](database/Business_Interaction.md#26-interactionconfig_heads) | D | 来源与重建见事件正文§3.1 |
| [interaction.decision_records](database/Business_Interaction.md#27-interactiondecision_records) | P | 完整正文及产生事件见事件正文§3 |
| [interaction.context_bundles](database/Business_Interaction.md#28-interactioncontext_bundles) | P | 完整正文及产生事件见事件正文§3 |
| [interaction.memory_revisions](database/Business_Interaction.md#29-interactionmemory_revisions) | P | 完整正文及产生事件见事件正文§3 |
| [interaction.memory_heads](database/Business_Interaction.md#30-interactionmemory_heads) | D | 来源与重建见事件正文§3.1 |
| [interaction.proactive_checks](database/Business_Interaction.md#31-interactionproactive_checks) | P | 完整正文及产生事件见事件正文§3 |
| [interaction.proactive_tasks](database/Business_Interaction.md#32-interactionproactive_tasks) | P | 完整正文及产生事件见事件正文§3 |
| [interaction.proactive_revisions](database/Business_Interaction.md#33-interactionproactive_revisions) | P | 完整正文及产生事件见事件正文§3 |
| [interaction.proactive_prompts](database/Business_Interaction.md#34-interactionproactive_prompts) | P | 完整正文及产生事件见事件正文§3 |
| [interaction.resume_actions](database/Business_Interaction.md#35-interactionresume_actions) | C | 沿原模块恢复；不重放业务副作用 |
| [product.course](database/Business_Product.md#32-productcourse) | P | CourseDefinitionSaved |
| [product.item_match_job](database/Business_Product.md#34-productitem_match_job) | C | 旧版批量配题工作，独立于正式供题决定 |
| [product.activity_guide](database/Business_Product.md#33-productactivity_guide) | P | ActivityGuideSaved |
| [product.material_edition](database/Business_Product.md#30-productmaterial_edition) | P | MaterialEditionSaved 整本版本 |
| [product.material_content_node](database/Business_Product.md#31-productmaterial_content_node) | P | 同一树版本事实展开的节点 |
| [product.accounts](database/Business_Product.md#1-productaccounts) | P | 完整正文及产生事件见事件正文§3 |
| [product.credentials](database/Business_Product.md#2-productcredentials) | C | 沿原模块恢复；不重放业务副作用 |
| [product.auth_sessions](database/Business_Product.md#3-productauth_sessions) | C | 沿原模块恢复；不重放业务副作用 |
| [product.login_attempts](database/Business_Product.md#29-productlogin_attempts) | C | 当前限流控制；重建不恢复登录或重放尝试 |
| [product.guardian_records](database/Business_Product.md#4-productguardian_records) | P | 完整正文及产生事件见事件正文§3 |
| [product.student_guardian_relations](database/Business_Product.md#5-productstudent_guardian_relations) | P | 完整正文及产生事件见事件正文§3 |
| [product.usage_confirmations](database/Business_Product.md#6-productusage_confirmations) | P | 完整正文及产生事件见事件正文§3 |
| [product.usage_conditions](database/Business_Product.md#7-productusage_conditions) | P | 完整正文及产生事件见事件正文§3 |
| [product.textbook](database/Business_Product.md#8-producttextbook) | P | 完整正文及产生事件见事件正文§3 |
| [product.material_import](database/Business_Product.md#9-productmaterial_import) | P | 完整正文及产生事件见事件正文§3 |
| [product.material_source](database/Business_Product.md#10-productmaterial_source) | P | 完整正文及产生事件见事件正文§3 |
| [product.material_message](database/Business_Product.md#11-productmaterial_message) | P | 完整正文及产生事件见事件正文§3 |
| [product.material_turn](database/Business_Product.md#12-productmaterial_turn) | P | 完整正文及产生事件见事件正文§3 |
| [product.material_candidate_batch](database/Business_Product.md#13-productmaterial_candidate_batch) | P | 完整正文及产生事件见事件正文§3 |
| [product.material_candidate](database/Business_Product.md#14-productmaterial_candidate) | P | 完整正文及产生事件见事件正文§3 |
| [product.material_content_current](database/Business_Product.md#15-productmaterial_content_current) | D | 来源与重建见事件正文§3.1 |
| [product.material_adoption](database/Business_Product.md#16-productmaterial_adoption) | P | 完整正文及产生事件见事件正文§3 |
| [product.material_chapter](database/Business_Product.md#17-productmaterial_chapter) | P | 完整正文及产生事件见事件正文§3 |
| [product.material_intake_submission](database/Business_Product.md#18-productmaterial_intake_submission) | P | 完整正文及产生事件见事件正文§3 |
| [product.chapter_association](database/Business_Product.md#19-productchapter_association) | P | 完整正文及产生事件见事件正文§3 |
| [product.command_receipt](database/Business_Product.md#20-productcommand_receipt) | C | 沿原模块恢复；不重放业务副作用 |
| [product.learning_target](database/Business_Product.md#21-productlearning_target) | P | 完整正文及产生事件见事件正文§3 |
| [product.learning_target_version](database/Business_Product.md#22-productlearning_target_version) | P | 完整正文及产生事件见事件正文§3 |
| [product.application_check](database/Business_Product.md#23-productapplication_check) | P | 完整正文及产生事件见事件正文§3 |
| [product.course_application](database/Business_Product.md#24-productcourse_application) | P | 完整正文及产生事件见事件正文§3 |
| [product.application_head](database/Business_Product.md#25-productapplication_head) | D | 来源与重建见事件正文§3.1 |
| [product.target_basis](database/Business_Product.md#26-producttarget_basis) | P | 完整正文及产生事件见事件正文§3 |
| [product.learning_space](database/Business_Product.md#27-productlearning_space) | P | 完整正文及产生事件见事件正文§3 |
| [product.space_adoption](database/Business_Product.md#28-productspace_adoption) | P | 完整正文及产生事件见事件正文§3 |
| [runtime.file_objects](database/Business_Runtime.md#1-runtimefile_objects) | C | 沿原模块恢复；不重放业务副作用 |
| [runtime.file_uploads](database/Business_Runtime.md#2-runtimefile_uploads) | C | 沿原模块恢复；不重放业务副作用 |
| [runtime.events](database/Business_Runtime.md#3-runtimeevents) | E | 只追加，含完整事实及不可变附件 |
| [runtime.scope_event_heads](database/Business_Runtime.md#4-runtimescope_event_heads) | C | 沿原模块恢复；不重放业务副作用 |
| [runtime.execution_authorizations](database/Business_Runtime.md#5-runtimeexecution_authorizations) | C | 沿原模块恢复；不重放业务副作用 |
| [runtime.executions](database/Business_Runtime.md#6-runtimeexecutions) | C | 沿原模块恢复；不重放业务副作用 |
| [runtime.execution_attempts](database/Business_Runtime.md#7-runtimeexecution_attempts) | C | 沿原模块恢复；不重放业务副作用 |
| [runtime.step_results](database/Business_Runtime.md#8-runtimestep_results) | C | 沿原模块恢复；不重放业务副作用 |
| [runtime.handoffs](database/Business_Runtime.md#9-runtimehandoffs) | C | 沿原模块恢复；不重放业务副作用 |
| [runtime.handoff_attempts](database/Business_Runtime.md#10-runtimehandoff_attempts) | C | 沿原模块恢复；不重放业务副作用 |
| [runtime.delivery_failures](database/Business_Runtime.md#11-runtimedelivery_failures) | C | 沿原模块恢复；不重放业务副作用 |
| [runtime.subscription_receipts](database/Business_Runtime.md#12-runtimesubscription_receipts) | C | 沿原模块恢复；不重放业务副作用 |
| [runtime.waits](database/Business_Runtime.md#13-runtimewaits) | C | 沿原模块恢复；不重放业务副作用 |
| [runtime.wait_handling](database/Business_Runtime.md#14-runtimewait_handling) | C | 沿原模块恢复；不重放业务副作用 |
| [runtime.expected_results](database/Business_Runtime.md#15-runtimeexpected_results) | C | 沿原模块恢复；不重放业务副作用 |
| [runtime.result_attempts](database/Business_Runtime.md#16-runtimeresult_attempts) | C | 沿原模块恢复；不重放业务副作用 |
| [runtime.published_results](database/Business_Runtime.md#17-runtimepublished_results) | C | 沿原模块恢复；不重放业务副作用 |
| runtime.projection_receipts、runtime.projection_offsets、runtime.projection_rebuilds | C | 重建及补读进度，不是事实源 |

## 4. 保存、恢复和删除约束

1. **单一业务库内的短事务。** 教材来源检查与Domain保存、课程采用检查与目标当前结果保存，由各所有者仓储参加同一短事务；AI、文件传输、NATS和Temporal调用始终在事务外。
2. **先事件、再投影、后交接。** 完整事件、由其生成的业务投影、投影收据和后续安排共同提交；底座之后投递。订阅方把收据与执行安排存好才确认收到，不等AI结束。
3. **事件是事实源。** 聊天、活动和评价是查询投影；原文保存在事件及固定附件。Temporal History是执行历史，不是业务事实源，清理它不删除正式依据。
4. **引用不自动升级。** 对象/Claim/教材候选/目标/活动配置引用精确版本。新版本不重写旧引用；空间的当前采用可以改变，但旧活动和旧评价保留原依据。
5. **M1不物理删除正式记录。** 领域软删除追加新版本，教材删除标记资源失效。文件、账号与学生记录的后续保留/删除仍按原设计待确认项处理；本批不发明定期清理。不能只因为没有数据库FK就删被逻辑引用的内容。
6. **访问权限不靠图中的线。** API/Worker可共用业务运行账号，各模块仍只通过所有者接口读取和写入。分schema不意味着已建立数据库级租户隔离。Evaluation不能遍历Interaction私有记忆。

**实现归属。** 六个schema的SQLAlchemy映射分别在所属模块`persistence/`；`server/migrations/versions/`维护单一Alembic发布链，`bootstrap/metadata.py`仅汇总元数据。路径与依赖见[源码组织§6](architecture/Source_Organization.md#6-数据表迁移与配置)。本轮不新增或修改表字段，Temporal两库仍由官方工具维护。

## 5. `public.alembic_version`

业务库只维护一条Alembic迁移链，不为每个schema建独立head。迁移按模块文件维护，部署阶段统一执行。Temporal两个库使用自己的官方Schema工具。

| 字段 | 类型 | 可空 | 默认 | 定义 |
| --- | --- | --- | --- | --- |
| `version_num` | `varchar(32)` | 否 | 无 | 主键，当前Alembic迁移revision；不等于产品内容版本 |

没有业务外键。部署前检查只有一个head；不自动删库重建。版本ID长度在Alembic脚本生成时遵守此列限制。

### 5.1 E01-04实施范围

首个revision为`0001_infrastructure_schemas`：创建六个模块schema及本节版本表，不创建业务占位表。迁移账号持有对象所有权；运行账号仅获schema USAGE和版本表SELECT，后续迁移逐表授予权限。

部署命令`deermind-database upgrade`在一个事务内取得部署锁、执行迁移并更新版本。重复升级不清库；遇到来源不明的已有schema则拒绝接管；失败整体回滚。API／Worker只核对版本，不执行DDL；脚本随后端wheel发布。

### 5.2 E01-05实施范围

`0002_atomic_facts`依赖首个revision，建立runtime.events、runtime.scope_event_heads、runtime.projection_receipts、product.accounts及product.command_receipt。字段沿各分册；应用仅获当前需要的列/表权限，事件及投影收据不可改删。E01-05完成时总计6张表（含迁移表），不等于114张规划表全部落库。

首个生产者保存已有合同中的初始账号事实，不开放登录/开户API。共同事务、幂等和失败验证见[事实保存交付](../../../../src/m1/deploy/environments/local-wsl/E01-05-facts.md)。

### 5.3 E01-06实施范围

`0003_file_objects`依赖`0002_atomic_facts`，建立runtime.file_objects及产物键唯一索引。文件登记只追加；新增`fact`类别承载非AI专属的事实正文，字段仍以[运行分册§1](database/Business_Runtime.md#1-runtimefile_objects)为准。本批完成后共7张表（含迁移表），file_uploads随教材上传实现。验证见[文件交付](../../../../src/m1/deploy/environments/local-wsl/E01-06-files.md)。

### 5.4 E01-08重建维护接线

迁移`0004_projection_rebuilds`只追加runtime.projection_offsets与runtime.projection_rebuilds，字段及关系见[运行分册§19—20](database/Business_Runtime.md#19-runtimeprojection_offsets)。E01-08落库9张表（含alembic_version）；规划总数113张，其中新增维护记录1张。按次生成的隔离副本不计入规划表数。

维护账号独占迁移/重建锁；正式查询行、在线收据和进度、维护结果事件及记录一起提交。失败保留旧查询数据，本批副本随事务回滚。新批只在成功时记录完整扫描位置，既有维护记录及表结构保留。应用账号不能读写维护表或副本，旧迁移不改写；行为及限制见[公共运行§2.6](foundations/System_Foundation_Design.md#26-历史补读实时接续与重建)。

### 5.5 E01-09认证迁移

`0005_auth_sessions`追加credentials、auth_sessions及login_attempts，当时实际12张表。凭据、会话、限流是控制数据，不从事件恢复。

E01-10的`0006_account_usage`追加既定guardian_records、student_guardian_relations、usage_confirmations和usage_conditions，实际16张表，规划114张不变。开户/重置要求应用受控插入凭据及更新散列、代次、时间，替代E01-09仅查询散列的阶段权限；账号身份、角色、物理删除和DDL仍不可由应用修改。字段与授权列只在[Product数据字典](database/Business_Product.md)维护，部署和验证见[E01-10记录](../../../../src/m1/deploy/environments/local-wsl/E01-10-account-usage.md)。

### 5.5 课程与整项任务评价

| 迁移 | 字典变化 | 核对条件 |
| --- | --- | --- |
| 0049 | 空间冻结活动来源，活动和上下文允许引用活动指引 | 每条记录只能有一种活动来源 |
| 0050、0051 | 教材内容及领域模型增加生成中和失败状态 | 失败版本保留原因，与随后创建的版本分开 |
| 0052、0054 | 课程题库目录、旧配题关系与匹配工作 | 已核验版本与最新版本可以不同。无静态配题关系也能供题 |
| 0053 | 证据、掌握修订及当前索引允许方法键同时为空 | 空方法键的同一来源、Claim 修订、方面只计一次，当前分项在同一空间只有一行 |

## 6. 自检与审阅范围

首轮字段稿的表字段、官方Temporal Schema及Mermaid语法核对见[登记§92](../../DECISIONS.md#92-m1完整数据库设计与字段字典)。本轮检查字段承接、主外键及索引列、链接和升版；早期归并结果见[登记§93](../../DECISIONS.md#93-数据库定义单一维护与schema边界)。该段是首轮字段稿的检查范围；E01-04迁移验证另见[交付记录](../../../../src/m1/deploy/environments/local-wsl/E01-04-database.md)，不等于当前全部规划表或性能验收完成。

核对任务与题库变更时，以对应迁移确认已建表的类型、枚举和唯一性。对照管理命令、供题事实和空间查询校验读写边界。后续如调整约束，须同步字段分册和责任合同。

首轮字段稿明确的落表位置包括最小监护关系/使用确认、Interaction的resume_actions和Alembic元表。已有账号、活动、文件、AI和概率记录按原职责落表，没有新增权限平台、算法配置页面、监控库或Evolution库。

实现阶段从本稿编写迁移，并核对精确JSON Schema、约束和回滚行为；不能用“实现再定”遗漏本册已列的字段。索引性能和容量用真实运行验证；不以文档静态检查替代工程验证。

E01-12的`0007_event_delivery`接线既定handoffs、handoff_attempts、subscription_receipts及delivery_failures；实际20张表（含alembic_version），规划114张不变。应用不得删除交接历史或改写收据；发布身份固定，状态列按最小授权更新。字段、唯一键及索引见[Runtime数据字典§9—12](database/Business_Runtime.md#9-runtimehandoffs)，交付见[E01-12](../../../../src/m1/deploy/environments/local-wsl/E01-12-event-delivery.md)。

E01-13的`0008_execution`增加既定执行四表，该步接线后为24张表（含alembic_version）；字段和归属外键见[Runtime§5—8](database/Business_Runtime.md#5-runtimeexecution_authorizations)，接线及证据见[E01-13](../../../../src/m1/deploy/environments/local-wsl/E01-13-execution.md)。

E01-14通过`0010_waits_results`接线结果与等待五表，当前实际29张表；字段、关系及约束见[Runtime§13—17](database/Business_Runtime.md#13-runtimewaits)，复核见[E01-14](../../../../src/m1/deploy/environments/local-wsl/E01-14-waits.md)。

## 修订记录

| 版本 | 日期 | 修改 |
| :--- | :--- | :--- |
| v0.1 | 2026-11-15 | 首次汇总三个库、全部表与字段、关系图及维护边界；字段稿待审阅 |
| v0.2 | 2026-11-15 | 物理表定义集中到数据库分册；模块保留流程、接口和事务规则。保持同库schema划分，未改原型或编码。见MVP决定登记§93。 |
| v0.3 | 2026-11-15 | 明确学习空间身份同值及同目标内追加采用；不改表结构。见MVP决定登记§95。 |
| v0.4 | 2026-11-15 | 统一事件事实源、正文来源及查询投影，承接同事务写入与按需订阅；见MVP决定登记§96。本轮仅修改文档。 |
| v0.5 | 2026-11-15 | 同步工程目录、职责依赖、Vue客户端及OpenAPI生成边界。仅文档修订，见MVP决定登记§97。 |
| v0.6 | 2026-11-15 | 补齐事件正文、记录映射、状态或读取边界；容量及保留候选仍待确认。仅文档修订，见MVP决定登记§98。 |
| v0.7 | 2026-11-15 | 登记E01-02三个库及官方Temporal Schema已建立；业务表尚未迁移 |
| v0.8 | 2026-11-16 | 登记E01-04首批schema迁移、版本表和权限；业务表仍随增量建立 |
| v0.9 | 2026-11-16 | 登记E01-05五张表及原子保存迁移，字段继续由分册维护 |
| v0.10 | 2026-11-16 | 登记E01-06文件登记迁移与附件类别 |
| v0.11 | 2026-11-16 | 接线E01-08两张维护表，规划总数调整为113张 |
| v0.12 | 2026-11-16 | 登记E01-09认证三表及新增限流控制表，规划共114表 |
| v0.13 | 2026-11-16 | 登记E01-10既定四表迁移；规划总数不变 |
| v0.14 | 2026-11-16 | 登记E01-12交接四表迁移，规划表总数不变 |
| v0.15 | 2026-11-16 | 登记0008执行四表迁移，规划表总数不变 |
| v0.16 | 2026-11-16 | 登记0009多表维护元数据迁移，表数量不变 |
| v0.17 | 2026-11-16 | 登记0010结果与等待五表，实际29张表，规划总数不变 |
| v0.18 | 2026-11-16 | 登记0011 AI调用七表，实际36张表，规划总数不变 |
| v0.19 | 2026-11-22 | 同步单批重建的事务边界 |
| v0.20 | 2026-11-22 | 同步教材和领域入库相关字段 |
| v0.21 | 2026-11-24 | 同步学生与固定课程版本的空间唯一性 |
| v0.22 | 2026-11-27 | 迁移 0043 新增教材版本与节点，目标固定引用提炼版本 |
| v0.23 | 2026-11-28 | 迁移 0047 增加课程目录和活动指引版本 |
| v0.24 | 2026-11-28 | 收录课程目录和活动指引版本 |
| v0.25 | 2026-11-29 | 迁移 0048 支持学习目标草稿和删除引用检查。 |
| v0.26 | 2026-12-11 | 对齐课程题库、任务评价与复测的数据关系，补齐至迁移 0054 的变更。 |
| v0.27 | 2026-12-20 | 更新分册导航和关联引用，区分当前设计与交付基线。 |
