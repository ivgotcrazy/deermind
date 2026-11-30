# M1 注释专项逐文件自查

基线提交 `85af59e`。以 Git 受控清单为界，共 683 个文件有逐项记录，其中 382 个文件已修改，225 个核对后保留，75 个属于运行资源、生成物或锁文件，另有 1 个文件有单独勘误。其余 97 个受控文件为历史文档和图片。

[905 个后端声明的核对依据](M1-Comment-Symbols-2026-11-30.md) · [前次排版和静态检查记录](M1-Review-2026-11-30.md)

## 可从这四处开始评审

| 文件 | 现在能从实现处看清的原因 |
| --- | --- |
| [活动指引保存](../server/src/deermind/product/learning/catalog.py) | 两个新版本各有自己的行 ID，必须按同一指引系列排定版本号。管理员没收到响应而重试时，服务先辨认已经保存的内容，再判断是否与别人的编辑冲突。 |
| [账号登录](../server/src/deermind/product/accounts/auth.py) | 账号失败次数与来源尝试次数的计数口径不同。不存在的账号也执行一次占位散列校验，以减小响应耗时差异。删掉了原注释中“耗时一致”的承诺。 |
| [学生工作台](../clients/src/student/layouts/LearningWorkspace.vue) | 学生连续切换活动时，旧请求可能最后才返回；只有当前选中活动的结果能更新聊天和滚动位置。 |
| [开发库重置](../scripts/reset-local-db.py) | 在停止写入前先确认镜像内的迁移与工作区一致。重建后验证账号和空库状态，成功才恢复 API 和 Worker，发生异常时只清理临时维护 Pod。 |

## 公开说明与受保护的文件

- 原清单的 905 个模块级声明按路径和名称与当前源码逐一对应，复核了调用者、登记位置和说明的读取方式。234 项使用声明上方的普通注释。345 项没有独立 docstring 或紧邻声明的注释，明细记录了它们的合同、字段、实际消费者或源码摘要约束。其余声明有定义体说明。明细中的行号按本次工作区记录。
- 49 个 Alembic 版本文件逐一核对。开发库重置按文件名和全文计算迁移摘要。改写老迁移的注释也会使当前镜像无法通过预检，因此保留原文件。
- 账号投影重建也对装配入口和 14 个被导入模块的源码字节取摘要，均保留原文件。这里有一处勘误：[账号重建](../server/src/deermind/product/accounts/rebuild.py)的异常分支写着“事务由外层回滚”。实际是内层保存点回滚副本及替换操作，连接有效时，外层事务提交失败结果。上方保存点处的注释准确。
- 版本化 Prompt 会作为模型输入，生成合同和依赖锁由工具维护。在这些文件中插入解释文字会改变输入或生成结果。

## 自查中发现的业务问题

1. **同一评价里的矛盾判据可能成为正向证据。** 用已有作答评价夹具给同一候选的同一判据分别传入 `met` 和 `not_met`。经正式检查函数得到 `eligible / positive`。该分支收集“达成”的判据编号，另一条相反判定未抵消它。建议单独补回归，明确这种情况应记为未知。见[评价解释](../server/src/deermind/spaces/evaluation/interpretation.py)。
2. **一个任务可用的历史可能被同空间其他任务挤出。** 查询以学习空间、证据资格和来源序号取最多 101 条。超过 100 条即返回空历史，按判据和方法筛选是在这之后。因而某项任务即使只有少量相关证据，也可能得不到保持或迁移条件。这是代码走查结论。见[历史评价条件](../server/src/deermind/spaces/evaluation/history_conditions.py)。

## 验证记录

| 检查 | 最终结果 |
| --- | --- |
| 可执行内容 | 242 个 Python 文件与基线逐一比较，去掉文档串后语法树相同，工具指令相同。131 个 JS、TS、Vue 和 CSS 文件核对了脚本语法、模板编译结果或样式规则，结果相同。 |
| 对外合同 | 实际导出 OpenAPI、富文本 Schema 并校验前端生成类型。另在基线和整改版分别导入服务端模块，对比 591 个 Pydantic 类的输入和输出 Schema（共 1,182 份），以及 6 个命令的帮助文本，两次完全一致。 |
| 工程检查与构建 | `bash scripts/check.sh` 与 `bash scripts/check.sh browser` 通过；含 Ruff、Pyright、导入边界、Shell、前端格式和类型检查、Helm 离线渲染。正式客户端构建通过，Vite 仍有产物分块超过 500 kB 的提示。 |
| 本地回归 | `bash scripts/test.sh local` 通过 8 项质量规则、4 项部署入口、118 项后端测试。另跑 3 项开发库重置失败用例，共 133 项通过。前端既有实时连接单测通过。 |
| 运行边界 | 使用现有 WSL 工具链，在临时目录装入 Git 清单中的当前工作区文件并从中导入源码。一次预跑的 Helm 测试在 60 秒超时，原命令复测成功，最终全组按原时限通过。本轮未部署、重启 K3s 或发出真实模型请求。 |

本机原始输出保存于 `src/m1/.artifacts/m1-review/comment-*.log`。本报告和 905 项明细随代码库保存。

## 检查范围

| 目录 | 已改文件 | 核对文件总数 |
| --- | ---: | ---: |
| Vue 客户端 | 102 | 113 |
| 后端 · __init__.py | 1 | 1 |
| 后端 · abstractions | 14 | 18 |
| 后端 · bootstrap | 22 | 26 |
| 后端 · entrypoints | 21 | 22 |
| 后端 · foundation | 38 | 46 |
| 后端 · infrastructure | 10 | 15 |
| 后端 · product | 45 | 68 |
| 后端 · spaces | 72 | 130 |
| 后端单元测试 | 7 | 30 |
| 工具、配置与生成合同 | 3 | 22 |
| 数据库迁移 | 0 | 50 |
| 测试 · browser | 28 | 57 |
| 测试 · deployment | 4 | 7 |
| 测试 · migrations | 4 | 34 |
| 测试 · quality | 1 | 1 |
| 脚本 | 2 | 10 |
| 部署 | 8 | 33 |

## Vue 客户端

| 文件 | 结论 | 核对内容 |
| --- | --- | --- |
| [clients/admin/index.html](../clients/admin/index.html) | 已核对 | 管理端标题与 main.ts 入口一一对应，HTML 自身已标明用途。 |
| [clients/components.json](../clients/components.json) | 已核对 | 工具 Schema 与学生端控件路径已明确，保留有效 JSON，不插入注释。 |
| [clients/design-qa.md](../clients/design-qa.md) | 保留原件 | 设计评审已注明桌面、手机实测及证据范围，作为历史评审记录保留原文。 |
| [clients/env.d.ts](../clients/env.d.ts) | 已核对 | 唯一的三斜线指令由 TypeScript 读取，保留 Vite 环境类型入口。 |
| [clients/package-lock.json](../clients/package-lock.json) | 保留原件 | npm 管理依赖解析结果，未手工编辑依赖锁。 |
| [clients/package.json](../clients/package.json) | 已核对 | 已核对构建与 OpenAPI 类型生成及比对命令，JSON 不插入解释字段。 |
| [clients/src/admin/AdminSignIn.vue](../clients/src/admin/AdminSignIn.vue) | 已修改 | 已补充说明。登录可能还在等待服务端响应，先从可见表单清除密码。 |
| [clients/src/admin/App.vue](../clients/src/admin/App.vue) | 已修改 | 已补充说明。按管理端地址片段选择工作区，退出登录时清除建域草稿并回到领域页。 |
| [clients/src/admin/admin-theme.css](../clients/src/admin/admin-theme.css) | 已修改 | 已补充说明。列表与版本面板共用 Element Plus 表格密度。 |
| [clients/src/admin/components/AdminDisclosure.vue](../clients/src/admin/components/AdminDisclosure.vue) | 已修改 | 已补充说明。在管理端以本地展开状态承载共用详情区。 |
| [clients/src/admin/editor.css](../clients/src/admin/editor.css) | 已修改 | 已补充说明。管理端编写和课程审查页面共用的表单、面板与选中态。 |
| [clients/src/admin/features/domain/CourseCatalogPanel.vue](../clients/src/admin/features/domain/CourseCatalogPanel.vue) | 已修改 | 已补充说明。按领域维护课程目录，打开课程时将名称传给外层导航。 |
| [clients/src/admin/features/domain/DomainCreateDialog.vue](../clients/src/admin/features/domain/DomainCreateDialog.vue) | 已修改 | 已补充说明。先查询保存过的请求编号，以免响应丢失后再次创建同一个领域。 |
| [clients/src/admin/features/domain/DomainDefinitionExtraction.vue](../clients/src/admin/features/domain/DomainDefinitionExtraction.vue) | 已修改 | 已补充说明。受理阶段仅轮询原请求，完成后由管理员单独决定是否采用候选。 |
| [clients/src/admin/features/domain/DomainInstances.vue](../clients/src/admin/features/domain/DomainInstances.vue) | 已修改 | 已补充说明。检查与保存使用不同请求编号。全部匹配后，保存命令带上本次检查的引用。 |
| [clients/src/admin/features/domain/DomainIntakeActions.vue](../clients/src/admin/features/domain/DomainIntakeActions.vue) | 已修改 | 已补充说明。引用题内解法时要同时固定父题版本与任务版本，避免把核对结果用于已变更的关系。 |
| [clients/src/admin/features/domain/DomainIntakeItems.vue](../clients/src/admin/features/domain/DomainIntakeItems.vue) | 已修改 | 已补充说明。分页读取领域待入库条目，处理结果由条目操作组件回传。 |
| [clients/src/admin/features/domain/DomainMembers.vue](../clients/src/admin/features/domain/DomainMembers.vue) | 已修改 | 已补充说明。仅当还原为文本不会丢失表格、来源或格式时才允许按行编辑，返回 null 表示保留原结构。 |
| [clients/src/admin/features/domain/DomainRelationsEditor.vue](../clients/src/admin/features/domain/DomainRelationsEditor.vue) | 已修改 | 已补充说明。取消方法关联时也要清理前置任务对它的限定，否则草稿会引用已移除的方法。 |
| [clients/src/admin/features/domain/DomainWorkspace.vue](../clients/src/admin/features/domain/DomainWorkspace.vue) | 已修改 | 已补充说明。切换详情时终止之前的读取，避免慢响应覆盖新选择或夺走标题焦点。 |
| [clients/src/admin/features/domain/KCPathChecks.vue](../clients/src/admin/features/domain/KCPathChecks.vue) | 已修改 | 已补充说明。按待确认请求查收据。仅未查到记录时才开放按原请求重试。 |
| [clients/src/admin/features/domain/api.ts](../clients/src/admin/features/domain/api.ts) | 已修改 | 已补充说明。只有完成收据包含新领域的正式引用时才返回可打开的领域编号。 |
| [clients/src/admin/features/domain/draft.ts](../clients/src/admin/features/domain/draft.ts) | 已修改 | 已补充说明。清理账号不符或字段不合格的草稿。存储访问与 JSON 解析错误由调用方处理。 |
| [clients/src/admin/features/evaluation/ClaimWorkspace.vue](../clients/src/admin/features/evaluation/ClaimWorkspace.vue) | 已修改 | 已补充说明。教材切换会使旧提取版及其评价模型一起过期，两项读完后核对同一个选择序号。 |
| [clients/src/admin/features/interaction/ActivityGuides.vue](../clients/src/admin/features/interaction/ActivityGuides.vue) | 已修改 | 已补充说明。原草稿可以继续编辑，编辑已发布内容则要为同系列分配新版本。 |
| [clients/src/admin/features/interaction/ActivityWorkspace.vue](../clients/src/admin/features/interaction/ActivityWorkspace.vue) | 已修改 | 已补充说明。按发起读取时的活动类型接收结果，该类型尚无配置时才从本地蓝图起草。 |
| [clients/src/admin/features/interaction/PromptText.vue](../clients/src/admin/features/interaction/PromptText.vue) | 已修改 | 已补充说明。按行预览指引正文，带井号的标题单列，其他内容作为文本显示。 |
| [clients/src/admin/features/interaction/promptPreview.ts](../clients/src/admin/features/interaction/promptPreview.ts) | 已修改 | 已补充说明。活动指引编辑与目标配置共用的活动类型、版本状态和显示名称。 |
| [clients/src/admin/features/learning/CourseApplication.vue](../clients/src/admin/features/learning/CourseApplication.vue) | 已修改 | 已补充说明。确认请求同时带上检查引用及当时的采用版本。结果不明时保留原请求供收据核对。 |
| [clients/src/admin/features/learning/EvidenceDrawer.vue](../clients/src/admin/features/learning/EvidenceDrawer.vue) | 已修改 | 已补充说明。只沿服务端列入本条证据的事件引用补读原题，作答正文中的编号本身不足以建立关联。 |
| [clients/src/admin/features/learning/EvidenceSource.vue](../clients/src/admin/features/learning/EvidenceSource.vue) | 已修改 | 已补充说明。检测轮和教学动作的依据是结构化事件字段，须保留原字段的上下文。 |
| [clients/src/admin/features/learning/SpaceEvents.vue](../clients/src/admin/features/learning/SpaceEvents.vue) | 已修改 | 已补充说明。翻页沿用首屏返回的序号上界，筛选变化后旧请求不得追加到新列表。 |
| [clients/src/admin/features/learning/SpaceWorkspace.vue](../clients/src/admin/features/learning/SpaceWorkspace.vue) | 已修改 | 已补充说明。先恢复空间及对应页签，再等抽屉挂载后打开证据。恢复过程沿用已有历史记录。 |
| [clients/src/admin/features/learning/TargetPromptChoices.vue](../clients/src/admin/features/learning/TargetPromptChoices.vue) | 已修改 | 已补充说明。配置目标采用的教学指引版本，已选的停用版本仍可回看。 |
| [clients/src/admin/features/learning/TargetWorkspace.vue](../clients/src/admin/features/learning/TargetWorkspace.vue) | 已修改 | 已补充说明。定时保存和导航共用一个进行中的写入。返回 false 时留在当前草稿并显示错误。 |
| [clients/src/admin/features/learning/methodNames.ts](../clients/src/admin/features/learning/methodNames.ts) | 已修改 | 已补充说明。按版本去重并分别查询，个别读取失败仅使对应名称缺席。 |
| [clients/src/admin/features/learning/spaceLocation.ts](../clients/src/admin/features/learning/spaceLocation.ts) | 已修改 | 已补充说明。合并当前片段参数，空值删除该项。默认替换位置，显式导航才增加历史条目。 |
| [clients/src/admin/features/materials/BookModelScope.vue](../clients/src/admin/features/materials/BookModelScope.vue) | 已修改 | 已补充说明。先清除旧教材的版本选择，再读取新教材已发布的提取版。快速切换时取消前次读取。 |
| [clients/src/admin/features/materials/BookOriginal.vue](../clients/src/admin/features/materials/BookOriginal.vue) | 已修改 | 已补充说明。读取教材的原页目录，翻页和图像资源由共用原页组件处理。 |
| [clients/src/admin/features/materials/BookTreeEditor.vue](../clients/src/admin/features/materials/BookTreeEditor.vue) | 已修改 | 已补充说明。目录按父节点先行的顺序展开，一次遍历即可得到确认框和删除操作共用的整个子树。 |
| [clients/src/admin/features/materials/ChapterAssociationsPanel.vue](../clients/src/admin/features/materials/ChapterAssociationsPanel.vue) | 已修改 | 已补充说明。写入绑定看到的关联修订。响应丢失时由同一教材的原请求收据确认是否保存。 |
| [clients/src/admin/features/materials/ChapterReview.vue](../clients/src/admin/features/materials/ChapterReview.vue) | 已修改 | 已补充说明。切换预览会使前次读取失效。晚到的原件 URL 仍需释放。 |
| [clients/src/admin/features/materials/EditionWorkspace.vue](../clients/src/admin/features/materials/EditionWorkspace.vue) | 已修改 | 已补充说明。只列出引用当前树版本的提取版，两个版本均读完后再恢复选中的内容节点。 |
| [clients/src/admin/features/materials/KnowledgeList.vue](../clients/src/admin/features/materials/KnowledgeList.vue) | 已修改 | 已补充说明。按调用方提供的知识条目键报告选择，详情由所在模型视图打开。 |
| [clients/src/admin/features/materials/LegacyTeachingView.vue](../clients/src/admin/features/materials/LegacyTeachingView.vue) | 已修改 | 已补充说明。读取旧版教学任务数组，供管理员回看历史知识及其关联任务。 |
| [clients/src/admin/features/materials/MaterialAssistantPanel.vue](../clients/src/admin/features/materials/MaterialAssistantPanel.vue) | 已修改 | 已补充说明。按本批记录的前批编号加载对照内容，使审查显示这两批之间的变化。 |
| [clients/src/admin/features/materials/MaterialIntakePanel.vue](../clients/src/admin/features/materials/MaterialIntakePanel.vue) | 已修改 | 已补充说明。同批题目以候选版本绑定，单独提交题内参考时须查回已入库的父项。 |
| [clients/src/admin/features/materials/TaskMethods.vue](../clients/src/admin/features/materials/TaskMethods.vue) | 已修改 | 已补充说明。维护任务草稿的方法和依赖，前置候选排除自身及该方法已选的其他条目。 |
| [clients/src/admin/features/materials/TeachingTaskDetails.vue](../clients/src/admin/features/materials/TeachingTaskDetails.vue) | 已修改 | 已补充说明。展示教学任务的描述、预期产出和完成条件等定义字段。 |
| [clients/src/admin/features/materials/TeachingTaskEditor.vue](../clients/src/admin/features/materials/TeachingTaskEditor.vue) | 已修改 | 已补充说明。交换两项任务的知识关联，确保原先配对的知识仍有对应任务。 |
| [clients/src/admin/features/materials/TextbookWorkspace.vue](../clients/src/admin/features/materials/TextbookWorkspace.vue) | 已修改 | 已补充说明。保留选择时的原件顺序。单个上传失败记入结果，已取得收据的原件仍可登记。 |
| [clients/src/admin/features/materials/api.ts](../clients/src/admin/features/materials/api.ts) | 已修改 | 已补充说明。登记上传并取得原件收据。传输报错时先查上传状态，已收到文件可直接使用原收据。 |
| [clients/src/admin/features/materials/generation.ts](../clients/src/admin/features/materials/generation.ts) | 已修改 | 已补充说明。返回已完成请求的引用。拒绝、失败或需补充输入时抛错，终止信号可结束本地轮询。 |
| [clients/src/admin/features/materials/modelEditing.ts](../clients/src/admin/features/materials/modelEditing.ts) | 已修改 | 已补充说明。创建教学模型的本地草稿条目，沿方法依赖查找前置及引用方。 |
| [clients/src/admin/main.ts](../clients/src/admin/main.ts) | 已修改 | 已补充说明。管理端 Vue 入口，向共用组件提供 Element Plus 控件与管理端折叠区。 |
| [clients/src/shared/api/http.ts](../clients/src/shared/api/http.ts) | 已修改 | 已补充说明。读取合同中的 GET 路径，数组查询值编码为重复键，以保留多选条件。 |
| [clients/src/shared/auth/AuthGate.vue](../clients/src/shared/auth/AuthGate.vue) | 已修改 | 已补充说明。工作区按会话重新挂载，连接同步切换以免子组件沿用上一身份的订阅。 |
| [clients/src/shared/auth/UsageConfirmation.vue](../clients/src/shared/auth/UsageConfirmation.vue) | 已修改 | 已补充说明。保存失败后区分明确拒绝与未知结果，后者只查询原请求，确认生效后再重读会话。 |
| [clients/src/shared/auth/session.ts](../clients/src/shared/auth/session.ts) | 已修改 | 已补充说明。在组件挂载期间跟踪同源标签页的身份变更，卸载时移除监听并取消读取。 |
| [clients/src/shared/book/OriginalPage.vue](../clients/src/shared/book/OriginalPage.vue) | 已修改 | 已补充说明。取消进行中的读取，并释放上一次创建的原图 URL，避免连续翻页时一直持有图像。 |
| [clients/src/shared/book/editions.ts](../clients/src/shared/book/editions.ts) | 已修改 | 已补充说明。传入提取版编号，沿它固定的树版本组织章节，保留任务关联所依据的提取修订。 |
| [clients/src/shared/content/AdoptedChapter.vue](../clients/src/shared/content/AdoptedChapter.vue) | 已修改 | 已补充说明。按空间读取已采用的章节内容，并恢复该空间的章节阅读位置。 |
| [clients/src/shared/content/ContentChart.vue](../clients/src/shared/content/ContentChart.vue) | 已修改 | 已补充说明。按类别文字预留横向空间，较窄的阅读栏仍可滚动查看完整标签。 |
| [clients/src/shared/content/ContentDiagram.vue](../clients/src/shared/content/ContentDiagram.vue) | 已修改 | 已补充说明。根据正文对象及关系绘制示意图，并以文本列出关系。 |
| [clients/src/shared/content/ContentTable.vue](../clients/src/shared/content/ContentTable.vue) | 已修改 | 已补充说明。按正文列定义展示数据，区分待填、原文缺失与识别不清的单元格。 |
| [clients/src/shared/content/MathFormula.ts](../clients/src/shared/content/MathFormula.ts) | 已核对 | 文件头已说明表达树、括号和约分标记；保留现有说明。 |
| [clients/src/shared/content/RichContent.vue](../clients/src/shared/content/RichContent.vue) | 已修改 | 已补充说明。按原块顺序显示结构化正文，用数据引用关联表格和图表。 |
| [clients/src/shared/content/types.ts](../clients/src/shared/content/types.ts) | 已核对 | 文件头已指向生成接口，别名仅选择正文各类型，不重复抄写结构。 |
| [clients/src/shared/realtime/client.ts](../clients/src/shared/realtime/client.ts) | 已修改 | 已补充说明。构造时注册页面可见性和焦点监听。所属组件卸载时须调用 dispose 释放连接及监听。 |
| [clients/src/shared/realtime/pending.ts](../clients/src/shared/realtime/pending.ts) | 已修改 | 已补充说明。刷新会丢失发送帧的确认状态，持久化时把仍在发送的命令记作待核对。 |
| [clients/src/shared/realtime/protocol.ts](../clients/src/shared/realtime/protocol.ts) | 已修改 | 已补充说明。只接收字节数在上限内的文本帧，解析失败或字段不符时返回 undefined。 |
| [clients/src/shared/styles/base.css](../clients/src/shared/styles/base.css) | 已修改 | 已补充说明。管理端与学生端共用的排版、焦点与入口页基础样式。 |
| [clients/src/shared/ui/EntryShell.vue](../clients/src/shared/ui/EntryShell.vue) | 已修改 | 已补充说明。提供双端入口的页面骨架，登录内容由插槽传入。 |
| [clients/src/shared/ui/clientControls.ts](../clients/src/shared/ui/clientControls.ts) | 已修改 | 已补充说明。在已提供控件的组件树中调用。入口缺少提供方时立即报错。 |
| [clients/src/student/App.vue](../clients/src/student/App.vue) | 已修改 | 已补充说明。组合学生端身份入口、课程选择与学习空间，依会话状态展示对应页面。 |
| [clients/src/student/CourseSelection.vue](../clients/src/student/CourseSelection.vue) | 已修改 | 已补充说明。保留原请求，以便响应丢失后查询收据或用相同参数重试。 |
| [clients/src/student/StudentSignIn.vue](../clients/src/student/StudentSignIn.vue) | 已修改 | 已补充说明。学生登录提交后清除密码，认证失败时将焦点归还密码框。 |
| [clients/src/student/assets/reading-desk.webp](../clients/src/student/assets/reading-desk.webp) | 已核对 | 学生登录页使用的二进制背景图，不含可维护的源码注释。 |
| [clients/src/student/components/BookReader.vue](../clients/src/student/components/BookReader.vue) | 已修改 | 已补充说明。先核对采用的提取版本及其树版本，避免把新目录套到旧任务上。 |
| [clients/src/student/components/ui/Input.vue](../clients/src/student/components/ui/Input.vue) | 已修改 | 已补充说明。学生表单的单行输入控件，使用字符串模型并保留原生输入属性。 |
| [clients/src/student/components/ui/ReadingDisclosure.vue](../clients/src/student/components/ui/ReadingDisclosure.vue) | 已修改 | 已补充说明。学生阅读区的可折叠说明，通过 Reka 触发器同步展开状态与键盘操作。 |
| [clients/src/student/components/ui/ReadingSelect.vue](../clients/src/student/components/ui/ReadingSelect.vue) | 已修改 | 已补充说明。为阅读区提供单选控件，触发器留在正文，选项由弹层展示。 |
| [clients/src/student/components/ui/Textarea.vue](../clients/src/student/components/ui/Textarea.vue) | 已修改 | 已补充说明。学生表单的多行文本控件，使用字符串模型并保留原生文本域属性。 |
| [clients/src/student/components/ui/button/Button.vue](../clients/src/student/components/ui/button/Button.vue) | 已修改 | 已补充说明。把学生端按钮的尺寸和外观应用到 Reka Primitive 指定的元素。 |
| [clients/src/student/components/ui/button/index.ts](../clients/src/student/components/ui/button/index.ts) | 已修改 | 已补充说明。集中定义学生按钮的外观与尺寸组合，并导出对应组件和类型。 |
| [clients/src/student/components/ui/dialog/Dialog.vue](../clients/src/student/components/ui/dialog/Dialog.vue) | 已修改 | 已补充说明。将学生弹窗的开关状态和事件转给 Reka 根组件。 |
| [clients/src/student/components/ui/dialog/DialogContent.vue](../clients/src/student/components/ui/dialog/DialogContent.vue) | 已修改 | 已补充说明。在 Portal 中组合遮罩、正文及关闭按钮，内容属性和事件传给弹窗正文。 |
| [clients/src/student/components/ui/dialog/DialogDescription.vue](../clients/src/student/components/ui/dialog/DialogDescription.vue) | 已修改 | 已补充说明。使用 Reka 描述节点将学生弹窗的说明关联到弹窗内容。 |
| [clients/src/student/components/ui/dialog/DialogHeader.vue](../clients/src/student/components/ui/dialog/DialogHeader.vue) | 已修改 | 已补充说明。组织学生弹窗标题区的插槽与布局样式。 |
| [clients/src/student/components/ui/dialog/DialogOverlay.vue](../clients/src/student/components/ui/dialog/DialogOverlay.vue) | 已修改 | 已补充说明。为学生弹窗提供覆盖视口的遮罩，动画跟随 Reka 开关状态。 |
| [clients/src/student/components/ui/dialog/DialogTitle.vue](../clients/src/student/components/ui/dialog/DialogTitle.vue) | 已修改 | 已补充说明。通过 Reka 标题节点为学生弹窗提供可访问名称。 |
| [clients/src/student/components/ui/dialog/index.ts](../clients/src/student/components/ui/dialog/index.ts) | 已修改 | 已补充说明。导出供学生页面组合的弹窗根节点、正文和标题说明组件。 |
| [clients/src/student/features/book/AspectEvidence.vue](../clients/src/student/features/book/AspectEvidence.vue) | 已修改 | 已补充说明。同一空间内也可能查到其他方面的证据，先核对引用与评价方面再展示原文。 |
| [clients/src/student/features/book/BookDirectory.vue](../clients/src/student/features/book/BookDirectory.vue) | 已修改 | 已补充说明。按章节层级呈现教材目录、原页入口和去重后的任务数。 |
| [clients/src/student/features/book/BookTaskDetail.vue](../clients/src/student/features/book/BookTaskDetail.vue) | 已修改 | 已补充说明。在教材任务中对照方法、前置任务和目标评价，并提供学习入口。 |
| [clients/src/student/features/book/taskProgress.ts](../clients/src/student/features/book/taskProgress.ts) | 已修改 | 已补充说明。仅汇总对应方法版本的服务端结论。全部必需项达标才显示已达标，部分依据可显示已有观察。 |
| [clients/src/student/features/conversation/ActivityDirectory.vue](../clients/src/student/features/conversation/ActivityDirectory.vue) | 已修改 | 已补充说明。用树形目录浏览活动，展开分页子树与打开活动回看是独立操作。 |
| [clients/src/student/features/conversation/ActivityHistoryFilters.vue](../clients/src/student/features/conversation/ActivityHistoryFilters.vue) | 已修改 | 已补充说明。编辑历史活动的状态、类型和日期条件，交由目录查询。 |
| [clients/src/student/features/conversation/ActivityHistoryPanel.vue](../clients/src/student/features/conversation/ActivityHistoryPanel.vue) | 已修改 | 已补充说明。在活动目录和筛选结果间切换，用分页返回的祖先恢复结果树。 |
| [clients/src/student/features/conversation/DetectionPlanCard.vue](../clients/src/student/features/conversation/DetectionPlanCard.vue) | 已修改 | 已补充说明。展示检测题单和覆盖缺口，由外层决定能否确认开始检测。 |
| [clients/src/student/features/conversation/QuestionCard.vue](../clients/src/student/features/conversation/QuestionCard.vue) | 已修改 | 已补充说明。显示结构化题目与作答草稿，提交事件交由学习工作区处理。 |
| [clients/src/student/features/conversation/StudyComposer.vue](../clients/src/student/features/conversation/StudyComposer.vue) | 已修改 | 已补充说明。管理学习输入框的键盘提交、停止和高度，保留中文输入法的候选确认。 |
| [clients/src/student/features/conversation/TutorText.vue](../clients/src/student/features/conversation/TutorText.vue) | 已修改 | 已补充说明。按解析结果展示导师文字、示意分数和图表，未解析图形保留原文。 |
| [clients/src/student/features/conversation/activityLabels.ts](../clients/src/student/features/conversation/activityLabels.ts) | 已修改 | 已补充说明。活动目录与对话路径共用的类型名称、时钟与相对日期文案。 |
| [clients/src/student/features/conversation/activitySearch.ts](../clients/src/student/features/conversation/activitySearch.ts) | 已修改 | 已补充说明。从浏览器本地零点计算含今天的日期范围，发送统一的 ISO 起点。 |
| [clients/src/student/features/conversation/tutorMarkdown.ts](../clients/src/student/features/conversation/tutorMarkdown.ts) | 已修改 | 已补充说明。仅顶层特定围栏转换为图形，数据不合规格时返回原文供阅读。 |
| [clients/src/student/layouts/LearningWorkspace.vue](../clients/src/student/layouts/LearningWorkspace.vue) | 已修改 | 已补充说明。先核对输入和执行收据，再读取当前活动。回看期间只更新活动信息，保留历史消息位置。 |
| [clients/src/student/learning-theme.css](../clients/src/student/learning-theme.css) | 已修改 | 已补充说明。学生阅读界面的 Tailwind 主题、交互状态与弹层共用样式。 |
| [clients/src/student/main.ts](../clients/src/student/main.ts) | 已修改 | 已补充说明。学生端 Vue 入口，装配阅读主题和共用页面所需的学生控件。 |
| [clients/student/index.html](../clients/student/index.html) | 已核对 | 学生端标题与 main.ts 入口一一对应，HTML 自身已标明用途。 |
| [clients/tests/unit/realtime.test.mjs](../clients/tests/unit/realtime.test.mjs) | 已修改 | 已补充说明。测试时钟按重连间隔推进，断言重试耗尽后进入 HTTP 补读。 |
| [clients/tsconfig.json](../clients/tsconfig.json) | 已核对 | 继承检查配置并显式列出 TS、Vue 和 Vite 入口，保持 JSON 可被工具直接读取。 |
| [clients/vite.config.ts](../clients/vite.config.ts) | 已修改 | 已补充说明。开发时 HTTP 与 WebSocket 指向同一后端，M1_API_TARGET 可覆盖本机默认地址。 |

