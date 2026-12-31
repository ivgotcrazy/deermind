# M1 阶段 4 整体复查 · 课程、教材与发布后交接

> **版本**　v0.1<br>
> **状态**　待用户评审，仅核查已评审样板，正式实现未改动<br>
> **上游依据**　[管理端规范](Admin_UI_Standard.md#admin-position) · [待处理规则](Admin_UI_Standard.md#admin-pending) · [页面与流程](Inventory.md#admin) · [整体复查](Stage4_Admin_Consistency.md)<br>
> **维护责任**　Codex 维护走查脚本和证据，用户确认整改范围<br>
> **更新日期**　2026-12-30

## 关键发现

| 位置 | 操作与实测 | 建议与复验标准 |
| --- | --- | --- |
| A19 → A02 · P2 | 在 [教材核对回执未知](admin-editions/index.html?scene=decisionLost)中确认原文无误。提交前待处理 5，回执不明后变为 6，核对原请求成功后为 4。原待办仍在教材核对里，又以提交待核对进入顶部合计。详见[汇总](admin-editions/parsing.js#L118)和[入口](admin-editions/actions.js#L61)。 | 用同一版本的同一核对项计数。原项改为「核对提交结果」，核对前不再发起第二次处理。重试读回仍未知时保持 5，确认成功后变 4，明确未生效则恢复原待办，仍为 5。 |
| A07 → A27 → A02 · P2 | 进入「小学数学 · 分数除法」，切到领域模型，v12 已发布。点待处理却见相同课程 v12「领域模型核对 · 待核对」，打开后明确写 v12，返回仍为已发布。两条文案分别来自[课程落点](admin-entry/entry.js#L195)和[待处理清单](admin-entry/catalog.js#L25)。 | 课程入口、模型版本和待处理共同读取同一份示例。发布前核对指向实际未发布版本，发布后移除同一待办。这里单查领域模型核对，不将发布后合法的基准题替换视为错误。 |
| A19 → A02 → A19 · P2 | 从已发布 v3 第 8 页的节点 37，经待处理进入 v4 第 3 页节点 7。核对位置正确，但没有「返回原工作位置」。浏览器后退到了上个样例（v4），未回 v3。 | 打开待办前记录来源版本、选中节点、页码、筛选和滚动位置。显式返回与浏览器回退均恢复来源。若原版本不可访问，退到版本列表并提示。可对照第一批和第六批的题库跨课返回。 |

## 跨批交接与反例

**先区分同一份样板内的冲突与不同样板没有共享数据。** 上面三项在各自样板内即可复现。下列连接处的示例状态不能证明正式服务端发生了错误或数据丢失。

| 流程 | 实测边界 | 建议验收动作 |
| --- | --- | --- |
| F28、F32、F33 课程与原件 | 第一、二批未绑定教材时均允许使用课程题库，禁用解析、内容和领域模型。第二批登记后进解析仅见相邻页占位，可返回。第三批「尚未导入」可打开第二批登记态，落点含导入操作。原件预览有 9 张，从 005.jpg 到 013.jpg。 | 保持未绑定和已登记两类分支。导入后从同一课程进入解析，核对教材标识和页数。 |
| F34–F38 发布与模型 | 发布 v4 后 v3、v4 共存，核对数均为 0，打开 v4 只读。从 v4 回看原件，新标签固定进入「待核对」样例，关闭后仍在 v4。模型入口仅有演示说明。独立打开第四批时，生成模型可选 v3、v2。无发布内容时「前往教材内容」只显示提示。 | 增加同一课程的连续样例，发布后回看同一本教材，保留已发布 v4 和历史 v3，生成模型能选择 v4。缺来源时可直达教材内容并回到原课程。 |
| F28、F47 待办与题库 | 第一批分数除法待核验第 2 页进入分数乘法申请 021，点返回恢复原页，切学习目标再回领域管理仍为第 2 页。第六批也可从分数除法第 2 页进入分数乘法归属队列，关闭后回原课第 2 页。查身高题的原页定位第 8 页并显示选区。 | 保留原页返回。明确同一入口是指向单笔申请还是分类队列。申请级入口定位指定申请，类别入口只定位课程和筛选。 |
| A02 全局待办 | 第一批展示六类，第二批无本地未决操作时六类均显示 0，第三、四、六批分别按教材、模型、题库子集展示。 | 全局入口使用同一范围与计数。未加载的类别不能填零。局部预览要标明范围，不能拿不同预设的总数直接相减。 |

## 证据与复验

[脚本](../../../../../output/playwright/m1-admin-consistency-v01/content/review.cjs) · [逐步记录](../../../../../output/playwright/m1-admin-consistency-v01/content/results.json)。Chrome 159，电脑鼠标、平板触控模拟，三种尺寸各 44 条观察，共 132 条。未捕获页面或操作脚本异常，未发出网络请求。每组从指定预设启动，组内执行连续操作。浏览器后退的对照来自先访问 decisionLost、再进入 published、再转至 v4 的同一标签。模拟界面没有连接 K3s 或真实业务服务。

| 证据 | 电脑 1366 × 768 | 平板横屏 1024 × 768 | 平板竖屏 768 × 1024 |
| --- | --- | --- | --- |
| 同一模型状态 | [发布](../../../../../output/playwright/m1-admin-consistency-v01/content/published12-1366.png) · [待办](../../../../../output/playwright/m1-admin-consistency-v01/content/tasks12-1366.png) · [落点](../../../../../output/playwright/m1-admin-consistency-v01/content/check12-1366.png) | [发布](../../../../../output/playwright/m1-admin-consistency-v01/content/published12-1024.png) · [待办](../../../../../output/playwright/m1-admin-consistency-v01/content/tasks12-1024.png) · [落点](../../../../../output/playwright/m1-admin-consistency-v01/content/check12-1024.png) | [发布](../../../../../output/playwright/m1-admin-consistency-v01/content/published12-768.png) · [待办](../../../../../output/playwright/m1-admin-consistency-v01/content/tasks12-768.png) · [落点](../../../../../output/playwright/m1-admin-consistency-v01/content/check12-768.png) |
| 教材核对计数 | [提交前](../../../../../output/playwright/m1-admin-consistency-v01/content/beforeLost-1366.png) · [回执未知](../../../../../output/playwright/m1-admin-consistency-v01/content/afterLost-1366.png) · [分类](../../../../../output/playwright/m1-admin-consistency-v01/content/tasks3-1366.png) · [核对后](../../../../../output/playwright/m1-admin-consistency-v01/content/verified-1366.png) | [提交前](../../../../../output/playwright/m1-admin-consistency-v01/content/beforeLost-1024.png) · [回执未知](../../../../../output/playwright/m1-admin-consistency-v01/content/afterLost-1024.png) · [分类](../../../../../output/playwright/m1-admin-consistency-v01/content/tasks3-1024.png) · [核对后](../../../../../output/playwright/m1-admin-consistency-v01/content/verified-1024.png) | [提交前](../../../../../output/playwright/m1-admin-consistency-v01/content/beforeLost-768.png) · [回执未知](../../../../../output/playwright/m1-admin-consistency-v01/content/afterLost-768.png) · [分类](../../../../../output/playwright/m1-admin-consistency-v01/content/tasks3-768.png) · [核对后](../../../../../output/playwright/m1-admin-consistency-v01/content/verified-768.png) |
| 教材跨版返回 | [到 v4](../../../../../output/playwright/m1-admin-consistency-v01/content/to4-1366.png) · [后退](../../../../../output/playwright/m1-admin-consistency-v01/content/back3-1366.png) | [到 v4](../../../../../output/playwright/m1-admin-consistency-v01/content/to4-1024.png) · [后退](../../../../../output/playwright/m1-admin-consistency-v01/content/back3-1024.png) | [到 v4](../../../../../output/playwright/m1-admin-consistency-v01/content/to4-768.png) · [后退](../../../../../output/playwright/m1-admin-consistency-v01/content/back3-768.png) |
| 跨批交接 | [未导入](../../../../../output/playwright/m1-admin-consistency-v01/content/no-original-popup-1366.png) · [发布](../../../../../output/playwright/m1-admin-consistency-v01/content/published4-1366.png) · [原件](../../../../../output/playwright/m1-admin-consistency-v01/content/published4-original-1366.png) · [模型入口](../../../../../output/playwright/m1-admin-consistency-v01/content/models-edge-1366.png) | [未导入](../../../../../output/playwright/m1-admin-consistency-v01/content/no-original-popup-1024.png) · [发布](../../../../../output/playwright/m1-admin-consistency-v01/content/published4-1024.png) · [原件](../../../../../output/playwright/m1-admin-consistency-v01/content/published4-original-1024.png) · [模型入口](../../../../../output/playwright/m1-admin-consistency-v01/content/models-edge-1024.png) | [未导入](../../../../../output/playwright/m1-admin-consistency-v01/content/no-original-popup-768.png) · [发布](../../../../../output/playwright/m1-admin-consistency-v01/content/published4-768.png) · [原件](../../../../../output/playwright/m1-admin-consistency-v01/content/published4-original-768.png) · [模型入口](../../../../../output/playwright/m1-admin-consistency-v01/content/models-edge-768.png) |
| 模型来源 | [版本](../../../../../output/playwright/m1-admin-consistency-v01/content/model12-1366.png) · [可选来源](../../../../../output/playwright/m1-admin-consistency-v01/content/available-models-1366.png) · [缺来源](../../../../../output/playwright/m1-admin-consistency-v01/content/models-content-1366.png) | [版本](../../../../../output/playwright/m1-admin-consistency-v01/content/model12-1024.png) · [可选来源](../../../../../output/playwright/m1-admin-consistency-v01/content/available-models-1024.png) · [缺来源](../../../../../output/playwright/m1-admin-consistency-v01/content/models-content-1024.png) | [版本](../../../../../output/playwright/m1-admin-consistency-v01/content/model12-768.png) · [可选来源](../../../../../output/playwright/m1-admin-consistency-v01/content/available-models-768.png) · [缺来源](../../../../../output/playwright/m1-admin-consistency-v01/content/models-content-768.png) |
| 跨课返回 | [首批](../../../../../output/playwright/m1-admin-consistency-v01/content/across-back1-1366.png) · [六批队列](../../../../../output/playwright/m1-admin-consistency-v01/content/q-cross-1366.png) · [六批返回](../../../../../output/playwright/m1-admin-consistency-v01/content/q-back-1366.png) · [教材对照](../../../../../output/playwright/m1-admin-consistency-v01/content/q-source-1366.png) | [首批](../../../../../output/playwright/m1-admin-consistency-v01/content/across-back1-1024.png) · [六批队列](../../../../../output/playwright/m1-admin-consistency-v01/content/q-cross-1024.png) · [六批返回](../../../../../output/playwright/m1-admin-consistency-v01/content/q-back-1024.png) · [教材对照](../../../../../output/playwright/m1-admin-consistency-v01/content/q-source-1024.png) | [首批](../../../../../output/playwright/m1-admin-consistency-v01/content/across-back1-768.png) · [六批队列](../../../../../output/playwright/m1-admin-consistency-v01/content/q-cross-768.png) · [六批返回](../../../../../output/playwright/m1-admin-consistency-v01/content/q-back-768.png) · [教材对照](../../../../../output/playwright/m1-admin-consistency-v01/content/q-source-768.png) |

## 修订记录

| 版本 | 日期 | 说明 |
| --- | --- | --- |
| v0.1 | 2026-12-30 | 提交课程与教材走查，区分样板内冲突、跨批交接限制和已验证返回。 |
