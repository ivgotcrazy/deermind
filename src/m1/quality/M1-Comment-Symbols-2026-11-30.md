# M1 注释专项 · 905 个后端声明

核对 2026-11-30 初次扫描列出的模块级类和函数。同名声明以文件路径区分。方法和函数体内的决定另见[逐文件记录](M1-Comment-Review-2026-11-30.md)。

## [server/src/deermind/bootstrap/accounts.py](../server/src/deermind/bootstrap/accounts.py)

| 声明 | 用途或说明位置 | 核对依据 |
| --- | --- | --- |
| `configure_usage` | 普通声明／已有 docstring | 现行 L14。定义体首句为“为账号使用确认接入同一事件登记和可读取事实附件的查询服务”。 |
| `configure_account_management` | 普通声明／已有 docstring | 现行 L23。定义体首句为“初始化认证服务后交给管理命令，与账号管理共用数据库引擎”。 |

## [server/src/deermind/bootstrap/authentication.py](../server/src/deermind/bootstrap/authentication.py)

| 声明 | 用途或说明位置 | 核对依据 |
| --- | --- | --- |
| `configure_authentication` | 普通声明／已有 docstring | 现行 L9。定义体首句为“从部署环境取得认证约束，并在 API 启动时初始化认证服务”。 |

## [server/src/deermind/bootstrap/book_operation.py](../server/src/deermind/bootstrap/book_operation.py)

| 声明 | 用途或说明位置 | 核对依据 |
| --- | --- | --- |
| `purpose` | 普通声明／已有 docstring | 现行 L29。定义体首句为“为教材用途固定提示词版本、候选模型类型和所有者”。 |
| `EditionInput` | 内部校验与传输 | 现行 L48。仅有声明上方注释“单批教材输入及下批偏移；偏移单位由目录、教学或评估用途决定”。bootstrap/material_operation.py L180 MaterialWorkflow.run 使用该类（校验 model_validate_json）。 |
| `EditionActivities` | 普通声明／已有 docstring | 现行 L54。定义体首句为“装配整本教材的取材与草稿保存步骤，供 Temporal 单独重试”。 |

## [server/src/deermind/bootstrap/courses.py](../server/src/deermind/bootstrap/courses.py)

| 声明 | 用途或说明位置 | 核对依据 |
| --- | --- | --- |
| `configure_rounds` | 普通声明／已有 docstring | 现行 L37。定义体首句为“接入活动配置和固定题面读取，供检测轮使用”。 |
| `configure_courses` | 普通声明／已有 docstring | 现行 L44。定义体首句为“将目标、固定配置和方法核验连接到课程检查、空间和确认服务”。 |
| `configure_goals` | 普通声明／已有 docstring | 现行 L53。定义体首句为“由学习空间提供固定采用版本及依据保护，供目标判断保存结果”。 |
| `configure_student_turns` | 普通声明／已有 docstring | 现行 L77。定义体首句为“以空间固定的采用版本提供活动配置、掌握度和可补读材料”。 |

## [server/src/deermind/bootstrap/domain.py](../server/src/deermind/bootstrap/domain.py)

| 声明 | 用途或说明位置 | 核对依据 |
| --- | --- | --- |
| `configure_domain` | 普通声明／已有 docstring | 现行 L21。定义体首句为“接入同一文件后端的事件读写和事实附件，以及空领域校验”。 |
| `configure_task_supply` | 普通声明／已有 docstring | 现行 L35。定义体首句为“复用传入的事件服务，向供题查询和生成过程提供同一生成器”。 |

## [server/src/deermind/bootstrap/domain_operation.py](../server/src/deermind/bootstrap/domain_operation.py)

| 声明 | 用途或说明位置 | 核对依据 |
| --- | --- | --- |
| `analysis_config` | 普通声明／已有 docstring | 现行 L39。定义体首句为“复用已启用教材模型的连接配置，为领域分析固定独立的用途与预算”。 |
| `AnalysisInput` | 内部校验与传输 | 现行 L69。仅有声明上方注释“包含可追溯材料引用的领域分析输入，供后续步骤按固定用途送模”。bootstrap/domain_operation.py L90 DomainAnalysisWorkflow.run 使用该类（校验 model_validate_json）。 |
| `DomainAnalysisWorkflow` | Temporal Worker 注册 | 现行 L76。定义体首句为“编排领域分析的受理、候选生成与保存”。bootstrap/services.py L37 将此类列入业务 Worker 的 workflows；_Definition.must_from_class 解析登记名 domain.ContentAnalysis。SDK _definition._apply_to_class 从类名或配置名、run 及处理器装配注册。 |
| `DomainAnalysisActivities` | 普通声明／已有 docstring | 现行 L116。定义体首句为“在 Activity 内读取领域材料并提交已验证的分析结果”。 |

## [server/src/deermind/bootstrap/evaluation.py](../server/src/deermind/bootstrap/evaluation.py)

| 声明 | 用途或说明位置 | 核对依据 |
| --- | --- | --- |
| `configure_claims` | 普通声明／已有 docstring | 现行 L25。定义体首句为“装配评价主张所用的领域任务核对、事实附件和命令收据”。 |
| `configure_evaluation_basis` | 普通声明／已有 docstring | 现行 L38。定义体首句为“以评价事件读取器提供评价依据查询”。 |
| `configure_activity_configs` | 普通声明／已有 docstring | 现行 L43。定义体首句为“为活动配置接入变更事实、附件和请求收据”。 |
| `configure_targets` | 普通声明／已有 docstring | 现行 L51。定义体首句为“为目标定义接入条件归一化、Claim 修订和成员资格校验”。 |
| `configure_evaluation_inputs` | 普通声明／已有 docstring | 现行 L60。定义体首句为“为评价输入接入空间固定采用版本及领域、Claim 依据读取”。 |

## [server/src/deermind/bootstrap/evaluation_operation.py](../server/src/deermind/bootstrap/evaluation_operation.py)

| 声明 | 用途或说明位置 | 核对依据 |
| --- | --- | --- |
| `evaluation_credential` | 普通声明／已有 docstring | 现行 L93。定义体首句为“仅为登记的评价连接读取环境密钥，其他引用返回空串”。 |
| `configure_evaluation_operation` | 普通声明／已有 docstring | 现行 L98。定义体首句为“接入评价专用预算、任务队列和已保存的事实”。 |
| `ModelMaterial` | 内部校验与传输 | 现行 L106。仅有声明上方注释“固定评价输入与可复用解释；仅有待解释的选项时才生成提示词”。bootstrap/evaluation_operation.py L120 _evaluate 使用该类（校验 model_validate_json）。 |
| `EvaluationWorkflow` | Temporal Worker 注册 | 现行 L182。定义体首句为“按评价解释用途执行候选生成及结果发布”。bootstrap/services.py L40 将此类列入业务 Worker 的 workflows；_Definition.must_from_class 解析登记名 evaluation.evaluate_submission.v1。SDK _definition._apply_to_class 从类名或配置名、run 及处理器装配注册。 |
| `TeachingWorkflow` | Temporal Worker 注册 | 现行 L194。定义体首句为“按教学解释用途复用评价执行和发布流程”。bootstrap/services.py L41 将此类列入业务 Worker 的 workflows；_Definition.must_from_class 解析登记名 evaluation.apply_learning_opportunity.v1。SDK _definition._apply_to_class 从类名或配置名、run 及处理器装配注册。 |
| `EvaluationActivities` | 普通声明／已有 docstring | 现行 L205。定义体首句为“在 Activity 中取材、校验解释候选和提交正式掌握度”。 |

## [server/src/deermind/bootstrap/events.py](../server/src/deermind/bootstrap/events.py)

| 声明 | 用途或说明位置 | 核对依据 |
| --- | --- | --- |
| `event_store` | 普通声明／已有 docstring | 现行 L112。定义体首句为“向事件保存接入登记表和发布安排，使交接与事实共同提交”。 |
| `event_reader` | 普通声明／已有 docstring | 现行 L117。定义体首句为“复用保存端的登记表解码事件，附件从指定文件后端读取”。 |

## [server/src/deermind/bootstrap/material_operation.py](../server/src/deermind/bootstrap/material_operation.py)

| 声明 | 用途或说明位置 | 核对依据 |
| --- | --- | --- |
| `material_config` | 普通声明／已有 docstring | 现行 L67。定义体首句为“显式启用时固定教材与整本提炼各用途及预算，否则返回 None”。 |
| `ImagePage` | 嵌套数据模型 | 现行 L126。仅有声明上方注释“供模型读取的单页图像及其原件定位”。运行时 model_fields 确认 bootstrap.material_operation.PreparedRange.pages 的类型包含此模型。bootstrap/material_operation.py L320 MaterialActivities.render 使用该类（构造）。 |
| `PreparedRange` | 内部校验与传输 | 现行 L133。仅有声明上方注释“一批可读页、缺口和下一次取材位置，由工作流决定是否送模”。bootstrap/material_operation.py L204 MaterialWorkflow.run 使用该类（校验 model_validate_json）。 |
| `MaterialWorkflow` | Temporal Worker 注册 | 现行 L154。定义体首句为“按页批编排教材助手和整本提炼，候选在独立步骤中保存”。bootstrap/services.py L36 将此类列入业务 Worker 的 workflows；_Definition.must_from_class 解析登记名 product.material_assistant。SDK _definition._apply_to_class 从类名或配置名、run 及处理器装配注册。 |
| `MaterialActivities` | 普通声明／已有 docstring | 现行 L274。定义体首句为“把原件核验与图像渲染放在 Activity 中，供工作流按批重放”。 |
| `model_credential` | 普通声明／已有 docstring | 现行 L496。定义体首句为“仅解析教材模型登记的密钥引用，未设置时返回空串”。 |
| `material_activities` | 普通声明／已有 docstring | 现行 L501。定义体首句为“为教材及整本用途登记 Agent 和业务 Activity，供共享 Worker 加载”。 |

## [server/src/deermind/bootstrap/materials.py](../server/src/deermind/bootstrap/materials.py)

| 声明 | 用途或说明位置 | 核对依据 |
| --- | --- | --- |
| `configure_materials` | 普通声明／已有 docstring | 现行 L32。定义体首句为“为教材接收接入原件检查、受限上传和同一后端的事实附件”。 |
| `configure_material_assistant` | 普通声明／已有 docstring | 现行 L67。定义体首句为“在教材已有接收服务上装配助手，沿用其事件及附件访问边界”。 |
| `configure_material_adoptions` | 普通声明／已有 docstring | 现行 L82。定义体首句为“从教材接收服务装配教材采用入口”。 |
| `configure_chapter_associations` | 普通声明／已有 docstring | 现行 L87。定义体首句为“以领域方法读取支持章节关联”。 |
| `configure_material_deletion` | 普通声明／已有 docstring | 现行 L92。定义体首句为“通过教材助手的既有依赖装配删除操作”。 |
| `configure_material_intake` | 普通声明／已有 docstring | 现行 L97。定义体首句为“装配教材侧提交固定来源到领域的受理服务”。 |
| `configure_intake_processing` | 普通声明／已有 docstring | 现行 L102。定义体首句为“将领域分析接入待入库项的处理命令”。 |
| `configure_instances` | 普通声明／已有 docstring | 现行 L107。定义体首句为“用领域分析服务装配题目实例管理”。 |
| `configure_domain_intake` | 普通声明／已有 docstring | 现行 L112。定义体首句为“为领域侧待办提供教材事件的读取及接收事实保存”。 |
| `configure_domain_analysis` | 普通声明／已有 docstring | 现行 L117。定义体首句为“通过教材侧校验当前来源，为领域分析装配附件和队列”。 |

## [server/src/deermind/bootstrap/messaging.py](../server/src/deermind/bootstrap/messaging.py)

| 声明 | 用途或说明位置 | 核对依据 |
| --- | --- | --- |
| `subscriptions` | 普通声明／已有 docstring | 现行 L26。定义体首句为“固定事件和范围到订阅版本的映射，在 Worker 装配时绑定业务回调”。 |

## [server/src/deermind/bootstrap/prompts.py](../server/src/deermind/bootstrap/prompts.py)

| 声明 | 用途或说明位置 | 核对依据 |
| --- | --- | --- |
| `configure_prompts` | 普通声明／已有 docstring | 现行 L14。定义体首句为“登记用途允许读取的提示词来源和片段，供固定版本的工作恢复”。 |

## [server/src/deermind/bootstrap/runtime.py](../server/src/deermind/bootstrap/runtime.py)

| 声明 | 用途或说明位置 | 核对依据 |
| --- | --- | --- |
| `lifecycle` | 普通声明／已有 docstring | 现行 L13。定义体首句为“用事务服务承接 SDK 报告的开始和终态”。 |
| `wait_activities` | 普通声明／已有 docstring | 现行 L18。定义体首句为“将等待探测及接续接入 Activity，并使用调用方给定的时限”。 |

## [server/src/deermind/bootstrap/student_materials.py](../server/src/deermind/bootstrap/student_materials.py)

| 声明 | 用途或说明位置 | 核对依据 |
| --- | --- | --- |
| `domain_refs` | 普通声明／已有 docstring | 现行 L35。定义体首句为“从启用的章节关联收集允许补读的任务和方法版本”。 |
| `StudentMaterialSources` | 普通声明／已有 docstring | 现行 L61。定义体首句为“以课程采用快照限定学习助手可列举和读取的材料”。 |

## [server/src/deermind/bootstrap/student_operation.py](../server/src/deermind/bootstrap/student_operation.py)

| 声明 | 用途或说明位置 | 核对依据 |
| --- | --- | --- |
| `student_config` | 普通声明／已有 docstring | 现行 L65。定义体首句为“仅在显式启用学生模型时固定学习助手的用途、工具权限和预算”。 |
| `configure_detection` | 普通声明／已有 docstring | 现行 L108。定义体首句为“从固定 Claim 修订读取任务，接入供题和持久等待”。 |
| `StudentWorkflow` | Temporal Worker 注册 | 现行 L134。定义体首句为“编排学生输入的应答、检测、教学复核和掌握度跟进”。bootstrap/services.py L38 将此类列入业务 Worker 的 workflows；_Definition.must_from_class 解析登记名 interaction.handle_input。SDK _definition._apply_to_class 从类名或配置名、run 及处理器装配注册。 |
| `post_round_reply` | 普通声明／已有 docstring | 现行 L402。定义体首句为“检测帮助已结束时，将带教学内容的后续回复归为普通答疑”。 |
| `rule_review_context` | 普通声明／已有 docstring | 现行 L410。定义体首句为“筛出教学规则引用缺失或重复的候选，返回复核材料”。 |
| `StudentActivities` | 普通声明／已有 docstring | 现行 L459。定义体首句为“为学习工作流读取当前业务材料、检查模型候选并保存正式回应”。 |

## [server/src/deermind/bootstrap/student_tools.py](../server/src/deermind/bootstrap/student_tools.py)

| 声明 | 用途或说明位置 | 核对依据 |
| --- | --- | --- |
| `configure_student_tools` | 普通声明／已有 docstring | 现行 L26。定义体首句为“在工具授权检查与实际读取时核对学习空间，按补读上限裁剪结果”。 |

## [server/src/deermind/bootstrap/supply_operation.py](../server/src/deermind/bootstrap/supply_operation.py)

| 声明 | 用途或说明位置 | 核对依据 |
| --- | --- | --- |
| `supply_config` | 普通声明／已有 docstring | 现行 L46。定义体首句为“复用教材模型连接，分别固定新题生成和独立核验的用途”。 |
| `SupplyWorkflow` | Temporal Worker 注册 | 现行 L70。定义体首句为“编排供题生成和独立检查，业务接受由提交步骤决定”。bootstrap/services.py L39 将此类列入业务 Worker 的 workflows；_Definition.must_from_class 解析登记名 domain.supply_task。SDK _definition._apply_to_class 从类名或配置名、run 及处理器装配注册。 |
| `SupplyActivities` | 普通声明／已有 docstring | 现行 L139。定义体首句为“读取供题依据、准备独立检查并按固定执行保存结果”。 |

## [server/src/deermind/bootstrap/waits.py](../server/src/deermind/bootstrap/waits.py)

| 声明 | 用途或说明位置 | 核对依据 |
| --- | --- | --- |
| `policies` | 普通声明／已有 docstring | 现行 L13。定义体首句为“登记供题和掌握度两类等待，分别绑定其结果读取入口”。 |
| `waits` | 普通声明／已有 docstring | 现行 L18。定义体首句为“为已登记执行装配等待策略与等待时长上限”。 |

## [server/src/deermind/entrypoints/api/activity_configs.py](../server/src/deermind/entrypoints/api/activity_configs.py)

| 声明 | 用途或说明位置 | 核对依据 |
| --- | --- | --- |
| `read_config` | HTTP 路由合同 | 现行 L26。仅有声明上方注释“只对管理员公开所选活动类型的配置，可按指定引用读取”。GET /api/m1/interaction/activity-configs/{activity_type}（interaction_read_config），已存 OpenAPI 无说明。FastAPI 读取 endpoint.__doc__，须保留现有合同并核对导出。 |
| `save_config` | HTTP 路由合同 | 现行 L45。仅有声明上方注释“写配置时核对会话和 CSRF，并将实际管理员身份传给保存服务”。PUT /api/m1/interaction/activity-configs/{activity_type}（interaction_save_config），已存 OpenAPI 无说明。FastAPI 读取 endpoint.__doc__，须保留现有合同并核对导出。 |

## [server/src/deermind/entrypoints/api/app.py](../server/src/deermind/entrypoints/api/app.py)

| 声明 | 用途或说明位置 | 核对依据 |
| --- | --- | --- |
| `main` | 普通声明／已有 docstring | 现行 L320。定义体首句为“启动 API 工厂，日志沿用统一配置，来源地址由认证层按受信代理核对”。 |

## [server/src/deermind/entrypoints/api/auth.py](../server/src/deermind/entrypoints/api/auth.py)

| 声明 | 用途或说明位置 | 核对依据 |
| --- | --- | --- |
| `access` | 普通声明／已有 docstring | 现行 L21。定义体首句为“核对主机、请求来源与写入时的同源条件，返回认证服务和部署配置”。 |
| `source_address` | 普通声明／已有 docstring | 现行 L38。定义体首句为“仅从配置的可信代理接受来源头，其他连接以直连 IP 为准”。 |
| `return_path` | 普通声明／已有 docstring | 现行 L56。定义体首句为“校验登录后的返回路径，仅允许已登记的入口”。 |
| `sign_in` | HTTP 路由合同 | 现行 L67。仅有声明上方注释“绑定可信来源地址，认证成功后按部署 Cookie 配置建立会话”。POST /api/m1/auth/sign-in（auth_sign_in），已存 OpenAPI 无说明。FastAPI 读取 endpoint.__doc__，须保留现有合同并核对导出。 |
| `current_session` | HTTP 路由合同 | 现行 L96。仅有声明上方注释“读取当前 Cookie 对应的会话，禁止缓存会话结果”。GET /api/m1/auth/session（auth_session），已存 OpenAPI 无说明。FastAPI 读取 endpoint.__doc__，须保留现有合同并核对导出。 |
| `sign_out` | HTTP 路由合同 | 现行 L107。仅有声明上方注释“核对期望会话及 CSRF 后注销，并清除本次登录 Cookie”。POST /api/m1/auth/sign-out（auth_sign_out），已存 OpenAPI 无说明。FastAPI 读取 endpoint.__doc__，须保留现有合同并核对导出。 |

## [server/src/deermind/entrypoints/api/body_limit.py](../server/src/deermind/entrypoints/api/body_limit.py)

| 声明 | 用途或说明位置 | 核对依据 |
| --- | --- | --- |
| `RequestBodyLimit` | 普通声明／已有 docstring | 现行 L13。定义体首句为“为普通 HTTP 请求在解析前限制正文的累计字节数，原件上传由专用接收器核验”。 |

## [server/src/deermind/entrypoints/api/book_editions.py](../server/src/deermind/entrypoints/api/book_editions.py)

| 声明 | 用途或说明位置 | 核对依据 |
| --- | --- | --- |
| `courses` | HTTP 路由合同 | 现行 L28。仅有声明上方注释“按领域查询管理员可选的课程目录”。GET /api/m1/course-catalog（list_course_catalog），已存 OpenAPI 无说明。FastAPI 读取 endpoint.__doc__，须保留现有合同并核对导出。 |
| `save_course` | HTTP 路由合同 | 现行 L37。仅有声明上方注释“以已验证写会话保存课程目录条目”。POST /api/m1/course-catalog（save_catalog_course），已存 OpenAPI 无说明。FastAPI 读取 endpoint.__doc__，须保留现有合同并核对导出。 |
| `guides` | HTTP 路由合同 | 现行 L44。仅有声明上方注释“读取管理员可用的活动指导清单”。GET /api/m1/activity-guides（list_activity_guides），已存 OpenAPI 无说明。FastAPI 读取 endpoint.__doc__，须保留现有合同并核对导出。 |
| `save_guide` | HTTP 路由合同 | 现行 L51。仅有声明上方注释“以当前管理员身份保存活动指导”。POST /api/m1/activity-guides（save_activity_guide），已存 OpenAPI 无说明。FastAPI 读取 endpoint.__doc__，须保留现有合同并核对导出。 |
| `listing` | HTTP 路由合同 | 现行 L58。仅有声明上方注释“读取指定教材的版本列表”。GET /api/m1/textbooks/{book}/editions（list_material_editions），已存 OpenAPI 无说明。FastAPI 读取 endpoint.__doc__，须保留现有合同并核对导出。 |
| `pages` | HTTP 路由合同 | 现行 L65。仅有声明上方注释“管理员按教材读取原页目录”。GET /api/m1/textbooks/{book}/editions/pages（material_edition_pages），已存 OpenAPI 无说明。FastAPI 读取 endpoint.__doc__，须保留现有合同并核对导出。 |
| `catalog` | HTTP 路由合同 | 现行 L72。仅有声明上方注释“先核对管理员可访问该教材，再返回所选版本的目录”。GET /api/m1/textbooks/{book}/editions/catalog（material_task_catalog），已存 OpenAPI 无说明。FastAPI 读取 endpoint.__doc__，须保留现有合同并核对导出。 |
| `image` | HTTP 路由合同 | 现行 L82。仅有声明上方注释“在所选教材的页集合中定位要渲染的原页”。GET /api/m1/textbooks/{book}/editions/pages/{page_id}（material_page_image），已存 OpenAPI 无说明。FastAPI 读取 endpoint.__doc__，须保留现有合同并核对导出。 |
| `detail` | HTTP 路由合同 | 现行 L90。仅有声明上方注释“读取教材版本的详情，可限定到所选原页”。GET /api/m1/textbooks/{book}/editions/{edition}（read_material_edition），已存 OpenAPI 无说明。FastAPI 读取 endpoint.__doc__，须保留现有合同并核对导出。 |
| `usage` | HTTP 路由合同 | 现行 L99。仅有声明上方注释“核对管理员身份后查询教材版本的采用情况”。GET /api/m1/textbooks/{book}/editions/{edition}/usage（material_edition_usage），已存 OpenAPI 无说明。FastAPI 读取 endpoint.__doc__，须保留现有合同并核对导出。 |
| `edit` | HTTP 路由合同 | 现行 L108。仅有声明上方注释“把当前管理员会话交给版本命令以校验并保存变更”。POST /api/m1/textbooks/{book}/editions/{edition}（edit_material_edition），已存 OpenAPI 无说明。FastAPI 读取 endpoint.__doc__，须保留现有合同并核对导出。 |
| `student_book` | HTTP 路由合同 | 现行 L117。仅有声明上方注释“从学生有权进入的工作区解析已采用教材，版本由空间确定”。GET /api/m1/learning-spaces/{space_id}/book（student_book_edition），已存 OpenAPI 无说明。FastAPI 读取 endpoint.__doc__，须保留现有合同并核对导出。 |
| `page_image` | 普通声明／已有 docstring | 现行 L130。定义体首句为“按可见页集合查找原页并渲染图片，范围之外返回 404”。 |
| `student_page` | HTTP 路由合同 | 现行 L143。仅有声明上方注释“仅允许渲染当前学生固定教材版本的页面”。GET /api/m1/learning-spaces/{space_id}/book/pages/{page_id}（student_book_page_image），已存 OpenAPI 无说明。FastAPI 读取 endpoint.__doc__，须保留现有合同并核对导出。 |

## [server/src/deermind/entrypoints/api/conversation.py](../server/src/deermind/entrypoints/api/conversation.py)

| 声明 | 用途或说明位置 | 核对依据 |
| --- | --- | --- |
| `query_conversation` | HTTP 路由合同 | 现行 L52。仅有声明上方注释“按当前账号查询指定空间的会话，分页参数由历史查询服务核验”。GET /api/m1/learning-spaces/{scope_id}/conversation（interaction_query_conversation），已存 OpenAPI 无说明。FastAPI 读取 endpoint.__doc__，须保留现有合同并核对导出。 |
| `control_activity` | HTTP 路由合同 | 现行 L109。仅有声明上方注释“学生写请求按动作类型交给检测轮、回复或活动控制服务”。POST /api/m1/learning-spaces/{scope_id}/activity-actions（interaction_control_activity），已存 OpenAPI 无说明。FastAPI 读取 endpoint.__doc__，须保留现有合同并核对导出。 |
| `record_presentation` | HTTP 路由合同 | 现行 L137。仅有声明上方注释“在当前学生会话下保存呈现事实”。POST /api/m1/learning-spaces/{scope_id}/presentations（interaction_record_presentation），已存 OpenAPI 无说明。FastAPI 读取 endpoint.__doc__，须保留现有合同并核对导出。 |
| `retry_input` | HTTP 路由合同 | 现行 L158。仅有声明上方注释“按学生请求的原工作定位失败输入，由回合服务处理恢复”。POST /api/m1/learning-spaces/{scope_id}/input-retries（interaction_retry_work），已存 OpenAPI 无说明。FastAPI 读取 endpoint.__doc__，须保留现有合同并核对导出。 |
| `handle_input` | HTTP 路由合同 | 现行 L179。仅有声明上方注释“将 HTTP 输入转换成实时命令信封，两种通道共用载荷大小口径”。POST /api/m1/learning-spaces/{scope_id}/inputs（interaction_handle_input），已存 OpenAPI 无说明。FastAPI 读取 endpoint.__doc__，须保留现有合同并核对导出。 |
| `submit_answer` | HTTP 路由合同 | 现行 L246。仅有声明上方注释“以空间和学生身份提交已选活动的作答”。POST /api/m1/learning-spaces/{scope_id}/answers（interaction_submit_answer），已存 OpenAPI 无说明。FastAPI 读取 endpoint.__doc__，须保留现有合同并核对导出。 |
| `prepare_detection` | HTTP 路由合同 | 现行 L267。仅有声明上方注释“由学生写会话发起本空间的检测准备”。POST /api/m1/learning-spaces/{scope_id}/detection-plans（interaction_prepare_detection），已存 OpenAPI 无说明。FastAPI 读取 endpoint.__doc__，须保留现有合同并核对导出。 |

## [server/src/deermind/entrypoints/api/courses.py](../server/src/deermind/entrypoints/api/courses.py)

| 声明 | 用途或说明位置 | 核对依据 |
| --- | --- | --- |
| `reader` | 普通声明／已有 docstring | 现行 L40。定义体首句为“核对预期会话、写入 CSRF 和可选的学生角色，返回获准账号”。 |
| `current_course` | HTTP 路由合同 | 现行 L75。仅有声明上方注释“管理员读取指定教材与目标对应的当前课程”。GET /api/m1/course-applications/current（product_course_head），已存 OpenAPI 无说明。FastAPI 读取 endpoint.__doc__，须保留现有合同并核对导出。 |
| `check_course` | HTTP 路由合同 | 现行 L94。仅有声明上方注释“将当前管理员身份绑定到课程检查请求”。POST /api/m1/course-applications/checks（product_check_course），已存 OpenAPI 无说明。FastAPI 读取 endpoint.__doc__，须保留现有合同并核对导出。 |
| `confirm_course` | HTTP 路由合同 | 现行 L113。仅有声明上方注释“管理员依据命令引用确认课程采用”。POST /api/m1/course-applications/confirmations（product_confirm_course），已存 OpenAPI 无说明。FastAPI 读取 endpoint.__doc__，须保留现有合同并核对导出。 |
| `course_options` | HTTP 路由合同 | 现行 L132。仅有声明上方注释“学生按领域分页读取可选课程”。GET /api/m1/course-options（product_courses），已存 OpenAPI 无说明。FastAPI 读取 endpoint.__doc__，须保留现有合同并核对导出。 |
| `open_space` | HTTP 路由合同 | 现行 L152。仅有声明上方注释“使用学生自己的身份开启学习空间”。POST /api/m1/learning-spaces/open（product_open_space），已存 OpenAPI 无说明。FastAPI 读取 endpoint.__doc__，须保留现有合同并核对导出。 |
| `list_spaces` | HTTP 路由合同 | 现行 L171。仅有声明上方注释“按会话身份和筛选条件查询获准空间”。GET /api/m1/learning-spaces（product_list_spaces），已存 OpenAPI 无说明。FastAPI 读取 endpoint.__doc__，须保留现有合同并核对导出。 |
| `space_adoption` | HTTP 路由合同 | 现行 L206。仅有声明上方注释“在获准学习空间读取当前课程采用”。GET /api/m1/learning-spaces/{space_id}（product_space_adoption），已存 OpenAPI 无说明。FastAPI 读取 endpoint.__doc__，须保留现有合同并核对导出。 |
| `space_workspace` | HTTP 路由合同 | 现行 L224。仅有声明上方注释“学生工作区使用自己的空间及采用版本”。GET /api/m1/learning-spaces/{space_id}/workspace（product_read_space_workspace），已存 OpenAPI 无说明。FastAPI 读取 endpoint.__doc__，须保留现有合同并核对导出。 |
| `space_goal` | HTTP 路由合同 | 现行 L242。仅有声明上方注释“按空间读取当前目标结果”。GET /api/m1/learning-spaces/{space_id}/goal（product_space_goal），已存 OpenAPI 无说明。FastAPI 读取 endpoint.__doc__，须保留现有合同并核对导出。 |
| `space_chapter` | HTTP 路由合同 | 现行 L260。仅有声明上方注释“章节内容限定在当前空间的采用范围内”。GET /api/m1/learning-spaces/{space_id}/chapters/{chapter_id}（product_space_chapter），已存 OpenAPI 无说明。FastAPI 读取 endpoint.__doc__，须保留现有合同并核对导出。 |
| `space_events` | HTTP 路由合同 | 现行 L279。仅有声明上方注释“管理员按东八区自然日筛选事件，实际查询时间转换为 UTC”。GET /api/m1/learning-spaces/{space_id}/events（product_space_events），已存 OpenAPI 无说明。FastAPI 读取 endpoint.__doc__，须保留现有合同并核对导出。 |
| `event_detail` | HTTP 路由合同 | 现行 L335。仅有声明上方注释“按空间和事件编号读取管理员可见的事实详情”。GET /api/m1/learning-spaces/{space_id}/events/{event_id}（product_space_event_detail），已存 OpenAPI 无说明。FastAPI 读取 endpoint.__doc__，须保留现有合同并核对导出。 |

## [server/src/deermind/entrypoints/api/domain.py](../server/src/deermind/entrypoints/api/domain.py)