## 后端 · __init__.py

| 文件 | 结论 | 核对内容 |
| --- | --- | --- |
| [server/src/deermind/__init__.py](../server/src/deermind/__init__.py) | 已修改 | 包内只有说明，导入不连接数据库或启动服务。 |

## 后端 · abstractions

| 文件 | 结论 | 核对内容 |
| --- | --- | --- |
| [server/src/deermind/abstractions/__init__.py](../server/src/deermind/abstractions/__init__.py) | 已核对 | 仅标识跨层合同包，无运行时装配。 |
| [server/src/deermind/abstractions/ai/__init__.py](../server/src/deermind/abstractions/ai/__init__.py) | 已核对 | 仅标识 AI 接口包，具体调用和工具端口在子模块内。 |
| [server/src/deermind/abstractions/ai/calls.py](../server/src/deermind/abstractions/ai/calls.py) | 已修改 | 逐项说明调用恢复、预算预约及未知用量结算，区分技术候选和业务结果。 |
| [server/src/deermind/abstractions/ai/contracts.py](../server/src/deermind/abstractions/ai/contracts.py) | 已修改 | 预算检查保留首次请求及完整输入输出额度，端点校验阻止凭据进入快照。 |
| [server/src/deermind/abstractions/ai/requests.py](../server/src/deermind/abstractions/ai/requests.py) | 已修改 | 核对预约、未知与已知用量的区别，保留状态与结束时间约束。 |
| [server/src/deermind/abstractions/ai/tools.py](../server/src/deermind/abstractions/ai/tools.py) | 已修改 | 区分可登记给 SDK 的工具描述与本次实际授权，标出动作定位依据。 |
| [server/src/deermind/abstractions/command_receipts.py](../server/src/deermind/abstractions/command_receipts.py) | 已修改 | 在协议方法标明事务归属、相同输入重试和补读收据的条件。 |
| [server/src/deermind/abstractions/delivery.py](../server/src/deermind/abstractions/delivery.py) | 已修改 | 各消息端口说明 Ack 的时机、发布回执、故障提示和核对未定结果。 |
| [server/src/deermind/abstractions/encoding.py](../server/src/deermind/abstractions/encoding.py) | 已修改 | 核对排序、紧凑分隔符和拒绝非有限数的选项，摘要与调用编码共用此约定。 |
| [server/src/deermind/abstractions/event_reading.py](../server/src/deermind/abstractions/event_reading.py) | 已核对 | JSON Pointer 转义和固定范围读取已有说明，源码字节参与账号投影重建摘要，保留原文件。 |
| [server/src/deermind/abstractions/events.py](../server/src/deermind/abstractions/events.py) | 已核对 | 核对引用版本互斥及已准备事件的授权绑定；源码字节参与账号投影重建摘要，保留原文件。 |
| [server/src/deermind/abstractions/executions.py](../server/src/deermind/abstractions/executions.py) | 已修改 | 标出稳定运行身份、输入核对和终态收尾的责任边界。 |
| [server/src/deermind/abstractions/file_records.py](../server/src/deermind/abstractions/file_records.py) | 已修改 | 文件登记包括内容摘要、归属及后端，FileReceived 携带不可变记录。 |
| [server/src/deermind/abstractions/files.py](../server/src/deermind/abstractions/files.py) | 已修改 | 区分通用字节存储与已登记载荷的完整性核验，授权由上层负责。 |
| [server/src/deermind/abstractions/hashing.py](../server/src/deermind/abstractions/hashing.py) | 已修改 | 摘要使用规范化 JSON 的 UTF-8 字节，与既有持久化键一致。 |
| [server/src/deermind/abstractions/material_intake.py](../server/src/deermind/abstractions/material_intake.py) | 已修改 | 合并重复的父题数量说明，保留入库项和题目实例不同的固定版本字段。 |
| [server/src/deermind/abstractions/task_supply.py](../server/src/deermind/abstractions/task_supply.py) | 已修改 | 请求固定任务、允许方法与已接触实例，结果分别表达已供应和未满足的数量。 |
| [server/src/deermind/abstractions/waits.py](../server/src/deermind/abstractions/waits.py) | 已修改 | 分别说明探测结果和接续收据，调用者通过执行尝试与等待编号定位。 |

## 后端 · bootstrap

| 文件 | 结论 | 核对内容 |
| --- | --- | --- |
| [server/src/deermind/bootstrap/accounts.py](../server/src/deermind/bootstrap/accounts.py) | 已修改 | 核对管理员命令显式初始化认证，以及网页确认的事件读写接线。 |
| [server/src/deermind/bootstrap/assessment_models.py](../server/src/deermind/bootstrap/assessment_models.py) | 已修改 | 核对来源提炼已发布、导入记录加锁、复用收据中的原始事件，及发布 Claim 与模型同事务落库。 |
| [server/src/deermind/bootstrap/authentication.py](../server/src/deermind/bootstrap/authentication.py) | 已修改 | 确认凭据和会话服务在启动阶段显式装配。 |
| [server/src/deermind/bootstrap/book_operation.py](../server/src/deermind/bootstrap/book_operation.py) | 已修改 | 标出章节归属、跨批连续性及生成期间重验来源修订的理由。 |
| [server/src/deermind/bootstrap/courses.py](../server/src/deermind/bootstrap/courses.py) | 已修改 | 核对固定采用快照限制配置及 Claim 可见范围，补充装配入口说明。 |
| [server/src/deermind/bootstrap/database.py](../server/src/deermind/bootstrap/database.py) | 已核对 | 数据库单独读取配置，lifespan 释放本进程连接池，维护入口可独立使用。 |
| [server/src/deermind/bootstrap/domain.py](../server/src/deermind/bootstrap/domain.py) | 已修改 | 核对领域声明、供题生成与读取共享的事件及附件依赖。 |
| [server/src/deermind/bootstrap/domain_operation.py](../server/src/deermind/bootstrap/domain_operation.py) | 已修改 | 分别说明领域分析用途配置、材料定位与重复保存处理。 |
| [server/src/deermind/bootstrap/evaluation.py](../server/src/deermind/bootstrap/evaluation.py) | 已修改 | 按实际传入的依赖说明固定版本读取、条件解析和评价受理。 |
| [server/src/deermind/bootstrap/evaluation_operation.py](../server/src/deermind/bootstrap/evaluation_operation.py) | 已修改 | 核对已有解释复用、旧工作流历史兼容和掌握度发布，区分候选与正式结果。 |
| [server/src/deermind/bootstrap/events.py](../server/src/deermind/bootstrap/events.py) | 已修改 | 核对读写共用注册表及 Outbox 事务回调。 |
| [server/src/deermind/bootstrap/executions.py](../server/src/deermind/bootstrap/executions.py) | 已核对 | 注册表只收纳具名工作入口，启动期限和恢复预算由 Limits 显式组装。 |
| [server/src/deermind/bootstrap/material_operation.py](../server/src/deermind/bootstrap/material_operation.py) | 已修改 | 核对老输入恢复、页批中断、候选局部键合并以及外发前读取凭据。 |
| [server/src/deermind/bootstrap/materials.py](../server/src/deermind/bootstrap/materials.py) | 已修改 | 核对教材各用途共用事件及文件依赖，页面渲染线程持有流直至关闭。 |
| [server/src/deermind/bootstrap/messaging.py](../server/src/deermind/bootstrap/messaging.py) | 已修改 | 核对固定订阅范围及等待策略的回调接线。 |
| [server/src/deermind/bootstrap/projections.py](../server/src/deermind/bootstrap/projections.py) | 已核对 | 重建摘要覆盖本文件和显式列出的模块原始字节，保留源码以避免改变维护身份。 |
| [server/src/deermind/bootstrap/prompts.py](../server/src/deermind/bootstrap/prompts.py) | 已修改 | 核对提示词引用到包资源的映射归属。 |
| [server/src/deermind/bootstrap/runtime.py](../server/src/deermind/bootstrap/runtime.py) | 已修改 | 核对生命周期及等待 Activity 外壳只连接底座端口。 |
| [server/src/deermind/bootstrap/services.py](../server/src/deermind/bootstrap/services.py) | 已修改 | 核对 Worker 注册业务工作和独立部署探针的条件。 |
| [server/src/deermind/bootstrap/settings.py](../server/src/deermind/bootstrap/settings.py) | 已修改 | 核对配置必填项和现有绝对目录校验，保留模型原有 Schema 描述。 |
| [server/src/deermind/bootstrap/student_materials.py](../server/src/deermind/bootstrap/student_materials.py) | 已修改 | 核对章节关联去重、题目任务范围和评价方面在快照中的归属。 |
| [server/src/deermind/bootstrap/student_operation.py](../server/src/deermind/bootstrap/student_operation.py) | 已修改 | 核对工作流补丁与旧历史、辅助记忆失败处理、检测等待和候选收尾路径。 |
| [server/src/deermind/bootstrap/student_tools.py](../server/src/deermind/bootstrap/student_tools.py) | 已修改 | 核对工具编号、授权范围及读取后重新核验上下文，保留实际送模描述。 |
| [server/src/deermind/bootstrap/supply_operation.py](../server/src/deermind/bootstrap/supply_operation.py) | 已修改 | 标明两个模型用途中间使用已保存候选，重复提交先核对工作终态。 |
| [server/src/deermind/bootstrap/temporal.py](../server/src/deermind/bootstrap/temporal.py) | 已核对 | API、Worker 及维护命令均经相同 Temporal 载荷转换器读取外置载荷。 |
| [server/src/deermind/bootstrap/waits.py](../server/src/deermind/bootstrap/waits.py) | 已修改 | 核对两类等待的实际策略及显式最大时长。 |

## 后端 · entrypoints

