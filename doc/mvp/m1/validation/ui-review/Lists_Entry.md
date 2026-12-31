# M1 学生端长列表评审 · 选择目标与学习空间

> **版本**　v0.2<br>
> **文档性质**　S04、S05、S06 的长列表增补，覆盖 F01、F02 相关操作<br>
> **状态**　入口与空间 v0.2 的长列表设计已通过<br>
> **上游依据与基线**　[学生端规范](Student_UI_Standard.md) · [第一批逐页评审](Stage3_Student_Entry.md) · [空间与账号证据](Stage3_Spaces_Evidence.md)<br>
> **维护责任**　Codex 核对样板和证据，用户确认设计<br>
> **评审记录**　2026-12-30 入口与空间 v0.2 的长列表设计已通过。<br>
> **写作规范**　[设计文档规范 v1.1](../../../../top/DeerMind_Design_Document_Standard_v1.1.md)<br>
> **更新日期**　2026-12-30<br>
> **修订说明**　入口与空间 v0.2 的长列表设计已通过。

---

[入口与空间 v0.2 离线样板](../../../../../output/playwright/m1-student-entry-v02/DeerMind-Student-Entry-v0.2.html) · [源页长例](student-entry/index.html?scene=long) · [原样板 v0.1](../../../../../output/playwright/m1-student-entry-v01/DeerMind-Student-Entry-v0.1.html)

## 1. 看哪些变化

原入口样板为演示「更多」动作，把 8 项目标分批读成 3、3、2 项，长标题示例又用 6 项一批。目标和空间共用同一个数量，跳去查看目标后可能丢失空间列表的进度。这次两类卡片各自按 10 项一批，同一规则用于整页和浮层。

| 场景 | 建议操作 | 预期 |
| --- | --- | --- |
| [S04 短列表](student-entry/index.html?scene=choose) | 直接看第一门课程，切换到另两门课 | 第一门课 8 项一次显示，不放加载控件。其余课程分别有 2、1 项 |
| [S04 长列表](student-entry/index.html?scene=long) | 加载至 20 项，回顶部换课，再切回，读完最后一批 | 按所选课程的全部可选目标统计。换课从首批开始，最终 10 → 20 → 25，末项也能创建 |
| [S04 加载失败](student-entry/index.html?scene=moreRetry) | 在第一批末尾加载更多，失败后重试 | 已显示的 10 项可以选择。失败提示和重试在原处，重试从第 11 项开始，不重复读取前 10 项 |
| [S05 进入前选空间](student-entry/index.html?scene=longSpaces) | 滚到第 20 个空间，点「查看可选目标」，加载目标再返回 | 回到第 20 个空间附近，已有空间和可选目标分别保存读到的数量。新目标会排除已经开通的所有空间，包括还没翻到的 5 个 |
| [S05 顶栏切换](student-entry/index.html?scene=spaceMore) | 首次追加失败，重试后再读一次，回顶部 | 弹层内显示当前空间与已有空间。追加时锁定重复请求，成功将焦点移到第一项新内容。末批显示「已全部显示」，回到顶部保留 25 项 |
| [S06 从账号进入](student-entry/index.html?scene=longAccount) | 从「我的账号」切换空间，查看可选目标再返回，选择第 25 个空间 | 与顶栏共用同一列表。真正切换空间后新空间排首位，重新显示第一批，原空间筛选与进度不带入新空间 |

登录、使用确认与账号操作本身只有固定内容。使用确认保留完整告知，账号下只有切换空间和退出等动作，均无需分批。

## 2. 验证结果与证据

使用 Chrome 159、本地示例数据。电脑用鼠标，平板模拟触控并检查旋转。两类长例各有 25 项，覆盖两次追加和 5 项尾批。表内为脚本断言或呈现检查次数，包含跨视口重复检查。

| 检查 | 1366 × 768 | 1024 × 768 | 768 × 1024 |
| --- | ---: | ---: | ---: |
| [长列表交互](../../../../../output/playwright/m1-student-entry-v02/lists.json) | 61 | 63 | 63 |
| [目标与创建回归](../../../../../output/playwright/m1-student-entry-v02/goals.json) | 44 | 44 | 44 |
| [空间和账号回归](../../../../../output/playwright/m1-student-entry-v02/spaces.json) | 149 | 151 | 151 |
| [50 个初始场景，源页和离线版各一次](../../../../../output/playwright/m1-student-entry-v02/scan.json) | 100 | 100 | 100 |

[电脑追加失败](../../../../../output/playwright/m1-student-entry-v02/moreRetry-1366-retry.png) · [横屏末批](../../../../../output/playwright/m1-student-entry-v02/longSpaces-1024-end.png) · [竖屏空间重试](../../../../../output/playwright/m1-student-entry-v02/spaceMore-768-retry.png) · [长例检查脚本](../../../../../output/playwright/m1-student-entry-v02/lists.cjs)

正式实施时，课程过滤、已开通空间排除和总数计算需覆盖完整结果集，之后再按游标获取下一批。正式接口、真实身份、跨端数据和刷新恢复仍需联验。本次只调整评审样板和测试资料。

## 修订记录

| 版本 | 日期 | 内容 |
| --- | --- | --- |
| v0.1 | 2026-12-30 | 记录 S04–S06 的长列表调整及三屏验证。 |
| v0.2 | 2026-12-30 | 入口与空间 v0.2 的长列表设计已通过。 |