| 声明 | 用途或说明位置 | 核对依据 |
| --- | --- | --- |
| `intake_list` | HTTP 路由合同 | 现行 L66。仅有声明上方注释“管理员按筛选条件浏览领域入库待办”。GET /api/m1/domains/{domain_id}/intake-items（domain_intake_list），已存 OpenAPI 无说明。FastAPI 读取 endpoint.__doc__，须保留现有合同并核对导出。 |
| `intake_detail` | HTTP 路由合同 | 现行 L89。仅有声明上方注释“管理员按待办引用读取原始入库请求”。GET /api/m1/domains/{domain_id}/intake-items/{item_id}（domain_intake_detail），已存 OpenAPI 无说明。FastAPI 读取 endpoint.__doc__，须保留现有合同并核对导出。 |
| `find_material_parent` | HTTP 路由合同 | 现行 L110。仅有声明上方注释“在领域授权和教材来源约束内核对候选父题”。GET /api/m1/domains/{domain_id}/material-intake-parent（domain_intake_material_parent），已存 OpenAPI 无说明。FastAPI 读取 endpoint.__doc__，须保留现有合同并核对导出。 |
| `process_intake` | HTTP 路由合同 | 现行 L133。仅有声明上方注释“入库处理绑定当前管理员的写会话和 CSRF”。POST /api/m1/domains/{domain_id}/intake-items/{item_id}/actions（domain_process_intake），已存 OpenAPI 无说明。FastAPI 读取 endpoint.__doc__，须保留现有合同并核对导出。 |
| `read_intake_parent` | HTTP 路由合同 | 现行 L161。仅有声明上方注释“管理员读取待入库父题供人工核对”。GET /api/m1/domains/{domain_id}/intake-items/{item_id}/parent（domain_read_intake_parent），已存 OpenAPI 无说明。FastAPI 读取 endpoint.__doc__，须保留现有合同并核对导出。 |
| `list_instances` | HTTP 路由合同 | 现行 L182。仅有声明上方注释“领域题目列表仅向管理员开放”。GET /api/m1/domains/{domain_id}/instances（domain_list_instances），已存 OpenAPI 无说明。FastAPI 读取 endpoint.__doc__，须保留现有合同并核对导出。 |
| `read_instance` | HTTP 路由合同 | 现行 L204。仅有声明上方注释“按领域和题目编号读取管理员可见的实例”。GET /api/m1/domains/{domain_id}/instances/{item_id}（domain_read_instance），已存 OpenAPI 无说明。FastAPI 读取 endpoint.__doc__，须保留现有合同并核对导出。 |
| `save_instance` | HTTP 路由合同 | 现行 L226。仅有声明上方注释“使用经 CSRF 校验的管理员身份更新题目”。POST /api/m1/domains/{domain_id}/instances（domain_save_instance），已存 OpenAPI 无说明。FastAPI 读取 endpoint.__doc__，须保留现有合同并核对导出。 |
| `extract_definition` | HTTP 路由合同 | 现行 L274。仅有声明上方注释“委托共用分析入口核对写会话并受理定义提取”。POST /api/m1/domains/{domain_id}/definition-candidates（domain_extract_definition），已存 OpenAPI 无说明。FastAPI 读取 endpoint.__doc__，须保留现有合同并核对导出。 |
| `check_classification` | HTTP 路由合同 | 现行 L293。仅有声明上方注释“复用领域分析的授权及受理路径提交归类检查”。POST /api/m1/domains/{domain_id}/classification-checks（domain_check_classification），已存 OpenAPI 无说明。FastAPI 读取 endpoint.__doc__，须保留现有合同并核对导出。 |
| `read_artifact` | HTTP 路由合同 | 现行 L311。仅有声明上方注释“核对管理员角色后读取指定领域的分析产物”。GET /api/m1/domains/{domain_id}/artifacts/{artifact_id}（domain_analysis_artifact），已存 OpenAPI 无说明。FastAPI 读取 endpoint.__doc__，须保留现有合同并核对导出。 |
| `list_domains` | HTTP 路由合同 | 现行 L327。仅有声明上方注释“将当前会话交给领域服务确定列表可见范围”。GET /api/m1/domains（domain_list），已存 OpenAPI 无说明。FastAPI 读取 endpoint.__doc__，须保留现有合同并核对导出。 |
| `save_definition` | HTTP 路由合同 | 现行 L342。仅有声明上方注释“核对 CSRF 后由领域所有者处理定义写入”。POST /api/m1/domain-definitions（domain_save_definition），已存 OpenAPI 无说明。FastAPI 读取 endpoint.__doc__，须保留现有合同并核对导出。 |
| `list_objects` | HTTP 路由合同 | 现行 L364。仅有声明上方注释“按领域查询成员，名称、类型和游标由查询服务解释”。GET /api/m1/domains/{domain_id}/objects（domain_object_list），已存 OpenAPI 无说明。FastAPI 读取 endpoint.__doc__，须保留现有合同并核对导出。 |
| `domain_dependencies` | HTTP 路由合同 | 现行 L386。仅有声明上方注释“按选定任务版本和解法查询领域依赖”。GET /api/m1/domains/{domain_id}/dependencies（domain_query_dependencies），已存 OpenAPI 无说明。FastAPI 读取 endpoint.__doc__，须保留现有合同并核对导出。 |
| `confirm_kc_path` | HTTP 路由合同 | 现行 L407。仅有声明上方注释“经写会话与 CSRF 核对后提交知识组件路径确认”。POST /api/m1/domains/{domain_id}/kc-test-paths（domain_confirm_kc_path），已存 OpenAPI 无说明。FastAPI 读取 endpoint.__doc__，须保留现有合同并核对导出。 |
| `domain_detail` | HTTP 路由合同 | 现行 L430。仅有声明上方注释“按领域、对象及所选版本读取定义”。GET /api/m1/domains/{domain_id}/objects/{object_id}（domain_object_detail），已存 OpenAPI 无说明。FastAPI 读取 endpoint.__doc__，须保留现有合同并核对导出。 |

## [server/src/deermind/entrypoints/api/errors.py](../server/src/deermind/entrypoints/api/errors.py)

| 声明 | 用途或说明位置 | 核对依据 |
| --- | --- | --- |
| `safe_error` | 普通声明／已有 docstring | 现行 L32。定义体首句为“仅使用公开错误字段构造不可缓存的响应，按需附带重试间隔”。 |
| `api_error` | 普通声明／已有 docstring | 现行 L110。定义体首句为“把框架、校验和业务异常转换为公开错误，响应不回显原始请求”。 |

## [server/src/deermind/entrypoints/api/evaluation.py](../server/src/deermind/entrypoints/api/evaluation.py)

| 声明 | 用途或说明位置 | 核对依据 |
| --- | --- | --- |
| `admin_session` | 普通声明／已有 docstring | 现行 L33。定义体首句为“核对管理员角色及预期会话，写请求同时校验 CSRF”。 |
| `list_claims` | HTTP 路由合同 | 现行 L62。仅有声明上方注释“管理员按领域、任务或名称分页查找评价主张”。GET /api/m1/evaluation/claims（evaluation_list_claims），已存 OpenAPI 无说明。FastAPI 读取 endpoint.__doc__，须保留现有合同并核对导出。 |
| `read_claim` | HTTP 路由合同 | 现行 L86。仅有声明上方注释“读取管理员指定的主张修订”。GET /api/m1/evaluation/claims/{claim_id}（evaluation_read_claim），已存 OpenAPI 无说明。FastAPI 读取 endpoint.__doc__，须保留现有合同并核对导出。 |
| `save_claim` | HTTP 路由合同 | 现行 L105。仅有声明上方注释“使用已验证的写会话保存评价主张”。POST /api/m1/evaluation/claim-commands（evaluation_save_claim），已存 OpenAPI 无说明。FastAPI 读取 endpoint.__doc__，须保留现有合同并核对导出。 |
| `read_basis` | HTTP 路由合同 | 现行 L125。仅有声明上方注释“通过当前账号核验评价依据的可见范围”。GET /api/m1/evaluation/spaces/{scope_id}/basis（evaluation_read_basis），已存 OpenAPI 无说明。FastAPI 读取 endpoint.__doc__，须保留现有合同并核对导出。 |
| `model_list` | HTTP 路由合同 | 现行 L243。仅有声明上方注释“查询指定教材和提炼版本下的评估标准”。GET /api/m1/evaluation/textbooks/{book}/extractions/{extraction}/models（list_assessment_models），已存 OpenAPI 无说明。FastAPI 读取 endpoint.__doc__，须保留现有合同并核对导出。 |
| `model_save` | HTTP 路由合同 | 现行 L260。仅有声明上方注释“管理员按选定提炼版本和模型更新评估标准”。POST /api/m1/evaluation/textbooks/{book}/extractions/{extraction}/models/{model}（save_assessment_model），已存 OpenAPI 无说明。FastAPI 读取 endpoint.__doc__，须保留现有合同并核对导出。 |
| `list_model_members` | HTTP 路由合同 | 现行 L278。仅有声明上方注释“读取管理员所选评估模型的主张成员”。GET /api/m1/evaluation/models/{model}/claims（list_model_members），已存 OpenAPI 无说明。FastAPI 读取 endpoint.__doc__，须保留现有合同并核对导出。 |

## [server/src/deermind/entrypoints/api/learning_targets.py](../server/src/deermind/entrypoints/api/learning_targets.py)

| 声明 | 用途或说明位置 | 核对依据 |
| --- | --- | --- |
| `list_targets` | HTTP 路由合同 | 现行 L22。仅有声明上方注释“以管理员身份按教材分页查找学习目标”。GET /api/m1/learning-targets（product_list_targets），已存 OpenAPI 无说明。FastAPI 读取 endpoint.__doc__，须保留现有合同并核对导出。 |
| `read_target` | HTTP 路由合同 | 现行 L42。仅有声明上方注释“按指定修订读取目标详情”。GET /api/m1/learning-targets/{target_id}（product_read_target），已存 OpenAPI 无说明。FastAPI 读取 endpoint.__doc__，须保留现有合同并核对导出。 |
| `save_target` | HTTP 路由合同 | 现行 L56。仅有声明上方注释“经 CSRF 和管理员会话校验后保存目标”。POST /api/m1/learning-targets（product_save_target），已存 OpenAPI 无说明。FastAPI 读取 endpoint.__doc__，须保留现有合同并核对导出。 |

## [server/src/deermind/entrypoints/api/materials.py](../server/src/deermind/entrypoints/api/materials.py)

| 声明 | 用途或说明位置 | 核对依据 |
| --- | --- | --- |
| `material_admin` | 普通声明／已有 docstring | 现行 L62。定义体首句为“核对教材管理员会话，写入还须匹配 CSRF”。 |
| `register_upload` | HTTP 路由合同 | 现行 L88。仅有声明上方注释“先校验导入范围，再用实际管理员身份登记上传”。POST /api/m1/file-uploads（register_file_upload），已存 OpenAPI 无说明。FastAPI 读取 endpoint.__doc__，须保留现有合同并核对导出。 |
| `write_upload` | HTTP 路由合同 | 现行 L122。仅有声明上方注释“按登录人的登记读取上传信息，将原始正文流交给受限接收器”。PUT /api/m1/file-uploads/{upload_id}/content（write_file_upload），已存 OpenAPI 无说明。FastAPI 读取 endpoint.__doc__，须保留现有合同并核对导出。 |
| `read_upload` | HTTP 路由合同 | 现行 L157。仅有声明上方注释“仅用当前账号和上传编号补读上传状态”。GET /api/m1/file-uploads/{upload_id}（read_file_upload），已存 OpenAPI 无说明。FastAPI 读取 endpoint.__doc__，须保留现有合同并核对导出。 |
| `create_material` | HTTP 路由合同 | 现行 L170。仅有声明上方注释“以当前管理员会话受理新教材原件”。POST /api/m1/material-imports（create_material_import），已存 OpenAPI 无说明。FastAPI 读取 endpoint.__doc__，须保留现有合同并核对导出。 |
| `append_material` | HTTP 路由合同 | 现行 L185。仅有声明上方注释“将已登记的原件追加到指定导入”。POST /api/m1/material-imports/{import_id}/files（append_material_files），已存 OpenAPI 无说明。FastAPI 读取 endpoint.__doc__，须保留现有合同并核对导出。 |
| `remove_originals` | HTTP 路由合同 | 现行 L199。仅有声明上方注释“按导入范围提交原件移除命令”。POST /api/m1/material-imports/{import_id}/originals/remove（remove_material_originals），已存 OpenAPI 无说明。FastAPI 读取 endpoint.__doc__，须保留现有合同并核对导出。 |
| `list_textbooks` | HTTP 路由合同 | 现行 L210。仅有声明上方注释“管理员在领域范围内分页查找教材”。GET /api/m1/textbooks（list_textbooks），已存 OpenAPI 无说明。FastAPI 读取 endpoint.__doc__，须保留现有合同并核对导出。 |
| `read_textbook` | HTTP 路由合同 | 现行 L230。仅有声明上方注释“以当前会话读取教材及其导入详情”。GET /api/m1/textbooks/{textbook_id}（read_textbook），已存 OpenAPI 无说明。FastAPI 读取 endpoint.__doc__，须保留现有合同并核对导出。 |
| `download_resource` | HTTP 路由合同 | 现行 L257。仅有声明上方注释“仅接受教材原件的固定所有者引用并按该引用定位文件”。GET /api/m1/resource-files（read_resource_file），已存 OpenAPI 无说明。FastAPI 读取 endpoint.__doc__，须保留现有合同并核对导出。 |
| `send_material_message` | HTTP 路由合同 | 现行 L297。仅有声明上方注释“将本次教材输入交给助手受理，返回其业务收据”。POST /api/m1/material-imports/{import_id}/messages（material_assistant_send），已存 OpenAPI 无说明。FastAPI 读取 endpoint.__doc__，须保留现有合同并核对导出。 |
| `read_material_history` | HTTP 路由合同 | 现行 L312。仅有声明上方注释“在导入范围和可选的固定上界内分页回看助手消息”。GET /api/m1/material-imports/{import_id}/messages（material_assistant_history），已存 OpenAPI 无说明。FastAPI 读取 endpoint.__doc__，须保留现有合同并核对导出。 |
| `read_material_batch` | HTTP 路由合同 | 现行 L332。仅有声明上方注释“按导入和批次同时定位候选批次”。GET /api/m1/material-imports/{import_id}/candidate-batches/{batch_id}（material_read_candidate_batch），已存 OpenAPI 无说明。FastAPI 读取 endpoint.__doc__，须保留现有合同并核对导出。 |
| `decide_material_batch` | HTTP 路由合同 | 现行 L347。仅有声明上方注释“路径批次必须与决定针对的候选批次一致”。POST /api/m1/material-imports/{import_id}/candidate-batches/{batch_id}/decision（material_decide_batch），已存 OpenAPI 无说明。FastAPI 读取 endpoint.__doc__，须保留现有合同并核对导出。 |
| `material_current_contents` | HTTP 路由合同 | 现行 L365。仅有声明上方注释“读取指定导入当前采用的内容”。GET /api/m1/material-imports/{import_id}/contents（material_current_contents），已存 OpenAPI 无说明。FastAPI 读取 endpoint.__doc__，须保留现有合同并核对导出。 |
| `submit_intake` | HTTP 路由合同 | 现行 L385。仅有声明上方注释“以管理员身份提交选定教材来源到领域待办”。POST /api/m1/material-imports/{import_id}/intake-submissions（submit_domain_intake），已存 OpenAPI 无说明。FastAPI 读取 endpoint.__doc__，须保留现有合同并核对导出。 |
| `read_intake` | HTTP 路由合同 | 现行 L400。仅有声明上方注释“按教材导入范围查看入库记录”。GET /api/m1/material-imports/{import_id}/intake-submissions/{submission_id}（read_material_intake），已存 OpenAPI 无说明。FastAPI 读取 endpoint.__doc__，须保留现有合同并核对导出。 |
| `list_associations` | HTTP 路由合同 | 现行 L415。仅有声明上方注释“按所选教材读取章节关联”。GET /api/m1/textbooks/{textbook_id}/chapters/{chapter_id}/associations（chapter_association_list），已存 OpenAPI 无说明。FastAPI 读取 endpoint.__doc__，须保留现有合同并核对导出。 |
| `save_association` | HTTP 路由合同 | 现行 L435。仅有声明上方注释“使用管理员写会话保存教材章节关联”。POST /api/m1/textbooks/{textbook_id}/chapters/{chapter_id}/associations（chapter_association_save），已存 OpenAPI 无说明。FastAPI 读取 endpoint.__doc__，须保留现有合同并核对导出。 |
| `delete_material` | HTTP 路由合同 | 现行 L454。仅有声明上方注释“将教材删除命令交给所属业务服务处理”。POST /api/m1/material-imports/{import_id}/delete（delete_material_import），已存 OpenAPI 无说明。FastAPI 读取 endpoint.__doc__，须保留现有合同并核对导出。 |

## [server/src/deermind/entrypoints/api/realtime.py](../server/src/deermind/entrypoints/api/realtime.py)

| 声明 | 用途或说明位置 | 核对依据 |
| --- | --- | --- |
| `websocket_session` | WebSocket 入口／仅有上方注释 | 现行 L525。仅有声明上方注释“在指定子协议、同源与会话校验后建立实时连接”。WebSocket 注册入口，HTTP OpenAPI 未覆盖此协议，另核对帧合同与身份约束。 |

## [server/src/deermind/entrypoints/api/realtime_protocol.py](../server/src/deermind/entrypoints/api/realtime_protocol.py)

| 声明 | 用途或说明位置 | 核对依据 |
| --- | --- | --- |
| `Frame` | WebSocket 协议 | 现行 L29。仅有声明上方注释“收发共用的严格信封，拒绝未知字段并隐藏不合法的输入正文”。协议子类 Changed, Command, CommandResult 继承此模型的帧字段或校验配置。 |
| `Resource` | WebSocket 协议 | 现行 L34。仅有声明上方注释“标识动作或视图所属资源，授权由接收端按 kind 和 id 执行”。协议字段 Changed.resource 使用此资源类型。entrypoints/api/conversation.py L193 handle_input 使用该类（构造）。 |
| `Hello` | WebSocket 协议 | 现行 L40。仅有声明上方注释“首帧将 WebSocket 连接绑定到已登录的会话及 CSRF”。realtime_protocol.Incoming 的判别联合在 INCOMING 中校验入站帧。 |
| `Ready` | WebSocket 协议 | 现行 L47。仅有声明上方注释“服务端完成握手后返回连接编号和服务器时间”。entrypoints/api/realtime.py L257 _Connection.run 使用该类（构造）。 |
| `Command` | WebSocket 协议 | 现行 L54。仅有声明上方注释“帧编号用于传输，业务请求编号供重试查询使用”。realtime_protocol.Incoming 的判别联合在 INCOMING 中校验入站帧。entrypoints/api/conversation.py L188 handle_input 使用该类（构造）。 |
| `CommandResult` | WebSocket 协议 | 现行 L73。仅有声明上方注释“业务所有者返回受理或完成状态及正式收据引用”。协议子类 Receipt 继承此模型的帧字段或校验配置。entrypoints/api/conversation.py L229 connect_realtime.receive 使用该类（构造）。 |
| `Receipt` | WebSocket 协议 | 现行 L81。仅有声明上方注释“把业务受理结果关联回原始帧和请求”。entrypoints/api/realtime.py L369 _Connection.command 使用该类（构造）。 |
| `Error` | WebSocket 协议 | 现行 L88。仅有声明上方注释“区分明确未受理与结果未知，便于客户端决定是否补查”。entrypoints/api/realtime.py L481 _Connection.error 使用该类（构造）。 |
| `WatchFields` | WebSocket 协议 | 现行 L97。仅有声明上方注释“用观察编号将资源和至少一个视图绑定到连接”。协议子类 Watch, WatchReady 继承此模型的帧字段或校验配置。 |
| `Watch` | WebSocket 协议 | 现行 L105。仅有声明上方注释“申请接收指定资源及视图的变更提示”。realtime_protocol.Incoming 的判别联合在 INCOMING 中校验入站帧。 |
| `WatchReady` | WebSocket 协议 | 现行 L110。仅有声明上方注释“回传已接受的资源和视图订阅”。entrypoints/api/realtime.py L416 _Connection.watch 使用该类（构造）。 |
| `Unwatch` | WebSocket 协议 | 现行 L115。仅有声明上方注释“按连接内的观察编号取消订阅”。realtime_protocol.Incoming 的判别联合在 INCOMING 中校验入站帧。 |
| `UnwatchReady` | WebSocket 协议 | 现行 L122。仅有声明上方注释“向请求帧确认对应观察编号已停止订阅”。entrypoints/api/realtime.py L307 _Connection.handle 使用该类（构造）。 |
| `Changed` | WebSocket 协议 | 现行 L129。仅有声明上方注释“通知客户端按资源与视图重新读取，消息中只给变更线索”。entrypoints/api/realtime.py L178 Realtime.notify 使用该类（构造）。 |
| `Heartbeat` | WebSocket 协议 | 现行 L138。仅有声明上方注释“用帧编号关联连接保活请求与响应”。realtime_protocol.Incoming 的判别联合在 INCOMING 中校验入站帧。entrypoints/api/realtime.py L311 _Connection.handle 使用该类（构造）。 |
| `ResyncRequired` | WebSocket 协议 | 现行 L144。仅有声明上方注释“提示客户端重读指定订阅，观察编号为空时适用于连接范围”。entrypoints/api/realtime.py L193 Realtime.resync 使用该类（构造）。 |

## [server/src/deermind/entrypoints/api/receipts.py](../server/src/deermind/entrypoints/api/receipts.py)

| 声明 | 用途或说明位置 | 核对依据 |
| --- | --- | --- |
| `receipt` | HTTP 路由合同 | 现行 L89。仅有声明上方注释“按当前会话及登记的动作所有者读取指定请求收据”。GET /api/m1/requests/receipt（runtime_read_request_receipt），已存 OpenAPI 无说明。FastAPI 读取 endpoint.__doc__，须保留现有合同并核对导出。 |

## [server/src/deermind/entrypoints/api/usage.py](../server/src/deermind/entrypoints/api/usage.py)

| 声明 | 用途或说明位置 | 核对依据 |
| --- | --- | --- |
| `conditions` | HTTP 路由合同 | 现行 L26。仅有声明上方注释“读取 Cookie 会话所属账号的使用条件和确认状态”。GET /api/m1/usage-conditions（product_usage_conditions），已存 OpenAPI 无说明。FastAPI 读取 endpoint.__doc__，须保留现有合同并核对导出。 |
| `confirm` | HTTP 路由合同 | 现行 L43。仅有声明上方注释“按预期会话和 CSRF 提交学生本人的确认”。POST /api/m1/usage-confirmations（product_record_usage_confirmation），已存 OpenAPI 无说明。FastAPI 读取 endpoint.__doc__，须保留现有合同并核对导出。 |

## [server/src/deermind/entrypoints/maintenance/accounts.py](../server/src/deermind/entrypoints/maintenance/accounts.py)

| 声明 | 用途或说明位置 | 核对依据 |
| --- | --- | --- |
| `password` | CLI 函数／已有 docstring | 现行 L26。定义体首句为“从交互终端隐藏读取密码，按命令要求重复输入确认”。accounts.parser 的 CLI 描述由显式字符串提供。未发现此函数的 docstring 传给 argparse。 |
| `parser` | CLI 函数／已有 docstring | 现行 L38。定义体首句为“构造受控账号命令及各操作必需的身份、修订和授权参数”。accounts.parser 的 CLI 描述由显式字符串提供。未发现此函数的 docstring 传给 argparse。 |
| `execute` | CLI 函数／已有 docstring | 现行 L82。定义体首句为“在显式数据库目标上执行单次账号操作并清理临时管理会话”。accounts.parser 的 CLI 描述由显式字符串提供。未发现此函数的 docstring 传给 argparse。 |
| `main` | CLI 函数／已有 docstring | 现行 L177。定义体首句为“解析命令，将认证和数据库错误转换为不含敏感参数的退出信息”。accounts.parser 的 CLI 描述由显式字符串提供。未发现此函数的 docstring 传给 argparse。 |

## [server/src/deermind/entrypoints/maintenance/messaging.py](../server/src/deermind/entrypoints/maintenance/messaging.py)

| 声明 | 用途或说明位置 | 核对依据 |
| --- | --- | --- |
| `initialize` | CLI 函数／已有 docstring | 现行 L17。定义体首句为“使用配置的维护连接创建或核对消息资源”。messaging.main 的 CLI 描述由显式字符串提供，函数 docstring 与帮助分开。 |
| `main` | CLI 函数／已有 docstring | 现行 L23。定义体首句为“按明确子命令选择资源初始化或单个事件的授权重送”。messaging.main 的 CLI 描述由显式字符串提供，函数 docstring 与帮助分开。 |
| `recover` | CLI 函数／已有 docstring | 现行 L43。定义体首句为“在临时连接池中提交已获准的单一交接重送，结束时释放连接”。messaging.main 的 CLI 描述由显式字符串提供，函数 docstring 与帮助分开。 |

## [server/src/deermind/entrypoints/maintenance/probe.py](../server/src/deermind/entrypoints/maintenance/probe.py)

| 声明 | 用途或说明位置 | 核对依据 |
| --- | --- | --- |
| `run` | CLI 函数／已有 docstring | 现行 L77。定义体首句为“对目标环境执行限时命名空间检查或共享存储探测”。probe.main 给 argparse 传入模块 __doc__。此行是函数说明，与模块帮助分开核对。 |
| `main` | CLI 函数／已有 docstring | 现行 L93。定义体首句为“解析维护动作，探测失败时记录安全日志并以非零状态退出”。probe.main 给 argparse 传入模块 __doc__。此行是函数说明，与模块帮助分开核对。 |

## [server/src/deermind/entrypoints/maintenance/rebuild.py](../server/src/deermind/entrypoints/maintenance/rebuild.py)

| 声明 | 用途或说明位置 | 核对依据 |
| --- | --- | --- |
| `main` | CLI 函数／已有 docstring | 现行 L64。定义体首句为“按动作检查重建代次及范围，退出状态反映已保存作业结论”。rebuild.main 的 CLI 描述由显式字符串提供，函数 docstring 与帮助分开。 |

## [server/src/deermind/entrypoints/worker/main.py](../server/src/deermind/entrypoints/worker/main.py)

| 声明 | 用途或说明位置 | 核对依据 |
| --- | --- | --- |
| `main` | 普通声明／已有 docstring | 现行 L246。定义体首句为“运行共享 Worker，无法继续时报告错误并退出”。 |

## [server/src/deermind/infrastructure/nats/connection.py](../server/src/deermind/infrastructure/nats/connection.py)

| 声明 | 用途或说明位置 | 核对依据 |
| --- | --- | --- |
| `MessagingSettings` | 启动配置 | 现行 L40。仅有声明上方注释“消息地址、部署名和凭据由环境分别提供，异常中隐藏输入”。entrypoints/worker/main.py L212 将 from_environment 的校验结果传给 connect。维护 initialize 与 API 启动也读取该配置。 |

## [server/src/deermind/product/accounts/auth.py](../server/src/deermind/product/accounts/auth.py)

| 声明 | 用途或说明位置 | 核对依据 |
| --- | --- | --- |
| `digest` | 普通声明／已有 docstring | 现行 L31。定义体首句为“对令牌或限流键取摘要，表中只需按摘要匹配”。 |
| `account_view` | 普通声明／已有 docstring | 现行 L36。定义体首句为“按账号当前使用条件组装页面身份，缺条件时为学生保留缺口”。 |

## [server/src/deermind/product/accounts/auth_facts.py](../server/src/deermind/product/accounts/auth_facts.py)

| 声明 | 用途或说明位置 | 核对依据 |
| --- | --- | --- |
| `AccountSignedIn` | 事件载荷 | 现行 L9。无定义体 docstring 或紧邻声明的普通注释。bootstrap/events.REGISTRATIONS 已登记 AccountSignedIn v1。EventStore 按 payload_model 校验写入，EventReader 按同一注册读取。声明字段含 account_id, session_id。bootstrap/projections.account_rebuilder 将此文件的完整源码字节计入 implementation_digest，本轮按投影重建兼容要求保留。 |
| `AccountSignedOut` | 事件载荷 | 现行 L14。无定义体 docstring 或紧邻声明的普通注释。bootstrap/events.REGISTRATIONS 已登记 AccountSignedOut v1。EventStore 按 payload_model 校验写入，EventReader 按同一注册读取。声明字段含 subject_ref, outcome, reason_code。bootstrap/projections.account_rebuilder 将此文件的完整源码字节计入 implementation_digest，本轮按投影重建兼容要求保留。 |

## [server/src/deermind/product/accounts/facts.py](../server/src/deermind/product/accounts/facts.py)

| 声明 | 用途或说明位置 | 核对依据 |
| --- | --- | --- |
| `validate_account` | 重建摘要输入／保留源码 | 现行 L118。无定义体 docstring 或紧邻声明的普通注释。见 product/accounts/facts.py 中的 validate_account 实现。bootstrap/projections.account_rebuilder 将此文件的完整源码字节计入 implementation_digest，本轮按投影重建兼容要求保留。 |

## [server/src/deermind/product/accounts/manage.py](../server/src/deermind/product/accounts/manage.py)

| 声明 | 用途或说明位置 | 核对依据 |
| --- | --- | --- |
| `AccountManager` | 普通声明／已有 docstring | 现行 L29。定义体首句为“在受控管理员操作中核验账号关系并保存凭据变更和请求收据”。 |

## [server/src/deermind/product/accounts/projections.py](../server/src/deermind/product/accounts/projections.py)

| 声明 | 用途或说明位置 | 核对依据 |
| --- | --- | --- |
| `AccountTable` | 重建摘要输入／保留源码 | 现行 L22。无定义体 docstring 或紧邻声明的普通注释。类中的字段为 name, key, columns, update_columns。bootstrap/projections.account_rebuilder 将此文件的完整源码字节计入 implementation_digest，本轮按投影重建兼容要求保留。 |
| `target_tables` | 重建摘要输入／保留源码 | 现行 L67。无定义体 docstring 或紧邻声明的普通注释。见 product/accounts/projections.py 中的 target_tables 实现。bootstrap/projections.account_rebuilder 将此文件的完整源码字节计入 implementation_digest，本轮按投影重建兼容要求保留。 |

## [server/src/deermind/product/accounts/rebuild.py](../server/src/deermind/product/accounts/rebuild.py)

| 声明 | 用途或说明位置 | 核对依据 |
| --- | --- | --- |
| `AccountRebuildSpec` | 重建摘要输入／保留源码 | 现行 L27。无定义体 docstring 或紧邻声明的普通注释。类中的字段为 implementation_digest。bootstrap/projections.account_rebuilder 将此文件的完整源码字节计入 implementation_digest，本轮按投影重建兼容要求保留。 |

## [server/src/deermind/product/accounts/recovery_facts.py](../server/src/deermind/product/accounts/recovery_facts.py)

| 声明 | 用途或说明位置 | 核对依据 |
| --- | --- | --- |
| `AccountRecovered` | 事件载荷 | 现行 L9。无定义体 docstring 或紧邻声明的普通注释。bootstrap/events.REGISTRATIONS 已登记 AccountRecovered v2。EventStore 按 payload_model 校验写入，EventReader 按同一注册读取。声明字段含 account_id, verification_ref, credential_revision。bootstrap/projections.account_rebuilder 将此文件的完整源码字节计入 implementation_digest，本轮按投影重建兼容要求保留。 |
| `validate_recovery` | 重建摘要输入／保留源码 | 现行 L15。无定义体 docstring 或紧邻声明的普通注释。见 product/accounts/recovery_facts.py 中的 validate_recovery 实现。bootstrap/projections.account_rebuilder 将此文件的完整源码字节计入 implementation_digest，本轮按投影重建兼容要求保留。 |

## [server/src/deermind/product/accounts/transactions.py](../server/src/deermind/product/accounts/transactions.py)

| 声明 | 用途或说明位置 | 核对依据 |
| --- | --- | --- |
| `lock_accounts` | 普通声明／已有 docstring | 现行 L14。定义体首句为“在当前事务中按固定顺序锁定相关账号，供凭据和会话变更共同使用”。 |
| `database_time` | 普通声明／已有 docstring | 现行 L45。定义体首句为“读取数据库时钟，供同一账号操作统一判定时间和有效期”。 |
| `append_account_event` | 普通声明／已有 docstring | 现行 L54。定义体首句为“按账号作用域的当前事件序号追加事实，提交由调用方控制”。 |

## [server/src/deermind/product/accounts/usage.py](../server/src/deermind/product/accounts/usage.py)

| 声明 | 用途或说明位置 | 核对依据 |
| --- | --- | --- |
| `current_conditions` | 普通声明／已有 docstring | 现行 L34。定义体首句为“读取指定学生已保存的条件修订，供确认或查看时复核基线”。 |
| `AccountUsage` | 普通声明／已有 docstring | 现行 L56。定义体首句为“根据当前会话区分学生和代为确认的管理员，在账号事务内保存决定”。 |

## [server/src/deermind/product/accounts/usage_events.py](../server/src/deermind/product/accounts/usage_events.py)

| 声明 | 用途或说明位置 | 核对依据 |
| --- | --- | --- |
| `record` | 重建摘要输入／保留源码 | 现行 L22。无定义体 docstring 或紧邻声明的普通注释。见 product/accounts/usage_events.py 中的 record 实现。bootstrap/projections.account_rebuilder 将此文件的完整源码字节计入 implementation_digest，本轮按投影重建兼容要求保留。 |
| `decode` | 重建摘要输入／保留源码 | 现行 L31。无定义体 docstring 或紧邻声明的普通注释。见 product/accounts/usage_events.py 中的 decode 实现。bootstrap/projections.account_rebuilder 将此文件的完整源码字节计入 implementation_digest，本轮按投影重建兼容要求保留。 |
| `UsageConfirmed` | 事件载荷 | 现行 L39。无定义体 docstring 或紧邻声明的普通注释。bootstrap/events.REGISTRATIONS 已登记 UsageConfirmationRecorded v2。EventStore 按 payload_model 校验写入，EventReader 按同一注册读取。声明字段含 student_id, confirmation_ref, usage_conditions_ref, notice_text。bootstrap/projections.account_rebuilder 将此文件的完整源码字节计入 implementation_digest，本轮按投影重建兼容要求保留。 |
| `validate_usage` | 重建摘要输入／保留源码 | 现行 L46。无定义体 docstring 或紧邻声明的普通注释。见 product/accounts/usage_events.py 中的 validate_usage 实现。bootstrap/projections.account_rebuilder 将此文件的完整源码字节计入 implementation_digest，本轮按投影重建兼容要求保留。 |