| 文件 | 结论 | 核对内容 |
| --- | --- | --- |
| [server/src/deermind/entrypoints/api/activity_configs.py](../server/src/deermind/entrypoints/api/activity_configs.py) | 已修改 | 核对读写分别使用管理员会话与写入校验，路由说明以普通注释保存。 |
| [server/src/deermind/entrypoints/api/app.py](../server/src/deermind/entrypoints/api/app.py) | 已修改 | 核对离线导出、启动时连接、探针及退出清理，删去逐行重复装配名称的注释。 |
| [server/src/deermind/entrypoints/api/auth.py](../server/src/deermind/entrypoints/api/auth.py) | 已修改 | 核对写请求同源、代理来源头、受限跳转与 Cookie；路由的 OpenAPI 描述保留。 |
| [server/src/deermind/entrypoints/api/body_limit.py](../server/src/deermind/entrypoints/api/body_limit.py) | 已修改 | 核对可选长度头以及实际分块累计限制，专用 PUT 上传只豁免普通正文上限。 |
| [server/src/deermind/entrypoints/api/book_editions.py](../server/src/deermind/entrypoints/api/book_editions.py) | 已修改 | 核对学生图片从空间所采用版本限定原页，管理员写入需通过 CSRF。 |
| [server/src/deermind/entrypoints/api/conversation.py](../server/src/deermind/entrypoints/api/conversation.py) | 已修改 | 核对 HTTP 输入与实时消息共用业务大小边界，动作按学生身份和空间校验。 |
| [server/src/deermind/entrypoints/api/courses.py](../server/src/deermind/entrypoints/api/courses.py) | 已修改 | 核对会话角色、空间服务授权及按东八区自然日换算查询窗口。 |
| [server/src/deermind/entrypoints/api/domain.py](../server/src/deermind/entrypoints/api/domain.py) | 已修改 | 核对领域待办、实例和分析入口的管理员及 CSRF 校验，定义读取交给领域服务。 |
| [server/src/deermind/entrypoints/api/errors.py](../server/src/deermind/entrypoints/api/errors.py) | 已修改 | 核对统一错误外壳及日志的输入屏蔽，区分 Retry-After 和字段问题。 |
| [server/src/deermind/entrypoints/api/evaluation.py](../server/src/deermind/entrypoints/api/evaluation.py) | 已修改 | 核对管理员编辑与依据读取不同的资格检查，保留接口生成描述。 |
| [server/src/deermind/entrypoints/api/learning_targets.py](../server/src/deermind/entrypoints/api/learning_targets.py) | 已修改 | 核对管理员写会话及目标修订查询。 |
| [server/src/deermind/entrypoints/api/materials.py](../server/src/deermind/entrypoints/api/materials.py) | 已修改 | 核对明示导入范围、上传归属、下载引用用途及批次命令路径绑定。 |
| [server/src/deermind/entrypoints/api/realtime.py](../server/src/deermind/entrypoints/api/realtime.py) | 已修改 | 核对握手、逐帧会话重验、订阅发送前授权、缓冲溢出与未知受理提示。 |
| [server/src/deermind/entrypoints/api/realtime_protocol.py](../server/src/deermind/entrypoints/api/realtime_protocol.py) | 已修改 | 以普通注释说明各帧及受理未知的区别，模型 Schema 保留原描述。 |
| [server/src/deermind/entrypoints/api/receipts.py](../server/src/deermind/entrypoints/api/receipts.py) | 已修改 | 核对 Cookie 及预期会话绑定，管理员专用动作对学生隐藏。 |
| [server/src/deermind/entrypoints/api/usage.py](../server/src/deermind/entrypoints/api/usage.py) | 已修改 | 核对本人确认的会话和 CSRF，与管理命令代为确认分开。 |
| [server/src/deermind/entrypoints/maintenance/accounts.py](../server/src/deermind/entrypoints/maintenance/accounts.py) | 已修改 | 核对首个管理员、恢复授权、临时会话注销与错误输出，命令帮助参数保留。 |
| [server/src/deermind/entrypoints/maintenance/database.py](../server/src/deermind/entrypoints/maintenance/database.py) | 已核对 | 核对 migrator 身份、事务咨询锁、单一 head 及完成后释放连接。 |
| [server/src/deermind/entrypoints/maintenance/messaging.py](../server/src/deermind/entrypoints/maintenance/messaging.py) | 已修改 | 核对初始化与授权补投分支及 NullPool 的清理。 |
| [server/src/deermind/entrypoints/maintenance/probe.py](../server/src/deermind/entrypoints/maintenance/probe.py) | 已修改 | 模块 docstring 直接供应 argparse 帮助，保留英文原文并补中文文件头；核对双向令牌及清理。 |
| [server/src/deermind/entrypoints/maintenance/rebuild.py](../server/src/deermind/entrypoints/maintenance/rebuild.py) | 已修改 | 核对 run 的显式范围与 status 查询边界，以及不回显事实数据的失败处理。 |
| [server/src/deermind/entrypoints/worker/main.py](../server/src/deermind/entrypoints/worker/main.py) | 已修改 | 删去逐服务复述和装饰分隔，保留启动前只读核验、阻塞 I/O 线程池及退出清理。 |

## 后端 · foundation

| 文件 | 结论 | 核对内容 |
| --- | --- | --- |
| [server/src/deermind/foundation/ai/execution.py](../server/src/deermind/foundation/ai/execution.py) | 已修改 | 核对稳定调用键、未知用量保留预约、预算串行化及失败收尾，补明外调实际可用秒数。 |
| [server/src/deermind/foundation/ai/facts.py](../server/src/deermind/foundation/ai/facts.py) | 已修改 | 核对事件类型的记录基数、配置摘要及一次事件只能归属同一 AI 调用的判断。 |
| [server/src/deermind/foundation/ai/projections.py](../server/src/deermind/foundation/ai/projections.py) | 已修改 | 核对应用收据防重和冲突更新仅限可变列，固定输入冲突由外层事务回滚。 |
| [server/src/deermind/foundation/ai/prompts.py](../server/src/deermind/foundation/ai/prompts.py) | 已修改 | 核对固定身份、允许版本、资源片段及末尾换行处理，未登记内容不能拼入提示词。 |
| [server/src/deermind/foundation/ai/records.py](../server/src/deermind/foundation/ai/records.py) | 已修改 | 核对配置、尝试、工具动作及候选五类事实记录，模型配置及引用不含密钥。 |
| [server/src/deermind/foundation/ai/store.py](../server/src/deermind/foundation/ai/store.py) | 已修改 | 核对程序登记的表与主键及固定配置复用；大正文在业务事务外先行外置。 |
| [server/src/deermind/foundation/ai/tools.py](../server/src/deermind/foundation/ai/tools.py) | 已修改 | 核对同一动作位置复用、调用与业务双层授权、工具预算串行及结果落库。 |
| [server/src/deermind/foundation/system/delivery/__init__.py](../server/src/deermind/foundation/system/delivery/__init__.py) | 已核对 | 只标识可靠交接包；订阅条件和承接回调由业务模块提供。 |
| [server/src/deermind/foundation/system/delivery/bridge.py](../server/src/deermind/foundation/system/delivery/bridge.py) | 已修改 | 核对订阅快照、租约内发布和订阅收据提交后 Ack，故障提示要与正式流定位比对。 |
| [server/src/deermind/foundation/system/delivery/consumer.py](../server/src/deermind/foundation/system/delivery/consumer.py) | 已修改 | 核对订阅加锁、外部通知与持久事件匹配以及旧收据短路，重复通知不重复承接。 |
| [server/src/deermind/foundation/system/delivery/contracts.py](../server/src/deermind/foundation/system/delivery/contracts.py) | 已修改 | 核对禁止 DeliveryStateChanged 自订阅的原因，清理与分支完全同义的校验说明。 |
| [server/src/deermind/foundation/system/delivery/facts.py](../server/src/deermind/foundation/system/delivery/facts.py) | 已修改 | 核对交接状态事件的记录约束，订阅回执和失败记录只在实际存在时写入事实。 |
| [server/src/deermind/foundation/system/delivery/outbox.py](../server/src/deermind/foundation/system/delivery/outbox.py) | 已修改 | 核对 SKIP LOCKED、续租上限、双预算及旧租约晚到回执保护。 |
| [server/src/deermind/foundation/system/delivery/recovery.py](../server/src/deermind/foundation/system/delivery/recovery.py) | 已修改 | 核对显式批准、同一批准号幂等，以及只重送有故障且至今没有收据的订阅。 |
| [server/src/deermind/foundation/system/events/attachments.py](../server/src/deermind/foundation/system/events/attachments.py) | 已修改 | 核对事务外写文件、回读后登记，并发复用时重新核对内容、归属和摘要。 |
| [server/src/deermind/foundation/system/events/query.py](../server/src/deermind/foundation/system/events/query.py) | 已核对 | 核对定点取材范围、附件完整性及响应预算；源码用于账号重建摘要，保留原文件。 |
| [server/src/deermind/foundation/system/events/store.py](../server/src/deermind/foundation/system/events/store.py) | 已核对 | 核对跨范围固定锁序、同批因果顺序、序号与投递同事务；源码用于账号重建摘要，保留原文件。 |
| [server/src/deermind/foundation/system/events/view_notices.py](../server/src/deermind/foundation/system/events/view_notices.py) | 已修改 | 核对仅以已提交事件及已登记路由决定刷新范围，未知类型不发通知。 |
| [server/src/deermind/foundation/system/executions/__init__.py](../server/src/deermind/foundation/system/executions/__init__.py) | 已核对 | 包标识说明底座负责恢复和稳定步骤，业务顺序由所有者决定。 |
| [server/src/deermind/foundation/system/executions/commands.py](../server/src/deermind/foundation/system/executions/commands.py) | 已修改 | 核对当前尝试终态、取消请求定位和恢复键复用，不覆盖已完成尝试的结果。 |
| [server/src/deermind/foundation/system/executions/contracts.py](../server/src/deermind/foundation/system/executions/contracts.py) | 已修改 | 核对执行登记的所有者、稳定实现引用、队列及资源范围。 |
| [server/src/deermind/foundation/system/executions/dispatch.py](../server/src/deermind/foundation/system/executions/dispatch.py) | 已修改 | 核对先工作后交接的锁顺序、租约持有与到期检查，回执只更新原尝试。 |
| [server/src/deermind/foundation/system/executions/facts.py](../server/src/deermind/foundation/system/executions/facts.py) | 已修改 | 核对工作、尝试和步骤事实的归属与基数，事件与请求来源的关联保持可回查。 |
| [server/src/deermind/foundation/system/executions/lifecycle.py](../server/src/deermind/foundation/system/executions/lifecycle.py) | 已修改 | 核对各 SDK 生命周期状态转换均在各自的短事务中委托命令服务执行。 |
| [server/src/deermind/foundation/system/executions/relay.py](../server/src/deermind/foundation/system/executions/relay.py) | 已修改 | 核对远程调用与事务分离、启动未落定期间的取消及仅凭工作流关闭不能产生业务结果。 |
| [server/src/deermind/foundation/system/executions/steps.py](../server/src/deermind/foundation/system/executions/steps.py) | 已修改 | 核对发生键、输入哈希和当前尝试授权，原事务内幂等保存一次结果。 |
| [server/src/deermind/foundation/system/executions/store.py](../server/src/deermind/foundation/system/executions/store.py) | 已修改 | 核对受理键串行、授权记录与所有者资格复核，以及工作与尝试共同收尾。 |
| [server/src/deermind/foundation/system/files/payloads.py](../server/src/deermind/foundation/system/files/payloads.py) | 已修改 | 核对运行载荷工件键、后端、长度和摘要，重复登记和并发冲突均须回读确认。 |
| [server/src/deermind/foundation/system/files/records.py](../server/src/deermind/foundation/system/files/records.py) | 已修改 | 核对 FileReceived 恰有一条匹配身份和范围的文件记录，以及文件投影的事实来源。 |
| [server/src/deermind/foundation/system/files/registry.py](../server/src/deermind/foundation/system/files/registry.py) | 已修改 | 核对固定列查找、参数化值及不可变登记和 FileReceived 共同提交。 |
| [server/src/deermind/foundation/system/files/uploads.py](../server/src/deermind/foundation/system/files/uploads.py) | 已修改 | 核对有限并发与租约、重复上传摘要比对、取消时等待检查线程退出再释放文件。 |
| [server/src/deermind/foundation/system/logging.py](../server/src/deermind/foundation/system/logging.py) | 已修改 | 更正错误消息来源，核对记录的是调用方日志文案及栈位置，不复制原始异常文本。 |
| [server/src/deermind/foundation/system/projections/contracts.py](../server/src/deermind/foundation/system/projections/contracts.py) | 已核对 | 核对重建结果的事件范围和失败原因配对；源码用于账号重建摘要，保留原文件。 |
| [server/src/deermind/foundation/system/projections/receipts.py](../server/src/deermind/foundation/system/projections/receipts.py) | 已核对 | 核对投影生成号和防重复收据必须在调用方事务内；源码用于账号重建摘要，保留原文件。 |
| [server/src/deermind/foundation/system/projections/records.py](../server/src/deermind/foundation/system/projections/records.py) | 已核对 | 核对维护锁、封定上界、代次收据和结果事件；源码用于账号重建摘要，保留原文件。 |
| [server/src/deermind/foundation/system/public/errors.py](../server/src/deermind/foundation/system/public/errors.py) | 已修改 | 核对公共错误的字段和可选重试间隔，仅接纳预先定义的安全错误资料。 |
| [server/src/deermind/foundation/system/public/receipts.py](../server/src/deermind/foundation/system/public/receipts.py) | 已修改 | 核对请求动作与资源引用联合定位，结果状态与所有者收据分开表达。 |
| [server/src/deermind/foundation/system/requests.py](../server/src/deermind/foundation/system/requests.py) | 已修改 | 核对按动作与资源种类查找读取器，未登记组合拒绝读取。 |
| [server/src/deermind/foundation/system/waits/__init__.py](../server/src/deermind/foundation/system/waits/__init__.py) | 已核对 | 包入口区分消费方等待与生产方结果，接续由所有者负责。 |
| [server/src/deermind/foundation/system/waits/activities.py](../server/src/deermind/foundation/system/waits/activities.py) | 已修改 | 核对探测与接续分别开启限时事务，没有在等待时长期持有连接。 |
| [server/src/deermind/foundation/system/waits/contracts.py](../server/src/deermind/foundation/system/waits/contracts.py) | 已修改 | 核对等待策略登记身份和所属命名空间，以及对工作与可用动作的复核。 |
| [server/src/deermind/foundation/system/waits/facts.py](../server/src/deermind/foundation/system/waits/facts.py) | 已修改 | 核对等待事实与接续动作同源、失败原因配对和取消时保留已落定决定。 |
| [server/src/deermind/foundation/system/waits/notifications.py](../server/src/deermind/foundation/system/waits/notifications.py) | 已修改 | 核对接收器仅读事件元数据，收到通知后按已登记策略安排唤醒。 |
| [server/src/deermind/foundation/system/waits/reconcile.py](../server/src/deermind/foundation/system/waits/reconcile.py) | 已修改 | 核对补查游标及单条失败隔离，读取异常保留原状，不提前判定超时。 |
| [server/src/deermind/foundation/system/waits/results.py](../server/src/deermind/foundation/system/waits/results.py) | 已修改 | 核对不可变结果键、既有发布复用、调用者授权及有无期待时的不同状态。 |
| [server/src/deermind/foundation/system/waits/service.py](../server/src/deermind/foundation/system/waits/service.py) | 已修改 | 核对等待命中与截止竞态、留给接续的执行预算，以及嵌套事务中的一次性接续。 |

## 后端 · infrastructure

| 文件 | 结论 | 核对内容 |
| --- | --- | --- |
| [server/src/deermind/infrastructure/ai/agent.py](../server/src/deermind/infrastructure/ai/agent.py) | 已修改 | 核对双重工具授权、首轮补读计数及 SDK 显式工具描述，模型和工具 I/O 保持在 Activity 中。 |
| [server/src/deermind/infrastructure/ai/execution.py](../server/src/deermind/infrastructure/ai/execution.py) | 已修改 | 核对准备调用、候选保存与工作流外部模型 Activity 的恢复分界。 |
| [server/src/deermind/infrastructure/ai/models.py](../server/src/deermind/infrastructure/ai/models.py) | 已修改 | 核对密钥外发前获取、请求先预约、失败仍结算以及响应边界核验。 |
| [server/src/deermind/infrastructure/database/connection.py](../server/src/deermind/infrastructure/database/connection.py) | 已核对 | 核对只读数据库版本检查在共享引擎上执行，升级由独立命令负责。 |
| [server/src/deermind/infrastructure/files/check.py](../server/src/deermind/infrastructure/files/check.py) | 已修改 | 核对本地与 PVC 两种挂载要求，以及仅清理本次临时探针。 |
| [server/src/deermind/infrastructure/files/local.py](../server/src/deermind/infrastructure/files/local.py) | 已核对 | 核对不可由调用者选取路径的存储键、实际字节上限、内容摘要和临时文件清理。 |
| [server/src/deermind/infrastructure/files/originals.py](../server/src/deermind/infrastructure/files/originals.py) | 已核对 | 核对原件格式与页数的匹配、可读性判定及还原输入流位置。 |
| [server/src/deermind/infrastructure/files/payload_codec.py](../server/src/deermind/infrastructure/files/payload_codec.py) | 已修改 | 核对固定宽占位预检、完整 protobuf 摘要和禁止嵌套外置引用的边界。 |
| [server/src/deermind/infrastructure/nats/__init__.py](../server/src/deermind/infrastructure/nats/__init__.py) | 已核对 | 适配包仅作 JetStream 标记，订阅匹配由业务接线提供。 |
| [server/src/deermind/infrastructure/nats/connection.py](../server/src/deermind/infrastructure/nats/connection.py) | 已修改 | 核对维护初始化与运行只读核对、持久订阅绑定、业务通知及失败流的保留口径。 |
| [server/src/deermind/infrastructure/nats/realtime.py](../server/src/deermind/infrastructure/nats/realtime.py) | 已核对 | 核对可丢失刷新提示只传事件编号，断线恢复时重新同步视图。 |
| [server/src/deermind/infrastructure/temporal/executions.py](../server/src/deermind/infrastructure/temporal/executions.py) | 已修改 | 核对命令与 memo 固定输入一致、已启动复用及未找到取消的上报。 |
| [server/src/deermind/infrastructure/temporal/probe.py](../server/src/deermind/infrastructure/temporal/probe.py) | 已修改 | 核对工作流内不做文件 I/O，探针时限和重试由独立 Activity 控制。 |
| [server/src/deermind/infrastructure/temporal/probe_activity.py](../server/src/deermind/infrastructure/temporal/probe_activity.py) | 已修改 | 核对规范化令牌拒绝任意路径并验证双向共享存储内容。 |
| [server/src/deermind/infrastructure/temporal/waits.py](../server/src/deermind/infrastructure/temporal/waits.py) | 已修改 | 核对信号只提示探测，超时及命中仍由短事务服务判定。 |

## 后端 · product

