# M1 学生交互实施设计 · 客户端 API 与消息变更

> **版本** v0.10<br>
> **状态** 客户端合同待联调。原页机制已在 Chrome 和模拟触控环境试验，真实平板和相机待验。[各阶段进度](../../Delivery_Plan.md#m1-roadmap)<br>
> **维护与评审** Codex 编写及自检，用户审阅<br>
> **写作规范** [系统设计文档规范 v1.0](../../../../../top/DeerMind_System_Design_Writing_Standard.md)<br>
> **更新日期** 2026-12-31<br>
> **修订说明**：对齐照片归属、空缺确认和判题终态。<br>
> **查阅路径**：[系统总册](../../System_Design.md) · [工程目录](../../README.md)。本册列出拟议的接口与消息变更。对照对应工程基线核实落地情况。 [学生交互实施](Student_Interaction_Implementation.md) · [接口总册](../../API_and_Message_Design.md) · [实施与验收](../../Delivery_Plan.md#m1-roadmap)。

本分册配合[统一实施设计](Student_Interaction_Implementation.md)评审。业务依据为[交互专项 v0.120 §8.11–8.16](../../../design/interaction/Interaction_Activities.md#811-原型通过后哪些设计还不能直接实施)、[学生体验 §9](../../../design/interaction/Interaction_Activities.md#9-学生端功能与交互原型评审通过)、[实施与验收 §10–11](../../../design/interaction/Interaction_Activities.md#10-从原型到正式系统的实施设计)及[检索专项 v0.44 §14](../../../design/Retrieval_Scenarios.md#141-哪些地方需要接入)。

## 1. 现有合同与变更范围

下表为 2026-12-15 工作区核对结果。第 2 节起为工程提案。未变字段沿用[交互接口 I03–I08](../../contracts/Interaction_API.md#i03)、[公共协议](../../API_and_Message_Design.md#2-认证回执与错误)和[现有 OpenAPI](../../../../../../src/m1/contracts/generated/http/openapi.json)。实施后以生成合同为准，本次从空库切换，无旧客户端兼容分支。

| 已核对入口 | 当前限制 | 本次调整 |
| --- | --- | --- |
| [会话和历史](../../../../../../src/m1/server/src/deermind/entrypoints/api/conversation.py#L46) | 回看按活动匹配，当前视图没有待续位置和原页核验 | §3 以根活动组织记录，区分原页与占用提示 |
| [输入和控制](../../../../../../src/m1/server/src/deermind/spaces/interaction/public.py#L263) | 输入只带请求号和内容，开测依赖活动引用 | §4–5 固定发言入口、来源活动、准备修订与确认对象 |
| [HTTP 和实时接入](../../../../../../src/m1/server/src/deermind/entrypoints/api/conversation.py#L172) | 两路进入同一受理服务。实时入口只注册 `learning.input` | §2 保留两路普通输入。需要原页凭据时仅用 HTTP |
| [回答与准备](../../../../../../src/m1/server/src/deermind/spaces/interaction/public.py#L327) | 当时答案只有文本，准备只区分未限定或目标项加方面 | 现行 `blocks` 已有问级原答，题型目标见 §7.2，按项保存原值及照片范围 |
| [收据读取](../../../../../../src/m1/server/src/deermind/spaces/interaction/turn_requests.py#L412) | 对话执行结束前可能只有受理状态 | §8 让已交原答和提交编号先于教师反馈可查 |

## 2. 身份、请求与实时通道

下文相对 `/api/m1/learning-spaces/{scope_id}`。Product 的 `space_id` 与 `scope_id` 是同一 UUID。浏览器使用当前登录会话、`X-Expected-Session` 和写请求的 `X-CSRF-Token`。私有响应均 `Cache-Control: no-store`。学习操作只允许通过使用检查的本人，服务端从空间取得采用版本、权限及目标。管理查询沿自身授权，不继承学生作答及照片权限。

| 名称 | 类型与必填性 | 含义及校验 |
| --- | --- | --- |
| `request_id` | 1–128 字符，命令必填 | 调用者为一次意图生成。跨通道重试不换号。呈现和图片字节写入分别用专用身份 |
| `expected_path_revision` | 非负整数，依赖当前位置的命令必填 | 对应 `current.path_revision`。尚未初始化为 0。路径、待回应或待答位置改变时递增，阅读、展示与后台评价更新不推进它 |
| `activity_ref` | [ActivityRef](../../../../../../src/m1/server/src/deermind/spaces/interaction/public.py#L101)，操作具体活动时必填 | 活动 UUID 和修订。既有控制命令的 `expected_activity_revision` 仍须与引用一致 |
| `plan_ref` | `{plan_id:UUID,revision:正整数}`，指向已准备版本时必填 | 统一题单卡片和开轮命令的引用格式。同一修订只开测一次 |
| `detection_id` 与 `expected_progress_revision` | UUID、正整数，推进、中断、答题、澄清及图片登记时必填 | 检测活动标识和读到的 `progress_revision`。不能用题单版本代替动态进度 |
| `round_ref` 与 `expected_round_revision` | [Ref](../../../../../../src/m1/server/src/deermind/abstractions/events.py#L28)、正整数，操作当前轮时必填 | 仅允许本次检测当前开放轮。练习答题时均为空 |

**写入。** 先验证身份、空间与操作归属，再查本人同动作、同空间、同请求号的收据。学生交互命令按账号、空间的顺序取得短事务互斥并复查同号请求，仅对新操作检查跨空间占用，依次核对采用版本、路径、对象修订、检测写入权和轮次。业务事实、状态、收据及后续工作同事务提交。提交成功才通知。模型推理和流式接收在锁外进行，返回时重新查验。

**防重。** 调整[受理内容摘要](../../../../../../src/m1/server/src/deermind/spaces/interaction/turn_requests.py#L188)，对校验后的业务请求去掉请求号按统一 JSON 计算摘要。包含入口、预期修订、操作、引用、范围、原文、作答顺序和留空确认。传输帧号、会话头、页面密钥与换代后的认证信息不计入。相同请求取原结果，仍按当前权限裁剪。同号换内容返回 `409 request_conflict`。

**实时输入。** 沿用[实时协议](../../../../../../src/m1/server/src/deermind/entrypoints/api/realtime_protocol.py#L10) `deermind.v1`。首帧 `hello` 核验会话和 CSRF。普通 `POST /inputs` 与 `learning.input` 使用同一命令、授权、请求键及 64 KiB 规范化业务信封上限。实时帧的 `resource` 固定为 `learning_space` 和空间 ID，`payload` 为 HTTP 正文去掉 `request_id`。拒绝在载荷中再次声明请求号，防止覆盖信封身份。

实时成功帧按[现有信封](../../../../../../src/m1/server/src/deermind/entrypoints/api/realtime_protocol.py#L75)回 `state=accepted`、`owner_receipt_ref` 和 `execution_ref`。HTTP 202 另有 `input_id`。两路凭原操作查询同一事实。不开放实时答题、控制、上传或携密钥的检测澄清。检测中实时发言被拒绝，不转为新交谈。

`changed` 只提示重读 `conversation`、`activity_tree` 或 `goal`。重连先核验身份和当前视图，再补消息及未决收据。通知重复、漏发或乱序都不得重放写命令。按账号、空间、请求发起次序丢弃过期回包，旧路径或旧代次的题面不得重新显示。

## 3. 页面读回与可见范围

[现有空间入口](../../../../../../src/m1/server/src/deermind/entrypoints/api/courses.py#L146)负责开通或定位空间。普通进入先核验检测占用，再按需调用 `enter_space`。GET 不创建活动、不恢复路径、不重新生成建议。缓存页面从后台返回也先核对当前状态。

| GET 入口 | 输入与关键返回 |
| --- | --- |
| `/conversation?view=current` | 未初始化返回空路径和修订 0。正常返回 `CurrentView`。检测中按 §6 分别返回受限的原页视图或占用视图 |
| `/workspace`、`/goal` | 沿用[空间与目标](../../../../../../src/m1/server/src/deermind/product/public/courses.py#L183)。在目标结果中提供去重后的已评价、已达标任务数及各项说明、结果时间、待处理和复测信息。无有效评价的目标项仍可点选 |
| `/book`、`/book/pages/{page_id}` | 按[已采用教材](../../../../../../src/m1/server/src/deermind/entrypoints/api/book_editions.py#L119)返回目录、页、节点定位和授权原图。只呈现简化目录，能力详情使用对应 Task、KC 与目标项。图片请求同样校验会话 |
| `/activity-history` | 新增 `tab` 枚举 `learning`（默认）、`free_chat`、`all`，可选 `keyword` 非空字符串。保留类型、状态、起始时间和游标。按根类型筛选、根标题和主题匹配。返回根摘要、可继续位置或只读标志 |
| `/conversation?view=messages` | 增加可选 `root_id:UUID`，与单活动筛选互斥。按根合并子活动消息，保留每条的 `activity_ref`、原答、反馈及提交时点。既有 `activity_tree`、`activity_path` 仅在允许回看时可读 |

**当前位置。** 在[当前视图](../../../../../../src/m1/server/src/deermind/spaces/interaction/public.py#L218)的 `current` 增加必填 `path_revision`、下列可空字段。空值表示没有对应记录。`allowed_actions` 按允许发起的操作扩充，后端执行时再次验证。三种活动统一为 `teaching`、`free_chat`、`detection`。空交谈的 `first_message_ref` 可空，每条真实师生消息必须有活动归属。

| 字段 | 非空时包含的必要数据 |
| --- | --- |
| `resume_target` | `root_id:UUID`、待续叶 `activity_ref`、标题和可选消息锚点、题卡使用引用、小问键。首页与记录读同一断点，优先未结束的补讲 |
| `teaching` | 目的、可空的计划与当前步骤、待答 `task_use_ref` 或空、补讲提示及原教材位置。显示进度不改变教学 |
| `pending_response` | `ref:Ref`、问题文本、可选回应列表，每项有 `key`、`label`。学生回应后原引用失效 |
| `suggestion` | `ref:Ref`、标题、原因、允许入口。首页至多一条，刷新复用仍有效的建议 |
| `preparation`、`detection` | §5 的来源、准备进度和确认对象，或 §6 的检测状态。未开测没有检测写入权 |

**记录与分页。** 默认列教学、检测根。独立交谈有真实消息才进入交谈和全部页签。按根开始时间和根 ID 倒序分页，先去重再取数，页长沿用 1–100、默认 50。游标绑定账号、空间、筛选及首屏上界。消息按 `message_seq` 升序，沿用 `upper_seq` 和 `after_seq`。无 `next_cursor` 表示本次读完。回看不改变排序和当前活动，关闭的根或子活动均不可再写。

**评价与检索。** 首页、列表、记录和结果卡不展示概率。仅能力详情展示已评价方面的概率，综合值含估计时列出未测方面。保持展示复测情况。历史依据按[目标及评价记录](../../../../../../src/m1/server/src/deermind/entrypoints/api/evaluation.py#L119)读取。明确题卡、原答、帮助和引用按关系查全。自然语言检索只供[服务端取材](../../../design/Retrieval_Scenarios.md#142-一次检索传什么返回什么)，不向浏览器开放任意搜索或记忆读取。

## 4. 学生输入和活动控制

`POST /inputs` 保留 [StudentInput](../../../../../../src/m1/server/src/deermind/spaces/interaction/public.py#L292)。输入正文加下表字段。成功仍回 202 `LearningInputAcceptance`，原话及归属随受理保存。服务端按 `input_id` 回读消息及归属。教师静默时允许结果中无教师消息，待回应项或控制结果仍可查。

| 字段 | 类型与要求 | 使用约束 |
| --- | --- | --- |
| `entry` | 必填枚举 `home`、`reading`、`activity`、`detection_help` | 首页每次主动发送另建交谈。独立阅读首次发问同理。教学内翻书仍用 `activity`。末项只允许原页 HTTP 澄清 |
| `expected_path_revision`、`activity_ref` | 修订必填。后两类入口必填活动引用 | 首页不复用原交谈。当前活动输入只能写当前叶。检测另带 §2 的检测、进度和轮次 |
| `response_ref`、`option_key` | 可选 Ref 和字符串 | 快捷回应须同时给有效引用、选项和对应文案。自由文字可只带当前问题引用。按钮与文字仅形成一次回复 |
| `suggestion_ref`、`goal_item_id` | 可选 Ref、UUID | 明确采纳或从能力详情发起时按实际入口提供。跨空间、已失效或目标外的引用不执行 |
| `plan_ref` | 对题单作文字确认时必填 | 仅关联学生已看到的当前有效预览。无法确定所指时先澄清 |
| `book_location` | 可选对象，`reading` 必填 | `edition_id:UUID`、`revision:正整数`、`page_id:UUID` 必填。可再给 `node_id:UUID` 或 `region:[x,y,w,h]` 之一 |

坐标按原图左上角归一化到 0–1，宽高为正且不得越界。校验教材版、页及节点归属，框选由服务端裁取，直接提问只带当页。既有 `input.explicit_refs` 同样查授权，重复位置合并，矛盾引用拒绝。聊天 `attachment_refs` 保持空，照片只走 §7。选择、翻页和切换布局不发言。

`POST /activity-actions` 按 `action` 区分请求。除下表特例外均传请求号、预期路径修订和操作对象。200 沿用 `ActivityControlReceipt`，返回 `outcome`、已生效引用和经权限裁剪的当前位置。开测、换代或重放检测控制时只给 §8 的安全摘要，凭有效原页头另查当前视图。需要教师回应时回读已受理的工作，按钮不得再发一条相同文字。

| 动作 | 特定输入、状态核验和结果 |
| --- | --- |
| `enter_space` | 只需请求号和动作。首个成功事务建立默认空交谈。并发进入读取同一路径，已有检测只返回占用信息 |
| `resume`、`pause`、`finish` | 指定活动及修订。恢复核对待续叶，结束后只读。检测禁止这三种动作，页面回首页本身不结束教学 |
| `accept_suggestion` | 带 `suggestion_ref`。核对仍然有效的实际去向。选择检测只进入准备。需要记录学生原话的回应走 `/inputs` |
| `stop_reply` | 沿用 `target_input_id`，以原输入定位工作。已落地部分返回 `already_committed`，不撤销已交答案或改写消息 |
| `cancel_preparation`、`start_detection`、`continue_detection`、`skip_question`、`interrupt_detection`、`renew_detection_page` | 见 §5–6。后两项可仅凭明确检测对象和所需修订操作，无需获取当前题面 |

教师换活动时，学生原话留在原活动。新活动取得必要背景，教师答复归实际发出活动。子活动结束按约接回，保留原题和待回应。旧建议、旧选项或迟到生成须核对来源及修订，失效不再推进。根教学结束后无其他去向时转入空交谈，后续追问写入新交谈。

## 5. 准备、确认和检测进度

`POST /detection-plans` 传请求号、预期路径修订及来源 `activity_ref`，202 返回受理信息。普通准备可给 `chapter_ids:UUID[]`、`goal_item_ids:UUID[]`、`wording:string`。缺省按目标与学情准备。显式空数组或互相矛盾的选择不能回退到全目标。定向复测由已有复测入口传入 `goal_item_id` 和 `aspect_code` 组合，按有效复测安排校验。

1. 准备登记时分配 `preparation_id:UUID`，沿用[题单身份](Student_Interaction_Data.md#L166) `plan_id`。准备对象带 `revision:正整数` 和 `preparation_ref:UUID`，后者为本次有效输入的 `input_id`。登记后释放数据库锁，保留本次交互占用。`preparing` 仅可回读进度、重查原收据和操作本地界面，同一账号在其他窗口和其他学习空间也不能推进交互。冲突按现有 `interaction_busy` 提示，不返回其他空间的数据。准备结束才释放占用。预览后调整范围和 `cancel_preparation` 均传当前准备 ID、修订和输入引用。改范围保留 ID，换输入且修订加一。取消或改口使旧确认失效，迟到供题不能替换新选择。
2. 按章取全后代，与目标和学生明确限定求交。自然语言歧义先澄清。教师从已发布模型启用的方面中选择，按目标任务和方面去重，每对一题。独立用独立基准，迁移另按所选类型的基准核验。理解专问仅在启用时按理解目标及全部理解要求直接生成。保持复测沿用原方面。客户端不提供方面和迁移类型选择器。
3. `preparation` 返回上述身份、修订和输入引用，另含 `status`（`preparing`、`ready`、`unavailable`）、范围说明、实际 `question_count`、`gaps:string[]`、可空 `plan_ref` 和 `confirmation_ref`。仅有可用题时提供该修订的 `plan_ref`。缺口不计入题量。必要材料尚未就绪或暂时不可查时，按受影响范围在 `gaps` 说明。已有合格题返回 `ready` 供确认，零题返回 `unavailable`。两种终态均释放占用，学生可重试，后台恢复不自动开测。未确认前不出示题面。不返回答案、解法、内部基准、迁移类型或后续题。
4. 学生点「确认并开始」直接发 `start_detection`。按[文字确认规则](../../../design/interaction/Interaction_Activities.md#L696)，学生也可对当前题单明确回复。服务端核实原话后给出 `confirmation_ref:Ref`。仅原发言页面据此自动发一次带该引用的开测命令，无需学生再点。其他页面不因读取到确认记录而自动开测。
5. `start_detection` 用单独请求号，带来源活动、`preparation_ref`、确切 `plan_ref` 和 §6 的初始凭据。锁内复核确认依据、范围、首题的目标及基准版本、取证资格和实际出示条件，建立检测、写入凭据摘要、开首轮、记录出示。首题开轮失败整体回滚，保留来源及缺口。重复确认不得建立第二场。仅实际出示计入接触，迁移评价题实际出示后才推进轮换。

**已开测。** `current.detection` 给出 `detection_id`、`plan_ref`、`progress_revision`、`page_generation`、`question_count`、当前位置和 `phase`。`answering` 只给当前 `item_id:string`、轮次引用及修订、实际题卡和可用操作。`between` 给刚完成项回执或未测说明，不能继续写上一题。完成或中断后退出独占界面，结果归原记录。

| 操作 | 核验及行为 |
| --- | --- |
| `continue_detection` | 传检测活动、进度、确切题单。只在两题之间接受。按未处理题项顺序开下一轮，不预先登记以后题目的接触 |
| `skip_question` | 附当前轮及 `confirmed=true`。仅在确认后关闭本轮，取消保留草稿。跳过不提交、不评价、不能补答 |
| `interrupt_detection` | 必传检测 ID、预期进度和 `confirmed=true`，本人可从占用页确认。可选 `destination` 为 `home`、`book` 或 `teaching`，缺省回首页。占用页只允许首页。成功后先撤销写入权，再按意愿离开 |
| 请求帮助 | 原页可澄清本轮题意。索要提示时先说明中断后果，取消后保留原轮。确认中断并转教学后才可讲解 |
| 必要材料失败 | 客户端先重读同题。服务端核实失败并重试仍不可用才记系统未测。未开轮不记出示，已开轮保留已有出示。学生无法自行指定未测结果 |

结果消息 `type=detection_result` 附 `detection_id`、`plan_ref` 与有序 `items[]`。每项含 `item_id`、`outcome`、可空的原因说明、`submission_ref` 和评价结果引用。`outcome` 按[题项事实](Student_Interaction_Data.md#72-按题项核算)投影为 `submitted`、`skipped`、`system_unassessed`、`interrupted`，合计等于确认题量。跳过和未测不更新掌握度。

余项须点击继续，末项处理完立即结束。已交和等待评价可以并存。整次结果按原题单顺序读取，迟到评价只更新原卡。提交、跳过和中断并发时只接受首个有效操作。已交在先，过期中断须重新确认剩余范围。

## 6. 原页凭据和多窗口

本节落实[原页约束](../../../design/interaction/Interaction_Activities.md#104-同一场检测只能在原页作答)，只允许一个当前写入方。[批次 0 的浏览器试验](../../../validation/Batch_0_Technical_Validation.md#L100)曾复现交接副本接管和连续刷新失败。按下列步骤补查历史条目、恢复未决换代后，两个试验视口通过。目标设备的原生复制、崩溃恢复和离线行为待实测。

**请求头提案。** 仅在同源受保护连接发送 `X-Detection-Page`，值由十进制代次、点号和客户端随机生成的 32 字节凭据的无填充 base64url 编码组成。开测使用代次 1。换代请求额外提供 `X-Next-Detection-Page`，代次恰加一且秘密重新生成。禁止放入地址、消息、永久事件、错误、收据、埋点或日志。网关和客户端诊断同步脱敏。

发送开测命令前，本页保存初始凭据和原操作号，禁止先发请求再生成凭据。服务端只保存绑定账号、空间、本次检测和当前代次的摘要。除明确确认中断外，检测读题、提交、跳题、继续、澄清、题图和照片访问均核验有效凭据及相应对象。结束时撤销，重建投影不重建写入权。

| 情况 | 处理及允许返回 |
| --- | --- |
| 活动原文档重连 | 带有效头请求 `GET /conversation?view=current`。核对原检测、进度和未决回执，沿用当前代次。后台、断网、刷新前离开通知均不单独中断 |
| 普通进入或无凭据 | `current` 查询只回 `{occupied:true,detection_id,progress_revision,allowed_actions}`，操作限重新检查和确认中断。无题面、进度细节、旧对话或材料。首页没有续答入口 |
| 原页刷新 | 先按下述办法核实同页，再用 `renew_detection_page` 发送换代专用请求号、检测 ID、`expected_page_generation` 和两个头。核验本人后锁内检查原检测仍在及原代次有效，原子换代，返回新代次。重新读取后再显示题卡 |
| 两份换代或旧页写入 | 只有一次可将代次从 n 改为 n+1。另一份返回 `409 detection_page_conflict`。旧页清空题面进入占用提示，不能读取胜出方凭据 |
| 关闭后重进 | 不续答。已有可靠的关闭确认且无刷新接续在途才按中断回首页。普通关页、崩溃或设备离线无法判明时先提示重新检查或确认结束，不靠超时释放 |
| 原检测已结束 | 旧页不能以换代、历史、父教学恢复、旧链接或收据重开。清理该检测凭据及草稿，按本人权限查结果。若另一场已开始，仍受新检测隔离 |

**待在正式流程和目标设备复验的浏览器步骤。**

1. 原文档持有本次检测独占的同源页面锁，凭据优先在内存中持有。刷新交接暂存空间、检测、代次、Navigation API 当前历史条目 key、未决请求、草稿位置和一次性接续材料。普通打开、复制、后退或会话恢复不能直接从缓存恢复作答权。
2. 仅刷新路径尝试接续，校验一次性交接记录、当前历史条目与原 key 一致，再争取同一把锁。若原页仍应答、锁已被占用、无法判断入口或缺少必要浏览器能力，禁止接管。页面间消息不传凭据。仅 `sessionStorage`、导航类型、锁空闲或无应答都不足以证明同页。
3. 换代前暂存新旧凭据和换代请求号。收到成功结果后删旧凭据。换代未决又刷新或响应丢失时按 §8 核对原操作，再以新凭据核验当前视图。没有成功证据时仅在持有原交接材料且仍是有效原页时同号重试。不能靠重复请求重新设置摘要。
4. 新检测开始后，已打开的旧窗口收到变更即收起教材、历史、讲评和建议。回到前台先核验。离线已显示的信息无法远程回收，不能据此认定学生违规。

检测期间在服务端拦截学生对教材原页、章节、历史、评价依据、空间采用及工作区详情的读取，包括从已开通空间、旧收据和实时重读绕回。仅允许当前题的随题材料及本人本次所需操作。终端登录退出须先确认结束当前检测。任一支持设备出现复制页可接管或正常刷新不可继续，均须记录复现条件并重新评审。

## 7. 逐问作答、拍照与提交

沿用[题卡小问键](../../../../../../src/m1/server/src/deermind/spaces/domain/public.py#L910)和 `task_use_ref`。同一道题再次出示有不同使用引用。按原顺序将全部小问及各自的公开作答配置放在 `card.questions`，按整题保留 `question_type`。只交付学生可见的材料。示范和只反馈练习可无 Task，只有示范可随题出示解法。取证必须有目标内一个 Task 和一个已启用方面。选题和实际出示前均核对图像及作答渠道，纯文字渠道不出必须自行画图的题。检测中已开轮才发现必要图像不可用时按 §5 处理。 按[题型工程设计 §4](../Question_Types_Implementation.md)核对图内多空的编号或唯一顺序、结构与输入容量。对应不明或答卷放不下时整题不可供选。

### 7.1 图片入口

| 方法和路径 | 输入与成功结果 |
| --- | --- |
| `POST /answer-images` | 本人登记 `request_id`、`task_use_ref`、来源 `unit_key:string`、`media_type`、`byte_count:正整数`、`sha256:64 位小写十六进制`。200 返回 `image_id:UUID`、状态和到期时间。登记响应未知用同号同内容补取 |
| `PUT /answer-images/{image_id}` | 通过同一会话发送匹配的 Content-Type 和完整原始字节。授权、接收、校验成功后 200 返回同一图片状态。相同图片号同字节重复写只取原结果，冲突不得替换 |
| `GET /answer-images/{image_id}` | `view=status` 返回 `image_id`、`status` 与可空 `expires_at`。缺省 `view=content`，200 返回授权 JPEG 或 PNG，绝不返回存储地址。未完成时不读字节 |

登记与上传要求题卡仍可答。检测登记带 §2 的检测和轮次，服务器将其与题卡使用关联核对。后续字节写入和读取按登记反查原检测，无需重复传进度或轮次。检测期三类请求均附原页头。只允许同一使用内的其他实际小问引用。

待接收 `pending`，校验成功 `ready`，随提交绑定 `bound` 后不再到期。临时件过期 `expired` 后按原题重新登记。读取已绑定原图须另核对本人、提交归属、历史查阅资格及当前检测限制。

拟沿用[文件能力的 JPEG、PNG 限额](../../../../../../src/m1/server/src/deermind/foundation/system/files/uploads.py#L25)，每张最多 32 MiB。另提议每张解码不超过 2400 万像素、每题最多 6 张不同照片、未绑定暂存 24 小时。均为首轮工程参数，按电脑和平板实拍、上传耗时和存储量验证。前端选图前提示限制，不静默删图。

1. 仅对上表 PUT 精确路径调整[普通正文 2 MiB 限制](../../../../../../src/m1/server/src/deermind/entrypoints/api/body_limit.py#L9)。先验身份、登记和可写状态，再流式累计实际字节，两端不把图片嵌进 JSON。同步核对代理限额。
2. 验证声明与实际长度、摘要、格式、尺寸和解码。并发同号只准一个接收方。断流清理未完成对象，保留有效登记供重传。写回前重验题卡、检测代次及到期时间，未成功不得标记可用。
3. 清理仅处理过期且未绑定的临时件，与提交绑定互斥。解除某一问引用只改草稿。学生在当前电脑或平板主动拍照、检查、使用或重拍，退出立即关闭摄像头。拒绝授权可选本机图片。正式验收覆盖拍照失败和存储不足。

### 7.2 作答数据

`POST /answers` 沿用[AnswerCommand](../../../../../../src/m1/server/src/deermind/spaces/interaction/public.py#L525)的请求号、`submission_id:UUID`、使用引用、活动引用和轮次。增加预期路径修订，检测另传检测 ID、预期进度及原页头。本次题型增量见[题型工程设计 §4.2](../Question_Types_Implementation.md)。下表说明整题提交时如何引用每个位置。服务端与客户端按同一紧凑 UTF-8 JSON 样例校验整题 24,000 字节上限，结构计入字节，学生文字及笔迹另限 4096 字符。超限保留草稿，不删项。

| 字段 | 类型与要求 | 校验 |
| --- | --- | --- |
| `answer.parts` | 必填非空数组 | 与整题全部小问一一对应，顺序相同。不接受未出示、重复或缺失的问 |
| `parts[].unit_key` | 必填非空字符串 | 对应 `card.questions[].key`，单问亦有键。显示序号不能作身份 |
| `parts[].responses[]` | 必填有序数组 | 按该问作答项键给出 `key` 和 `value`。选项键、选项键数组、布尔、填空文本或自由作答块分别校验。未输入时值为 `null` |
| 自由作答内的 `text`、`formula` | 对应块必填 `value:string` | 保存原文或公式输入。纯空白不计作答，公式只按允许的数学表达渲染 |
| 自由作答内的 `ink` | 必填 `picture_index:非负整数` 和 `strokes` | 对应该问的画布图，从 0 开始。笔画为有序点列，每点为两个 0–999 整数。至少一笔有两个不同点 |
| `parts[].image_ids[]` | 已上传图片 UUID，缺省空 | 核对本人及本次用题。多问复用同一图片只存一份原图 |
| `parts[].image_targets` | 可选，图片 ID 到本问作答项键数组的映射，缺省空 | 图片须已列在本问 `image_ids` 中。数组非空、键唯一，不得跨问。某图未指定范围时覆盖本问。跨问引用分别校验 |
| `answer.confirmed_blanks` | 位置数组，缺省空 | 按出示顺序列出可确认的空缺，每项含 `unit_key` 和 `response_key`。整题为空一律拒绝 |
| `answer.confirmed_digest` | 有确认位置时必填，否则为 `null` | 仅取规范化的 `{task_use_ref,parts,confirmed_blanks}`，按[规范编码](../../../../../../src/m1/server/src/deermind/abstractions/encoding.py#L7)计算 UTF-8 字节的 SHA-256 小写十六进制。摘要不包含自身 |

**确认与冻结。** 两端校验类型后补齐未传的 `image_ids=[]`、`image_targets={}`、`confirmed_blanks=[]`，未输入的值用 `null`，保留 `false`、文本「0」与原数组顺序。计算摘要后以同一编码统计完整 `answer`（含摘要）的字节数。客户端先列出未答的小问或作答项，取消时定位首处空缺。按[新版作答规则](../Assessment_Quality_Implementation.md#grade)（待实施），照片范围只含本问语义项，未指定也不覆盖选择和判断。两端均按该范围计算空缺，非法目标返回 422。`false` 和文本「0」均算已答。照片范围属于 `parts`，关联变化也须重新确认。学生确认只针对所见整份快照，改动任意内容后清除确认。服务端重新计算空缺位置和确认摘要，确认缺失或不符返回 `422 blank_confirmation_required`。上传中、失败或无权读取均不得降为留空。若需移除，学生明确操作后重新检查再提交。

整题受理时绑定附件、冻结原答和截至当时的相关帮助，写提交、收据并关检测轮，推进原检测进度。每个使用最多一份原答。另一请求号抢交同一使用不得新增提交。200 返回 [AnswerReceipt](../../../../../../src/m1/server/src/deermind/spaces/interaction/public.py#L549)，`feedback_runtime_ref` 键必返，未安排时为 `null`。非末题收到受理回执即可等学生点下一题，反馈不占用下一轮。迟到结果按原提交回填。原答回显按 `submission_ref` 返回同一 `answer` 和 `submitted_at`，评价引用定位到小问、作答项及相关附件。

**本地草稿。** 按账号、空间、活动、使用、小问和作答项暂存各项输入。照片在所属小问下引用，保存明确的作答项范围。提交未知先冻结请求号、提交号和原快照，查明结果再清理。教学暂停、回首页和阅读换页尽量保留。检测跳过、中断和教学结束只清对应草稿，不影响父教学。账号切换立即隔离，换设备不承诺草稿同步。已交事实始终从服务端读取。

## 8. 原操作核验和失败恢复

沿用 [R04](../../contracts/Runtime_Protocols.md#r04) `GET /api/m1/requests/receipt`。必填 `resource_kind=learning_space`、`resource_id`、`request_id` 和所属动作 `action`。控制为 `interaction.control_activity`，发言为 `interaction.handle_input`，准备为 `interaction.prepare_detection`，答题为 `interaction.submit_answer`。实时动作名不作收据键。

**收据变化。** [现有路由](../../../../../../src/m1/server/src/deermind/entrypoints/api/receipts.py#L58)和[动作登记](../../../../../../src/m1/server/src/deermind/entrypoints/api/app.py#L236)保留统一入口。对已提交答案在同事务登记 `result_refs` 中的 `submission_ref`，反馈未完成也可查。检测控制保存成功动作、检测 ID、当次进度修订和代次。公开补读只给安全摘要，无题干、答案、页面凭据或历史 `current` 快照。即使该场已结束也能查到原操作结果，实际查看内容另走当前授权。 新版展示区分处理中、判题成功、系统终止和题目失效。原答保存成功不表示已经判题或评价。

| 受理未知的操作 | 如何判断和继续 |
| --- | --- |
| 开测首轮 | 查原控制收据。已成功则以原凭据读回同一场和首轮或最新状态。未查到且准备仍有效才同号重送。不能再次点击生成新场 |
| 页面换代 | 成功收据指向预期下一代，再用已暂存的新凭据读取。若新代已失效即停止。收据缺失且原代仍有效时，可原号、原两份凭据重送 |
| 提交 | `accepted` 或 `completed` 且有原提交引用即已交。若缺引用先核对使用记录，禁止新号再交。原题仍开放且 `not_found` 才同号重送冻结快照 |
| 原场已结束或换设备 | 原控制和提交仅核对是否成功。按权限查看已交记录，旧凭据不复活。末题已交应显示完成，不再处理中断 |
| 输入或反馈工作失败 | `POST /input-retries` 传新操作号与原 `execution_ref`，只在本人 `retryable_work` 仍有效时恢复原工作，202 返回原输入关联。未知先核对原业务收据与工作状态。绝不重交原答或重开轮次 |

[显示回执](../../../../../../src/m1/server/src/deermind/spaces/interaction/public.py#L429)沿用 `POST /presentations` 和 `presentation_id`。回执仅证明客户端报告了显示，不触发评价、创建活动或改变题项结果。检测中只允许回报本轮可见内容。

| HTTP 与错误码 | 页面行为 |
| --- | --- |
| 400 `invalid_request`、422 `empty_answer` 或 `blank_confirmation_required` | 展示可修正项。确认前保留草稿。整题空白可在检测中改选确认跳过 |
| 401 `unauthenticated`、403 `forbidden`、409 `session_changed` | 停止请求、清理可见私有内容并重核身份。不能用切换后的账号重放 |
| 404 `not_found` | 对象不存在或本人无权读取。不得提示其他学生、题卡或附件的信息 |
| 409 `revision_conflict`、`stale_plan`、`round_closed`、`detection_page_conflict` | 先核对收据和当前位置，重新展示可用操作。旧确认不能直接用于新进度 |
| 409 `request_conflict`、`identity_conflict`、`interaction_busy` | 同号异文或提交冲突时保留两次操作区别，核对原结果。普通生成忙时等待或停止 |
| 413 `payload_too_large`、415 `unsupported_media_type`、422 `image_unavailable` | 保留其他内容。更换文件、重新上传或明确移除。解码失败不进入评价 |
| 503 `temporarily_unavailable`、回执丢失或实时 `acceptance=unknown` | 不推断失败。按上表查证，已明确 `rejected` 则依原错误处理 |

## 9. 请求与回读示例

以下为第一单元的构造数据，展示拟议合同，未调用真实服务。一次从首页发送的 HTTP 正文如下，改用实时帧时将请求号放到信封。

```json
{
  "request_id": "home-01",
  "entry": "home",
  "expected_path_revision": 7,
  "input": {"text": "为什么分数除法可以转化成乘法？", "attachment_refs": [], "explicit_refs": []}
}
```

HTTP 202 回执示例。该请求响应丢失后，改用同号实时输入只能读到同一受理引用。若原消息已送达，旧路径变化不能使重试另开交谈。

```json
{
  "request_ref": "00000000-0000-4000-8000-000000000011",
  "execution_ref": "00000000-0000-4000-8000-000000000012",
  "input_id": "00000000-0000-4000-8000-000000000013"
}
```

第 8 页随堂题提交示例。两问共用已上传照片，第一问另有文字。检测题另加 §7.2 的检测字段和凭据。

```json
{
  "request_id": "height-01",
  "submission_id": "00000000-0000-4000-8000-000000000021",
  "task_use_ref": {"owner": "interaction", "type": "task_use", "id": "00000000-0000-4000-8000-000000000022"},
  "activity_ref": {"activity_id": "00000000-0000-4000-8000-000000000023", "revision": 3},
  "expected_path_revision": 10,
  "round_ref": null,
  "answer": {
    "parts": [
      {"unit_key": "mother", "responses": [{"key": "r1", "value": [{"type": "text", "value": "160厘米"}]}], "image_ids": ["00000000-0000-4000-8000-000000000024"]},
      {"unit_key": "father", "responses": [{"key": "r1", "value": null}], "image_ids": ["00000000-0000-4000-8000-000000000024"]}
    ]
  }
}
```

原页已换代，旧页尝试发起新的跳题操作。HTTP 409 不包含当前题目、有效密钥或下一个可用代次。

```json
{
  "error": {
    "code": "detection_page_conflict",
    "message": "当前页面不能继续这次检测，请回到原页面。",
    "issues": [],
    "retryable": false
  }
}
```

## 10. 管理端、生成合同与验收

按[四专项结项表](../../Delivery_Plan.md#m1-closeout)，阶段七交付管理端、电脑与平板的实际操作记录。至少能从一次页面操作关联到请求、回执、最终状态和故障后的回读。阶段八在整册数据下复验分页、跨章切换及断线重试，不把模拟触控记作平板实测。

**移除人工指引。** 同批移除 [GET、POST /api/m1/activity-guides](../../../../../../src/m1/server/src/deermind/entrypoints/api/book_editions.py#L44)、[GET、PUT /api/m1/interaction/activity-configs/{activity_type}](../../../../../../src/m1/server/src/deermind/entrypoints/api/activity_configs.py#L16) 及其收据注册、结果联合类型、管理菜单和路由。移除[目标读写](../../../../../../src/m1/server/src/deermind/product/public/learning_targets.py#L67)的 `activity_guides` 与[课程检查及快照](../../../../../../src/m1/server/src/deermind/product/public/courses.py#L33)的 `activity_guides`、`activity_config_refs`。同步修改[目标工作区](../../../../../../src/m1/clients/src/admin/features/learning/TargetWorkspace.vue#L341)和[课程发布](../../../../../../src/m1/clients/src/admin/features/learning/CourseApplication.vue#L163)，不再发送空列表代替删除。保留教材、领域版、目标和评价依据核验。管理员在教材内容与领域模型已发布版本旁查看索引进度。拟在现有详情读回中附带授权范围内的应建对象、当前已写对象、需编码片段、编码就绪片段和失败数，各自注明单位。统计不可用显示「进度暂不可查」，不影响发布结果。详见[检索底座 §4](../../foundations/Retrieval_Foundation_Design.md)。内置指引实际版本只记录在运行依据中。

**实施后的生成检查。** 按[导出流程](../../API_and_Message_Design.md#73-变更与兼容检查)同步服务端公开类型、路由响应联合、错误与二进制媒体类型。用 `src/m1/scripts/export-openapi.py` 导出，在 `src/m1/clients` 运行 `npm run generate:api`、`npm run check:api`。核对[共享 HTTP 包装](../../../../../../src/m1/clients/src/shared/api/http.ts#L19)对专用头、图片流和错误的支持。实时帧另验编解码与服务端接线。不得手改生成文件。

[题卡组件](../../../../../../src/m1/clients/src/shared/DeliveredQuestion.vue#L91)从批次 1b 起与管理员基准题预览共用小问键、公式、笔迹及空问校验。预览使用本地模拟照片，禁止调用学生上传或提交入口。学生设备凭据、照片和原答不得进入管理员预览。

| 对应[验收批次](../../../design/interaction/Interaction_Activities.md#111-按学生能完成的操作分批验收) | 必做验证与判定 |
| --- | --- |
| 0 设备样例 | 电脑、平板逐项记录刷新、复制、关页重进、崩溃恢复、断网开新窗和相机拒绝。核对是否误放行、误中断、是否多一次确认和草稿缺失 |
| 1c 首次进入 | 双窗口只建一个默认交谈。首页两次主动同文新开两次。同一请求跨 HTTP 与实时仅一条原话。使用 1b 已发布模型，无指引配置也能发布目标并开通 |
| 2 续学与教材 | 第 2 页点选和框选后翻页仍查到原图。第 5 页补讲返回原待办。根记录不重复，空交谈不显示，结束后无写入口 |
| 3 作答 | 第 8 页共图、全空、部分留空、改后再确认、迟到上传、跨题跨账号、上传断流与受理未知。原答与照片回看一致，照片明确只关联第一空时仍提示第二空。补测结构超限和跨场迟到反馈，按[题型工程验收](../Question_Types_Implementation.md#review-cases)记录。关键帮助后不计独立 |
| 4a 准备 | 限定范围、无交集、准备时并发拒绝、预览后放弃或改范围和首轮失败均不多出题，不提前暴露题目或推进迁移轮换 |
| 4b 检测 | 丢弃开测、换代、提交三类响应。并发换代、交答与中断只接受有效操作。核对四种结果、第二题未开轮即失败、原页及旧页隔离 |
| 5 联合验证 | 隔离演练通过后按[重建顺序](../../../design/interaction/Interaction_Activities.md#114-一次性重建与发布检查)在指定实例复验。对照浏览器可见内容、原业务收据和服务端事实。重启后查回原答及迟到评价。重复曝光、错误归属、越权读取或重复评价均拦截发布 |

## 错题本讲练入口

从[错题本](../Mistake_Notebook_Implementation.md#clients)新开讲解、重做或同构练习，通过首页输入命令的 `mistake` 指定当前入口和修订号。可指明讲解的小问，出题仍交付整题。学生只提交动作和自己的要求，题面、图片及题版由服务端授权读取。重做先准备判据，再提交原输入。等待期间不重复创建讲练，失败保留原题回看。

按实际供题用途展示随堂练习，不能依据模型建议直接附上解法。答后只显示本轮反馈，检测记录与原错题均保留。详细字段见[交互 API](../../contracts/Interaction_API.md)。

## 修订记录

| 版本 | 日期 | 变更 |
| --- | --- | --- |
| v0.1 | 2026-12-15 | 提出学生交互 API、实时输入、检测原页、图文作答、收据与管理端变更，列出设备待验证项。 |
| v0.2 | 2026-12-16 | 明确准备期串行与预览后放弃的边界。 |
| v0.3 | 2026-12-16 | 区分发布结果与索引进度，明确检索受阻后的题单反馈和重试入口。 |
| v0.4 | 2026-12-20 | 补齐题单和题卡的基准核验与出示条件，纳入原页试验反例，区分浏览器试验和目标设备验收。 |
| v0.5 | 2026-12-20 | 归入 engineering/implementation/student_interaction，补充职责与相关分册，更新引用。 |
| v0.6 | 2026-12-22 | 同步交互和检索依据，明确两端实机验收与交接范围。 |
| v0.7 | 2026-12-26 | 同步整题题卡与按项提交，修订共用照片示例及部分留空确认。 |
| v0.8 | 2026-12-26 | 补充照片关联范围、确认摘要、容量检查和检测提交回执。 |
| v0.9 | 2026-12-27 | 同步错题本讲练入口。 |
| v0.10 | 2026-12-31 | 对齐照片归属、空缺确认和判题终态。 |