## [server/src/deermind/product/accounts/usage_facts.py](../server/src/deermind/product/accounts/usage_facts.py)

| 声明 | 用途或说明位置 | 核对依据 |
| --- | --- | --- |
| `UsageIssue` | 嵌套数据模型 | 现行 L13。无定义体 docstring 或紧邻声明的普通注释。运行时 model_fields 确认 product.accounts.usage_facts.ConditionsFact.reasons 的类型包含此模型。product/accounts/conditions.py L41 derive_conditions 使用该类（构造）。声明字段含 code, path, message。bootstrap/projections.account_rebuilder 将此文件的完整源码字节计入 implementation_digest，本轮按投影重建兼容要求保留。 |
| `GuardianFact` | 事实记录 | 现行 L19。无定义体 docstring 或紧邻声明的普通注释。bootstrap/events.REGISTRATIONS 已登记 TrialAccountSaved v1 / product.guardian_records v1、UsageConfirmationRecorded v2 / product.guardian_records v1。EventReader 按记录类型和版本选择 record_models 解析正文。声明字段含 guardian_id, verified_identity_ref, display_name, created_at。bootstrap/projections.account_rebuilder 将此文件的完整源码字节计入 implementation_digest，本轮按投影重建兼容要求保留。 |
| `RelationFact` | 事实记录 | 现行 L26。无定义体 docstring 或紧邻声明的普通注释。bootstrap/events.REGISTRATIONS 已登记 TrialAccountSaved v1 / product.student_guardian_relations v1、UsageConfirmationRecorded v2 / product.student_guardian_relations v1。EventReader 按记录类型和版本选择 record_models 解析正文。声明字段含 relation_id, student_id, guardian_id, revision。bootstrap/projections.account_rebuilder 将此文件的完整源码字节计入 implementation_digest，本轮按投影重建兼容要求保留。 |
| `ConfirmationFact` | 事实记录 | 现行 L38。无定义体 docstring 或紧邻声明的普通注释。bootstrap/events.REGISTRATIONS 已登记 TrialAccountSaved v1 / product.usage_confirmations v1、UsageConfirmationRecorded v2 / product.usage_confirmations v1。EventReader 按记录类型和版本选择 record_models 解析正文。声明字段含 confirmation_id, student_id, kind, notice_ref。bootstrap/projections.account_rebuilder 将此文件的完整源码字节计入 implementation_digest，本轮按投影重建兼容要求保留。 |
| `ConditionsFact` | 事实记录 | 现行 L50。无定义体 docstring 或紧邻声明的普通注释。bootstrap/events.REGISTRATIONS 已登记 TrialAccountSaved v1 / product.usage_conditions v1、UsageConfirmationRecorded v2 / product.usage_conditions v1。EventReader 按记录类型和版本选择 record_models 解析正文。声明字段含 student_id, revision, confirmation_refs, eligibility。bootstrap/projections.account_rebuilder 将此文件的完整源码字节计入 implementation_digest，本轮按投影重建兼容要求保留。 |

## [server/src/deermind/product/learning/book_chapters.py](../server/src/deermind/product/learning/book_chapters.py)

| 声明 | 用途或说明位置 | 核对依据 |
| --- | --- | --- |
| `association` | 普通声明／已有 docstring | 现行 L15。定义体首句为“从提炼版、章节和任务版本派生固定的章节关联编号”。 |
| `published` | 普通声明／已有 docstring | 现行 L26。定义体首句为“读取属于所选教材且已绑定内容树的发布提炼版，否则拒绝作为章节依据”。 |
| `chapters` | 普通声明／已有 docstring | 现行 L34。定义体首句为“从已发布提炼版绑定的内容树组装章节、原页和任务关联”。 |

## [server/src/deermind/product/learning/catalog.py](../server/src/deermind/product/learning/catalog.py)

| 声明 | 用途或说明位置 | 核对依据 |
| --- | --- | --- |
| `validate` | 普通声明／已有 docstring | 现行 L34。定义体首句为“按记录类型选择身份字段，核对目录记录编号与事件作用域一致”。 |
| `check_guides` | 普通声明／已有 docstring | 现行 L245。定义体首句为“在保存目标的事务内核对所选指引仍为同一已发布版本，并将共享锁持有到提交”。 |

## [server/src/deermind/product/learning/course_applications.py](../server/src/deermind/product/learning/course_applications.py)

| 声明 | 用途或说明位置 | 核对依据 |
| --- | --- | --- |
| `normalized_basis` | 普通声明／已有 docstring | 现行 L31。定义体首句为“只保留影响目标评价的课程依据，并规范化顺序供等价性比较”。 |
| `CourseApplications` | 普通声明／已有 docstring | 现行 L94。定义体首句为“核对已保存的课程检查结果，复用相同依据并发布课程的新采用版本”。 |

## [server/src/deermind/product/learning/course_checks.py](../server/src/deermind/product/learning/course_checks.py)

| 声明 | 用途或说明位置 | 核对依据 |
| --- | --- | --- |
| `view` | 普通声明／已有 docstring | 现行 L41。定义体首句为“从已保存的检查行还原结果，保留检查时的阻断项和基线”。 |
| `CourseChecks` | 普通声明／已有 docstring | 现行 L57。定义体首句为“读取应用基线和教材输入，为确认发布固定所见的课程检查结果”。 |

## [server/src/deermind/product/learning/course_facts.py](../server/src/deermind/product/learning/course_facts.py)

| 声明 | 用途或说明位置 | 核对依据 |
| --- | --- | --- |
| `CheckRow` | 事实记录 | 现行 L39。仅有声明上方注释“检查行保存准备时的完整输入和结果；发布阶段按其身份重新核对基线”。bootstrap/events.REGISTRATIONS 已登记 ApplicationChecked v1 / product.application_check v1。EventReader 按记录类型和版本选择 record_models 解析正文。 |
| `BasisRow` | 事实记录 | 现行 L51。仅有声明上方注释“规范化目标依据独立于应用版号，相同内容可被多个采用记录引用”。bootstrap/events.REGISTRATIONS 已登记 CourseApplied v1 / product.target_basis v1。EventReader 按记录类型和版本选择 record_models 解析正文。 |
| `CourseRow` | 事实记录 | 现行 L60。无定义体 docstring 或紧邻声明的普通注释。bootstrap/events.REGISTRATIONS 已登记 CourseApplied v1 / product.course_application v1。EventReader 按记录类型和版本选择 record_models 解析正文。声明字段含 application_id, textbook_id, target_id, previous_application_id。 |
| `SpaceHead` | 事实记录 | 现行 L72。无定义体 docstring 或紧邻声明的普通注释。bootstrap/events.REGISTRATIONS 已登记 LearningSpaceAdoptionChanged v1 / product.learning_space v1、LearningSpaceCreated v1 / product.learning_space v1。EventReader 按记录类型和版本选择 record_models 解析正文。声明字段含 space_id, student_id, textbook_id, target_id。 |
| `AdoptionRow` | 事实记录 | 现行 L82。仅有声明上方注释“空间进入后依据该记录定位课程和目标的固定版本”。bootstrap/events.REGISTRATIONS 已登记 LearningSpaceAdoptionChanged v1 / product.space_adoption v1、LearningSpaceCreated v1 / product.space_adoption v1。EventReader 按记录类型和版本选择 record_models 解析正文。 |
| `ApplicationChecked` | 事件载荷 | 现行 L95。无定义体 docstring 或紧邻声明的普通注释。bootstrap/events.REGISTRATIONS 已登记 ApplicationChecked v1。EventStore 按 payload_model 校验写入，EventReader 按同一注册读取。声明字段含 check_ref, textbook_id, target_ref, check_status。 |
| `CourseApplied` | 事件载荷 | 现行 L103。无定义体 docstring 或紧邻声明的普通注释。bootstrap/events.REGISTRATIONS 已登记 CourseApplied v1。EventStore 按 payload_model 校验写入，EventReader 按同一注册读取。声明字段含 application_ref, previous_application_ref, check_ref, textbook_id。 |
| `LearningSpaceCreated` | 事件载荷 | 现行 L112。无定义体 docstring 或紧邻声明的普通注释。bootstrap/events.REGISTRATIONS 已登记 LearningSpaceCreated v1。EventStore 按 payload_model 校验写入，EventReader 按同一注册读取。声明字段含 student_id, textbook_id, target_id, adoption_ref。 |
| `LearningSpaceAdoptionChanged` | 事件载荷 | 现行 L120。仅有声明上方注释“旧采用变更事件仍可回放，其空间绑定来自事件所存的采用记录”。bootstrap/events.REGISTRATIONS 已登记 LearningSpaceAdoptionChanged v1。EventStore 按 payload_model 校验写入，EventReader 按同一注册读取。 |
| `LearningTargetApplied` | 事件载荷 | 现行 L128。无定义体 docstring 或紧邻声明的普通注释。bootstrap/events.REGISTRATIONS 已登记 LearningTargetApplied v1。EventStore 按 payload_model 校验写入，EventReader 按同一注册读取。声明字段含 adoption_ref, application_ref, target_basis_ref, previous_target_basis_ref。 |
| `LearningSpaceEntered` | 事件载荷 | 现行 L137。无定义体 docstring 或紧邻声明的普通注释。bootstrap/events.REGISTRATIONS 已登记 LearningSpaceEntered v1。EventStore 按 payload_model 校验写入，EventReader 按同一注册读取。声明字段含 adoption_ref, application_ref, target_basis_ref, request_ref。 |
| `validate` | 普通声明／已有 docstring | 现行 L155。定义体首句为“依事件类型核对允许的记录组合、采用身份及事件归属”。 |
| `ref` | 普通声明／已有 docstring | 现行 L189。定义体首句为“构造 Product 业务引用，只有需要固定修订的记录才带修订号”。 |
| `record` | 普通声明／已有 docstring | 现行 L194。定义体首句为“将完整快照编码为内联事实记录，投影时按表类型解码”。 |
| `event` | 普通声明／已有 docstring | 现行 L204。定义体首句为“在指定业务作用域准备课程事件，由调用方统一提交同批事实”。 |
| `project` | 普通声明／已有 docstring | 现行 L219。定义体首句为“按同批外键依赖应用课程事实，进入事件只更新空间最近进入时间”。 |

## [server/src/deermind/product/learning/course_spaces.py](../server/src/deermind/product/learning/course_spaces.py)

| 声明 | 用途或说明位置 | 核对依据 |
| --- | --- | --- |
| `CourseSpaces` | 普通声明／已有 docstring | 现行 L53。定义体首句为“用学生和课程定位学习空间，按其采用记录提供工作区和章节视图”。 |

## [server/src/deermind/product/learning/readiness.py](../server/src/deermind/product/learning/readiness.py)

| 声明 | 用途或说明位置 | 核对依据 |
| --- | --- | --- |
| `issue` | 普通声明／已有 docstring | 现行 L26。定义体首句为“将课程检查缺口定位到具体字段，供调用方汇总各用途的就绪情况”。 |
| `prepare_course` | 普通声明／已有 docstring | 现行 L35。定义体首句为“按章节用途、目标方法和活动配置组装课程快照，并单列阻断发布的问题”。 |

## [server/src/deermind/product/learning/requirements.py](../server/src/deermind/product/learning/requirements.py)

| 声明 | 用途或说明位置 | 核对依据 |
| --- | --- | --- |
| `prepare_item` | 普通声明／已有 docstring | 现行 L101。定义体首句为“针对固定 Claim 和章节校验目标项的方法与条件，返回规范化条目及可保留的缺口”。 |

## [server/src/deermind/product/learning/space_audit.py](../server/src/deermind/product/learning/space_audit.py)

| 声明 | 用途或说明位置 | 核对依据 |
| --- | --- | --- |
| `event_detail` | 普通声明／已有 docstring | 现行 L11。定义体首句为“只展开该空间内事件的公开元数据及允许回读的业务正文片段”。 |

## [server/src/deermind/product/learning/target_facts.py](../server/src/deermind/product/learning/target_facts.py)

| 声明 | 用途或说明位置 | 核对依据 |
| --- | --- | --- |
| `TargetHead` | 事实记录 | 现行 L29。仅有声明上方注释“头记录定位当前修订；下方版本记录保存该修订引用的教材、Claim 及章节依据”。bootstrap/events.REGISTRATIONS 已登记 LearningTargetSaved v1 / product.learning_target v1。EventReader 按记录类型和版本选择 record_models 解析正文。 |
| `TargetVersion` | 事实记录 | 现行 L37。无定义体 docstring 或紧邻声明的普通注释。bootstrap/events.REGISTRATIONS 已登记 LearningTargetSaved v1 / product.learning_target_version v1。EventReader 按记录类型和版本选择 record_models 解析正文。声明字段含 textbook_id, domain_id, activity_guides, extraction_id。 |
| `LearningTargetSaved` | 事件载荷 | 现行 L71。无定义体 docstring 或紧邻声明的普通注释。bootstrap/events.REGISTRATIONS 已登记 LearningTargetSaved v1。EventStore 按 payload_model 校验写入，EventReader 按同一注册读取。声明字段含 target_ref, previous_target_ref, textbook_id, request_ref。 |
| `validate` | 普通声明／已有 docstring | 现行 L78。定义体首句为“要求目标头和版本快照属于同一目标、教材与修订”。 |
| `project` | 普通声明／已有 docstring | 现行 L124。定义体首句为“依目标事件更新头指针并保存固定版本，已投影事件可重放”。 |

## [server/src/deermind/product/learning/targets.py](../server/src/deermind/product/learning/targets.py)

| 声明 | 用途或说明位置 | 核对依据 |
| --- | --- | --- |
| `TargetDefinitions` | 普通声明／已有 docstring | 现行 L48。定义体首句为“将教材范围、Claim 修订和方法要求固定在每个目标版本上”。 |

## [server/src/deermind/product/materials/adoption.py](../server/src/deermind/product/materials/adoption.py)

| 声明 | 用途或说明位置 | 核对依据 |
| --- | --- | --- |
| `MaterialAdoptions` | 普通声明／已有 docstring | 现行 L56。定义体首句为“按管理员决定提交或拒绝候选批次，校验其基线和所影响的原页”。 |

## [server/src/deermind/product/materials/adoption_facts.py](../server/src/deermind/product/materials/adoption_facts.py)

| 声明 | 用途或说明位置 | 核对依据 |
| --- | --- | --- |
| `MaterialDecision` | 事实记录 | 现行 L32。仅有声明上方注释“决定保留批次、受影响来源和前后引用，拒绝决定不产生采用后的章节索引”。bootstrap/events.REGISTRATIONS 已登记 MaterialCandidateDeclined v1 / product.material_adoption v1、MaterialCandidatesAdopted v1 / product.material_adoption v1。EventReader 按记录类型和版本选择 record_models 解析正文。 |
| `MaterialChapter` | 事实记录 | 现行 L45。无定义体 docstring 或紧邻声明的普通注释。bootstrap/events.REGISTRATIONS 已登记 MaterialCandidateDeclined v1 / product.material_chapter v1、MaterialCandidatesAdopted v1 / product.material_chapter v1。EventReader 按记录类型和版本选择 record_models 解析正文。声明字段含 chapter_id, textbook_id, parent_id, title。 |
| `MaterialAdopted` | 事件载荷 | 现行 L57。无定义体 docstring 或紧邻声明的普通注释。bootstrap/events.REGISTRATIONS 已登记 MaterialCandidatesAdopted v1。EventStore 按 payload_model 校验写入，EventReader 按同一注册读取。声明字段含 import_id, adoption_ref, adopted_refs, replaced_refs。 |
| `MaterialDeclined` | 事件载荷 | 现行 L65。无定义体 docstring 或紧邻声明的普通注释。bootstrap/events.REGISTRATIONS 已登记 MaterialCandidateDeclined v1。EventStore 按 payload_model 校验写入，EventReader 按同一注册读取。声明字段含 import_id, batch_ref, decision_ref, request_ref。 |
| `validate` | 普通声明／已有 docstring | 现行 L72。定义体首句为“核对采用或拒绝的记录矩阵，拒绝批次不允许产生采用后的章节索引”。 |

## [server/src/deermind/product/materials/assistant.py](../server/src/deermind/product/materials/assistant.py)

| 声明 | 用途或说明位置 | 核对依据 |
| --- | --- | --- |
| `turn_ref` | 普通声明／已有 docstring | 现行 L54。定义体首句为“生成教材轮次的业务引用，避免与执行编号或候选批次编号混淆”。 |
| `MaterialAssistant` | 普通声明／已有 docstring | 现行 L75。定义体首句为“受理管理员的教材消息，协调读取范围、候选版本和每次执行的收尾”。 |

## [server/src/deermind/product/materials/assistant_facts.py](../server/src/deermind/product/materials/assistant_facts.py)

| 声明 | 用途或说明位置 | 核对依据 |
| --- | --- | --- |
| `TurnFact` | 事实记录 | 现行 L34。仅有声明上方注释“正式轮次按原请求记录执行、输入和结果，供恢复或查询”。bootstrap/events.REGISTRATIONS 已登记 MaterialAssistantMessageReceived v1 / product.material_turn v1、MaterialAssistantTurnFinished v1 / product.material_turn v1 等3种用途。EventReader 按记录类型和版本选择 record_models 解析正文。 |
| `CandidateBatchFact` | 事实记录 | 现行 L49。仅有声明上方注释“批次持有取材范围与决定状态，每个候选另存其固定来源和父级引用”。bootstrap/events.REGISTRATIONS 已登记 MaterialAssistantMessageReceived v1 / product.material_candidate_batch v1、MaterialAssistantTurnFinished v1 / product.material_candidate_batch v1 等5种用途。EventReader 按记录类型和版本选择 record_models 解析正文。 |
| `CandidateFact` | 事实记录 | 现行 L63。无定义体 docstring 或紧邻声明的普通注释。bootstrap/events.REGISTRATIONS 已登记 MaterialAssistantMessageReceived v1 / product.material_candidate v1、MaterialAssistantTurnFinished v1 / product.material_candidate v1 等3种用途。EventReader 按记录类型和版本选择 record_models 解析正文。声明字段含 candidate_id, candidate_revision, batch_id, import_id。 |
| `AssistantMessageReceived` | 事件载荷 | 现行 L78。无定义体 docstring 或紧邻声明的普通注释。bootstrap/events.REGISTRATIONS 已登记 MaterialAssistantMessageReceived v1。EventStore 按 payload_model 校验写入，EventReader 按同一注册读取。声明字段含 import_id, request_ref, message_ref。 |
| `CandidatePrepared` | 事件载荷 | 现行 L84。无定义体 docstring 或紧邻声明的普通注释。bootstrap/events.REGISTRATIONS 已登记 MaterialCandidatePrepared v1。EventStore 按 payload_model 校验写入，EventReader 按同一注册读取。声明字段含 import_id, request_ref, batch_ref。 |
| `TurnFinished` | 事件载荷 | 现行 L90。无定义体 docstring 或紧邻声明的普通注释。bootstrap/events.REGISTRATIONS 已登记 MaterialAssistantTurnFinished v1。EventStore 按 payload_model 校验写入，EventReader 按同一注册读取。声明字段含 import_id, request_ref, message_ref, reply_ref。 |

## [server/src/deermind/product/materials/chapter_associations.py](../server/src/deermind/product/materials/chapter_associations.py)

| 声明 | 用途或说明位置 | 核对依据 |
| --- | --- | --- |
| `AssociationFact` | 事实记录 | 现行 L44。仅有声明上方注释“关联修订固定任务和所选方法；移除后保留身份供追溯”。bootstrap/events.REGISTRATIONS 已登记 ChapterAssociationSaved v1 / product.chapter_association v1。EventReader 按记录类型和版本选择 record_models 解析正文。 |
| `ChapterChanged` | 事件载荷 | 现行 L71。无定义体 docstring 或紧邻声明的普通注释。bootstrap/events.REGISTRATIONS 已登记 ChapterAssociationSaved v1。EventStore 按 payload_model 校验写入，EventReader 按同一注册读取。声明字段含 textbook_id, chapter_id, result。 |
| `ChapterAssociations` | 普通声明／已有 docstring | 现行 L99。定义体首句为“维护教材章节采用的任务和方法，交由 Domain 验证相应的固定定义”。 |

## [server/src/deermind/product/materials/content_tree.py](../server/src/deermind/product/materials/content_tree.py)

| 声明 | 用途或说明位置 | 核对依据 |
| --- | --- | --- |
| `validate_tree` | 普通声明／已有 docstring | 现行 L8。定义体首句为“树须覆盖全部原页，节点按同级顺序定位，父节点须覆盖每个子节点的页”。 |

## [server/src/deermind/product/materials/deletion.py](../server/src/deermind/product/materials/deletion.py)

| 声明 | 用途或说明位置 | 核对依据 |
| --- | --- | --- |
| `MaterialDeleted` | 事件载荷 | 现行 L39。无定义体 docstring 或紧邻声明的普通注释。bootstrap/events.REGISTRATIONS 已登记 MaterialImportDeleted v1。EventStore 按 payload_model 校验写入，EventReader 按同一注册读取。声明字段含 import_id, deletion_receipt_ref, invalidated_source_refs, affected_submission_refs。 |
| `MaterialDeletion` | 普通声明／已有 docstring | 现行 L68。定义体首句为“按确认范围关闭教材导入或解除原件关联，处理已有业务引用和执行占用”。 |

## [server/src/deermind/product/materials/edition_facts.py](../server/src/deermind/product/materials/edition_facts.py)

| 声明 | 用途或说明位置 | 核对依据 |
| --- | --- | --- |
| `validate` | 普通声明／已有 docstring | 现行 L22。定义体首句为“核对唯一版本记录与教材作用域及版本对象编号一致”。 |
| `project` | 普通声明／已有 docstring | 现行 L39。定义体首句为“按投影收据将完整版本写入快照和教材节点”。 |
| `write_snapshot` | 普通声明／已有 docstring | 现行 L50。定义体首句为“以该版全量内容替换快照，节点替换仅适用于内容树”。 |

## [server/src/deermind/product/materials/edition_proposals.py](../server/src/deermind/product/materials/edition_proposals.py)

| 声明 | 用途或说明位置 | 核对依据 |
| --- | --- | --- |
| `OutlineItem` | 模型输出或工具合同 | 现行 L18。仅有声明上方注释“模型用局部键及输入中的页序号指代内容，正式节点身份由程序生成”。实际生成 模型输出 book_outline → OutlineBatch 时收集到该模型类。修改类 docstring 可能改变 schema 或模型所见说明。 |
| `OutlineBatch` | 模型输出或工具合同 | 现行 L29。仅有声明上方注释“同批修正允许移除已有节点或更新印刷页标，根和实际原件页由程序掌管”。实际生成 模型输出 book_outline → OutlineBatch 时收集到该模型类。修改类 docstring 可能改变 schema 或模型所见说明。 |
| `TeachingModelBatch` | 模型输出或工具合同 | 现行 L35。无定义体 docstring 或紧邻声明的普通注释。实际生成 模型输出 book_teaching → TeachingModelBatch 时收集到该模型类。修改类 docstring 可能改变 schema 或模型所见说明。 |
| `assemble` | 普通声明／已有 docstring | 现行 L39。定义体首句为“将多批提案的局部键合并到同一内容树并校验实际原页覆盖，支持修订已有树”。 |

## [server/src/deermind/product/materials/editions.py](../server/src/deermind/product/materials/editions.py)

| 声明 | 用途或说明位置 | 核对依据 |
| --- | --- | --- |
| `pages_of` | 普通声明／已有 docstring | 现行 L39。定义体首句为“按原件登记顺序展开该教材的物理页和印刷页标”。 |
| `read_edition` | 普通声明／已有 docstring | 现行 L62。定义体首句为“从指定教材回读未丢弃的版本，给定页码身份时仅展开覆盖该页的节点”。 |
| `MaterialEditions` | 普通声明／已有 docstring | 现行 L115。定义体首句为“按教材读写内容树与提炼版，已发布内容通过复制建立下一份草稿”。 |
| `new_draft` | 普通声明／已有 docstring | 现行 L393。定义体首句为“在调用方的教材写事务中从模板创建独立的新草稿和版号”。 |

## [server/src/deermind/product/materials/facts.py](../server/src/deermind/product/materials/facts.py)

| 声明 | 用途或说明位置 | 核对依据 |
| --- | --- | --- |
| `MaterialImportFact` | 事实记录 | 现行 L29。无定义体 docstring 或紧邻声明的普通注释。bootstrap/events.REGISTRATIONS 已登记 MaterialAssistantMessageReceived v1 / product.material_import v1、MaterialAssistantTurnFinished v1 / product.material_import v1 等8种用途。EventReader 按记录类型和版本选择 record_models 解析正文。声明字段含 import_id, textbook_id, status, revision。 |
| `SourcePage` | 嵌套数据模型 | 现行 L41。仅有声明上方注释“原件内的物理页和教材印刷页标分别保存，回查按登记的来源编号定位”。运行时 model_fields 确认 product.materials.facts.MaterialSourceFact.pages 的类型包含此模型。product/materials/receiving.py L496 MaterialReceiving._sources 使用该类（构造）。 |
| `MaterialSourceFact` | 事实记录 | 现行 L48。无定义体 docstring 或紧邻声明的普通注释。bootstrap/events.REGISTRATIONS 已登记 MaterialReceived v1 / product.material_source v1。EventReader 按记录类型和版本选择 record_models 解析正文。声明字段含 source_id, import_id, file_id, original_name。 |
| `MaterialReceived` | 事件载荷 | 现行 L63。无定义体 docstring 或紧邻声明的普通注释。bootstrap/events.REGISTRATIONS 已登记 MaterialReceived v1。EventStore 按 payload_model 校验写入，EventReader 按同一注册读取。声明字段含 import_id, textbook_id, source_refs, source_revision。 |
| `record` | 普通声明／已有 docstring | 现行 L71。定义体首句为“将教材业务快照编码为有类型及版本的内联事件记录”。 |
| `validate` | 普通声明／已有 docstring | 现行 L81。定义体首句为“核对收件事件中的导入、教材和原件记录与所属作用域一致”。 |
| `OriginalsRemoved` | 事件载荷 | 现行 L184。仅有声明上方注释“只解除此导入关联的原件并推进来源修订，教材登记仍可继续使用”。bootstrap/events.REGISTRATIONS 已登记 MaterialOriginalsRemoved v1。EventStore 按 payload_model 校验写入，EventReader 按同一注册读取。 |
| `validate_removal` | 普通声明／已有 docstring | 现行 L189。定义体首句为“核对原件移除事件与导入修订，避免删除范围与记录错配”。 |
| `project_removal` | 普通声明／已有 docstring | 现行 L219。定义体首句为“按原件移除事实更新来源投影及导入修订”。 |

## [server/src/deermind/product/materials/focused_revision.py](../server/src/deermind/product/materials/focused_revision.py)

| 声明 | 用途或说明位置 | 核对依据 |
| --- | --- | --- |
| `revise_item` | 普通声明／已有 docstring | 现行 L14。定义体首句为“将单项修改拼回已有章节和父题关系，待审批次还须保留其余候选及来源”。 |

## [server/src/deermind/product/materials/intake.py](../server/src/deermind/product/materials/intake.py)

| 声明 | 用途或说明位置 | 核对依据 |
| --- | --- | --- |
| `MaterialIntake` | 普通声明／已有 docstring | 现行 L37。定义体首句为“把管理员选择的已采用候选送往 Domain，按原触发事件更新提交状态”。 |

## [server/src/deermind/product/materials/intake_facts.py](../server/src/deermind/product/materials/intake_facts.py)

| 声明 | 用途或说明位置 | 核对依据 |
| --- | --- | --- |
| `SubmissionFact` | 事实记录 | 现行 L31。仅有声明上方注释“教材提交记录保存采用引用与父题绑定，领域受理结果沿原触发事件回写”。bootstrap/events.REGISTRATIONS 已登记 DomainIntakeRequested v1 / product.material_intake_submission v1、MaterialIntakeStatusUpdated v1 / product.material_intake_submission v1。EventReader 按记录类型和版本选择 record_models 解析正文。 |
| `IntakeStatusUpdated` | 事件载荷 | 现行 L45。无定义体 docstring 或紧邻声明的普通注释。bootstrap/events.REGISTRATIONS 已登记 MaterialIntakeStatusUpdated v1。EventStore 按 payload_model 校验写入，EventReader 按同一注册读取。声明字段含 submission_id, domain_event_id, domain_receipt_ref, outcome。 |
| `validate` | 普通声明／已有 docstring | 现行 L52。定义体首句为“校验提交及其状态事件所引用的固定候选、父题与原触发”。 |
| `project` | 普通声明／已有 docstring | 现行 L82。定义体首句为“按提交的事实快照更新教材侧的领域受理状态”。 |

## [server/src/deermind/product/materials/proposals.py](../server/src/deermind/product/materials/proposals.py)

| 声明 | 用途或说明位置 | 核对依据 |
| --- | --- | --- |
| `OriginalCoverage` | 模型输出或工具合同 | 现行 L13。仅有声明上方注释“逐原件登记本轮实际提供页的处理情况，绑定候选前须与输入清单对应”。实际生成 模型输出 material_extraction → MaterialProposal 时收集到该模型类。修改类 docstring 可能改变 schema 或模型所见说明。 |
| `ProposedChapter` | 模型输出或工具合同 | 现行 L19。无定义体 docstring 或紧邻声明的普通注释。实际生成 模型输出 material_extraction → MaterialProposal 时收集到该模型类。修改类 docstring 可能改变 schema 或模型所见说明。 |
| `ProposedContent` | 模型输出或工具合同 | 现行 L29。仅有声明上方注释“局部章节和父题键只在本批解释，绑定时再解析为正式引用”。实际生成 模型输出 material_extraction → MaterialProposal 时收集到该模型类。修改类 docstring 可能改变 schema 或模型所见说明。 |
| `MaterialProposal` | 模型输出或工具合同 | 现行 L60。无定义体 docstring 或紧邻声明的普通注释。实际生成 模型输出 material_extraction → MaterialProposal 时收集到该模型类。修改类 docstring 可能改变 schema 或模型所见说明。 |

## [server/src/deermind/product/materials/receiving.py](../server/src/deermind/product/materials/receiving.py)

| 声明 | 用途或说明位置 | 核对依据 |
| --- | --- | --- |
| `import_ref` | 普通声明／已有 docstring | 现行 L70。定义体首句为“用导入编号标识教材接收范围，教材和各个原件另有身份”。 |
| `cursor_position` | 普通声明／已有 docstring | 现行 L75。定义体首句为“核对游标绑定的查询范围，从中恢复上页最后一个对象身份”。 |
| `require_empty_domain` | 普通声明／已有 docstring | 现行 L89。定义体首句为“检查领域是否仍被有效课程或教材占用，供删除领域前核对”。 |
| `MaterialReceiving` | 普通声明／已有 docstring | 现行 L107。定义体首句为“登记管理员核验过的教材原件，并按所属导入提供回执、原件和元数据”。 |

## [server/src/deermind/product/materials/teaching_copy.py](../server/src/deermind/product/materials/teaching_copy.py)

| 声明 | 用途或说明位置 | 核对依据 |
| --- | --- | --- |
| `local_key` | 普通声明／已有 docstring | 现行 L15。定义体首句为“按旧版对象类别和名称生成可重复的局部键，重建草稿依赖可据此互引”。 |
| `copy_legacy` | 普通声明／已有 docstring | 现行 L20。定义体首句为“按旧任务的直接知识和先导依赖重建教学图，用稳定局部编号连接新草稿”。 |

## [server/src/deermind/product/materials/teaching_model.py](../server/src/deermind/product/materials/teaching_model.py)

| 声明 | 用途或说明位置 | 核对依据 |
| --- | --- | --- |
| `invalid` | 普通声明／已有 docstring | 现行 L24。定义体首句为“将教学图或内容校验失败映射为可展示的编辑错误”。 |
| `validate_model` | 普通声明／已有 docstring | 现行 L29。定义体首句为“核对原文归属和知识任务配对，返回先导任务在前的发布顺序”。 |
| `published_task_id` | 普通声明／已有 docstring | 现行 L77。定义体首句为“在提炼版本的命名空间内由草稿局部键派生任务身份”。 |
| `published_method_id` | 普通声明／已有 docstring | 现行 L82。定义体首句为“在所属任务的命名空间内由方法局部键派生正式身份”。 |
| `build_teaching` | 普通声明／已有 docstring | 现行 L87。定义体首句为“返回章节目录、待发布的领域成员及固定检验路径，供教材发布事务写入”。 |

## [server/src/deermind/product/persistence/receipts.py](../server/src/deermind/product/persistence/receipts.py)

