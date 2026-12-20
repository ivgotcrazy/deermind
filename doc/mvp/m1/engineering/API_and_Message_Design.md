# M1 API 与消息设计

> **版本**：v0.8<br>
> **状态**：设计合同；已实现范围和进度见实施计划<br>
> **维护与评审**：Codex 编写及自检，用户审阅<br>
> **写作规范**：[系统设计规范](../../../top/DeerMind_System_Design_Writing_Standard.md)<br>
> **更新日期**：2026-12-20<br>
> **修订说明**：更新分册导航和关联引用，区分当前设计与交付基线。<br>
> **查阅路径**：[系统总册](System_Design.md) · [工程目录](README.md)。本册及 contracts/ 维护已有接口和消息。学生端拟议变更另查实施分册。 [学生交互接口](implementation/student_interaction/Student_Interaction_Contracts.md) · [数据库总册](Database_Design.md)。

本册维护传输格式、入口目录和共同约束；分册逐项定义请求、响应与事件。模块文档维护业务处理、AI输入输出语义、提交和恢复规则；数据库分册维护物理字段。接口对象不直接等于数据库行。

[内容与模型业务规格](../design/Content_and_Model_Reference.md)定义 M1 的教学和评价语义。HTTP 已接线范围以[仓库 OpenAPI](../../../../src/m1/contracts/generated/http/openapi.json)和处理入口为准。分册中标明历史、兼容或设计中的路径不能用作新流程的调用依据。声明可选字段或枚举值也不代表业务允许该操作。

## 1. 分册与覆盖

| 分册 | 定义范围 |
| --- | --- |
| [Product API](contracts/Product_API.md) | 登录、教材原件与内容版本、领域模型提炼、学习目标发布、学习空间和学生目标视图 |
| [Domain API](contracts/Domain_API.md) | 课程题库、题目修订及核验、运行时供题边界、历史定义与实例 |
| [Interaction API](contracts/Interaction_API.md) | 活动配置、学生输入、准备检测、出题、提交、重试与到期复测 |
| [Evaluation API](contracts/Evaluation_API.md) | 评估标准、任务 Claim、分方面证据和评价依据。无直接改写掌握概率的入口 |
| [运行协议](contracts/Runtime_Protocols.md) | 文件上传、请求收据、空间事件查询、WebSocket及内部结果/等待端口 |
| [事件正文](contracts/Event_Facts.md) | 完整事实DTO、对象身份/来源引用、逐事件记录矩阵、用途授权及重建边界 |
| [事件消息](contracts/Event_Messages.md) | 正式事件信封、逐类型payload、生产/消费关系、NATS投递格式和版本处理 |

每份分册中的 P/D/I/E/R 编号只用于文档定位，不进入业务请求。

### 1.1 从课程配置到评价回看