| 文件 | 结论 | 核对内容 |
| --- | --- | --- |
| [server/src/deermind/product/accounts/auth.py](../server/src/deermind/product/accounts/auth.py) | 已修改 | 核对限流占位、取消散列和会话换号。修正触限回滚和响应等时的旧说法，区分账号与来源的计数口径。 本轮补订或核对的声明包括 digest、account_view、AuthService.initialize、AuthService.session。 |
| [server/src/deermind/product/accounts/auth_facts.py](../server/src/deermind/product/accounts/auth_facts.py) | 已核对 | 登录和撤销事件只有账号引用和动作，校验 owner 与记录基数；该源码进入重建摘要，保留字节。 |
| [server/src/deermind/product/accounts/conditions.py](../server/src/deermind/product/accounts/conditions.py) | 已核对 | 决定只接受同学生、同告知版本的确认。保留拒绝优先于缺项的判定说明。 |
| [server/src/deermind/product/accounts/facts.py](../server/src/deermind/product/accounts/facts.py) | 已核对 | 初始管理员和学生采用不同的关系记录矩阵，正文与所有者逐项比对；源码进入重建摘要，保留字节。 |
| [server/src/deermind/product/accounts/manage.py](../server/src/deermind/product/accounts/manage.py) | 已修改 | 检查开户仅用于合成账号、按核实身份复用监护人、凭据代次和请求重放，已有就地说明。 本轮补订或核对的声明包括 AccountManager、AccountManager.create_student。 |
| [server/src/deermind/product/accounts/projections.py](../server/src/deermind/product/accounts/projections.py) | 已核对 | 已有说明区分正式表与指定重建代次的副本，并以应用收据去重；源码进入重建摘要，保留字节。 |
| [server/src/deermind/product/accounts/rebuild.py](../server/src/deermind/product/accounts/rebuild.py) | 保留原文，有勘误 | 核对嵌套事务、失败登记及副本发布；旧注称外层回滚，实际为保存点回滚后外层记录失败。此文件进入重建摘要，留待版本化处理。 |
| [server/src/deermind/product/accounts/recovery_facts.py](../server/src/deermind/product/accounts/recovery_facts.py) | 已核对 | 密码恢复事件保留核实依据及凭据代次，未序列化密码或散列；源码进入重建摘要，保留字节。 |
| [server/src/deermind/product/accounts/save.py](../server/src/deermind/product/accounts/save.py) | 已核对 | 已校验生产者和授权账号作用域，事实与同步收据在业务事务内落定，已有说明。 |
| [server/src/deermind/product/accounts/transactions.py](../server/src/deermind/product/accounts/transactions.py) | 已修改 | 查询会话时检查撤销、过期及凭据代次。跨账号修改按编号取锁的原因已有说明。 本轮补订或核对的声明包括 lock_accounts、database_time、append_account_event。 |
| [server/src/deermind/product/accounts/usage.py](../server/src/deermind/product/accounts/usage.py) | 已修改 | 本人提交、告知版本、时间来源及重复确认的拒绝条件已有说明，条件快照与确定性推导一致。 本轮补订或核对的声明包括 current_conditions、AccountUsage、AccountUsage.view、AccountUsage.confirm。 |
| [server/src/deermind/product/accounts/usage_events.py](../server/src/deermind/product/accounts/usage_events.py) | 已核对 | 确认决定和使用条件成对出现，事件校验了学生和告知引用；源码进入重建摘要，保留字节。 |
| [server/src/deermind/product/accounts/usage_facts.py](../server/src/deermind/product/accounts/usage_facts.py) | 已核对 | 监护、关系、确认与条件是持久化事实字段，归属由 usage_events 核验；源码进入重建摘要，保留字节。 |
| [server/src/deermind/product/learning/book_chapters.py](../server/src/deermind/product/learning/book_chapters.py) | 已修改 | 说明章节关联编号的版本依据，以及遍历遇到子章节停止的归属原因。 本轮补订或核对的声明包括 association、published、chapters。 |
| [server/src/deermind/product/learning/catalog.py](../server/src/deermind/product/learning/catalog.py) | 已修改 | 保留已有 family 锁和有序共享锁说明；补目标保存期间 check_guides 所持的锁与调用约定。 本轮补订或核对的声明包括 validate、check_guides。 |
| [server/src/deermind/product/learning/course_applications.py](../server/src/deermind/product/learning/course_applications.py) | 已修改 | 核对固定检查、旧版采用记录和发布回执。合并对旧收据是否反查空间说法冲突的注释。 本轮补订或核对的声明包括 normalized_basis、CourseApplications、CourseApplications.receipt、CourseApplications.confirm。 |
| [server/src/deermind/product/learning/course_checks.py](../server/src/deermind/product/learning/course_checks.py) | 已修改 | 说明锁前准备课程快照、锁内复核教材和所选章节的约定；删自明的去重及状态分支说明。 本轮补订或核对的声明包括 view、CourseChecks、CourseChecks.head、CourseChecks.book。 |
| [server/src/deermind/product/learning/course_facts.py](../server/src/deermind/product/learning/course_facts.py) | 已修改 | 补中文文件头和同批外键投影顺序，保留旧采用事件回放其原绑定的兼容条件。 本轮补订或核对的声明包括 validate、ref、record、event。 |
| [server/src/deermind/product/learning/course_spaces.py](../server/src/deermind/product/learning/course_spaces.py) | 已修改 | 明确 protect_basis 在调用方事务持有空间锁，目标判断写入可复核同一采用。核对空间归属和只读刷新分支。 本轮补订或核对的声明包括 CourseSpaces、CourseSpaces.current_adoption、CourseSpaces.current_goal、CourseSpaces.domain_for。 |
| [server/src/deermind/product/learning/readiness.py](../server/src/deermind/product/learning/readiness.py) | 已修改 | 区分课程快照、就绪缺口与阻断项，课程就绪检查使用任务定义和目标方面。 本轮补订或核对的声明包括 issue、prepare_course。 |
| [server/src/deermind/product/learning/requirements.py](../server/src/deermind/product/learning/requirements.py) | 已修改 | 核对方法须由该 Claim 采用、章节须支持所选方法、条件按方面规则解析，关键分支已有说明。 本轮补订或核对的声明包括 prepare_item。 |
| [server/src/deermind/product/learning/space_audit.py](../server/src/deermind/product/learning/space_audit.py) | 已修改 | 中文说明管理员业务详情的空间范围，核对字段白名单及作答、消息和目标三种可展开正文。 本轮补订或核对的声明包括 event_detail。 |
| [server/src/deermind/product/learning/target_facts.py](../server/src/deermind/product/learning/target_facts.py) | 已修改 | 校验目标头、固定版本、教材归属及请求引用一致；投影收据阻止同一事件重复落入表中。 本轮补订或核对的声明包括 TargetVersion.as_view、validate、project。 |
| [server/src/deermind/product/learning/targets.py](../server/src/deermind/product/learning/targets.py) | 已修改 | 补目标保存约定，核对固定 Claim 缓存、基线修订和锁内重读章节依据。 本轮补订或核对的声明包括 TargetDefinitions、TargetDefinitions.chapter_basis、TargetDefinitions.detail、TargetDefinitions.list_targets。 |
| [server/src/deermind/product/materials/adoption.py](../server/src/deermind/product/materials/adoption.py) | 已修改 | 检查修订、退役和新候选如何按旧候选或原页判断冲突，保留采用父题时处理题内参考的说明。 本轮补订或核对的声明包括 MaterialAdoptions、MaterialAdoptions.decide、MaterialAdoptions.receipt、MaterialAdoptions.contents。 |
| [server/src/deermind/product/materials/adoption_facts.py](../server/src/deermind/product/materials/adoption_facts.py) | 已修改 | 核对拒绝只登记决定、采用先退役旧候选后维护当前索引，事件矩阵已有说明。 本轮补订或核对的声明包括 validate。 |
| [server/src/deermind/product/materials/assistant.py](../server/src/deermind/product/materials/assistant.py) | 已修改 | 补管理员受理时固定材料、配置和请求身份的约定，翻译每批修复预算说明。 本轮补订或核对的声明包括 turn_ref、MaterialAssistant、MaterialAssistant.accept、MaterialAssistant.current_input。 |
| [server/src/deermind/product/materials/assistant_facts.py](../server/src/deermind/product/materials/assistant_facts.py) | 已修改 | 核对新旧批次的 pending 基数与轮次归属，以及结束时是否包含消息记录，已有说明。 本轮调整普通注释或模块说明，保留类型的运行时描述。 |
| [server/src/deermind/product/materials/chapter_associations.py](../server/src/deermind/product/materials/chapter_associations.py) | 已修改 | 核对增修删使用不同修订基线，方法和知识由领域核验，收据绑定原请求。 本轮补订或核对的声明包括 AssociationFact.view、ChapterAssociations、ChapterAssociations.list、ChapterAssociations.decide。 |
| [server/src/deermind/product/materials/content_tree.py](../server/src/deermind/product/materials/content_tree.py) | 已修改 | 补充局部父引用检查之后仍须从根检验可达性的原因，说明全书原页与各节点的覆盖关系。 本轮补订或核对的声明包括 validate_tree。 |
| [server/src/deermind/product/materials/deletion.py](../server/src/deermind/product/materials/deletion.py) | 已修改 | 补解除原件关联的副作用和占用条件；保留先锁执行再锁导入的删除顺序说明。 本轮补订或核对的声明包括 MaterialDeletion、MaterialDeletion.remove_originals、MaterialDeletion.delete、MaterialDeletion.receipt。 |
| [server/src/deermind/product/materials/edition_facts.py](../server/src/deermind/product/materials/edition_facts.py) | 已修改 | 说明全量内容树事件如何消除旧节点，核对快照与节点写入在同一投影事务中。 本轮补订或核对的声明包括 validate、project、write_snapshot。 |
| [server/src/deermind/product/materials/edition_proposals.py](../server/src/deermind/product/materials/edition_proposals.py) | 已修改 | 将局部键、程序分配根节点、沿父链合并原页及成环拒绝说明改为中文。 本轮补订或核对的声明包括 assemble。 |
| [server/src/deermind/product/materials/editions.py](../server/src/deermind/product/materials/editions.py) | 已修改 | 补旧草稿读时转换、目标固定版本链、同书串行取版号、重放回执及领域成员共同发布的约束。 本轮补订或核对的声明包括 pages_of、read_edition、MaterialEditions、MaterialEditions.pages。 |
| [server/src/deermind/product/materials/facts.py](../server/src/deermind/product/materials/facts.py) | 已修改 | 区分登记教材、追加来源和推进导入修订的投影规则，原件移除另有事实与投影。 本轮补订或核对的声明包括 MaterialSourceFact.ref、record、validate、validate_removal。 |
| [server/src/deermind/product/materials/focused_revision.py](../server/src/deermind/product/materials/focused_revision.py) | 已修改 | 核对 pending 批保留未选内容及原读页，已决定批仅重建焦点项；模块说明已交代局部修订目的。 本轮补订或核对的声明包括 revise_item。 |
| [server/src/deermind/product/materials/intake.py](../server/src/deermind/product/materials/intake.py) | 已修改 | 已采用候选与父题必须仍有效，回写受理须匹配提交触发事件；保留锁内复核和跨域投递的说明。 本轮补订或核对的声明包括 MaterialIntake、MaterialIntake.detail、MaterialIntake.submit、MaterialIntake.receive_result。 |
| [server/src/deermind/product/materials/intake_facts.py](../server/src/deermind/product/materials/intake_facts.py) | 已修改 | 提交触发事件、采用候选与父题绑定按事实对齐，状态更新投影有明确提交身份。 本轮补订或核对的声明包括 validate、project。 |
| [server/src/deermind/product/materials/prompts/book_outline/v1/instructions.md](../server/src/deermind/product/materials/prompts/book_outline/v1/instructions.md) | 保留原件 | 版本化模型提示词。你是教材原文校对助手。直接影响模型输入，保留原文。 |
| [server/src/deermind/product/materials/prompts/book_teaching/v1/instructions.md](../server/src/deermind/product/materials/prompts/book_teaching/v1/instructions.md) | 保留原件 | 版本化模型提示词。依据指定版本内容树的原文，把教学任务及方法归入其章或节。直接影响模型输入，保留原文。 |
| [server/src/deermind/product/materials/prompts/book_teaching/v2/instructions.md](../server/src/deermind/product/materials/prompts/book_teaching/v2/instructions.md) | 保留原件 | 版本化模型提示词。从输入的 nodes 识别本章或本节实际教学的任务，再逐项查 tasks 中已登记的任务与方法。直接影响模型输入，保留原文。 |
| [server/src/deermind/product/materials/prompts/book_teaching/v3/instructions.md](../server/src/deermind/product/materials/prompts/book_teaching/v3/instructions.md) | 保留原件 | 版本化模型提示词。从给定教材内容树提炼学生能完成的学习任务。直接影响模型输入，保留原文。 |
| [server/src/deermind/product/materials/prompts/book_teaching/v4/instructions.md](../server/src/deermind/product/materials/prompts/book_teaching/v4/instructions.md) | 保留原件 | 版本化模型提示词。从给定内容树生成教学提炼草稿。直接影响模型输入，保留原文。 |
| [server/src/deermind/product/materials/prompts/material_extraction/v1/instructions.md](../server/src/deermind/product/materials/prompts/material_extraction/v1/instructions.md) | 保留原件 | 版本化模型提示词。你是教材助手。直接影响模型输入，保留原文。 |
| [server/src/deermind/product/materials/prompts/material_extraction/v2/instructions.md](../server/src/deermind/product/materials/prompts/material_extraction/v2/instructions.md) | 保留原件 | 版本化模型提示词。根据管理员这次的要求和实际提供的页图，提交可对照原书核对的候选。直接影响模型输入，保留原文。 |
| [server/src/deermind/product/materials/prompts/material_extraction/v3/instructions.md](../server/src/deermind/product/materials/prompts/material_extraction/v3/instructions.md) | 保留原件 | 版本化模型提示词。根据管理员这次的要求和实际提供的页图，提交可对照原书核对的候选。直接影响模型输入，保留原文。 |
| [server/src/deermind/product/materials/prompts/material_extraction/v4/instructions.md](../server/src/deermind/product/materials/prompts/material_extraction/v4/instructions.md) | 保留原件 | 版本化模型提示词。根据管理员这次的要求和实际提供的页图，提交可对照原书核对的候选。直接影响模型输入，保留原文。 |
| [server/src/deermind/product/materials/prompts/material_extraction/v5/instructions.md](../server/src/deermind/product/materials/prompts/material_extraction/v5/instructions.md) | 保留原件 | 版本化模型提示词。根据管理员这次的要求和实际提供的页图，提交可对照原书核对的候选。直接影响模型输入，保留原文。 |
| [server/src/deermind/product/materials/prompts/material_extraction/v6/instructions.md](../server/src/deermind/product/materials/prompts/material_extraction/v6/instructions.md) | 保留原件 | 版本化模型提示词。根据管理员这次的要求和实际提供的页图，提交可对照原书核对的候选。直接影响模型输入，保留原文。 |
| [server/src/deermind/product/materials/proposals.py](../server/src/deermind/product/materials/proposals.py) | 已修改 | 审查局部键、类别、父题和来源页与程序提供材料的对应，模型候选的绑定边界已有说明。 本轮调整普通注释或模块说明，保留类型的运行时描述。 |
| [server/src/deermind/product/materials/receiving.py](../server/src/deermind/product/materials/receiving.py) | 已修改 | 补原件核验、登记或补件及原收据回读约定；核对已登记拒绝和临时存储故障的路径。 本轮补订或核对的声明包括 import_ref、cursor_position、require_empty_domain、MaterialReceiving。 |
| [server/src/deermind/product/materials/teaching_copy.py](../server/src/deermind/product/materials/teaching_copy.py) | 已修改 | 说明从旧版直接知识、先导任务和方法依赖重建草稿时使用稳定局部编号。 本轮补订或核对的声明包括 local_key、copy_legacy。 |
| [server/src/deermind/product/materials/teaching_model.py](../server/src/deermind/product/materials/teaching_model.py) | 已修改 | 说明拓扑顺序、知识任务与检验路径的归属，以及返回领域成员交给教材事务发布。 本轮补订或核对的声明包括 invalid、validate_model、published_task_id、published_method_id。 |
| [server/src/deermind/product/persistence/receipts.py](../server/src/deermind/product/persistence/receipts.py) | 已修改 | 修正旧注，明确等待发生在竞争唯一键的 INSERT 处。持行锁后缺同步结果会报冲突，旧注声称此分支等待提交。 本轮调整普通注释或模块说明，保留类型的运行时描述。 |
| [server/src/deermind/product/public/__init__.py](../server/src/deermind/product/public/__init__.py) | 已核对 | 包入口仅声明产品公开类型与端口，不在导入时装配资源。 |
| [server/src/deermind/product/public/auth_config.py](../server/src/deermind/product/public/auth_config.py) | 已修改 | 核对显式来源白名单和本机回环 HTTP 例外的判定，保留紧邻来源解析的说明。 本轮补订或核对的声明包括 AuthConfig、AuthConfig.cookie_name、AuthConfig.from_environment。 |
| [server/src/deermind/product/public/authentication.py](../server/src/deermind/product/public/authentication.py) | 已修改 | 补认证协议的换号撤销、期望会话和退出 CSRF 约定，保留认证响应模型的 Schema 描述。 本轮补订或核对的声明包括 LoginResult、Authentication.sign_in、Authentication.session、Authentication.sign_out。 |
| [server/src/deermind/product/public/catalog.py](../server/src/deermind/product/public/catalog.py) | 已修改 | 课程身份和版本化指引改用中文说明。is_default 是对外计算字段，保持其序列化描述。 本轮调整普通注释或模块说明，保留类型的运行时描述。 |
| [server/src/deermind/product/public/chapter_associations.py](../server/src/deermind/product/public/chapter_associations.py) | 已修改 | 补章节关联的基线修订、知识来源和请求收据合同，DTO 保持原 Schema。 本轮补订或核对的声明包括 ChapterAssociationService、ChapterAssociationService.decide。 |
| [server/src/deermind/product/public/courses.py](../server/src/deermind/product/public/courses.py) | 已修改 | 补课程检查与发布、空间进入与只读刷新、目标依据和事件查询的授权及分页合同。 本轮补订或核对的声明包括 CourseCheckService、CourseCheckService.check、CourseApplyService、CourseApplyService.confirm。 |
| [server/src/deermind/product/public/errors.py](../server/src/deermind/product/public/errors.py) | 已核对 | 仅定义收据输入冲突异常，面向调用方的模块与异常说明已足够。 |
| [server/src/deermind/product/public/learning_targets.py](../server/src/deermind/product/public/learning_targets.py) | 已修改 | 补指定目标版本回读和保存时的依据约定，目标项与 Claim 引用由类型表述。 本轮补订或核对的声明包括 LearningTargets、LearningTargets.detail、LearningTargets.save。 |
| [server/src/deermind/product/public/material_assistant.py](../server/src/deermind/product/public/material_assistant.py) | 已修改 | 补固定批次采用、本轮助手受理、消息续页上界的协议说明，候选视图字段保留。 本轮补订或核对的声明包括 MaterialAdoptionService、MaterialAssistantService、MaterialAssistantService.accept、MaterialAssistantService.history。 |
| [server/src/deermind/product/public/material_editions.py](../server/src/deermind/product/public/material_editions.py) | 已修改 | 教材编辑和学生固定版本阅读合同补中文文件头，既有版本和教学模型字段仍是对外 Schema。 本轮调整普通注释或模块说明，保留类型的运行时描述。 |
| [server/src/deermind/product/public/material_intake.py](../server/src/deermind/product/public/material_intake.py) | 已修改 | 区分提交受理与领域侧接收，补固定候选、父题引用及投递状态的调用边界。 本轮补订或核对的声明包括 MaterialIntakeService、MaterialIntakeService.submit。 |
| [server/src/deermind/product/public/materials.py](../server/src/deermind/product/public/materials.py) | 已修改 | 补上传授权、补件范围及下载流由调用方关闭的合同，不变更文件收据模型。 本轮补订或核对的声明包括 MaterialDeletionService、MaterialService、MaterialService.authorize_upload、MaterialService.download。 |
| [server/src/deermind/product/public/notice.py](../server/src/deermind/product/public/notice.py) | 已核对 | 告知文本是测试账号运行时内容，保留版本标识和既有显示文字。 |
| [server/src/deermind/product/public/usage.py](../server/src/deermind/product/public/usage.py) | 已修改 | 补本人确认的会话、告知及条件修订约定，状态模型字段保持原样。 本轮补订或核对的声明包括 UsageService、UsageService.confirm。 |

## 后端 · spaces