| 声明 | 用途或说明位置 | 核对依据 |
| --- | --- | --- |
| `Receipt` | 普通声明／仅有上方注释 | 现行 L19。仅有声明上方注释“首次取得收据时尚无结果，已落定的拒绝则携带原错误以便重放”。 |

## [server/src/deermind/product/public/auth_config.py](../server/src/deermind/product/public/auth_config.py)

| 声明 | 用途或说明位置 | 核对依据 |
| --- | --- | --- |
| `AuthConfig` | 普通声明／已有 docstring | 现行 L10。定义体首句为“限定浏览器登录来源、回环 HTTP 例外及可采信转发信息的代理”。 |

## [server/src/deermind/product/public/authentication.py](../server/src/deermind/product/public/authentication.py)

| 声明 | 用途或说明位置 | 核对依据 |
| --- | --- | --- |
| `AccountView` | 公开 Schema 合同 | 现行 L35。仅有声明上方注释“会话对外只返回账号与使用缺口，登录秘密通过 Cookie 传递”。实际生成 OpenAPI 时收集到该模型类。修改类 docstring 可能改变 schema 或模型所见说明。 |
| `SignInResponse` | 公开 Schema 合同 | 现行 L42。无定义体 docstring 或紧邻声明的普通注释。实际生成 OpenAPI 时收集到该模型类。修改类 docstring 可能改变 schema 或模型所见说明。 |
| `SignOutResponse` | 公开 Schema 合同 | 现行 L57。无定义体 docstring 或紧邻声明的普通注释。实际生成 OpenAPI 时收集到该模型类。修改类 docstring 可能改变 schema 或模型所见说明。 |
| `LoginResult` | 普通声明／已有 docstring | 现行 L66。定义体首句为“供入口拆分会话响应与 Cookie 令牌；令牌不进入对象的调试表示”。 |

## [server/src/deermind/product/public/catalog.py](../server/src/deermind/product/public/catalog.py)

| 声明 | 用途或说明位置 | 核对依据 |
| --- | --- | --- |
| `CourseRecord` | 事实记录 | 现行 L12。无定义体 docstring 或紧邻声明的普通注释。bootstrap/events.REGISTRATIONS 已登记 CourseDefinitionSaved v1 / product.course v1。EventReader 按记录类型和版本选择 record_models 解析正文。声明字段含 course_id, domain_id, name, deleted。 |
| `CourseRow` | 公开 Schema 合同 | 现行 L19。无定义体 docstring 或紧邻声明的普通注释。实际生成 OpenAPI 时收集到该模型类。修改类 docstring 可能改变 schema 或模型所见说明。 |
| `SaveCourse` | 公开 Schema 合同 | 现行 L24。无定义体 docstring 或紧邻声明的普通注释。实际生成 OpenAPI 时收集到该模型类。修改类 docstring 可能改变 schema 或模型所见说明。 |
| `ActivityGuide` | 公开 Schema 合同 | 现行 L32。仅有声明上方注释“family 标识同一指引的版本系列，每个已发布版本有自己的 id，目标引用具体版本”。实际生成 OpenAPI 时收集到该模型类。修改类 docstring 可能改变 schema 或模型所见说明。 |
| `SaveGuide` | 公开 Schema 合同 | 现行 L43。仅有声明上方注释“expected_event 属于编辑基线，用于识别基于过期版本的写入”。实际生成 OpenAPI 时收集到该模型类。修改类 docstring 可能改变 schema 或模型所见说明。 |
| `GuideRow` | 公开 Schema 合同 | 现行 L48。无定义体 docstring 或紧邻声明的普通注释。实际生成 OpenAPI 时收集到该模型类。修改类 docstring 可能改变 schema 或模型所见说明。 |

## [server/src/deermind/product/public/chapter_associations.py](../server/src/deermind/product/public/chapter_associations.py)

| 声明 | 用途或说明位置 | 核对依据 |
| --- | --- | --- |
| `ChapterAssociationCommand` | 公开 Schema 合同 | 现行 L17。仅有声明上方注释“新增时由服务端分配身份，更新或移除须带回所见关联及其修订”。实际生成 OpenAPI 时收集到该模型类。修改类 docstring 可能改变 schema 或模型所见说明。 |
| `ChapterAssociationView` | 公开 Schema 合同 | 现行 L26。无定义体 docstring 或紧邻声明的普通注释。实际生成 OpenAPI 时收集到该模型类。修改类 docstring 可能改变 schema 或模型所见说明。 |
| `ChapterAssociationResult` | 公开 Schema 合同 | 现行 L33。无定义体 docstring 或紧邻声明的普通注释。实际生成 OpenAPI 时收集到该模型类。修改类 docstring 可能改变 schema 或模型所见说明。 |
| `ChapterAssociationReceipt` | 公开 Schema 合同 | 现行 L37。无定义体 docstring 或紧邻声明的普通注释。实际生成 OpenAPI 时收集到该模型类。修改类 docstring 可能改变 schema 或模型所见说明。 |
| `ChapterAssociationList` | 公开 Schema 合同 | 现行 L42。无定义体 docstring 或紧邻声明的普通注释。实际生成 OpenAPI 时收集到该模型类。修改类 docstring 可能改变 schema 或模型所见说明。 |
| `ChapterAssociationService` | 普通声明／已有 docstring | 现行 L47。定义体首句为“按教材章节管理任务和方法的采用，修订或移除时核对现有关联版本”。 |

## [server/src/deermind/product/public/courses.py](../server/src/deermind/product/public/courses.py)

| 声明 | 用途或说明位置 | 核对依据 |
| --- | --- | --- |
| `ChapterSelection` | 公开 Schema 合同 | 现行 L24。无定义体 docstring 或紧邻声明的普通注释。实际生成 OpenAPI 时收集到该模型类。修改类 docstring 可能改变 schema 或模型所见说明。 |
| `CourseCheckCommand` | 公开 Schema 合同 | 现行 L31。仅有声明上方注释“教材、目标修订、章节和活动指引一起构成检查输入，发布时须与应用基线复核”。实际生成 OpenAPI 时收集到该模型类。修改类 docstring 可能改变 schema 或模型所见说明。 |
| `CourseConfirmCommand` | 公开 Schema 合同 | 现行 L40。无定义体 docstring 或紧邻声明的普通注释。实际生成 OpenAPI 时收集到该模型类。修改类 docstring 可能改变 schema 或模型所见说明。 |
| `ChapterSnapshot` | 公开 Schema 合同 | 现行 L46。无定义体 docstring 或紧邻声明的普通注释。实际生成 OpenAPI 时收集到该模型类。修改类 docstring 可能改变 schema 或模型所见说明。 |
| `PurposeCheck` | 公开 Schema 合同 | 现行 L60。无定义体 docstring 或紧邻声明的普通注释。实际生成 OpenAPI 时收集到该模型类。修改类 docstring 可能改变 schema 或模型所见说明。 |
| `EvaluationGap` | 公开 Schema 合同 | 现行 L69。仅有声明上方注释“缺口绑定目标项、方法版本及方面，供计算目标就绪状态时逐项回查”。实际生成 OpenAPI 时收集到该模型类。修改类 docstring 可能改变 schema 或模型所见说明。 |
| `CourseSnapshot` | 公开 Schema 合同 | 现行 L78。仅有声明上方注释“采用记录回读这份固定快照，后续修改教材或目标不会替换其中的引用”。实际生成 OpenAPI 时收集到该模型类。修改类 docstring 可能改变 schema 或模型所见说明。 |
| `CourseCheckResult` | 公开 Schema 合同 | 现行 L91。无定义体 docstring 或紧邻声明的普通注释。实际生成 OpenAPI 时收集到该模型类。修改类 docstring 可能改变 schema 或模型所见说明。 |
| `CourseCheckReceipt` | 公开 Schema 合同 | 现行 L100。无定义体 docstring 或紧邻声明的普通注释。实际生成 OpenAPI 时收集到该模型类。修改类 docstring 可能改变 schema 或模型所见说明。 |
| `CourseApplyResult` | 公开 Schema 合同 | 现行 L105。无定义体 docstring 或紧邻声明的普通注释。实际生成 OpenAPI 时收集到该模型类。修改类 docstring 可能改变 schema 或模型所见说明。 |
| `CourseApplyReceipt` | 公开 Schema 合同 | 现行 L112。无定义体 docstring 或紧邻声明的普通注释。实际生成 OpenAPI 时收集到该模型类。修改类 docstring 可能改变 schema 或模型所见说明。 |
| `CourseOption` | 公开 Schema 合同 | 现行 L117。无定义体 docstring 或紧邻声明的普通注释。实际生成 OpenAPI 时收集到该模型类。修改类 docstring 可能改变 schema 或模型所见说明。 |
| `CourseOptions` | 公开 Schema 合同 | 现行 L126。无定义体 docstring 或紧邻声明的普通注释。实际生成 OpenAPI 时收集到该模型类。修改类 docstring 可能改变 schema 或模型所见说明。 |
| `CreateSpace` | 公开 Schema 合同 | 现行 L132。仅有声明上方注释“创建按学生选中的已发布应用版本核对；进入既有空间沿用其采用记录”。实际生成 OpenAPI 时收集到该模型类。修改类 docstring 可能改变 schema 或模型所见说明。 |
| `EnterSpace` | 公开 Schema 合同 | 现行 L140。无定义体 docstring 或紧邻声明的普通注释。实际生成 OpenAPI 时收集到该模型类。修改类 docstring 可能改变 schema 或模型所见说明。 |
| `SpaceRow` | 公开 Schema 合同 | 现行 L149。无定义体 docstring 或紧邻声明的普通注释。实际生成 OpenAPI 时收集到该模型类。修改类 docstring 可能改变 schema 或模型所见说明。 |
| `SpaceList` | 公开 Schema 合同 | 现行 L165。无定义体 docstring 或紧邻声明的普通注释。实际生成 OpenAPI 时收集到该模型类。修改类 docstring 可能改变 schema 或模型所见说明。 |
| `AdoptionView` | 公开 Schema 合同 | 现行 L172。仅有声明上方注释“应用引用标识课程发布版本，目标依据引用用于绑定对该空间的评价”。实际生成 OpenAPI 时收集到该模型类。修改类 docstring 可能改变 schema 或模型所见说明。 |
| `SpaceWorkspace` | 公开 Schema 合同 | 现行 L180。无定义体 docstring 或紧邻声明的普通注释。实际生成 OpenAPI 时收集到该模型类。修改类 docstring 可能改变 schema 或模型所见说明。 |
| `SpaceOpenResult` | 公开 Schema 合同 | 现行 L186。无定义体 docstring 或紧邻声明的普通注释。实际生成 OpenAPI 时收集到该模型类。修改类 docstring 可能改变 schema 或模型所见说明。 |
| `SpaceReceipt` | 公开 Schema 合同 | 现行 L191。无定义体 docstring 或紧邻声明的普通注释。实际生成 OpenAPI 时收集到该模型类。修改类 docstring 可能改变 schema 或模型所见说明。 |
| `ApplicationHead` | 公开 Schema 合同 | 现行 L196。无定义体 docstring 或紧邻声明的普通注释。实际生成 OpenAPI 时收集到该模型类。修改类 docstring 可能改变 schema 或模型所见说明。 |
| `SpaceGoalView` | 公开 Schema 合同 | 现行 L204。仅有声明上方注释“pending 表示当前依据尚无结果，evaluation_processing 单独反映评价执行进度”。实际生成 OpenAPI 时收集到该模型类。修改类 docstring 可能改变 schema 或模型所见说明。 |
| `SpaceChapterContent` | 公开 Schema 合同 | 现行 L213。无定义体 docstring 或紧邻声明的普通注释。实际生成 OpenAPI 时收集到该模型类。修改类 docstring 可能改变 schema 或模型所见说明。 |
| `CourseCheckService` | 普通声明／已有 docstring | 现行 L217。定义体首句为“将目标、章节和活动配置固定为可回读的课程检查结果”。 |
| `CourseApplyService` | 普通声明／已有 docstring | 现行 L227。定义体首句为“根据已保存的课程检查发布课程版本”。 |
| `LearningSpaceService` | 普通声明／已有 docstring | 现行 L235。定义体首句为“按学生空间的采用记录读取工作区、目标和课程内容”。 |

## [server/src/deermind/product/public/learning_targets.py](../server/src/deermind/product/public/learning_targets.py)

| 声明 | 用途或说明位置 | 核对依据 |
| --- | --- | --- |
| `TargetRef` | 公开 Schema 合同 | 现行 L20。仅有声明上方注释“目标身份与修订共同定位已保存版本，目标项另保留自己的稳定编号”。实际生成 OpenAPI 时收集到该模型类。修改类 docstring 可能改变 schema 或模型所见说明。 |
| `TargetAspectRef` | 公开 Schema 合同 | 现行 L26。仅有声明上方注释“方面代码只在所选 Claim 修订内解释，与方法和目标项一同决定取证范围”。实际生成 OpenAPI 时收集到该模型类。修改类 docstring 可能改变 schema 或模型所见说明。 |
| `TargetAspect` | 公开 Schema 合同 | 现行 L31。无定义体 docstring 或紧邻声明的普通注释。实际生成 OpenAPI 时收集到该模型类。修改类 docstring 可能改变 schema 或模型所见说明。 |
| `MethodRequirement` | 公开 Schema 合同 | 现行 L36。无定义体 docstring 或紧邻声明的普通注释。实际生成 OpenAPI 时收集到该模型类。修改类 docstring 可能改变 schema 或模型所见说明。 |
| `TaskConditions` | 公开 Schema 合同 | 现行 L42。无定义体 docstring 或紧邻声明的普通注释。实际生成 OpenAPI 时收集到该模型类。修改类 docstring 可能改变 schema 或模型所见说明。 |
| `GoalItemFields` | Pydantic 共用基类 | 现行 L46。无定义体 docstring 或紧邻声明的普通注释。直接子类 GoalItem, GoalItemDraft 继承字段与校验约束。声明字段含 title, claim_ref, chapter_refs, task_conditions。 |
| `GoalItemDraft` | 公开 Schema 合同 | 现行 L56。仅有声明上方注释“提交草稿时可省略新条目的编号，固定后的目标项必须有编号”。实际生成 OpenAPI 时收集到该模型类。修改类 docstring 可能改变 schema 或模型所见说明。 |
| `GoalItem` | 公开 Schema 合同 | 现行 L60。无定义体 docstring 或紧邻声明的普通注释。实际生成 OpenAPI 时收集到该模型类。修改类 docstring 可能改变 schema 或模型所见说明。 |
| `TargetFields` | Pydantic 共用基类 | 现行 L65。仅有声明上方注释“提炼版和评估标准确定教材及 Claim 的来源，引用的指引在保存时核对发布状态”。直接子类 CreateTarget, ReviseTarget 继承字段与校验约束。 |
| `CreateTarget` | 公开 Schema 合同 | 现行 L76。无定义体 docstring 或紧邻声明的普通注释。实际生成 OpenAPI 时收集到该模型类。修改类 docstring 可能改变 schema 或模型所见说明。 |
| `ReviseTarget` | 公开 Schema 合同 | 现行 L80。无定义体 docstring 或紧邻声明的普通注释。实际生成 OpenAPI 时收集到该模型类。修改类 docstring 可能改变 schema 或模型所见说明。 |
| `DeleteTarget` | 公开 Schema 合同 | 现行 L86。无定义体 docstring 或紧邻声明的普通注释。实际生成 OpenAPI 时收集到该模型类。修改类 docstring 可能改变 schema 或模型所见说明。 |
| `TargetView` | 公开 Schema 合同 | 现行 L98。无定义体 docstring 或紧邻声明的普通注释。实际生成 OpenAPI 时收集到该模型类。修改类 docstring 可能改变 schema 或模型所见说明。 |
| `TargetDetail` | 公开 Schema 合同 | 现行 L112。无定义体 docstring 或紧邻声明的普通注释。实际生成 OpenAPI 时收集到该模型类。修改类 docstring 可能改变 schema 或模型所见说明。 |
| `TargetList` | 公开 Schema 合同 | 现行 L116。无定义体 docstring 或紧邻声明的普通注释。实际生成 OpenAPI 时收集到该模型类。修改类 docstring 可能改变 schema 或模型所见说明。 |
| `TargetReceipt` | 公开 Schema 合同 | 现行 L121。无定义体 docstring 或紧邻声明的普通注释。实际生成 OpenAPI 时收集到该模型类。修改类 docstring 可能改变 schema 或模型所见说明。 |
| `LearningTargets` | 普通声明／已有 docstring | 现行 L126。定义体首句为“保存教材下的学习目标，每次修订保留其采用的教材、方法和评价依据”。 |

## [server/src/deermind/product/public/material_assistant.py](../server/src/deermind/product/public/material_assistant.py)

| 声明 | 用途或说明位置 | 核对依据 |
| --- | --- | --- |
| `OriginalRange` | 公开 Schema 合同 | 现行 L20。无定义体 docstring 或紧邻声明的普通注释。实际生成 OpenAPI 时收集到该模型类。修改类 docstring 可能改变 schema 或模型所见说明。 |
| `MaterialSelection` | 公开 Schema 合同 | 现行 L27。仅有声明上方注释“取材范围绑定导入及所见来源修订，页码解释与这个固定范围一起保存”。实际生成 OpenAPI 时收集到该模型类。修改类 docstring 可能改变 schema 或模型所见说明。 |
| `PreviousMaterialBatch` | 公开 Schema 合同 | 现行 L34。无定义体 docstring 或紧邻声明的普通注释。实际生成 OpenAPI 时收集到该模型类。修改类 docstring 可能改变 schema 或模型所见说明。 |
| `MaterialMessageInput` | 公开 Schema 合同 | 现行 L40。仅有声明上方注释“前序批次与焦点候选决定局部修订的依据，读取范围仍须由程序核验”。实际生成 OpenAPI 时收集到该模型类。修改类 docstring 可能改变 schema 或模型所见说明。 |
| `MaterialMessagePart` | 公开 Schema 合同 | 现行 L49。无定义体 docstring 或紧邻声明的普通注释。实际生成 OpenAPI 时收集到该模型类。修改类 docstring 可能改变 schema 或模型所见说明。 |
| `MaterialMessageView` | 公开 Schema 合同 | 现行 L55。无定义体 docstring 或紧邻声明的普通注释。实际生成 OpenAPI 时收集到该模型类。修改类 docstring 可能改变 schema 或模型所见说明。 |
| `MaterialHistory` | 公开 Schema 合同 | 现行 L67。仅有声明上方注释“upper_seq 固定此次查询的上界，active_request_ref 表示当前占用导入的请求”。实际生成 OpenAPI 时收集到该模型类。修改类 docstring 可能改变 schema 或模型所见说明。 |
| `MaterialTurnAcceptance` | 公开 Schema 合同 | 现行 L75。无定义体 docstring 或紧邻声明的普通注释。实际生成 OpenAPI 时收集到该模型类。修改类 docstring 可能改变 schema 或模型所见说明。 |
| `MaterialTurnResult` | 公开 Schema 合同 | 现行 L80。无定义体 docstring 或紧邻声明的普通注释。实际生成 OpenAPI 时收集到该模型类。修改类 docstring 可能改变 schema 或模型所见说明。 |
| `MaterialBatchView` | 公开 Schema 合同 | 现行 L88。无定义体 docstring 或紧邻声明的普通注释。实际生成 OpenAPI 时收集到该模型类。修改类 docstring 可能改变 schema 或模型所见说明。 |
| `DecideMaterialBatch` | 公开 Schema 合同 | 现行 L94。仅有声明上方注释“决定引用待审批次及其修订，保存采用前还需确认输入来源仍有效”。实际生成 OpenAPI 时收集到该模型类。修改类 docstring 可能改变 schema 或模型所见说明。 |
| `AdoptedMaterialResult` | 公开 Schema 合同 | 现行 L101。无定义体 docstring 或紧邻声明的普通注释。实际生成 OpenAPI 时收集到该模型类。修改类 docstring 可能改变 schema 或模型所见说明。 |
| `MaterialAdoptionReceipt` | 公开 Schema 合同 | 现行 L110。无定义体 docstring 或紧邻声明的普通注释。实际生成 OpenAPI 时收集到该模型类。修改类 docstring 可能改变 schema 或模型所见说明。 |
| `MaterialCurrentContents` | 公开 Schema 合同 | 现行 L115。无定义体 docstring 或紧邻声明的普通注释。实际生成 OpenAPI 时收集到该模型类。修改类 docstring 可能改变 schema 或模型所见说明。 |
| `MaterialAdoptionService` | 普通声明／已有 docstring | 现行 L122。定义体首句为“管理员针对固定批次决定采用或拒绝，采用结果构成后续教材内容的依据”。 |
| `MaterialAssistantService` | 普通声明／已有 docstring | 现行 L139。定义体首句为“受理教材助手请求并回读正式消息和待审批次”。 |

## [server/src/deermind/product/public/material_editions.py](../server/src/deermind/product/public/material_editions.py)

| 声明 | 用途或说明位置 | 核对依据 |
| --- | --- | --- |
| `BookPage` | 公开 Schema 合同 | 现行 L36。仅有声明上方注释“index 是原件中的物理页，printed 是原书印刷页标，两者可不同”。实际生成 OpenAPI 时收集到该模型类。修改类 docstring 可能改变 schema 或模型所见说明。 |
| `ContentNode` | 公开 Schema 合同 | 现行 L46。仅有声明上方注释“同一父级下的 sibling_order 决定阅读次序，覆盖原页供回查出处”。实际生成 OpenAPI 时收集到该模型类。修改类 docstring 可能改变 schema 或模型所见说明。 |
| `ChapterTask` | Pydantic 共用基类 | 现行 L55。无定义体 docstring 或紧邻声明的普通注释。直接子类 MapTask 继承字段与校验约束。声明字段含 chapter_id, task_ref, method_refs, source_nodes。 |
| `MapTask` | 公开 Schema 合同 | 现行 L62。无定义体 docstring 或紧邻声明的普通注释。实际生成 OpenAPI 时收集到该模型类。修改类 docstring 可能改变 schema 或模型所见说明。 |
| `TeachingMethod` | 公开 Schema 合同 | 现行 L71。无定义体 docstring 或紧邻声明的普通注释。实际生成 OpenAPI 时收集到该模型类。修改类 docstring 可能改变 schema 或模型所见说明。 |
| `TeachingConcept` | 公开 Schema 合同 | 现行 L79。无定义体 docstring 或紧邻声明的普通注释。实际生成 OpenAPI 时收集到该模型类。修改类 docstring 可能改变 schema 或模型所见说明。 |
| `TeachingTask` | 公开 Schema 合同 | 现行 L89。仅有声明上方注释“旧提炼版按任务嵌套方法和知识；复制为新草稿时才转换为下方的局部键模型”。实际生成 OpenAPI 时收集到该模型类。修改类 docstring 可能改变 schema 或模型所见说明。 |
| `TeachingDependency` | 模型输出或工具合同 | 现行 L102。无定义体 docstring 或紧邻声明的普通注释。实际生成 OpenAPI、模型输出 book_teaching → TeachingModelBatch 时收集到该模型类。修改类 docstring 可能改变 schema 或模型所见说明。 |
| `ModelMethod` | 模型输出或工具合同 | 现行 L107。无定义体 docstring 或紧邻声明的普通注释。实际生成 OpenAPI、模型输出 book_teaching → TeachingModelBatch 时收集到该模型类。修改类 docstring 可能改变 schema 或模型所见说明。 |
| `ModelKnowledge` | 模型输出或工具合同 | 现行 L116。无定义体 docstring 或紧邻声明的普通注释。实际生成 OpenAPI、模型输出 book_teaching → TeachingModelBatch 时收集到该模型类。修改类 docstring 可能改变 schema 或模型所见说明。 |
| `ModelTask` | 模型输出或工具合同 | 现行 L123。无定义体 docstring 或紧邻声明的普通注释。实际生成 OpenAPI、模型输出 book_teaching → TeachingModelBatch 时收集到该模型类。修改类 docstring 可能改变 schema 或模型所见说明。 |
| `TeachingModel` | 公开 Schema 合同 | 现行 L138。仅有声明上方注释“草稿中的 key 用于同版互引，发布时才映射成领域对象的固定编号”。实际生成 OpenAPI 时收集到该模型类。修改类 docstring 可能改变 schema 或模型所见说明。 |
| `EditionInfo` | 公开 Schema 合同 | 现行 L144。仅有声明上方注释“number 是教材同类版本的版号，revision 识别该版草稿的并发编辑”。实际生成 OpenAPI 时收集到该模型类。修改类 docstring 可能改变 schema 或模型所见说明。 |
| `Edition` | 公开 Schema 合同 | 现行 L155。无定义体 docstring 或紧邻声明的普通注释。实际生成 OpenAPI 时收集到该模型类。修改类 docstring 可能改变 schema 或模型所见说明。 |
| `EditionCommand` | 公开 Schema 合同 | 现行 L166。无定义体 docstring 或紧邻声明的普通注释。实际生成 OpenAPI 时收集到该模型类。修改类 docstring 可能改变 schema 或模型所见说明。 |
| `EditionJob` | 公开 Schema 合同 | 现行 L180。无定义体 docstring 或紧邻声明的普通注释。实际生成 OpenAPI 时收集到该模型类。修改类 docstring 可能改变 schema 或模型所见说明。 |
| `EditionUsage` | 公开 Schema 合同 | 现行 L188。无定义体 docstring 或紧邻声明的普通注释。实际生成 OpenAPI 时收集到该模型类。修改类 docstring 可能改变 schema 或模型所见说明。 |
| `StudentBook` | 公开 Schema 合同 | 现行 L194。仅有声明上方注释“目标固定提炼版，再由该版定位对应内容树及教学模型局部键”。实际生成 OpenAPI 时收集到该模型类。修改类 docstring 可能改变 schema 或模型所见说明。 |

## [server/src/deermind/product/public/material_intake.py](../server/src/deermind/product/public/material_intake.py)

| 声明 | 用途或说明位置 | 核对依据 |
| --- | --- | --- |
| `SubmitDomainIntake` | 公开 Schema 合同 | 现行 L16。无定义体 docstring 或紧邻声明的普通注释。实际生成 OpenAPI 时收集到该模型类。修改类 docstring 可能改变 schema 或模型所见说明。 |
| `IntakeSubmissionView` | 公开 Schema 合同 | 现行 L23。仅有声明上方注释“领域受理结果、通知投递和等待各自推进，投递成功不表示领域已经受理”。实际生成 OpenAPI 时收集到该模型类。修改类 docstring 可能改变 schema 或模型所见说明。 |
| `IntakeAccepted` | 公开 Schema 合同 | 现行 L34。无定义体 docstring 或紧邻声明的普通注释。实际生成 OpenAPI 时收集到该模型类。修改类 docstring 可能改变 schema 或模型所见说明。 |
| `MaterialIntakeService` | 普通声明／已有 docstring | 现行 L39。定义体首句为“提交已经采用的教材候选，按原提交身份跟踪领域侧的受理和投递状态”。 |

## [server/src/deermind/product/public/materials.py](../server/src/deermind/product/public/materials.py)

| 声明 | 用途或说明位置 | 核对依据 |
| --- | --- | --- |
| `MaterialDomainRef` | 公开 Schema 合同 | 现行 L20。无定义体 docstring 或紧邻声明的普通注释。实际生成 OpenAPI 时收集到该模型类。修改类 docstring 可能改变 schema 或模型所见说明。 |
| `RegisterMaterialFile` | 公开 Schema 合同 | 现行 L27。仅有声明上方注释“上传收据用于随后登记原件，新教材与已有导入补件分别核对领域归属”。实际生成 OpenAPI 时收集到该模型类。修改类 docstring 可能改变 schema 或模型所见说明。 |
| `MaterialFile` | 公开 Schema 合同 | 现行 L37。无定义体 docstring 或紧邻声明的普通注释。实际生成 OpenAPI 时收集到该模型类。修改类 docstring 可能改变 schema 或模型所见说明。 |
| `ReceiveFiles` | Pydantic 共用基类 | 现行 L44。仅有声明上方注释“文件次序和收据身份分别去重，防止同一原件在本批中占多个位置”。直接子类 AppendMaterial, NewMaterial 继承字段与校验约束。 |
| `NewMaterial` | 公开 Schema 合同 | 现行 L59。无定义体 docstring 或紧邻声明的普通注释。实际生成 OpenAPI 时收集到该模型类。修改类 docstring 可能改变 schema 或模型所见说明。 |
| `AppendMaterial` | 公开 Schema 合同 | 现行 L68。无定义体 docstring 或紧邻声明的普通注释。实际生成 OpenAPI 时收集到该模型类。修改类 docstring 可能改变 schema 或模型所见说明。 |
| `MaterialResult` | 公开 Schema 合同 | 现行 L73。仅有声明上方注释“received 与 failed 分别反映本批原件的登记结果，查询时保留原请求的修订”。实际生成 OpenAPI 时收集到该模型类。修改类 docstring 可能改变 schema 或模型所见说明。 |
| `MaterialReceipt` | 公开 Schema 合同 | 现行 L81。无定义体 docstring 或紧邻声明的普通注释。实际生成 OpenAPI 时收集到该模型类。修改类 docstring 可能改变 schema 或模型所见说明。 |
| `TextbookMetadata` | 公开 Schema 合同 | 现行 L86。无定义体 docstring 或紧邻声明的普通注释。实际生成 OpenAPI 时收集到该模型类。修改类 docstring 可能改变 schema 或模型所见说明。 |
| `TextbookRow` | 公开 Schema 合同 | 现行 L93。无定义体 docstring 或紧邻声明的普通注释。实际生成 OpenAPI 时收集到该模型类。修改类 docstring 可能改变 schema 或模型所见说明。 |
| `TextbookListItem` | 公开 Schema 合同 | 现行 L103。无定义体 docstring 或紧邻声明的普通注释。实际生成 OpenAPI 时收集到该模型类。修改类 docstring 可能改变 schema 或模型所见说明。 |
| `TextbookList` | 公开 Schema 合同 | 现行 L107。无定义体 docstring 或紧邻声明的普通注释。实际生成 OpenAPI 时收集到该模型类。修改类 docstring 可能改变 schema 或模型所见说明。 |
| `MaterialSourceView` | 公开 Schema 合同 | 现行 L112。无定义体 docstring 或紧邻声明的普通注释。实际生成 OpenAPI 时收集到该模型类。修改类 docstring 可能改变 schema 或模型所见说明。 |
| `MaterialView` | 公开 Schema 合同 | 现行 L121。仅有声明上方注释“元数据、来源和内容独立修订。删除操作须交回所见删除范围和修订”。实际生成 OpenAPI 时收集到该模型类。修改类 docstring 可能改变 schema 或模型所见说明。 |
| `MaterialDetail` | 公开 Schema 合同 | 现行 L131。无定义体 docstring 或紧邻声明的普通注释。实际生成 OpenAPI 时收集到该模型类。修改类 docstring 可能改变 schema 或模型所见说明。 |
| `DeleteMaterial` | 公开 Schema 合同 | 现行 L138。无定义体 docstring 或紧邻声明的普通注释。实际生成 OpenAPI 时收集到该模型类。修改类 docstring 可能改变 schema 或模型所见说明。 |
| `MaterialDeletionResult` | 公开 Schema 合同 | 现行 L144。无定义体 docstring 或紧邻声明的普通注释。实际生成 OpenAPI 时收集到该模型类。修改类 docstring 可能改变 schema 或模型所见说明。 |
| `MaterialDeletionReceipt` | 公开 Schema 合同 | 现行 L149。无定义体 docstring 或紧邻声明的普通注释。实际生成 OpenAPI 时收集到该模型类。修改类 docstring 可能改变 schema 或模型所见说明。 |
| `MaterialDeletionService` | 普通声明／已有 docstring | 现行 L154。定义体首句为“管理员按所见删除范围关闭教材导入并处理占用该导入的助手执行”。 |
| `MaterialService` | 普通声明／已有 docstring | 现行 L165。定义体首句为“管理员登记、补充或回读教材原件，上传和业务受理分别留有收据”。 |

## [server/src/deermind/product/public/usage.py](../server/src/deermind/product/public/usage.py)

| 声明 | 用途或说明位置 | 核对依据 |
| --- | --- | --- |
| `UsageView` | 公开 Schema 合同 | 现行 L13。无定义体 docstring 或紧邻声明的普通注释。实际生成 OpenAPI 时收集到该模型类。修改类 docstring 可能改变 schema 或模型所见说明。 |
| `ConfirmationInput` | 公开 Schema 合同 | 现行 L25。仅有声明上方注释“告知版本及决定来源随本次确认保存，计入使用条件前还须核对身份和修订”。实际生成 OpenAPI 时收集到该模型类。修改类 docstring 可能改变 schema 或模型所见说明。 |
| `ConfirmUsageRequest` | 公开 Schema 合同 | 现行 L34。无定义体 docstring 或紧邻声明的普通注释。实际生成 OpenAPI 时收集到该模型类。修改类 docstring 可能改变 schema 或模型所见说明。 |
| `ConfirmationResult` | 公开 Schema 合同 | 现行 L40。无定义体 docstring 或紧邻声明的普通注释。实际生成 OpenAPI 时收集到该模型类。修改类 docstring 可能改变 schema 或模型所见说明。 |
| `ConfirmUsageResponse` | 公开 Schema 合同 | 现行 L47。无定义体 docstring 或紧邻声明的普通注释。实际生成 OpenAPI 时收集到该模型类。修改类 docstring 可能改变 schema 或模型所见说明。 |
| `UsageService` | 普通声明／已有 docstring | 现行 L52。定义体首句为“根据当前告知版本记录本人使用确认，并返回据此推导的使用条件”。 |

