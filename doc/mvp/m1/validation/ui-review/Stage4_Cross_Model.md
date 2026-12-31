# 管理端跨页复查 · 领域模型、基准题、题库与目标

> **版本**　v0.1　·　2026-12-30<br>
> **状态**　随[整体复查](Stage4_Admin_Consistency.md)提交评审。未改正式代码及已通过样板<br>
> **依据**　[管理端规范](Admin_UI_Standard.md#admin-position) · [页面与流程](Inventory.md#admin) · [基准题停用要求](../../design/items/Independent_Anchor_Items.md#L168)<br>
> **维护责任**　Codex 留存证据，用户决定整改范围

## 1. 同一个任务能否查到原来的基准题

**F46 有两段无法连起来。** 在[任务定义](admin-models/index.html?scene=task)里，先后从「用乘倒数法计算分数除法」和「说明分数除以整数的意义」点「查看基准题」。两个弹框都只说明模型 v12，关闭能回到各自任务。直接打开[单任务样板](admin-anchors/index.html?scene=fromTask)后可查 4 项，直接返回能回到任务。改点「查看整版」，此时只剩「返回版本列表」。这两段之间没有真实跳转，不能证明任务身份已经传过去。

建议从版本列表进入时看整版，从具体任务进入时带上课程、模型版本和任务标识。清空队列筛选不丢进入时的来源。分别从两条任务进入，切整版、刷新后仍能回到各自的任务，才算通过。

## 2. 发布与创建学习目标

**F45、F51 的发布后入口有差异。** 第四批未就绪时会拦住发布。第五批三类迁移均排除的样例可在确认后发布，但回到已发布版本只提供「知识与任务」「基准题」。第七批的模型列表能从发布版创建目标，草稿无入口。建议统一已发布行的动作，并让发布后的入口直接使用本次发布的版本。

**同版任务范围不一致。** 第四批 v11 和第七批[同一版本列表的 v11 数据](../../../../../output/playwright/m1-admin-consistency-v01/model/v12.json)都包含 14 项任务。从第七批 v11 点「创建学习目标」，预选来源正确，下一步只列 12 项。少了「已知部分量和分率求整体量」「判断商与被除数的大小」。[第七批样例](admin-targets/sample-data.js#L21)以 v12 为底稿，给 v11 截取前 12 项。这是样例冲突，不能据此判断正式系统丢了任务。

**v12 也要查评价方面。** 第五批三类均排除的预设中，乘倒数法计算任务的迁移已关闭。第七批同名任务仍按固定序号带出迁移。两份预设不共享发布回执，只能说明不能用现有样例验证关闭迁移后的目标范围。[v12 核对](../../../../../output/playwright/m1-admin-consistency-v01/model/v12.json)。建议按所选版本逐项核对可选任务及已确定的评价方面，不按序号截取样例。

## 3. 停用与替换

**F62 缺少对被引用题目的演示。** 第六批 A53 的普通停用确认只说明新活动不可用、历史仍能回看。第五批可以从[迁移基准替换](admin-anchors/index.html?scene=binding)开始，确认后读回 v11、原任务、A 类、已认可及替换记录。两批演示题目不同，尚未证明从同一题版停用到替换的全过程。不能把普通题的确认页当作已覆盖基准题的证据。

建议加一条被多处引用的题版作为贯通样例。停用前列出受影响的模型版本、任务和角色。独立基准暂停该任务的独立及迁移检测，迁移基准只暂停对应类型。停用后可直接定位相关队列，替换后回查原题仍停用、引用已转向新题版。普通题无需多一步。受影响的在途取证、历史评价提示另按 F62 跨端联验。

## 4. 复现与证据

Chrome 159 离线。1366×768 使用鼠标，1024×768、768×1024 使用浏览器触控模拟。三屏均执行四组主走查和一组 v12 对照，含点击、返回、发布或替换后回读。[脚本](../../../../../output/playwright/m1-admin-consistency-v01/model/verify.cjs) · [逐步结果](../../../../../output/playwright/m1-admin-consistency-v01/model/checks.json)。平板竖屏先点「返回列表」切换到任务页签。结果中的场景直开用于两端对照，不能代表跨样板已打通。

| 对照 | 电脑 | 横屏 | 竖屏 |
| --- | --- | --- | --- |
| 两项任务的交接 | [图一](../../../../../output/playwright/m1-admin-consistency-v01/model/handoff-t10-1366.png) · [图二](../../../../../output/playwright/m1-admin-consistency-v01/model/handoff-t1-1366.png) | [图一](../../../../../output/playwright/m1-admin-consistency-v01/model/handoff-t10-1024.png) · [图二](../../../../../output/playwright/m1-admin-consistency-v01/model/handoff-t1-1024.png) | [图一](../../../../../output/playwright/m1-admin-consistency-v01/model/handoff-t10-768.png) · [图二](../../../../../output/playwright/m1-admin-consistency-v01/model/handoff-t1-768.png) |
| 单任务与整版 | [图一](../../../../../output/playwright/m1-admin-consistency-v01/model/single-task-1366.png) · [图二](../../../../../output/playwright/m1-admin-consistency-v01/model/all-tasks-1366.png) | [图一](../../../../../output/playwright/m1-admin-consistency-v01/model/single-task-1024.png) · [图二](../../../../../output/playwright/m1-admin-consistency-v01/model/all-tasks-1024.png) | [图一](../../../../../output/playwright/m1-admin-consistency-v01/model/single-task-768.png) · [图二](../../../../../output/playwright/m1-admin-consistency-v01/model/all-tasks-768.png) |
| 发布与创建目标 | [图一](../../../../../output/playwright/m1-admin-consistency-v01/model/published-1366.png) · [图二](../../../../../output/playwright/m1-admin-consistency-v01/model/target-entry-1366.png) | [图一](../../../../../output/playwright/m1-admin-consistency-v01/model/published-1024.png) · [图二](../../../../../output/playwright/m1-admin-consistency-v01/model/target-entry-1024.png) | [图一](../../../../../output/playwright/m1-admin-consistency-v01/model/published-768.png) · [图二](../../../../../output/playwright/m1-admin-consistency-v01/model/target-entry-768.png) |
| v11 任务清单 | [图一](../../../../../output/playwright/m1-admin-consistency-v01/model/v11-source-1366.png) · [图二](../../../../../output/playwright/m1-admin-consistency-v01/model/v11-target-1366.png) | [图一](../../../../../output/playwright/m1-admin-consistency-v01/model/v11-source-1024.png) · [图二](../../../../../output/playwright/m1-admin-consistency-v01/model/v11-target-1024.png) | [图一](../../../../../output/playwright/m1-admin-consistency-v01/model/v11-source-768.png) · [图二](../../../../../output/playwright/m1-admin-consistency-v01/model/v11-target-768.png) |
| 停用提示与替换记录 | [图一](../../../../../output/playwright/m1-admin-consistency-v01/model/disable-1366.png) · [图二](../../../../../output/playwright/m1-admin-consistency-v01/model/replace-after-1366.png) | [图一](../../../../../output/playwright/m1-admin-consistency-v01/model/disable-1024.png) · [图二](../../../../../output/playwright/m1-admin-consistency-v01/model/replace-after-1024.png) | [图一](../../../../../output/playwright/m1-admin-consistency-v01/model/disable-768.png) · [图二](../../../../../output/playwright/m1-admin-consistency-v01/model/replace-after-768.png) |
| 迁移已关闭与目标候选 | [图一](../../../../../output/playwright/m1-admin-consistency-v01/model/excluded-1366.png) · [图二](../../../../../output/playwright/m1-admin-consistency-v01/model/v12-t10-1366.png) | [图一](../../../../../output/playwright/m1-admin-consistency-v01/model/excluded-1024.png) · [图二](../../../../../output/playwright/m1-admin-consistency-v01/model/v12-t10-1024.png) | [图一](../../../../../output/playwright/m1-admin-consistency-v01/model/excluded-768.png) · [图二](../../../../../output/playwright/m1-admin-consistency-v01/model/v12-t10-768.png) |

## 修订记录

| 版本 | 日期 | 内容 |
| --- | --- | --- |
| v0.1 | 2026-12-30 | 记录四至七批对象交接、发布、停用与恢复的设计风险。 |