| 文件 | 结论 | 核对内容 |
| --- | --- | --- |
| [server/src/deermind/spaces/__init__.py](../server/src/deermind/spaces/__init__.py) | 已核对 | 只有模型空间包说明，没有资源装配或业务动作。 |
| [server/src/deermind/spaces/domain/__init__.py](../server/src/deermind/spaces/domain/__init__.py) | 已核对 | 仅声明领域定义与领域对象的所有权，包导入没有副作用。 |
| [server/src/deermind/spaces/domain/analysis.py](../server/src/deermind/spaces/domain/analysis.py) | 已修改 | 补受理时固定题目、定义和原请求身份的约定。核对产物须匹配题目和版本才可用于后续入库。 本轮补订或核对的声明包括 artifact_ref、DomainAnalysis、DomainAnalysis.lock、DomainAnalysis.check。 |
| [server/src/deermind/spaces/domain/analysis_facts.py](../server/src/deermind/spaces/domain/analysis_facts.py) | 已修改 | 核对分析产物与事件域、固定产物引用、记录编号一致，保持事件模型描述。 本轮补订或核对的声明包括 validate、project。 |
| [server/src/deermind/spaces/domain/course_readiness.py](../server/src/deermind/spaces/domain/course_readiness.py) | 已修改 | 补讲解与检测两类缺口的返回顺序，核对知识依赖和直接检验路径的用途。 本轮补订或核对的声明包括 check_methods。 |
| [server/src/deermind/spaces/domain/definitions.py](../server/src/deermind/spaces/domain/definitions.py) | 已修改 | 补教材域成员投影完毕后才能登记检验路径的原因，保留锁领域再检查成员头版的写入顺序。 本轮补订或核对的声明包括 administrator、receipt_key、save_result、saved_response。 |
| [server/src/deermind/spaces/domain/evaluation_references.py](../server/src/deermind/spaces/domain/evaluation_references.py) | 已核对 | 查读要求 Domain 所有者、限定类型、固定版本和完整对象，跨域或已删除均不返回。 |
| [server/src/deermind/spaces/domain/facts.py](../server/src/deermind/spaces/domain/facts.py) | 已修改 | 核对成员或领域根对象、创建和软删除等动作与版本记录一致，原说明包含关键身份约束。 本轮补订或核对的声明包括 DomainVersion.utc_time、version_ref、validate_saved。 |
| [server/src/deermind/spaces/domain/generated_tasks.py](../server/src/deermind/spaces/domain/generated_tasks.py) | 已修改 | 只物化已获准方法索引的候选，核对审查结果编号必须完整且唯一；候选模型是模型合同。 本轮调整普通注释或模块说明，保留类型的运行时描述。 |
| [server/src/deermind/spaces/domain/instance_facts.py](../server/src/deermind/spaces/domain/instance_facts.py) | 已修改 | 核对题目不可变版本和待办结果各自投影，包含同一事件重复调用时的收据判定。 本轮补订或核对的声明包括 project_instance、project_items。 |
| [server/src/deermind/spaces/domain/instance_management.py](../server/src/deermind/spaces/domain/instance_management.py) | 已修改 | 在保存入口说明新建版本、软删除和请求指纹。核对头版本与历史版本的读取区别。 本轮补订或核对的声明包括 InstanceManagement、InstanceManagement.read、InstanceManagement.list_instances、InstanceManagement.save。 |
| [server/src/deermind/spaces/domain/instances.py](../server/src/deermind/spaces/domain/instances.py) | 已修改 | 核对固定题目读取、任务和方法的可采用性及知识引用去重，已有就近说明。 本轮补订或核对的声明包括 load_instance、require_definition、validate_instance、instance_event。 |
| [server/src/deermind/spaces/domain/intake.py](../server/src/deermind/spaces/domain/intake.py) | 已修改 | 题目待办按教材来源去重，题内参考须定位父题；候选原文沿固定事件读取，现有说明足够。 本轮补订或核对的声明包括 IntakeItem.reference、IntakeItem.view、DomainIntake、DomainIntake.list_items。 |
| [server/src/deermind/spaces/domain/intake_processing.py](../server/src/deermind/spaces/domain/intake_processing.py) | 已修改 | 补锁内重算待办计划和同批实例依赖的说明，纠正把实例保存事件称作定义保存事件。 本轮补订或核对的声明包括 Plan、IntakeProcessing、IntakeProcessing.invalidate_source、IntakeProcessing.parent_instance。 |
| [server/src/deermind/spaces/domain/kc_path_facts.py](../server/src/deermind/spaces/domain/kc_path_facts.py) | 已修改 | 未就绪仅含依据产物，确认事件还须对齐路径、固定版本和产物，已有事件基数说明。 本轮补订或核对的声明包括 path_ref、basis_ref、path_records、validate_path_event。 |
| [server/src/deermind/spaces/domain/kc_paths.py](../server/src/deermind/spaces/domain/kc_paths.py) | 已核对 | 核对 Task、Solution、KC 的固定版本及请求重放；区分检验不足的依据与正式确认路径。 |
| [server/src/deermind/spaces/domain/prompts/check_supply/v1/instructions.md](../server/src/deermind/spaces/domain/prompts/check_supply/v1/instructions.md) | 保留原件 | 版本化模型提示词。独立按题面解题，再用给出的 Task、方法、用途、文字条件和接触范围核对。直接影响模型输入，保留原文。 |
| [server/src/deermind/spaces/domain/prompts/domain_intake_analysis/v5/compare.md](../server/src/deermind/spaces/domain/prompts/domain_intake_analysis/v5/compare.md) | 保留原件 | 版本化模型提示词。只比较本题或参考与指定定义，draft必须为null。直接影响模型输入，保留原文。 |
| [server/src/deermind/spaces/domain/prompts/domain_intake_analysis/v5/extract.md](../server/src/deermind/spaces/domain/prompts/domain_intake_analysis/v5/extract.md) | 保留原件 | 版本化模型提示词。根据教材源码提出一个可复用定义草稿，保留缺口，不编造依赖、编号或方法关系。直接影响模型输入，保留原文。 |
| [server/src/deermind/spaces/domain/prompts/domain_intake_analysis/v5/instructions.md](../server/src/deermind/spaces/domain/prompts/domain_intake_analysis/v5/instructions.md) | 保留原件 | 版本化模型提示词。处理教材入库的固定材料，只输出结构化结论。直接影响模型输入，保留原文。 |
| [server/src/deermind/spaces/domain/prompts/generate_supply/v2/instructions.md](../server/src/deermind/spaces/domain/prompts/generate_supply/v2/instructions.md) | 保留原件 | 版本化模型提示词。根据 task_text、method_text 和 requested 生成不足的题。直接影响模型输入，保留原文。 |
| [server/src/deermind/spaces/domain/public.py](../server/src/deermind/spaces/domain/public.py) | 已修改 | 补目录分页的修订边界、固定依赖读取、分析受理和教材事务发布合同，保留领域模型 Schema。 本轮补订或核对的声明包括 DomainIntakeQueries、DomainIntakeQueries.find_material_parent、definition_content、task_gaps。 |
| [server/src/deermind/spaces/domain/relationships.py](../server/src/deermind/spaces/domain/relationships.py) | 已修改 | 核对任务与方法先导关系及方法到知识的反向索引，读取保留来源方法的版本。 本轮补订或核对的声明包括 references、relationship_error、apply_references。 |
| [server/src/deermind/spaces/domain/rich_content.py](../server/src/deermind/spaces/domain/rich_content.py) | 已修改 | 核对富文本的来源区域、表格列类型、图轴尺度和图形引用，校验器已有约束说明。 本轮补订或核对的声明包括 identifiers、check_decimal_cell、check_sources、check_chart_data。 |
| [server/src/deermind/spaces/domain/supply.py](../server/src/deermind/spaces/domain/supply.py) | 已修改 | 核对触发事件去重、事务内二次查重、库存与启动生成的分支，现有说明已覆盖。 本轮补订或核对的声明包括 TaskSupply、TaskSupply.find_batch_result、TaskSupply.read_supplied_question、TaskSupply.read_fixed_question。 |
| [server/src/deermind/spaces/domain/supply_facts.py](../server/src/deermind/spaces/domain/supply_facts.py) | 已修改 | 检查预备输入与正式供题批次各自的记录基数和投影目标，保留相应说明。 本轮补订或核对的声明包括 project。 |
| [server/src/deermind/spaces/domain/supply_generation.py](../server/src/deermind/spaces/domain/supply_generation.py) | 已修改 | 生成与独立复核都依赖固定供题依据，只有通过物化与检查的题目进入保存，保留现有说明。 本轮补订或核对的声明包括 reference、record、GenerateSupply、GenerateSupply.basis。 |
| [server/src/deermind/spaces/domain/supply_selection.py](../server/src/deermind/spaces/domain/supply_selection.py) | 已修改 | 核对接触历史未知、任务版本或方法不符、检测无答案依据时的处理，已有筛题边界说明。 本轮补订或核对的声明包括 EligibleInstance。 |
| [server/src/deermind/spaces/evaluation/assessment_models.py](../server/src/deermind/spaces/evaluation/assessment_models.py) | 已修改 | 补按教材任务与方法核验全套标准、派生判据编号、Claim 与事务共同发布和成员归属的约束。 本轮补订或核对的声明包括 item、validate、project、save_fact。 |
| [server/src/deermind/spaces/evaluation/basis.py](../server/src/deermind/spaces/evaluation/basis.py) | 已修改 | 中文说明按结果或源事件追溯证据，核对固定空间、方法版本、方面和分页范围。 本轮补订或核对的声明包括 EvaluationBasis.target、EvaluationBasis.evidence、EvaluationBasis.from_event、EvaluationBasis.belief。 |
| [server/src/deermind/spaces/evaluation/belief.py](../server/src/deermind/spaces/evaluation/belief.py) | 已修改 | 修正参数说明。实现要求已掌握的答对概率 1-slip 高于猜中概率 guess，原注误写成 slip 小于 guess。 本轮补订或核对的声明包括 BeliefParameters、ObservationUpdate、validate_parameters。 |
| [server/src/deermind/spaces/evaluation/conditions.py](../server/src/deermind/spaces/evaluation/conditions.py) | 已修改 | 核对布尔值不作为整数、有限数值与受限 Schema 递归校验，以及目标条件解析，已有相应说明。 本轮补订或核对的声明包括 verify_schema。 |
| [server/src/deermind/spaces/evaluation/definition_facts.py](../server/src/deermind/spaces/evaluation/definition_facts.py) | 已修改 | 核对 Claim 版本事件与领域、任务、请求、记录身份对齐，重放使用投影收据。 本轮补订或核对的声明包括 validate、project。 |
| [server/src/deermind/spaces/evaluation/definitions.py](../server/src/deermind/spaces/evaluation/definitions.py) | 已修改 | 核对方法判据及方面规则归属、条件模式和锁内头修订检查，原有说明涵盖修订冲突。 本轮补订或核对的声明包括 ClaimDefinitions、ClaimDefinitions.list_claims、ClaimDefinitions.detail、ClaimDefinitions.receipt。 |
| [server/src/deermind/spaces/evaluation/goal_calculation.py](../server/src/deermind/spaces/evaluation/goal_calculation.py) | 已修改 | 明确目标条件覆盖只决定能否使用已保存观测概率，未对子集重算；核对任选与全部方法的聚合规则。 本轮补订或核对的声明包括 CoveredAnswer、Observation、derive_target。 |
| [server/src/deermind/spaces/evaluation/goal_facts.py](../server/src/deermind/spaces/evaluation/goal_facts.py) | 已修改 | 说明固定输入、计算结果及当前指针的所有者；核对只有结果获准应用到当前态时才推进指针。 本轮补订或核对的声明包括 validate、project。 |
| [server/src/deermind/spaces/evaluation/goal_results.py](../server/src/deermind/spaces/evaluation/goal_results.py) | 已修改 | 补固定采用下目标结果的中文说明，核对迟到掌握快照和已变目标依据不得覆盖当前结果。 本轮补订或核对的声明包括 result_ref、GoalResults、GoalResults.progress、GoalResults.receive。 |
| [server/src/deermind/spaces/evaluation/history_conditions.py](../server/src/deermind/spaces/evaluation/history_conditions.py) | 已修改 | 明确 MAX_HISTORY 在按任务和方法分组前限制整个空间的历史合格证据，超限返回空历史条件；本次未改此范围。 本轮补订或核对的声明包括 History、collect。 |
| [server/src/deermind/spaces/evaluation/input_facts.py](../server/src/deermind/spaces/evaluation/input_facts.py) | 已修改 | 校验输入记录与所属空间、触发事件、源序号一致，原有注释已解释持久化证据的定位要求。 本轮补订或核对的声明包括 validate、project。 |
| [server/src/deermind/spaces/evaluation/inputs.py](../server/src/deermind/spaces/evaluation/inputs.py) | 已修改 | 核对固定采用与 Claim 版本、锁内重复受理检查和有界材料的准备，原说明与分支对应。 本轮补订或核对的声明包括 EvaluationMaterials、find_prepared、EvaluationInputs、EvaluationInputs.prepare。 |
| [server/src/deermind/spaces/evaluation/interpretation.py](../server/src/deermind/spaces/evaluation/interpretation.py) | 已修改 | 修正判据去冲突的边界。跨候选冲突可降为未知，同一候选内相同判据互相矛盾仍可能通过达成集合检查，留待行为修复。 本轮补订或核对的声明包括 Choice。 |
| [server/src/deermind/spaces/evaluation/interpretation_facts.py](../server/src/deermind/spaces/evaluation/interpretation_facts.py) | 已修改 | 输入引用与解释编号须同属该事件；投影只接收可解码的已保存记录，保留原说明。 本轮补订或核对的声明包括 validate、project。 |
| [server/src/deermind/spaces/evaluation/mastery.py](../server/src/deermind/spaces/evaluation/mastery.py) | 已修改 | 补源触发、尝试和头快照的复核约定。证据去重、信念修订、结果落库使用同一批次。 本轮补订或核对的声明包括 evidence_record、calculate_revision、projected_item、Mastery。 |
| [server/src/deermind/spaces/evaluation/mastery_facts.py](../server/src/deermind/spaces/evaluation/mastery_facts.py) | 已修改 | 补证据、信念修订及掌握快照的中文职责，核对投影按发布序号保护当前头指针。 本轮补订或核对的声明包括 ref、fact、validate、project。 |
| [server/src/deermind/spaces/evaluation/operations.py](../server/src/deermind/spaces/evaluation/operations.py) | 已修改 | 说明早到通知会等待队首评价材料而不会越过队首。轮询只扫描空闲游标，未验证集群恢复时延。 本轮补订或核对的声明包括 EvaluationOperations、EvaluationOperations.receive、EvaluationOperations.advance、EvaluationOperations.reconcile。 |
| [server/src/deermind/spaces/evaluation/prompts/book_assessment/v1/instructions.md](../server/src/deermind/spaces/evaluation/prompts/book_assessment/v1/instructions.md) | 保留原件 | 版本化模型提示词。为给定教学任务拟定可观察、允许教师复核的评估标准。直接影响模型输入，保留原文。 |
| [server/src/deermind/spaces/evaluation/prompts/interpret_submission/v1/instructions.md](../server/src/deermind/spaces/evaluation/prompts/interpret_submission/v1/instructions.md) | 保留原件 | 版本化模型提示词。你核对学生本次的实际作答。直接影响模型输入，保留原文。 |
| [server/src/deermind/spaces/evaluation/prompts/interpret_teaching/v1/instructions.md](../server/src/deermind/spaces/evaluation/prompts/interpret_teaching/v1/instructions.md) | 保留原件 | 版本化模型提示词。核对本次教学机会里已经提供的内容。直接影响模型输入，保留原文。 |
| [server/src/deermind/spaces/evaluation/public.py](../server/src/deermind/spaces/evaluation/public.py) | 已修改 | 补 Claim 历史修订和评价依据查询的调用约定，核对结果、证据、方面与方法版本的范围。 本轮补订或核对的声明包括 ClaimService、ClaimService.detail、EvaluationBasisService、EvaluationBasisService.target。 |
| [server/src/deermind/spaces/evaluation/publication.py](../server/src/deermind/spaces/evaluation/publication.py) | 已修改 | 补正式快照引用的中文说明，核对触发键一致且已落库才可公开发布。 本轮补订或核对的声明包括 result_key、check_result、find_result、MasteryPublication。 |
| [server/src/deermind/spaces/evaluation/sequence.py](../server/src/deermind/spaces/evaluation/sequence.py) | 已修改 | 补选队首、登记在办源事件及核对后推进游标的事务前提，清理重复类型检查说明。 本轮补订或核对的声明包括 next_source、begin、protect、finish。 |
| [server/src/deermind/spaces/interaction/answer_feedback.py](../server/src/deermind/spaces/interaction/answer_feedback.py) | 已修改 | 补调用方事务内保存反馈的中文说明；核对检测轮或教学练习的作答引用范围。 本轮补订或核对的声明包括 AnswerContext、read_answer_context、save_answer_feedback、save_submission。 |
| [server/src/deermind/spaces/interaction/blueprints.py](../server/src/deermind/spaces/interaction/blueprints.py) | 已修改 | 核对 start/end 双向可达、转移动作和绑定范围，现有注释覆盖无孤岛及动作授权条件。 本轮补订或核对的声明包括 validate_blueprint、validate_bindings。 |
| [server/src/deermind/spaces/interaction/chat_lifecycle.py](../server/src/deermind/spaces/interaction/chat_lifecycle.py) | 已修改 | 补候选引文和当前输入在持锁后的复核，以及检测活动与在途轮次或剩余题单共同收束。 本轮补订或核对的声明包括 ask_after_detection、apply_signal。 |
| [server/src/deermind/spaces/interaction/config_facts.py](../server/src/deermind/spaces/interaction/config_facts.py) | 已修改 | 核对绑定修订、解析包和记录身份矩阵，重放时依据单次事件收据投影。 本轮补订或核对的声明包括 validate、project。 |
| [server/src/deermind/spaces/interaction/configurations.py](../server/src/deermind/spaces/interaction/configurations.py) | 已修改 | 核对新建、替换绑定、节点删除与配置包修订的关系，旧引用保持固定读取。 本轮补订或核对的声明包括 scope_id、ActivityConfigs、ActivityConfigs.detail、ActivityConfigs.fixed_config。 |
| [server/src/deermind/spaces/interaction/conversation.py](../server/src/deermind/spaces/interaction/conversation.py) | 已修改 | 核对控制收据、空间归属、子活动返回点及消息与活动同事务提交，已有关键分支说明。 本轮补订或核对的声明包括 event_access、Conversation.search_history、Conversation.replay_control、Conversation.save_control_result。 |
| [server/src/deermind/spaces/interaction/conversation_facts.py](../server/src/deermind/spaces/interaction/conversation_facts.py) | 已修改 | 活动首版需身份记录，后续仅追加修订；消息归属、决定、上下文各有事件记录矩阵。 本轮补订或核对的声明包括 ActivitySettings.settings_id。 |
| [server/src/deermind/spaces/interaction/detection_help.py](../server/src/deermind/spaces/interaction/detection_help.py) | 已修改 | 求助引文须出自受理原话，实质帮助先结束轮次再进入辅导流程，已有说明。 本轮补订或核对的声明包括 provided_help_event。 |
| [server/src/deermind/spaces/interaction/detection_plans.py](../server/src/deermind/spaces/interaction/detection_plans.py) | 已修改 | 核对任选方法和全部方法的题单拆分、目标到章节的可用来源以及准备态记录顺序。 本轮补订或核对的声明包括 validate、project、PlanRequirements、supply_request。 |
| [server/src/deermind/spaces/interaction/detection_preparation.py](../server/src/deermind/spaces/interaction/detection_preparation.py) | 已修改 | 准备题单只收录满足固定要求的供题结果，缺口、去重和等待学生确认的边界已有说明。 本轮补订或核对的声明包括 DetectionPreparation、DetectionPreparation.prepare、DetectionPreparation.finish。 |
| [server/src/deermind/spaces/interaction/evaluation_basis.py](../server/src/deermind/spaces/interaction/evaluation_basis.py) | 已修改 | 历史方法归属查询补中文说明，核对事件片段归属与原文完整性后才作为评价材料。 本轮补订或核对的声明包括 EvaluationFacts、EvaluationFacts.read、EvaluationFacts.prior_questions。 |
| [server/src/deermind/spaces/interaction/guide_flow.py](../server/src/deermind/spaces/interaction/guide_flow.py) | 已修改 | 补固定指引与活动类型、版本匹配失败时返回空的契约，动作集由程序提供。 本轮补订或核对的声明包括 guide_config。 |
| [server/src/deermind/spaces/interaction/help_facts.py](../server/src/deermind/spaces/interaction/help_facts.py) | 已修改 | 求助阶段记录及需要附带的取消进度有明确基数与归属校验，保留现有说明。 本轮补订或核对的声明包括 payload、validate、project。 |
| [server/src/deermind/spaces/interaction/history.py](../server/src/deermind/spaces/interaction/history.py) | 已修改 | 复核同一查询中的活动身份与修订，消息续页沿用首屏上界，游标不能跨空间和目录范围。 本轮补订或核对的声明包括 LifecycleContext、current_round。 |
| [server/src/deermind/spaces/interaction/learning_materials.py](../server/src/deermind/spaces/interaction/learning_materials.py) | 已修改 | 中文说明编号授权、完整块预算和读取时的活动状态。两条工具参数模型英文说明进入 Schema，保留原文。 本轮补订或核对的声明包括 reply_materials、selected_reference、result、unavailable。 |
| [server/src/deermind/spaces/interaction/mastery_wait.py](../server/src/deermind/spaces/interaction/mastery_wait.py) | 已修改 | 中文说明等待的是指定作答的正式掌握发布，核对空间、触发键、轮次切换和超时后的跟进。 本轮补订或核对的声明包括 policy、wait_for_mastery、follow_up_context、complete_mastery_follow_up。 |
| [server/src/deermind/spaces/interaction/memory_facts.py](../server/src/deermind/spaces/interaction/memory_facts.py) | 已修改 | 核对摘要或记忆引用正式原话，冲突时无法推进记忆头修订，相关边界已说明。 本轮补订或核对的声明包括 MemoryRevision.identity、validate、read、revise。 |
| [server/src/deermind/spaces/interaction/memory_steps.py](../server/src/deermind/spaces/interaction/memory_steps.py) | 已修改 | 核对只概括已提交的旧消息，保存复核活动和前序摘要以免覆盖更新。 本轮补订或核对的声明包括 prepare、save、remember_from_reply。 |
| [server/src/deermind/spaces/interaction/prompts/student_conversation/v14/after_evaluation.md](../server/src/deermind/spaces/interaction/prompts/student_conversation/v14/after_evaluation.md) | 保留原件 | 版本化模型提示词。只按本轮已发布掌握结果解读，不新增判断。直接影响模型输入，保留原文。 |
| [server/src/deermind/spaces/interaction/prompts/student_conversation/v14/after_round.md](../server/src/deermind/spaces/interaction/prompts/student_conversation/v14/after_round.md) | 保留原件 | 版本化模型提示词。关闭检测轮后的辅导候选按已完成的求助分类生成。直接影响模型输入，保留原文。 |
| [server/src/deermind/spaces/interaction/prompts/student_conversation/v14/check_teaching.md](../server/src/deermind/spaces/interaction/prompts/student_conversation/v14/check_teaching.md) | 保留原件 | 版本化模型提示词。复核唯一教学上下文所允许的规则、转移和引文。直接影响模型输入，保留原文。 |
| [server/src/deermind/spaces/interaction/prompts/student_conversation/v14/instructions.md](../server/src/deermind/spaces/interaction/prompts/student_conversation/v14/instructions.md) | 保留原件 | 版本化模型提示词。当前输入、历史消息与不同模式的回复动作有各自边界。直接影响模型输入，保留原文。 |
| [server/src/deermind/spaces/interaction/prompts/student_conversation/v14/summary.md](../server/src/deermind/spaces/interaction/prompts/student_conversation/v14/summary.md) | 保留原件 | 版本化模型提示词。仅用已提交消息及既有摘要概括当前活动。直接影响模型输入，保留原文。 |
| [server/src/deermind/spaces/interaction/prompts/student_conversation/v15/after_evaluation.md](../server/src/deermind/spaces/interaction/prompts/student_conversation/v15/after_evaluation.md) | 保留原件 | 版本化模型提示词。只按本轮已发布掌握结果解读，不新增判断。直接影响模型输入，保留原文。 |
| [server/src/deermind/spaces/interaction/prompts/student_conversation/v15/after_round.md](../server/src/deermind/spaces/interaction/prompts/student_conversation/v15/after_round.md) | 保留原件 | 版本化模型提示词。关闭检测轮后的辅导候选按已完成的求助分类生成。直接影响模型输入，保留原文。 |
| [server/src/deermind/spaces/interaction/prompts/student_conversation/v15/check_teaching.md](../server/src/deermind/spaces/interaction/prompts/student_conversation/v15/check_teaching.md) | 保留原件 | 版本化模型提示词。复核唯一教学上下文所允许的规则、转移和引文。直接影响模型输入，保留原文。 |
| [server/src/deermind/spaces/interaction/prompts/student_conversation/v15/instructions.md](../server/src/deermind/spaces/interaction/prompts/student_conversation/v15/instructions.md) | 保留原件 | 版本化模型提示词。当前输入、历史消息与不同模式的回复动作有各自边界。直接影响模型输入，保留原文。 |
| [server/src/deermind/spaces/interaction/prompts/student_conversation/v15/summary.md](../server/src/deermind/spaces/interaction/prompts/student_conversation/v15/summary.md) | 保留原件 | 版本化模型提示词。仅用已提交消息及既有摘要概括当前活动。直接影响模型输入，保留原文。 |
| [server/src/deermind/spaces/interaction/prompts/student_conversation/v16/after_evaluation.md](../server/src/deermind/spaces/interaction/prompts/student_conversation/v16/after_evaluation.md) | 保留原件 | 版本化模型提示词。只按本轮已发布掌握结果解读，不新增判断。直接影响模型输入，保留原文。 |
| [server/src/deermind/spaces/interaction/prompts/student_conversation/v16/after_round.md](../server/src/deermind/spaces/interaction/prompts/student_conversation/v16/after_round.md) | 保留原件 | 版本化模型提示词。关闭检测轮后的辅导候选按已完成的求助分类生成。直接影响模型输入，保留原文。 |
| [server/src/deermind/spaces/interaction/prompts/student_conversation/v16/check_teaching.md](../server/src/deermind/spaces/interaction/prompts/student_conversation/v16/check_teaching.md) | 保留原件 | 版本化模型提示词。复核唯一教学上下文所允许的规则、转移和引文。直接影响模型输入，保留原文。 |
| [server/src/deermind/spaces/interaction/prompts/student_conversation/v16/instructions.md](../server/src/deermind/spaces/interaction/prompts/student_conversation/v16/instructions.md) | 保留原件 | 版本化模型提示词。当前输入、历史消息与不同模式的回复动作有各自边界。直接影响模型输入，保留原文。 |
| [server/src/deermind/spaces/interaction/prompts/student_conversation/v16/summary.md](../server/src/deermind/spaces/interaction/prompts/student_conversation/v16/summary.md) | 保留原件 | 版本化模型提示词。仅用已提交消息及既有摘要概括当前活动。直接影响模型输入，保留原文。 |
| [server/src/deermind/spaces/interaction/prompts/student_conversation/v17/after_evaluation.md](../server/src/deermind/spaces/interaction/prompts/student_conversation/v17/after_evaluation.md) | 保留原件 | 版本化模型提示词。只按本轮已发布掌握结果解读，不新增判断。直接影响模型输入，保留原文。 |
| [server/src/deermind/spaces/interaction/prompts/student_conversation/v17/after_round.md](../server/src/deermind/spaces/interaction/prompts/student_conversation/v17/after_round.md) | 保留原件 | 版本化模型提示词。关闭检测轮后的辅导候选按已完成的求助分类生成。直接影响模型输入，保留原文。 |
| [server/src/deermind/spaces/interaction/prompts/student_conversation/v17/check_teaching.md](../server/src/deermind/spaces/interaction/prompts/student_conversation/v17/check_teaching.md) | 保留原件 | 版本化模型提示词。复核唯一教学上下文所允许的规则、转移和引文。直接影响模型输入，保留原文。 |
| [server/src/deermind/spaces/interaction/prompts/student_conversation/v17/instructions.md](../server/src/deermind/spaces/interaction/prompts/student_conversation/v17/instructions.md) | 保留原件 | 版本化模型提示词。当前输入、历史消息与不同模式的回复动作有各自边界。直接影响模型输入，保留原文。 |
| [server/src/deermind/spaces/interaction/prompts/student_conversation/v17/summary.md](../server/src/deermind/spaces/interaction/prompts/student_conversation/v17/summary.md) | 保留原件 | 版本化模型提示词。仅用已提交消息及既有摘要概括当前活动。直接影响模型输入，保留原文。 |
| [server/src/deermind/spaces/interaction/prompts/student_conversation/v18/after_evaluation.md](../server/src/deermind/spaces/interaction/prompts/student_conversation/v18/after_evaluation.md) | 保留原件 | 版本化模型提示词。只按本轮已发布掌握结果解读，不新增判断。直接影响模型输入，保留原文。 |
| [server/src/deermind/spaces/interaction/prompts/student_conversation/v18/after_round.md](../server/src/deermind/spaces/interaction/prompts/student_conversation/v18/after_round.md) | 保留原件 | 版本化模型提示词。关闭检测轮后的辅导候选按已完成的求助分类生成。直接影响模型输入，保留原文。 |
| [server/src/deermind/spaces/interaction/prompts/student_conversation/v18/check_teaching.md](../server/src/deermind/spaces/interaction/prompts/student_conversation/v18/check_teaching.md) | 保留原件 | 版本化模型提示词。复核唯一教学上下文所允许的规则、转移和引文。直接影响模型输入，保留原文。 |
| [server/src/deermind/spaces/interaction/prompts/student_conversation/v18/instructions.md](../server/src/deermind/spaces/interaction/prompts/student_conversation/v18/instructions.md) | 保留原件 | 版本化模型提示词。当前输入、历史消息与不同模式的回复动作有各自边界。直接影响模型输入，保留原文。 |
| [server/src/deermind/spaces/interaction/prompts/student_conversation/v18/summary.md](../server/src/deermind/spaces/interaction/prompts/student_conversation/v18/summary.md) | 保留原件 | 版本化模型提示词。仅用已提交消息及既有摘要概括当前活动。直接影响模型输入，保留原文。 |
| [server/src/deermind/spaces/interaction/prompts/student_conversation/v19/after_evaluation.md](../server/src/deermind/spaces/interaction/prompts/student_conversation/v19/after_evaluation.md) | 保留原件 | 版本化模型提示词。只按本轮已发布掌握结果解读，不新增判断。直接影响模型输入，保留原文。 |
| [server/src/deermind/spaces/interaction/prompts/student_conversation/v19/after_round.md](../server/src/deermind/spaces/interaction/prompts/student_conversation/v19/after_round.md) | 保留原件 | 版本化模型提示词。关闭检测轮后的辅导候选按已完成的求助分类生成。直接影响模型输入，保留原文。 |
| [server/src/deermind/spaces/interaction/prompts/student_conversation/v19/check_teaching.md](../server/src/deermind/spaces/interaction/prompts/student_conversation/v19/check_teaching.md) | 保留原件 | 版本化模型提示词。复核唯一教学上下文所允许的规则、转移和引文。直接影响模型输入，保留原文。 |
| [server/src/deermind/spaces/interaction/prompts/student_conversation/v19/instructions.md](../server/src/deermind/spaces/interaction/prompts/student_conversation/v19/instructions.md) | 保留原件 | 版本化模型提示词。当前输入、历史消息与不同模式的回复动作有各自边界。直接影响模型输入，保留原文。 |
| [server/src/deermind/spaces/interaction/prompts/student_conversation/v19/summary.md](../server/src/deermind/spaces/interaction/prompts/student_conversation/v19/summary.md) | 保留原件 | 版本化模型提示词。仅用已提交消息及既有摘要概括当前活动。直接影响模型输入，保留原文。 |
| [server/src/deermind/spaces/interaction/prompts/student_conversation/v20/after_evaluation.md](../server/src/deermind/spaces/interaction/prompts/student_conversation/v20/after_evaluation.md) | 保留原件 | 版本化模型提示词。只按本轮已发布掌握结果解读，不新增判断。直接影响模型输入，保留原文。 |
| [server/src/deermind/spaces/interaction/prompts/student_conversation/v20/after_round.md](../server/src/deermind/spaces/interaction/prompts/student_conversation/v20/after_round.md) | 保留原件 | 版本化模型提示词。关闭检测轮后的辅导候选按已完成的求助分类生成。直接影响模型输入，保留原文。 |
| [server/src/deermind/spaces/interaction/prompts/student_conversation/v20/check_teaching.md](../server/src/deermind/spaces/interaction/prompts/student_conversation/v20/check_teaching.md) | 保留原件 | 版本化模型提示词。复核唯一教学上下文所允许的规则、转移和引文。直接影响模型输入，保留原文。 |
| [server/src/deermind/spaces/interaction/prompts/student_conversation/v20/instructions.md](../server/src/deermind/spaces/interaction/prompts/student_conversation/v20/instructions.md) | 保留原件 | 版本化模型提示词。当前输入、历史消息与不同模式的回复动作有各自边界。直接影响模型输入，保留原文。 |
| [server/src/deermind/spaces/interaction/prompts/student_conversation/v20/summary.md](../server/src/deermind/spaces/interaction/prompts/student_conversation/v20/summary.md) | 保留原件 | 版本化模型提示词。仅用已提交消息及既有摘要概括当前活动。直接影响模型输入，保留原文。 |
| [server/src/deermind/spaces/interaction/prompts/student_conversation/v21/after_evaluation.md](../server/src/deermind/spaces/interaction/prompts/student_conversation/v21/after_evaluation.md) | 保留原件 | 版本化模型提示词。只按本轮已发布掌握结果解读，不新增判断。直接影响模型输入，保留原文。 |
| [server/src/deermind/spaces/interaction/prompts/student_conversation/v21/after_round.md](../server/src/deermind/spaces/interaction/prompts/student_conversation/v21/after_round.md) | 保留原件 | 版本化模型提示词。关闭检测轮后的辅导候选按已完成的求助分类生成。直接影响模型输入，保留原文。 |
| [server/src/deermind/spaces/interaction/prompts/student_conversation/v21/check_teaching.md](../server/src/deermind/spaces/interaction/prompts/student_conversation/v21/check_teaching.md) | 保留原件 | 版本化模型提示词。复核唯一教学上下文所允许的规则、转移和引文。直接影响模型输入，保留原文。 |
| [server/src/deermind/spaces/interaction/prompts/student_conversation/v21/instructions.md](../server/src/deermind/spaces/interaction/prompts/student_conversation/v21/instructions.md) | 保留原件 | 版本化模型提示词。当前输入、历史消息与不同模式的回复动作有各自边界。直接影响模型输入，保留原文。 |
| [server/src/deermind/spaces/interaction/prompts/student_conversation/v21/summary.md](../server/src/deermind/spaces/interaction/prompts/student_conversation/v21/summary.md) | 保留原件 | 版本化模型提示词。仅用已提交消息及既有摘要概括当前活动。直接影响模型输入，保留原文。 |
| [server/src/deermind/spaces/interaction/prompts/student_conversation/v22/after_evaluation.md](../server/src/deermind/spaces/interaction/prompts/student_conversation/v22/after_evaluation.md) | 保留原件 | 版本化模型提示词。只按本轮已发布掌握结果解读，不新增判断。直接影响模型输入，保留原文。 |
| [server/src/deermind/spaces/interaction/prompts/student_conversation/v22/after_round.md](../server/src/deermind/spaces/interaction/prompts/student_conversation/v22/after_round.md) | 保留原件 | 版本化模型提示词。关闭检测轮后的辅导候选按已完成的求助分类生成。直接影响模型输入，保留原文。 |
| [server/src/deermind/spaces/interaction/prompts/student_conversation/v22/check_teaching.md](../server/src/deermind/spaces/interaction/prompts/student_conversation/v22/check_teaching.md) | 保留原件 | 版本化模型提示词。复核唯一教学上下文所允许的规则、转移和引文。直接影响模型输入，保留原文。 |
| [server/src/deermind/spaces/interaction/prompts/student_conversation/v22/instructions.md](../server/src/deermind/spaces/interaction/prompts/student_conversation/v22/instructions.md) | 保留原件 | 版本化模型提示词。当前输入、历史消息与不同模式的回复动作有各自边界。直接影响模型输入，保留原文。 |
| [server/src/deermind/spaces/interaction/prompts/student_conversation/v22/summary.md](../server/src/deermind/spaces/interaction/prompts/student_conversation/v22/summary.md) | 保留原件 | 版本化模型提示词。仅用已提交消息及既有摘要概括当前活动。直接影响模型输入，保留原文。 |
| [server/src/deermind/spaces/interaction/provision_facts.py](../server/src/deermind/spaces/interaction/provision_facts.py) | 已修改 | 教学机会开启、闭环与客户端呈现各有独立事实类型和所有者，校验区分记录归属。 本轮补订或核对的声明包括 validate、project。 |
| [server/src/deermind/spaces/interaction/public.py](../server/src/deermind/spaces/interaction/public.py) | 已修改 | 补学生输入、停止与重试、正式开轮及客户端呈现的协议说明，不更改消息或判别联合 Schema。 本轮补订或核对的声明包括 StudentTurnService、StudentTurnService.submit_answer、StudentTurnService.stop、StudentTurnService.retry。 |
| [server/src/deermind/spaces/interaction/reply_candidate.py](../server/src/deermind/spaces/interaction/reply_candidate.py) | 已修改 | 核对 resume 需要暂停活动身份，而完成子活动使用 finish，行为已由校验和报错表明。 本轮调整普通注释或模块说明，保留类型的运行时描述。 |
| [server/src/deermind/spaces/interaction/round_facts.py](../server/src/deermind/spaces/interaction/round_facts.py) | 已修改 | 核对提交与其他原因对剩余题单、关闭引用及进度状态的不同处理，现有说明涵盖开闭轮。 本轮补订或核对的声明包括 validate、validate_close、validate_cancel、project。 |
| [server/src/deermind/spaces/interaction/rounds.py](../server/src/deermind/spaces/interaction/rounds.py) | 已修改 | 补核对学生确认的版本后共同保存轮次、题目使用和收据的约定，先锁空间再核对当前轮。 本轮补订或核对的声明包括 OpenedRound、DetectionRounds、DetectionRounds.open。 |
| [server/src/deermind/spaces/interaction/student_context.py](../server/src/deermind/spaces/interaction/student_context.py) | 已修改 | 中文说明固定本轮取材与教学上下文。核对消息预算、摘要缺失回退及检测活动的取材限制。 本轮补订或核对的声明包括 StudentContext。 |
| [server/src/deermind/spaces/interaction/student_turns.py](../server/src/deermind/spaces/interaction/student_turns.py) | 已修改 | 中文说明受理输入如何收尾；已有分支区分检测作答、一般回复、教学候选和回执重放。 本轮补订或核对的声明包括 StudentTurns.finish、StudentTurns.acknowledge_answer。 |
| [server/src/deermind/spaces/interaction/supply_facts.py](../server/src/deermind/spaces/interaction/supply_facts.py) | 已核对 | 核对供题请求固定任务版本、解法范围与出处，已有校验约束说明。 |
| [server/src/deermind/spaces/interaction/supply_wait.py](../server/src/deermind/spaces/interaction/supply_wait.py) | 已修改 | 核对等待生产方为 Domain，超时生成等待引用，正式供题结果仍由 Domain 发布。 本轮补订或核对的声明包括 policy。 |
| [server/src/deermind/spaces/interaction/task_facts.py](../server/src/deermind/spaces/interaction/task_facts.py) | 已修改 | 呈现、提交与反馈分别写自己的事实，逐条校验记录及当前事件作用域一致。 本轮补订或核对的声明包括 validate、project。 |
| [server/src/deermind/spaces/interaction/teaching_flow.py](../server/src/deermind/spaces/interaction/teaching_flow.py) | 已修改 | 核对候选动作、引文与程序事实对蓝图转移的约束；事实未知时回退的原因已明确。 本轮补订或核对的声明包括 TeachingDecision。 |
| [server/src/deermind/spaces/interaction/teaching_opportunities.py](../server/src/deermind/spaces/interaction/teaching_opportunities.py) | 已修改 | 只对已经提供的讲解或答疑消息记录结束依据，无打开机会或无原文时不生成闭环。 本轮补订或核对的声明包括 started、opened、closed。 |
| [server/src/deermind/spaces/interaction/teaching_questions.py](../server/src/deermind/spaces/interaction/teaching_questions.py) | 已修改 | 核对供题须有本次采用中的 Task、方法和动作授权，并在写前复核当前活动。 本轮补订或核对的声明包括 question_trigger、wait_for_question、presented_card、request_question。 |
| [server/src/deermind/spaces/interaction/teaching_turn.py](../server/src/deermind/spaces/interaction/teaching_turn.py) | 已修改 | 中文说明依据固定上下文在本轮应用动作，核对父节点授权、引文及回退路径。 本轮补订或核对的声明包括 apply_teaching_turn。 |
| [server/src/deermind/spaces/interaction/turn_requests.py](../server/src/deermind/spaces/interaction/turn_requests.py) | 已修改 | 中文说明请求、执行占用和收据的关系；持锁前准备，持锁后复核本轮归属与采用依据。 本轮补订或核对的声明包括 TurnRequests、TurnRequests.check_space、TurnRequests.accept、TurnRequests._accept。 |
| [server/src/deermind/spaces/interaction/turn_result.py](../server/src/deermind/spaces/interaction/turn_result.py) | 已修改 | 中文说明结果与回执随调用方事务提交，失败收尾须确认仍持有当前输入才释放。 本轮补订或核对的声明包括 Reply、TeachingReply、complete_turn、finalize_turn。 |