## [server/src/deermind/spaces/domain/analysis.py](../server/src/deermind/spaces/domain/analysis.py)

| 声明 | 用途或说明位置 | 核对依据 |
| --- | --- | --- |
| `artifact_ref` | 普通声明／已有 docstring | 现行 L51。定义体首句为“构造领域分析产物引用，供执行输入或输出固定到同一个产物”。 |
| `DomainAnalysis` | 普通声明／已有 docstring | 现行 L168。定义体首句为“按固定题目和版本生成定义或归类建议，提供可供入库流程核对的产物”。 |

## [server/src/deermind/spaces/domain/analysis_facts.py](../server/src/deermind/spaces/domain/analysis_facts.py)

| 声明 | 用途或说明位置 | 核对依据 |
| --- | --- | --- |
| `AnalysisArtifact` | 事实记录 | 现行 L29。仅有声明上方注释“分析输入与输出各自保留产物身份，供后续保存定义或题目时验证所依据的版本”。bootstrap/events.REGISTRATIONS 已登记 DomainAnalysisInputFixed v1 / domain.artifact v1、DomainClassificationPrepared v1 / domain.artifact v1 等6种用途。EventReader 按记录类型和版本选择 record_models 解析正文。 |
| `AnalysisFact` | 事件载荷 | 现行 L42。无定义体 docstring 或紧邻声明的普通注释。bootstrap/events.REGISTRATIONS 已登记 DomainAnalysisInputFixed v1、DomainClassificationPrepared v1 等4种用途。EventStore 按 payload_model 校验写入，EventReader 按同一注册读取。声明字段含 domain_id, request_ref, artifact_ref, intake_item_ref。 |
| `validate` | 普通声明／已有 docstring | 现行 L49。定义体首句为“要求分析产物的领域、触发请求、记录身份与事件一致”。 |
| `project` | 普通声明／已有 docstring | 现行 L78。定义体首句为“将输入或输出产物按事件中的固定编号投影，保留后续核验依据”。 |

## [server/src/deermind/spaces/domain/course_readiness.py](../server/src/deermind/spaces/domain/course_readiness.py)

| 声明 | 用途或说明位置 | 核对依据 |
| --- | --- | --- |
| `check_methods` | 普通声明／已有 docstring | 现行 L20。定义体首句为“分别返回讲解与检测的缺口，沿所选任务和方法的固定版本检查”。 |

## [server/src/deermind/spaces/domain/definitions.py](../server/src/deermind/spaces/domain/definitions.py)

| 声明 | 用途或说明位置 | 核对依据 |
| --- | --- | --- |
| `administrator` | 普通声明／已有 docstring | 现行 L128。定义体首句为“从当前会话取管理员账号，普通学生不能访问此管理入口”。 |
| `receipt_key` | 普通声明／已有 docstring | 现行 L136。定义体首句为“将发起人、领域定义写入用途及请求编号组成收据查询键”。 |
| `save_result` | 普通声明／已有 docstring | 现行 L146。定义体首句为“按固定对象种类返回内容引用，任务和解法还保留缺口”。 |
| `saved_response` | 普通声明／已有 docstring | 现行 L170。定义体首句为“从已完成的领域收据还原原始对象引用及内容缺口”。 |
| `replay` | 普通声明／已有 docstring | 现行 L193。定义体首句为“核对规范化输入及摘要后回放原响应，拒绝同键异义”。 |

## [server/src/deermind/spaces/domain/facts.py](../server/src/deermind/spaces/domain/facts.py)

| 声明 | 用途或说明位置 | 核对依据 |
| --- | --- | --- |
| `DomainSaved` | 事件载荷 | 现行 L57。无定义体 docstring 或紧邻声明的普通注释。bootstrap/events.REGISTRATIONS 已登记 DomainDefinitionSaved v1。EventStore 按 payload_model 校验写入，EventReader 按同一注册读取。声明字段含 source_edition_id, object_ref, previous_ref, action。 |
| `version_ref` | 普通声明／已有 docstring | 现行 L65。定义体首句为“保留对象种类、身份与版本，构造指向领域固定修订的跨模块引用”。 |
| `validate_saved` | 普通声明／已有 docstring | 现行 L98。定义体首句为“对照动作核对对象种类、版本记录、前序引用及软删除标志”。 |

## [server/src/deermind/spaces/domain/generated_tasks.py](../server/src/deermind/spaces/domain/generated_tasks.py)

| 声明 | 用途或说明位置 | 核对依据 |
| --- | --- | --- |
| `GeneratedQuestion` | 模型输出或工具合同 | 现行 L19。仅有声明上方注释“method_number 指向此次供题允许的方法清单，候选无法自选领域对象编号”。实际生成 模型输出 generate_supply → GeneratedQuestions 时收集到该模型类。修改类 docstring 可能改变 schema 或模型所见说明。 |
| `GeneratedQuestions` | 模型输出或工具合同 | 现行 L27。无定义体 docstring 或紧邻声明的普通注释。实际生成 模型输出 generate_supply → GeneratedQuestions 时收集到该模型类。修改类 docstring 可能改变 schema 或模型所见说明。 |
| `QuestionCheck` | 模型输出或工具合同 | 现行 L32。仅有声明上方注释“复核编号对应同批题目，必须完整覆盖且唯一，只有 pass 可进入物化”。实际生成 模型输出 check_supply → QualityChecks 时收集到该模型类。修改类 docstring 可能改变 schema 或模型所见说明。 |
| `QualityChecks` | 模型输出或工具合同 | 现行 L38。无定义体 docstring 或紧邻声明的普通注释。实际生成 模型输出 check_supply → QualityChecks 时收集到该模型类。修改类 docstring 可能改变 schema 或模型所见说明。 |

## [server/src/deermind/spaces/domain/instance_facts.py](../server/src/deermind/spaces/domain/instance_facts.py)

| 声明 | 用途或说明位置 | 核对依据 |
| --- | --- | --- |
| `InstanceVersion` | 事实记录 | 现行 L37。仅有声明上方注释“每个版本保存完整题目及删除标记，前序引用由对应的保存事件记录”。bootstrap/events.REGISTRATIONS 已登记 DomainInstanceSaved v1 / domain.object_version v1。EventReader 按记录类型和版本选择 record_models 解析正文。 |
| `InstanceSaved` | 事件载荷 | 现行 L48。无定义体 docstring 或紧邻声明的普通注释。bootstrap/events.REGISTRATIONS 已登记 DomainInstanceSaved v1。EventStore 按 payload_model 校验写入，EventReader 按同一注册读取。声明字段含 instance_ref, previous_ref, classification_check_refs, action。 |
| `ItemProcessed` | 事件载荷 | 现行 L56。无定义体 docstring 或紧邻声明的普通注释。bootstrap/events.REGISTRATIONS 已登记 DomainIntakeItemProcessed v1。EventStore 按 payload_model 校验写入，EventReader 按同一注册读取。声明字段含 domain_id, request_ref, result。 |
| `SourceInvalidated` | 事件载荷 | 现行 L63。仅有声明上方注释“教材来源失效影响对应待办的处理资格，已保存领域对象另有自己的事实”。bootstrap/events.REGISTRATIONS 已登记 DomainIntakeSourceInvalidated v1。EventStore 按 payload_model 校验写入，EventReader 按同一注册读取。 |
| `project_instance` | 普通声明／已有 docstring | 现行 L125。定义体首句为“将题目事实投影为版本记录并更新头指针，保留此前的题内参考”。 |
| `project_items` | 普通声明／已有 docstring | 现行 L205。定义体首句为“按每个待办结果推进其修订、状态和产物引用”。 |

## [server/src/deermind/spaces/domain/instance_management.py](../server/src/deermind/spaces/domain/instance_management.py)

| 声明 | 用途或说明位置 | 核对依据 |
| --- | --- | --- |
| `InstanceManagement` | 普通声明／已有 docstring | 现行 L26。定义体首句为“在领域内维护题目的版本历史，使用命令收据还原原请求的结果”。 |

## [server/src/deermind/spaces/domain/instances.py](../server/src/deermind/spaces/domain/instances.py)

| 声明 | 用途或说明位置 | 核对依据 |
| --- | --- | --- |
| `load_instance` | 普通声明／已有 docstring | 现行 L25。定义体首句为“在指定领域读取题目版本及其删除标记；省略版本时沿身份头读取”。 |
| `require_definition` | 普通声明／已有 docstring | 现行 L52。定义体首句为“只接受该领域中确实存在且可采用的固定定义”。 |
| `validate_instance` | 普通声明／已有 docstring | 现行 L101。定义体首句为“核对题干、答案及题内解法与其任务、方法和知识引用一致”。 |
| `instance_event` | 普通声明／已有 docstring | 现行 L169。定义体首句为“准备一次题目版本事实，保留前序版本以便追加时核对”。 |

## [server/src/deermind/spaces/domain/intake.py](../server/src/deermind/spaces/domain/intake.py)

| 声明 | 用途或说明位置 | 核对依据 |
| --- | --- | --- |
| `InputArtifact` | 事实记录 | 现行 L46。无定义体 docstring 或紧邻声明的普通注释。bootstrap/events.REGISTRATIONS 已登记 DomainIntakeReceived v1 / domain.artifact v1、DomainIntakeRejected v1 / domain.artifact v1。EventReader 按记录类型和版本选择 record_models 解析正文。声明字段含 artifact_id, domain_id, kind, input_ref。 |
| `IntakeItem` | 事实记录 | 现行 L60。仅有声明上方注释“待办用候选来源键定位教材修订，题内参考还保留所属父题”。bootstrap/events.REGISTRATIONS 已登记 DomainIntakeItemProcessed v1 / domain.intake_item v1、DomainIntakeReceived v1 / domain.intake_item v1 等4种用途。EventReader 按记录类型和版本选择 record_models 解析正文。 |
| `IntakeSubmission` | 事实记录 | 现行 L97。无定义体 docstring 或紧邻声明的普通注释。bootstrap/events.REGISTRATIONS 已登记 DomainIntakeReceived v1 / domain.intake_submission v1、DomainIntakeRejected v1 / domain.intake_submission v1。EventReader 按记录类型和版本选择 record_models 解析正文。声明字段含 submission_id, trigger_event_id, domain_id, product_submission_ref。 |
| `DomainIntake` | 普通声明／已有 docstring | 现行 L173。定义体首句为“将教材已登记的提交转换为领域待办，以同源候选身份避免重复受理”。 |

## [server/src/deermind/spaces/domain/intake_processing.py](../server/src/deermind/spaces/domain/intake_processing.py)

| 声明 | 用途或说明位置 | 核对依据 |
| --- | --- | --- |
| `Plan` | 普通声明／已有 docstring | 现行 L46。定义体首句为“保存锁前准备的关联结果与待写事件，锁内重算后才能提交”。 |
| `IntakeProcessing` | 普通声明／已有 docstring | 现行 L65。定义体首句为“将管理员确认的入库计划转为领域事实，与待办修订在同一事务内保存”。 |

## [server/src/deermind/spaces/domain/kc_path_facts.py](../server/src/deermind/spaces/domain/kc_path_facts.py)

| 声明 | 用途或说明位置 | 核对依据 |
| --- | --- | --- |
| `PathBasis` | 嵌套数据模型 | 现行 L28。仅有声明上方注释“确认或不足的结论均保留可观察表现、不足样例与缺口，核对的定义另由产物固定”。运行时 model_fields 确认 spaces.domain.kc_path_facts.PathArtifact.payload 的类型包含此模型。spaces/domain/kc_paths.py L263 read_task_paths 使用该类（校验 model_validate）。 |
| `PathArtifact` | 事实记录 | 现行 L36。无定义体 docstring 或紧邻声明的普通注释。bootstrap/events.REGISTRATIONS 已登记 DomainKCTestPathConfirmed v1 / domain.artifact v1、DomainKCTestPathNotReady v1 / domain.artifact v1。EventReader 按记录类型和版本选择 record_models 解析正文。声明字段含 artifact_id, domain_id, kind, input_ref。 |
| `PathRecord` | 事实记录 | 现行 L50。仅有声明上方注释“只有正式确认产生路径记录，无法直接检验时保留依据产物”。bootstrap/events.REGISTRATIONS 已登记 DomainKCTestPathConfirmed v1 / domain.kc_test_path v1。EventReader 按记录类型和版本选择 record_models 解析正文。 |
| `KCPathEvent` | 事件载荷 | 现行 L63。无定义体 docstring 或紧邻声明的普通注释。bootstrap/events.REGISTRATIONS 已登记 DomainKCTestPathConfirmed v1、DomainKCTestPathNotReady v1。EventStore 按 payload_model 校验写入，EventReader 按同一注册读取。声明字段含 confirmation_ref, basis_ref, kc_ref, task_ref。 |
| `path_ref` | 普通声明／已有 docstring | 现行 L72。定义体首句为“标识正式直接检验路径的确认记录”。 |
| `basis_ref` | 普通声明／已有 docstring | 现行 L77。定义体首句为“定位一次核验依据产物，路径未就绪时仍能回查不足原因”。 |
| `path_records` | 普通声明／已有 docstring | 现行 L82。定义体首句为“从完整事件记录中分离检验依据与可选的正式路径记录”。 |
| `validate_path_event` | 普通声明／已有 docstring | 现行 L110。定义体首句为“核对所检版本与依据产物，正式确认才允许携带路径记录”。 |

## [server/src/deermind/spaces/domain/public.py](../server/src/deermind/spaces/domain/public.py)

| 声明 | 用途或说明位置 | 核对依据 |
| --- | --- | --- |
| `IntakeView` | 公开 Schema 合同 | 现行 L46。无定义体 docstring 或紧邻声明的普通注释。实际生成 OpenAPI 时收集到该模型类。修改类 docstring 可能改变 schema 或模型所见说明。 |
| `IntakeList` | 公开 Schema 合同 | 现行 L55。无定义体 docstring 或紧邻声明的普通注释。实际生成 OpenAPI 时收集到该模型类。修改类 docstring 可能改变 schema 或模型所见说明。 |
| `IntakeDetail` | 公开 Schema 合同 | 现行 L61。无定义体 docstring 或紧邻声明的普通注释。实际生成 OpenAPI 时收集到该模型类。修改类 docstring 可能改变 schema 或模型所见说明。 |
| `DomainIntakeQueries` | 普通声明／已有 docstring | 现行 L65。定义体首句为“在指定领域内回读待办及其教材来源”。 |
| `DomainRef` | 公开 Schema 合同 | 现行 L91。仅有声明上方注释“领域、知识成分、任务与解法各有类型标签，读取关系时同时核对对象身份和版本”。实际生成 OpenAPI 时收集到该模型类。修改类 docstring 可能改变 schema 或模型所见说明。 |
| `KnowledgeRef` | 公开 Schema 合同 | 现行 L97。无定义体 docstring 或紧邻声明的普通注释。实际生成 OpenAPI 时收集到该模型类。修改类 docstring 可能改变 schema 或模型所见说明。 |
| `TaskRef` | 模型输出或工具合同 | 现行 L103。无定义体 docstring 或紧邻声明的普通注释。实际生成 OpenAPI、模型输出 student_conversation → ReplyCandidate 时收集到该模型类。修改类 docstring 可能改变 schema 或模型所见说明。 |
| `SolutionRef` | 公开 Schema 合同 | 现行 L109。无定义体 docstring 或紧邻声明的普通注释。实际生成 OpenAPI 时收集到该模型类。修改类 docstring 可能改变 schema 或模型所见说明。 |
| `definition_content` | 普通声明／已有 docstring | 现行 L119。定义体首句为“可选的领域正文须使用定义角色，管理入口尚未授权外部来源”。 |
| `Prerequisite` | 公开 Schema 合同 | 现行 L164。仅有声明上方注释“任务先导可对整个任务或所选方法生效，回读依赖时沿固定版本筛选”。实际生成 OpenAPI 时收集到该模型类。修改类 docstring 可能改变 schema 或模型所见说明。 |
| `MethodDependency` | 公开 Schema 合同 | 现行 L171。无定义体 docstring 或紧邻声明的普通注释。实际生成 OpenAPI 时收集到该模型类。修改类 docstring 可能改变 schema 或模型所见说明。 |
| `task_gaps` | 普通声明／已有 docstring | 现行 L205。定义体首句为“汇总任务定义尚缺的教学字段，供保存和课程检查分别呈现”。 |
| `solution_gaps` | 普通声明／已有 docstring | 现行 L244。定义体首句为“汇总解法内容和知识依赖中的缺口，供课程按用途判定就绪”。 |
| `DomainContentRef` | 公开 Schema 合同 | 现行 L266。无定义体 docstring 或紧邻声明的普通注释。实际生成 OpenAPI 时收集到该模型类。修改类 docstring 可能改变 schema 或模型所见说明。 |
| `CreateDomainRequest` | 公开 Schema 合同 | 现行 L272。无定义体 docstring 或紧邻声明的普通注释。实际生成 OpenAPI 时收集到该模型类。修改类 docstring 可能改变 schema 或模型所见说明。 |
| `DeleteDomainRequest` | 公开 Schema 合同 | 现行 L280。无定义体 docstring 或紧邻声明的普通注释。实际生成 OpenAPI 时收集到该模型类。修改类 docstring 可能改变 schema 或模型所见说明。 |
| `CreateKnowledgeRequest` | 公开 Schema 合同 | 现行 L295。无定义体 docstring 或紧邻声明的普通注释。实际生成 OpenAPI 时收集到该模型类。修改类 docstring 可能改变 schema 或模型所见说明。 |
| `UpdateKnowledgeRequest` | 公开 Schema 合同 | 现行 L301。无定义体 docstring 或紧邻声明的普通注释。实际生成 OpenAPI 时收集到该模型类。修改类 docstring 可能改变 schema 或模型所见说明。 |
| `DeleteKnowledgeRequest` | 公开 Schema 合同 | 现行 L308。无定义体 docstring 或紧邻声明的普通注释。实际生成 OpenAPI 时收集到该模型类。修改类 docstring 可能改变 schema 或模型所见说明。 |
| `CreateTaskRequest` | 公开 Schema 合同 | 现行 L321。仅有声明上方注释“任务与解法的新建可引用分析候选，服务端在持锁保存时核对该候选”。实际生成 OpenAPI 时收集到该模型类。修改类 docstring 可能改变 schema 或模型所见说明。 |
| `UpdateTaskRequest` | 公开 Schema 合同 | 现行 L328。无定义体 docstring 或紧邻声明的普通注释。实际生成 OpenAPI 时收集到该模型类。修改类 docstring 可能改变 schema 或模型所见说明。 |
| `DeleteTaskRequest` | 公开 Schema 合同 | 现行 L335。无定义体 docstring 或紧邻声明的普通注释。实际生成 OpenAPI 时收集到该模型类。修改类 docstring 可能改变 schema 或模型所见说明。 |
| `CreateSolutionRequest` | 公开 Schema 合同 | 现行 L347。无定义体 docstring 或紧邻声明的普通注释。实际生成 OpenAPI 时收集到该模型类。修改类 docstring 可能改变 schema 或模型所见说明。 |
| `UpdateSolutionRequest` | 公开 Schema 合同 | 现行 L354。无定义体 docstring 或紧邻声明的普通注释。实际生成 OpenAPI 时收集到该模型类。修改类 docstring 可能改变 schema 或模型所见说明。 |
| `DeleteSolutionRequest` | 公开 Schema 合同 | 现行 L361。无定义体 docstring 或紧邻声明的普通注释。实际生成 OpenAPI 时收集到该模型类。修改类 docstring 可能改变 schema 或模型所见说明。 |
| `CreateDomainResult` | 公开 Schema 合同 | 现行 L396。无定义体 docstring 或紧邻声明的普通注释。实际生成 OpenAPI 时收集到该模型类。修改类 docstring 可能改变 schema 或模型所见说明。 |
| `KnowledgeContentRef` | 公开 Schema 合同 | 现行 L402。无定义体 docstring 或紧邻声明的普通注释。实际生成 OpenAPI 时收集到该模型类。修改类 docstring 可能改变 schema 或模型所见说明。 |
| `SaveKnowledgeResult` | 公开 Schema 合同 | 现行 L408。无定义体 docstring 或紧邻声明的普通注释。实际生成 OpenAPI 时收集到该模型类。修改类 docstring 可能改变 schema 或模型所见说明。 |
| `TaskContentRef` | 公开 Schema 合同 | 现行 L414。无定义体 docstring 或紧邻声明的普通注释。实际生成 OpenAPI 时收集到该模型类。修改类 docstring 可能改变 schema 或模型所见说明。 |
| `SaveTaskResult` | 公开 Schema 合同 | 现行 L420。无定义体 docstring 或紧邻声明的普通注释。实际生成 OpenAPI 时收集到该模型类。修改类 docstring 可能改变 schema 或模型所见说明。 |
| `SolutionContentRef` | 公开 Schema 合同 | 现行 L426。无定义体 docstring 或紧邻声明的普通注释。实际生成 OpenAPI 时收集到该模型类。修改类 docstring 可能改变 schema 或模型所见说明。 |
| `SaveSolutionResult` | 公开 Schema 合同 | 现行 L432。无定义体 docstring 或紧邻声明的普通注释。实际生成 OpenAPI 时收集到该模型类。修改类 docstring 可能改变 schema 或模型所见说明。 |
| `CreateDomainResponse` | 公开 Schema 合同 | 现行 L441。无定义体 docstring 或紧邻声明的普通注释。实际生成 OpenAPI 时收集到该模型类。修改类 docstring 可能改变 schema 或模型所见说明。 |
| `DomainRow` | 公开 Schema 合同 | 现行 L446。无定义体 docstring 或紧邻声明的普通注释。实际生成 OpenAPI 时收集到该模型类。修改类 docstring 可能改变 schema 或模型所见说明。 |
| `DomainList` | 公开 Schema 合同 | 现行 L454。无定义体 docstring 或紧邻声明的普通注释。实际生成 OpenAPI 时收集到该模型类。修改类 docstring 可能改变 schema 或模型所见说明。 |
| `DomainView` | 公开 Schema 合同 | 现行 L458。无定义体 docstring 或紧邻声明的普通注释。实际生成 OpenAPI 时收集到该模型类。修改类 docstring 可能改变 schema 或模型所见说明。 |
| `DomainDetail` | 公开 Schema 合同 | 现行 L468。无定义体 docstring 或紧邻声明的普通注释。实际生成 OpenAPI 时收集到该模型类。修改类 docstring 可能改变 schema 或模型所见说明。 |
| `MemberRow` | 公开 Schema 合同 | 现行 L472。无定义体 docstring 或紧邻声明的普通注释。实际生成 OpenAPI 时收集到该模型类。修改类 docstring 可能改变 schema 或模型所见说明。 |
| `MemberList` | 公开 Schema 合同 | 现行 L480。仅有声明上方注释“read_token 固定目录修订和查询条件，条件或目录变化时须从头读取”。实际生成 OpenAPI 时收集到该模型类。修改类 docstring 可能改变 schema 或模型所见说明。 |
| `KnowledgeView` | 公开 Schema 合同 | 现行 L486。无定义体 docstring 或紧邻声明的普通注释。实际生成 OpenAPI 时收集到该模型类。修改类 docstring 可能改变 schema 或模型所见说明。 |
| `KnowledgeDetail` | 公开 Schema 合同 | 现行 L496。无定义体 docstring 或紧邻声明的普通注释。实际生成 OpenAPI 时收集到该模型类。修改类 docstring 可能改变 schema 或模型所见说明。 |
| `TaskView` | 公开 Schema 合同 | 现行 L500。无定义体 docstring 或紧邻声明的普通注释。实际生成 OpenAPI 时收集到该模型类。修改类 docstring 可能改变 schema 或模型所见说明。 |
| `TaskDetail` | 公开 Schema 合同 | 现行 L510。无定义体 docstring 或紧邻声明的普通注释。实际生成 OpenAPI 时收集到该模型类。修改类 docstring 可能改变 schema 或模型所见说明。 |
| `SolutionView` | 公开 Schema 合同 | 现行 L514。无定义体 docstring 或紧邻声明的普通注释。实际生成 OpenAPI 时收集到该模型类。修改类 docstring 可能改变 schema 或模型所见说明。 |
| `SolutionDetail` | 公开 Schema 合同 | 现行 L524。无定义体 docstring 或紧邻声明的普通注释。实际生成 OpenAPI 时收集到该模型类。修改类 docstring 可能改变 schema 或模型所见说明。 |
| `KnowledgeUse` | 公开 Schema 合同 | 现行 L531。无定义体 docstring 或紧邻声明的普通注释。实际生成 OpenAPI 时收集到该模型类。修改类 docstring 可能改变 schema 或模型所见说明。 |
| `KnowledgeSources` | 公开 Schema 合同 | 现行 L536。无定义体 docstring 或紧邻声明的普通注释。实际生成 OpenAPI 时收集到该模型类。修改类 docstring 可能改变 schema 或模型所见说明。 |
| `ConfirmKCPathRequest` | 公开 Schema 合同 | 现行 L542。仅有声明上方注释“确认绑定固定 KC、任务与解法，还须记录可观察表现及不能构成直接证据的情形”。实际生成 OpenAPI 时收集到该模型类。修改类 docstring 可能改变 schema 或模型所见说明。 |
| `ConfirmKCPathResult` | 公开 Schema 合同 | 现行 L552。无定义体 docstring 或紧邻声明的普通注释。实际生成 OpenAPI 时收集到该模型类。修改类 docstring 可能改变 schema 或模型所见说明。 |
| `ConfirmKCPathResponse` | 公开 Schema 合同 | 现行 L556。无定义体 docstring 或紧邻声明的普通注释。实际生成 OpenAPI 时收集到该模型类。修改类 docstring 可能改变 schema 或模型所见说明。 |
| `KCPathView` | 公开 Schema 合同 | 现行 L561。无定义体 docstring 或紧邻声明的普通注释。实际生成 OpenAPI 时收集到该模型类。修改类 docstring 可能改变 schema 或模型所见说明。 |
| `TaskDependencies` | 公开 Schema 合同 | 现行 L575。仅有声明上方注释“方法与知识的来源保留各自版本，解释时可据此追溯已确认的直接检验路径”。实际生成 OpenAPI 时收集到该模型类。修改类 docstring 可能改变 schema 或模型所见说明。 |
| `ExtractDefinition` | 公开 Schema 合同 | 现行 L653。无定义体 docstring 或紧邻声明的普通注释。实际生成 OpenAPI 时收集到该模型类。修改类 docstring 可能改变 schema 或模型所见说明。 |
| `CheckClassification` | 公开 Schema 合同 | 现行 L661。无定义体 docstring 或紧邻声明的普通注释。实际生成 OpenAPI 时收集到该模型类。修改类 docstring 可能改变 schema 或模型所见说明。 |
| `AnalysisAcceptance` | 公开 Schema 合同 | 现行 L669。无定义体 docstring 或紧邻声明的普通注释。实际生成 OpenAPI 时收集到该模型类。修改类 docstring 可能改变 schema 或模型所见说明。 |
| `Finding` | 模型输出或工具合同 | 现行 L674。无定义体 docstring 或紧邻声明的普通注释。实际生成 OpenAPI、模型输出 domain_intake_analysis → AnalysisOutput 时收集到该模型类。修改类 docstring 可能改变 schema 或模型所见说明。 |
| `Assessment` | 模型输出或工具合同 | 现行 L681。无定义体 docstring 或紧邻声明的普通注释。实际生成 OpenAPI、模型输出 domain_intake_analysis → AnalysisOutput 时收集到该模型类。修改类 docstring 可能改变 schema 或模型所见说明。 |
| `DraftDefinition` | 模型输出或工具合同 | 现行 L688。无定义体 docstring 或紧邻声明的普通注释。实际生成 OpenAPI、模型输出 domain_intake_analysis → AnalysisOutput 时收集到该模型类。修改类 docstring 可能改变 schema 或模型所见说明。 |
| `AnalysisOutput` | 模型输出或工具合同 | 现行 L703。仅有声明上方注释“模型输出仅作建议，正式定义或题目实例须由后续入库决定保存”。实际生成 OpenAPI、模型输出 domain_intake_analysis → AnalysisOutput 时收集到该模型类。修改类 docstring 可能改变 schema 或模型所见说明。 |
| `AnalysisReceipt` | 公开 Schema 合同 | 现行 L709。无定义体 docstring 或紧邻声明的普通注释。实际生成 OpenAPI 时收集到该模型类。修改类 docstring 可能改变 schema 或模型所见说明。 |
| `AnalysisArtifactView` | 公开 Schema 合同 | 现行 L716。无定义体 docstring 或紧邻声明的普通注释。实际生成 OpenAPI 时收集到该模型类。修改类 docstring 可能改变 schema 或模型所见说明。 |
| `DomainAnalysisService` | 普通声明／已有 docstring | 现行 L720。定义体首句为“领域分析固定题目和定义版本，保存建议产物，留待后续入库决定”。 |
| `InstanceRef` | 公开 Schema 合同 | 现行 L739。无定义体 docstring 或紧邻声明的普通注释。实际生成 OpenAPI 时收集到该模型类。修改类 docstring 可能改变 schema 或模型所见说明。 |
| `ReferenceSolution` | 公开 Schema 合同 | 现行 L748。无定义体 docstring 或紧邻声明的普通注释。实际生成 OpenAPI 时收集到该模型类。修改类 docstring 可能改变 schema 或模型所见说明。 |
| `TaskInstance` | 公开 Schema 合同 | 现行 L757。仅有声明上方注释“题内参考保留对应解法版本和来源，人工维护实例时据此复核归属”。实际生成 OpenAPI 时收集到该模型类。修改类 docstring 可能改变 schema 或模型所见说明。 |
| `CheckManualInstance` | 公开 Schema 合同 | 现行 L766。无定义体 docstring 或紧邻声明的普通注释。实际生成 OpenAPI 时收集到该模型类。修改类 docstring 可能改变 schema 或模型所见说明。 |
| `IntakeAction` | 公开 Schema 合同 | 现行 L773。仅有声明上方注释“正常处理核对待办修订；连带丢弃子项或补录任务方法需显式确认”。实际生成 OpenAPI 时收集到该模型类。修改类 docstring 可能改变 schema 或模型所见说明。 |
| `IntakeActionResult` | 公开 Schema 合同 | 现行 L790。无定义体 docstring 或紧邻声明的普通注释。实际生成 OpenAPI 时收集到该模型类。修改类 docstring 可能改变 schema 或模型所见说明。 |
| `IntakeActionReceipt` | 公开 Schema 合同 | 现行 L800。无定义体 docstring 或紧邻声明的普通注释。实际生成 OpenAPI 时收集到该模型类。修改类 docstring 可能改变 schema 或模型所见说明。 |
| `InstanceCommand` | 公开 Schema 合同 | 现行 L805。无定义体 docstring 或紧邻声明的普通注释。实际生成 OpenAPI 时收集到该模型类。修改类 docstring 可能改变 schema 或模型所见说明。 |
| `InstanceView` | 公开 Schema 合同 | 现行 L815。无定义体 docstring 或紧邻声明的普通注释。实际生成 OpenAPI 时收集到该模型类。修改类 docstring 可能改变 schema 或模型所见说明。 |
| `InstanceReceipt` | 公开 Schema 合同 | 现行 L821。无定义体 docstring 或紧邻声明的普通注释。实际生成 OpenAPI 时收集到该模型类。修改类 docstring 可能改变 schema 或模型所见说明。 |
| `InstanceList` | 公开 Schema 合同 | 现行 L826。无定义体 docstring 或紧邻声明的普通注释。实际生成 OpenAPI 时收集到该模型类。修改类 docstring 可能改变 schema 或模型所见说明。 |
| `DomainInstanceService` | 普通声明／已有 docstring | 现行 L831。定义体首句为“管理领域题目的固定版本，修订和删除保留可追溯引用”。 |
| `DomainIntakeActions` | 普通声明／已有 docstring | 现行 L851。定义体首句为“将待办决定与适用的领域成员或实例事实共同保存”。 |
| `BookDomainService` | 普通声明／已有 docstring | 现行 L865。定义体首句为“教材发布与领域成员共用调用方提供的事务”。 |

## [server/src/deermind/spaces/domain/relationships.py](../server/src/deermind/spaces/domain/relationships.py)

