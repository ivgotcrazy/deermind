# M1 阶段 4 · 学习目标、学习空间与 AI 模型管理交接复查

> **版本**　v0.1<br>
> **文档性质**　管理端整体一致性复查的交接证据，覆盖 A02、A56–A78 的关键路径<br>
> **状态**　待评审。未调整已确认样板或正式代码<br>
> **上游依据与基线**　[专项](README.md) · [管理端规范](Admin_UI_Standard.md)第 5.2、5.5、5.6、7.11–7.13 节 · [第七批](Stage4_Admin_Targets.md) · [第八批](Stage4_Admin_Spaces.md) · [第九批](Stage4_Admin_AI.md)<br>
> **维护责任**　Codex 保留复现记录，用户评审处理建议<br>
> **评审记录**　2026-12-30 跨批复查，编号沿用[清单](Inventory.md#admin)<br>
> **写作规范**　[设计文档规范](../../../../top/DeerMind_Design_Document_Standard_v1.1.md)<br>
> **更新日期**　2026-12-30<br>
> **修订说明**　核对采用范围、跨菜单位置、未知结果和待处理入口。

## 1. 目标与空间要按同一份采用记录核对

在[第七批换版场景](admin-targets/index.html?scene=replace)确认发布，回列表重新打开，检查学生端预览。点侧栏「学习空间」仅到过渡页。另开[第八批列表](admin-spaces/index.html?scene=list)，搜索 math.6101，查空间信息、教材与学习目标。三屏均可复现以下差异。

| 核对项 | 第七批发布结果 | 第八批已有空间 |
| --- | --- | --- |
| 标识 | 分数除法 · 理解与运用，领域模型 v12、采用版本 v2、目标修订 v3 | 名称和领域模型版本相同，另两项显示为「课程 v2」「目标 v3」 |
| 教材范围 | 分数除法（一）至（三） | 另列「整理与复习」 |
| 能力 | 共 4 项，含「说明乘倒数法则的含义」 | 共 4 项，前者未出现，另有「用每份量解释分数除法的商」 |
| 求整体量 | 「已知部分量和分率求整体量」包含独立、理解、迁移 | 名称相近的「根据部分量与分率求整体」只列独立、迁移 |

**判断。** 两份样板独立建数，名称、版本号与数量相同仍不足以认定目标相同。第七批发布回读的关联空间数为 0，没有在这一流程创建 math.6101。当前证据说明跨批验收有缺口，不能推断线上空间用了错误目标。建议统一显示「采用版本」「目标修订」，提供同一目标与采用记录的可追溯标识。用一份样例核对新空间的章节、任务标识及评价方面，并保留原空间继续采用旧版的反例。禁止用最新版覆盖所有空间来消除界面差异。

## 2. 待处理入口的作用域与离开时机

| 操作 | 观察 | 建议 |
| --- | --- | --- |
| A02 打开待处理，选择 AI 事项，返回 | 首批按六类列出事项并能回到原列表。后续批次独立呈现本地事项、固定空态或离开占位 | 全局入口共用一份分类和未决状态。入口可附当前范围，某模块未读取时保留未知，不把局部无数据写成全局为空 |
| A61 发布回执未知，稍后核对，切菜单后回查 | 第七批在模拟空间入口仍可从待处理定位原目标，核对后未重复提交。另开第八批样板，待处理始终显示为空 | 保留按请求定位的入口。关闭待处理面板返回原位置，不重发发布 |
| A69 暂存知识提炼步骤更改，点「待处理」 | 只想查看列表就出现「放弃暂存并离开？」。默认焦点安全，确认则清除暂存，进入占位页 | 在原页打开待处理抽屉，浏览和关闭均保留暂存。只有选定事项且跳转确会丢失更改时才询问 |
| A73 待生效时切菜单、取消，或确认离开后后退 | 后退有暂存时先确认，焦点在「继续编辑」。确认放弃后再后退，回到「领域模型提炼」原页，暂存未复活 | 保留安全焦点和明确放弃后的清除。提交结果未知时先核对原请求 |

计数和任务范围均为本地演示数据。不同样板的数字本身不作为漏办证据。需重点复验同一管理员、同一未决请求在不同页面能否找回、处理后能否消项。

## 3. 复验与证据

Chrome 浏览器离线模拟。电脑使用鼠标和键盘，平板横竖屏使用触控模拟。三种视口各通过 22 项操作检查，共 66 项，另做同名版本与待办对照，保留 45 张图。检查通过只说明指定操作有预期回读，跨批差异由前两节单独列出。

- 目标草稿保存失败先留在原页，重试成功后自动继续切换。返回时标题已更新。已有学习空间的目标不可删除。
- 空间内从目标证据与第 123 号事件均能回看 E-87、Q-36 v2。退出后保留事件编号、教材章节及学生筛选。采用版本不符时不显示原结果，权限不足时隐藏作答正文。
- AI 分配结果未知时先核对，核对生效只增加一次修订。

| 核对 | 电脑 1366×768 | 平板横屏 1024×768 | 平板竖屏 768×1024 |
| --- | --- | --- | --- |
| 发布结果 | [1366](../../../../../output/playwright/m1-admin-consistency-v01/runtime/target-head-1366.png) | [1024](../../../../../output/playwright/m1-admin-consistency-v01/runtime/target-head-1024.png) | [768](../../../../../output/playwright/m1-admin-consistency-v01/runtime/target-head-768.png) |
| 目标预览 | [1366](../../../../../output/playwright/m1-admin-consistency-v01/runtime/published-skills-1366.png) | [1024](../../../../../output/playwright/m1-admin-consistency-v01/runtime/published-skills-1024.png) | [768](../../../../../output/playwright/m1-admin-consistency-v01/runtime/published-skills-768.png) |
| 目标去空间 | [1366](../../../../../output/playwright/m1-admin-consistency-v01/runtime/target-space-1366.png) | [1024](../../../../../output/playwright/m1-admin-consistency-v01/runtime/target-space-1024.png) | [768](../../../../../output/playwright/m1-admin-consistency-v01/runtime/target-space-768.png) |
| 空间版本 | [1366](../../../../../output/playwright/m1-admin-consistency-v01/runtime/space-identity-1366.png) | [1024](../../../../../output/playwright/m1-admin-consistency-v01/runtime/space-identity-1024.png) | [768](../../../../../output/playwright/m1-admin-consistency-v01/runtime/space-identity-768.png) |
| 空间教材 | [1366](../../../../../output/playwright/m1-admin-consistency-v01/runtime/adopted-chapters-1366.png) | [1024](../../../../../output/playwright/m1-admin-consistency-v01/runtime/adopted-chapters-1024.png) | [768](../../../../../output/playwright/m1-admin-consistency-v01/runtime/adopted-chapters-768.png) |
| 空间目标 | [1366](../../../../../output/playwright/m1-admin-consistency-v01/runtime/space-goal-1366.png) | [1024](../../../../../output/playwright/m1-admin-consistency-v01/runtime/space-goal-1024.png) | [768](../../../../../output/playwright/m1-admin-consistency-v01/runtime/space-goal-768.png) |
| 原答与证据 | [1366](../../../../../output/playwright/m1-admin-consistency-v01/runtime/space-proof-1366.png) | [1024](../../../../../output/playwright/m1-admin-consistency-v01/runtime/space-proof-1024.png) | [768](../../../../../output/playwright/m1-admin-consistency-v01/runtime/space-proof-768.png) |
| 事件回查 | [1366](../../../../../output/playwright/m1-admin-consistency-v01/runtime/space-event-1366.png) | [1024](../../../../../output/playwright/m1-admin-consistency-v01/runtime/space-event-1024.png) | [768](../../../../../output/playwright/m1-admin-consistency-v01/runtime/space-event-768.png) |
| 首批全局待处理 | [1366](../../../../../output/playwright/m1-admin-consistency-v01/runtime/entry-inbox-1366.png) | [1024](../../../../../output/playwright/m1-admin-consistency-v01/runtime/entry-inbox-1024.png) | [768](../../../../../output/playwright/m1-admin-consistency-v01/runtime/entry-inbox-768.png) |
| 首批 AI 事项 | [1366](../../../../../output/playwright/m1-admin-consistency-v01/runtime/entry-ai-1366.png) | [1024](../../../../../output/playwright/m1-admin-consistency-v01/runtime/entry-ai-1024.png) | [768](../../../../../output/playwright/m1-admin-consistency-v01/runtime/entry-ai-768.png) |
| 目标待核对 | [1366](../../../../../output/playwright/m1-admin-consistency-v01/runtime/target-inbox-1366.png) | [1024](../../../../../output/playwright/m1-admin-consistency-v01/runtime/target-inbox-1024.png) | [768](../../../../../output/playwright/m1-admin-consistency-v01/runtime/target-inbox-768.png) |
| 空间待处理 | [1366](../../../../../output/playwright/m1-admin-consistency-v01/runtime/space-inbox-1366.png) | [1024](../../../../../output/playwright/m1-admin-consistency-v01/runtime/space-inbox-1024.png) | [768](../../../../../output/playwright/m1-admin-consistency-v01/runtime/space-inbox-768.png) |
| 无暂存查看待处理 | [1366](../../../../../output/playwright/m1-admin-consistency-v01/runtime/ai-inbox-1366.png) | [1024](../../../../../output/playwright/m1-admin-consistency-v01/runtime/ai-inbox-1024.png) | [768](../../../../../output/playwright/m1-admin-consistency-v01/runtime/ai-inbox-768.png) |
| 有暂存查看待处理 | [1366](../../../../../output/playwright/m1-admin-consistency-v01/runtime/ai-leave-1366.png) | [1024](../../../../../output/playwright/m1-admin-consistency-v01/runtime/ai-leave-1024.png) | [768](../../../../../output/playwright/m1-admin-consistency-v01/runtime/ai-leave-768.png) |
| 确认放弃后 | [1366](../../../../../output/playwright/m1-admin-consistency-v01/runtime/ai-confirmed-inbox-1366.png) | [1024](../../../../../output/playwright/m1-admin-consistency-v01/runtime/ai-confirmed-inbox-1024.png) | [768](../../../../../output/playwright/m1-admin-consistency-v01/runtime/ai-confirmed-inbox-768.png) |

[主路径脚本](../../../../../output/playwright/m1-admin-consistency-v01/runtime/check.cjs) · [回读数据](../../../../../output/playwright/m1-admin-consistency-v01/runtime/trace.json) · [跨样板比对脚本](../../../../../output/playwright/m1-admin-consistency-v01/runtime/compare.cjs) · [范围与离开结果](../../../../../output/playwright/m1-admin-consistency-v01/runtime/compare.json)。无真实账号、服务请求或供应商调用。实际发布后创建新空间、跨账号权限、跨服务状态传播及实体平板输入法均待正式联验。

## 修订记录

| 版本 | 日期 | 内容 |
| --- | --- | --- |
| v0.1 | 2026-12-30 | 提交目标、空间、模型管理与首批全局待处理交接复查。 |