1. 管理员在[教材与领域模型](contracts/Product_API.md#material-editions)核对来源与 Task 定义。在[课程题库](contracts/Domain_API.md#course-bank)管理题面、作答单元及可复用状态，不维护题目与 Task 的静态关系。
2. [评估标准](contracts/Evaluation_API.md#assessment-models)承接任务的评估要求。[P17](contracts/Product_API.md#p17) 按完整 Task 保存目标，[P19](contracts/Product_API.md#p19) 与 [P20](contracts/Product_API.md#p20) 检查并发布。题库库存不构成发布门槛。
3. [准备检测](contracts/Interaction_API.md#i04)或讲解中的练习触发[运行时供题](contracts/Event_Messages.md#tasksupplyrequested)。题面、选定单元、判据与实际出示事实分开授权。临时题本次可用，进入[课程题库核验流程](contracts/Event_Messages.md#course-bank-event)后仍需管理员通过才能再次选用。
4. [提交作答](contracts/Interaction_API.md#i05)后从[对话状态](contracts/Interaction_API.md#i07)查看进度，从[目标结果](contracts/Product_API.md#p25)及[评价依据](contracts/Evaluation_API.md#e06)回看。到期后按 [I08](contracts/Interaction_API.md#i08) 复测原方面，不新增保持概率。

所有HTTP路径相对`/api/m1`；WebSocket为同源`/ws`，协议名`deermind.v1`。内部端口是程序调用，不因列入分册自动成为HTTP接口。Temporal内部历史不是业务事实；AI实际请求和已知结果有专门留痕事件，不作为学生新表现。

## 2. 认证回执与错误

E01-11已接线使用确认的公共收据，按[运行协议R04](contracts/Runtime_Protocols.md#r04)补读。共同错误定义在`foundation/system/public/errors.py`，API适配统一处理校验、权限、冲突、404/405、存储故障及响应合同错误；不返回原始输入或异常文本。OpenAPI从FastAPI导出，TypeScript生成类型供`clients/src/shared/api/http.ts`使用；路径、正文和返回值从生成合同推导，不维护第二份业务类型。

浏览器身份来自`__Host-dm_session` Cookie。除登录、当前会话读取外，API携带`X-Expected-Session`；写请求另携`X-CSRF-Token`。两个头均由当前会话查询取得，不是可自行声明的权限。登录/退出例外见Product分册。所有私有响应`Cache-Control: no-store`；内部服务使用程序建立的access_context，不借学生Cookie调用。

| 结构 | 字段 | 规则 |
| --- | --- | --- |
| MutationReceipt | request_ref:ID、result:该入口结果 | 通用 200 回执。专用结构以分册为准，例如 [I05](contracts/Interaction_API.md#i05) 的 AnswerReceipt 在顶层返回提交及反馈执行引用，回执不表示评价已完成 |
| LearningInputAcceptance | request_ref:ID、execution_ref:ID、input_id:ID | 聊天、准备检测和恢复输入使用的 202 受理回执。其他异步命令使用各自的受理类型 |
| ErrorResponse | error:{code:string,message:string,issues:Issue[],retryable:boolean}、request_ref?:ID | 可追溯引用放在授权的Issue中；不返回堆栈、密钥或私有Prompt |
| Issue | code:string、path:string、message:string、related_ref?:Ref | path定位请求字段/内容块；related_ref只在当前调用者可读取时返回 |

查询成功返回分册指定对象，不再套一层含义不明的data。写请求的最终result类型沿该入口定义；后台技术状态与业务状态分别返回。首次回执丢失，用原request_id查询公共收据，不能要求客户端先知道丢失的request_ref。

HTTP错误响应与WebSocket error帧共用同一个error对象（code、message、issues、retryable）。WS另带传输关联与acceptance；HTTP保留状态码和可选request_ref。客户端统一读取error，受理是否明确则按各自传输字段判断。

浏览器统一通过[运行协议R04](contracts/Runtime_Protocols.md#r04)按原请求查询收据和结果。Domain、Product的收据结构是底座向所有者读取的内部投影，不另开放模块收据路由；底座不直接读各模块私表。

| HTTP | code与使用条件 | 行为 |
| --- | --- | --- |
| 400 | invalid_request | 类型、字段、枚举或组合非法；未受理 |
| 401 / 403 | unauthenticated / forbidden；session_changed用409 | 不泄露无权对象内容；身份切换后重新获取会话 |
| 404 | not_found | 在当前授权范围内不存在；越权不靠返回其他对象解释 |
| 409 | request_conflict或identity_conflict、revision_conflict、version_conflict；各入口busy及基准冲突 | 旧合同错误名保留；两种请求冲突均为同键异文，不自动重发新请求 |
| 413 | payload_too_large | 按已接收请求/文件/消息限额拒绝，不截断一个图表或内容块 |
| 422 | 各分册业务拒绝 | 说明条件或引用缺口，不能以技术重试强行通过 |
| 429 | too_many_attempts | 仅认证尝试限额；不改账号状态 |
| 503 | temporarily_unavailable、resource_unavailable | 故障/资源不足明确返回；受理未知时先查原收据 |

202之后的失败保存在原收据，不修改先前HTTP响应。retryable只表明同一请求是否可在条件允许时再尝试，不授权增加额度、切模型或重做已经提交的部分。停止、恢复等权限和幂等规则仍由所有者执行。

## 3. 共用类型与字段规则

| 类型 | JSON表达 | 校验 |
| --- | --- | --- |
| ID / RequestId | 非空string | 持久对象ID由所有者分配；客户端输入/作答/呈现的防重身份按各入口明确产生；RequestId由调用者稳定生成。只作身份，不从名称、时间推断权限 |
| Revision / Sequence | integer | 非负整数，初值随资源定义；对象版本及正式修订≥1，尚无内容的source/content/basis_revision可为0；不得混用版本与序号 |
| Timestamp | UTC ISO 8601 string，例如2026-11-15T02:00:00Z | 发生、记录和客户端时间分开；未知允许处用null，不能用当前时间补猜 |
| ObjectRef | {kind,object_id,version} | kind=domain/task/solution/kc/task_instance；精确版本；定义见Domain§1.1 |
| TargetRef | {target_id:ID,revision:Revision} | 精确学习目标定义；不可用名称匹配 |
| ClaimRef | {claim_id,revision} | Task精确版本对应的评价定义修订 |
| EventPartRef | {event_id,record_id:string或null,path:string} | 原文片段；path为JSON Pointer；引用不授权，见事件正文合同§2 |
| Ref | {owner,type,id,revision?或version?,path?} | 具体所有者若已有专用引用形状，沿专用形状；不可将任意JSON当引用；持有引用不等于授权 |
| CandidateRef | {candidate_id,candidate_revision,basis_revision} | 固定采用候选；版本不可省略 |
| PlanRef | {plan_id,revision} | 学生确认和继续均指明精确题单修订 |
| FileReceipt | {storage_ref:ID,media_type:string,byte_size:int,sha256:string} | 已完整保存；大小非负，sha256为64位小写十六进制；内部文件路径不外露 |
| RichContent | Domain§1.4的schema_version、role、blocks、data_tables、source_refs结构 | 公式、图表随内容所属用途；题面中不得夹参考答案 |
| ResultKey | {scope_id,trigger_event_id,producer,result_kind} | 四者完全匹配；不能只用correlation_id匹配结果 |
| GoalProcessing | available/pending/failed | Evaluation目标查询状态；已有结果时可同时存在后续pending，不与掌握结论合并 |
| Processing | {state:not_started/pending/completed/failed,execution_ref:ID或null,failure_ref:Ref或null} | 新查询视图的技术进度；不改模块原业务状态，GoalProcessing另用目标查询合同 |

学习空间范围内，路径中的id、scope_id和Product的space_id表示同一个值；其他schema沿用scope_id，不做身份转换。通用合同中resource.kind或scope.kind不是learning_space时，resource.id或scope_id表示该类资源身份，例如教材导入ID，不能当作学习空间ID。

同一字段组合的条件以分支说明为准；未使用分支的字段不得发送。

本稿中字段表的“是”表示不可省略；“可null”另写明。缺省仅适用于标明可省略的字段；所有数组区分[]与未知。请求未知字段拒绝；客户端不能传principal_id、role、权限、概率、达标结论或任意Operation名称。嵌套业务结构以分册直接链接的定义为准，不从数据库JSON列猜结构。

枚举和字段名称是待审的接口设计；不可据此更改现行产品行为。示例只演示格式，不是实际账号、事件或验收记录。

内部EventEnvelope/FactRecord与对外授权事件视图区分，见[运行协议R05—R06](contracts/Runtime_Protocols.md#r05)。OpenAPI只生成后者的公开响应；客户端类型不得把可裁剪视图当作完整内部事实。正文、记录矩阵与用途权限唯一见事件正文分册。

## 4. 重复请求与分页

写请求稳定身份由所有者的action、scope、request_id及已验证发起者组成；HTTP与WebSocket映射到同一owner/entry，不产生两套身份。登录不重放旧凭据，上传字节以upload_id校验，显示回执以presentation_id防重，其他例外分册逐项说明。

| 读取种类 | 顺序与游标 |
| --- | --- |
| Domain对象/待办 | object_id/item_id升序；catalog_revision变化返回read_range_changed |
| 教材、目标、空间列表 | 稳定ID升序，游标绑定调用者和筛选；这是当前视图，允许页间内容更新。新建较小ID需刷新才能看到，不承诺跨页数据库快照 |
| 聊天 | message_seq/seq升序；首屏固定upper_seq，续页同范围。锚点与活动筛选绑定游标 |
| 空间事件 | scope_event_seq升序，固定已提交上界；事件只追加，缺页以查询补齐 |
| Evidence/概率修订 | 先固定发布快照或目标结果，再分页其引用集合；不能翻页时切到最新结论 |

通用字段为cursor?:string、limit?:int；返回items及next_cursor:string|null。读取需保持同一依据时另返回read_token或upper_seq。无游标首次读取，游标携带已绑定筛选，调用者不得中途改筛选；修改后重新开始。每页条数、响应字节与超限行为引用[基础设施§4.5](architecture/Infrastructure_and_Deployment_Design.md#45-首轮入口与执行参数建议)，候选数值仍待审，不在本册批准新数值。

具有HTTP和WS两种承载的同一动作，使用相同业务输入限额；HTTP通用正文上限不扩大聊天容量。共同计量与拒绝规则见[运行协议](contracts/Runtime_Protocols.md#动作与授权视图)，数值仅引用基础设施H02／S03。

## 5. 三类消息的边界

HTTP承担查询与普通写入；已接线的 WebSocket command 映射同一业务入口，保留名见[动作表](contracts/Runtime_Protocols.md#动作与授权视图)，changed只通知补读；NATS只交接后端事件引用。浏览器不能直接发布AnswerSubmitted等正式事件，也不能从NATS消费原文。业务事件与聊天消息分别保存；通知、呈现回执、服务端正式提供内容是三种不同事实。

跨Space读取走有界授权端口；需要AI或加工的跨Space请求走事件。结果读取不启动生产任务，通知不代表结果可直接展示。消费方自行决定等待条件、期限和超时；本册不改变现有等待和恢复机制。

## 6. 审阅与接收

早期的合同拆分与审阅记录见 [DECISIONS §95](../../DECISIONS.md#95-api与数据库评审修订)。本轮按课程配置、实际出示、提交与评价回看核对合同。静态检查不证明部署、授权或异步流程已通过联调。

接收时既核对路径和字段，也核对可执行条件。例如题库管理命令保留历史枚举值，但新关联写入会被拒绝。目标整选、题目核验、证据归属等条件还须由业务代码和行为测试验证。

## 7. OpenAPI与可执行合同

HTTP 机器合同由 Pydantic 请求和响应 DTO 以及 FastAPI 路由导出。OpenAPI 用于评审、生成类型和检查兼容性，不再手写平行的 YAML。分册记录取值约束、授权、业务含义和与既有协议的边界。

### 7.1 定义与生成位置

| 内容 | 源位置（相对src/m1） | 产物或使用方 |
| --- | --- | --- |
| 业务请求、响应、分页与错误类型 | server/src/deermind下所属模块public | FastAPI路由、模块公开端口及校验 |
| HTTP 方法、路径、状态码、认证和参数绑定 | server/src/deermind/entrypoints/api | contracts/generated/http/openapi.json |
| 共用错误、通用引用和收据协议 | foundation/system/public；业务result仍由所有者定义 | 按需被各公开DTO引用 |
| HTTP 客户端类型 | 从 OpenAPI 生成 | contracts/generated/http/schema.d.ts，客户端包装层在 clients/src/shared/api |
| WS 与事件版本 | entrypoints/api/realtime_protocol.py 与业务事件注册、DTO | 对照运行协议和事件分册。当前生成目录未提供独立 WS 或事件 Schema |
| 统一内容结构 | 业务公开类型 | contracts/generated/content/rich-content.schema.json |

公开DTO只含接口允许字段，不直接序列化SQLAlchemy行，也不把数据库的所有表自动公开。公开Schema模块导入无I/O；导出工具使用应用工厂的合同模式，只装配路由和类型，不连接PG/NATS/Temporal、不执行迁移、不启动Worker。

### 7.2 HTTP合同最低要求

每条实际HTTP路由登记稳定且唯一的`operationId`、所属模块tag、请求参数位置、正文媒体类型、成功/失败响应及示例。这里的OpenAPI operation是HTTP术语，与 AI Operation 分别登记；不得借此增加AI能力。内部函数和消息处理器不生成HTTP路径。

认证声明采用现行Cookie会话；`X-Expected-Session`、`X-CSRF-Token`按各入口要求分别登记。二者不伪装成角色权限；OpenAPI展示不能代替服务端授权。200/202、统一ErrorResponse及框架校验错误都按本册§2登记；默认校验错误通过异常适配转换，不能出现未声明的另一种错误外壳。

必填、可省略、可null分别表达；请求未知字段拒绝。文件上传媒体类型、大小约束、下载响应头与字节返回按已有合同；禁止统一套JSON响应模型。多分支对象使用明确的区分字段；不以任意object掩盖已定义业务结构。OpenAPI规范版本随接收的FastAPI及生成器组合固定，不手工修改生成器输出的版本声明。

### 7.3 变更与兼容检查

1. 修改所属业务合同并确认行为；在同一变更中调整DTO、路由和对应测试。
2. 通过 `scripts/export-openapi.py` 导出 HTTP 和富文本合同。输出顺序稳定，不注入密钥或随生成变化的时间戳。消息变更另外核对事件注册和载荷。
3. 与上一接收基线比较。删除接口/字段、增加必填输入、收窄枚举、改变空值、认证或响应语义均需显式评审；新增响应枚举也检查客户端穷举分支。机器diff不能替代语义审阅。
4. 在 `clients` 执行 `npm run generate:api` 生成 TypeScript 类型，以 `npm run check:api` 核对，再执行类型检查与对应接口和组件测试。
5. CI重新生成并检查工作区差异；生成物陈旧、operationId重复、响应未声明或新增未经登记路由均阻止发布。

新增字段不要求一次全盘重写历史事件；事件/正文Schema版本仍按原合同保留解码器。HTTP变更与事件兼容分别检查，不能只因OpenAPI通过就判定NATS、WS和历史事实兼容。HTTP授权、字段裁剪、CSRF和幂等还需实际接线测试。

客户端请求头、会话、错误提示、稳定请求 ID 和受理不明处理放在手写包装层。不得默认重试写入。HTTP 生成类型不承担 WS 动作注册或业务授权。

## 修订记录

| 版本 | 日期 | 修改 |
| :--- | :--- | :--- |
| v0.1 | 2026-11-15 | 补齐接口/消息字段、边界及样例；具体格式待审阅，未编码 |
| v0.2 | 2026-11-15 | 统一公共收据、HTTP／WS错误内层、范围身份和共同输入限额。见MVP决定登记§95。 |
| v0.3 | 2026-11-15 | 统一事件事实源、正文来源及查询投影，承接同事务写入与按需订阅；见MVP决定登记§96。本轮仅修改文档。 |
| v0.4 | 2026-11-15 | 同步工程目录、职责依赖、Vue客户端及OpenAPI生成边界。仅文档修订，见MVP决定登记§97。 |
| v0.5 | 2026-11-15 | 补齐事件正文、记录映射、状态或读取边界；容量及保留候选仍待确认。仅文档修订，见MVP决定登记§98。 |
| v0.6 | 2026-11-16 | 统一错误、只读收据和生成类型客户端的实际接线 |
| v0.7 | 2026-12-11 | 串联教材、题库、任务评价和复测合同，校准已接线回执、协议及生成物位置。 |
| v0.8 | 2026-12-20 | 更新分册导航和关联引用，区分当前设计与交付基线。 |