| 声明 | 用途或说明位置 | 核对依据 |
| --- | --- | --- |
| `Relationship` | 普通声明／仅有上方注释 | 现行 L34。仅有声明上方注释“path 指向定义中的来源字段，错误报告与关系索引共用固定对象引用”。 |
| `references` | 普通声明／已有 docstring | 现行 L40。定义体首句为“将定义中的方法、先导任务及知识依赖还原为有向版本引用”。 |
| `relationship_error` | 普通声明／已有 docstring | 现行 L70。定义体首句为“将关系错误定位到声明依赖的字段，供编辑端找到需修正的引用”。 |
| `apply_references` | 普通声明／已有 docstring | 现行 L155。定义体首句为“与领域对象的版本投影一起维护可回查的引用关系”。 |

## [server/src/deermind/spaces/domain/rich_content.py](../server/src/deermind/spaces/domain/rich_content.py)

| 声明 | 用途或说明位置 | 核对依据 |
| --- | --- | --- |
| `identifiers` | 普通声明／已有 docstring | 现行 L41。定义体首句为“要求同组身份唯一，出错位置保留重复项的下标”。 |
| `FileSource` | 模型输出或工具合同 | 现行 L53。仅有声明上方注释“文件来源绑定字节摘要，事件来源用事件编号、记录号及路径精确定位”。实际生成 OpenAPI、模型输出 material_extraction → MaterialProposal、正文 JSON Schema 时收集到该模型类。修改类 docstring 可能改变 schema 或模型所见说明。 |
| `EventPartSource` | 模型输出或工具合同 | 现行 L59。无定义体 docstring 或紧邻声明的普通注释。实际生成 OpenAPI、模型输出 material_extraction → MaterialProposal、正文 JSON Schema 时收集到该模型类。修改类 docstring 可能改变 schema 或模型所见说明。 |
| `Provenance` | 模型输出或工具合同 | 现行 L86。无定义体 docstring 或紧邻声明的普通注释。实际生成 OpenAPI、模型输出 material_extraction → MaterialProposal、正文 JSON Schema 时收集到该模型类。修改类 docstring 可能改变 schema 或模型所见说明。 |
| `MathNumber` | 模型输出或工具合同 | 现行 L92。无定义体 docstring 或紧邻声明的普通注释。实际生成 OpenAPI、模型输出 material_extraction → MaterialProposal、正文 JSON Schema 时收集到该模型类。修改类 docstring 可能改变 schema 或模型所见说明。 |
| `MathSymbol` | 模型输出或工具合同 | 现行 L98。无定义体 docstring 或紧邻声明的普通注释。实际生成 OpenAPI、模型输出 material_extraction → MaterialProposal、正文 JSON Schema 时收集到该模型类。修改类 docstring 可能改变 schema 或模型所见说明。 |
| `MathGroup` | 模型输出或工具合同 | 现行 L104。仅有声明上方注释“分组和二元运算保留原式结构，顺序由参数列表明确”。实际生成 OpenAPI、模型输出 material_extraction → MaterialProposal、正文 JSON Schema 时收集到该模型类。修改类 docstring 可能改变 schema 或模型所见说明。 |
| `MathBinary` | 模型输出或工具合同 | 现行 L109。无定义体 docstring 或紧邻声明的普通注释。实际生成 OpenAPI、模型输出 material_extraction → MaterialProposal、正文 JSON Schema 时收集到该模型类。修改类 docstring 可能改变 schema 或模型所见说明。 |
| `TextSpan` | 模型输出或工具合同 | 现行 L119。无定义体 docstring 或紧邻声明的普通注释。实际生成 OpenAPI、模型输出 material_extraction → MaterialProposal、正文 JSON Schema 时收集到该模型类。修改类 docstring 可能改变 schema 或模型所见说明。 |
| `MathSpan` | 模型输出或工具合同 | 现行 L124。无定义体 docstring 或紧邻声明的普通注释。实际生成 OpenAPI、模型输出 material_extraction → MaterialProposal、正文 JSON Schema 时收集到该模型类。修改类 docstring 可能改变 schema 或模型所见说明。 |
| `BlankSpan` | 模型输出或工具合同 | 现行 L129。无定义体 docstring 或紧邻声明的普通注释。实际生成 OpenAPI、模型输出 material_extraction → MaterialProposal、正文 JSON Schema 时收集到该模型类。修改类 docstring 可能改变 schema 或模型所见说明。 |
| `Paragraph` | 模型输出或工具合同 | 现行 L134。无定义体 docstring 或紧邻声明的普通注释。实际生成 OpenAPI、模型输出 material_extraction → MaterialProposal、正文 JSON Schema 时收集到该模型类。修改类 docstring 可能改变 schema 或模型所见说明。 |
| `MathLine` | 模型输出或工具合同 | 现行 L138。无定义体 docstring 或紧邻声明的普通注释。实际生成 OpenAPI、模型输出 material_extraction → MaterialProposal、正文 JSON Schema 时收集到该模型类。修改类 docstring 可能改变 schema 或模型所见说明。 |
| `MathSequence` | 模型输出或工具合同 | 现行 L144。无定义体 docstring 或紧邻声明的普通注释。实际生成 OpenAPI、模型输出 material_extraction → MaterialProposal、正文 JSON Schema 时收集到该模型类。修改类 docstring 可能改变 schema 或模型所见说明。 |
| `ProvidedCell` | 模型输出或工具合同 | 现行 L149。无定义体 docstring 或紧邻声明的普通注释。实际生成 OpenAPI、模型输出 material_extraction → MaterialProposal、正文 JSON Schema 时收集到该模型类。修改类 docstring 可能改变 schema 或模型所见说明。 |
| `MissingCell` | 模型输出或工具合同 | 现行 L155。仅有声明上方注释“学生作答留白、原件缺值与无法识读用不同状态，均不冒充已知数值”。实际生成 OpenAPI、模型输出 material_extraction → MaterialProposal、正文 JSON Schema 时收集到该模型类。修改类 docstring 可能改变 schema 或模型所见说明。 |
| `DataColumn` | 模型输出或工具合同 | 现行 L162。无定义体 docstring 或紧邻声明的普通注释。实际生成 OpenAPI、模型输出 material_extraction → MaterialProposal、正文 JSON Schema 时收集到该模型类。修改类 docstring 可能改变 schema 或模型所见说明。 |
| `DataRow` | 模型输出或工具合同 | 现行 L169。无定义体 docstring 或紧邻声明的普通注释。实际生成 OpenAPI、模型输出 material_extraction → MaterialProposal、正文 JSON Schema 时收集到该模型类。修改类 docstring 可能改变 schema 或模型所见说明。 |
| `DataTable` | 模型输出或工具合同 | 现行 L175。仅有声明上方注释“图和表按 data_id 复用这一份带来源的数据，列键也用于核对行与坐标轴”。实际生成 OpenAPI、模型输出 material_extraction → MaterialProposal、正文 JSON Schema 时收集到该模型类。修改类 docstring 可能改变 schema 或模型所见说明。 |
| `check_decimal_cell` | 普通声明／已有 docstring | 现行 L201。定义体首句为“按教材十进制文本格式验证数值，并保留原字段的报错路径”。 |
| `Table` | 模型输出或工具合同 | 现行 L207。无定义体 docstring 或紧邻声明的普通注释。实际生成 OpenAPI、模型输出 material_extraction → MaterialProposal、正文 JSON Schema 时收集到该模型类。修改类 docstring 可能改变 schema 或模型所见说明。 |
| `ChartAxis` | 模型输出或工具合同 | 现行 L212。无定义体 docstring 或紧邻声明的普通注释。实际生成 OpenAPI、模型输出 material_extraction → MaterialProposal、正文 JSON Schema 时收集到该模型类。修改类 docstring 可能改变 schema 或模型所见说明。 |
| `ChartSeries` | 模型输出或工具合同 | 现行 L227。无定义体 docstring 或紧邻声明的普通注释。实际生成 OpenAPI、模型输出 material_extraction → MaterialProposal、正文 JSON Schema 时收集到该模型类。修改类 docstring 可能改变 schema 或模型所见说明。 |
| `Chart` | 模型输出或工具合同 | 现行 L233。无定义体 docstring 或紧邻声明的普通注释。实际生成 OpenAPI、模型输出 material_extraction → MaterialProposal、正文 JSON Schema 时收集到该模型类。修改类 docstring 可能改变 schema 或模型所见说明。 |
| `DiagramObject` | 模型输出或工具合同 | 现行 L268。无定义体 docstring 或紧邻声明的普通注释。实际生成 OpenAPI、模型输出 material_extraction → MaterialProposal、正文 JSON Schema 时收集到该模型类。修改类 docstring 可能改变 schema 或模型所见说明。 |
| `DiagramRelation` | 模型输出或工具合同 | 现行 L274。无定义体 docstring 或紧邻声明的普通注释。实际生成 OpenAPI、模型输出 material_extraction → MaterialProposal、正文 JSON Schema 时收集到该模型类。修改类 docstring 可能改变 schema 或模型所见说明。 |
| `DiagramBox` | 模型输出或工具合同 | 现行 L282。无定义体 docstring 或紧邻声明的普通注释。实际生成 OpenAPI、模型输出 material_extraction → MaterialProposal、正文 JSON Schema 时收集到该模型类。修改类 docstring 可能改变 schema 或模型所见说明。 |
| `DiagramPoint` | 模型输出或工具合同 | 现行 L287。无定义体 docstring 或紧邻声明的普通注释。实际生成 OpenAPI、模型输出 material_extraction → MaterialProposal、正文 JSON Schema 时收集到该模型类。修改类 docstring 可能改变 schema 或模型所见说明。 |
| `DiagramLayout` | 模型输出或工具合同 | 现行 L293。仅有声明上方注释“几何布局与对象及关系分别登记，校验时按身份对应”。实际生成 OpenAPI、模型输出 material_extraction → MaterialProposal、正文 JSON Schema 时收集到该模型类。修改类 docstring 可能改变 schema 或模型所见说明。 |
| `Diagram` | 模型输出或工具合同 | 现行 L299。无定义体 docstring 或紧邻声明的普通注释。实际生成 OpenAPI、模型输出 material_extraction → MaterialProposal、正文 JSON Schema 时收集到该模型类。修改类 docstring 可能改变 schema 或模型所见说明。 |
| `ParagraphBlock` | 模型输出或工具合同 | 现行 L359。无定义体 docstring 或紧邻声明的普通注释。实际生成 OpenAPI、模型输出 material_extraction → MaterialProposal、正文 JSON Schema 时收集到该模型类。修改类 docstring 可能改变 schema 或模型所见说明。 |
| `MathSequenceBlock` | 模型输出或工具合同 | 现行 L364。无定义体 docstring 或紧邻声明的普通注释。实际生成 OpenAPI、模型输出 material_extraction → MaterialProposal、正文 JSON Schema 时收集到该模型类。修改类 docstring 可能改变 schema 或模型所见说明。 |
| `TableBlock` | 模型输出或工具合同 | 现行 L369。无定义体 docstring 或紧邻声明的普通注释。实际生成 OpenAPI、模型输出 material_extraction → MaterialProposal、正文 JSON Schema 时收集到该模型类。修改类 docstring 可能改变 schema 或模型所见说明。 |
| `ChartBlock` | 模型输出或工具合同 | 现行 L374。无定义体 docstring 或紧邻声明的普通注释。实际生成 OpenAPI、模型输出 material_extraction → MaterialProposal、正文 JSON Schema 时收集到该模型类。修改类 docstring 可能改变 schema 或模型所见说明。 |
| `DiagramBlock` | 模型输出或工具合同 | 现行 L379。无定义体 docstring 或紧邻声明的普通注释。实际生成 OpenAPI、模型输出 material_extraction → MaterialProposal、正文 JSON Schema 时收集到该模型类。修改类 docstring 可能改变 schema 或模型所见说明。 |
| `check_sources` | 普通声明／已有 docstring | 现行 L390。定义体首句为“要求各来源编号已在正文的来源清单中声明”。 |
| `check_chart_data` | 普通声明／已有 docstring | 现行 L397。定义体首句为“按图绑定的数据表检查类别、系列与数值列”。 |
| `paragraph` | 普通声明／已有 docstring | 现行 L498。定义体首句为“用单段文本构造指定语义角色的富文本内容”。 |

## [server/src/deermind/spaces/domain/supply.py](../server/src/deermind/spaces/domain/supply.py)

| 声明 | 用途或说明位置 | 核对依据 |
| --- | --- | --- |
| `TaskSupply` | 普通声明／已有 docstring | 现行 L83。定义体首句为“在固定任务与方法范围内选择可用题目，为缺额登记后续生成所需的依据”。 |

## [server/src/deermind/spaces/domain/supply_facts.py](../server/src/deermind/spaces/domain/supply_facts.py)

| 声明 | 用途或说明位置 | 核对依据 |
| --- | --- | --- |
| `SupplyPrepared` | 事件载荷 | 现行 L33。无定义体 docstring 或紧邻声明的普通注释。bootstrap/events.REGISTRATIONS 已登记 DomainTaskSupplyChecked v1、DomainTaskSupplyPrepared v1。EventStore 按 payload_model 校验写入，EventReader 按同一注册读取。声明字段含 trigger_event_id, input_artifact_ref, use_check_refs。 |
| `SupplyBatch` | 事实记录 | 现行 L40。仅有声明上方注释“正式批次保留原触发和实际选中的固定版本，以便等待方重试时定位同一结果”。bootstrap/events.REGISTRATIONS 已登记 DomainTaskSupplyCompleted v1 / domain.supply_batch v1。EventReader 按记录类型和版本选择 record_models 解析正文。 |
| `project` | 普通声明／已有 docstring | 现行 L114。定义体首句为“依供题事实和投影收据保存固定输入或正式批次结果”。 |

## [server/src/deermind/spaces/domain/supply_generation.py](../server/src/deermind/spaces/domain/supply_generation.py)

| 声明 | 用途或说明位置 | 核对依据 |
| --- | --- | --- |
| `Basis` | 内部校验与传输 | 现行 L51。仅有声明上方注释“生成按先前已保存的缺额、任务和允许方法工作，后续复核仍沿该依据”。bootstrap/supply_operation.py L85 SupplyWorkflow.run 使用该类（校验 model_validate_json）。 |
| `reference` | 普通声明／已有 docstring | 现行 L64。定义体首句为“用领域所有者与产物种类标识本次供题输入或结果”。 |
| `record` | 普通声明／已有 docstring | 现行 L69。定义体首句为“将供题事实模型固化为带版本的内联事件记录”。 |
| `GenerateSupply` | 普通声明／已有 docstring | 现行 L79。定义体首句为“对库存缺额按已有供题依据生成、复核并保存正式题目”。 |

## [server/src/deermind/spaces/domain/supply_selection.py](../server/src/deermind/spaces/domain/supply_selection.py)

| 声明 | 用途或说明位置 | 核对依据 |
| --- | --- | --- |
| `EligibleInstance` | 普通声明／已有 docstring | 现行 L12。定义体首句为“将通过筛选的题目版本和该次供题允许使用的题内参考一起返回”。 |

## [server/src/deermind/spaces/evaluation/assessment_models.py](../server/src/deermind/spaces/evaluation/assessment_models.py)

| 声明 | 用途或说明位置 | 核对依据 |
| --- | --- | --- |
| `item` | 普通声明／已有 docstring | 现行 L37。定义体首句为“将标准快照编码为内联事件记录，使用传入的稳定记录编号”。 |
| `validate` | 普通声明／已有 docstring | 现行 L51。定义体首句为“核对整套评估标准记录与事件的模型、提炼版本引用一致”。 |
| `project` | 普通声明／已有 docstring | 现行 L70。定义体首句为“按事件收据更新评估标准的查询快照”。 |
| `save_fact` | 普通声明／已有 docstring | 现行 L91。定义体首句为“在调用方事务中准备并追加评价事件，以作用域序号防止并发错序”。 |
| `store_model` | 普通声明／已有 docstring | 现行 L117。定义体首句为“保存评估标准的事件及投影，返回用于追溯本次变更的事件编号”。 |
| `definitions` | 普通声明／已有 docstring | 现行 L148。定义体首句为“按所选提炼版核对任务、方法和评价方面的覆盖，再生成固定版本的 Claim”。 |
| `publish_claims` | 普通声明／已有 docstring | 现行 L232。定义体首句为“在调用方事务中追加每个 Claim 的事实并更新投影，任一失败均由调用方回滚”。 |
| `read_models` | 普通声明／已有 docstring | 现行 L280。定义体首句为“仅列出指定提炼版本下的标准，按版号从新到旧返回”。 |
| `require_members` | 普通声明／已有 docstring | 现行 L292。定义体首句为“要求目标引用的每个 Claim 修订都属于所选提炼版下同一套已发布标准”。 |

## [server/src/deermind/spaces/evaluation/belief.py](../server/src/deermind/spaces/evaluation/belief.py)

| 声明 | 用途或说明位置 | 核对依据 |
| --- | --- | --- |
| `BeliefParameters` | 普通声明／已有 docstring | 现行 L11。定义体首句为“一组已固定的先验、答错、猜中与学习概率，随算法引用用于可重算的更新”。 |
| `ObservationUpdate` | 普通声明／已有 docstring | 现行 L24。定义体首句为“观测发生后同时提供观测后验与当前估计，后续教学预测只改变后者”。 |
| `validate_parameters` | 普通声明／已有 docstring | 现行 L31。定义体首句为“要求已掌握者的答对概率高于猜中概率，使正证能提高非极端先验的后验”。 |

## [server/src/deermind/spaces/evaluation/conditions.py](../server/src/deermind/spaces/evaluation/conditions.py)

| 声明 | 用途或说明位置 | 核对依据 |
| --- | --- | --- |
| `verify_schema` | 普通声明／已有 docstring | 现行 L124。定义体首句为“要求评价方面声明的条件模式可由本地支持的 Schema 子集确定性校验”。 |

## [server/src/deermind/spaces/evaluation/definition_facts.py](../server/src/deermind/spaces/evaluation/definition_facts.py)

| 声明 | 用途或说明位置 | 核对依据 |
| --- | --- | --- |
| `ClaimVersion` | 事实记录 | 现行 L29。仅有声明上方注释“保存该次修订的完整方法、判据与缺口，旧目标仍可引用历史修订”。bootstrap/events.REGISTRATIONS 已登记 ClaimDefinitionChanged v1 / evaluation.claim_version v1。EventReader 按记录类型和版本选择 record_models 解析正文。 |
| `ClaimChanged` | 事件载荷 | 现行 L40。无定义体 docstring 或紧邻声明的普通注释。bootstrap/events.REGISTRATIONS 已登记 ClaimDefinitionChanged v1。EventStore 按 payload_model 校验写入，EventReader 按同一注册读取。声明字段含 domain_id, task_ref, previous_claim_ref, claim_ref。 |
| `validate` | 普通声明／已有 docstring | 现行 L51。定义体首句为“校验唯一 Claim 版本记录与事件中的任务、领域、修订及请求相符”。 |
| `project` | 普通声明／已有 docstring | 现行 L82。定义体首句为“按已保存的 Claim 事件更新版本快照和当前查询记录”。 |

## [server/src/deermind/spaces/evaluation/definitions.py](../server/src/deermind/spaces/evaluation/definitions.py)

| 声明 | 用途或说明位置 | 核对依据 |
| --- | --- | --- |
| `ClaimDefinitions` | 普通声明／已有 docstring | 现行 L189。定义体首句为“维护任务的完整 Claim 快照，以头修订保护管理端的并发编辑”。 |

## [server/src/deermind/spaces/evaluation/goal_calculation.py](../server/src/deermind/spaces/evaluation/goal_calculation.py)

| 声明 | 用途或说明位置 | 核对依据 |
| --- | --- | --- |
| `CoveredAnswer` | 普通声明／已有 docstring | 现行 L31。定义体首句为“保留同一证据的资格、已知条件与题面核实范围，供目标条件匹配”。 |

## [server/src/deermind/spaces/evaluation/goal_facts.py](../server/src/deermind/spaces/evaluation/goal_facts.py)

| 声明 | 用途或说明位置 | 核对依据 |
| --- | --- | --- |
| `CalculationInput` | 事实记录 | 现行 L28。仅有声明上方注释“记录目标推导时的采用和掌握依据，历史结果可据此重新解释”。bootstrap/events.REGISTRATIONS 已登记 GoalEvaluationCompleted v1 / evaluation.goal_calculation_input v1。EventReader 按记录类型和版本选择 record_models 解析正文。 |
| `GoalCompleted` | 事件载荷 | 现行 L42。无定义体 docstring 或紧邻声明的普通注释。bootstrap/events.REGISTRATIONS 已登记 GoalEvaluationCompleted v1。EventStore 按 payload_model 校验写入，EventReader 按同一注册读取。声明字段含 trigger_event_id, goal_evaluation_ref, target_basis_ref, snapshot_ref。 |
| `validate` | 普通声明／已有 docstring | 现行 L53。定义体首句为“要求目标计算输入与结果成对记录，并与触发和目标依据对应”。 |
| `project` | 普通声明／已有 docstring | 现行 L92。定义体首句为“保存目标计算的历史结果，仅在当时获准应用时更新当前指针”。 |

## [server/src/deermind/spaces/evaluation/goal_results.py](../server/src/deermind/spaces/evaluation/goal_results.py)

| 声明 | 用途或说明位置 | 核对依据 |
| --- | --- | --- |
| `result_ref` | 普通声明／已有 docstring | 现行 L37。定义体首句为“标识一次已经保存的目标评价，独立于空间当前结果指针”。 |
| `GoalResults` | 普通声明／已有 docstring | 现行 L42。定义体首句为“基于已采用的目标和掌握快照计算结果，分别记录历史结果与当前适用性”。 |

## [server/src/deermind/spaces/evaluation/history_conditions.py](../server/src/deermind/spaces/evaluation/history_conditions.py)

| 声明 | 用途或说明位置 | 核对依据 |
| --- | --- | --- |
| `History` | 普通声明／已有 docstring | 现行 L27。定义体首句为“按固定 Claim、方法及方面保存可核实的历史条件和对照题材料”。 |
| `collect` | 普通声明／已有 docstring | 现行 L66。定义体首句为“核对保持期与迁移条件，缺少历史依据时由调用方保留判断为未知”。 |

## [server/src/deermind/spaces/evaluation/input_facts.py](../server/src/deermind/spaces/evaluation/input_facts.py)

| 声明 | 用途或说明位置 | 核对依据 |
| --- | --- | --- |
| `MaterialLocator` | 嵌套数据模型 | 现行 L30。仅有声明上方注释“引用与摘要共同定位触发时所取原文，评价输入另行固定领域版本”。运行时 model_fields 确认 spaces.evaluation.input_facts.EvaluationInput.materials 的类型包含此模型。spaces/evaluation/inputs.py L163 EvaluationInputs.prepare 使用该类（构造）。 |
| `DomainLocator` | 嵌套数据模型 | 现行 L36。无定义体 docstring 或紧邻声明的普通注释。运行时 model_fields 确认 spaces.evaluation.input_facts.EvaluationInput.domain_materials 的类型包含此模型。spaces/evaluation/inputs.py L218 EvaluationInputs._read_domain 使用该类（构造）。声明字段含 ref, source_event_id, sha256。 |
| `CandidateMethod` | 嵌套数据模型 | 现行 L42。无定义体 docstring 或紧邻声明的普通注释。运行时 model_fields 确认 spaces.evaluation.input_facts.CandidateTask.methods 的类型包含此模型。spaces/evaluation/inputs.py L68 candidate_scope 使用该类（构造）。声明字段含 method_ref, chapter_sources。 |
| `CandidateTask` | 嵌套数据模型 | 现行 L48。仅有声明上方注释“候选范围保留原任务、Claim 及可归因的方法版本，后续解释从此范围选择”。运行时 model_fields 确认 spaces.evaluation.input_facts.EvaluationInput.candidate_scope 的类型包含此模型。spaces/evaluation/inputs.py L73 candidate_scope 使用该类（构造）。 |
| `EvaluationInput` | 嵌套数据模型 | 现行 L55。无定义体 docstring 或紧邻声明的普通注释。运行时 model_fields 确认 spaces.evaluation.input_facts.InputRecord.input 的类型包含此模型。spaces/evaluation/inputs.py L151 EvaluationInputs.prepare 使用该类（构造）。声明字段含 adoption_ref, application_ref, target_basis_ref, activity_ref。 |
| `InputRecord` | 事实记录 | 现行 L75。无定义体 docstring 或紧邻声明的普通注释。bootstrap/events.REGISTRATIONS 已登记 EvaluationInputPrepared v1 / evaluation.evaluation_input v1。EventReader 按记录类型和版本选择 record_models 解析正文。声明字段含 input_id, scope_id, trigger_event_id, source_seq。 |
| `InputPrepared` | 事件载荷 | 现行 L86。无定义体 docstring 或紧邻声明的普通注释。bootstrap/events.REGISTRATIONS 已登记 EvaluationInputPrepared v1。EventStore 按 payload_model 校验写入，EventReader 按同一注册读取。声明字段含 evaluation_input_ref, trigger_event_id。 |
| `validate` | 普通声明／已有 docstring | 现行 L91。定义体首句为“核对输入记录的所有者、空间与触发事件，并要求源序号为正”。 |
| `project` | 普通声明／已有 docstring | 现行 L122。定义体首句为“依一次输入准备事实保存有界材料记录，并用应用收据防止重复投影”。 |

## [server/src/deermind/spaces/evaluation/inputs.py](../server/src/deermind/spaces/evaluation/inputs.py)

| 声明 | 用途或说明位置 | 核对依据 |
| --- | --- | --- |
| `EvaluationMaterials` | 普通声明／已有 docstring | 现行 L39。定义体首句为“把同次评价的固定输入、触发原文、领域定义与所用目标汇集供解释读取”。 |
| `find_prepared` | 普通声明／已有 docstring | 现行 L90。定义体首句为“按空间和触发事件找回已冻结的评价输入，供重试复用”。 |
| `EvaluationInputs` | 普通声明／已有 docstring | 现行 L107。定义体首句为“从学习空间的触发事实和采用记录准备有界输入，供同次评价重复读取”。 |

## [server/src/deermind/spaces/evaluation/interpretation.py](../server/src/deermind/spaces/evaluation/interpretation.py)

| 声明 | 用途或说明位置 | 核对依据 |
| --- | --- | --- |
| `QuotedSource` | 模型输出或工具合同 | 现行 L25。仅有声明上方注释“材料编号以本次冻结的清单为准，引文必须能在该材料的正式原文中定位”。实际生成 模型输出 interpret_submission → Interpretation、模型输出 interpret_teaching → Interpretation 时收集到该模型类。修改类 docstring 可能改变 schema 或模型所见说明。 |
| `ExecutionCheck` | 模型输出或工具合同 | 现行 L30。无定义体 docstring 或紧邻声明的普通注释。实际生成 模型输出 interpret_submission → Interpretation、模型输出 interpret_teaching → Interpretation 时收集到该模型类。修改类 docstring 可能改变 schema 或模型所见说明。 |
| `Candidate` | 模型输出或工具合同 | 现行 L38。仅有声明上方注释“候选引用可选分项及其判据，程序另外核查原文、方法归属和资格”。实际生成 模型输出 interpret_submission → Interpretation、模型输出 interpret_teaching → Interpretation 时收集到该模型类。修改类 docstring 可能改变 schema 或模型所见说明。 |
| `Unattributed` | 模型输出或工具合同 | 现行 L49。仅有声明上方注释“保留有原文但无法归属方法的片段，避免将其计为某个方法的证据”。实际生成 模型输出 interpret_submission → Interpretation、模型输出 interpret_teaching → Interpretation 时收集到该模型类。修改类 docstring 可能改变 schema 或模型所见说明。 |
| `TestedScope` | 模型输出或工具合同 | 现行 L54。无定义体 docstring 或紧邻声明的普通注释。实际生成 模型输出 interpret_submission → Interpretation、模型输出 interpret_teaching → Interpretation 时收集到该模型类。修改类 docstring 可能改变 schema 或模型所见说明。 |
| `Interpretation` | 模型输出或工具合同 | 现行 L59。无定义体 docstring 或紧邻声明的普通注释。实际生成 模型输出 interpret_submission → Interpretation、模型输出 interpret_teaching → Interpretation 时收集到该模型类。修改类 docstring 可能改变 schema 或模型所见说明。 |
| `EvidenceSpan` | 嵌套数据模型 | 现行 L67。仅有声明上方注释“核验后改用正式事件片段引用，脱离本轮材料编号仍能回查原话”。运行时 model_fields 确认 spaces.evaluation.mastery_facts.EvidenceRecord.source_spans 的类型包含此模型。spaces/evaluation/interpretation.py L217 _span 使用该类（构造）。 |
| `ConditionFact` | 嵌套数据模型 | 现行 L73。仅有声明上方注释“条件取值与支持它的正式片段绑定，未知和不适用分别保留”。运行时 model_fields 确认 spaces.evaluation.mastery_facts.EvidenceRecord.condition_facts 的类型包含此模型。spaces/evaluation/history_conditions.py L35 _known 使用该类（构造）。 |
| `CheckedEvidence` | 嵌套数据模型 | 现行 L81。仅有声明上方注释“资格与正反证区分保存；教学机会可合格而无作答观测结论”。运行时 model_fields 确认 spaces.evaluation.interpretation_facts.InterpretationRecord.validation 的类型包含此模型。spaces/evaluation/interpretation.py L327 check 使用该类（构造）。 |
| `Choice` | 普通声明／已有 docstring | 现行 L97。定义体首句为“把固定 Claim、方法版本、评价方面和可用判据绑定为一个模型可选分项”。 |

## [server/src/deermind/spaces/evaluation/interpretation_facts.py](../server/src/deermind/spaces/evaluation/interpretation_facts.py)

| 声明 | 用途或说明位置 | 核对依据 |
| --- | --- | --- |
| `InterpretationRecord` | 事实记录 | 现行 L26。仅有声明上方注释“程序核验后的解释与所用评价输入固定绑定，供掌握批次恢复读取”。bootstrap/events.REGISTRATIONS 已登记 EvaluationInterpretationPrepared v1 / evaluation.interpretation v1。EventReader 按记录类型和版本选择 record_models 解析正文。 |
| `InterpretationPrepared` | 事件载荷 | 现行 L36。无定义体 docstring 或紧邻声明的普通注释。bootstrap/events.REGISTRATIONS 已登记 EvaluationInterpretationPrepared v1。EventStore 按 payload_model 校验写入，EventReader 按同一注册读取。声明字段含 interpretation_ref, evaluation_input_ref。 |
| `validate` | 普通声明／已有 docstring | 现行 L41。定义体首句为“核对单份解释的身份、固定输入引用及所属事件”。 |
| `project` | 普通声明／已有 docstring | 现行 L72。定义体首句为“保存程序核验后的解释记录，供掌握更新按同一输入回读”。 |

## [server/src/deermind/spaces/evaluation/mastery.py](../server/src/deermind/spaces/evaluation/mastery.py)

| 声明 | 用途或说明位置 | 核对依据 |
| --- | --- | --- |
| `evidence_record` | 普通声明／已有 docstring | 现行 L36。定义体首句为“将核验后的原文、方法归属与资格绑定到本次源事件和证据批次”。 |
| `calculate_revision` | 普通声明／已有 docstring | 现行 L78。定义体首句为“合格作答可更新观测后验，合格教学机会只推演当前概率”。 |
| `projected_item` | 普通声明／已有 docstring | 现行 L131。定义体首句为“为结果快照合成当前分项，保留最近一次真实观测及其依据”。 |
| `Mastery` | 普通声明／已有 docstring | 现行 L181。定义体首句为“从核验后的作答或教学证据派生信念修订，并发布同一批次的掌握快照”。 |

## [server/src/deermind/spaces/evaluation/mastery_facts.py](../server/src/deermind/spaces/evaluation/mastery_facts.py)

