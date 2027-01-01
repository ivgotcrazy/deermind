# deermind 数据库：领域空间数据字典

> **版本**：v0.19<br>
> **状态**：设计合同；迁移覆盖范围见实施计划<br>
> **维护与评审**：Codex 编写及自检，用户审阅<br>
> **更新日期**：2027-01-01<br>
> **修订说明**：记录 0080 的仅供讲解列更新权限。

**课程内供题。** 课程题目与领域对象共用身份和版本表。题库目录指向可复用的核验版本。真正采用的 Task、Claim 方面和整题快照由本次供题与出示事实关联。见[课程题库合同](../contracts/Domain_API.md#course-bank)。

本分册是[数据库设计](../Database_Design.md)的字段附录，共 **12 张表、126 个列定义**。处理流程、接口和业务载荷由[Domain_Space_Design.md](../modules/Domain_Space_Design.md) §1、§4.3、§6.2维护；本文是物理表、字段、约束和索引的唯一维护位置。

迁移 `0012_domain_roots` 建立 §1、§2 和 §9 三张表。E02-03 复用这些表保存 `kc` 身份及版本。迁移 `0013_kc_versions` 授予应用角色更新 `object_identity.head_version`、`catalog_revision` 两列的权限。应用角色对版本表仅可查询和插入。§9 的 `input_artifact_id` 保持为空，外键随 §6 建表补齐。

## 表目录与关系

| 表 | 用途 |
| --- | --- |
| [object_identity](#1-domainobject_identity) | 含课程题目的领域对象身份 |
| [object_version](#2-domainobject_version) | 完整领域对象版本，含删除标记 |
| [object_reference](#3-domainobject_reference) | 版本正文内引用的可查询投影 |
| [intake_submission](#4-domainintake_submission) | Domain接收教材来源的固定结论 |
| [intake_item](#5-domainintake_item) | 待入库条目及处理状态 |
| [artifact](#6-domainartifact) | 输入、定义候选及检查依据 |
| [kc_test_path](#7-domainkc_test_path) | 已确认的KC直接检验路径 |
| [supply_batch](#8-domainsupply_batch) | 一次用途明确的供题结果 |
| [command_receipt](#9-domaincommand_receipt) | 领域写命令的幂等收据 |
| [bank_entry](#10-domainbank_entry) | 课程题目目录与当前供选版本 |
| [item_task_link](#11-domainitem_task_link) | 旧静态配题关系的投影 |
| [item_proof](#12-domainitem_proof) | 本人点名重做时按固定题版准备的判据 |

图中实体前缀是schema；实线为列外键，虚线为复合键或受程序校验的固定引用。图按“可有多条引用”展示；一对一关系的UQ/PK以表下注明为准，不能忽略唯一约束。跨schema关系在总册集中列出。

```mermaid
erDiagram
    domain__object_identity {
        uuid object_id PK
    }
    domain__object_version {
        uuid object_id PK
        bigint version PK
    }
    domain__object_reference {
        uuid owner_id PK
        bigint owner_version PK
        text path PK
    }
    domain__intake_submission {
        uuid submission_id PK
    }
    domain__intake_item {
        uuid item_id PK
    }
    domain__artifact {
        uuid artifact_id PK
    }
    domain__kc_test_path {
        uuid confirmation_id PK
    }
    domain__supply_batch {
        uuid batch_id PK
    }
    domain__command_receipt {
        uuid receipt_id PK
    }
    domain__bank_entry {
        uuid item_id PK
        uuid course_id FK
        bigint selected_version
    }
    domain__item_task_link {
        uuid item_id PK
        bigint item_version PK
        text unit_key PK
        uuid task_id PK
        bigint task_version PK
    }
    domain__item_proof {
        uuid proof_ref PK
        uuid course_id FK
        uuid item_id FK
        bigint version FK
    }
    domain__object_identity ||--o| domain__bank_entry : item_id
    domain__object_version |o..o| domain__bank_entry : selected_version
    domain__bank_entry ||--o{ domain__item_task_link : legacy_links
    domain__bank_entry ||..o{ domain__item_proof : course_item
    domain__object_version ||..o{ domain__item_proof : fixed_version
    domain__artifact |o--o{ domain__command_receipt : "input_artifact_id"
    domain__artifact ||--o{ domain__intake_item : "input_artifact_id"
    domain__artifact ||--o{ domain__intake_submission : "input_artifact_id"
    domain__artifact ||--o{ domain__kc_test_path : "basis_artifact_id"
    domain__artifact ||--o{ domain__supply_batch : "input_artifact_id"
    domain__command_receipt |o--o{ domain__intake_item : "processed_request_ref"
    domain__intake_item |o--o{ domain__intake_item : "parent_item_id"
    domain__object_identity |o--o{ domain__object_identity : "domain_id"
    domain__object_identity ||--o{ domain__artifact : "domain_id"
    domain__object_identity ||--o{ domain__intake_item : "domain_id"
    domain__object_identity ||--o{ domain__intake_submission : "domain_id"
    domain__object_identity ||--o{ domain__object_version : "object_id"
    domain__object_version ||..o{ domain__kc_test_path : "KC Task Solution exact versions"
    domain__object_version ||..o{ domain__object_reference : "owner_id owner_version / target_id target_version"
```

## 1. `domain.object_identity`

数据性质：确定性派生索引；来源和重建规则见[事件正文§3.1](../contracts/Event_Facts.md#31-派生索引与控制数据)。不保存独立历史事实。

领域、知识、任务与课程题目共用稳定身份。早期方法和题目实例沿原类型读取。

主键：`(object_id)`。写入方式：仅头及目录修订可更新。

| 字段 | PostgreSQL 类型 | 可空 | 默认值 | 定义、约束与引用 |
| --- | --- | --- | --- | --- |
| `object_id` | `uuid` | 否 | 无 | 全局稳定身份，主键 |
| `kind` | `text` | 否 | 无 | `domain`、`kc`、`task`、`bank_item`，兼容 `solution`、`task_instance` |
| `domain_id` | `uuid` | 是 | 无 | 所属Domain；根对象为空；FK → `domain.object_identity.object_id` |
| `head_version` | `bigint` | 否 | 无 | 当前头版本；正整数 |
| `source_edition_id` | `uuid` | 是 | 无 | 外键指向发布该定义的教材提炼。已归属的成员只能从提炼新版本重新生成 |
| `catalog_revision` | `bigint` | 是 | 无 | 领域目录运行计数；Domain必须有值，成员必须为空，不是内容版本 |

约束与关系：CHECK根Domain的domain_id为空且catalog_revision非空，成员反之；domain_id目标必须是Domain；FK(object_id,head_version)→object_version延迟到提交；类型归属不改。

查询索引：主键；(domain_id,kind,object_id)。

## 2. `domain.object_version`

数据性质：事件生成的业务投影。正文类型及产生事件见[事件正文登记](../contracts/Event_Facts.md#3-事实正文与投影登记)；修改本行只能由已提交新事实的投影器执行，原始事件不可覆盖。


完整领域对象版本，含删除标记。

主键：`(object_id,version)`。写入方式：只追加。

| 字段 | PostgreSQL 类型 | 可空 | 默认值 | 定义、约束与引用 |
| --- | --- | --- | --- | --- |
| `object_id` | `uuid` | 否 | 无 | 对象；主键组成字段；FK → `domain.object_identity.object_id` |
| `version` | `bigint` | 否 | 无 | 从1递增的内容版本；主键组成字段 |
| `content_schema_version` | `bigint` | 否 | 无 | 正文语法版本；正整数 |
| `content` | `jsonb` | 否 | 无 | 按 kind 读取正文。课程题保存 [BankItemContent](../contracts/Domain_API.md#整题与作答项)，含整题 `question_type`、题干、配图和来源。各问 `units[]` 内保存设问、`responses`、私有 `answer_key`、参考答案、判据和 `solutions` |
| `is_deleted` | `boolean` | 否 | false | 本版是否表示软删除；仍保存完整正文 |
| `created_at` | `timestamptz` | 否 | 无 | 服务端写入时间；UTC |
| `created_by` | `jsonb` | 否 | 无 | 创建者或服务授权身份；Ref，见总册§3 |
| `change_note` | `text` | 否 | 无 | 新建、修订或软删除原因，非空 |
| `source_event_id` | `uuid` | 否 | 无 | 生成该行正文的事件；逻辑引用runtime.events.event_id。正文按record_type和本行主键定位；原文不依赖本行反查 |

约束与关系：引用的旧版保持；M1没有物理删除；不能修改旧版JSON。

查询索引：source_event_id；主键及上述唯一键；其他索引遵循总册§3。

## 3. `domain.object_reference`

数据性质：确定性派生索引；来源和重建规则见[事件正文§3.1](../contracts/Event_Facts.md#31-派生索引与控制数据)。不保存独立历史事实。

版本正文内引用的可查询投影。

主键：`(owner_id,owner_version,path)`。写入方式：只追加。

新模型以 `task_knowledge` 指向知识任务对应的 KC，以 `task_prerequisite` 保存任务级先修关系。题目实例、方法与方法先修关系用于原版本读取。迁移 `0014_domain_references` 建立本表及版本外键，应用只查询和插入。

| 字段 | PostgreSQL 类型 | 可空 | 默认值 | 定义、约束与引用 |
| --- | --- | --- | --- | --- |
| `owner_id` | `uuid` | 否 | 无 | 持有引用的对象；主键组成字段 |
| `owner_version` | `bigint` | 否 | 无 | 持有者精确版本；主键组成字段 |
| `path` | `text` | 否 | 无 | 正文内唯一JSON路径；主键组成字段 |
| `relation_kind` | `text` | 否 | 无 | task_method、task_knowledge、method_prerequisite、task_prerequisite、prerequisite_method_scope、instance_task、reference_solution。历史数据仍可读取 solution_kc |
| `target_id` | `uuid` | 否 | 无 | 被引用对象 |
| `target_version` | `bigint` | 否 | 无 | 被引用精确版本 |

约束与关系：FK(owner_id,owner_version)及FK(target_id,target_version)→object_version；同提交从正文提取，path定位具体关系或题内参考；与正文一致，不可单独编辑；不额外发明子调用树。

查询索引：主键；(target_id,target_version,relation_kind)；(owner_id,owner_version,relation_kind)。

## 4. `domain.intake_submission`

数据性质：事件生成的业务投影。正文类型及产生事件见[事件正文登记](../contracts/Event_Facts.md#3-事实正文与投影登记)；修改本行只能由已提交新事实的投影器执行，原始事件不可覆盖。


Domain接收教材来源的固定结论。

主键：`(submission_id)`。写入方式：只追加。

| 字段 | PostgreSQL 类型 | 可空 | 默认值 | 定义、约束与引用 |
| --- | --- | --- | --- | --- |
| `submission_id` | `uuid` | 否 | 无 | 受理身份；主键组成字段 |
| `trigger_event_id` | `uuid` | 否 | 无 | 唯一触发事实；逻辑引用 runtime.events.event_id |
| `domain_id` | `uuid` | 否 | 无 | 目标领域；FK → `domain.object_identity.object_id` |
| `product_submission_ref` | `jsonb` | 否 | 无 | 产品提交包；Ref，见总册§3 |
| `input_artifact_id` | `uuid` | 否 | 无 | 受理输入；FK → `domain.artifact.artifact_id` |
| `outcome` | `text` | 否 | 无 | received 或 rejected |
| `item_refs` | `jsonb` | 否 | '[]'::jsonb | 产生的待入库内容；Ref[]，固定版本；空数组表示没有，不表示未知 |
| `issues` | `jsonb` | 否 | '[]'::jsonb | Issue[] |
| `decision_event_id` | `uuid` | 否 | 无 | 受理事实；逻辑引用runtime.events |
| `created_at` | `timestamptz` | 否 | 无 | 服务端写入时间；UTC |
| `source_event_id` | `uuid` | 否 | 无 | 生成该行正文的事件；逻辑引用runtime.events.event_id。正文按record_type和本行主键定位；原文不依赖本行反查 |

约束与关系：UQ(trigger_event_id)；rejected时item_refs为空且issues非空；received记录完整待办映射，同一待办可被多个提交引用。

查询索引：source_event_id；主键及上述唯一键；其他索引遵循总册§3。

## 5. `domain.intake_item`

数据性质：事件生成的业务投影。正文类型及产生事件见[事件正文登记](../contracts/Event_Facts.md#3-事实正文与投影登记)；修改本行只能由已提交新事实的投影器执行，原始事件不可覆盖。


待入库条目及处理状态。

主键：`(item_id)`。写入方式：来源固定；处理状态可更新。

| 字段 | PostgreSQL 类型 | 可空 | 默认值 | 定义、约束与引用 |
| --- | --- | --- | --- | --- |
| `item_id` | `uuid` | 否 | 无 | 待办身份；主键组成字段 |
| `domain_id` | `uuid` | 否 | 无 | 领域；FK → `domain.object_identity.object_id` |
| `candidate_key` | `text` | 否 | 无 | 由来源所有者、导入、候选ID/修订和采用依据生成；不使用名称或AI相似度 |
| `source_ref` | `jsonb` | 否 | 无 | IntakeSource，含精确候选、候选正文EventPartRef及采用引用 |
| `input_artifact_id` | `uuid` | 否 | 无 | 固定输入；FK → `domain.artifact.artifact_id` |
| `kind` | `text` | 否 | 无 | kc、task_instance、reference |
| `title` | `text` | 否 | 无 | 从固定候选原文取出的非空标题，供待办列表查看 |
| `group_id` | `uuid` | 否 | 无 | 同次提交分组身份 |
| `parent_item_id` | `uuid` | 是 | 无 | 同批参考解法对应的题目待办；FK → `domain.intake_item.item_id` |
| `parent_instance_ref` | `jsonb` | 是 | 无 | 已有题目精确版本；与parent_item二选一；Ref，见总册§3 |
| `state` | `text` | 否 | 无 | 枚举：pending、completed、removed |
| `revision` | `bigint` | 否 | 无 | 从1递增；写入时比较预期修订，不以时间代替 |
| `result_ref` | `jsonb` | 是 | 无 | 已加入KC、已关联题目或题内解法的结果；Ref，见总册§3 |
| `processed_request_ref` | `uuid` | 是 | 无 | 处理收据；FK → `domain.command_receipt.receipt_id` |
| `created_at` | `timestamptz` | 否 | 无 | 服务端写入时间；UTC |
| `source_event_id` | `uuid` | 否 | 无 | 生成该行正文的事件；逻辑引用runtime.events.event_id。正文按record_type和本行主键定位；原文不依赖本行反查 |

约束与关系：UQ(domain_id,candidate_key)；reference必须恰有一个父绑定，其他kind两者均空；删除待办不删领域对象。

查询索引：source_event_id；主键、唯一键；(domain_id,state,item_id)；parent_item_id。

## 6. `domain.artifact`

数据性质：事件生成的业务投影。正文类型及产生事件见[事件正文登记](../contracts/Event_Facts.md#3-事实正文与投影登记)；修改本行只能由已提交新事实的投影器执行，原始事件不可覆盖。


输入、定义候选及检查依据。

主键：`(artifact_id)`。写入方式：只追加。

| 字段 | PostgreSQL 类型 | 可空 | 默认值 | 定义、约束与引用 |
| --- | --- | --- | --- | --- |
| `artifact_id` | `uuid` | 否 | 无 | 固定材料身份；主键组成字段 |
| `domain_id` | `uuid` | 否 | 无 | 领域；FK → `domain.object_identity.object_id` |
| `kind` | `text` | 否 | 无 | input、definition_candidate、classification_check、use_check、readiness_check |
| `input_ref` | `jsonb` | 是 | 无 | 所检查的原输入；Ref，见总册§3 |
| `definition_refs` | `jsonb` | 否 | '[]'::jsonb | 检查采用的固定定义；Ref[]，固定版本；空数组表示没有，不表示未知 |
| `payload` | `jsonb` | 否 | 无 | Domain§2/§5.3对应kind合同：候选正文或逐项匹配结论、缺口、引用依据；不能将模型结论当保存授权 |
| `rule_ref` | `jsonb` | 是 | 无 | 所用检查规则版本；Ref，见总册§3 |
| `model_call_ref` | `jsonb` | 是 | 无 | 需要AI时的调用依据；Ref，见总册§3 |
| `command_ref` | `jsonb` | 是 | 无 | 触发命令；Ref，见总册§3 |
| `created_at` | `timestamptz` | 否 | 无 | 服务端写入时间；UTC |
| `source_event_id` | `uuid` | 否 | 无 | 生成该行正文的事件；逻辑引用runtime.events.event_id。正文按record_type和本行主键定位；原文不依赖本行反查 |

约束与关系：按字段引用及总册公共约束检查；无额外唯一键。

查询索引：source_event_id；主键；(domain_id,kind,artifact_id)。

## 7. `domain.kc_test_path`

数据性质：事件生成的业务投影。正文类型及产生事件见[事件正文登记](../contracts/Event_Facts.md#3-事实正文与投影登记)；修改本行只能由已提交新事实的投影器执行，原始事件不可覆盖。


已确认的KC直接检验路径。

迁移 `0015_kc_test_paths` 落地 §6 和 §7。确认记录与依据同事务插入，依据不足时仅增加 §6 的 `readiness_check`。应用角色只能查询和插入这两表。

主键：`(confirmation_id)`。写入方式：只追加。

| 字段 | PostgreSQL 类型 | 可空 | 默认值 | 定义、约束与引用 |
| --- | --- | --- | --- | --- |
| `confirmation_id` | `uuid` | 否 | 无 | 路径确认身份；主键组成字段 |
| `kc_id` | `uuid` | 否 | 无 | KC的稳定身份 |
| `kc_version` | `bigint` | 否 | 无 | KC的精确版本；正整数；与ID组成逻辑引用 domain.object_version |
| `task_id` | `uuid` | 否 | 无 | Task的稳定身份 |
| `task_version` | `bigint` | 否 | 无 | Task的精确版本；正整数；与ID组成逻辑引用 domain.object_version |
| `solution_id` | `uuid` | 否 | 无 | Solution的稳定身份 |
| `solution_version` | `bigint` | 否 | 无 | Solution的精确版本；正整数；与ID组成逻辑引用 domain.object_version |
| `basis_artifact_id` | `uuid` | 否 | 无 | 直接检验依据；FK → `domain.artifact.artifact_id` |
| `confirmed_by` | `jsonb` | 否 | 无 | 确认者；Ref，见总册§3 |
| `confirmed_at` | `timestamptz` | 否 | 无 | 服务端写入时间；UTC |
| `source_event_id` | `uuid` | 否 | 无 | 生成该行正文的事件；逻辑引用runtime.events.event_id。正文按record_type和本行主键定位；原文不依赖本行反查 |

约束与关系：三组ID/version均FKobject_version；核对Solution属于Task且直接引用KC；依据说明本Task如何直接检验KC，不仅是引用。

唯一键和查询索引：`task_id,task_version,solution_id,solution_version,kc_id,kc_version` 固定唯一确认；主键及 `source_event_id` 可查。

## 8. `domain.supply_batch`

数据性质：事件生成的业务投影。正文类型及产生事件见[事件正文登记](../contracts/Event_Facts.md#3-事实正文与投影登记)；修改本行只能由已提交新事实的投影器执行，原始事件不可覆盖。


一次用途明确的供题结果。

主键：`(batch_id)`。写入方式：只追加。

| 字段 | PostgreSQL 类型 | 可空 | 默认值 | 定义、约束与引用 |
| --- | --- | --- | --- | --- |
| `batch_id` | `uuid` | 否 | 无 | 供题批身份；主键组成字段 |
| `trigger_event_id` | `uuid` | 否 | 无 | 唯一触发事实；逻辑引用 runtime.events.event_id |
| `scope_id` | `uuid` | 否 | 无 | 学习空间身份；逻辑引用 product.learning_space.space_id |
| `input_artifact_id` | `uuid` | 否 | 无 | 供题条件；FK → `domain.artifact.artifact_id` |
| `items` | `jsonb` | 否 | 无 | SuppliedTask 列表，逐题保存当次精确引用、use_check_ref、来源、can_assess、verified_aspect 和 claim_aspects。题目版本、全部问键和整题内容由关联的 use_check 产物固定 |
| `unfilled` | `jsonb` | 否 | 无 | 未满足的需求项、原因、可重试性；不足不伪造成空成功 |
| `completed_event_id` | `uuid` | 否 | 无 | 供题完成事件；逻辑引用runtime.events |
| `created_at` | `timestamptz` | 否 | 无 | 服务端写入时间；UTC |
| `source_event_id` | `uuid` | 否 | 无 | 生成该行正文的事件；逻辑引用runtime.events.event_id。正文按record_type和本行主键定位；原文不依赖本行反查 |

约束与关系：UQ(trigger_event_id)。

查询索引：source_event_id；主键、唯一键；(scope_id,batch_id)。

## 9. `domain.command_receipt`

领域写命令的幂等收据。

主键：`(receipt_id)`。写入方式：输入固定；处理状态可更新。

| 字段 | PostgreSQL 类型 | 可空 | 默认值 | 定义、约束与引用 |
| --- | --- | --- | --- | --- |
| `receipt_id` | `uuid` | 否 | 无 | 收据身份；主键组成字段 |
| `principal_id` | `text` | 否 | 无 | 调用者稳定身份 |
| `action` | `text` | 否 | 无 | 登记命令 |
| `scope_id` | `text` | 否 | 无 | 领域或资源键 |
| `request_id` | `text` | 否 | 无 | 请求重试键 |
| `normalized_input` | `jsonb` | 否 | 无 | 去秘密后的规范化输入 |
| `input_hash` | `text` | 否 | 无 | 规范化SHA-256 |
| `state` | `text` | 否 | 无 | 枚举：accepted、completed、failed |
| `input_artifact_id` | `uuid` | 是 | 无 | 固定输入；FK → `domain.artifact.artifact_id` |
| `runtime_ref` | `uuid` | 是 | 无 | 执行身份；逻辑引用runtime.executions |
| `result_ref` | `jsonb` | 是 | 无 | 保存结果；Ref，见总册§3 |
| `error` | `jsonb` | 是 | 无 | code、message、retryable；无错误为空 |
| `created_at` | `timestamptz` | 否 | 无 | 服务端写入时间；UTC |
| `updated_at` | `timestamptz` | 否 | 无 | 服务端写入时间；UTC |

约束与关系：UQ(principal_id,action,scope_id,request_id)。

查询索引：主键及上述唯一键；其他索引遵循总册§3。

## 10. `domain.bank_entry`

迁移 [0052](../../../../../src/m1/server/migrations/versions/0052_course_item_bank.py) 建表。由 `CourseItemBankChanged` 投影，题目正文追加至 §2。目录修订、题目正文版本和可再次供题版本各自独立。

| 字段 | PostgreSQL 类型 | 可空 | 约束与用途 |
| --- | --- | --- | --- |
| `item_id` | uuid | 否 | 主键，外键指向 object_identity |
| `course_id` | uuid | 否 | 外键指向 product.course。与 item_id 组成唯一键 |
| `revision` | bigint | 否 | 正整数，每次决定递增，供并发写入校验 |
| `status` | text | 否 | draft、approved、retired |
| `lecture_only` | boolean | 否 | [0079](../../../../../src/m1/server/migrations/versions/0079_lecture_only.py) 默认 false。仅允许 retired、未供选、目录 revision 为 2。保留原题身份，题库查询及待办排除。[0080](../../../../../src/m1/server/migrations/versions/0080_lecture_grant.py) 仅向 deermind_app 补授该列的 UPDATE 权限 |
| `selected_version` | bigint | 是 | 与 item_id 共同引用 object_version。当且仅当 status 为 approved 时有值 |
| `generated_from` | uuid | 是 | 临时题生成身份。同一课程内的非空生成身份唯一 |
| `source_event_id` | uuid | 否 | 最近一次目录决定的 runtime.events 事件 |
| `face_locked` | boolean | 否 | 默认 false。[0069](../../../../../src/m1/server/migrations/versions/0069_mistakes.py) 增加，锁定后草稿只可补改答案、解法和判据 |
| `strict_key` | text | 是 | [0070](../../../../../src/m1/server/migrations/versions/0070_uploads.py) 增加，最新公开整题的严格摘要。NULL 表示尚未计算，空串表示题面不完整 |

按 `(course_id,status,item_id)` 建索引。上传收录时持课程锁分批补齐旧题摘要，按非唯一索引 `bank_strict_keys(course_id,strict_key)` 查找，再核对整题及配图。管理员筛选题型时读取最新正文 `content->>'question_type'`，供题时读取 `selected_version` 对应的正文。题型只在版本正文保存，目录不增加题型列。缺少配置的草稿不能作为解答题参与供选。

新建外部题和临时生成题均为 `draft`。外部题面自收录起锁定。只有核验通过才将 `selected_version` 指向最新版本，核验后只能停用，停用时清空指针。已出示的题目仍按[原题卡与判据快照](Business_Interaction.md#14-interactiontask_uses)回查。错题同构新题的母题身份、版本、变化目的和指定题型保存在 §6 当次 `use_check` 的 `payload.derivation`，不复制个人条目或上传记录。

## 11. `domain.item_task_link`

迁移 0052 建表，[0054](../../../../../src/m1/server/migrations/versions/0054_task_item_matching.py) 补充逐项依据。仅供旧配题数据读取及投影。新课程供题从 §10 的可用版本选择，再核验实际题面。

| 字段 | PostgreSQL 类型 | 可空 | 约束与用途 |
| --- | --- | --- | --- |
| `course_id` | uuid | 否 | 与 item_id 共同引用 bank_entry |
| `item_id` | uuid | 否 | 题目身份 |
| `item_version` | bigint | 否 | 与 item_id 共同引用 object_version |
| `unit_key` | text | 否 | 非空白作答单元键 |
| `task_id` | uuid | 否 | 任务身份 |
| `task_version` | bigint | 否 | 与 task_id 共同引用 object_version |
| `can_assess` | boolean | 否 | 当时登记的静态用途 |
| `active` | boolean | 否 | 该关联当时是否有效 |
| `source_event_id` | uuid | 否 | 外键指向 runtime.events |
| `requirement_ids` | jsonb | 否 | 当时覆盖的要求编号，默认空数组 |
| `rationale` | text | 否 | 原匹配理由，默认空串 |
| `origin` | text | 否 | manual 或 automatic，默认 manual |

主键为 `(item_id,item_version,unit_key,task_id,task_version)`。索引 `item_task_supply` 仅含 active 行，列为 course_id、task_id、task_version、can_assess。

## 12. `domain.item_proof`

迁移 [0072](../../../../../src/m1/server/migrations/versions/0072_proofs.py) 建表。用于[错题本指定原题重做](../implementation/Mistake_Notebook_Implementation.md#use)。同一题版可复用核实结果，学生读取仍须有本人有效来源。该表不改变课程核验状态和供选版本。

| 字段 | PostgreSQL 类型 | 可空 | 约束与用途 |
| --- | --- | --- | --- |
| `proof_ref` | uuid | 否 | 主键，判据准备执行 ID |
| `course_id` | uuid | 否 | 与 item_id 共同引用 bank_entry |
| `item_id` | uuid | 否 | 固定题目身份 |
| `version` | bigint | 否 | 与 item_id 共同引用 object_version |
| `strict_key` | text | 否 | 该固定题版的严格摘要 |
| `requests` | uuid[] | 否 | 加入本次准备的请求号，同号轮询不重启 |
| `state` | text | 否 | running、verified、rejected |
| `solve_candidate` | uuid | 是 | 独立求解候选，verified 时必有 |
| `review_candidate` | uuid | 是 | 复核候选，verified 时必有，独立求解明确受阻时留空 |
| `blocked_reason` | text | 是 | [0078](../../../../../src/m1/server/migrations/versions/0078_proof_reason.py) 新增。仅 rejected 可写非空白提示，同号轮询复用，不含答案和判据 |
| `answers` | jsonb | 是 | 仅 verified 时有值，含 solved、reviewed |
| `verified_at` | timestamptz | 是 | 仅 verified 时有值，取数据库核实时间 |

部分唯一索引 `item_proof_live(item_id,version,strict_key)` 仅覆盖 running 和 verified。并发请求合用一次执行，拒绝记录保留，新的请求号可以重试。

## 修订记录

| 版本 | 日期 | 修改 |
| :--- | :--- | :--- |
| v0.1 | 2026-11-15 | 逐表补齐列、键、空值、默认值、约束和关系；未执行建表或迁移 |
| v0.2 | 2026-11-15 | 物理表定义集中到数据库分册；模块保留流程、接口和事务规则。保持同库schema划分，未改原型或编码。见MVP决定登记§93。 |
| v0.3 | 2026-11-15 | 统一事件事实源、正文来源及查询投影，承接同事务写入与按需订阅；见MVP决定登记§96。本轮仅修改文档。 |
| v0.4 | 2026-11-22 | 登记首批迁移范围和随产物表接入的外键 |
| v0.5 | 2026-11-22 | 登记知识成分版本对三张表的使用和派生指针列授权 |
| v0.6 | 2026-11-22 | 登记关系索引、精确版本外键和追加权限 |
| v0.7 | 2026-11-22 | 登记 KC 确认和就绪依据投影，接通原收据依据外键 |
| v0.8 | 2026-11-22 | 补待入库标题、候选来源及受理映射 |
| v0.9 | 2026-11-28 | 登记发布提炼持有的领域成员及直接检验路径 |
| v0.10 | 2026-11-28 | 登记 0046 关系索引 |
| v0.11 | 2026-12-03 | 课程题库表 |
| v0.12 | 2026-12-11 | 补齐课程题库两张表，区分核验版本、供题快照和历史配题。 |
| v0.13 | 2026-12-20 | 同步 M1 目录调整后的文档引用。 |
| v0.14 | 2026-12-26 | 更新整题题型的版本存储、筛选和修订撤回供选规则。 |
| v0.15 | 2026-12-27 | 同步阶段 1 的固定题面的写保护。 |
| v0.16 | 2026-12-27 | 补充课程题面摘要、固定题版判据表及同构题追溯字段。 |
| v0.17 | 2027-01-01 | 补充固定题版受阻提示和跳过核验的条件。 |
| v0.18 | 2027-01-01 | 记录 0079 的仅供讲解标记与目录约束。 |
| v0.19 | 2027-01-01 | 记录 0080 的仅供讲解列更新权限。 |
