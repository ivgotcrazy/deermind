# M1 管理端跨页面整改与回归验证

> **版本**　v0.2<br>
> **文档性质**　阶段 4 整体整改评审与复验记录<br>
> **状态**　14 项整改已通过用户评审<br>
> **上游依据与基线**　[专项规划](README.md) · [管理端规范](Admin_UI_Standard.md) · [页面与流程](Inventory.md#admin) · [整改前复查](Stage4_Admin_Consistency.md)<br>
> **维护责任**　Codex 维护样板和验证证据，用户确认设计<br>
> **评审记录**　2026-12-30 用户通过九批逐页设计与管理端整体整改<br>
> **写作规范**　[设计文档规范 v1.1](../../../../top/DeerMind_Design_Document_Standard_v1.1.md)<br>
> **更新日期**　2026-12-30<br>
> **修订说明**　记录用户确认管理端 14 项整改通过，转入跨端联合评审。

## 1. 建议先看的三条路径

[打开整改前后对照](../../../../../output/playwright/m1-admin-consistency-v02/index.html) · [按流程看相邻步骤](../../../../../output/playwright/m1-admin-consistency-v02/index.html#F28-1366) · [任意两页并排查看](../../../../../output/playwright/m1-admin-consistency-v02/index.html#pair-1366) · [逐页工作台](index.html#A01)

1. **[G06 停用与替换](../../../../../output/playwright/m1-admin-consistency-v02/index.html#G06-768)**。同一题在两个版本充当独立基准。停用前列出两处影响，替换 v11 后，v10 仍待处理，旧题仍停用。切换到[迁移基准题](admin-questions/index.html?scene=stopTransfer)查看仅对应类型暂停，或用[普通题](admin-questions/index.html?scene=stopPlain)核对没有多余警告。
2. **[G14 迁移设置](../../../../../output/playwright/m1-admin-consistency-v02/index.html#G14-1366)**。在同一模型版中，乘倒数任务关闭迁移，求整体任务保留迁移。将两项加入同一目标，核对[学生端预览](../../../../../output/playwright/m1-admin-consistency-v02/shots/preview-1366.png)和[新空间](../../../../../output/playwright/m1-admin-consistency-v02/shots/both-1366.png)。既有空间继续使用原采用记录。
3. **[G02 暂存与回执](../../../../../output/playwright/m1-admin-consistency-v02/index.html#G02-1024)**。查看或关闭待处理不丢弃更改。在[学习目标暂缓核对](admin-targets/index.html?scene=later)场景进入学习空间或 AI 模型管理，可从待处理找回同一请求 GT-100。核对完成后消项。

## 2. 逐项复验

每行左侧打开整改前后证据，右侧打开本地交互样板。对照页可切换电脑、平板横屏和竖屏。下列 14 项均在三种尺寸完成复验。

| 编号与整改项 | 预期与复验结果 | 操作与起点 |
| --- | --- | --- |
| [G01 提交待核对只计一次](../../../../../output/playwright/m1-admin-consistency-v02/index.html#G01-1366) | 教材核对 5 → 5 → 4 | [打开样板](admin-editions/index.html?scene=decisionLost)。确认原文无误。若没有收到回执，从待处理找回原请求并核对结果。 |
| [G02 查看待处理保留暂存](../../../../../output/playwright/m1-admin-consistency-v02/index.html#G02-1366) | 打开待处理只读，跳转时检查未保存修改 | [打开样板](admin-ai/index.html?scene=staged)。暂存后打开、关闭清单，再尝试退出账号并取消。另从学习目标的待核对请求进入学习空间，打开待处理返回核对。 |
| [G03 跨版本返回原位置](../../../../../output/playwright/m1-admin-consistency-v02/index.html#G03-1366) | 恢复教材 v3 第 8 页节点 37 | [打开样板](admin-editions/index.html?scene=published)。从待处理进入 v4 第 3 页，用「返回原工作位置」或浏览器后退。 |
| [G04 待办指向草稿](../../../../../output/playwright/m1-admin-consistency-v02/index.html#G04-1366) | v12 已发布，v13 待核对 | [打开样板](admin-entry/index.html?scene=jobs)。选择领域模型核对，检查模型版本，再返回原课程。 |
| [G05 从任务进入基准题](../../../../../output/playwright/m1-admin-consistency-v02/index.html#G05-1366) | 按任务定位，查看整版后仍可回到来源 | [打开样板](admin-models/index.html?scene=task)。点击查看基准题，再查看整版。点击返回任务详情，核对原有任务。 |
| [G06 停用前查看基准引用](../../../../../output/playwright/m1-admin-consistency-v02/index.html#G06-1366) | 独立与迁移基准分别说明影响 | [打开样板](admin-questions/index.html?scene=stop)。确认停用，再选择一个版本核对替代题，确认替换后关闭审核详情并返回原题。 |
| [G07 按所选版本列出任务](../../../../../output/playwright/m1-admin-consistency-v02/index.html#G07-1366) | v11 完整列出 14 项 | [打开样板](admin-targets/index.html?scene=models)。从 v11 创建学习目标，输入名称并进入下一步。核对求整体与比较大小两项。 |
| [G08 从目标核对空间采用结果](../../../../../output/playwright/m1-admin-consistency-v02/index.html#G08-1366) | 采用版本、目标修订、章节和评价范围一起核对 | [打开样板](admin-targets/index.html?scene=replace)。确认发布，点「查看采用样例」。切换教材和学习目标，再从列表打开旧空间核对。 |
| [G09 发布教材后提炼模型](../../../../../output/playwright/m1-admin-consistency-v02/index.html#G09-1366) | 新发布的 v4 可选，保留历史发布版 | [打开样板](admin-editions/index.html?scene=publishReady)。确认发布后点 v4 的提炼模型，核对来源。返回后打开教材原件查看删除限制。 |
| [G10 模型提炼进度](../../../../../output/playwright/m1-admin-consistency-v02/index.html#G10-1366) | F38 展示模型提炼，F34 展示教材解析 | [打开样板](index.html#F38)。流程核查中选择 F38，检查 A18 的输入、状态和生成对象。 |
| [G11 顶栏账号操作](../../../../../output/playwright/m1-admin-consistency-v02/index.html#G11-1366) | 九批均可查看账号并取消退出 | [打开样板](admin-ai/index.html?scene=assign)。打开右上角的管理员账号，点退出登录，再选择暂不退出。 |
| [G12 分页选中态](../../../../../output/playwright/m1-admin-consistency-v02/index.html#G12-1366) | 当前页统一实心蓝底白字 | [打开样板](admin-targets/index.html?scene=list)。在学习目标与领域模型列表对照当前页、禁用态和跳页输入。 |
| [G13 发布后创建目标](../../../../../output/playwright/m1-admin-consistency-v02/index.html#G13-1366) | 从发布版本带入课程与模型版本 | [打开样板](admin-anchors/index.html?scene=allExcluded)。查看整版，返回版本列表，发布后点击创建学习目标。 |
| [G14 迁移设置按任务继承](../../../../../output/playwright/m1-admin-consistency-v02/index.html#G14-1366) | 乘倒数任务关闭迁移，求整体任务保留迁移 | [打开样板](admin-anchors/index.html?scene=allExcluded)。查看整版，返回版本列表并发布。创建目标时同时选中乘倒数和求整体，核对学生预览和空间采用结果。 |

## 3. 覆盖范围与结果

在本地 Chrome 以鼠标操作电脑视口，平板视口启用触摸模拟。逐页检查工作区横向溢出、弹窗焦点和页面错误。对 F28–F57 的每一步，从流程进入工作台，核对页面、业务场景、尺寸与返回位置。另用连续操作验证相邻模块间传递的实际内容。两组检查分别计数。

| 环境 | 默认对象与额外场景 | 流程与步骤往返 | 整改项及补充场景 | 导航抽查 |
| --- | --- | --- | --- | --- |
| 电脑 1366 × 768 | [78 个对象](../../../../../output/playwright/m1-admin-consistency-v02/surface-1366.json) · [17 个场景](../../../../../output/playwright/m1-admin-consistency-v02/flow-scenes-1366.json) | [30 条流程，141 步](../../../../../output/playwright/m1-admin-consistency-v02/paths-1366.json) | [14 项及回执](../../../../../output/playwright/m1-admin-consistency-v02/cases-1366.json) · [3 项补查](../../../../../output/playwright/m1-admin-consistency-v02/extra-1366.json) | [10 个入口](../../../../../output/playwright/m1-admin-consistency-v02/shell-1366.json) |
| 平板横屏 1024 × 768 | [78 个对象](../../../../../output/playwright/m1-admin-consistency-v02/surface-1024.json) · [17 个场景](../../../../../output/playwright/m1-admin-consistency-v02/flow-scenes-1024.json) | [30 条流程，141 步](../../../../../output/playwright/m1-admin-consistency-v02/paths-1024.json) | [14 项及回执](../../../../../output/playwright/m1-admin-consistency-v02/cases-1024.json) · [3 项补查](../../../../../output/playwright/m1-admin-consistency-v02/extra-1024.json) | [10 个入口](../../../../../output/playwright/m1-admin-consistency-v02/shell-1024.json) |
| 平板竖屏 768 × 1024 | [78 个对象](../../../../../output/playwright/m1-admin-consistency-v02/surface-768.json) · [17 个场景](../../../../../output/playwright/m1-admin-consistency-v02/flow-scenes-768.json) | [30 条流程，141 步](../../../../../output/playwright/m1-admin-consistency-v02/paths-768.json) | [14 项及回执](../../../../../output/playwright/m1-admin-consistency-v02/cases-768.json) · [3 项补查](../../../../../output/playwright/m1-admin-consistency-v02/extra-768.json) | [10 个入口](../../../../../output/playwright/m1-admin-consistency-v02/shell-768.json) |

- **页面与导航**。285 份场景截图未发现页面或工作区横向溢出。423 次进入和返回均匹配工作台配置。F34 保留教材解析，F38 转入模型提炼，F45 进入模型发布检查。
- **交互与反例**。每种尺寸验证 14 项整改及 4 个补充场景。补查覆盖同一回执从学习空间和 AI 模型管理找回、迁移开关在预览与采用结果中一致、分页边界。分页用例临时增加 23 条内存记录，核对单页禁用、首末页、越界和小数输入、10 / 20 / 50 / 100 条切换、筛选为空及恢复。
- **对照台**。[每种尺寸 126 个视图](../../../../../output/playwright/m1-admin-consistency-v02/gallery.json)，包括 14 项前后对照、111 对相邻步骤和自由对照。核对图片可读、宽度匹配、链接存在及页面无横向溢出。
- **复验中修正**。首轮发现教材原件、学习空间脚本错误，已修复并重跑相关场景和流程。另纠正了默认首项截图无法证明迁移开关的取证问题，补拍两项任务及同一目标的预览、采用结果。平板竖屏下从任务进入基准题时，课程名称一度被挤空，现保留可读的课程名缩写与当前页。

[连续操作脚本](../../../../../output/playwright/m1-admin-consistency-v02/verify.cjs) · [单任务与整版返回](../../../../../output/playwright/m1-admin-consistency-v02/queue.cjs) · [补充用例](../../../../../output/playwright/m1-admin-consistency-v02/extra.cjs) · [工作台往返](../../../../../output/playwright/m1-admin-consistency-v02/paths.cjs) · [场景检查](../../../../../output/playwright/m1-admin-consistency-v02/surface.cjs) · [对照台检查](../../../../../output/playwright/m1-admin-consistency-v02/gallery.cjs)

## 4. 验证边界与交接

样板使用本地示例数据，通过关联入口传递本次操作的课程、版本、任务或请求。单独打开样板会载入各自场景。基准审核队列通过 4 个代表任务演示，G07 按模型 v11 的 14 项任务标识逐一核对。G06 使用已备好的替代题，G08 演示新空间采用结果。此处未验证真实后端的跨会话持久化、检测资格变更或并发写入。

本轮未改正式代码、未部署，也未进行实体平板实机测试。[阶段 5](Stage5_Joint_Review.md)继续核对 F58–F63 的跨端流程。

## 修订记录

| 版本 | 日期 | 内容 |
| --- | --- | --- |
| v0.1 | 2026-12-30 | 汇总管理端 14 项整改及三屏验证，待用户评审。 |
| v0.2 | 2026-12-30 | 记录用户确认管理端 14 项整改通过，转入跨端联合评审。 |