## 后端单元测试

| 文件 | 结论 | 核对内容 |
| --- | --- | --- |
| [server/tests/test_activity_blueprints.py](../server/tests/test_activity_blueprints.py) | 已核对 | 保留节点、可达路径和断开图分别作为合法及非法配置。 |
| [server/tests/test_activity_lifecycle.py](../server/tests/test_activity_lifecycle.py) | 已核对 | 同次作答用不同模式取材，对比聊天与检测指引，验证固定的版本和确认时机。 |
| [server/tests/test_adapter_boundaries.py](../server/tests/test_adapter_boundaries.py) | 已核对 | 明确授权拒绝不重试，转译错误时保留等待与执行标识。 |
| [server/tests/test_ai_contracts.py](../server/tests/test_ai_contracts.py) | 已核对 | 未知用量保留预约；缓存工具结果也要重新核对当前权限。 |
| [server/tests/test_api_contract.py](../server/tests/test_api_contract.py) | 已核对 | ASGI 中间件已返回 500 后仍可能抛异常，按实际响应校验错误外壳。 |
| [server/tests/test_auth_contracts.py](../server/tests/test_auth_contracts.py) | 已核对 | 按可信代理决定来源地址，验证秘密不进入认证事实。 |
| [server/tests/test_belief.py](../server/tests/test_belief.py) | 已修改 | 连续更新使用未舍入值，精确分数与六位展示值分开断言。 |
| [server/tests/test_book_models.py](../server/tests/test_book_models.py) | 已修改 | 跨章任务依赖和间接环用同一草稿模型验证，改名应保留身份。 |
| [server/tests/test_database_configuration.py](../server/tests/test_database_configuration.py) | 已核对 | 从安装包定位迁移头可检出缺少的打包文件；无隐式连接目标。 |
| [server/tests/test_delivery_contracts.py](../server/tests/test_delivery_contracts.py) | 已核对 | 接收成功要对应已保存的工作，队列通知不携带事实正文。 |
| [server/tests/test_domain_classification.py](../server/tests/test_domain_classification.py) | 已核对 | 参考解法不能拿所属题目的定义位置当作本方法依据。 |
| [server/tests/test_evaluation_interpretation.py](../server/tests/test_evaluation_interpretation.py) | 已核对 | 场外帮助未知与已知独立性分开核对；教学与作答的证据范围分别验证。 |
| [server/tests/test_event_contracts.py](../server/tests/test_event_contracts.py) | 已核对 | 验证完整正文、引用版本种类及规范编码后的摘要。 |
| [server/tests/test_event_pointers.py](../server/tests/test_event_pointers.py) | 已核对 | 根路径与转义路径分别解析，查无字段和路径结构错误分别处理。 |
| [server/tests/test_files.py](../server/tests/test_files.py) | 已核对 | 在同步落盘时注入故障，并检查缺失、替换根目录以及符号链接。 |
| [server/tests/test_goal_calculation.py](../server/tests/test_goal_calculation.py) | 已核对 | 目标阈值按有资格的证据和未舍入的观测值判断。 |
| [server/tests/test_http_body_limit.py](../server/tests/test_http_body_limit.py) | 已核对 | 请求头长度不可信，分块传输也要在 JSON 解析之前拒绝超限。 |
| [server/tests/test_learning_materials.py](../server/tests/test_learning_materials.py) | 已修改 | 材料编号只在所给工具与范围内有效，大材料仍按完整块提供。 |
| [server/tests/test_learning_target_scope.py](../server/tests/test_learning_target_scope.py) | 已核对 | 跨方法范围取并集，保留各自章节，拒绝自行设置概率。 |
| [server/tests/test_material_editions.py](../server/tests/test_material_editions.py) | 已修改 | 整本教材的父子关系、跨页覆盖与印刷页码未知分别验证。 |
| [server/tests/test_material_proposals.py](../server/tests/test_material_proposals.py) | 已修改 | 相邻识别窗口故意重叠，测试逐窗核对、全书合并时去重。 |
| [server/tests/test_payload_codec.py](../server/tests/test_payload_codec.py) | 已核对 | 上限按真实 protobuf 封装计量，两侧预算在读取文件前检查。 |
| [server/tests/test_prompt_resources.py](../server/tests/test_prompt_resources.py) | 已修改 | 测试示例接受正式模型校验，默认版本更新不替代已受理版本。 |
| [server/tests/test_realtime.py](../server/tests/test_realtime.py) | 已核对 | 先等取消订阅被派发，再恢复挂起的权限检查，确定性验证竞争条件。 |
| [server/tests/test_startup.py](../server/tests/test_startup.py) | 已修改 | 离线合同导出与实际服务启动的依赖不同，负例不依赖真实数据库。 |
| [server/tests/test_student_memory.py](../server/tests/test_student_memory.py) | 已核对 | 可回指到本轮正式文字才可采用记忆，缺少引用时不更新。 |
| [server/tests/test_student_reply.py](../server/tests/test_student_reply.py) | 已核对 | 检测候选、练习解法可见范围和返回父活动的条件可由断言区分。 |
| [server/tests/test_task_supply.py](../server/tests/test_task_supply.py) | 已核对 | 供题按固定任务、方法、使用场景及接触事实筛选；生成题另核对独立检查。 |
| [server/tests/test_teaching_flow.py](../server/tests/test_teaching_flow.py) | 已核对 | 伪造依据不能跳节点，推荐策略缺失与硬依据缺失分别核对。 |
| [server/tests/test_usage_conditions.py](../server/tests/test_usage_conditions.py) | 已核对 | 区分学生主动同意、已核实的监护关系与单纯已登录。 |

## 工具、配置与生成合同

