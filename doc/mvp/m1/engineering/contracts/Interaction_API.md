# M1 Interaction API

> **版本**：v0.16<br>
> **状态**：已实施范围和进度见实施计划<br>
> **维护与评审**：Codex 编写及自检，用户审阅<br>
> **写作规范**：[系统设计规范](../../../../top/DeerMind_System_Design_Writing_Standard.md)<br>
> **更新日期**：2026-12-27<br>
> **修订说明**：同步错题定位与随堂练习。

学生推进交流的入口按空间串行。查询、教材浏览和呈现回执不占聊天入口；stop_reply是忙时唯一学生控制例外。所有入口共用[总册](../API_and_Message_Design.md)认证、回执和错误。运行配置、消息与活动的业务语义仍由Interaction维护。

来源通则：业务ID及查询响应维持现有形状，来源字段source_event_id:ID指向生成该对象的事实；正文片段返回EventPartRef。正文读取来自事件及固定附件，业务表只是投影。内部适配器负责本业务用途和范围，不从私有表提供独立原文；写请求仍走原业务入口，客户端不能指定事件内容或source_event_id。

## 共用视图与输入

| 类型 | 字段 | 约束 |
| --- | --- | --- |
| ActivityRef | {activity_id:ID,revision:Revision} | 运行修订；不替代配置版本 |
| ActivityView | activity_ref、type、name、started_at、parent_id:ID\|null、root_id:ID、node_id:ID、run_state、first_message_ref:ID、has_children:boolean | 类型与运行状态沿Interaction§2.5；树目录不返回私有规则/候选 |
| CurrentConversation | current_activity、path、active_input_id、allowed_actions、latest_message_seq、current_round | 检测轮包含轮次、当前用题、题单引用、状态和能否继续 |
| CurrentView | current:CurrentConversation、retryable_work:RetryableWork 或 null | 当前交流查询结果。可重试信息仅给仍有权限的原发起人 |
| MessageView | message_id、message_seq、role、parts、activity_ref、committed_at | parts 可为文字、活动提示、题卡或待确认题单。学生本人回看时按出示身份附上已提交答案 |
| StudentInput | text:string或null、attachment_refs:ID[]、explicit_refs:Ref[] | 当前提交文字，attachment_refs 留空。浏览位置不自动进入 explicit_refs |
| AnswerInput | `parts[]`、`confirmed_blanks`、`confirmed_digest` | 按本次出示的全部小问与作答项提交，见 [I05](#i05) |

Activity与Message的显示字段由所有者投影，不能让浏览器读数据库后自行拼装。教学意图由handle_input解释，前端不得声称“已独立完成”或“已关闭检测轮”。

<a id="i01"></a>
## I01 活动配置读取

`GET /interaction/activity-configs/{activity_type}` → `interaction.manage_activity_config`。权限：管理员；课程检查走内部端口。处理规则：[Interaction处理规则](../modules/Interaction_Space_Design.md#11-manage_activity_config维护活动配置)。

请求字段（路径字段不重复放入正文）：

| 字段 | 类型 | 必填／缺省 | 含义与约束 |
| --- | --- | --- | --- |
| `config_ref` | UUID | 否；当前包 | 传配置包 `config_ref.id` 指定历史包 |

响应：200，直接返回下列对象。

| 字段 | 类型 | 必填／缺省 | 含义与约束 |
| --- | --- | --- | --- |
| `config_ref` | Ref | 是 | 固定配置包 |
| `definition` | ResolvedActivityConfig及其定义 | 是 | Interaction§1.3完整结构 |
| `gaps` | Issue[] | 是 | 未完整项 |
| `usage_refs` | Ref[] | 是 | 当前引用位置 |

处理边界：只读；无数据不等于读取失败，不产生学习或评价事件。

错误：共同错误见[总册§2](../API_and_Message_Design.md#2-认证回执与错误)。

请求／查询参数（示意数据）：

```json
{}
```

<a id="i02"></a>
## I02 活动配置保存

`PUT /interaction/activity-configs/{activity_type}` → `interaction.manage_activity_config`。权限：管理员。处理规则：[Interaction处理规则](../modules/Interaction_Space_Design.md#11-manage_activity_config维护活动配置)。

请求字段（路径字段不重复放入正文）：

| 字段 | 类型 | 必填／缺省 | 含义与约束 |
| --- | --- | --- | --- |
| `request_id` | RequestId | 是 | 同一次操作重试沿用；不随重新连接改变 |
| `config_kind` | blueprint/rule/strategy/binding | 是 | 配置对象种类 |
| `config_ref` | Ref或null | 是 | 已有对象给引用；新规则/策略为null |
| `expected_revision` | Revision或null | 是 | 既有包给当前包修订；首次明确null |
| `definition` | 对应Interaction§1.3载荷 | 是 | 只保存此类对象，不接收运行状态 |

成功：200 `MutationReceipt`，其中`result`为下表；需要后台检查的分支另按说明返回202。

| 字段 | 类型 | 必填／缺省 | 含义与约束 |
| --- | --- | --- | --- |
| `config_ref` | Ref | 是 | 新解析包 |
| `definition_ref` | Ref | 是 | 保存的对象修订 |
| `affected_refs` | Ref[] | 是 | 受影响绑定 |
| `gaps` | Issue[] | 是 | 草稿不足 |

处理边界：活动类型协议值explanation/question_answer/detection/free_chat；运行中活动保留原包。开始/结束节点不可删除，节点不得弱化硬规则。
首次保存只接收蓝图，并共同保存空绑定和缺项。新蓝图移除节点时，同时追加去掉该节点绑定的新修订。

错误：共同错误见[总册§2](../API_and_Message_Design.md#2-认证回执与错误)；revision_conflict；invalid_reference；invalid_blueprint。

请求／查询参数（示意数据）：

```json
{
  "request_id": "config-01",
  "config_kind": "strategy",
  "config_ref": null,
  "expected_revision": 1,
  "definition": {
    "activity_type": "explanation",
    "name": "举例比较",
    "purpose": "对比两种数量关系",
    "applicability": "原量概念不清",
    "materials": [],
    "approach": "比较增加量与新量",
    "adaptation": "仍不清楚时换图示",
    "finish_conditions": "能解释区别",
    "enabled": true
  }
}
```

<a id="i03"></a>
## I03 学生自然输入

`POST /learning-spaces/{scope_id}/inputs` → `interaction.handle_input`。权限：空间所属学生且满足使用条件。处理规则：[Interaction处理规则](../modules/Interaction_Space_Design.md#33-handle_input处理一次学生交流)。

请求字段（路径字段不重复放入正文）：

| 字段 | 类型 | 必填／缺省 | 含义与约束 |
| --- | --- | --- | --- |
| `request_id` | RequestId | 是 | 同一次操作重试沿用；不随重新连接改变 |
| `input` | StudentInput | 是 | 原文与显式引用，不随浏览器当前章节限制 |

受理：202 返回 `request_ref`、`execution_ref` 和 `input_id`。重发使用同一请求编号。处理完成后从原收据查询，`result` 为下表。文字可带一条显式教材引用，由程序核对本次采用的章节或内容版本。当前聊天附件返回明确限制。

| 字段 | 类型 | 必填／缺省 | 含义与约束 |
| --- | --- | --- | --- |
| `input_id` | ID | 是 | 原输入 |
| `message_refs` | ID[] | 是 | 已正式提供的回应与提示 |
| `current` | CurrentConversation | 是 | 当前活动与进行中的检测轮 |
| `outcome` | completed/needs_input/blocked/failed/cancelled | 是 | 交流结果，不表示目标已达标 |

处理边界：保存输入和受理后才返回；回复检查保存后整条显示。聊天内要求检测继续同一后台工作，不再重复派发。

技术失败后先读 I07 的 retryable_work。action 可为 `interaction.handle_input`、`interaction.prepare_detection` 或 `interaction.submit_answer`。用返回的原 request_id 和 execution_ref 请求 `POST /learning-spaces/{scope_id}/input-retries`，202 返回 LearningInputAcceptance。空间已出现更新交流或采用依据改变时不可按旧位置续跑。已受理答案仍然有效，已完成步骤沿用，禁止把重试当成第二次作答。

错误：共同错误见[总册§2](../API_and_Message_Design.md#2-认证回执与错误)；interaction_busy不受理；identity_conflict。

请求／查询参数（示意数据）：

```json
{
  "request_id": "chat-01",
  "input": {
    "text": "为什么增加四分之一还要加回原量？",
    "attachment_refs": [],
    "explicit_refs": []
  }
}
```

<a id="i04"></a>
## I04 活动控制和停止

`POST /learning-spaces/{scope_id}/activity-actions` → `interaction.control_activity`。权限：本人；内部可复用处理函数。处理规则：[Interaction处理规则](../modules/Interaction_Space_Design.md#21-control_activity控制活动与检测开始)。

请求字段（路径字段不重复放入正文）：

| 字段 | 类型 | 必填／缺省 | 含义与约束 |
| --- | --- | --- | --- |
| `request_id` | RequestId | 是 | 同一次操作重试沿用；不随重新连接改变 |
| `action` | pause/resume/finish/start_detection/continue_detection/stop_reply | 是 | 交互支持按聊天意图管理活动。学生页面以题单确认、继续检测和停止回复为显式操作 |
| `activity_ref` | ActivityRef | 非stop_reply是 | 当前活动 |
| `expected_activity_revision` | Revision | 非stop_reply是 | 匹配活动修订 |
| `plan_ref` | PlanRef | start/continue_detection是 | 学生明确确认的精确题单 |
| `target_input_id` | ID | stop_reply是 | 正在处理的原输入；其余活动字段省略 |

成功返回 200 ActivityControlReceipt，含 request_ref 和下列 result 字段。

| 字段 | 类型 | 必填／缺省 | 含义与约束 |
| --- | --- | --- | --- |
| `current` | CurrentConversation | 是 | 保存后的运行位置 |
| `outcome` | changed/already_committed/stopped | 是 | 停止不能撤回已提供的内容 |
| `committed_refs` | Ref[] | 是 | 已发生事实引用 |

开测须确认题单。停止回复不撤销已保存的作答或评价。离开、暂停、恢复及返回父活动由当前会话决定并由服务端检查状态。

错误：共同错误见[总册§2](../API_and_Message_Design.md#2-认证回执与错误)；interaction_busy；revision_conflict；stale_plan；blocked。

聊天请求和 `POST /learning-spaces/{scope_id}/detection-plans` 均可准备题单。普通准备只传 request_id，复测按 [I08](#i08) 附上目标项与方面。202 和收据形状沿 I03。题单卡片提供 plan_ref、question_count 和 gaps。学生确认时提交 start_detection 及题单修订，下一题沿用同一题单修订。准备和开轮分开记录。

请求／查询参数（示意数据）：

```json
{
  "request_id": "start-01",
  "action": "start_detection",
  "activity_ref": {
    "activity_id": "00000000-0000-4000-8000-000000000001",
    "revision": 3
  },
  "expected_activity_revision": 3,
  "plan_ref": {
    "plan_id": "00000000-0000-4000-8000-000000000002",
    "revision": 1
  }
}
```

<a id="i05"></a>
## I05 提交作答

`POST /learning-spaces/{scope_id}/answers` → `interaction.submit_answer`。仅本人可交当前练习或检测题。检测沿用原页请求头 `X-Study-Page` 和当前轮引用。字段见 [AnswerCommand、AnswerInput 和 AnswerReceipt](../../../../../src/m1/server/src/deermind/spaces/interaction/public.py)，实际路由见[学生交互入口](../../../../../src/m1/server/src/deermind/entrypoints/api/conversation.py)。

| 字段 | 类型 | 必填／缺省 | 含义与约束 |
| --- | --- | --- | --- |
| `request_id` | RequestId | 是 | 同一次操作重试沿用；不随重新连接改变 |
| `submission_id` | ID | 是 | 客户端稳定作答身份，重试不变 |
| `task_use_ref` | Ref | 是 | 实际题目使用，不是仅题目模板 |
| `activity_ref` | ActivityRef | 是 | 本活动 |
| `round_ref` | Ref或null | 是 | 正式轮必填；练习明确null，空字符串非法；保存为SQL NULL |
| `expected_round_revision` | Revision 或 null | 正式轮是 | 与当前 `round_ref.revision` 一致，练习省略或填 null |
| `expected_path_revision` | 非负整数 | 是 | 取当前会话的 `latest_message_seq` |
| `answer` | AnswerInput | 是 | 完整提交以下原答字段，不接受判题结果或掌握度 |

**作答位置和取值**

`answer.parts[]` 按出示顺序覆盖全部 1–100 问。每问以 `unit_key` 对应题卡的 `questions[].key`，`responses[]` 按原顺序交齐各项 `{key,value}`。留空也保留位置。不得按题型猜测某个作答项的类型，按[作答项配置](Domain_API.md#整题与作答项)编码。

| 作答项 | `value` 非空时的类型 |
| --- | --- |
| `single`、`multiple` | 本项的一个选项键，或多个选项键组成的不重复数组 |
| `boolean`、`blank` | 分别为布尔值、字符串。`false` 和 `"0"` 有效 |
| `free` | 1–64 个内容块。文字和公式用 `{type: text 或 formula, value}`，笔迹用 `{type: ink, picture_index, strokes}`。画图问的底图按本问图片下标定位，无底图时取 0。笔画内的点为两个 0–999 的整数 |

**照片、漏答与容量**

1. 在本空间 `POST /learning-spaces/{scope_id}/answer-images` 登记 `request_id`、`task_use_ref`、`unit_key`、`media_type`、`byte_count`、`sha256`，检测带 `round_ref`。向返回的 `/{image_id}` 子路径 PUT 原始 JPEG 或 PNG，单图最多 32 MiB。GET 同一路径取图片，加 `?view=status` 查状态。只提交本人在本次出示下已 `ready` 的照片。
2. 每问 `image_ids` 默认 `[]`，同问不得重复，跨问可复用，整题最多六张不同照片。`image_targets` 默认 `{}`，按图片 ID 指定本问非空、不重复的作答项键数组。未指定范围的图片覆盖本问全部项。照片覆盖仅代表已交材料。
3. 空白文字、空数组归一为 `null`。无值且未被照片覆盖的项按问、项原顺序列入 `confirmed_blanks`，每项为 `{unit_key,response_key}`。整题无作答不可提交。无漏答时传 `[]` 和 `confirmed_digest=null`。
4. 有漏答须先确认。将 `task_use_ref`（省略值为 null 的引用字段）、补全默认字段的 `parts`（保留 null）和 `confirmed_blanks` 组成一个对象。按[规范 JSON](../../../../../src/m1/server/src/deermind/abstractions/encoding.py)对键排序、保留数组顺序，以 UTF-8 紧凑编码计算 SHA-256，小写十六进制写入 `confirmed_digest`。改答或变更照片范围后重新确认。
5. 填空、文字、公式与笔迹坐标合计最多 4,096 字符。坐标写作 `x,y`，点间用空格，笔画间用分号。含默认字段和摘要的整个 `answer` 最多 24,000 字节。

成功返回 200 AnswerReceipt，以下字段位于回执顶层。

| 字段 | 类型 | 必填／缺省 | 含义与约束 |
| --- | --- | --- | --- |
| `request_ref` | ID | 是 | 原请求回执身份 |
| `submission_ref` | Ref | 是 | 已保存答案 |
| `event_ref` | ID | 是 | AnswerSubmitted |
| `round_state` | closed或null | 否，默认 null | 检测关闭，练习无轮 |
| `result_keys` | Ref[] | 否，默认空数组 | 可查询的结果引用 |
| `feedback_runtime_ref` | ID 或 null | 键必返 | 合同允许空值。当前流程返回受理时的 `execution_ref`，不能据此判定反馈已完成 |

200 代表作答已受理。按 `submission_ref` 查已交事实。检测关轮后非末题等待学生点下一题，无需等待教师反馈或评价。响应未知先查原收据，反馈失败只恢复原反馈。迟到结果仅补原提交。评价按冻结的 Task、Claim、方面、原答及帮助记录另行取证。只反馈练习不更新掌握度。

轮次、路径、作答身份冲突分别返回 `409 round_closed`、`revision_conflict`、`identity_conflict`。同次用题另交返回 `409 already_submitted`。题卡核对发现项键或顺序不符、漏答未确认、确认摘要已变化等，返回 `422 invalid_answer`。响应未知先按原 `request_id` 查收据，未找到时保持请求号、提交号和载荷不变重试。

以下为检测提交示例。判断值 `false` 表示选择「错误」。

```json
{
  "request_id": "answer-01",
  "submission_id": "00000000-0000-4000-8000-000000000011",
  "task_use_ref": {
    "owner": "interaction",
    "type": "task_use",
    "id": "00000000-0000-4000-8000-000000000012"
  },
  "activity_ref": {
    "activity_id": "00000000-0000-4000-8000-000000000001",
    "revision": 4
  },
  "round_ref": {
    "owner": "interaction",
    "type": "round",
    "id": "00000000-0000-4000-8000-000000000013",
    "revision": 1
  },
  "expected_path_revision": 7,
  "expected_round_revision": 1,
  "answer": {
    "parts": [{"unit_key": "q1", "responses": [{"key": "r1", "value": false}], "image_ids": []}],
    "confirmed_blanks": [],
    "confirmed_digest": null
  }
}
```

<a id="i06"></a>
## I06 显示回执

`POST /learning-spaces/{scope_id}/presentations` → `interaction.record_presentation`。权限：本人已授权内容。处理规则：[Interaction处理规则](../modules/Interaction_Space_Design.md#34-record_presentation记录内容呈现)。

请求字段（路径字段不重复放入正文）：

| 字段 | 类型 | 必填／缺省 | 含义与约束 |
| --- | --- | --- | --- |
| `presentation_id` | ID | 是 | 稳定回执身份，不另造业务请求 |
| `surface` | chat/history/textbook | 是 | 显示位置 |
| `resource_ref` | Ref | 是 | 确切已提供内容 |
| `content_part_refs` | Ref[] | 是 | 实际报告片段 |
| `client_reported_at` | Timestamp或null | 否；null | 只作参考 |

成功：200，直接返回下表对象。

| 字段 | 类型 | 必填／缺省 | 含义与约束 |
| --- | --- | --- | --- |
| `presentation_ref` | Ref | 是 | 已保存回执 |
| `received_at` | Timestamp | 是 | 服务端收到时间 |

处理边界：200直接确认presentation_ref/received_at，按presentation_id去重；不占聊天入口、不更新概率、不决定是否正式提供教学。

E04 接入聊天和历史消息呈现，片段使用 `/parts/{index}` 指向已保存消息。教材阅读位置不作为教学机会或评价依据。

错误：共同错误见[总册§2](../API_and_Message_Design.md#2-认证回执与错误)；identity_conflict。

请求／查询参数（示意数据）：

```json
{
  "presentation_id": "00000000-0000-4000-8000-000000000022",
  "surface": "chat",
  "resource_ref": {
    "owner": "interaction",
    "type": "message",
    "id": "00000000-0000-4000-8000-000000000023"
  },
  "content_part_refs": [],
  "client_reported_at": null
}
```

<a id="i07"></a>
## I07 对话当前状态与历史

`GET /learning-spaces/{scope_id}/conversation` → `interaction.query_conversation`。权限：本人/获授权管理员；原文评价另用内部端口。处理规则：[Interaction处理规则](../modules/Interaction_Space_Design.md#22-query_conversation查询当前交流和历史)。

请求字段（路径字段不重复放入正文）：

| 字段 | 类型 | 必填／缺省 | 含义与约束 |
| --- | --- | --- | --- |
| `view` | current/activity_tree/activity_path/messages | 是 | 当前交流、子目录、祖先路径或消息 |
| `activity_ref` | UUID | activity_path 必填，树展开或消息筛选可选 | 同空间活动编号。树视图查询直接子项，消息视图查询本活动及全部后代 |
| `anchor_message_id` | ID | messages可选 | 定位历史锚点 |
| `after_seq` | int，各可选 | messages可选 | 首屏上界服务端确定 |
| `cursor` | string | 否；首次省略 | 不透明游标，绑定筛选、身份及读取范围。消息续页沿用首屏上界 |
| `limit` | int | 否；沿总册分页配置 | 正整数，不超过部署已接收上限 |

响应：200，直接返回下列对象。

| 字段 | 类型 | 必填／缺省 | 含义与约束 |
| --- | --- | --- | --- |
| `current` | CurrentConversation | current 是 | 活动路径和检测轮状态 |
| `retryable_work` | RetryableWork 或 null | current 可选 | 原发起人可恢复的工作，包含 action、request_id 和 execution_ref，见 [I03](#i03) |
| `items` | ActivityView[]或MessageView[] | 目录/路径/消息是 | 路径按根到所选活动排列 |
| `next_cursor` | string或null | 目录/路径/消息是 | 路径返回 null，其余按游标续页 |
| `last_seq` | int，各一 | 消息是 | 范围固定 |
| `upper_seq` | int，各一 | 消息是 | 范围固定 |

处理边界：回看不恢复活动；current分支不返回items，其他分支不返回current。树按开始时间及稳定ID排序。目录响应以has_children标识可展开节点，指定活动后读取直接子活动。消息视图省略活动编号时读取全空间，指定活动时只纳入本活动及全部后代。首屏默认从范围内最早的消息起，按 `message_seq` 升序排列。续页沿用该活动范围与首屏上界。目录展开状态不参与查询。

学生题卡 `card` 从本次出示快照读取，含 `question_type`、`stem`、`pictures`、`questions[]`。每问含 `key`、`prompt`、`draw`、`pictures` 和公开 `responses`。仅示例可带 `worked_solution`，练习与检测不下发答案键、解法或判据。

本人回看时按消息和 `task_use_ref` 补读 `submitted_answers[]`，每次含 `text`（显示摘要）、`parts`（保留逐项原值和照片范围）、`submitted_at`、`unit_results[]`。每个结果含 `unit_key`、`status`、`missing_keys`、`incorrect_keys`、`reason`。状态为 `correct`、`incorrect`、`unknown`、`unanswered`。漏答和错误分别记录，`correct` 且有漏答仅表示已答部分正确。

检测须等原场完成或中断，且当前不处于另一场检测，才能返回逐问结果。保密期间返回空数组。可见后先返回已判问，迟到的反馈补在原卡，不要求新增消息。若反馈执行失败，待判问显示 `unknown`，已交原答仍可回看。

错误：共同错误见[总册§2](../API_and_Message_Design.md#2-认证回执与错误)；invalid_cursor；forbidden。

请求／查询参数（示意数据）：

```json
{
  "view": "messages",
  "after_seq": 0,
  "limit": 20
}
```

**筛选活动历史**　`GET /learning-spaces/{scope_id}/activity-history` 沿用 I07 的空间读取授权。可组合 `activity_type`、`state`、`since`（带时区的开始时间下界），按命中活动从新到旧分页，`limit` 与游标规则同上。`active` 包含等待子活动的父项。响应 `match_ids` 仅列匹配项，`items` 包含它们与完整祖先，`next_cursor` 仅续读匹配项；同一祖先可跨页出现。目录和筛选条目可带 `topic`，取检测中第一道正式题的标题。

<a id="i08"></a>
## I08 到期复测

[空间目标 P25](Product_API.md#p25) 在存在到期方面时返回 retest。学生选择开始，调用 [I04](#i04) 的检测准备接口。准备成功后再次确认本次题单。暂缓时不产生作答或评价事件。早期设想的独立主动任务响应接口未出现在现行 OpenAPI 中。

```json
{
  "request_id": "00000000-0000-4000-8000-000000000021",
  "goal_item_id": "00000000-0000-4000-8000-000000000022",
  "aspect_code": "independent"
}
```

三项均取自同一条建议。goal_item_id 和 aspect_code 必须同时给出或同时省略。后者仅接受 independent、understanding、transfer。复测仍评价原方面。相同请求号用于重复打开、断线补读和重试。

## 内部接口

| 端口 | 调用方与完整合同 | 结果与限制 |
| --- | --- | --- |
| read_activity_contract(access_context,activity_type,config_ref?) | Product准备检查、Interaction运行；[§1.2](../modules/Interaction_Space_Design.md#12-课程检查与活动采用) | 固定蓝图、规则、推荐策略、生效引用及gaps；无写入 |
| read_evaluation_facts(access_context,scope_id,trigger_event_id,related_event_refs=[]) | Evaluation；[§2.3字段表](../modules/Interaction_Space_Design.md#23-评价原文的授权读取边界) | source、content_parts、provision_facts、help_basis、presentation_facts、completeness；不返回私有记忆/判题结论/草稿 |
| continue_after_result | 已登记Wait的接续；[§6.3—6.4](../modules/Interaction_Space_Design.md#63-保存等待与恢复动作) | 先验证结果及活动仍可接续，再只提交一次；浏览器不可调用 |

Evaluation读取原文必须沿已授权源事件；直接给任意message_id不构成取证权限。未确定的资料与读取故障分开，不能以complete空列表掩盖故障。

## 已提交不等于已评价

以下为 I05 已受理且已安排反馈执行的示例。评价消费原提交事件，接收时间与反馈时间分别记录。

```json
{
  "request_ref": "00000000-0000-4000-8000-000000000010",
  "submission_ref": {
    "owner": "interaction",
    "type": "submission",
    "id": "00000000-0000-4000-8000-000000000011"
  },
  "event_ref": "00000000-0000-4000-8000-000000000015",
  "round_state": "closed",
  "result_keys": [],
  "feedback_runtime_ref": "00000000-0000-4000-8000-000000000016"
}
```

实际字段以I05响应表为准；聊天收到changed后重新读取已保存消息，不把通知里的状态显示成“已掌握”。

## 错题本的学生查询和移出

当前学生由会话和空间授权。`GET /api/m1/learning-spaces/{scope_id}/mistakes` 按关键词、来源与整题题型筛选，`limit` 为 1–100，默认 20。`items` 返回条目入口、修订号、题面摘要、题型、来源和最近收录时间。`counts` 在关键词与题型筛选后按来源分别计数，`next_cursor` 为空表示末页。`GET .../entries/{entry_id}` 返回展示题版公开卡、停用状态及本人来源，检测记录用 `activity_id` 和 `message_id` 回看。

`POST .../entries/{entry_id}/remove` 携带 `request_id` 和 `revision`，只移出整题。复用同一请求只返回原回执。修订不符或检测独占返回 409，无访问权的条目不可见。检测准备及进行中禁止从其他窗口提前查看错题。

## 错题定位与随堂练习

错题列表的关键词覆盖标题、公共题干、小问和选项。选项命中不改变列表摘要。学生在详情操作时携带当前展示版的 `entry_id` 和 `revision`。上传识别、批次确认和归属进度见[错题本接口](../implementation/Mistake_Notebook_Implementation.md#clients)。

`POST .../entries/{entry_id}/prepare` 带 `request_id` 与 `revision`，返回 `status`、`message`。`pending` 可用同一请求查询，`blocked` 不发题，`ready` 才提交重做意图。准备本身不出示题目。

学习输入命令新增可选的 `mistake`，与 `input` 同级。首页入口一次指定一个条目，`action` 取 `explain`、`redo`、`practice`。只有讲解可带 `focus_unit_key`。整题重做与另练一题走普通 `answers`，不授予检测权限。

## 修订记录

| 版本 | 日期 | 修改 |
| :--- | :--- | :--- |
| v0.1 | 2026-11-15 | 补齐接口/消息字段、边界及样例；具体格式待审阅，未编码 |
| v0.2 | 2026-11-15 | 练习round_ref明确为null，空字符串拒绝。见MVP决定登记§95。 |
| v0.3 | 2026-11-15 | 统一事件事实源、正文来源及查询投影，承接同事务写入与按需订阅；见MVP决定登记§96。本轮仅修改文档。 |
| v0.4 | 2026-11-23 | 登记配置包读取与首存空绑定 |
| v0.5 | 2026-11-23 | 登记活动目录、历史锚点与暂停、恢复、结束的实现 |
| v0.6 | 2026-11-23 | 登记学生输入、停止、收据补读及历史分页边界 |
| v0.7 | 2026-11-23 | 登记题单准备、开轮、正式作答、呈现和教材引用 |
| v0.8 | 2026-11-29 | 补充同空间活动路径读取 |
| v0.9 | 2026-11-30 | 补充活动筛选范围、分页、匹配身份及祖先 |
| v0.10 | 2026-11-30 | 明确 I07 子树消息按空间序号升序读取，续页沿用固定上界 |
| v0.11 | 2026-12-11 | 补齐复测、重试与已提交答案回看，修订作答回执及题卡可见内容。 |
| v0.12 | 2026-12-20 | 同步 M1 目录调整后的文档引用。 |
| v0.13 | 2026-12-26 | 区分当前作答接口与题型目标合同，明确反馈执行引用、原答与回看。 |
| v0.14 | 2026-12-26 | 同步练习与正式检测的整题提交、漏答确认、照片范围、受理回执及逐问反馈。 |
| v0.15 | 2026-12-27 | 同步阶段 1 的错题本的学生查询和移出。 |
| v0.16 | 2026-12-27 | 同步错题定位与随堂练习。 |
