# M1 Domain API

> **版本**：v0.21<br>
> **状态**：设计合同；已实现范围和进度见实施计划<br>
> **维护与评审**：Codex 编写及自检，用户审阅<br>
> **写作规范**：[系统设计规范](../../../../top/DeerMind_System_Design_Writing_Standard.md)<br>
> **更新日期**：2027-01-01<br>
> **修订说明**：旧资料入库处理、旧题目实例写入、定义候选提取和归类核对均已停用。课程题库手工录题、教材原题收录、领域模型提炼及旧记录查询仍可使用。

<a id="course-bank"></a>
## 课程题库

以 `/api/m1/courses/{course_id}/items` 为课程管理员的题库入口。课程限定题目、来源、读取与写入权限。新管理流程使用下表。D06—D11A 描述早期独立定义、待入库及实例操作，供维护历史流程时查阅。学习目标和领域模型发布均无需调用这些旧入口。

| 操作 | 请求与结果 | 约束 |
| --- | --- | --- |
| 查看列表 | GET 根路径，支持 `status`、`source`、`question_type`、`cursor`、`limit`。`limit` 取 1–100，默认 40。返回 BankItemList | `source=external` 筛选学生上传新建的题。按最新正文的整题题型筛选后分页。缺项草稿只能在不限定题型时查到。旧 `task_id` 筛选不能代表本次可用性 |
| 查看一题 | GET `/{item_id}`，可指定正整数 version，返回 BankItemView | 省略时看最新正文。`edit_mode` 为 `full`、`answers` 或 `none`，可选的 `proof_units` 仅供管理员核验参考。revision 为目录修订，version 为所读正文版本，selected_version 为已核验的供选版本 |
| 新建 | POST `/commands`，action=create，传完整 content | 不带 item_id 和 expected_revision。手工补录用 source.kind=manual |
| 修订 | 同一命令，action=revise，传 item_id、expected_revision、完整 content | 仅最新草稿可修订，追加版本后仍为 `draft`。`answers` 仅允许补改各问答案、答案来源、答案键、判据与解法。已核验仅可停用，已停用不可恢复，越权修改返回 409 `item_locked`。已出示的题卡和作答不变 |
| 核验或停用 | 同一命令，action=approve 或 retire，传 item_id 和 expected_revision | 核验通过后 selected_version 切至最新正文，停用清空该指针。历史用题引用保持原版本 |
| 教材收录 | 教材内容发布触发自动收录。POST `/textbook-intake?tree_id=…` 可按已发布树补收 | 教材原题首次登记为 draft。旧 GET `/textbook-candidates`、`/generated-candidates` 保留来源查询 |

### 整题与作答项

自动解析中两轮确认只有交流、观察且原文和题根一致的首次占位，移出课程题库并保留同步身份。已有处理记录不自动移出。结构、客观答案、配图的关键差异通过 ItemTrace.review 提示。图变动时 BankItemContent.initial_clips 可回看初读定位，实际配图取 pictures。手工修订删除初读定位，学生题卡不带核对材料。

教材原题、手工录题、系统生成题和外部题共用 [BankItemContent](../../../../../src/m1/server/src/deermind/spaces/domain/item_bank/public.py)。`title` 用于识别，`statement` 只放公共题干和必要材料。即使只有一问也写入 `units[]`。各问 `key` 在题内唯一，`prompt` 放设问，`responses[]` 按出示顺序定义作答项。小问不设题型、不建前置关系，不能分开供题。

| 作答方式 `kind` | 公开配置 | 管理端判定依据 |
| --- | --- | --- |
| `single`、`multiple` | `options[]` 至少两个选项，每项含唯一 `key` 和非空 `text` | `answer_key` 按作答项键分别保存一个选项键或非空、不重复的选项键数组 |
| `boolean` | 无选项 | `answer_key` 按作答项键保存布尔值，`false` 有效 |
| `blank` | `prompt` 中每个 `{{key}}` 恰好对应一项，不能重用或漏写 | 参考答案写入本问 `answer` |
| `free` | 可填写文字、公式。要求画图的问须含自由作答项，设 `draw=true` | 参考答案写入本问 `answer` |

作答项键在本问内唯一，选项键在本项内唯一，均符合 `[A-Za-z0-9_-]{1,64}`。除选择外 `options` 为空。服务端按[共用规则](../../../../../src/m1/server/src/deermind/abstractions/question.py)重算 `question_type`。全题只有单选或多选时为 `choice`，全判断为 `judge`，全填空为 `fill`，含自由作答或跨上述类别混合时为 `solution`。有问缺设问或作答项时返回 `null`，不得据此供题。

### 整题核验与使用

