# M1 阶段 2 · 学生端学习室交互样板

> **版本**：v0.7<br>
> **文档性质**：S18 学习室走查，联查 S07、S12–S22 及 F06–F11 的室内路径<br>
> **状态**：阶段 2 的 S18 学习室样板 v0.5 已通过用户评审<br>
> **上游依据与基线**：[双面板](Stage1_Global_Review.md#study-room) · [统一计数](Stage1_Global_Review.md#d1) · [跨页返回](Stage1_Global_Review.md#student-return) · [学生端规范](Student_UI_Standard.md#room-directory)（S18 评审基线 v0.11） · [能力卡](Student_UI_Standard.md#room-cards) · [学习室消息](Student_UI_Standard.md#room-messages) · [评审清单](Inventory.md#student)<br>
> **维护责任**：Codex 维护样板和复验记录，用户评审学习室设计<br>
> **评审记录**：2026-12-29 用户通过学习室样板 v0.5，教材目录的「知识汇总」入口保持收起<br>
> **写作规范**：[设计文档规范 v1.1](../../../../top/DeerMind_Design_Document_Standard_v1.1.md)<br>
> **更新日期**：2026-12-29<br>
> **修订说明**　同步跨批整改 C03、C07–C09，原评审结论保留。

**跨页复验稿**　[操作样板 v0.7](student-room/index.html) · [学生端规范 7.6](Student_UI_Standard.md#cross-student) · [本轮复验](Stage3_Student_Consistency.md)。范围为 C03、C07–C09。下文原版附件用于回查已通过的逐页设计，跨批调整待评审。

[打开学习室 v0.5 离线样板](../../../../../output/playwright/m1-student-room-v05/DeerMind-Student-Room-v0.5.html) · [工作区入口](student-room/index.html) · [已通过的首页](Stage2_Student_Home.md) · [返回专项](README.md)

## 1. 本轮评审路径

1. 默认进入「教材目录 · 继续阅读」。示例停在第 3 页。先点「继续阅读 · 第 3 页」，检查书页与选区。点阅读器左上的章节名称回到目录，再点第一节缩略图，从第 2 页读起。
2. 返回目录。点第二节的「14 项能力」，查看章节筛选。点「教材目录」，再点「全部 30 项能力」，查看整个单元。两次切换都保留原阅读位置。
3. 点「整理与复习」，翻到第 10 页。打开目录，核对标记与继续阅读的页码。切换电脑、平板横竖屏，试试最大化和还原。点「继续阅读」应回到第 10 页。
4. 选「随堂练习 · 身高题」，在第二问和对话框里分别写下不同内容。通过目录去看第三节能力，再回原页，确认两份内容都保留。

### 发题与能力卡回归

1. 选「随堂练习 · 小鹿老师发题」。向上看自己的练习请求，向下看做题时的追问，检查消息间距。填入「5/6 × 4/3 = 10/9」并提交，查看小鹿老师的新发言。点「查看解法」，再点「回看」回到保留作答的原题。
2. 选「未评价 · 选择方面」。第一张卡「用分数表示纸张的一部分」有独立、理解和迁移。点理解能讲解、练习或检测，点迁移可练习或检测。再到「能力项 · 尚未评价」，对比不同能力启用的方面。
3. 选「随堂练习 · 身高题」。清空第二问，试「返回补答」和「仍然提交」。再选「作答未知 · 等待讲评」，检查核对时原答是否保留，讲评是否只出现一次。

### 其他回归路径

1. 选「能力项 · 分项表现」。在「把分数平均分给几个人」上依次点独立、理解、迁移，核对按钮分别有 2、3、2 个。再点已选方面，或点卡片标题、说明、空白处，回到 4 个整项操作。点「理解」再点「讲一讲」，检查预填内容。改选其他方面时，原提问和引用应保留。
2. 选「独立 · 到期复测」。点带「待复测」的独立，选择「复测」，发送后核对题单只测独立。切换到理解仍可讲解和普通检测。另选「针对性检测 · 迁移」查看迁移 75% 待加强但尚未到期的情况，再点「测一测」确认只测迁移。
3. 选「错题本 · 已有草稿」。放大身高题，再点「讲一讲」。试试取消、保留原文并引用、使用新提问。切回教材后发送，点消息中的引用回到原题。再试「练一练」和「重做」。
4. 选「自然交流 · 问进度」。发送预填的问题，再说「今天先学到这里」「接着学」「结束这次学习」。回看结束后的内容。选「对照讲解 · 分纸」，点「换一种方法」发送，观察快捷回复随讲解改变。

顶部深色工具条仅供评审。切尺寸保留当前学习，换场景、重置或刷新会恢复样例初始值。「纯预览」在新页按实际窗口打开所选场景的初始状态。选定固定尺寸后，较小窗口内会等比缩放。「模拟键盘」和「模拟断网」可叠加在当前学习过程上。

## 2. 设计与操作

### 2.1 教材目录

每张卡直接给出教材原名、首页缩略图、内容简介、页码和相关能力。缩略图取自[本单元教材第 2–10 页](../../../../../output/playwright/m1-student-room-v05/first-unit.png)，简介由本次评审根据原页撰写。标出当前书页只用于定位，不推断学生已经学到哪一节。

| 章节 | 简介 | 范围 | 本节能力 |
| --- | --- | --- | --- |
| 分数除法（一） | 用图理解分数除以整数的算法。 | 第 2–3 页 | 7 项 |
| 分数除法（二） | 为什么要乘除数的倒数？ | 第 4–6 页 | 14 项 |
| 分数除法（三） | 已知部分量和分率，求整体量。 | 第 7–8 页 | 6 项 |
| 整理与复习 | 比较三种除法，观察商的变化。 | 第 9–10 页 | 5 项 |

- **读教材。** 点卡片主体直接打开本节首页。点单元标题区的「继续阅读」恢复原页、选区和阅读位置。当前章节用蓝边、浅蓝底和「正在阅读」文字标明。
- **看能力。** 卡片右下角的能力入口单独预留至少 44 像素高的区域。按节或全单元进入时清除上次的状态筛选。同一版本的能力可能出现在多节，单元按能力标识与版本去重，共 30 项。目录不显示掌握情况，继续收起「知识汇总」入口。
- **屏幕适配。** 目录按材料区的实际宽度排版。默认电脑和横屏平板单列，竖屏平板及[宽屏最大化](../../../../../output/playwright/m1-student-room-v05/directory-full-1366.png)两列。窄栏或长标题允许换行。内容超高时只滚动章节列表，单元操作留在列表上方。

### 2.2 能力卡

保留章节和状态筛选。每张卡直接展示能力名称、整体状态、简短要求、教材出处和已启用的评价方面。保留有依据的掌握概率和状态标记，「未评价」和「暂无法判断」均不填 0%。完整要求与评价依据由学习档案提供。

| 学生当前选择 | 常规操作 | 该方面到期时 |
| --- | --- | --- |
| 整项能力 | 引用、讲一讲、练一练、测一测 | 整项操作不变 |
| 独立 | 练一练、测一测 | 练一练、复测 |
| 理解 | 讲一讲、练一练、测一测 | 讲一讲、练一练、复测 |
| 迁移 | 练一练、测一测 | 练一练、复测 |

- **选择范围。** 选中方面以蓝框和浅蓝底突出。一次只选一个方面，选中时不展开说明。按钮等宽排列，操作栏和卡片等高切换。再点同一方面或点卡片非操作区域恢复整项。教材出处和操作按钮各自响应，不触发选中范围切换。
- **保持与复测。** 保持没有独立按钮和概率。只有具体方面到期才在该方面标「待复测」，选中后以「复测」替换「测一测」。样例中同一能力的迁移概率均为 75%，在「针对性检测 · 迁移」中尚未到期，在「独立 · 到期复测」中切到第三节则可见迁移到期。提醒取决于复测安排，不能从待加强或低概率直接推断。
- **学习请求。** 引用只附上对象。讲解、练习、检测和复测先填入提问。选择本身不会发送消息、替换草稿或启动检测。整项检测由老师选方面，指定方面时严格限于该方面，缺题重试也保留范围。发送后先核对能力、方面、题量和评价用途，确认才开测。检测时只可作答，提交后返回对话，中断只保留已提交的作答。

**未评价时的展示。** 先看该能力启用了哪些方面，再逐项读取评价结果。尚未得到结果的方面也可选中、练习和检测。没有启用的方面不占位。样板按第一单元能力配置的「不适用」标记确定范围，不能从已有的概率条数反推。保持仍只在对应方面到期时提示复测。

### 2.3 随堂练习与讲评

- **发题。** 小鹿老师的头像、名字、时间、可选引导语和题卡组成一条发言。相邻独立消息之间留 20 CSS 像素，同一人连续发言也一样。单问题的数学符号和提交在同一行。多小问按题目原有结构分开作答，整题提交。
- **等待。** 提问和作答可各自保留。交题后，学生的原答留在原题。等待讲评或提交结果不确定时，系统在对话末尾提示状态。核对结果不重复交卷。
- **讲评。** 小鹿老师另发一条消息，按小问说明结果或提供可对照的参考解法。每条讲评都能回到对应题目。即使学生在答题期间提问，或后来做了另一题，原题、原答与解法也保持一一对应。随堂练习和每日挑战都不计入能力评价。

### 2.4 其他交互

- **错题卡。** 按题名、内容和题型查找，卡片中保留必要的配图。点题面或「看原题」放大教材原图。练一练给同构题，重做沿用原题，均不计能力评价。每次提问只附一处引用，替换已有文字或引用须明确选择。未提交的练习和提问分别保留。
- **教学对话。** 移除标题栏的学习进度、稍后继续、结束。学生通过自然语言问进度、表达暂停或结束。按上下文出现 0–3 条快捷回复，点击只填入文字。已有草稿时收起，不代替学生发送。教师引用由学生主动打开，迟到回复不抢走阅读位置。
- **双面板。** 电脑与横屏平板左右对照，材料默认占 42%，可拖动或用方向键调整至 38%–47%。竖屏平板上材料、下对话。材料可收起、最大化和还原，键盘占位时优先保留当前输入。检测时宽屏左题干右作答，竖屏上题干下作答。

## 3. 场景覆盖

| 场景组 | 工具条中的 31 个样例 | 主要核对项 |
| --- | --- | --- |
| 能力与检测（7） | 未评价选择方面、能力项、针对性检测、暂时缺题、独立到期复测、评价依据不足、尚未评价 | 整体与分项、指定和代选、取消、重试、复测、中断、回看 |
| 进入与讲解（7） | 对照讲解、新空间、长对话、自然交流、长算式、临时补讲、已结束 | 图示切换、确认学习、快捷回复、补讲返回、只读回看 |
| 查阅与引用（7） | 教材目录、草稿、错题本、已有草稿、教师引用、章节材料、教材读取失败 | 续读、分节、选区、筛选、重做、原图、草稿保护、数据表降级 |
| 练习与讲评（6） | 教师发题、身高题、混合作答、每日挑战、没有合适的练习、作答未知 | 消息间距、分问输入、漏答、讲评、续做、核对原作答 |
| 消息恢复（4） | 迟到回复、消息未知且已接收、消息未知且未接收、断网 | 恢复原请求，确定未收才重发，重连不代发 |

## 4. 浏览器验证

### 4.1 教材目录对照与验证

| 浏览器视口 | 调整前 | 章节卡片 | 继续阅读 | 第二节首页 | 第二节能力 | 翻至复习页 |
| --- | --- | --- | --- | --- | --- | --- |
| 电脑 1366 × 768 | [原目录](../../../../../output/playwright/m1-student-room-v05/old-book-1366.png) | [新目录](../../../../../output/playwright/m1-student-room-v05/directory-1366.png) | [第 3 页](../../../../../output/playwright/m1-student-room-v05/resume-1366.png) | [第 4 页](../../../../../output/playwright/m1-student-room-v05/chapter-start-1366.png) | [14 项](../../../../../output/playwright/m1-student-room-v05/chapter-skills-1366.png) | [第 10 页](../../../../../output/playwright/m1-student-room-v05/reading-last-1366.png) |
| 平板横屏 1024 × 768 | [原目录](../../../../../output/playwright/m1-student-room-v05/old-book-1024.png) | [新目录](../../../../../output/playwright/m1-student-room-v05/directory-1024.png) | [第 3 页](../../../../../output/playwright/m1-student-room-v05/resume-1024.png) | [第 4 页](../../../../../output/playwright/m1-student-room-v05/chapter-start-1024.png) | [14 项](../../../../../output/playwright/m1-student-room-v05/chapter-skills-1024.png) | [第 10 页](../../../../../output/playwright/m1-student-room-v05/reading-last-1024.png) |
| 平板竖屏 768 × 1024 | [原目录](../../../../../output/playwright/m1-student-room-v05/old-book-768.png) | [新目录](../../../../../output/playwright/m1-student-room-v05/directory-768.png) | [第 3 页](../../../../../output/playwright/m1-student-room-v05/resume-768.png) | [第 4 页](../../../../../output/playwright/m1-student-room-v05/chapter-start-768.png) | [14 项](../../../../../output/playwright/m1-student-room-v05/chapter-skills-768.png) | [第 10 页](../../../../../output/playwright/m1-student-room-v05/reading-last-768.png) |

- [评审工具条打开时的实测](../../../../../output/playwright/m1-student-room-v05/bench.json)另查了[电脑](../../../../../output/playwright/m1-student-room-v05/bench-1366.png)、[横屏](../../../../../output/playwright/m1-student-room-v05/bench-1024.png)和[竖屏](../../../../../output/playwright/m1-student-room-v05/bench-768.png)。这三种尺寸下，四节在默认目录中均完整可见。1280 × 720 的窗口保留工具条时，可在目录内向下滚动查看第四节的底行。
- [分节使用记录](../../../../../output/playwright/m1-student-room-v05/book-flows.json)核对三种尺寸下的首页、原图比例、原页选区、放大后的阅读位置、章节与整单元筛选、跨节出处、键盘操作、消息草稿、未提交作答和只读回看。
- [56 组布局检查](../../../../../output/playwright/m1-student-room-v05/book-layouts.json)覆盖常规、窄栏和最大化。初稿中，平板上点简介右下角可能进入能力列表。给能力入口留出独立底行后，重新核对简介边缘、按钮边缘和实际命中对象。另用[长标题与长简介](../../../../../output/playwright/m1-student-room-v05/book-text.json)验证换行及上下滚动。
- [触控与旋转](../../../../../output/playwright/m1-student-room-v05/touch.json)分别从两种方向进入。点缩略图进第 2 页，选第二节查看 14 项能力。再从第三节翻到第 8 页，旋转后查阅全部能力，继续阅读仍回第 8 页。

### 4.2 随堂练习与能力卡回归

| 浏览器视口 | 发题 | 提交后 | 分问讲评 | 未评价能力 | 选中理解 |
| --- | --- | --- | --- | --- | --- |
| 电脑 1366 × 768 | [练习发言](../../../../../output/playwright/m1-student-room-v05/question-1366.png) | [解法与回看](../../../../../output/playwright/m1-student-room-v05/feedback-1366.png) | [身高题](../../../../../output/playwright/m1-student-room-v05/two-parts-1366.png) | [未评价](../../../../../output/playwright/m1-student-room-v05/unrated-1366.png) | [所选方面](../../../../../output/playwright/m1-student-room-v05/unrated-understand-1366.png) |
| 平板横屏 1024 × 768 | [练习发言](../../../../../output/playwright/m1-student-room-v05/question-1024.png) | [解法与回看](../../../../../output/playwright/m1-student-room-v05/feedback-1024.png) | [身高题](../../../../../output/playwright/m1-student-room-v05/two-parts-1024.png) | [未评价](../../../../../output/playwright/m1-student-room-v05/unrated-1024.png) | [所选方面](../../../../../output/playwright/m1-student-room-v05/unrated-understand-1024.png) |
| 平板竖屏 768 × 1024 | [练习发言](../../../../../output/playwright/m1-student-room-v05/question-768.png) | [解法与回看](../../../../../output/playwright/m1-student-room-v05/feedback-768.png) | [身高题](../../../../../output/playwright/m1-student-room-v05/two-parts-768.png) | [未评价](../../../../../output/playwright/m1-student-room-v05/unrated-768.png) | [所选方面](../../../../../output/playwright/m1-student-room-v05/unrated-understand-768.png) |

- [v0.3 问题复现](../../../../../output/playwright/m1-student-room-v04/before.json)中，练习没有教师署名，前后间距均为 0。默认空间 18 项未评价能力都只显示独立。
- [消息与分项实测](../../../../../output/playwright/m1-student-room-v05/messages.json)按渲染边界读取每处间距。练习发言上下分别为 20 像素，等待、讲评、插入追问、连续练习和长对话也按同一间距排列。默认空间 18 项未评价能力共显示 54 个方面。切换至全新空间后，30 项能力共显示 83 个方面。两组均逐项与样例配置核对。[查看练习前后的对话](../../../../../output/playwright/m1-student-room-v05/practice-both-sides.png)。

### 4.3 其他回归验证

| 浏览器视口 | 整项 | 独立 | 理解 | 迁移 | 复测入口 | 确认题单 | 提交返回 | 对照 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 电脑 1366 × 768 | [整项](../../../../../output/playwright/m1-student-room-v05/skills-1366.png) | [独立](../../../../../output/playwright/m1-student-room-v05/independent-1366.png) | [理解](../../../../../output/playwright/m1-student-room-v05/understand-1366.png) | [迁移](../../../../../output/playwright/m1-student-room-v05/transfer-1366.png) | [待复测](../../../../../output/playwright/m1-student-room-v05/due-selected-1366.png) | [确认](../../../../../output/playwright/m1-student-room-v05/due-confirm-1366.png) | [复测后](../../../../../output/playwright/m1-student-room-v05/due-done-1366.png) | [迁移到期](../../../../../output/playwright/m1-student-room-v05/transfer-due-1366.png) |
| 平板横屏 1024 × 768 | [整项](../../../../../output/playwright/m1-student-room-v05/skills-1024.png) | [独立](../../../../../output/playwright/m1-student-room-v05/independent-1024.png) | [理解](../../../../../output/playwright/m1-student-room-v05/understand-1024.png) | [迁移](../../../../../output/playwright/m1-student-room-v05/transfer-1024.png) | [待复测](../../../../../output/playwright/m1-student-room-v05/due-selected-1024.png) | [确认](../../../../../output/playwright/m1-student-room-v05/due-confirm-1024.png) | [复测后](../../../../../output/playwright/m1-student-room-v05/due-done-1024.png) | [迁移到期](../../../../../output/playwright/m1-student-room-v05/transfer-due-1024.png) |
| 平板竖屏 768 × 1024 | [整项](../../../../../output/playwright/m1-student-room-v05/skills-768.png) | [独立](../../../../../output/playwright/m1-student-room-v05/independent-768.png) | [理解](../../../../../output/playwright/m1-student-room-v05/understand-768.png) | [迁移](../../../../../output/playwright/m1-student-room-v05/transfer-768.png) | [待复测](../../../../../output/playwright/m1-student-room-v05/due-selected-768.png) | [确认](../../../../../output/playwright/m1-student-room-v05/due-confirm-768.png) | [复测后](../../../../../output/playwright/m1-student-room-v05/due-done-768.png) | [迁移到期](../../../../../output/playwright/m1-student-room-v05/transfer-due-768.png) |

- [范围与复测走查](../../../../../output/playwright/m1-student-room-v05/scope.json)覆盖整项与三个方面、点卡片恢复、再次点击取消、键盘选择、原文与引用保护、跨卡切换、不同到期状态。取消、跳过或中断不消除提醒。样板模拟完成复测后刷新，只移除本次已作答方面的提醒。
- [布局记录](../../../../../output/playwright/m1-student-room-v05/layouts.json)覆盖 31 × 3 个初始画面。所查容器无横向溢出，所查可见业务按钮不小于 44 × 44 CSS 像素。[能力与分项核对](../../../../../output/playwright/m1-student-room-v05/aspect-matrix.json)覆盖 30 项能力、83 个可检测方面（独立 30、理解 25、迁移 28），逐项检查按钮组合、宽度、卡片高度、选中状态和恢复整项，另查 959 和 960 像素断点、材料栏的最小和最大宽度。
- [卡片及检测](../../../../../output/playwright/m1-student-room-v05/cards.json)核对整项达标但迁移待加强、未启用、未评价、暂无法判断、到期复测、原范围重试、讲解、练习、重做、交卷与中断。[查阅与引用](../../../../../output/playwright/m1-student-room-v05/reading.json)、[对话与练习](../../../../../output/playwright/m1-student-room-v05/lesson.json)、[跨页返回](../../../../../output/playwright/m1-student-room-v05/return.json)核对跨节去重、选区恢复、中文选词回车、自然语言、补讲、漏答和消息恢复。
- [触控与旋转](../../../../../output/playwright/m1-student-room-v05/touch.json)核对触摸选择和取消、未评价能力的理解练习、旋转后提交与回看、选中理解后旋转、框选、改变屏幕方向、材料切换、独立作答、检测提交和长对话返回。缩小可用高度模拟键盘，[横屏](../../../../../output/playwright/m1-student-room-v05/keyboard-1024.png)和[竖屏](../../../../../output/playwright/m1-student-room-v05/keyboard-768.png)下仍能输入和发送。
- 单文件在浏览器断网时可打开，内嵌第一单元第 2–10 页原图。已核对三张错题原图、评审工具、重置、纯预览与工作区入口。保留[复验脚本](../../../../../output/playwright/m1-student-room-v05/verify.cjs)和[v0.4 离线样板](../../../../../output/playwright/m1-student-room-v04/DeerMind-Student-Room-v0.4.html)、[v0.3 离线样板](../../../../../output/playwright/m1-student-room-v03/DeerMind-Student-Room-v0.3.html)、[v0.2 离线样板](../../../../../output/playwright/m1-student-room-v02/DeerMind-Student-Room-v0.2.html)、[v0.1 离线样板](../../../../../output/playwright/m1-student-room/DeerMind-Student-Room-v0.1.html)。

## 5. 评审边界

本次评审聚焦学习室。教学回复、材料关联、掌握概率、题单与网络状态均由本地样例驱动。检测演示从卡片发起到提交回看的路径，未接入真实模型、判题或掌握概率更新，完整检测流程见 [S35 正式检测作答样板](Stage2_Student_Detection.md)。其他菜单只演示与学习室关联的入口和返回。Chrome 与 Playwright 模拟屏幕尺寸、触控、旋转、中文选词和键盘占位，尚未用实体平板或六年级学生实测。正式代码未改动。

## 修订记录

| 版本 | 日期 | 变更 |
| --- | --- | --- |
| v0.1 | 2026-12-28 | 建立学习室交互样板，记录 21 个学习场景、三种尺寸和验证边界。 |
| v0.2 | 2026-12-29 | 按六年级目标更新能力与错题卡片、评价方面、掌握概率、针对性检测和自然语言对话，补齐三尺寸记录。 |
| v0.3 | 2026-12-29 | 取消能力卡展开和保持栏，按所选范围切换操作，到期只标原方面，更新复测和三尺寸验证记录。 |
| v0.4 | 2026-12-29 | 修正未评价方面，统一发言间距。随堂练习由教师发出，原题保留只读作答，讲评可回看原题。新增两条评审路径及三尺寸验证记录。 |
| v0.5 | 2026-12-29 | 启用教材目录卡片，区分从头读本节和继续原页。补齐第一单元四节及能力关联、三尺寸对照和位置恢复验证。 |
| v0.6 | 2026-12-29 | 用户通过 v0.5 样板，明确保留教材目录现有入口。正式检测流程由 S35 单独评审。 |
| v0.7 | 2026-12-30 | 更新跨批样板入口与复验范围，保留原逐页基线。 |
