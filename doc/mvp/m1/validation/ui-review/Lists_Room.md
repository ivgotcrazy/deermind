# M1 学习室长列表走查

> **版本**　v0.2<br>
> **文档性质**　学生端长列表评审的学习室证据，涉及 S18 和相邻入口<br>
> **状态**　学习室 v0.6 长列表设计已通过。保留前版验证记录<br>
> **上游依据与基线**　[学生端设计规范](Student_UI_Standard.md) · [跨页返回](Stage1_Global_Review.md#student-return) · [评审清单](Inventory.md#student)<br>
> **维护责任**　Codex 维护样例与复验条件，用户确认设计<br>
> **评审记录**　2026-12-30 学习室 v0.6 长列表设计已通过。保留前版验证记录。<br>
> **写作规范**　[设计文档规范 v1.1](../../../../top/DeerMind_Design_Document_Standard_v1.1.md)<br>
> **更新日期**　2026-12-30<br>
> **修订说明**　学习室 v0.6 长列表设计已通过。保留前版验证记录。

[完整离线版](../../../../../output/playwright/m1-student-room-v06/DeerMind-Student-Room-v0.6.html) · [本地源样板](student-room/index.html)

## 1. 走查路径

| 场景 | 操作与预期 |
| --- | --- |
| [30 项能力](student-room/index.html?scene=skillsLong) | 先看全部，10、20、30 项分批出现，跨节能力在全单元只计一次。回到顶部后选第二节，共 14 项，首批 10 项。追加后点最后一张卡的独立，切到错题本再回来，仍停在该卡且保留所选方面。清除章节后选未评价，从全部能力中得到 18 项 |
| [27 道错题](student-room/index.html?scene=wrongLong) | 列表只显示前 10 道时，搜「科普书」能找到第 26 道，按填空题筛选有 13 道。清空条件，点模拟断网再加载，首批仍在。重连后重试，追加至第 27 道，查看原题并返回。在列表末尾引用原题后改筛选，点输入框的引用可以定位回原题 |
| [45 条消息](student-room/index.html?scene=chatLong) | 最初只读最近 20 条，滚到顶端选择「查看更早的消息」。先前可见的第一条仍在同一位置，再向上看刚刚加载的内容。继续追加到最早一条，点「回到最新」。整个过程保留提问草稿 |
| [教材目录](student-room/index.html?scene=directory) | 样例只有第一单元，保留四节卡片和原页入口。点第二节 14 项能力可加载其余 4 项。点目录后继续阅读第 3 页，返回原选区。多单元目录折叠沿用规范，未将单元内容拆作页码 |
| [S14 分层目录](student-room/index.html?scene=directoryLong) | 四节共 11 个原页位置。收起第一节，展开第三节，选择「长颈鹿的饮水量」直达第 8 页。返回时保留各节展开状态，点第三节卡片从第 7 页开始，能力入口继续按本节筛选 |
| 相邻入口 | 从学习室顶栏切换错题本，简表按 20 行追加，点原题再返回原范围。学习目标的简表也按 20 行追加。完整学习档案和错题本分别按各自样板验收 |

## 2. 验证

在 Chrome 本地样板使用鼠标和模拟触控。电脑 1366 × 768、平板横屏 1024 × 768、竖屏 768 × 1024。35 个预设分别打开源页和离线版，检查画面边界与新增按钮的 44 px 点击范围。离线版再逐项操作，覆盖首批、追加、尾批、无匹配、错误、重试、返回、引用回到原卡以及对话阅读位置。

| 复验画面 | 电脑 | 横屏 | 竖屏 |
| --- | --- | --- |
| 第二节能力 | [查看](../../../../../output/playwright/m1-student-room-v06/skills-next-1366.png) | [查看](../../../../../output/playwright/m1-student-room-v06/skills-next-1024.png) | [查看](../../../../../output/playwright/m1-student-room-v06/skills-next-768.png) |
| 全部加载 | [查看](../../../../../output/playwright/m1-student-room-v06/skills-end-1366.png) | [查看](../../../../../output/playwright/m1-student-room-v06/skills-end-1024.png) | [查看](../../../../../output/playwright/m1-student-room-v06/skills-end-768.png) |
| 断网重试 | [查看](../../../../../output/playwright/m1-student-room-v06/wrong-error-1366.png) | [查看](../../../../../output/playwright/m1-student-room-v06/wrong-error-1024.png) | [查看](../../../../../output/playwright/m1-student-room-v06/wrong-error-768.png) |
| 更早的消息 | [查看](../../../../../output/playwright/m1-student-room-v06/chat-first-1366.png) | [查看](../../../../../output/playwright/m1-student-room-v06/chat-first-1024.png) | [查看](../../../../../output/playwright/m1-student-room-v06/chat-first-768.png) |
| 最早一条 | [查看](../../../../../output/playwright/m1-student-room-v06/chat-end-1366.png) | [查看](../../../../../output/playwright/m1-student-room-v06/chat-end-1024.png) | [查看](../../../../../output/playwright/m1-student-room-v06/chat-end-768.png) |

三屏每屏 25 项交互断言，共 75 项通过。35 个预设在两版共 210 次布局检查，无横向溢出和新翻页控件尺寸异常。沿用旧版目录回归脚本，以追加后的可见能力计数，三屏各 17 项目录走查通过。受控回归仅覆盖本批相关路径。额外检查 1280 × 720 的工具栏预览时，末节需要在目录内向下滚动才能看全，已验证可以滚动到该节。

[分层目录三屏 21 项检查](../../../../../output/playwright/m1-student-lists-v01/contents.json) · [竖屏目录](../../../../../output/playwright/m1-student-lists-v01/directory-768.png) · [检查脚本](../../../../../output/playwright/m1-student-room-v06/lists.cjs) · [逐项检查记录](../../../../../output/playwright/m1-student-room-v06/lists.json) · [目录回归](../../../../../output/playwright/m1-student-room-v06/book-flows.json)

错题、聊天、判题回执均为演示数据，长例用于核对交互。正式服务的分页游标、多人数据隔离、刷新恢复和实体平板软键盘仍需实施阶段验证。

## 修订记录

| 版本 | 日期 | 内容 |
| --- | --- | --- |
| v0.1 | 2026-12-30 | 学习室长列表示例与三个视口的复验路径。 |
| v0.2 | 2026-12-30 | 学习室 v0.6 长列表设计已通过。保留前版验证记录。 |