- `draft` 待核验，`approved` 可供选，`retired` 停用。核验时要求 `structured=true`、每问有设问及有效作答项、`missing_materials` 为空、整卡可呈现且满足容量限制。教材配图按 `unit_key` 归问，省略则属公共题干。依赖原图的问必须有对应或共用的非可选图，作答底图须绑定画图问。
- 每问都要有 `answer_basis` 和至少一种 `solutions[]`。解法含 `content`、`origin`，可附 `source_node_id` 和 `kc_refs`。混合问同时补齐客观项的 `answer_key` 与填空或自由作答的 `answer`。题内解法、答案键和判据仅用于授权核验及判题。缺一问的材料或依据即整题退回。
- 供题按已核验版本和本次用途选择整题，指定题型时按实际题卡复核。临时生成题可在本次使用，登记为 `source.kind=generated`、`draft`，核验后才可复用。学生题卡和提交见 [I05](Interaction_API.md#i05)。

**写入和恢复。** 每次命令须有 request_id、change_note。成功返回 BankReceipt 的 request_ref 和 result。重复请求沿[公共收据 R04](Runtime_Protocols.md#r04)按课程补读。请求号冲突或目录修订过期返回 409。缺少材料或判定依据返回 422。共享 DTO 保留 link、unlink、links、at_risk_tasks 以读取旧记录，提交静态关联命令返回 422 `runtime_task_selection`。

共同类型与回执见[总册](../API_and_Message_Design.md)。接口只接受已授权领域及精确对象引用；所有定义/内容结构以[Domain§1](../modules/Domain_Space_Design.md#1-领域对象身份与关系)为唯一来源。API不直接接收数据库行或模型任意生成的ID。

来源通则：业务ID及查询响应维持现有形状，来源字段source_event_id:ID指向生成该对象的事实；正文片段返回EventPartRef。正文读取来自事件及固定附件，业务表只是投影。内部适配器负责本业务用途和范围，不从私有表提供独立原文；写请求仍走原业务入口，客户端不能指定事件内容或source_event_id。

E02-01 接入 D01、D02、D04 和 D13 的管理员领域根分支。各请求携带当前 `X-Expected-Session`，D02 另带 `X-CSRF-Token`。

## 响应对象

| 类型 | 字段 | 约束 |
| --- | --- | --- |
| DomainRow | object_ref:ObjectRef(domain)、name:string、description:RichContent\|null、is_deleted:boolean | 当前可见领域 |
| ObjectRow | object_ref:ObjectRef、name:string、is_deleted:boolean、gaps:Issue[] | 列表为头版本；历史详情另读 |
| ObjectView | object_ref:ObjectRef、content:对应对象载荷、content_ref:ContentRef、is_identity_deleted:boolean、source_refs:Ref[]、gaps:Issue[] | content按所请求view裁剪；绝不把完整数据库快照直接交学生 |
| ContentRef | {owner:"domain",object_ref:ObjectRef,path:string}或{owner:"domain",artifact_id:ID,path:string} | 二选一；path为授权JSON Pointer，不授予额外读取权 |
| IntakeView | item_id:ID、revision:Revision、kind:kc/task_instance/reference、group_ref:Ref、source_ref:Ref、content_ref:ContentRef、parent_ref:Ref\|null、state:string、result:对象\|null | state及分支结果沿Domain§6.4／§2.3；不返回其他来源 |
| ArtifactView | artifact_ref:Ref、kind:string、payload:对应已登记产物、definition_refs:ObjectRef[]、source_refs:Ref[]、issues:Issue[] | 提取/归类/就绪产物结构沿Domain§3.2／4.1／5.3；kind不是任意JSON仓库 |

<a id="d01"></a>
## D01 领域列表

`GET /domains` → `domain.query_content`。权限：管理员及已获领域读取授权的使用者。处理规则：[Domain处理规则](../modules/Domain_Space_Design.md#61-domainquery_content)。

除路径与共同认证头外，无业务请求字段。

响应：200，直接返回下列对象。

| 字段 | 类型 | 必填／缺省 | 含义与约束 |
| --- | --- | --- | --- |
| `items` | DomainRow[] | 是 | M1返回完整可见列表，不含删除领域 |

处理边界：只读；无数据不等于读取失败，不产生学习或评价事件。

列表返回当前未删除的领域根及首版来源 `source_event_id`，管理端按名称查找。说明和覆盖范围通过 D04 读取。

错误：共同错误见[总册§2](../API_and_Message_Design.md#2-认证回执与错误)。

请求／查询参数（示意数据）：

```json
{}
```

<a id="d02"></a>
## D02 保存领域定义

`POST /domain-definitions` → `domain.save_definition`。权限：管理员。处理规则：[Domain处理规则](../modules/Domain_Space_Design.md#21-domainsave_definition)。

请求字段（路径字段不重复放入正文）：

| 字段 | 类型 | 必填／缺省 | 含义与约束 |
| --- | --- | --- | --- |
| `request_id` | RequestId | 是 | 同一次操作重试沿用；不随重新连接改变 |
| `object_kind` | domain/task/solution/kc | 是 | 不能使用task_instance |
| `action` | create/update/soft_delete | 是 | 更新或删除均追加版本 |
| `domain_id` | ID | 新建成员是 | 新建Domain省略 |
| `object_ref` | ObjectRef | update/soft_delete是 | 当前编辑基准 |
| `expected_version` | Revision | update/soft_delete是 | 与被修改对象基准一致 |
| `definition` | 对应Domain§1.2载荷 | create/update是 | 完整定义；soft_delete省略 |
| `candidate_ref` | Ref | 否 | 采用提取建议时携带 |
| `change_note` | string | 是 | 变更原因；非空 |

成功：200 `MutationReceipt`，其中`result`为下表；需要后台检查的分支另按说明返回202。

| 字段 | 类型 | 必填／缺省 | 含义与约束 |
| --- | --- | --- | --- |
| `object_ref` | ObjectRef | 是 | 保存后的精确版本 |
| `content_ref` | ContentRef | 是 | 新内容 |
| `gaps` | Issue[] | 是 | 合法但未准备完整的缺口 |

课程知识任务可以直接引用 KC。前置任务写在任务级，发布时按固定版本校验。D02 保留独立定义命令和软删除，课程模型编辑见[教材版本](Product_API.md#material-editions)。

当前接受领域新建及知识成分新建、修订、软删除。名称和变更说明须非空。领域说明和覆盖范围可选。知识成分的 `definition`、`applicability` 必填，`examples`、`non_examples` 可选。正文采用 [RichContent](../modules/Domain_Space_Design.md#14-文字公式图表的统一内容结构) 的 `definition` 用途，直接维护入口的 `source_refs` 为空。非法正文返回 400，`issues[].path` 标出对应字段或内容块。

新建知识成分携带 `domain_id`。修订与软删除由 `object_ref` 找到其所属领域，且 `object_ref.version`、`expected_version`、当前版本须相同。软删除省略 `definition`，提交的版本保留上一版正文并标记删除。

`object_kind=task` 沿用成员新建、修订和软删除的请求及版本规则。Task 载荷见 [Domain §1.2 与 §3.1](../modules/Domain_Space_Design.md#31-可检查的任务定义)。变量和限制写在内容正文，保存时校验正文结构。未填正文为 `null`，缺项在 `gaps` 返回。

兼容入口 E02-05 接受独立定义的 `object_kind=solution`，原请求可沿收据补读。课程领域模型使用任务级评估要求，题目解法由课程题库管理。非法引用或依赖循环返回带字段位置的错误。

服务端分配领域 ID，将 `DomainDefinitionSaved`、首版、领域头、投影收据和请求收据同事务提交。原请求编号与内容相同时返回原结果，原编号用于不同内容时返回 409。

错误：共同错误见[总册§2](../API_and_Message_Design.md#2-认证回执与错误)；version_conflict；dependency_cycle；invalid_reference。

请求／查询参数（示意数据）：

```json
{
  "request_id": "domain-01",
  "object_kind": "domain",
  "action": "create",
  "definition": {
    "name": "小学数学",
    "coverage": null,
    "description": null
  },
  "change_note": "建立领域"
}
```

<a id="d03"></a>
## D03 领域对象列表

`GET /domains/{domain_id}/objects` → `domain.query_content`。权限：管理员/获授权内容选择入口。处理规则：[Domain处理规则](../modules/Domain_Space_Design.md#61-domainquery_content)。

请求字段（路径字段不重复放入正文）：

| 字段 | 类型 | 必填／缺省 | 含义与约束 |
| --- | --- | --- | --- |
| `kinds` | 对象kind[] | 否；所有可见种类 | 查询串同名参数重复表示数组 |
| `name` | string | 否 | 名称子串 |
| `task_ref` | ObjectRef，各可选 | 否 | 请求查询串用JSON序列化对象；必须同域 |
| `solution_ref` | ObjectRef(solution) | 否 | 请求查询串用JSON序列化对象；必须同域 |
| `availability` | string | 否 | 按已登记用途状态筛选 |
| `purpose` | example/practice/assessment | availability存在时是 | 只读用途状态，不供题 |
| `cursor` | string | 否；首次省略 | 不透明续页游标，绑定筛选、身份及读取范围 |
| `limit` | int | 否；沿总册分页配置 | 正整数，不超过部署已接收上限 |

响应：200，直接返回下列对象。

| 字段 | 类型 | 必填／缺省 | 含义与约束 |
| --- | --- | --- | --- |
| `items` | ObjectRow[] | 是 | object_id升序 |
| `next_cursor` | string或null | 是 | 目录变动后须重读 |
| `read_token` | string | 是 | 固定catalog_revision |

处理边界：只读；无数据不等于读取失败，不产生学习或评价事件。

管理员可列出知识成分、任务和方法。支持 `kinds=kc`、`kinds=task` 或 `kinds=solution`，无筛选时返回三类。续页绑定管理员、领域、名称、类型筛选和目录修订，变化后返回 409 `read_range_changed`。

错误：共同错误见[总册§2](../API_and_Message_Design.md#2-认证回执与错误)；read_range_changed；invalid_reference。

请求／查询参数（示意数据）：

```json
{
  "kinds": [
    "task"
  ],
  "name": "比例",
  "limit": 20
}
```

<a id="d04"></a>
## D04 领域对象详情

`GET /domains/{domain_id}/objects/{object_id}` → `domain.query_content`。权限：按内容用途授权；学生只能题面视图。处理规则：[Domain处理规则](../modules/Domain_Space_Design.md#61-domainquery_content)。

请求字段（路径字段不重复放入正文）：

| 字段 | 类型 | 必填／缺省 | 含义与约束 |
| --- | --- | --- | --- |
| `version` | Revision | 否；头版本 | 精确历史版本不自动升级 |
| `view` | statement/reference/full | 题目实例是 | 学生只允许statement；其他对象省略 |

响应：200，直接返回下列对象。

| 字段 | 类型 | 必填／缺省 | 含义与约束 |
| --- | --- | --- | --- |
| `object` | ObjectView | 是 | 历史身份已删除时也明确标记 |

处理边界：只读；无数据不等于读取失败，不产生学习或评价事件。

领域根详情要求两个路径 ID 均为同一领域。越界或指定版本不存在返回 404，`source_event_id` 指向详情所读的事实。D04 返回该版本的说明和覆盖范围，用于共用内容渲染。

知识成分、任务和方法要求对象属于路径中的领域。不传版本时只返回未移除的当前版本。传入精确版本可读取历史，`is_identity_deleted` 反映当前是否移除。任务和方法详情返回所读版本的缺项。

错误：共同错误见[总册§2](../API_and_Message_Design.md#2-认证回执与错误)；invalid_request（实例缺view）；forbidden（请求答案）。

请求／查询参数（示意数据）：

```json
{
  "version": 1,
  "view": "statement"
}
```

<a id="d05"></a>
## D05 任务依赖与历史方法查询

`GET /domains/{domain_id}/dependencies` → `domain.query_dependencies`。权限：管理员/有界内部取材。处理规则：[Domain处理规则](../modules/Domain_Space_Design.md#42-domainquery_dependencies)。

请求字段（路径字段不重复放入正文）：

| 字段 | 类型 | 必填／缺省 | 含义与约束 |
| --- | --- | --- | --- |
| `task_id` | ID | 是 | 本领域Task |
| `version` | Revision | 是 | 精确Task版本 |
| `solution_ids` | ID[] | 否；全部直接方法 | 只可选择Task引用的方法 |

响应：200，直接返回下列对象。

| 字段 | 类型 | 必填／缺省 | 含义与约束 |
| --- | --- | --- | --- |
| `task_ref` | ObjectRef(task) | 是 | 查询对象 |
| `method_refs` | ObjectRef(solution)[] | 是 | 只列原任务版本的历史直接方法，当前课程任务为空 |
| `kc_refs` | ObjectRef(kc)[] | 是 | 含知识任务直接引用的 KC，旧方法分支保留其知识来源 |
| `kc_sources` | {kc_id, uses[{method_ref,kc_ref}]}[] | 是 | 按 KC 身份汇总并保留来源方法和各自采用的 KC 版本 |
| `prerequisites` | 先导关系[] | 是 | 任务级前置版本，旧数据可带方法范围 |
| `gaps` | Issue[] | 是 | Task 固定版本的定义缺项 |
| `kc_test_paths` | KCPathView[] | 是 | 该 Task 精确版本和所选方法的已确认路径，含 KC、依据、原事件、确认人、时间及不足示例 |

处理边界：只读；无数据不等于读取失败，不产生学习或评价事件。

课程任务按 task_ref 查询先修关系。历史方法筛选仅用于原先有方法的版本，不展开成可执行子任务树。

错误：共同错误见[总册§2](../API_and_Message_Design.md#2-认证回执与错误)；invalid_reference。

请求／查询参数（示意数据）：

```json
{
  "task_id": "00000000-0000-4000-8000-000000000001",
  "version": 1
}
```

<a id="d06"></a>
## D06 待入库列表

`GET /domains/{domain_id}/intake-items` → `domain.query_content`。权限：管理员。处理规则：[Domain处理规则](../modules/Domain_Space_Design.md#61-domainquery_content)。

请求字段（路径字段不重复放入正文）：

| 字段 | 类型 | 必填／缺省 | 含义与约束 |
| --- | --- | --- | --- |
| `kind` | kc/task_instance/reference | 否 | 待办类别 |
| `source_ref` | Ref | 否 | 教材来源过滤 |
| `cursor` | string | 否；首次省略 | 不透明续页游标，绑定筛选、身份及读取范围 |
| `limit` | int | 否；沿总册分页配置 | 正整数，不超过部署已接收上限 |

响应：200，直接返回下列对象。

| 字段 | 类型 | 必填／缺省 | 含义与约束 |
| --- | --- | --- | --- |
| `items` | IntakeView[] | 是 | 仅pending，item_id升序 |
| `next_cursor` | string或null | 是 | 续页 |
| `read_token` | string | 是 | 目录读取基准 |

处理边界：只读；无数据不等于读取失败，不产生学习或评价事件。

错误：共同错误见[总册§2](../API_and_Message_Design.md#2-认证回执与错误)。

请求／查询参数（示意数据）：

```json
{
  "kind": "task_instance",
  "limit": 20
}
```

<a id="d07"></a>
## D07 待入库详情

`GET /domains/{domain_id}/intake-items/{item_id}` → `domain.query_content`。权限：管理员/已授权教材调用者。处理规则：[Domain处理规则](../modules/Domain_Space_Design.md#23-domainprocess_intake)。

除路径与共同认证头外，无业务请求字段。

响应：200，直接返回下列对象。

| 字段 | 类型 | 必填／缺省 | 含义与约束 |
| --- | --- | --- | --- |
| `item` | IntakeView | 是 | 含已处理结果，查询不重建待办 |

处理边界：只读；无数据不等于读取失败，不产生学习或评价事件。

错误：共同错误见[总册§2](../API_and_Message_Design.md#2-认证回执与错误)。

请求／查询参数（示意数据）：

```json
{}
```

<a id="d08"></a>
## D08 处理待入库项

`POST /domains/{domain_id}/intake-items/{item_id}/actions` → `domain.process_intake`。权限：管理员。处理规则：[Domain处理规则](../modules/Domain_Space_Design.md#23-domainprocess_intake)。 **[架构 4.5](../implementation/Prompt_Architecture_Implementation.md#phase45) 起仅供历史追溯。** 下述成功流程限历史合同。已受理请求按原收据核对，新请求返回 409 `retired_operation`，不启动作业。

请求字段（路径字段不重复放入正文）：

| 字段 | 类型 | 必填／缺省 | 含义与约束 |
| --- | --- | --- | --- |
| `request_id` | RequestId | 是 | 同一次操作重试沿用；不随重新连接改变 |
| `expected_revision` | Revision | 修改时是 | 要修改的资源修订；冲突后重读，不自动覆盖 |
| `action` | add_kc/associate_task/associate_solution/discard | 是 | 按下表只携该分支参数 |
| `definition` | KC载荷 | add_kc恰一 | 新建或复用知识 |
| `existing_kc_ref` | ObjectRef(kc) | add_kc恰一 | 新建或复用知识 |
| `task_ref` | ObjectRef(task) | associate_task是 | 题目归属Task |
| `existing_instance_ref` | ObjectRef(task_instance) | associate_task可选 | 明确复用同题，省略新建 |
| `solution_ref` | ObjectRef(solution) | associate_solution是 | 方法及已入库父题 |
| `task_instance_ref` | ObjectRef(task_instance) | associate_solution是 | 方法及已入库父题 |
| `expected_version` | Revision | associate_solution是 | 父题当前版本 |
| `classification_check_ref` | Ref | associate_task或associate_solution必填 | 已完成的归类产物，与本待办及所选版本一致 |
| `confirm_add_method` | boolean | 否；false | 需要给Task补方法时明确true |
| `expected_task_version` | Revision | confirm_add_method=true时是 | Task并发基准 |
| `confirm_discard_children` | boolean | 否；false | 放弃父题且尚有待办解法时必须true |

成功：200 `MutationReceipt`，其中`result`为下表；需要后台检查的分支另按说明返回202。

| 字段 | 类型 | 必填／缺省 | 含义与约束 |
| --- | --- | --- | --- |
| `item_ref` | Ref | 是 | 原待办 |
| `state` | added/associated/discarded | 是 | 实际结果 |
| `object_ref` | ObjectRef或null | 是 | 知识或题目；放弃为null |
| `reference_ref` | Ref或null | 是 | 追加题内解法时给出 |
| `check_refs` | Ref[] | 是 | 采用检查 |
| `affected_item_refs` | Ref[] | 是 | 实际影响项 |
| `group_pending_count` | int | 是 | 剩余待办数；非负 |

处理边界：教材入库先从同一交互提交[D11A](#d11a)，再将该检查结果提交D08。D08成功返回200。提取的定义若已由D02单独保存，后续关联失败不撤回定义。

错误：共同错误见[总册§2](../API_and_Message_Design.md#2-认证回执与错误)；classification_failed/classification_unresolved；missing_parent；parent_not_linked；confirmation_required；already_processed。

请求／查询参数（示意数据）：

```json
{
  "request_id": "associate-01",
  "expected_revision": 1,
  "action": "associate_task",
  "task_ref": {
    "kind": "task",
    "object_id": "00000000-0000-4000-8000-000000000001",
    "version": 1
  }
}
```

<a id="d09"></a>
## D09 保存题目实例

`POST /domains/{domain_id}/instances` → `domain.save_instance`。权限：管理员。处理规则：[Domain处理规则](../modules/Domain_Space_Design.md#51-domainsave_instance)。 **[架构 4.5](../implementation/Prompt_Architecture_Implementation.md#phase45) 起仅供历史追溯。** 下述成功流程限历史合同。已受理请求按原收据核对，新请求返回 409 `retired_operation`，不启动作业。

同路径GET列出现行题目。`GET /domains/{domain_id}/instances/{item_id}?version=n`回读精确版本；省略版本读取当前未移除实例。题面与题内参考由同一题目版本承载。

请求字段（路径字段不重复放入正文）：

| 字段 | 类型 | 必填／缺省 | 含义与约束 |
| --- | --- | --- | --- |
| `request_id` | RequestId | 是 | 同一次操作重试沿用；不随重新连接改变 |
| `action` | create/update/soft_delete | 是 | 只管理题目内容 |
| `instance` | TaskInstance载荷 | create/update是 | Domain§1.2；完整题面、Task与题内参考 |
| `object_ref` | ObjectRef(task_instance) | update/soft_delete是 | 基准题目 |
| `expected_version` | Revision | update/soft_delete是 | 当前版本 |
| `change_note` | string | 是 | 原因 |

成功：200 `MutationReceipt`，其中`result`为下表；需要后台检查的分支另按说明返回202。

| 字段 | 类型 | 必填／缺省 | 含义与约束 |
| --- | --- | --- | --- |
| `object_ref` | ObjectRef(task_instance) | 是 | 新版本 |
| `content_ref` | ContentRef | 是 | 固定内容 |
| `classification_check_refs` | Ref[] | 是 | 归类依据 |
| `gaps` | Issue[] | 是 | 用途就绪缺口 |

处理边界：新建/修改需语义检查时202，软删除普通200且不重新归类。未有检测参考可保存，但不冒充已可检测。

错误：共同错误见[总册§2](../API_and_Message_Design.md#2-认证回执与错误)；classification_failed/classification_unresolved；version_conflict。

请求／查询参数（示意数据）：

```json
{
  "request_id": "delete-instance-01",
  "action": "soft_delete",
  "object_ref": {
    "kind": "task_instance",
    "object_id": "00000000-0000-4000-8000-000000000003",
    "version": 1
  },
  "expected_version": 1,
  "change_note": "停止新用途选用"
}
```

<a id="d10"></a>
## D10 确认KC检验路径

`POST /domains/{domain_id}/kc-test-paths` → `domain.confirm_kc_path`。权限：管理员。处理规则：[Domain处理规则](../modules/Domain_Space_Design.md#43-kc直接检验路径的准备与确认)。

请求字段（路径字段不重复放入正文）：

| 字段 | 类型 | 必填／缺省 | 含义与约束 |
| --- | --- | --- | --- |
| `request_id` | RequestId | 是 | 同一次操作重试沿用；不随重新连接改变 |
| `kc_ref` | 对应ObjectRef | 全部是 | 三个精确版本 |
| `task_ref` | 对应ObjectRef | 全部是 | 三个精确版本 |
| `solution_ref` | ObjectRef(solution) | 全部是 | 三个精确版本 |
| `observable_behavior` | string | 是 | 能直接观察的理解/表现 |
| `insufficient_examples` | string[] | 是 | 仅引用而不能证明理解的反例 |
| `not_direct_reason` | string或null | 否 | 管理员明确记录依据不足时填写原因 |

成功：200 `MutationReceipt`，其中`result`为下表；需要后台检查的分支另按说明返回202。

| 字段 | 类型 | 必填／缺省 | 含义与约束 |
| --- | --- | --- | --- |
| `confirmation_ref` | Ref | 是 | 固定确认依据 |

处理边界：不产生个人Evidence或概率，也不改变章节采用。

错误：共同错误见[总册§2](../API_and_Message_Design.md#2-认证回执与错误)；invalid_reference；not_ready。

三者仍可采用且具有指定的版本关系，才进入就绪检查。缺少必要正文或管理员选择记录不足时，返回 409 `not_ready`，保存依据事实及未确认的原收据。非法引用返回 400，未产生确认。原请求用 R04 查询，`action=domain.confirm_kc_path`、`resource_kind=domain`、`resource_id` 为领域 ID。未确认收据返回 `receipt_state=rejected`、问题及依据引用。相同精确三元组重复确认返回首次的确认依据。

请求／查询参数（示意数据）：

```json
{
  "request_id": "kc-path-01",
  "kc_ref": {
    "kind": "kc",
    "object_id": "00000000-0000-4000-8000-000000000004",
    "version": 1
  },
  "task_ref": {
    "kind": "task",
    "object_id": "00000000-0000-4000-8000-000000000001",
    "version": 1
  },
  "solution_ref": {
    "kind": "solution",
    "object_id": "00000000-0000-4000-8000-000000000002",
    "version": 1
  },
  "observable_behavior": "解释每小时路程如何累加",
  "insufficient_examples": [
    "只背出公式"
  ]
}
```

<a id="d11"></a>
## D11 提取定义候选

`POST /domains/{domain_id}/definition-candidates` → `domain.extract_template`。权限：管理员。处理规则：[Domain处理规则](../modules/Domain_Space_Design.md#32-domainextract_template)。 **[架构 4.5](../implementation/Prompt_Architecture_Implementation.md#phase45) 起仅供历史追溯。** 下述成功流程限历史合同。已受理请求按原收据核对，新请求返回 409 `retired_operation`，不启动作业。

请求字段（路径字段不重复放入正文）：

| 字段 | 类型 | 必填／缺省 | 含义与约束 |
| --- | --- | --- | --- |
| `request_id` | RequestId | 是 | 同一次操作重试沿用；不随重新连接改变 |
| `intake_item_ref` | Ref | 是 | 已采用题目或具体解法待办 |
| `template_kind` | task/solution | 是 | 沿既有技术标识 |
| `extraction_instruction` | string或null | 否；null | 本轮要求 |
| `prior_candidate_ref` | Ref | 否 | 继续核对时指定 |

受理：202 `AcceptedReceipt`；最终结果从原收据查询，`result`为下表。

| 字段 | 类型 | 必填／缺省 | 含义与约束 |
| --- | --- | --- | --- |
| `candidate_ref` | Ref，各一 | 是 | 程序保存的技术产物 |
| `check_ref` | Ref，各一 | 是 | 程序保存的技术产物 |
| `proposed_definition` | Task或Solution载荷 | 是 | Domain§1.2 |
| `issues` | Issue[] | 是 | 缺口与理由 |

处理边界：只提出候选；确认保存走D02，题目仍需D08关联。

错误：共同错误见[总册§2](../API_and_Message_Design.md#2-认证回执与错误)；source_unavailable；invalid_reference。

请求／查询参数（示意数据）：

```json
{
  "request_id": "extract-01",
  "intake_item_ref": {
    "owner": "domain",
    "type": "intake_item",
    "id": "00000000-0000-4000-8000-000000000001"
  },
  "template_kind": "task"
}
```

<a id="d11a"></a>
## D11A 检查实例归类

`POST /domains/{domain_id}/classification-checks` → `domain.classify_instance`。权限为管理员，返回202及`request_ref,operation_run_id`，按R04读取检查依据。 **[架构 4.5](../implementation/Prompt_Architecture_Implementation.md#phase45) 起仅供历史追溯。** 下述成功流程限历史合同。已受理请求按原收据核对，新请求返回 409 `retired_operation`，不启动作业。

待入库分支接收`request_id,intake_item_ref,task_ref`，题内参考另给`solution_ref`。管理员确认补方法时给`confirm_add_method=true`。直接维护分支接收`request_id,instance,object_ref?`，固定拟保存正文。程序提供材料与定义的编号表，允许结果matched、mismatch、unresolved。正式保存仍复核来源、版本和内容。

程序列出每项必查的 `candidate_key`。题内参考须分别返回父题对应的 `task` 和参考对应的 `solution`，每键恰好一项。单次检查内定义依据编号唯一，每项仅使用本项的定义依据及本次材料。存在相反证据时标为 `mismatch`，证据不足时标为 `unresolved`。结论与依据须一致，只有所需项均为 `matched` 才能用于正式入库。

<a id="d12"></a>
## D12 读取产物

`GET /domains/{domain_id}/artifacts/{artifact_id}` → `domain.query_content`。权限：按来源授权的管理员或内部调用。处理规则：[Domain处理规则](../modules/Domain_Space_Design.md#66-http请求响应与分页)。

除路径与共同认证头外，无业务请求字段。

响应：200，直接返回下列对象。

| 字段 | 类型 | 必填／缺省 | 含义与约束 |
| --- | --- | --- | --- |
| `artifact` | ArtifactView | 是 | 固定产物；无秘密 |

处理边界：只读；无数据不等于读取失败，不产生学习或评价事件。

错误：共同错误见[总册§2](../API_and_Message_Design.md#2-认证回执与错误)。

请求／查询参数（示意数据）：

```json
{}
```

<a id="d13"></a>
## D13 Domain收据内部投影

本节不是HTTP接口。公共运行通过`domain.query_content`取得原请求的收据；浏览器只调用[公共收据R04](Runtime_Protocols.md#r04)。查找依据为原action、resource及request_id，加已验证的原请求人；所有者再次核对当前权限。业务处理规则见[模块合同](../modules/Domain_Space_Design.md#64-请求与待办状态)。

`domain.save_definition` 的领域、知识成分、任务及方法维护以原管理员账号作为 R04 查找范围。已提交返回 D02 原结果，即使随后已有新版本或对象已移除。缺项按收据所指的固定版本读取。当前会话仍须具备管理员权限。

所有者返回下列内部投影；底座按R04转换字段。无记录返回not_found，查询故障返回读取失败，不伪造空收据。

| 字段 | 类型 | 必填／缺省 | 含义与约束 |
| --- | --- | --- | --- |
| `request_ref` | ID | 是 | 收据身份 |
| `state` | accepted/committed/rejected/failed | 是 | Domain§6.4业务收据状态 |
| `result` | D02/D08/D09对应结果或null | 是 | 未成功为null |
| `error` | ErrorResponse.error或null | 是 | 真实失败原因 |
| `runtime_ref` | ID或null | 是 | 后台执行 |

## 内部查询与提交保护

| 端口 | 调用方 | 唯一合同位置 |
| --- | --- | --- |
| query_content / query_dependencies | Product、Interaction、Evaluation及授权管理查询 | [Domain§6.1](../modules/Domain_Space_Design.md#61-domainquery_content)、[§4.2](../modules/Domain_Space_Design.md#42-domainquery_dependencies) |
| guard_references | Product保存/应用、Evaluation定义保存 | [Domain§6.7](../modules/Domain_Space_Design.md#67-模块端口与消息交接) |
| read_intake_result | Product | [Domain§6.7](../modules/Domain_Space_Design.md#67-模块端口与消息交接) |

以上字段及来源锁规则见[Domain§6.7](../modules/Domain_Space_Design.md#67-模块端口与消息交接)。供题、归类和提取按原Operation合同执行；HTTP不能直接伪造供题完成事件。task_supply、intake_receipt结果载荷分别沿[§5.2](../modules/Domain_Space_Design.md#52-domainsupply_task)、[§2.2](../modules/Domain_Space_Design.md#22-domainreceive_intake)，正式事件保存完整正文及来源，NATS只传事件通知。

## 入库结果样例

D08需归类时先返回202；浏览器随后按[公共收据R04](Runtime_Protocols.md#r04)查询。以下为D13内部投影示例，R04将state映射为business_state并以completed表示已提交；result保持相同结构。后续编辑不改原收据：

```json
{
  "request_ref": "domain-request-01",
  "state": "committed",
  "result": {
    "item_ref": {
      "owner": "domain",
      "type": "intake_item",
      "id": "item-01"
    },
    "state": "associated",
    "object_ref": {
      "kind": "task_instance",
      "object_id": "instance-01",
      "version": 1
    },
    "reference_ref": null,
    "check_refs": [
      {
        "owner": "domain",
        "type": "classification",
        "id": "check-01"
      }
    ],
    "affected_item_refs": [],
    "group_pending_count": 1
  },
  "error": null,
  "runtime_ref": "execution-02"
}
```

ContentRef只允许所属view已授权的JSON Pointer；图文重排不升对象版本。客户端缓存身份须包含完整ObjectRef及view，不能混用题面与答案。未支持内容块明确显示缺口，不降为未经校验的HTML。

## 固定题面和收录

`NotebookBank` 在课程事务内提供 `protect_course`、`lock_presented` 和 `notebook_items`。先取课程写保护再锁空间。收录时核对实际出示版，再在同一事务中调用来源写入函数。仅来源实际新增且当前草稿仍是该题面时写锁定事件。重复、移出拦截和无效题版均不新增锁定。读取时按固定版批量返回公开卡和状态，保留停用历史。严格摘要用于个人归并，忽略选项顺序的摘要仅用于已见排除。

**上传入库。** [确认或归属审核通过](../implementation/Mistake_Notebook_Implementation.md#intake)后，`admit_upload` 接收 `CleanQuestion`，只含标题、公开整题卡和逐图说明。净图按公共题干、各小问的顺序归位。同课严格摘要命中后复查整题及配图，优先复用已核验版，其次锁定草稿。仅命中停用题返回 409 `item_retired`。无命中且个人来源写入成功时，同事务新建锁定题面的 `external` 草稿。管理命令直接新建外部题返回 422 `external_reserved`。

**指定原题重做。** 本人调用 `POST /api/m1/learning-spaces/{scope_id}/mistakes/entries/{entry_id}/prepare`，提交 `request_id` 和条目 `revision`，返回 `status`（`pending`、`ready`、`blocked`）及 `message`。同号轮询不重复求解。准备成功仅表示判据可用，不切换活动、出题或改变课程供选版。用于已见核对的 `bank_item` 引用路径 `/upload` 不能直接发题。

**指定练习。** [原题和同构请求](../implementation/Mistake_Notebook_Implementation.md#use)用 `TaskSupplyRequested.notebook` 固定本人条目、修订、题版和严格摘要。限 `practice` 整题一道，不带评价方面。出示前重新核对本人来源、课程、题版及停用状态。同构候选写入前在锁内复查，来源失效则不交付、不建题。

## 修订记录

| 版本 | 日期 | 修改 |
| :--- | :--- | :--- |
| v0.1 | 2026-11-15 | 补齐接口/消息字段、边界及样例；具体格式待审阅，未编码 |
| v0.2 | 2026-11-15 | 将模块收据改为内部投影，浏览器统一查询公共收据。见MVP决定登记§95。 |
| v0.3 | 2026-11-15 | 统一事件事实源、正文来源及查询投影，承接同事务写入与按需订阅；见MVP决定登记§96。本轮仅修改文档。 |
| v0.4 | 2026-11-22 | 登记 E02-01 的领域列表、首版保存、详情、权限和回执 |
| v0.5 | 2026-11-22 | 接入领域说明、覆盖范围及结构化正文的字段定位 |
| v0.6 | 2026-11-22 | 登记知识成分的保存、列表、精确版本和原请求收据 |
| v0.7 | 2026-11-22 | 登记任务草稿、条件校验、类型筛选和精确版本 |
| v0.8 | 2026-11-22 | 登记方法、关系定位、知识来源和分方法查询 |
| v0.9 | 2026-11-22 | 登记 D05 的确认视图及 D10 检查结果、收据与防重 |
| v0.10 | 2026-11-22 | 登记定义提取、实例归类与后续正式保存的接口 |
| v0.11 | 2026-11-23 | 明确题内参考归类分别核对父题和参考，补充结论及证据口径 |
| v0.12 | 2026-11-23 | 同步 Task 正文保存合同 |
| v0.13 | 2026-11-28 | 明确教材模型知识读取与独立维护边界 |
| v0.14 | 2026-12-03 | 课程题库合同 |
| v0.15 | 2026-12-11 | 记录课程题库的核验、待核验修订与运行时选题，标出旧配题命令的限制。 |
| v0.16 | 2026-12-20 | 同步 M1 目录调整后的文档引用。 |
| v0.17 | 2026-12-26 | 按整题题型和逐问作答项更新课程题库查询、核验与修订后的供选规则。 |
| v0.18 | 2026-12-27 | 同步阶段 1 的固定题面和收录。 |
| v0.19 | 2026-12-27 | 补充外部题入库、指定原题判据准备和同构供题的授权边界。 |
| v0.20 | 2027-01-01 | 说明自动题版的初读选区、复核变化与只供讲解的读写边界。 |
| v0.21 | 2027-01-01 | 旧资料入库处理、旧题目实例写入、定义候选提取和归类核对均已停用。课程题库手工录题、教材原题收录、领域模型提炼及旧记录查询仍可使用。 |
