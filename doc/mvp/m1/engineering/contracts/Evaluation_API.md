# M1 Evaluation API

> **版本**：v0.11<br>
> **状态**：Claim 定义及评价追溯接口见 OpenAPI，验收进度见实施计划<br>
> **维护与评审**：Codex 编写及自检，用户审阅<br>
> **写作规范**：[系统设计规范](../../../../top/DeerMind_System_Design_Writing_Standard.md)<br>
> **更新日期**：2026-12-20<br>
> **修订说明**：同步 M1 目录调整后的文档引用。<br>

评估标准和 Claim 由管理员维护。个人 Evidence、Belief 和目标结果只由已登记的评价流程产生。读取[空间目标](Product_API.md#p25)时按查询时刻计算当前值，读取本身不写入观测。共同认证、回执和错误见[总册](../API_and_Message_Design.md)。

来源通则：业务ID及查询响应维持现有形状，来源字段source_event_id:ID指向生成该对象的事实；正文片段返回EventPartRef。正文读取来自事件及固定附件，业务表只是投影。内部适配器负责本业务用途和范围，不从私有表提供独立原文；写请求仍走原业务入口，客户端不能指定事件内容或source_event_id。

## 共用结果

| 类型 | 字段 | 内容定义 |
| --- | --- | --- |
| ClaimView | claim_ref、definition、gaps | 每个 Task 使用标准内的 Claim 修订。任务级 definition.methods 为空，判据引用在 aspect_rules 中解析 |
| GoalEvaluation | goal_evaluation_id、scope_id、trigger_event_id、input_ref、target_basis_ref、result、previous_current_ref、current_state_applied、created_at | P25 返回 current，result.items 为逐 Task 结果，各方面保存证据引用及实时时点计算值 |
| AspectDecision | aspect_code、readiness、attainment、p_obs、current_probability、last_observed_at、retest_due、reasons、evidence_refs | 观测、当前估计和到期状态分别展示。保持不单列概率 |
| EvidenceView | 正式EvidenceItem及授权来源，见[Evaluation§2.4](../modules/Evaluation_Space_Design.md#24-ai候选与程序接受) | qualification=eligible/ineligible/unknown；verdict=positive/negative/null，条件不足不是negative |

ClaimRow只含claim_ref:ClaimRef、task_ref:ObjectRef(task)、title:string、gaps:Issue[]，四项必填。Evidence 摘要见 E06 的响应表。原文沿授权引用读取。

<a id="e01"></a>
## E01 Claim列表

`GET /evaluation/claims` → `evaluation.query_basis/definitions`。权限：管理员。处理规则：[Evaluation处理规则](../modules/Evaluation_Space_Design.md#15-定义存储与http)。

请求字段（路径字段不重复放入正文）：

| 字段 | 类型 | 必填／缺省 | 含义与约束 |
| --- | --- | --- | --- |
| `domain_id` | ID | 是 | 领域 |
| `task_id` | ID | 否 | Task稳定身份筛选 |
| `name` | string | 否 | 名称子串 |
| `cursor` | string | 否；首次省略 | 不透明续页游标，绑定筛选、身份及读取范围 |
| `limit` | int | 否；沿总册分页配置 | 正整数，不超过部署已接收上限 |

响应：200，直接返回下列对象。

| 字段 | 类型 | 必填／缺省 | 含义与约束 |
| --- | --- | --- | --- |
| `items` | ClaimRow[] | 是 | 字段见下述类型，不返回个人状态 |
| `next_cursor` | string或null | 是 | 按claim_id升序当前头列表 |

处理边界：只读；无数据不等于读取失败，不产生学习或评价事件。

错误：共同错误见[总册§2](../API_and_Message_Design.md#2-认证回执与错误)。

请求／查询参数（示意数据）：

```json
{
  "domain_id": "00000000-0000-4000-8000-000000000001",
  "limit": 20
}
```

<a id="e02"></a>
## E02 Claim详情

`GET /evaluation/claims/{claim_id}` → `evaluation.query_basis/definitions`。权限：管理员；内部读定义走授权端口。处理规则：[Evaluation处理规则](../modules/Evaluation_Space_Design.md#15-定义存储与http)。

请求字段（路径字段不重复放入正文）：

| 字段 | 类型 | 必填／缺省 | 含义与约束 |
| --- | --- | --- | --- |
| `revision` | Revision | 否；头修订 | 指定历史不会升级 |

响应：200，直接返回下列对象。

| 字段 | 类型 | 必填／缺省 | 含义与约束 |
| --- | --- | --- | --- |
| `claim` | ClaimView | 是 | 精确定义及缺口 |

处理边界：只读；无数据不等于读取失败，不产生学习或评价事件。

错误：共同错误见[总册§2](../API_and_Message_Design.md#2-认证回执与错误)。

请求／查询参数（示意数据）：

```json
{
  "revision": 1
}
```

<a id="e03"></a>
## E03 修改 Claim 及判据（独立定义兼容入口）

新课程使用[整套标准命令](#assessment-models)编辑和发布。E03 的方法维护动作限于早期定义，公共 DTO 的枚举不能用于给新学习目标加选方法。

`POST /evaluation/claim-commands` → `evaluation.manage_claim`。权限：管理员。处理规则：[Evaluation处理规则](../modules/Evaluation_Space_Design.md#14-保存与删除判据)。

请求字段（路径字段不重复放入正文）：

| 字段 | 类型 | 必填／缺省 | 含义与约束 |
| --- | --- | --- | --- |
| `request_id` | RequestId | 是 | 同一次操作重试沿用；不随重新连接改变 |
| `action` | create_claim/save_claim/save_criterion/set_method_criteria/save_aspect_rule/remove_criterion | 是 | 只带对应分支字段 |
| `domain_id` | ID | 是 | 所属域 |
| `task_ref` | ObjectRef(task) | 是 | 固定Task版本 |
| `claim_id` | ID | 非create是 | 原Claim |
| `expected_revision` | Revision | 修改时是 | 要修改的资源修订；冲突后重读，不自动覆盖 |
| `title` | string，各一 | create/save_claim是 | 基本信息 |
| `description` | string，各一 | create/save_claim是 | 基本信息 |
| `aspects` | AspectDefinition[] | create/save_claim是 | Evaluation§1.3；至少一项 |
| `criterion` | ExecutionCriterion | save_criterion是 | 新建省略criterion_id，其他字段完整 |
| `method_ref` | ObjectRef(solution) | 方法关联/方面规则时是 | Task直接方法 |
| `criterion_ids` | ID[] | set_method_criteria是 | 可以[]作为草稿缺口 |
| `rule` | AspectRule | save_aspect_rule是 | 该方法本方面规则 |
| `criterion_id` | ID | remove_criterion是 | 被引用时不能删除 |

成功：200 `MutationReceipt`，其中`result`为下表；需要后台检查的分支另按说明返回202。

| 字段 | 类型 | 必填／缺省 | 含义与约束 |
| --- | --- | --- | --- |
| `claim_ref` | ClaimRef | 是 | 新或未变化的修订 |
| `changed` | boolean | 是 | 无变化不制造版本 |
| `gaps` | Issue[] | 是 | 定义缺口 |
| `affected_method_refs` | ObjectRef(solution)[] | 是 | 本次影响方法 |

处理边界：只追加定义快照，不启动个人评价、应用目标或复制旧Belief。

公共收据使用动作 `evaluation.manage_claim`、资源类型 `domain` 及 `domain_id`。成功后按原 `request_id` 读取，返回原修订、变更标记、定义缺口及受影响方法。创建判据时由服务端分配 `criterion_id`。

错误：共同错误见[总册§2](../API_and_Message_Design.md#2-认证回执与错误)；claim_exists；revision_conflict；invalid_reference；criterion_in_use。

请求／查询参数（示意数据）：

```json
{
  "request_id": "criteria-01",
  "action": "set_method_criteria",
  "domain_id": "00000000-0000-4000-8000-000000000001",
  "task_ref": {
    "kind": "task",
    "object_id": "00000000-0000-4000-8000-000000000001",
    "version": 1
  },
  "claim_id": "00000000-0000-4000-8000-000000000002",
  "expected_revision": 1,
  "method_ref": {
    "kind": "solution",
    "object_id": "00000000-0000-4000-8000-000000000003",
    "version": 1
  },
  "criterion_ids": []
}
```

学生和管理员均从 [P25](Product_API.md#p25) 读当前目标，使用 [E06](#e06) 按目标项、方面或事件查证据。原 E04、E05 独立 HTTP 草案未在当前 OpenAPI 登记，保留编号供追溯。

<a id="e04"></a>
## E04 目标结果查询

见 [P25](Product_API.md#p25)。读取结果有处理进度、最近判断及到期复测建议。Task 的 current_probability 是启用方面的同刻均值。已测方面用衰减值，未测方面按试点先验参与均值且保留未测标记。全部未测时判断为未知。整个目标按所选 Task 的状态汇总。

<a id="e05"></a>
## E05 固定目标历史

历史回看沿已取得的 goal_evaluation_id、item_id 和 Evidence 引用读取 [E06](#e06)。记录中的判断依据按当时版本解释。当前接口未提供任意历史目标结果的独立查询路径。
<a id="e06"></a>
## E06 评价依据与Evidence列表

`GET /evaluation/spaces/{scope_id}/basis` → `evaluation.query_basis`。权限：本人/管理员/本次教学授权；补齐既有query_basis查询投影。处理规则：[Evaluation处理规则](../modules/Evaluation_Space_Design.md#54-query_basis查询处理情况与判断依据)。

请求字段（路径字段不重复放入正文）：

| 字段 | 类型 | 必填／缺省 | 含义与约束 |
| --- | --- | --- | --- |
| `view` | processing/target/belief/evidence/event | 是 | 从空间事件反查时使用event，限管理员 |
| `result_id` | UUID | target列表是 | 固定目标结果 |
| `item_id` | ID | target列表是 | 该结果的目标项 |
| `snapshot_id` | UUID | belief是 | 固定发布快照 |
| `claim_id`、`claim_revision` | UUID、int | belief是 | 分项定义 |
| `method_id`、`method_version` | UUID、int | 仅历史方法分项 | 任务级同时省略。查历史方法时须同时提供两项和 aspect_code |
| `aspect_code` | string | belief 必填，target 可选 | 任务级使用 independent、understanding 或 transfer 中已启用的一项。历史分项可读 retention |
| `evidence_id` | UUID | evidence是 | 固定单条证据 |
| `event_id` | UUID | processing、event是；evidence可选 | 原触发、反查事件或该证据允许读取的一个来源 |
| `cursor` | string | 否；首次省略 | 不透明续页游标，绑定筛选、身份及读取范围 |
| `limit` | int | 否；沿总册分页配置 | 正整数，不超过部署已接收上限 |

响应：200，直接返回下列对象。

| 字段 | 类型 | 必填／缺省 | 含义与约束 |
| --- | --- | --- | --- |
| `view` | 请求枚举 | 是 | 与请求对应 |
| `basis_ref` | Ref | 有固定依据时 | 固定结果或快照。未处理时可省略 |
| `belief` | 分项掌握视图 | belief 是 | 依据快照、Claim 修订和方面选择，旧记录另带方法版本 |
| `evidence` | EvidenceView | evidence是 | 证据解释、源引用及本条导致的概率变化 |
| `source` | SourceExcerpt | evidence选择event_id时有 | 仅返回本证据已经关联的原文片段 |
| `items` | Evidence摘要[] | target/belief/event是 | evidence_ref、aspect_code、qualification、verdict、reason、source_event_refs，以及下述来源时间字段 |
| `next_cursor` | string | 有下一页时返回 | 绑定身份、范围及当前筛选 |
| `processing` | not_found/pending/completed/failed | processing是 | 查询源事件的评价处理状态，不启动工作 |

查询目标项时限定 result_id、item_id，可指定 aspect_code 缩小到某一方面。事件反查仅统计 source_event_refs 明确引用该事件的证据。摘要带任务、Claim 修订和方面。任务级方法字段为 null，响应排除空值时省略。摘要中的 `occurred_at` 取固定评价输入中的服务端作答受理时间或教学机会结束时间。`source_activity` 区分有检测轮的作答（detection）、其他作答（answer）和教学机会（teaching）。`timed_event_id` 只在触发事件已列入 source_event_refs 时返回。客户端按北京时间显示，只在打开这个事件的原文时沿用该时间。来源缺失时省略相应值。

处理边界：目标→Evidence列表→单Evidence→源事件；来源事件不直接替代目标依据列表。每个view只返回对应字段，其他分支字段省略。

错误：共同错误见[总册§2](../API_and_Message_Design.md#2-认证回执与错误)；引用与空间不符forbidden；未知分项not_found。

请求／查询参数（示意数据）：

```json
{
  "view": "target",
  "result_id": "00000000-0000-4000-8000-000000000001",
  "item_id": "00000000-0000-4000-8000-000000000009",
  "aspect_code": "independent",
  "limit": 20
}
```

## 内部发布与计算入口

| 入口 | 调用与字段合同 | 边界 |
| --- | --- | --- |
| read_claim_contract | Product及获授权取材 | [Evaluation§1.2](../modules/Evaluation_Space_Design.md#12-课程检查的定义读取)为唯一字段定义 |
| read_publication | Runtime委托Evaluation；scope_id、publication_type、publication_ref? → available/not_found及MasterySnapshot | 完整载荷沿[§5.1](../modules/Evaluation_Space_Design.md#51-学习者掌握状态的发布视图)；只读快照 |
| query_basis | Product/Interaction/管理员查询适配；E06参数及access_context | 不允许读取Evaluation私有表或修改Evidence |
| evaluate_submission / apply_learning_opportunity | 已登记原事件 → 固定输入、解释、数值处理、发布结果 | AI与程序分工沿[§2—3](../modules/Evaluation_Space_Design.md#2-原始事实到evidence)；不是HTTP重算入口 |

字段含义仍以Evaluation业务载荷为准，数据库分册只决定如何保存。跨Space有加工任务的触发统一走事件，以上只读或同库保护端口不绕过异步处理边界。

## 依据查询样例

E06 的 target 分支返回证据摘要。以下为序列化前的 BasisView 示例。点击一条摘要后，用 evidence_ref.id 作为 evidence_id 查询详情和来源。

```json
{
  "view": "target",
  "basis_ref": {
    "owner": "evaluation",
    "type": "goal_result",
    "id": "00000000-0000-4000-8000-000000000001"
  },
  "items": [
    {
      "task_title": "已知部分量和对应分率求整体量",
      "claim_id": "00000000-0000-4000-8000-000000000031",
      "claim_revision": 1,
      "method_id": null,
      "method_version": null,
      "evidence_ref": {
        "owner": "evaluation",
        "type": "evidence",
        "id": "00000000-0000-4000-8000-000000000043"
      },
      "qualification": "eligible",
      "aspect_code": "independent",
      "source_activity": "detection",
      "occurred_at": "2026-11-24T08:31:00Z",
      "timed_event_id": "00000000-0000-4000-8000-000000000042",
      "verdict": "positive",
      "reason": "本次无当题帮助，列式与结果符合要求。",
      "source_event_refs": [
        "00000000-0000-4000-8000-000000000042"
      ]
    }
  ],
  "next_cursor": null
}
```

**响应差异。** 当前 [E06 路由](../../../../../src/m1/server/src/deermind/entrypoints/api/evaluation.py)按 response_model_exclude_none 排除空值。该例在网络响应中省略 method_id、method_version 和 next_cursor。[EvidenceSummary](../../../../../src/m1/server/src/deermind/spaces/evaluation/public.py) 和 OpenAPI 把前两项声明为必需且可空，严格解码时存在差异。任务级证据没有方法身份。

processing=pending/failed时，已有合法结果可继续展示并注明处理情况；不得生成一条新的达标结论。

<a id="assessment-models"></a>
## 领域模型的评估标准

管理员选择本课程教材及已发布领域模型。令 `M=/api/m1/evaluation/textbooks/{book}/extractions/{extraction}/models`。同一领域模型可有多套独立标准。

| 操作 | 入口 | 结果 |
| :--- | :--- | :--- |
| 生成草稿 | 教材助手消息，edition_job.action=assess | 基于指定模型的完整任务定义和评估要求，生成整套草稿 |
| 列出标准 | GET M | 本提炼的草稿和发布版，按版本倒序 |
| 保存或发布 | POST M/{model} | 传 request_id、revision 和 action（save、publish），编辑时提交整套 claims。发布校验成员与方面，与任务级 Claim 一并提交 |
| 目标选用 | GET /api/m1/evaluation/models/{model}/claims | 已发布标准的成员。目标保存时再次核对标准归属和成员 |

**草稿与发布校验。** TaskStandard 以 task_id、title、description 标识任务，用 performance 给出整项通过、不通过和证据不足的判据。performance.aspects 逐项声明 aspect 和 evidence。独立适用全部任务。理解、迁移仅在任务明确要求时加入。新标准不含单独的保持判据。漏任务、重复任务、增删方面或附带方法判据均不能通过任务级检查。

以下示例中的任务只启用独立和理解。迁移未启用，学生的独立作答和理解专问分别形成观测。

```json
{
  "task_id": "00000000-0000-4000-8000-000000000032",
  "title": "已知部分量和对应分率求整体量",
  "description": "按正确的量率对应关系求出整体量。",
  "performance": {
    "pass_description": "选对对应分率，列式并正确求出整体量。",
    "fail_description": "对应分率、列式或最终结果有误。",
    "unknown_description": "提供的材料不足以判定本次表现。",
    "aspects": [
      {"aspect": "independent", "evidence": "独立完成，列式和结果均可核对。"},
      {"aspect": "understanding", "evidence": "解释为什么部分量除以它对应的分率能还原整体量。"}
    ]
  }
}
```

发布后一个任务在该标准内恰有一个 Claim。ClaimDefinition 的 criteria 通过 aspect_rules 中的 criterion_ids 引用，methods 为空数组。学习目标选中任务时一并固定全部启用方面。

证据详情的 `activity_ref`、`occurred_at` 来自同空间的评价输入，可用于回看来源活动。来源缺失时省略对应字段。

## 修订记录

| 版本 | 日期 | 修改 |
| :--- | :--- | :--- |
| v0.1 | 2026-11-15 | 补齐接口/消息字段、边界及样例；具体格式待审阅，未编码 |
| v0.2 | 2026-11-15 | 明确学生目标聚合、管理查询及Evidence／Belief读取入口。见MVP决定登记§95。 |
| v0.3 | 2026-11-15 | 统一事件事实源、正文来源及查询投影，承接同事务写入与按需订阅；见MVP决定登记§96。本轮仅修改文档。 |
| v0.4 | 2026-11-23 | 登记 Claim 定义写入、固定修订查询和公共收据 |
| v0.5 | 2026-11-23 | 登记目标、概率、Evidence 与来源事件的双向查询 |
| v0.6 | 2026-11-25 | 增加证据来源类别、发生时间与原文时间归属 |
| v0.7 | 2026-11-28 | 登记按教材提炼生成整套标准、手改、发布与目标选用。 |
| v0.8 | 2026-11-29 | 明确来源事件反查及目标分项的证据范围。 |
| v0.9 | 2026-11-29 | 证据详情携带评价输入固定的来源活动和发生时间 |
| v0.10 | 2026-12-11 | 明确评估标准、Task 级 Claim 及按方面取证，区分现行查询和历史接口草案。 |
| v0.11 | 2026-12-20 | 同步 M1 目录调整后的文档引用。 |
