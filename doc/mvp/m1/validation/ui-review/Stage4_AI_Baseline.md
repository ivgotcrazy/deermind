# M1 管理端第九批 · AI 模型管理现状核查

> **版本**　v0.2<br>
> **文档性质**　[UI 和交互优化专项](README.md)阶段 4 第九批现状证据，覆盖 [A69–A78](Inventory.md#admin) 与 F55–F57<br>
> **状态**　第九批已通过用户评审。正式实施与联验另行安排<br>
> **上游依据与基线**　[评审规范](Review_Standard.md) · [管理端规范](Admin_UI_Standard.md) · [第八批现状](Stage4_Spaces_Baseline.md) · [分配与恢复](../../../../../src/m1/clients/src/admin/features/models/ModelWorkspace.vue) · [资源配置](../../../../../src/m1/clients/src/admin/features/models/ResourceList.vue) · [分配计算](../../../../../src/m1/clients/src/admin/features/models/settings.ts)<br>
> **维护责任**　Codex 维护现状、验证记录和交接要求，用户确认改进方案<br>
> **评审记录**　2026-12-30 用户通过第九批 A69–A78。管理端整体复查待评审<br>
> **写作规范**　[设计文档规范](../../../../top/DeerMind_Design_Document_Standard_v1.1.md)<br>
> **更新日期**　2026-12-30<br>
> **修订说明**　登记用户通过第九批，保留原核查结论和正式联验边界。

---

## 1. 现状核查范围

在独立目录从正式管理端入口编译 Vue 组件和项目样式。Chrome 159.0.8154.108，电脑用鼠标和键盘，两种平板宽度用触控模拟。Playwright 浏览器上下文离线，静态文件、会话、配置读写、连接测试和实时消息全部本地模拟。没有读取真实凭据、调用模型、写入业务数据或访问 K3s。请求记录只保留路径、操作类别、修订和是否携带测试凭证或密钥等标记。

场景和步骤名称取自[业务目录](../../../../../src/m1/server/src/deermind/bootstrap/model_catalog.py)，共 9 个场景、42 个步骤。合成样本含 12 个供应商、13 个模型，第 8 次修订的全局默认是 DeepSeek Flash，「领域模型提炼」默认是 DeepSeek Pro High，其中「任务前置依赖判断」单独指定 Flash。各名称仅用于检验界面，不说明当前线上分配、模型真实能力或费用。

## 2. 逐页观察

| 页面 | 正式组件中的表现 | 评审和交接重点 |
| --- | --- | --- |
| A69 模型分配 | 直接打开 #models 后，内容为模型分配，顶栏显示「领域管理」。9 个场景分别有 6、2、3、9、5、4、5、2、6 个步骤，步骤表贴边且均无分页。等待响应时显示「正在读取模型配置…」。读取失败可重试，模拟无权限也只给重新加载 | 核实顶栏与导航的一致性。步骤表采用管理端统一内距和分页。区分加载、可重试错误与缺少权限 |
| A70 设置模型 | 图片场景禁用纯文字模型，支持图片的模型可选。设置场景默认后可跨场景保留暂存，撤回单独指定后差异消失。模拟空目录时只见空白选项区和禁用的暂存按钮 | 同时说明已生效来源、拟用来源和实际影响数。暂存不能被误读成已生效。无候选时应指出到哪里配置 |
| A71 检查更改与生效 | 核对清单区分配置变化和实际切换，说明只影响新受理执行。提交中返回和刷新受保护。遇旧修订保留输入，但仍可确认，返回再检查会清空说明 | 保留说明，核对最新配置前不重复提交旧修订。只改来源也须明确展示 |
| A72 变更记录与恢复 | 选择历史分配进入检查，确认前没有写请求。已有暂存或历史模型停用时提示并阻止恢复。空记录和初始化配置均无恢复入口 | 标明恢复的是所选变更前的分配，不能暗示回滚供应商、凭据或模型参数 |
| A73 放弃更改与离开 | 取消放弃后仍有待生效栏。离开选「留下」回到原页，明确放弃后进入学习空间，无分配写请求。放弃和离开的弹框均默认聚焦放弃按钮 | 将初始焦点放到安全动作。覆盖菜单、浏览器返回、刷新及资源表单关闭 |
| A74 模型列表 | 支持名称或模型 ID 检索、重置、状态过滤、分页。新建模型显示 0 个生效步骤。停用后搜索条件清空 | 保存、测试、停用后能找回刚操作的对象。区分生效步骤数与仅被暂存引用 |
| A75 供应商列表 | 可按地址精确找到智谱，查看 DeepSeek 能见到两个已启用、一个已停用的模型。列表只显示凭据代次 | 展示全部关联数和阻止停用的启用数。空目录与查无匹配需有不同提示 |
| A76 供应商配置与凭据 | 新建缺字段不会请求测试。管理已有连接时地址只读，密钥为空，留空测试不传新密钥。改名或换密钥会使原测试结果失效。旧地址不能在原连接中编辑 | 明示留空沿用、更新的影响范围和新建连接路径。模拟密钥没有出现在本地存储和会话存储中。未提交就关闭时先保护输入，确认丢弃后清空敏感值 |
| A77 模型配置与复制 | 当前在用、历史锁定的模型都可复制，副本名称带「副本」。输出上限 65537 或超时 601 秒被本地阻止。测试并保存的新模型未改变分配 | 分开表达参数锁定、连接通过、模型启用和业务分配。失败后保留可编辑字段并提供对应恢复动作 |
| A78 测试、启停和使用明细 | 测试前有费用提示，失败可再试，仅测试没有保存。启用先测试再提交，依赖供应商停用时阻止启用。在用或暂存引用会阻止停用 | 过期后撤销成功状态。跳转要定位受影响的分配或关联资源，返回原位置 |

## 3. 重点反例与验证依据

1. **F55 测试失效后仍能继续保存，P2。** 先在「智谱 FlashX」配置中测试，再模拟服务拒绝已过期凭证。页面同时显示「测试通过，五分钟内有效」和「请先测试当前配置，测试结果有效期为五分钟」，且保存按钮仍可用。[保存失败分支](../../../../../src/m1/clients/src/admin/features/models/ResourceList.vue#L209)保留上一次通过状态。当前可重新测试后再保存。[服务端校验](../../../../../src/m1/server/src/deermind/bootstrap/model_management.py#L288)还要求同一配置与有效凭证。此处只证明页面状态冲突，未发现过期写入成功的证据。
2. **F56 来源变化与实际切换。** 将「领域模型提炼」默认改成智谱 FlashX，9 个步骤中 8 个实际切换，已单独指定的 1 个不变。给「教学意图识别」单独指定与场景默认相同的 Pro High，结果为 1 项配置调整、0 个步骤切换。恢复到第 8 次变更前会移除场景默认，8 个步骤沿用全局。另测同时改全局和场景默认，影响数由 16 变成 24，放弃两项暂存前后均无分配写入。
3. **F56 旧修订仍有确认入口，P2。** 输入说明后收到 409，原文仍在，但确认按钮可用。[重新打开检查](../../../../../src/m1/clients/src/admin/features/models/ModelWorkspace.vue#L125)会清空说明。实际遇到冲突，应先记下改动，刷新核对最新配置后重建暂存。演练中的后续成功由切换本地响应产生，不能证明旧修订能通过正式校验。
4. **F57 离开保护覆盖不全，P2。** [离开与刷新条件](../../../../../src/m1/clients/src/admin/features/models/ModelWorkspace.vue#L90)覆盖已暂存分配和提交中状态。只选择模型尚未暂存时，模拟刷新未被阻止。修改模型名或输入新密钥后按 Esc，抽屉直接关闭，再打开名称恢复且密钥为空。表单关闭前应区分有无修改，放弃后继续按原有规则清掉敏感输入，不能用持久化密钥来补救。
5. **F57 查看依赖会去错位置，P2。** 在教材解析场景切到模型列表，尝试停用 Pro High，阻断信息明确列出「领域模型提炼 · 场景默认」。点「查看分配」却仍在教材解析。尝试停用供应商后点「查看模型」也未筛出其关联模型。[跳转实现](../../../../../src/m1/clients/src/admin/features/models/ModelWorkspace.vue#L296)只切换页签。可手动选回对应场景或检索模型，样板需直接定位到依赖对象。

## 4. 三屏证据

| 正式组件截图 | 电脑 1366 × 768 | 平板横屏 1024 × 768 | 平板竖屏 768 × 1024 |
| --- | --- | --- | --- |
| A69 模型分配 | [1366](../../../../../output/playwright/m1-admin-ai-v01/before/A69-1366.png) | [1024](../../../../../output/playwright/m1-admin-ai-v01/before/A69-1024.png) | [768](../../../../../output/playwright/m1-admin-ai-v01/before/A69-768.png) |
| A70 设置模型 | [1366](../../../../../output/playwright/m1-admin-ai-v01/before/A70-1366.png) | [1024](../../../../../output/playwright/m1-admin-ai-v01/before/A70-1024.png) | [768](../../../../../output/playwright/m1-admin-ai-v01/before/A70-768.png) |
| A71 检查更改 | [1366](../../../../../output/playwright/m1-admin-ai-v01/before/A71-1366.png) | [1024](../../../../../output/playwright/m1-admin-ai-v01/before/A71-1024.png) | [768](../../../../../output/playwright/m1-admin-ai-v01/before/A71-768.png) |
| A72 变更记录 | [1366](../../../../../output/playwright/m1-admin-ai-v01/before/A72-1366.png) | [1024](../../../../../output/playwright/m1-admin-ai-v01/before/A72-1024.png) | [768](../../../../../output/playwright/m1-admin-ai-v01/before/A72-768.png) |
| A73 放弃更改 | [1366](../../../../../output/playwright/m1-admin-ai-v01/before/A73-1366.png) | [1024](../../../../../output/playwright/m1-admin-ai-v01/before/A73-1024.png) | [768](../../../../../output/playwright/m1-admin-ai-v01/before/A73-768.png) |
| A74 模型列表 | [1366](../../../../../output/playwright/m1-admin-ai-v01/before/A74-1366.png) | [1024](../../../../../output/playwright/m1-admin-ai-v01/before/A74-1024.png) | [768](../../../../../output/playwright/m1-admin-ai-v01/before/A74-768.png) |
| A75 供应商列表 | [1366](../../../../../output/playwright/m1-admin-ai-v01/before/A75-1366.png) | [1024](../../../../../output/playwright/m1-admin-ai-v01/before/A75-1024.png) | [768](../../../../../output/playwright/m1-admin-ai-v01/before/A75-768.png) |
| A76 供应商配置 | [1366](../../../../../output/playwright/m1-admin-ai-v01/before/A76-1366.png) | [1024](../../../../../output/playwright/m1-admin-ai-v01/before/A76-1024.png) | [768](../../../../../output/playwright/m1-admin-ai-v01/before/A76-768.png) |
| A77 复制模型 | [1366](../../../../../output/playwright/m1-admin-ai-v01/before/A77-1366.png) | [1024](../../../../../output/playwright/m1-admin-ai-v01/before/A77-1024.png) | [768](../../../../../output/playwright/m1-admin-ai-v01/before/A77-768.png) |
| A78 停用阻断 | [1366](../../../../../output/playwright/m1-admin-ai-v01/before/A78-1366.png) | [1024](../../../../../output/playwright/m1-admin-ai-v01/before/A78-1024.png) | [768](../../../../../output/playwright/m1-admin-ai-v01/before/A78-768.png) |
| 等待响应 | [1366](../../../../../output/playwright/m1-admin-ai-v01/before/check-loading-1366.png) | [1024](../../../../../output/playwright/m1-admin-ai-v01/before/check-loading-1024.png) | [768](../../../../../output/playwright/m1-admin-ai-v01/before/check-loading-768.png) |
| 图片限制 | [1366](../../../../../output/playwright/m1-admin-ai-v01/before/check-incompatible-1366.png) | [1024](../../../../../output/playwright/m1-admin-ai-v01/before/check-incompatible-1024.png) | [768](../../../../../output/playwright/m1-admin-ai-v01/before/check-incompatible-768.png) |
| 只改来源 | [1366](../../../../../output/playwright/m1-admin-ai-v01/before/check-source-only-1366.png) | [1024](../../../../../output/playwright/m1-admin-ai-v01/before/check-source-only-1024.png) | [768](../../../../../output/playwright/m1-admin-ai-v01/before/check-source-only-768.png) |
| 旧修订冲突 | [1366](../../../../../output/playwright/m1-admin-ai-v01/before/check-conflict-1366.png) | [1024](../../../../../output/playwright/m1-admin-ai-v01/before/check-conflict-1024.png) | [768](../../../../../output/playwright/m1-admin-ai-v01/before/check-conflict-768.png) |
| 离开确认 | [1366](../../../../../output/playwright/m1-admin-ai-v01/before/check-leave-1366.png) | [1024](../../../../../output/playwright/m1-admin-ai-v01/before/check-leave-1024.png) | [768](../../../../../output/playwright/m1-admin-ai-v01/before/check-leave-768.png) |
| 旧地址 | [1366](../../../../../output/playwright/m1-admin-ai-v01/before/check-legacy-1366.png) | [1024](../../../../../output/playwright/m1-admin-ai-v01/before/check-legacy-1024.png) | [768](../../../../../output/playwright/m1-admin-ai-v01/before/check-legacy-768.png) |
| 连接失败 | [1366](../../../../../output/playwright/m1-admin-ai-v01/before/check-probe-1366.png) | [1024](../../../../../output/playwright/m1-admin-ai-v01/before/check-probe-1024.png) | [768](../../../../../output/playwright/m1-admin-ai-v01/before/check-probe-768.png) |
| 测试过期 | [1366](../../../../../output/playwright/m1-admin-ai-v01/before/check-expired-1366.png) | [1024](../../../../../output/playwright/m1-admin-ai-v01/before/check-expired-1024.png) | [768](../../../../../output/playwright/m1-admin-ai-v01/before/check-expired-768.png) |
| 生效步骤 | [1366](../../../../../output/playwright/m1-admin-ai-v01/before/check-usage-1366.png) | [1024](../../../../../output/playwright/m1-admin-ai-v01/before/check-usage-1024.png) | [768](../../../../../output/playwright/m1-admin-ai-v01/before/check-usage-768.png) |

- [主流程](../../../../../output/playwright/m1-admin-ai-v01/before/metrics.json) 42 项、[配置、测试与启停](../../../../../output/playwright/m1-admin-ai-v01/before/resources.json) 87 项、[分配与离开](../../../../../output/playwright/m1-admin-ai-v01/before/routes.json) 64 项、[分页与返回](../../../../../output/playwright/m1-admin-ai-v01/before/lists.json) 52 项、[加载及边界](../../../../../output/playwright/m1-admin-ai-v01/before/boundary.json) 15 项，共 260 项观察。30 张主图、27 张补充图。共拦截模拟 GET 138 次、POST 48 次，无意外外部请求、未捕获页面异常或脚本错误。计数包含复现的问题，不能当作通过数。
- 主图均无文档级横向溢出。A74 和 A75 电脑无需内部横滚，平板横屏分别需横滚 122 和 212 px，竖屏分别为 147 和 237 px。抽屉宽 500 px。正式组件的模型、供应商列表以每页 10 条翻到第二页，分别有 3 条、2 条，切换每页 20 条后分别展示 13 条、12 条，状态筛选分别得到 3、5 条停用记录。
- 现状图只反映隔离构建中的可见结果。首次进入时的顶栏与[模型工作区声明的面包屑](../../../../../src/m1/clients/src/admin/features/models/ModelWorkspace.vue#L184)不一致，联验需对照正式包的首次进入和菜单切换。无资源为人为构造的边界输入，未假设生产目录允许清空。触控模拟不涵盖实体平板、浏览器关闭提示或软键盘遮挡。
- 正式联验另核管理员权限、凭据真实存取、测试有效期、并发修订、提交回执与实际分配生效范围。使用合成请求无法验证模型服务、网络、计费和正在执行的业务。本轮未修改正式代码。

## 修订记录

| 版本 | 日期 | 说明 |
| --- | --- | --- |
| v0.1 | 2026-12-30 | 补齐 A69–A78 正式组件现状与 F55–F57 三屏证据。 |
| v0.2 | 2026-12-30 | 登记用户通过第九批，保留原核查结论和正式联验边界。 |