| 声明 | 用途或说明位置 | 核对依据 |
| --- | --- | --- |
| `Subitem` | Pydantic 共用基类 | 现行 L40。仅有声明上方注释“Claim 修订、方法版本与方面共同定位掌握分项，避免合并不同版本的观测”。直接子类 BeliefRevision, EvidenceRecord, MasteryItem 继承字段与校验约束。spaces/evaluation/mastery.py L343 Mastery._result 使用该类（校验 model_validate）。 |
| `EvidenceRecord` | 事实记录 | 现行 L49。无定义体 docstring 或紧邻声明的普通注释。bootstrap/events.REGISTRATIONS 已登记 BeliefEvaluationCompleted v1 / evaluation.evidence v1。EventReader 按记录类型和版本选择 record_models 解析正文。声明字段含 evidence_id, input_ref, interpretation_ref, source_kind。 |
| `BeliefRevision` | 事实记录 | 现行 L69。仅有声明上方注释“一条修订说明哪份证据改变了观测或当前预测，保留前后数值”。bootstrap/events.REGISTRATIONS 已登记 BeliefEvaluationCompleted v1 / evaluation.belief_revision v1。EventReader 按记录类型和版本选择 record_models 解析正文。 |
| `MasteryItem` | 嵌套数据模型 | 现行 L86。无定义体 docstring 或紧邻声明的普通注释。运行时 model_fields 确认 spaces.evaluation.mastery_facts.MasterySnapshot.items 的类型包含此模型。spaces/evaluation/mastery.py L138 projected_item 使用该类（构造）。声明字段含 p_obs, p_current, last_observed_at, belief_revision_ref。 |
| `MasterySnapshot` | 事实记录 | 现行 L98。仅有声明上方注释“快照在同一批次固定各分项状态，以及回查所需的证据与修订”。bootstrap/events.REGISTRATIONS 已登记 BeliefEvaluationCompleted v1 / evaluation.mastery_snapshot v1。EventReader 按记录类型和版本选择 record_models 解析正文。 |
| `BeliefCompleted` | 事件载荷 | 现行 L108。无定义体 docstring 或紧邻声明的普通注释。bootstrap/events.REGISTRATIONS 已登记 BeliefEvaluationCompleted v1。EventStore 按 payload_model 校验写入，EventReader 按同一注册读取。声明字段含 trigger_event_id, input_ref, evidence_refs, belief_revision_refs。 |
| `ref` | 普通声明／已有 docstring | 现行 L118。定义体首句为“构造属于 Evaluation 的证据、信念修订或掌握快照引用”。 |
| `fact` | 普通声明／已有 docstring | 现行 L123。定义体首句为“将已计算的分项或快照编码为本次证据批的内联记录”。 |
| `validate` | 普通声明／已有 docstring | 现行 L140。定义体首句为“逐项核对证据、修订与掌握快照的身份和引用集合”。 |
| `project` | 普通声明／已有 docstring | 现行 L198。定义体首句为“保存证据与信念修订，并按已发布的序号维护掌握头”。 |

## [server/src/deermind/spaces/evaluation/operations.py](../server/src/deermind/spaces/evaluation/operations.py)

| 声明 | 用途或说明位置 | 核对依据 |
| --- | --- | --- |
| `EvaluationOperations` | 普通声明／已有 docstring | 现行 L49。定义体首句为“按空间次序受理评价执行，保存解释证据，并为可恢复的执行提供检查点”。 |

## [server/src/deermind/spaces/evaluation/public.py](../server/src/deermind/spaces/evaluation/public.py)

| 声明 | 用途或说明位置 | 核对依据 |
| --- | --- | --- |
| `ClaimRef` | 公开 Schema 合同 | 现行 L30。无定义体 docstring 或紧邻声明的普通注释。实际生成 OpenAPI 时收集到该模型类。修改类 docstring 可能改变 schema 或模型所见说明。 |
| `AspectDefinition` | 公开 Schema 合同 | 现行 L35。无定义体 docstring 或紧邻声明的普通注释。实际生成 OpenAPI 时收集到该模型类。修改类 docstring 可能改变 schema 或模型所见说明。 |
| `CriterionFields` | Pydantic 共用基类 | 现行 L43。仅有声明上方注释“分别给出通过、未通过和无法判断的依据，核验时须定位实际使用的引文”。直接子类 CriterionDraft, ExecutionCriterion 继承字段与校验约束。 |
| `CriterionDraft` | 公开 Schema 合同 | 现行 L52。无定义体 docstring 或紧邻声明的普通注释。实际生成 OpenAPI 时收集到该模型类。修改类 docstring 可能改变 schema 或模型所见说明。 |
| `ExecutionCriterion` | 公开 Schema 合同 | 现行 L56。无定义体 docstring 或紧邻声明的普通注释。实际生成 OpenAPI 时收集到该模型类。修改类 docstring 可能改变 schema 或模型所见说明。 |
| `AspectRule` | 公开 Schema 合同 | 现行 L61。仅有声明上方注释“目标选取某方面时可提供条件值，按该方面声明的条件模式及默认值解析”。实际生成 OpenAPI 时收集到该模型类。修改类 docstring 可能改变 schema 或模型所见说明。 |
| `MethodDefinition` | 公开 Schema 合同 | 现行 L69。无定义体 docstring 或紧邻声明的普通注释。实际生成 OpenAPI 时收集到该模型类。修改类 docstring 可能改变 schema 或模型所见说明。 |
| `ClaimDefinition` | 公开 Schema 合同 | 现行 L76。仅有声明上方注释“一份 Claim 修订固定任务版本、各方法使用的判据和方面规则”。实际生成 OpenAPI 时收集到该模型类。修改类 docstring 可能改变 schema 或模型所见说明。 |
| `CreateClaim` | 公开 Schema 合同 | 现行 L86。无定义体 docstring 或紧邻声明的普通注释。实际生成 OpenAPI 时收集到该模型类。修改类 docstring 可能改变 schema 或模型所见说明。 |
| `ReviseClaim` | Pydantic 共用基类 | 现行 L96。无定义体 docstring 或紧邻声明的普通注释。直接子类 RemoveCriterion, SaveAspectRule, SaveClaim 继承字段与校验约束。声明字段含 request_id, domain_id, task_ref, claim_id。 |
| `SaveClaim` | 公开 Schema 合同 | 现行 L104。无定义体 docstring 或紧邻声明的普通注释。实际生成 OpenAPI 时收集到该模型类。修改类 docstring 可能改变 schema 或模型所见说明。 |
| `SaveCriterion` | 公开 Schema 合同 | 现行 L111。无定义体 docstring 或紧邻声明的普通注释。实际生成 OpenAPI 时收集到该模型类。修改类 docstring 可能改变 schema 或模型所见说明。 |
| `SetMethodCriteria` | 公开 Schema 合同 | 现行 L116。无定义体 docstring 或紧邻声明的普通注释。实际生成 OpenAPI 时收集到该模型类。修改类 docstring 可能改变 schema 或模型所见说明。 |
| `SaveAspectRule` | 公开 Schema 合同 | 现行 L122。无定义体 docstring 或紧邻声明的普通注释。实际生成 OpenAPI 时收集到该模型类。修改类 docstring 可能改变 schema 或模型所见说明。 |
| `RemoveCriterion` | 公开 Schema 合同 | 现行 L128。无定义体 docstring 或紧邻声明的普通注释。实际生成 OpenAPI 时收集到该模型类。修改类 docstring 可能改变 schema 或模型所见说明。 |
| `ClaimRow` | 公开 Schema 合同 | 现行 L139。无定义体 docstring 或紧邻声明的普通注释。实际生成 OpenAPI 时收集到该模型类。修改类 docstring 可能改变 schema 或模型所见说明。 |
| `ClaimList` | 公开 Schema 合同 | 现行 L146。无定义体 docstring 或紧邻声明的普通注释。实际生成 OpenAPI 时收集到该模型类。修改类 docstring 可能改变 schema 或模型所见说明。 |
| `ClaimView` | 公开 Schema 合同 | 现行 L151。无定义体 docstring 或紧邻声明的普通注释。实际生成 OpenAPI 时收集到该模型类。修改类 docstring 可能改变 schema 或模型所见说明。 |
| `ClaimDetail` | 公开 Schema 合同 | 现行 L157。无定义体 docstring 或紧邻声明的普通注释。实际生成 OpenAPI 时收集到该模型类。修改类 docstring 可能改变 schema 或模型所见说明。 |
| `ClaimResult` | 公开 Schema 合同 | 现行 L161。无定义体 docstring 或紧邻声明的普通注释。实际生成 OpenAPI 时收集到该模型类。修改类 docstring 可能改变 schema 或模型所见说明。 |
| `ClaimReceipt` | 公开 Schema 合同 | 现行 L168。无定义体 docstring 或紧邻声明的普通注释。实际生成 OpenAPI 时收集到该模型类。修改类 docstring 可能改变 schema 或模型所见说明。 |
| `ClaimService` | 普通声明／已有 docstring | 现行 L173。定义体首句为“按任务版本维护 Claim 和方法判据的完整修订”。 |
| `Decision` | Pydantic 共用基类 | 现行 L198。仅有声明上方注释“readiness 描述定义是否就绪，attainment 描述在该定义下观察到的达成程度”。直接子类 AspectDecision, GoalDecision, ItemDecision 继承字段与校验约束。spaces/evaluation/goal_calculation.py L131 _combine 使用该类（构造）。 |
| `AspectDecision` | 公开 Schema 合同 | 现行 L204。无定义体 docstring 或紧邻声明的普通注释。实际生成 OpenAPI 时收集到该模型类。修改类 docstring 可能改变 schema 或模型所见说明。 |
| `MethodDecision` | 公开 Schema 合同 | 现行 L210。无定义体 docstring 或紧邻声明的普通注释。实际生成 OpenAPI 时收集到该模型类。修改类 docstring 可能改变 schema 或模型所见说明。 |
| `ItemDecision` | 公开 Schema 合同 | 现行 L215。无定义体 docstring 或紧邻声明的普通注释。实际生成 OpenAPI 时收集到该模型类。修改类 docstring 可能改变 schema 或模型所见说明。 |
| `GoalDecision` | 公开 Schema 合同 | 现行 L222。无定义体 docstring 或紧邻声明的普通注释。实际生成 OpenAPI 时收集到该模型类。修改类 docstring 可能改变 schema 或模型所见说明。 |
| `GoalEvaluation` | 公开 Schema 合同 | 现行 L227。仅有声明上方注释“计算结果保留触发与目标依据，current_state_applied 单独标明是否更新当前态”。实际生成 OpenAPI 时收集到该模型类。修改类 docstring 可能改变 schema 或模型所见说明。 |
| `EvidenceSummary` | 公开 Schema 合同 | 现行 L239。无定义体 docstring 或紧邻声明的普通注释。实际生成 OpenAPI 时收集到该模型类。修改类 docstring 可能改变 schema 或模型所见说明。 |
| `EvidenceQuote` | 公开 Schema 合同 | 现行 L256。无定义体 docstring 或紧邻声明的普通注释。实际生成 OpenAPI 时收集到该模型类。修改类 docstring 可能改变 schema 或模型所见说明。 |
| `BeliefChange` | 公开 Schema 合同 | 现行 L262。仅有声明上方注释“p_obs 随观测更新，p_current 还可来自教学机会预测，回查时保留算法与参数引用”。实际生成 OpenAPI 时收集到该模型类。修改类 docstring 可能改变 schema 或模型所见说明。 |
| `EvidenceView` | 公开 Schema 合同 | 现行 L272。无定义体 docstring 或紧邻声明的普通注释。实际生成 OpenAPI 时收集到该模型类。修改类 docstring 可能改变 schema 或模型所见说明。 |
| `BeliefView` | 公开 Schema 合同 | 现行 L286。无定义体 docstring 或紧邻声明的普通注释。实际生成 OpenAPI 时收集到该模型类。修改类 docstring 可能改变 schema 或模型所见说明。 |
| `SourceExcerpt` | 公开 Schema 合同 | 现行 L295。无定义体 docstring 或紧邻声明的普通注释。实际生成 OpenAPI 时收集到该模型类。修改类 docstring 可能改变 schema 或模型所见说明。 |
| `BasisView` | 公开 Schema 合同 | 现行 L300。无定义体 docstring 或紧邻声明的普通注释。实际生成 OpenAPI 时收集到该模型类。修改类 docstring 可能改变 schema 或模型所见说明。 |
| `EvaluationBasisService` | 普通声明／已有 docstring | 现行 L311。定义体首句为“在调用方获准读取的学习空间内，按正式结果或源事件回溯证据”。 |
| `EvidenceRule` | 模型输出或工具合同 | 现行 L358。无定义体 docstring 或紧邻声明的普通注释。实际生成 OpenAPI、模型输出 book_assessment → AssessmentBatch 时收集到该模型类。修改类 docstring 可能改变 schema 或模型所见说明。 |
| `MethodStandard` | 模型输出或工具合同 | 现行 L363。无定义体 docstring 或紧邻声明的普通注释。实际生成 OpenAPI、模型输出 book_assessment → AssessmentBatch 时收集到该模型类。修改类 docstring 可能改变 schema 或模型所见说明。 |
| `TaskStandard` | 模型输出或工具合同 | 现行 L371。无定义体 docstring 或紧邻声明的普通注释。实际生成 OpenAPI、模型输出 book_assessment → AssessmentBatch 时收集到该模型类。修改类 docstring 可能改变 schema 或模型所见说明。 |
| `AssessmentBatch` | 模型输出或工具合同 | 现行 L378。无定义体 docstring 或紧邻声明的普通注释。实际生成 模型输出 book_assessment → AssessmentBatch 时收集到该模型类。修改类 docstring 可能改变 schema 或模型所见说明。 |
| `AssessmentModel` | 公开 Schema 合同 | 现行 L383。仅有声明上方注释“整套标准绑定一个教材提炼版本，发布后才能按该套标准选择 Claim”。实际生成 OpenAPI 时收集到该模型类。修改类 docstring 可能改变 schema 或模型所见说明。 |
| `AssessmentCommand` | 公开 Schema 合同 | 现行 L393。无定义体 docstring 或紧邻声明的普通注释。实际生成 OpenAPI 时收集到该模型类。修改类 docstring 可能改变 schema 或模型所见说明。 |

## [server/src/deermind/spaces/evaluation/publication.py](../server/src/deermind/spaces/evaluation/publication.py)

| 声明 | 用途或说明位置 | 核对依据 |
| --- | --- | --- |
| `result_key` | 普通声明／已有 docstring | 现行 L20。定义体首句为“由空间和源触发共同标识已发布的掌握结果，等待方按同一键匹配”。 |
| `check_result` | 普通声明／已有 docstring | 现行 L27。定义体首句为“核对已发布的触发事件及快照引用确属本次评价执行”。 |
| `find_result` | 普通声明／已有 docstring | 现行 L56。定义体首句为“只在指定空间、触发键的正式结果已发布时返回等待匹配”。 |
| `MasteryPublication` | 普通声明／已有 docstring | 现行 L65。定义体首句为“面向已获准空间提供固定掌握快照，只展开调用方所选条目”。 |

## [server/src/deermind/spaces/evaluation/sequence.py](../server/src/deermind/spaces/evaluation/sequence.py)

| 声明 | 用途或说明位置 | 核对依据 |
| --- | --- | --- |
| `SourceEvent` | 内部校验与传输 | 现行 L13。仅有声明上方注释“携带学习空间自己的源序号，完成本次评价后据此推进扫描位置”。spaces/evaluation/sequence.py L57 next_source 使用该类（构造）。 |
| `next_source` | 普通声明／已有 docstring | 现行 L19。定义体首句为“锁住空间游标，在同一事务中选出游标之后最早的可评价事件”。 |
| `begin` | 普通声明／已有 docstring | 现行 L64。定义体首句为“与受理执行共同登记在办源事件，完成前保持扫描位置不动”。 |
| `protect` | 普通声明／已有 docstring | 现行 L75。定义体首句为“锁定游标并确认当前触发身份，防止过期执行发布结果或推进别人的游标”。 |
| `finish` | 普通声明／已有 docstring | 现行 L88。定义体首句为“将扫描位置推进至在办事件；调用方须已核对并锁定该事件的游标”。 |

## [server/src/deermind/spaces/interaction/answer_feedback.py](../server/src/deermind/spaces/interaction/answer_feedback.py)

| 声明 | 用途或说明位置 | 核对依据 |
| --- | --- | --- |
| `AnswerContext` | 普通声明／已有 docstring | 现行 L32。定义体首句为“把已经提交的学生答案与实际使用的题面、轮次及活动关联起来”。 |
| `read_answer_context` | 普通声明／已有 docstring | 现行 L43。定义体首句为“按本轮输入读取已经保存的作答及对应题面，供回复核对”。 |
| `save_submission` | 普通声明／已有 docstring | 现行 L137。定义体首句为“在调用方事务中复核当前题目与轮次，登记作答及适用的收束事件”。 |

## [server/src/deermind/spaces/interaction/blueprints.py](../server/src/deermind/spaces/interaction/blueprints.py)

| 声明 | 用途或说明位置 | 核对依据 |
| --- | --- | --- |
| `validate_blueprint` | 普通声明／已有 docstring | 现行 L46。定义体首句为“校验蓝图的可达性、转移顺序和节点授权，避免活动进入无出口节点”。 |
| `validate_bindings` | 普通声明／已有 docstring | 现行 L87。定义体首句为“校验绑定使用的规则、策略及节点都可在本配置中定位”。 |

## [server/src/deermind/spaces/interaction/chat_lifecycle.py](../server/src/deermind/spaces/interaction/chat_lifecycle.py)

| 声明 | 用途或说明位置 | 核对依据 |
| --- | --- | --- |
| `ask_after_detection` | 普通声明／已有 docstring | 现行 L32。定义体首句为“最后一轮已关闭时，为使用教学指引的活动登记等待反馈的修订”。 |
| `apply_signal` | 普通声明／已有 docstring | 现行 L62。定义体首句为“将有学生原话支持的活动动作转为修订、轮次事实和空间当前活动的更新”。 |

## [server/src/deermind/spaces/interaction/config_facts.py](../server/src/deermind/spaces/interaction/config_facts.py)

| 声明 | 用途或说明位置 | 核对依据 |
| --- | --- | --- |
| `ConfigRevision` | Pydantic 共用基类 | 现行 L37。仅有声明上方注释“蓝图、规则、策略和绑定各有修订身份，解析包引用具体修订”。直接子类 BindingRevision, BlueprintRevision, RuleRevision 继承字段与校验约束。 |
| `BlueprintRevision` | 事实记录 | 现行 L44。无定义体 docstring 或紧邻声明的普通注释。bootstrap/events.REGISTRATIONS 已登记 ActivityConfigSaved v1 / interaction.blueprint_revisions v1。EventReader 按记录类型和版本选择 record_models 解析正文。声明字段含 blueprint_id, definition。 |
| `RuleRevision` | 事实记录 | 现行 L49。无定义体 docstring 或紧邻声明的普通注释。bootstrap/events.REGISTRATIONS 已登记 ActivityConfigSaved v1 / interaction.rule_revisions v1。EventReader 按记录类型和版本选择 record_models 解析正文。声明字段含 rule_id, definition。 |
| `StrategyRevision` | 事实记录 | 现行 L54。无定义体 docstring 或紧邻声明的普通注释。bootstrap/events.REGISTRATIONS 已登记 ActivityConfigSaved v1 / interaction.strategy_revisions v1。EventReader 按记录类型和版本选择 record_models 解析正文。声明字段含 strategy_id, definition。 |
| `BindingRevision` | 事实记录 | 现行 L59。无定义体 docstring 或紧邻声明的普通注释。bootstrap/events.REGISTRATIONS 已登记 ActivityConfigSaved v1 / interaction.binding_revisions v1。EventReader 按记录类型和版本选择 record_models 解析正文。声明字段含 binding_id, definition。 |
| `BoundRef` | 嵌套数据模型 | 现行 L64。无定义体 docstring 或紧邻声明的普通注释。运行时 model_fields 确认 spaces.interaction.config_facts.ResolvedConfig.rule_refs 的类型包含此模型。spaces/interaction/configurations.py L399 ActivityConfigs.save 使用该类（构造）。声明字段含 ref, enabled。 |
| `ResolvedConfig` | 事实记录 | 现行 L70。仅有声明上方注释“保留活动类型与当时组合后的规则、策略、蓝图及绑定，供固定版本回读”。bootstrap/events.REGISTRATIONS 已登记 ActivityConfigSaved v1 / interaction.resolved_configs v1。EventReader 按记录类型和版本选择 record_models 解析正文。 |
| `ActivityConfigSaved` | 事件载荷 | 现行 L80。无定义体 docstring 或紧邻声明的普通注释。bootstrap/events.REGISTRATIONS 已登记 ActivityConfigSaved v1。EventStore 按 payload_model 校验写入，EventReader 按同一注册读取。声明字段含 activity_type, config_kind, definition_ref, config_ref。 |
| `validate` | 普通声明／已有 docstring | 现行 L97。定义体首句为“按操作类型核对对象修订、配置包和绑定引用构成的记录集合”。 |
| `project` | 普通声明／已有 docstring | 现行 L155。定义体首句为“将该事件携带的各个配置修订与解析包写入相应查询表”。 |

## [server/src/deermind/spaces/interaction/configurations.py](../server/src/deermind/spaces/interaction/configurations.py)

| 声明 | 用途或说明位置 | 核对依据 |
| --- | --- | --- |
| `scope_id` | 普通声明／已有 docstring | 现行 L61。定义体首句为“按活动类型确定配置作用域，使该类型的各次修订共享事件顺序”。 |
| `ActivityConfigs` | 普通声明／已有 docstring | 现行 L98。定义体首句为“按活动类型维护配置及其解析包，每次保存保留被替换的修订”。 |

## [server/src/deermind/spaces/interaction/conversation.py](../server/src/deermind/spaces/interaction/conversation.py)

| 声明 | 用途或说明位置 | 核对依据 |
| --- | --- | --- |
| `event_access` | 普通声明／已有 docstring | 现行 L212。定义体首句为“限定本批交互事件的生产者、操作者及学习空间作用域”。 |
| `control_changes` | 普通声明／已有 docstring | 现行 L841。定义体首句为“按所选动作和活动路径计算修订及下一叶活动，供调用方一起保存”。 |
| `return_after_reply` | 普通声明／已有 docstring | 现行 L913。定义体首句为“子活动收束后按原返回点恢复父活动，并准备相应系统消息”。 |

## [server/src/deermind/spaces/interaction/conversation_facts.py](../server/src/deermind/spaces/interaction/conversation_facts.py)

| 声明 | 用途或说明位置 | 核对依据 |
| --- | --- | --- |
| `InputFact` | 事实记录 | 现行 L57。仅有声明上方注释“受理输入与完成结果各自留事实，恢复时仍可追溯原请求”。bootstrap/events.REGISTRATIONS 已登记 InteractionInputAccepted v1 / interaction.inputs v1。EventReader 按记录类型和版本选择 record_models 解析正文。 |
| `InputResultFact` | 事实记录 | 现行 L67。无定义体 docstring 或紧邻声明的普通注释。bootstrap/events.REGISTRATIONS 已登记 InteractionInputCompleted v1 / interaction.input_results v1。EventReader 按记录类型和版本选择 record_models 解析正文。声明字段含 result_id, input_id, step_key, outcome。 |
| `MessageFact` | 事实记录 | 现行 L78。无定义体 docstring 或紧邻声明的普通注释。bootstrap/events.REGISTRATIONS 已登记 ChatMessageRecorded v1 / interaction.messages v1。EventReader 按记录类型和版本选择 record_models 解析正文。声明字段含 message_id, scope_id, message_seq, role。 |
| `ActivitySettings` | Pydantic 共用基类 | 现行 L90。仅有声明上方注释“活动须在旧配置包和课程固定的活动指引中择一，回读时沿相应依据”。直接子类 ActivityFact, ContextFact 继承字段与校验约束。 |
| `ActivityFact` | 事实记录 | 现行 L105。无定义体 docstring 或紧邻声明的普通注释。bootstrap/events.REGISTRATIONS 已登记 ActivityChanged v1 / interaction.activities v1。EventReader 按记录类型和版本选择 record_models 解析正文。声明字段含 activity_id, scope_id, root_id, parent_id。 |
| `ReturnPoint` | 嵌套数据模型 | 现行 L118。仅有声明上方注释“子活动保留父活动引用与原节点，收束时据此恢复”。运行时 model_fields 确认 spaces.interaction.conversation_facts.RevisionFact.return_point 的类型包含此模型。spaces/interaction/conversation.py L712 Conversation.begin 使用该类（构造）。 |
| `RevisionFact` | 事实记录 | 现行 L123。无定义体 docstring 或紧邻声明的普通注释。bootstrap/events.REGISTRATIONS 已登记 ActivityChanged v1 / interaction.activity_revisions v1。EventReader 按记录类型和版本选择 record_models 解析正文。声明字段含 activity_id, revision, node_id, run_state。 |
| `RoundRevision` | 事实记录 | 现行 L136。无定义体 docstring 或紧邻声明的普通注释。bootstrap/events.REGISTRATIONS 已登记 ActivityChanged v1 / interaction.round_revisions v1、DetectionRoundClosed v1 / interaction.round_revisions v1 等3种用途。EventReader 按记录类型和版本选择 record_models 解析正文。声明字段含 round_id, revision, state, reason。 |
| `AssignmentFact` | 事实记录 | 现行 L148。仅有声明上方注释“正式消息的活动归属单独记录，允许按活动回看同一空间的消息”。bootstrap/events.REGISTRATIONS 已登记 MessageAssigned v1 / interaction.message_assignments v1。EventReader 按记录类型和版本选择 record_models 解析正文。 |
| `ContextFact` | 事实记录 | 现行 L156。无定义体 docstring 或紧邻声明的普通注释。bootstrap/events.REGISTRATIONS 已登记 InteractionContextPrepared v1 / interaction.context_bundles v1。EventReader 按记录类型和版本选择 record_models 解析正文。声明字段含 bundle_id, scope_id, run_ref, source_ref。 |
| `DecisionFact` | 事实记录 | 现行 L171。无定义体 docstring 或紧邻声明的普通注释。bootstrap/events.REGISTRATIONS 已登记 InteractionDecisionRecorded v1 / interaction.decision_records v1。EventReader 按记录类型和版本选择 record_models 解析正文。声明字段含 decision_id, scope_id, input_ref, source_trigger_ref。 |
| `ContextPrepared` | 事件载荷 | 现行 L185。无定义体 docstring 或紧邻声明的普通注释。bootstrap/events.REGISTRATIONS 已登记 InteractionContextPrepared v1。EventStore 按 payload_model 校验写入，EventReader 按同一注册读取。声明字段含 subject_ref, outcome, reason_code。 |
| `DecisionRecorded` | 事件载荷 | 现行 L191。无定义体 docstring 或紧邻声明的普通注释。bootstrap/events.REGISTRATIONS 已登记 InteractionDecisionRecorded v1。EventStore 按 payload_model 校验写入，EventReader 按同一注册读取。声明字段含 subject_ref, outcome, reason_code。 |
| `InputAccepted` | 事件载荷 | 现行 L197。无定义体 docstring 或紧邻声明的普通注释。bootstrap/events.REGISTRATIONS 已登记 InteractionInputAccepted v1。EventStore 按 payload_model 校验写入，EventReader 按同一注册读取。声明字段含 input_ref, adoption_ref, acceptance。 |
| `InputCompleted` | 事件载荷 | 现行 L203。无定义体 docstring 或紧邻声明的普通注释。bootstrap/events.REGISTRATIONS 已登记 InteractionInputCompleted v1。EventStore 按 payload_model 校验写入，EventReader 按同一注册读取。声明字段含 input_ref, result_ref, control_result, turn_result。 |
| `MessageRecorded` | 事件载荷 | 现行 L210。无定义体 docstring 或紧邻声明的普通注释。bootstrap/events.REGISTRATIONS 已登记 ChatMessageRecorded v1。EventStore 按 payload_model 校验写入，EventReader 按同一注册读取。声明字段含 message_ref, activity_ref, source_input_ref, source_trigger_ref。 |
| `ActivityChanged` | 事件载荷 | 现行 L218。无定义体 docstring 或紧邻声明的普通注释。bootstrap/events.REGISTRATIONS 已登记 ActivityChanged v1。EventStore 按 payload_model 校验写入，EventReader 按同一注册读取。声明字段含 round_revision_ref, activity_ref, revision_ref, parent_ref。 |
| `MessageAssigned` | 事件载荷 | 现行 L229。无定义体 docstring 或紧邻声明的普通注释。bootstrap/events.REGISTRATIONS 已登记 MessageAssigned v1。EventStore 按 payload_model 校验写入，EventReader 按同一注册读取。声明字段含 message_ref, activity_ref。 |

## [server/src/deermind/spaces/interaction/detection_help.py](../server/src/deermind/spaces/interaction/detection_help.py)

| 声明 | 用途或说明位置 | 核对依据 |
| --- | --- | --- |
| `provided_help_event` | 普通声明／已有 docstring | 现行 L112。定义体首句为“用此前已受理的求助标识定位本次正式帮助及其消息出处”。 |

## [server/src/deermind/spaces/interaction/detection_plans.py](../server/src/deermind/spaces/interaction/detection_plans.py)

| 声明 | 用途或说明位置 | 核对依据 |
| --- | --- | --- |
| `PlanRef` | 嵌套数据模型 | 现行 L39。无定义体 docstring 或紧邻声明的普通注释。运行时 model_fields 确认 spaces.interaction.detection_plans.PlanPrepared.plan_ref 的类型包含此模型。spaces/interaction/detection_plans.py L151 prepared_plan 使用该类（构造）。声明字段含 plan_id, revision。 |
| `PlanRequirement` | 嵌套数据模型 | 现行 L45。仅有声明上方注释“要求固定任务版本与可供题的方法来源，供题批次返回后还会复核”。运行时 model_fields 确认 spaces.interaction.detection_plans.PlanItem.requirement 的类型包含此模型。spaces/interaction/detection_plans.py L262 requirements 使用该类（构造）。 |
| `PlanItem` | 嵌套数据模型 | 现行 L54。无定义体 docstring 或紧邻声明的普通注释。运行时 model_fields 确认 spaces.interaction.detection_plans.PlanRevision.items 的类型包含此模型。spaces/interaction/rounds.py L178 DetectionRounds.open_selected 使用该类（校验 model_validate_json）。声明字段含 item_id, title, requirement, supplied。 |
| `PlanWait` | 嵌套数据模型 | 现行 L61。无定义体 docstring 或紧邻声明的普通注释。运行时 model_fields 确认 spaces.interaction.detection_preparation.PlanWork.groups 的类型包含此模型。spaces/interaction/detection_plans.py L353 register_requirement 使用该类（构造）。声明字段含 requirement, trigger, waiting。 |
| `PlanIdentity` | 事实记录 | 现行 L67。无定义体 docstring 或紧邻声明的普通注释。bootstrap/events.REGISTRATIONS 已登记 DetectionPlanPrepared v1 / interaction.detection_plans v1。EventReader 按记录类型和版本选择 record_models 解析正文。声明字段含 plan_id, activity_id, scope_id, created_at。 |
| `PlanRevision` | 事实记录 | 现行 L75。仅有声明上方注释“固定题单内容按修订保存，开轮和续做的动态位置另由进度记录维护”。bootstrap/events.REGISTRATIONS 已登记 DetectionPlanPrepared v1 / interaction.plan_revisions v1。EventReader 按记录类型和版本选择 record_models 解析正文。 |
| `PlanProgress` | 事实记录 | 现行 L87。无定义体 docstring 或紧邻声明的普通注释。bootstrap/events.REGISTRATIONS 已登记 DetectionPlanCancelled v1 / interaction.plan_progress v1、DetectionPlanPrepared v1 / interaction.plan_progress v1 等5种用途。EventReader 按记录类型和版本选择 record_models 解析正文。声明字段含 plan_id, plan_revision, confirmed_by_input, status。 |
| `PlanPrepared` | 事件载荷 | 现行 L96。无定义体 docstring 或紧邻声明的普通注释。bootstrap/events.REGISTRATIONS 已登记 DetectionPlanPrepared v1。EventStore 按 payload_model 校验写入，EventReader 按同一注册读取。声明字段含 plan_ref, activity_ref, coverage_ref, source_input_ref。 |
| `validate` | 普通声明／已有 docstring | 现行 L159。定义体首句为“核对题单准备事实的身份、固定修订和初始进度三条记录”。 |
| `project` | 普通声明／已有 docstring | 现行 L195。定义体首句为“根据事件登记题单、内容修订与进度，已应用的事件可重放”。 |
| `PlanRequirements` | 普通声明／已有 docstring | 现行 L222。定义体首句为“按目标和方法整理可供题的要求，并保留缺少合法来源的部分”。 |
| `supply_request` | 普通声明／已有 docstring | 现行 L289。定义体首句为“为执行中的单条题单要求派生稳定供题触发号，并固定允许的方法来源”。 |
| `register_requirement` | 普通声明／已有 docstring | 现行 L327。定义体首句为“按该条要求的触发键登记等待，供后续回收同一次供题结果”。 |

## [server/src/deermind/spaces/interaction/detection_preparation.py](../server/src/deermind/spaces/interaction/detection_preparation.py)

| 声明 | 用途或说明位置 | 核对依据 |
| --- | --- | --- |
| `PlanWork` | 内部校验与传输 | 现行 L27。仅有声明上方注释“把单次准备执行与其供题要求及等待身份关联，完成时由这些引用复原结果”。bootstrap/student_operation.py L319 StudentWorkflow._prepare_detection 使用该类（校验 model_validate_json）。 |
| `DetectionPreparation` | 普通声明／已有 docstring | 现行 L34。定义体首句为“按目标要求发起供题并组装待确认题单，开轮须另经确认”。 |