| 文件 | 结论 | 核对内容 |
| --- | --- | --- |
| [.editorconfig](../.editorconfig) | 已核对 | UTF-8、LF 和按文件类型缩进均由配置直接表达。 |
| [.gitattributes](../.gitattributes) | 已核对 | 文本文件换行规则可直接读取，避免把平台换行卷入审查差异。 |
| [.gitignore](../.gitignore) | 已核对 | 本机证据、依赖缓存、凭据的忽略模式已分行声明。 |
| [.prettierignore](../.prettierignore) | 已核对 | 模板、生成物及历史记录的排除范围由路径本身表达。 |
| [.prettierrc.json](../.prettierrc.json) | 已核对 | 宽度与缩进均为字面量，规则来源见编程规范 §1.2。 |
| [contracts/generated/content/rich-content.schema.json](../contracts/generated/content/rich-content.schema.json) | 保留原件 | 生成合同，由实际导出及客户端类型检查核对，保留生成结果。 |
| [contracts/generated/http/openapi.json](../contracts/generated/http/openapi.json) | 保留原件 | 生成合同，由实际导出及客户端类型检查核对，保留生成结果。 |
| [contracts/generated/http/schema.d.ts](../contracts/generated/http/schema.d.ts) | 保留原件 | 生成合同，由实际导出及客户端类型检查核对，保留生成结果。 |
| [pyrightconfig.json](../pyrightconfig.json) | 已核对 | 工具和测试按该配置检查，应用的严格模式另由 server 配置维护。 |
| [quality/.npmrc](../quality/.npmrc) | 已核对 | 工具项目锁定 Node 引擎行为并禁用安装脚本。 |
| [quality/check_boundaries.py](../quality/check_boundaries.py) | 已修改 | 说明相对导入如何定位、为什么先收集别名，以及环与共享依赖如何区分。 |
| [quality/eslint.config.mjs](../quality/eslint.config.mjs) | 已修改 | 核对浏览器测试的 Node/页面双环境，以及学生端控件封装的局部例外。 |
| [quality/package-lock.json](../quality/package-lock.json) | 保留原件 | npm 完整性值和依赖树来自工具，核对生成边界。 |
| [quality/package.json](../quality/package.json) | 已核对 | 开发工具及固定版本使用 JSON 声明，未引入运行时依赖。 |
| [quality/requirements.txt](../quality/requirements.txt) | 已修改 | 澄清工具依赖与后端运行环境的锁文件分别维护。 |
| [quality/tsconfig.base.json](../quality/tsconfig.base.json) | 已核对 | 共享的浏览器类型检查配置由客户端继承。 |
| [quality/yamllint.yaml](../quality/yamllint.yaml) | 已核对 | 普通 YAML 与渲染后 Helm 模板的检查入口已在 check.sh 说明。 |
| [ruff.toml](../ruff.toml) | 已核对 | 核对行宽、目标 Python 版本及产物排除路径。 |
| [server/.python-version](../server/.python-version) | 已核对 | 工具链读取单个版本号，须保留原格式。 |
| [server/pyproject.toml](../server/pyproject.toml) | 已核对 | 核对运行入口、构建包和迁移资源声明，避免把运行依赖说明混入开发工具。 |
| [server/pyrightconfig.json](../server/pyrightconfig.json) | 已核对 | 严格类型检查覆盖服务端，路径均由配置明确指定。 |
| [server/uv.lock](../server/uv.lock) | 保留原件 | 依赖锁由解析器生成，逐字保留。 |

## 数据库迁移

| 文件 | 结论 | 核对内容 |
| --- | --- | --- |
| [server/migrations/env.py](../server/migrations/env.py) | 已核对 | 升级使用调用者持锁的事务，不独立创建连接或提交。 |
| [server/migrations/versions/0001_infrastructure_schemas.py](../server/migrations/versions/0001_infrastructure_schemas.py) | 已核对 | 建立模块schema；业务表随所属增量建立。 迁移全文参与重置前的镜像比对，保留原字节。 |
| [server/migrations/versions/0002_atomic_facts.py](../server/migrations/versions/0002_atomic_facts.py) | 已核对 | 建立首批事实、序号、投影及收据表；历史DDL不导入可变业务模型。 迁移全文参与重置前的镜像比对，保留原字节。 |
| [server/migrations/versions/0003_file_objects.py](../server/migrations/versions/0003_file_objects.py) | 已核对 | 登记不可变文件；上传会话和HTTP上传在教材上传增量实现。 迁移全文参与重置前的镜像比对，保留原字节。 |
| [server/migrations/versions/0004_projection_rebuilds.py](../server/migrations/versions/0004_projection_rebuilds.py) | 已核对 | 增加投影扫描位置和获准的重建维护记录，不修改历史事实。 迁移全文参与重置前的镜像比对，保留原字节。 |
| [server/migrations/versions/0005_auth_sessions.py](../server/migrations/versions/0005_auth_sessions.py) | 已核对 | 增加凭据与可撤销登录会话；不创建账号，不写入默认密码。 迁移全文参与重置前的镜像比对，保留原字节。 |
| [server/migrations/versions/0006_account_usage.py](../server/migrations/versions/0006_account_usage.py) | 已核对 | 接线监护关系和首次确认；只迁移结构，不推定任何学生已经同意。 迁移全文参与重置前的镜像比对，保留原字节。 |
| [server/migrations/versions/0007_event_delivery.py](../server/migrations/versions/0007_event_delivery.py) | 已核对 | 事件发布安排和订阅收据；不创建业务订阅或Temporal执行任务。 迁移全文参与重置前的镜像比对，保留原字节。 |
| [server/migrations/versions/0008_execution.py](../server/migrations/versions/0008_execution.py) | 已核对 | 后台工作、执行尝试、授权和步骤收据；不创建业务工作或模型配置。 迁移全文参与重置前的镜像比对，保留原字节。 |
| [server/migrations/versions/0009_projection_ownership.py](../server/migrations/versions/0009_projection_ownership.py) | 已核对 | 登记业务拥有的多表维护副本；旧记录及旧完成事实保持原样。 迁移全文参与重置前的镜像比对，保留原字节。 |
| [server/migrations/versions/0010_waits_results.py](../server/migrations/versions/0010_waits_results.py) | 已核对 | 结果登记、等待和接续收据；条件与决议分开保存，不创建业务订阅。 迁移全文参与重置前的镜像比对，保留原字节。 |
| [server/migrations/versions/0011_ai_calls.py](../server/migrations/versions/0011_ai_calls.py) | 已核对 | AI配置、调用、工具及候选投影；用量独立汇总，原始事实不可覆盖。 迁移全文参与重置前的镜像比对，保留原字节。 |
| [server/migrations/versions/0012_domain_roots.py](../server/migrations/versions/0012_domain_roots.py) | 已核对 | 建立领域根定义所需的身份、版本与请求收据。 迁移全文参与重置前的镜像比对，保留原字节。 |
| [server/migrations/versions/0013_kc_versions.py](../server/migrations/versions/0013_kc_versions.py) | 已核对 | 授权应用推进领域目录和对象头，版本行仍只追加。 迁移全文参与重置前的镜像比对，保留原字节。 |
| [server/migrations/versions/0014_domain_references.py](../server/migrations/versions/0014_domain_references.py) | 已核对 | 为领域精确版本关系建立只追加查询索引。 迁移全文参与重置前的镜像比对，保留原字节。 |
| [server/migrations/versions/0015_kc_test_paths.py](../server/migrations/versions/0015_kc_test_paths.py) | 已核对 | 建立检验路径确认和固定依据的只追加投影。 迁移全文参与重置前的镜像比对，保留原字节。 |
| [server/migrations/versions/0016_material_receiving.py](../server/migrations/versions/0016_material_receiving.py) | 已核对 | 建立教材登记、原件和上传记录。 迁移全文参与重置前的镜像比对，保留原字节。 |
| [server/migrations/versions/0017_material_assistant.py](../server/migrations/versions/0017_material_assistant.py) | 已核对 | 建立教材对话、处理轮和待核对候选。 迁移全文参与重置前的镜像比对，保留原字节。 |
| [server/migrations/versions/0018_material_corrections.py](../server/migrations/versions/0018_material_corrections.py) | 已核对 | 允许追加候选批的替代决定，保留不可变候选正文。 迁移全文参与重置前的镜像比对，保留原字节。 |
| [server/migrations/versions/0019_material_adoption.py](../server/migrations/versions/0019_material_adoption.py) | 已核对 | 保存候选采用决定、正式目录及当前内容索引。 迁移全文参与重置前的镜像比对，保留原字节。 |
| [server/migrations/versions/0020_material_intake.py](../server/migrations/versions/0020_material_intake.py) | 已核对 | 建立教材提交与领域待入库记录。 迁移全文参与重置前的镜像比对，保留原字节。 |
| [server/migrations/versions/0021_domain_intake_processing.py](../server/migrations/versions/0021_domain_intake_processing.py) | 已核对 | 让领域投影器保存待办处理决定，保留历史提交。 迁移全文参与重置前的镜像比对，保留原字节。 |
| [server/migrations/versions/0022_chapter_associations.py](../server/migrations/versions/0022_chapter_associations.py) | 已核对 | 建立章节对任务及方法的精确选择。 迁移全文参与重置前的镜像比对，保留原字节。 |
| [server/migrations/versions/0023_material_deletion.py](../server/migrations/versions/0023_material_deletion.py) | 已核对 | 授予教材软删除列权限，业务版本和原件保留。 迁移全文参与重置前的镜像比对，保留原字节。 |
| [server/migrations/versions/0024_claim_definitions.py](../server/migrations/versions/0024_claim_definitions.py) | 已核对 | 保存不可变 Claim 修订和派生头索引。 迁移全文参与重置前的镜像比对，保留原字节。 |
| [server/migrations/versions/0025_activity_configs.py](../server/migrations/versions/0025_activity_configs.py) | 已核对 | 建立活动定义修订、解析包和当前指针。 迁移全文参与重置前的镜像比对，保留原字节。 |
| [server/migrations/versions/0026_learning_targets.py](../server/migrations/versions/0026_learning_targets.py) | 已核对 | Add versioned learning targets. 迁移全文参与重置前的镜像比对，保留原字节。 |
| [server/migrations/versions/0027_course_adoptions.py](../server/migrations/versions/0027_course_adoptions.py) | 已核对 | Persist course checks, applications, target bases and space adoptions. 迁移全文参与重置前的镜像比对，保留原字节。 |
| [server/migrations/versions/0028_goal_results.py](../server/migrations/versions/0028_goal_results.py) | 已核对 | Keep fixed goal calculations and the current result pointer. 迁移全文参与重置前的镜像比对，保留原字节。 |
| [server/migrations/versions/0029_activity_history.py](../server/migrations/versions/0029_activity_history.py) | 已核对 | 建立活动、消息和该空间的当前运行位置。 迁移全文参与重置前的镜像比对，保留原字节。 |
| [server/migrations/versions/0030_teaching_decisions.py](../server/migrations/versions/0030_teaching_decisions.py) | 已核对 | 保存讲解节点实际取材，以及程序对候选的采用或拒绝。 迁移全文参与重置前的镜像比对，保留原字节。 |
| [server/migrations/versions/0031_task_supply.py](../server/migrations/versions/0031_task_supply.py) | 已核对 | 建立 Domain 供题结果和同一触发只处理一次的约束。 迁移全文参与重置前的镜像比对，保留原字节。 |
| [server/migrations/versions/0032_teaching_tasks.py](../server/migrations/versions/0032_teaching_tasks.py) | 已核对 | 保存正式呈现的教学题目和学生实际作答。 迁移全文参与重置前的镜像比对，保留原字节。 |
| [server/migrations/versions/0033_detection_plans.py](../server/migrations/versions/0033_detection_plans.py) | 已核对 | 保存学生可确认的题单及其进度。 迁移全文参与重置前的镜像比对，保留原字节。 |
| [server/migrations/versions/0034_detection_rounds.py](../server/migrations/versions/0034_detection_rounds.py) | 已核对 | 正式检测轮在学生确认的题单项上逐轮建立。 迁移全文参与重置前的镜像比对，保留原字节。 |
| [server/migrations/versions/0035_detection_help.py](../server/migrations/versions/0035_detection_help.py) | 已核对 | 保存求助分类及正式提供两类独立事实。 迁移全文参与重置前的镜像比对，保留原字节。 |
| [server/migrations/versions/0036_teaching_provision.py](../server/migrations/versions/0036_teaching_provision.py) | 已核对 | 保存教学机会和独立的浏览器呈现记录。 迁移全文参与重置前的镜像比对，保留原字节。 |
| [server/migrations/versions/0037_interaction_memory.py](../server/migrations/versions/0037_interaction_memory.py) | 已核对 | 按活动追加工作记忆和摘要修订。 迁移全文参与重置前的镜像比对，保留原字节。 |
| [server/migrations/versions/0038_evaluation_input.py](../server/migrations/versions/0038_evaluation_input.py) | 已核对 | 按触发事件保存固定的评价输入。 迁移全文参与重置前的镜像比对，保留原字节。 |
| [server/migrations/versions/0039_evaluation_interpretation.py](../server/migrations/versions/0039_evaluation_interpretation.py) | 已核对 | 保存每份固定评价输入的经核对解释。 迁移全文参与重置前的镜像比对，保留原字节。 |
| [server/migrations/versions/0040_evaluation_mastery.py](../server/migrations/versions/0040_evaluation_mastery.py) | 已核对 | Create the evidence and mastery projections. 迁移全文参与重置前的镜像比对，保留原字节。 |
| [server/migrations/versions/0041_evaluation_progress.py](../server/migrations/versions/0041_evaluation_progress.py) | 已核对 | Track the active evaluation source for each learning space. 迁移全文参与重置前的镜像比对，保留原字节。 |
| [server/migrations/versions/0042_fixed_space_course.py](../server/migrations/versions/0042_fixed_space_course.py) | 已核对 | Index immutable course versions and the student's last entered space. 迁移全文参与重置前的镜像比对，保留原字节。 |
| [server/migrations/versions/0043_material_editions.py](../server/migrations/versions/0043_material_editions.py) | 已核对 | Version the textbook tree independently from each published teaching extraction. 迁移全文参与重置前的镜像比对，保留原字节。 |
| [server/migrations/versions/0044_book_models.py](../server/migrations/versions/0044_book_models.py) | 已核对 | Keep teaching definitions with their book edition and publish assessment sets atomically. 迁移全文参与重置前的镜像比对，保留原字节。 |
| [server/migrations/versions/0045_edition_owned_members.py](../server/migrations/versions/0045_edition_owned_members.py) | 已核对 | Protect definitions owned by an immutable published textbook edition. 迁移全文参与重置前的镜像比对，保留原字节。 |
| [server/migrations/versions/0046_method_dependencies.py](../server/migrations/versions/0046_method_dependencies.py) | 已核对 | Index task knowledge and method prerequisites alongside immutable earlier editions. 迁移全文参与重置前的镜像比对，保留原字节。 |
| [server/migrations/versions/0047_course_catalog.py](../server/migrations/versions/0047_course_catalog.py) | 已核对 | Course ownership and activity choices frozen with each learning target. 迁移全文参与重置前的镜像比对，保留原字节。 |
| [server/migrations/versions/0048_target_lifecycle.py](../server/migrations/versions/0048_target_lifecycle.py) | 已核对 | Allow partial learning targets and preserve their versioned course selection. 迁移全文参与重置前的镜像比对，保留原字节。 |
| [server/migrations/versions/0049_activity_guides.py](../server/migrations/versions/0049_activity_guides.py) | 已核对 | Freeze the activity source when opening a new learning space. 迁移全文参与重置前的镜像比对，保留原字节。 |

## 测试 · browser

| 文件 | 结论 | 核对内容 |
| --- | --- | --- |
| [tests/browser/admin/consistency.cjs](../tests/browser/admin/consistency.cjs) | 已修改 | 比较各页同一面包屑坐标并检查无重复大标题；以页面错误作为独立失败条件。 |
| [tests/browser/domain/intake-layout.cjs](../tests/browser/domain/intake-layout.cjs) | 已核对 | 同时核对操作间距、刷新按钮与表格的相对位置；只开关现有行的弹窗。 |
| [tests/browser/domain/kc-test-paths.cjs](../tests/browser/domain/kc-test-paths.cjs) | 已核对 | 中断后从收据取回路径；升版后不能把旧确认显示为本版本的依据。 |
| [tests/browser/domain/knowledge-components.cjs](../tests/browser/domain/knowledge-components.cjs) | 已核对 | 删除身份后仍要按原版本读回定义，不能仅看列表中是否还在。 |
| [tests/browser/domain/relationships.cjs](../tests/browser/domain/relationships.cjs) | 已核对 | 两种方法分别核对所需先导，避免把任务依赖的合集当成每种方法的前置项。 |
| [tests/browser/domain/rich-content.cjs](../tests/browser/domain/rich-content.cjs) | 已核对 | 真实存取与渲染夹具分开，核对旧领域数据和共享组件的输出。 |
| [tests/browser/domain/tasks.cjs](../tests/browser/domain/tasks.cjs) | 已修改 | 检查新旧修订和版本冲突时保留界面草稿；校验任务未引入结构化参数。 |
| [tests/browser/domain/walkthrough.cjs](../tests/browser/domain/walkthrough.cjs) | 已修改 | 分别在到达服务前、提交成功后断流；两种情况的查询收据预期不同。 |
| [tests/browser/evaluation/claim-definitions.cjs](../tests/browser/evaluation/claim-definitions.cjs) | 已核对 | 旧版定义仍可查，新任务版本另用 Claim ID，不能沿用原判据。 |
| [tests/browser/evaluation/course-spaces.cjs](../tests/browser/evaluation/course-spaces.cjs) | 已修改 | 先真实提交后丢响应；另核对新旧空间的应用版本和实际应用事件数。 |
| [tests/browser/evaluation/evidence-trace.cjs](../tests/browser/evaluation/evidence-trace.cjs) | 已修改 | 现有原始事件借另一空间读取应返回 404；正向与反向引用要对齐。 |
| [tests/browser/evaluation/learning-goal-wizard.cjs](../tests/browser/evaluation/learning-goal-wizard.cjs) | 已修改 | 以实际已发布课程创建目标，未满足步骤要求时下一步保持禁用。 |
| [tests/browser/evaluation/learning-targets.cjs](../tests/browser/evaluation/learning-targets.cjs) | 已修改 | 修改目标后指名读取原修订，同时验证 any_one 方式和任务范围。 |
| [tests/browser/evaluation/target-domain-filter.cjs](../tests/browser/evaluation/target-domain-filter.cjs) | 已修改 | 用浏览器内分页夹具检查联动筛选和空列表，避免写测试数据。 |
| [tests/browser/foundation-chain/index.html](../tests/browser/foundation-chain/index.html) | 已核对 | 仅是隔离基础链测试页的 DOM 定位入口，事件处理在相邻 main.ts。 |
| [tests/browser/foundation-chain/main.ts](../tests/browser/foundation-chain/main.ts) | 已修改 | 收据变化后取消旧结果读取，防止异步补读改写新状态。 |
| [tests/browser/foundation-chain/walkthrough.cjs](../tests/browser/foundation-chain/walkthrough.cjs) | 已修改 | 把服务端已受理但未收到答复、Worker 替换、受理前拒绝分别注入。 |
| [tests/browser/interaction/activity-configurations.cjs](../tests/browser/interaction/activity-configurations.cjs) | 已修改 | 在 K3s 修改活动配置并回读原版本，核对新修订不会覆盖旧定义。 |
| [tests/browser/interaction/chat-lifecycle.cjs](../tests/browser/interaction/chat-lifecycle.cjs) | 已核对 | 实际收据核对恢复原父节点、换主题建立新根与明确结束后的当前活动。 |
| [tests/browser/interaction/detection-answers.cjs](../tests/browser/interaction/detection-answers.cjs) | 已修改 | 对同一检测轮分别重放原作答和另一次提交，核对原收据与关轮后的拒绝。 |
| [tests/browser/interaction/detection-help.cjs](../tests/browser/interaction/detection-help.cjs) | 已修改 | 在正式检测中请求帮助，核对新活动的父节点以及返回时原检测轮的状态。 |
| [tests/browser/interaction/detection-plans.cjs](../tests/browser/interaction/detection-plans.cjs) | 已修改 | 从学生端准备题单，区分可确认的方案和当前选定方法没有适用题目的情况。 |
| [tests/browser/interaction/detection-rounds.cjs](../tests/browser/interaction/detection-rounds.cjs) | 已修改 | 确认已准备的题单，对比同请求重放、过期确认和提前续题的结果。 |
| [tests/browser/interaction/explanation.cjs](../tests/browser/interaction/explanation.cjs) | 已修改 | 讲解进行中更改管理员配置，核对本次活动仍据原先固定的版本回应。 |
| [tests/browser/interaction/feedback-recovery.cjs](../tests/browser/interaction/feedback-recovery.cjs) | 已修改 | 分阶段保存故障前的作答回执，恢复反馈后用原请求核对执行身份和关轮结果。 |
| [tests/browser/interaction/free-chat.cjs](../tests/browser/interaction/free-chat.cjs) | 已修改 | 在指定测试空间区分意图不明、自由交谈及被拒绝的检测请求，检查实际活动树。 |
| [tests/browser/interaction/history-filters.cjs](../tests/browser/interaction/history-filters.cjs) | 已核对 | 记录旧滚动位置，核对折叠子活动可被筛出、侧栏不溢出、回看后能返回。 |
| [tests/browser/interaction/nested-activities.cjs](../tests/browser/interaction/nested-activities.cjs) | 已修改 | 通过连续聊天形成嵌套活动，再从活动目录核对父子路径和对话显示。 |
| [tests/browser/interaction/quarter-learning-path.cjs](../tests/browser/interaction/quarter-learning-path.cjs) | 已修改 | 在分率应用题上验证检测与求助并发时的关轮结果，区分作答反馈和掌握评价。 |
| [tests/browser/interaction/select-course.cjs](../tests/browser/interaction/select-course.cjs) | 已修改 | 供浏览器用例按课程标题创建或进入空间，从成功导航后的地址取得空间编号。 |
| [tests/browser/interaction/study-layout.cjs](../tests/browser/interaction/study-layout.cjs) | 已核对 | 输入法确认不能发送；检查点击停止和草稿保留时的真实请求数量。 |
| [tests/browser/interaction/subtree-review.cjs](../tests/browser/interaction/subtree-review.cjs) | 已核对 | 对照消息所属活动、全局顺序和固定上界，不能用节点是否展开判断聊天范围。 |
| [tests/browser/interaction/teaching-provision.cjs](../tests/browser/interaction/teaching-provision.cjs) | 已修改 | 区分教学机会、停止执行和浏览器实际呈现，核对同一呈现请求的重放。 |
| [tests/browser/interaction/teaching-questions.cjs](../tests/browser/interaction/teaching-questions.cjs) | 已修改 | 从消息中的正式例题与练习核对解法可见范围，验证练习作答不占用检测轮。 |
| [tests/browser/interaction/topic-switch.cjs](../tests/browser/interaction/topic-switch.cjs) | 已核对 | 在合成课程中核对换主题后的根活动、返回和教材浏览。 |
| [tests/browser/interaction/tutor-reading.cjs](../tests/browser/interaction/tutor-reading.cjs) | 已核对 | 图表各分类均需可见，核对未绘制数值与 HTML 文本转义；真实模型另行启用。 |
| [tests/browser/interaction/working-memory.cjs](../tests/browser/interaction/working-memory.cjs) | 已修改 | 比较普通消息与显式教材引用，暂停并返回同一活动后核对记忆上下文。 |
| [tests/browser/materials/book-directory.cjs](../tests/browser/materials/book-directory.cjs) | 已核对 | 用正式教材走查，长目录、重复归属的边缘情况在浏览器内补样。 |
| [tests/browser/materials/book-task-list.cjs](../tests/browser/materials/book-task-list.cjs) | 已核对 | 分别用单任务、跨两章的目标和未完成评价，核对筛选及侧栏宽度。 |
| [tests/browser/materials/chapter-review.cjs](../tests/browser/materials/chapter-review.cjs) | 已核对 | 在目标集群验证五页教材的上传顺序、跨页归属、定点修订、采用和领域交接。 |
| [tests/browser/materials/correction-adoption.cjs](../tests/browser/materials/correction-adoption.cjs) | 已核对 | 拦截响应后按原命令重放；比较采用结果及已有草稿。 |
| [tests/browser/materials/deletion.cjs](../tests/browser/materials/deletion.cjs) | 已核对 | 软删除后检查原文件实际可读，并核对完成收据内为 cancelled 的业务结果。 |
| [tests/browser/materials/domain-analysis.cjs](../tests/browser/materials/domain-analysis.cjs) | 已核对 | 模型正反归类使用同一正式产物；明确限制 C03 样例。 |
| [tests/browser/materials/domain-intake-processing.cjs](../tests/browser/materials/domain-intake-processing.cjs) | 已核对 | 先读真实处理产物，再核对方法更新、章节选用及旧结果。 |
| [tests/browser/materials/edition-navigation.cjs](../tests/browser/materials/edition-navigation.cjs) | 已修改 | 管理员和学生使用不同浏览器会话；读教材章节时当前活动应保持不变。 |
| [tests/browser/materials/edition-references.cjs](../tests/browser/materials/edition-references.cjs) | 已修改 | 在测试副本上删除两级子节点，回读源树保证未被修改。 |
| [tests/browser/materials/first-extraction.cjs](../tests/browser/materials/first-extraction.cjs) | 已核对 | 对产生的批次核对 pending 状态及全部条目的来源，不仅等待模型回复。 |
| [tests/browser/materials/instance-versions.cjs](../tests/browser/materials/instance-versions.cjs) | 已核对 | 软删除后当前读取返回 404，指定最初版本仍可回读原实例。 |
| [tests/browser/materials/intake.cjs](../tests/browser/materials/intake.cjs) | 已核对 | 受理与入库分开查；重放不会重复生成独立题面或题内参考。 |
| [tests/browser/materials/knowledge-tasks.cjs](../tests/browser/materials/knowledge-tasks.cjs) | 已修改 | 对比草稿和固定版本；已发布的详情不能出现编辑入口。 |
| [tests/browser/materials/receiving.cjs](../tests/browser/materials/receiving.cjs) | 已核对 | 部分失败后查看搜索条件、所属领域及文件选择是否正确清理。 |
| [tests/browser/materials/representative-extraction.cjs](../tests/browser/materials/representative-extraction.cjs) | 已核对 | 仅四例授权页图；按服务端来源引用和真实候选而非回复文字验收。 |
| [tests/browser/materials/representative-intake.cjs](../tests/browser/materials/representative-intake.cjs) | 已核对 | 以核对过的样例贯穿采用、归类与入库，并回读具体的章节方法引用。 |
| [tests/browser/materials/student-book-review.cjs](../tests/browser/materials/student-book-review.cjs) | 已核对 | 真实空间走查与定点替身响应分开，窄屏检查依据正文的可读宽度。 |
| [tests/browser/realtime/index.html](../tests/browser/realtime/index.html) | 已核对 | 为实时通知隔离测试提供表单与状态定位点，回调由 main.ts 安装。 |
| [tests/browser/realtime/main.ts](../tests/browser/realtime/main.ts) | 已修改 | 切换会话可能先于补读返回；按原会话检查后才能启用确认按钮。 |
| [tests/browser/realtime/walkthrough.cjs](../tests/browser/realtime/walkthrough.cjs) | 已核对 | 以双会话检查身份切换、收据补读和只发送一次的消息编号。 |

## 测试 · deployment

| 文件 | 结论 | 核对内容 |
| --- | --- | --- |
| [tests/deployment/fixtures/check_worker.py](../tests/deployment/fixtures/check_worker.py) | 已修改 | 在已部署 API 容器中核对 SDK 拒绝重复登记，不启动业务工作。 |
| [tests/deployment/fixtures/helm_stub.py](../tests/deployment/fixtures/helm_stub.py) | 已核对 | 记录目标参数、模拟 lint 失败；夹具不创建集群资源。 |
| [tests/deployment/fixtures/kubectl_stub.py](../tests/deployment/fixtures/kubectl_stub.py) | 已核对 | 只接受预检白名单命令，让误发写命令在本地测试暴露。 |
| [tests/deployment/test_application.py](../tests/deployment/test_application.py) | 已修改 | 端口转发只在实际 HTTP 检查期间运行，finally 负责回收。 |
| [tests/deployment/test_components.py](../tests/deployment/test_components.py) | 已修改 | 区分 Pod、PVC 和测试文件的清理顺序；标准输入可能含凭据。 |
| [tests/deployment/test_local_db_reset.py](../tests/deployment/test_local_db_reset.py) | 已修改 | 队列清理失败后只删临时 Pod，同时断言不删库、不恢复写服务。 |
| [tests/deployment/test_target.py](../tests/deployment/test_target.py) | 已核对 | 无效默认 context 和修改过的临时 kubeconfig 用于证明显式目标生效。 |

## 测试 · migrations

| 文件 | 结论 | 核对内容 |
| --- | --- | --- |
| [tests/migrations/account_projection_fixture.py](../tests/migrations/account_projection_fixture.py) | 已核对 | 合成学生有多段监护关系与确认记录，供核对多表重建的集合。 |
| [tests/migrations/ai_fixture.py](../tests/migrations/ai_fixture.py) | 已核对 | 替身在本地登记授权、配额和工具，正式 Operation 不导入该测试配置。 |
| [tests/migrations/auth_browser.py](../tests/migrations/auth_browser.py) | 已核对 | 登录夹具使用随机测试库和回环地址，退出后清理，需先构建浏览器资源。 |
| [tests/migrations/domain_browser.py](../tests/migrations/domain_browser.py) | 已核对 | 转接隔离测试库的 ASGI 入口，本身无独立业务分支。 |
| [tests/migrations/event_read_fixture.py](../tests/migrations/event_read_fixture.py) | 已核对 | 仅测试用 Schema，校验读取路径不会向正式登记表添加事件类型。 |
| [tests/migrations/execution_worker.py](../tests/migrations/execution_worker.py) | 已核对 | 专用队列和子进程制造可控的重试失败，故障窗口不改变业务预算。 |
| [tests/migrations/foundation_chain.py](../tests/migrations/foundation_chain.py) | 已核对 | 核对合成命令受理、保存结果及独立 JetStream 配置的生命周期。 |
| [tests/migrations/foundation_chain_data.py](../tests/migrations/foundation_chain_data.py) | 已核对 | 检查结果先落库，NATS 提示失败时记录故障，已完成的结果仍可读。 |
| [tests/migrations/foundation_chain_harness.py](../tests/migrations/foundation_chain_harness.py) | 已核对 | 补发恢复信号前核对原工作身份与运行，避免唤醒不同执行。 |
| [tests/migrations/foundation_chain_worker.py](../tests/migrations/foundation_chain_worker.py) | 已修改 | 信号停在两次 Activity 之间，借恢复后的实际字节独立核对摘要。 |
| [tests/migrations/payload_codec_worker.py](../tests/migrations/payload_codec_worker.py) | 已修改 | 按实际 Activity 执行写独立标记，可与 Temporal 回放记录交叉核对。 |
| [tests/migrations/realtime_browser.py](../tests/migrations/realtime_browser.py) | 已核对 | 代理和合成数据仅服务于隔离进程，核对退出清理。 |
| [tests/migrations/realtime_fixture.py](../tests/migrations/realtime_fixture.py) | 已核对 | 确认使用意愿走真实事务，状态提示与原收据仍是两条读取路径。 |
| [tests/migrations/rich_content_cases.py](../tests/migrations/rich_content_cases.py) | 已核对 | 历史样例作为动态 JSON 读入，再经 RichContent 正式模型检查。 |
| [tests/migrations/test_account_usage.py](../tests/migrations/test_account_usage.py) | 已核对 | 重建只恢复查询投影；凭据和旧会话由独立控制记录处理。 |
| [tests/migrations/test_ai_calls.py](../tests/migrations/test_ai_calls.py) | 已核对 | 核对已受理 Prompt 版本、工具授权与重试返回的原候选。 |
| [tests/migrations/test_ai_live.py](../tests/migrations/test_ai_live.py) | 已核对 | 先持锁占用并同步批次账本，再外发，进程退出也计入额度。 |
| [tests/migrations/test_ai_schema.py](../tests/migrations/test_ai_schema.py) | 已核对 | 用隔离测试库检查表权限及重复迁移，无需供应商凭据。 |
| [tests/migrations/test_atomic_facts.py](../tests/migrations/test_atomic_facts.py) | 已核对 | 故障注入在真实投影写入之后，五张表的状态和序号一起核对。 |
| [tests/migrations/test_authentication.py](../tests/migrations/test_authentication.py) | 已核对 | 限流跨进程，并区分同浏览器切换账号与其他浏览器的登录。 |
| [tests/migrations/test_database.py](../tests/migrations/test_database.py) | 已核对 | 用第六次取连接验证池上限，真实应用数据库仅用于权限检查。 |
| [tests/migrations/test_domain.py](../tests/migrations/test_domain.py) | 已核对 | 核对保存与删除的锁序、固定版本读取、收据及跨章节方法选择。 |
| [tests/migrations/test_event_delivery.py](../tests/migrations/test_event_delivery.py) | 已核对 | 模拟已承接但未 ACK 的重投，核对数据库收据和重复消息。 |
| [tests/migrations/test_event_reads.py](../tests/migrations/test_event_reads.py) | 已核对 | 先查 scope、类型与关联，再读附件；核对完整解包与实际返回的两种预算。 |
| [tests/migrations/test_execution.py](../tests/migrations/test_execution.py) | 已核对 | 杀掉工作进程后用原工作编号和已保存的步骤核对恢复结果。 |
| [tests/migrations/test_file_facts.py](../tests/migrations/test_file_facts.py) | 已核对 | 正确文件 ID 和哈希仍需匹配本事件；核对借用附件的负例。 |
| [tests/migrations/test_payload_codec_integration.py](../tests/migrations/test_payload_codec_integration.py) | 已修改 | 直接检查 SDK 历史里的引用；用进程高水位测释放后的真实峰值。 |
| [tests/migrations/test_projection_rebuild.py](../tests/migrations/test_projection_rebuild.py) | 已修改 | 在完成事件写入处注入失败，正式投影、扫描进度和收据必须一起回滚。 |
| [tests/migrations/test_realtime_integration.py](../tests/migrations/test_realtime_integration.py) | 已核对 | 缩小测试 TCP 缓冲产生背压，区分服务端隔离和 TCP 关闭握手。 |
| [tests/migrations/test_receipts.py](../tests/migrations/test_receipts.py) | 已核对 | 修改使用条件后重读旧请求，须返回原决定而非最新条件。 |
| [tests/migrations/test_rich_content.py](../tests/migrations/test_rich_content.py) | 已核对 | 重建读取器再取登记和原件，避免仅验证写入端内存缓存。 |
| [tests/migrations/test_waits.py](../tests/migrations/test_waits.py) | 已核对 | 单 Activity 槽证明等待未占用执行资源；恢复继续使用原截止时间。 |
| [tests/migrations/usage_browser.py](../tests/migrations/usage_browser.py) | 已核对 | 复用隔离库和实际 API，仅初始化本次测试学生的使用条件。 |
| [tests/migrations/wait_fixture.py](../tests/migrations/wait_fixture.py) | 已核对 | 生产方登记正式结果，消费方自行实现探测与接续；Workflow 通过测试信号推进。 |

## 测试 · quality

| 文件 | 结论 | 核对内容 |
| --- | --- | --- |
| [tests/quality/test_quality.py](../tests/quality/test_quality.py) | 已修改 | 同一工具分别运行通过和失败样例，防止只验证正常代码却漏检已知错误。 |

## 脚本

| 文件 | 结论 | 核对内容 |
| --- | --- | --- |
| [scripts/activity-guide-defaults.json](../scripts/activity-guide-defaults.json) | 保留原件 | 实际送给模型的四类活动指引，注释或说明字段都会变成输入。 |
| [scripts/build-app.sh](../scripts/build-app.sh) | 已核对 | 核对发布包、双入口构建、临时目录清理和镜像输出的边界。 |
| [scripts/check-target.sh](../scripts/check-target.sh) | 已核对 | 核对显式 kubeconfig、context、namespace 的只读预检以及失败退出。 |
| [scripts/check.sh](../scripts/check.sh) | 已修改 | 修正过时的 Chart 数量说明；核对模板渲染、合同、类型及浏览器检查入口。 |
| [scripts/deploy.sh](../scripts/deploy.sh) | 已核对 | 预检和 Helm 写入复用同一目标；初始化及迁移作为独立步骤。 |
| [scripts/export-openapi.py](../scripts/export-openapi.py) | 已核对 | 模块说明进入 CLI 帮助；检查模式只比对正式导出结果。 |
| [scripts/prepare-messaging-secret.py](../scripts/prepare-messaging-secret.py) | 已核对 | 已有值重用，Secret 通过标准输入传递，日志和命令行不复述凭据。 |
| [scripts/reset-local-db.py](../scripts/reset-local-db.py) | 已修改 | 补充迁移摘要在停写前核对、通过初始化计数后才能恢复服务的原因。 |
| [scripts/test-database.py](../scripts/test-database.py) | 已核对 | 隔离 Pod 中用发布包运行，夹具临时传入，finally 按名称清理。 |
| [scripts/test.sh](../scripts/test.sh) | 已核对 | local、只读目标和有副作用的组件测试分组已有明确说明。 |

## 部署

| 文件 | 结论 | 核对内容 |
| --- | --- | --- |
| [deploy/components/manifest.yaml](../deploy/components/manifest.yaml) | 已修改 | 校正基础服务依赖清单的职责，移除早期“还没有应用锁”的表述。 |
| [deploy/environments/local-wsl/application.values.yaml](../deploy/environments/local-wsl/application.values.yaml) | 已核对 | 核对单节点、应用卷、模型 Secret 引用与仅回环的本机 HTTP 来源。 |
| [deploy/environments/local-wsl/database-migration.values.yaml](../deploy/environments/local-wsl/database-migration.values.yaml) | 已核对 | 确定单机迁移使用的镜像、目标数据库与 Secret 引用。 |
| [deploy/environments/local-wsl/evidence/book-models/review.json](../deploy/environments/local-wsl/evidence/book-models/review.json) | 保留原件 | 既有走查的 JSON 证据快照，保留原始记录。 |
| [deploy/environments/local-wsl/evidence/knowledge-tasks/review.json](../deploy/environments/local-wsl/evidence/knowledge-tasks/review.json) | 保留原件 | 既有走查的 JSON 证据快照，保留原始记录。 |
| [deploy/environments/local-wsl/evidence/material-editions/review.json](../deploy/environments/local-wsl/evidence/material-editions/review.json) | 保留原件 | 既有走查的 JSON 证据快照，保留原始记录。 |
| [deploy/environments/local-wsl/files-pvc.yaml](../deploy/environments/local-wsl/files-pvc.yaml) | 已修改 | 原件和附件与 Pod 生命周期分开，当前本机用 RWO 卷。 |
| [deploy/environments/local-wsl/nats.values.yaml](../deploy/environments/local-wsl/nats.values.yaml) | 已修改 | 说明承接、拉取和确认与管理流、消费者的账号权限区别。 |
| [deploy/environments/local-wsl/postgres.values.yaml](../deploy/environments/local-wsl/postgres.values.yaml) | 已核对 | 核对本机存储、实例连接上限、现有 Secret 及显式初始化开关。 |
| [deploy/environments/local-wsl/reset/in_cluster.py](../deploy/environments/local-wsl/reset/in_cluster.py) | 已修改 | 同名 Temporal 命名空间删除后等待服务端 ID 改变，避免把旧工作当新工作接走。 |
| [deploy/environments/local-wsl/temporal-schema.values.yaml](../deploy/environments/local-wsl/temporal-schema.values.yaml) | 已核对 | 指定建表 Job 的 admin-tools 镜像、PG 服务地址及凭据引用。 |
| [deploy/environments/local-wsl/temporal.values.yaml](../deploy/environments/local-wsl/temporal.values.yaml) | 已修改 | 明确两个持久化库由独立 Job 初始化，服务使用分开的账号。 |
| [deploy/helm/application/Chart.yaml](../deploy/helm/application/Chart.yaml) | 已核对 | Chart 的 name、description 和 apiVersion 已标明 application 的单项部署职责。 |
| [deploy/helm/application/files/nginx.conf](../deploy/helm/application/files/nginx.conf) | 已修改 | 大请求仅限原件上传路径，说明后台 HTML 的缓存重验证。 |
| [deploy/helm/application/templates/application.yaml](../deploy/helm/application/templates/application.yaml) | 已核对 | 核对 initializeNamespace 分支、API 与 Worker 共卷及客户端挂载的代理配置。 |
| [deploy/helm/application/templates/init.yaml](../deploy/helm/application/templates/init.yaml) | 已核对 | 仅显式启用初始化时渲染 Job，与常驻服务互斥，开关已在 values 说明。 |
| [deploy/helm/application/values.schema.json](../deploy/helm/application/values.schema.json) | 已核对 | 渲染 application 前由 Helm 检查字段、类型和必填项；保留可解析的 JSON。 |
| [deploy/helm/application/values.yaml](../deploy/helm/application/values.yaml) | 已核对 | application 的默认配置和本机覆盖分开；核对关键参数与模板引用。 |
| [deploy/helm/database-migration/Chart.yaml](../deploy/helm/database-migration/Chart.yaml) | 已核对 | Chart 的 name、description 和 apiVersion 已标明 database-migration 的单项部署职责。 |
| [deploy/helm/database-migration/templates/job.yaml](../deploy/helm/database-migration/templates/job.yaml) | 已核对 | 迁移使用 deermind_migrator 和单独的 Secret key；容器命令及失败策略清楚。 |
| [deploy/helm/database-migration/values.schema.json](../deploy/helm/database-migration/values.schema.json) | 已核对 | 渲染 database-migration 前由 Helm 检查字段、类型和必填项；保留可解析的 JSON。 |
| [deploy/helm/database-migration/values.yaml](../deploy/helm/database-migration/values.yaml) | 已核对 | database-migration 的默认配置和本机覆盖分开；核对关键参数与模板引用。 |
| [deploy/helm/postgres/Chart.yaml](../deploy/helm/postgres/Chart.yaml) | 已核对 | Chart 的 name、description 和 apiVersion 已标明 postgres 的单项部署职责。 |
| [deploy/helm/postgres/templates/bootstrap-job.yaml](../deploy/helm/postgres/templates/bootstrap-job.yaml) | 已核对 | 初始化只补缺少的库及账号；已有所有者或权限不符时主动失败。 |
| [deploy/helm/postgres/templates/server.yaml](../deploy/helm/postgres/templates/server.yaml) | 已核对 | 与初始化 Job 分开渲染，数据卷独立于 Pod，存储参数取自 values。 |
| [deploy/helm/postgres/values.schema.json](../deploy/helm/postgres/values.schema.json) | 已核对 | 渲染 postgres 前由 Helm 检查字段、类型和必填项；保留可解析的 JSON。 |
| [deploy/helm/postgres/values.yaml](../deploy/helm/postgres/values.yaml) | 已核对 | postgres 的默认配置和本机覆盖分开；核对关键参数与模板引用。 |
| [deploy/helm/temporal-schema/Chart.yaml](../deploy/helm/temporal-schema/Chart.yaml) | 已核对 | Chart 的 name、description 和 apiVersion 已标明 temporal-schema 的单项部署职责。 |
| [deploy/helm/temporal-schema/templates/job.yaml](../deploy/helm/temporal-schema/templates/job.yaml) | 已核对 | 两个 initContainer 分别为执行库和可见性库升级，两者成功才进入完成容器。 |
| [deploy/helm/temporal-schema/values.schema.json](../deploy/helm/temporal-schema/values.schema.json) | 已核对 | 渲染 temporal-schema 前由 Helm 检查字段、类型和必填项；保留可解析的 JSON。 |
| [deploy/helm/temporal-schema/values.yaml](../deploy/helm/temporal-schema/values.yaml) | 已核对 | temporal-schema 的默认配置和本机覆盖分开；核对关键参数与模板引用。 |
| [deploy/images/client.Dockerfile](../deploy/images/client.Dockerfile) | 已修改 | 说明非 root Nginx 从 Chart 获取代理配置，镜像只携带前端构建输出。 |
| [deploy/images/server.Dockerfile](../deploy/images/server.Dockerfile) | 已修改 | 说明依赖哈希核对和 wheel 安装顺序，避免把源码目录误当发布包。 |