## [server/src/deermind/spaces/interaction/evaluation_basis.py](../server/src/deermind/spaces/interaction/evaluation_basis.py)

| 声明 | 用途或说明位置 | 核对依据 |
| --- | --- | --- |
| `EventLocation` | 内部校验与传输 | 现行 L29。无定义体 docstring 或紧邻声明的普通注释。spaces/interaction/evaluation_basis.py L65 EvaluationFacts._location 使用该类（校验 model_validate_json）。声明字段含 event_type, owner_ref, scope_event_seq。 |
| `HelpBasis` | 内部校验与传输 | 现行 L36。仅有声明上方注释“已提供与未能查证的帮助分别记录，评价据此核对作答独立性”。spaces/interaction/evaluation_basis.py L170 EvaluationFacts._answer 使用该类（校验 model_validate_json）。 |
| `EvaluationFacts` | 普通声明／已有 docstring | 现行 L44。定义体首句为“按空间和触发事件定位作答或教学原文，返回可核查的固定片段”。 |

## [server/src/deermind/spaces/interaction/guide_flow.py](../server/src/deermind/spaces/interaction/guide_flow.py)

| 声明 | 用途或说明位置 | 核对依据 |
| --- | --- | --- |
| `guide_config` | 普通声明／已有 docstring | 现行 L19。定义体首句为“将目标固定的已发布指引绑定到对应活动，身份、类型或版本不符时返回空”。 |

## [server/src/deermind/spaces/interaction/help_facts.py](../server/src/deermind/spaces/interaction/help_facts.py)

| 声明 | 用途或说明位置 | 核对依据 |
| --- | --- | --- |
| `HelpFact` | 事实记录 | 现行 L32。仅有声明上方注释“区分求助受理与实际提供，作答评价可只按已提供的实质帮助核验独立性”。bootstrap/events.REGISTRATIONS 已登记 HelpHandled v1 / interaction.help_facts v1。EventReader 按记录类型和版本选择 record_models 解析正文。 |
| `HelpHandled` | 事件载荷 | 现行 L46。无定义体 docstring 或紧邻声明的普通注释。bootstrap/events.REGISTRATIONS 已登记 HelpHandled v1。EventStore 按 payload_model 校验写入，EventReader 按同一注册读取。声明字段含 help_ref, stage, source_input_ref, classification。 |
| `payload` | 普通声明／已有 docstring | 现行 L55。定义体首句为“按求助阶段组装事实，存在连带题单进度变更时一同携带”。 |
| `validate` | 普通声明／已有 docstring | 现行 L78。定义体首句为“校验求助来源、分类、阶段和关闭引用，核对可选题单取消记录”。 |
| `project` | 普通声明／已有 docstring | 现行 L160。定义体首句为“保存正式求助或提供帮助的事实，同批更新其携带的题单进度”。 |

## [server/src/deermind/spaces/interaction/history.py](../server/src/deermind/spaces/interaction/history.py)

| 声明 | 用途或说明位置 | 核对依据 |
| --- | --- | --- |
| `LifecycleContext` | 普通声明／已有 docstring | 现行 L138。定义体首句为“为动作识别提供当前活动、返回位置和可恢复清单，正式提交时仍须复核”。 |
| `current_round` | 普通声明／已有 docstring | 现行 L182。定义体首句为“回读活动的最近检测轮与题单进度，用剩余项判断能否继续”。 |

## [server/src/deermind/spaces/interaction/learning_materials.py](../server/src/deermind/spaces/interaction/learning_materials.py)

| 声明 | 用途或说明位置 | 核对依据 |
| --- | --- | --- |
| `ReadableMaterial` | 内部校验与传输 | 现行 L44。无定义体 docstring 或紧邻声明的普通注释。spaces/interaction/learning_materials.py L66 模块 使用该类（TypeAdapter 校验合同）。声明字段含 kind, label, reference。 |
| `ReadSection` | 模型输出或工具合同 | 现行 L62。无定义体 docstring 或紧邻声明的普通注释。实际生成 工具参数 student_tools.register → ReadSection 时收集到该模型类。修改类 docstring 可能改变 schema 或模型所见说明。 |
| `selected_reference` | 普通声明／已有 docstring | 现行 L95。定义体首句为“仅允许从本轮已记录引用中按编号取材，同时核对所选工具能读的类型”。 |
| `unavailable` | 普通声明／已有 docstring | 现行 L122。定义体首句为“用统一的未找到结果表示本轮无法补读的材料”。 |

## [server/src/deermind/spaces/interaction/mastery_wait.py](../server/src/deermind/spaces/interaction/mastery_wait.py)

| 声明 | 用途或说明位置 | 核对依据 |
| --- | --- | --- |
| `policy` | 普通声明／已有 docstring | 现行 L29。定义体首句为“等待同空间、同触发的掌握发布，超时保存专门的等待结果引用”。 |
| `MasteryFollowUp` | 内部校验与传输 | 现行 L59。无定义体 docstring 或紧邻声明的普通注释。bootstrap/student_operation.py L243 StudentWorkflow._evaluation_follow_up 使用该类（校验 model_validate_json）。声明字段含 waiting, adoption_id, activity_id, round_id。 |
| `wait_for_mastery` | 普通声明／已有 docstring | 现行 L66。定义体首句为“在末轮已关闭且采用仍一致时登记掌握等待，并保留执行剩余时间”。 |
| `follow_up_context` | 普通声明／已有 docstring | 现行 L129。定义体首句为“按原等待的轮次和采用组织反馈，避免把旧评价用于新的检测”。 |
| `complete_mastery_follow_up` | 普通声明／已有 docstring | 现行 L161。定义体首句为“将指定作答的反馈保存到原回合，轮次已切换时提示其归属”。 |

## [server/src/deermind/spaces/interaction/memory_facts.py](../server/src/deermind/spaces/interaction/memory_facts.py)

| 声明 | 用途或说明位置 | 核对依据 |
| --- | --- | --- |
| `Remember` | 模型输出或工具合同 | 现行 L30。仅有声明上方注释“候选引用学生原话；保存记忆前还需核对引文和未决条目的身份”。实际生成 模型输出 student_conversation → ReplyCandidate 时收集到该模型类。修改类 docstring 可能改变 schema 或模型所见说明。 |
| `Entry` | 内部校验与传输 | 现行 L36。无定义体 docstring 或紧邻声明的普通注释。spaces/interaction/memory_facts.py L164 remember 使用该类（校验 model_validate）。声明字段含 entry_id, type, text, state。 |
| `MemoryRevision` | 事实记录 | 现行 L46。仅有声明上方注释“按活动和类别保留记忆版本、原文出处与基线，更新头时核对连续修订”。bootstrap/events.REGISTRATIONS 已登记 InteractionMemorySaved v1 / interaction.memory_revisions v1。EventReader 按记录类型和版本选择 record_models 解析正文。 |
| `MemorySaved` | 事件载荷 | 现行 L64。无定义体 docstring 或紧邻声明的普通注释。bootstrap/events.REGISTRATIONS 已登记 InteractionMemorySaved v1。EventStore 按 payload_model 校验写入，EventReader 按同一注册读取。声明字段含 memory_ref, activity_ref, kind, source_refs。 |
| `validate` | 普通声明／已有 docstring | 现行 L71。定义体首句为“核对记忆修订属于所引活动、空间和原文，拒绝跨活动写入”。 |
| `read` | 普通声明／已有 docstring | 现行 L103。定义体首句为“按指定空间与活动读取各类记忆的当前头修订”。 |
| `revise` | 普通声明／已有 docstring | 现行 L117。定义体首句为“用前一修订派生新的记忆事件，保留该版所依据的消息原文引用”。 |
| `remember` | 普通声明／已有 docstring | 现行 L150。定义体首句为“逐字核对本轮原话，按记忆条目身份去重或关闭已有问题”。 |
| `project` | 普通声明／已有 docstring | 现行 L193。定义体首句为“追加记忆修订并核对前序头，拒绝乱序事件覆盖活动记忆”。 |

## [server/src/deermind/spaces/interaction/memory_steps.py](../server/src/deermind/spaces/interaction/memory_steps.py)

| 声明 | 用途或说明位置 | 核对依据 |
| --- | --- | --- |
| `SummaryMaterial` | 内部校验与传输 | 现行 L20。仅有声明上方注释“冻结本次摘要的旧消息及前序摘要，晚到的候选须再核对基线”。bootstrap/student_operation.py L288 StudentWorkflow._refresh_memory 使用该类（校验 model_validate_json）。 |
| `prepare` | 普通声明／已有 docstring | 现行 L29。定义体首句为“在本次执行的活动范围内选取已提交的旧消息并限制摘要预算”。 |
| `save` | 普通声明／已有 docstring | 现行 L84。定义体首句为“保存摘要前复核活动及前序版本，避免晚到的摘要覆盖已有修订”。 |
| `remember_from_reply` | 普通声明／已有 docstring | 现行 L143。定义体首句为“从已受理输入和正式回复定位原话，为经核验的记忆提议准备事实”。 |

## [server/src/deermind/spaces/interaction/provision_facts.py](../server/src/deermind/spaces/interaction/provision_facts.py)

| 声明 | 用途或说明位置 | 核对依据 |
| --- | --- | --- |
| `Opportunity` | 事实记录 | 现行 L32。仅有声明上方注释“教学机会按活动和正式提供的内容记录，与客户端呈现报告分别追溯”。bootstrap/events.REGISTRATIONS 已登记 TeachingOpportunityStarted v1 / interaction.teaching_opportunities v1。EventReader 按记录类型和版本选择 record_models 解析正文。 |
| `Closure` | 事实记录 | 现行 L44。仅有声明上方注释“结束机会时固定实际可用的教学片段，以供评价回读”。bootstrap/events.REGISTRATIONS 已登记 TeachingOpportunityClosed v1 / interaction.opportunity_closures v1。EventReader 按记录类型和版本选择 record_models 解析正文。 |
| `Presentation` | 事实记录 | 现行 L55。无定义体 docstring 或紧邻声明的普通注释。bootstrap/events.REGISTRATIONS 已登记 PresentationRecorded v1 / interaction.presentations v1。EventReader 按记录类型和版本选择 record_models 解析正文。声明字段含 presentation_id, scope_id, surface, resource_ref。 |
| `OpportunityStarted` | 事件载荷 | 现行 L65。无定义体 docstring 或紧邻声明的普通注释。bootstrap/events.REGISTRATIONS 已登记 TeachingOpportunityStarted v1。EventStore 按 payload_model 校验写入，EventReader 按同一注册读取。声明字段含 opportunity_ref, activity_ref, adoption_ref。 |
| `OpportunityClosed` | 事件载荷 | 现行 L71。无定义体 docstring 或紧邻声明的普通注释。bootstrap/events.REGISTRATIONS 已登记 TeachingOpportunityClosed v1。EventStore 按 payload_model 校验写入，EventReader 按同一注册读取。声明字段含 opportunity_id, closure_ref, activity_ref, adoption_ref。 |
| `PresentationRecorded` | 事件载荷 | 现行 L81。无定义体 docstring 或紧邻声明的普通注释。bootstrap/events.REGISTRATIONS 已登记 PresentationRecorded v1。EventStore 按 payload_model 校验写入，EventReader 按同一注册读取。声明字段含 presentation_ref, surface, resource_ref, part_refs。 |
| `validate` | 普通声明／已有 docstring | 现行 L88。定义体首句为“区分教学机会、收束和客户端呈现，对照各自所有者核验记录”。 |
| `project` | 普通声明／已有 docstring | 现行 L163。定义体首句为“按事件类型投影教学与呈现事实，保留二者不同的来源”。 |

## [server/src/deermind/spaces/interaction/public.py](../server/src/deermind/spaces/interaction/public.py)

| 声明 | 用途或说明位置 | 核对依据 |
| --- | --- | --- |
| `EvaluationMaterial` | 嵌套数据模型 | 现行 L38。仅有声明上方注释“原文片段保留正式事件引用和摘要，评价解释依这些位置核对引文”。运行时 model_fields 确认 spaces.interaction.public.EvaluationSource.materials 的类型包含此模型。spaces/interaction/evaluation_basis.py L96 EvaluationFacts._parts 使用该类（构造）。 |
| `EvaluationSource` | 内部校验与传输 | 现行 L46。仅有声明上方注释“缺失的轮次、题目或帮助材料单列原因，供评价区分未知和已证实”。spaces/interaction/evaluation_basis.py L219 EvaluationFacts._answer 使用该类（构造）。 |
| `DetectionPlanPart` | 公开 Schema 合同 | 现行 L151。无定义体 docstring 或紧邻声明的普通注释。实际生成 OpenAPI 时收集到该模型类。修改类 docstring 可能改变 schema 或模型所见说明。 |
| `DetectionPlanRef` | 公开 Schema 合同 | 现行 L175。无定义体 docstring 或紧邻声明的普通注释。实际生成 OpenAPI 时收集到该模型类。修改类 docstring 可能改变 schema 或模型所见说明。 |
| `DetectionRoundView` | 公开 Schema 合同 | 现行 L180。无定义体 docstring 或紧邻声明的普通注释。实际生成 OpenAPI 时收集到该模型类。修改类 docstring 可能改变 schema 或模型所见说明。 |
| `CurrentView` | 公开 Schema 合同 | 现行 L199。无定义体 docstring 或紧邻声明的普通注释。实际生成 OpenAPI 时收集到该模型类。修改类 docstring 可能改变 schema 或模型所见说明。 |
| `ActivityPage` | 公开 Schema 合同 | 现行 L203。无定义体 docstring 或紧邻声明的普通注释。实际生成 OpenAPI 时收集到该模型类。修改类 docstring 可能改变 schema 或模型所见说明。 |
| `MessagePage` | 公开 Schema 合同 | 现行 L215。仅有声明上方注释“upper_seq 固定本次回看上界，last_seq 定位已读消息位置”。实际生成 OpenAPI 时收集到该模型类。修改类 docstring 可能改变 schema 或模型所见说明。 |
| `OpenDetectionRound` | 公开 Schema 合同 | 现行 L232。仅有声明上方注释“开轮同时核对当前活动修订与已准备题单版本，避免并发操作开启旧题”。实际生成 OpenAPI 时收集到该模型类。修改类 docstring 可能改变 schema 或模型所见说明。 |
| `ActivityControlResult` | 公开 Schema 合同 | 现行 L240。无定义体 docstring 或紧邻声明的普通注释。实际生成 OpenAPI 时收集到该模型类。修改类 docstring 可能改变 schema 或模型所见说明。 |
| `ActivityControlReceipt` | 公开 Schema 合同 | 现行 L246。无定义体 docstring 或紧邻声明的普通注释。实际生成 OpenAPI 时收集到该模型类。修改类 docstring 可能改变 schema 或模型所见说明。 |
| `RetryLearningWork` | 公开 Schema 合同 | 现行 L281。无定义体 docstring 或紧邻声明的普通注释。实际生成 OpenAPI 时收集到该模型类。修改类 docstring 可能改变 schema 或模型所见说明。 |
| `AnswerInput` | 公开 Schema 合同 | 现行 L286。无定义体 docstring 或紧邻声明的普通注释。实际生成 OpenAPI 时收集到该模型类。修改类 docstring 可能改变 schema 或模型所见说明。 |
| `AnswerCommand` | 公开 Schema 合同 | 现行 L290。无定义体 docstring 或紧邻声明的普通注释。实际生成 OpenAPI 时收集到该模型类。修改类 docstring 可能改变 schema 或模型所见说明。 |
| `PrepareDetectionCommand` | 公开 Schema 合同 | 现行 L300。无定义体 docstring 或紧邻声明的普通注释。实际生成 OpenAPI 时收集到该模型类。修改类 docstring 可能改变 schema 或模型所见说明。 |
| `AnswerReceipt` | 公开 Schema 合同 | 现行 L305。仅有声明上方注释“提交事实、结果等待键和反馈执行分别定位，提交成功后反馈可能仍在处理中”。实际生成 OpenAPI 时收集到该模型类。修改类 docstring 可能改变 schema 或模型所见说明。 |
| `StudentTurnService` | 普通声明／已有 docstring | 现行 L331。定义体首句为“按学生身份和空间当前输入受理交流、检测准备和作答”。 |
| `DetectionRoundService` | 普通声明／已有 docstring | 现行 L366。定义体首句为“按已准备的题单开启或继续一轮正式检测”。 |
| `PresentationCommand` | 公开 Schema 合同 | 现行 L380。仅有声明上方注释“客户端上报指定消息片段的呈现情况，服务端按消息归属与呈现编号核对”。实际生成 OpenAPI 时收集到该模型类。修改类 docstring 可能改变 schema 或模型所见说明。 |
| `PresentationReceipt` | 公开 Schema 合同 | 现行 L388。无定义体 docstring 或紧邻声明的普通注释。实际生成 OpenAPI 时收集到该模型类。修改类 docstring 可能改变 schema 或模型所见说明。 |
| `Fallback` | 公开 Schema 合同 | 现行 L433。无定义体 docstring 或紧邻声明的普通注释。实际生成 OpenAPI 时收集到该模型类。修改类 docstring 可能改变 schema 或模型所见说明。 |
| `BlueprintNode` | 公开 Schema 合同 | 现行 L438。无定义体 docstring 或紧邻声明的普通注释。实际生成 OpenAPI 时收集到该模型类。修改类 docstring 可能改变 schema 或模型所见说明。 |
| `RequiredFact` | 公开 Schema 合同 | 现行 L449。无定义体 docstring 或紧邻声明的普通注释。实际生成 OpenAPI 时收集到该模型类。修改类 docstring 可能改变 schema 或模型所见说明。 |
| `Transition` | 公开 Schema 合同 | 现行 L457。仅有声明上方注释“程序事实与语义条件分别核对，要求证据时转移还须有原文引文”。实际生成 OpenAPI 时收集到该模型类。修改类 docstring 可能改变 schema 或模型所见说明。 |
| `BlueprintDefinition` | 公开 Schema 合同 | 现行 L470。无定义体 docstring 或紧邻声明的普通注释。实际生成 OpenAPI 时收集到该模型类。修改类 docstring 可能改变 schema 或模型所见说明。 |
| `RuleDefinition` | 公开 Schema 合同 | 现行 L476。无定义体 docstring 或紧邻声明的普通注释。实际生成 OpenAPI 时收集到该模型类。修改类 docstring 可能改变 schema 或模型所见说明。 |
| `StrategyDefinition` | 公开 Schema 合同 | 现行 L486。无定义体 docstring 或紧邻声明的普通注释。实际生成 OpenAPI 时收集到该模型类。修改类 docstring 可能改变 schema 或模型所见说明。 |
| `LocalBinding` | 公开 Schema 合同 | 现行 L498。无定义体 docstring 或紧邻声明的普通注释。实际生成 OpenAPI 时收集到该模型类。修改类 docstring 可能改变 schema 或模型所见说明。 |
| `BindingDefinition` | 公开 Schema 合同 | 现行 L503。无定义体 docstring 或紧邻声明的普通注释。实际生成 OpenAPI 时收集到该模型类。修改类 docstring 可能改变 schema 或模型所见说明。 |
| `SaveBase` | Pydantic 共用基类 | 现行 L509。无定义体 docstring 或紧邻声明的普通注释。直接子类 SaveBinding, SaveBlueprint, SaveRule 继承字段与校验约束。声明字段含 request_id, config_ref, expected_revision。 |
| `SaveBlueprint` | 公开 Schema 合同 | 现行 L515。无定义体 docstring 或紧邻声明的普通注释。实际生成 OpenAPI 时收集到该模型类。修改类 docstring 可能改变 schema 或模型所见说明。 |
| `SaveRule` | 公开 Schema 合同 | 现行 L520。无定义体 docstring 或紧邻声明的普通注释。实际生成 OpenAPI 时收集到该模型类。修改类 docstring 可能改变 schema 或模型所见说明。 |
| `SaveStrategy` | 公开 Schema 合同 | 现行 L525。无定义体 docstring 或紧邻声明的普通注释。实际生成 OpenAPI 时收集到该模型类。修改类 docstring 可能改变 schema 或模型所见说明。 |
| `SaveBinding` | 公开 Schema 合同 | 现行 L530。无定义体 docstring 或紧邻声明的普通注释。实际生成 OpenAPI 时收集到该模型类。修改类 docstring 可能改变 schema 或模型所见说明。 |
| `BoundRule` | 公开 Schema 合同 | 现行 L540。无定义体 docstring 或紧邻声明的普通注释。实际生成 OpenAPI 时收集到该模型类。修改类 docstring 可能改变 schema 或模型所见说明。 |
| `BoundStrategy` | 公开 Schema 合同 | 现行 L545。无定义体 docstring 或紧邻声明的普通注释。实际生成 OpenAPI 时收集到该模型类。修改类 docstring 可能改变 schema 或模型所见说明。 |
| `ResolvedActivityConfig` | 公开 Schema 合同 | 现行 L551。仅有声明上方注释“解析包固定蓝图、绑定及规则策略的修订，使活动可重读当时的行为约束”。实际生成 OpenAPI 时收集到该模型类。修改类 docstring 可能改变 schema 或模型所见说明。 |
| `ConfigView` | 公开 Schema 合同 | 现行 L561。无定义体 docstring 或紧邻声明的普通注释。实际生成 OpenAPI 时收集到该模型类。修改类 docstring 可能改变 schema 或模型所见说明。 |
| `ConfigResult` | 公开 Schema 合同 | 现行 L568。无定义体 docstring 或紧邻声明的普通注释。实际生成 OpenAPI 时收集到该模型类。修改类 docstring 可能改变 schema 或模型所见说明。 |
| `ConfigReceipt` | 公开 Schema 合同 | 现行 L575。无定义体 docstring 或紧邻声明的普通注释。实际生成 OpenAPI 时收集到该模型类。修改类 docstring 可能改变 schema 或模型所见说明。 |
| `ActivityConfigService` | 普通声明／已有 docstring | 现行 L580。定义体首句为“按活动类型保存蓝图、规则、策略及其绑定，版本可固定回读”。 |

## [server/src/deermind/spaces/interaction/reply_candidate.py](../server/src/deermind/spaces/interaction/reply_candidate.py)

| 声明 | 用途或说明位置 | 核对依据 |
| --- | --- | --- |
| `ReplyCandidate` | 模型输出或工具合同 | 现行 L27。仅有声明上方注释“模型只能提议措辞与动作，结束活动、开轮及记忆保存由程序复核后执行”。实际生成 模型输出 student_conversation → ReplyCandidate 时收集到该模型类。修改类 docstring 可能改变 schema 或模型所见说明。 |

## [server/src/deermind/spaces/interaction/round_facts.py](../server/src/deermind/spaces/interaction/round_facts.py)

| 声明 | 用途或说明位置 | 核对依据 |
| --- | --- | --- |
| `Round` | 事实记录 | 现行 L36。仅有声明上方注释“轮次固定题单、题目使用与活动，开闭状态另由有序修订维护”。bootstrap/events.REGISTRATIONS 已登记 DetectionRoundStarted v1 / interaction.detection_rounds v1。EventReader 按记录类型和版本选择 record_models 解析正文。 |
| `RoundStarted` | 事件载荷 | 现行 L46。无定义体 docstring 或紧邻声明的普通注释。bootstrap/events.REGISTRATIONS 已登记 DetectionRoundStarted v1。EventStore 按 payload_model 校验写入，EventReader 按同一注册读取。声明字段含 round_ref, activity_ref, plan_ref, task_use_ref。 |
| `RoundClosed` | 事件载荷 | 现行 L54。无定义体 docstring 或紧邻声明的普通注释。bootstrap/events.REGISTRATIONS 已登记 DetectionRoundClosed v1。EventStore 按 payload_model 校验写入，EventReader 按同一注册读取。声明字段含 round_ref, revision_ref, reason, submission_ref。 |
| `validate` | 普通声明／已有 docstring | 现行 L61。定义体首句为“核对开轮事件、题目使用、轮次修订与题单进度一致”。 |
| `validate_close` | 普通声明／已有 docstring | 现行 L107。定义体首句为“核对关闭原因及作答引用，并确认剩余题单进度随该轮收束”。 |
| `PlanCancelled` | 事件载荷 | 现行 L214。无定义体 docstring 或紧邻声明的普通注释。bootstrap/events.REGISTRATIONS 已登记 DetectionPlanCancelled v1。EventStore 按 payload_model 校验写入，EventReader 按同一注册读取。声明字段含 plan_ref, activity_ref, source_input_ref。 |
| `validate_cancel` | 普通声明／已有 docstring | 现行 L220。定义体首句为“只接受与本次题单和修订相符的取消记录”。 |
| `project` | 普通声明／已有 docstring | 现行 L298。定义体首句为“把开轮和闭轮事实投影为轮次记录、修订和题单进度”。 |
| `project_progress` | 普通声明／已有 docstring | 现行 L326。定义体首句为“更新固定题单的当前进度，使用调用方的事务连接”。 |

## [server/src/deermind/spaces/interaction/rounds.py](../server/src/deermind/spaces/interaction/rounds.py)

| 声明 | 用途或说明位置 | 核对依据 |
| --- | --- | --- |
| `OpenedRound` | 普通声明／已有 docstring | 现行 L41。定义体首句为“将待提交的开轮事件与学生输入、呈现消息和新轮次的身份一起交给调用方”。 |
| `DetectionRounds` | 普通声明／已有 docstring | 现行 L51。定义体首句为“将已确认题单中的下一道题绑定到正式检测轮，并保存使用记录”。 |

## [server/src/deermind/spaces/interaction/supply_wait.py](../server/src/deermind/spaces/interaction/supply_wait.py)

| 声明 | 用途或说明位置 | 核对依据 |
| --- | --- | --- |
| `policy` | 普通声明／已有 docstring | 现行 L16。定义体首句为“只接受 Domain 发布的本次供题结果，超时另返回等待引用”。 |

## [server/src/deermind/spaces/interaction/task_facts.py](../server/src/deermind/spaces/interaction/task_facts.py)

| 声明 | 用途或说明位置 | 核对依据 |
| --- | --- | --- |
| `TaskUseFact` | 事实记录 | 现行 L31。仅有声明上方注释“同一题目版本的每次实际使用有独立身份，作答按该次使用定位题面”。bootstrap/events.REGISTRATIONS 已登记 TaskUseCreated v1 / interaction.task_uses v1。EventReader 按记录类型和版本选择 record_models 解析正文。 |
| `SubmissionFact` | 事实记录 | 现行 L46。无定义体 docstring 或紧邻声明的普通注释。bootstrap/events.REGISTRATIONS 已登记 AnswerSubmitted v1 / interaction.submissions v1。EventReader 按记录类型和版本选择 record_models 解析正文。声明字段含 submission_id, scope_id, source_input_ref, task_use_ref。 |
| `AnswerFeedbackFact` | 事实记录 | 现行 L61。仅有声明上方注释“反馈关联原提交与所用题目，供回查当时的判断及限制”。bootstrap/events.REGISTRATIONS 已登记 AnswerFeedbackPrepared v1 / interaction.answer_feedback v1。EventReader 按记录类型和版本选择 record_models 解析正文。 |
| `TaskUseCreated` | 事件载荷 | 现行 L72。无定义体 docstring 或紧邻声明的普通注释。bootstrap/events.REGISTRATIONS 已登记 TaskUseCreated v1。EventStore 按 payload_model 校验写入，EventReader 按同一注册读取。声明字段含 task_use_ref, activity_ref, round_ref, plan_ref。 |
| `AnswerSubmitted` | 事件载荷 | 现行 L80。无定义体 docstring 或紧邻声明的普通注释。bootstrap/events.REGISTRATIONS 已登记 AnswerSubmitted v1。EventStore 按 payload_model 校验写入，EventReader 按同一注册读取。声明字段含 submission_ref, task_use_ref, activity_ref, round_ref。 |
| `AnswerFeedbackPrepared` | 事件载荷 | 现行 L90。无定义体 docstring 或紧邻声明的普通注释。bootstrap/events.REGISTRATIONS 已登记 AnswerFeedbackPrepared v1。EventStore 按 payload_model 校验写入，EventReader 按同一注册读取。声明字段含 feedback_ref, submission_ref, source_input_ref。 |
| `validate` | 普通声明／已有 docstring | 现行 L96。定义体首句为“核对题目呈现、学生提交与反馈的各自记录身份及空间归属”。 |
| `project` | 普通声明／已有 docstring | 现行 L151。定义体首句为“依事实类型分别保存题目使用、正式作答或反馈记录”。 |

## [server/src/deermind/spaces/interaction/teaching_flow.py](../server/src/deermind/spaces/interaction/teaching_flow.py)

| 声明 | 用途或说明位置 | 核对依据 |
| --- | --- | --- |
| `ConditionCheck` | 模型输出或工具合同 | 现行 L18。无定义体 docstring 或紧邻声明的普通注释。实际生成 模型输出 student_conversation → ReplyCandidate 时收集到该模型类。修改类 docstring 可能改变 schema 或模型所见说明。 |
| `RuleCheck` | 模型输出或工具合同 | 现行 L24。无定义体 docstring 或紧邻声明的普通注释。实际生成 模型输出 student_conversation → ReplyCandidate 时收集到该模型类。修改类 docstring 可能改变 schema 或模型所见说明。 |
| `TeachingProposal` | 模型输出或工具合同 | 现行 L31。仅有声明上方注释“模型只提出蓝图动作、条件与规则判断；程序逐项复核后才可推进节点”。实际生成 模型输出 student_conversation → ReplyCandidate 时收集到该模型类。修改类 docstring 可能改变 schema 或模型所见说明。 |
| `TeachingDecision` | 普通声明／已有 docstring | 现行 L40。定义体首句为“保存核验后允许的动作、命中转移或回退原因”。 |

## [server/src/deermind/spaces/interaction/teaching_opportunities.py](../server/src/deermind/spaces/interaction/teaching_opportunities.py)

| 声明 | 用途或说明位置 | 核对依据 |
| --- | --- | --- |
| `started` | 普通声明／已有 docstring | 现行 L16。定义体首句为“将正式活动、采用和触发输入绑定为一次教学机会的开始事实”。 |
| `opened` | 普通声明／已有 docstring | 现行 L43。定义体首句为“在所选空间的活动中读取尚未关闭的教学机会”。 |
| `closed` | 普通声明／已有 docstring | 现行 L57。定义体首句为“仅从正式讲解或答疑消息构造教学闭环依据，无可引原文时返回空”。 |

## [server/src/deermind/spaces/interaction/teaching_questions.py](../server/src/deermind/spaces/interaction/teaching_questions.py)

| 声明 | 用途或说明位置 | 核对依据 |
| --- | --- | --- |
| `TeachingQuestion` | 模型输出或工具合同 | 现行 L31。仅有声明上方注释“候选提出题目用途及任务，供题范围还须与本空间的选课依据核对”。实际生成 模型输出 student_conversation → ReplyCandidate 时收集到该模型类。修改类 docstring 可能改变 schema 或模型所见说明。 |
| `TeachingCard` | 内部校验与传输 | 现行 L37。仅有声明上方注释“将供题返回的固定题目和方法绑定到展示片段，供正式呈现事件引用”。bootstrap/student_operation.py L672 StudentActivities._read_card 使用该类（构造）。 |
| `question_trigger` | 普通声明／已有 docstring | 现行 L75。定义体首句为“用当前执行身份派生教学供题触发号，重试可找到同一批次”。 |
| `wait_for_question` | 普通声明／已有 docstring | 现行 L80。定义体首句为“按采用快照中的任务与方法登记供题及其等待，时间不足时放弃”。 |
| `presented_card` | 普通声明／已有 docstring | 现行 L165。定义体首句为“将题卡、固定题目和实际呈现消息绑定为本次题目使用事实”。 |
| `request_question` | 普通声明／已有 docstring | 现行 L211。定义体首句为“在持锁复核活动后发起例题或练习供题，等待使用原输入的触发身份”。 |

## [server/src/deermind/spaces/interaction/turn_result.py](../server/src/deermind/spaces/interaction/turn_result.py)

| 声明 | 用途或说明位置 | 核对依据 |
| --- | --- | --- |
| `Reply` | 普通声明／已有 docstring | 现行 L49。定义体首句为“普通回复可携带已准备的题卡或题单，以及本条消息的活动归属”。 |
| `TeachingReply` | 普通声明／已有 docstring | 现行 L58。定义体首句为“教学回复附带待核验的记忆建议，正式记忆在同一轮保存时决定”。 |
| `finalize_turn` | 普通声明／已有 docstring | 现行 L241。定义体首句为“异常或取消时登记终态，只在仍属该执行时释放当前输入”。 |
| `reply_step` | 普通声明／已有 docstring | 现行 L264。定义体首句为“首次回复沿用 reply 步骤键，重试将尝试号纳入键以区分结果”。 |
| `set_active_input` | 普通声明／已有 docstring | 现行 L272。定义体首句为“在当前事务中更新空间的输入占用，供受理或释放时使用”。 |

