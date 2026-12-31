# M1 阶段 3 · 学习目标、掌握情况与能力详情

> **版本**　v0.2<br>
> **文档性质**　学生端第二批 S07–S09 逐页评审及 F04 验证依据<br>
> **状态**　已随第二批通过设计评审。正式联验待实施<br>
> **上游依据与基线**　[页面和流程清单](Inventory.md#student) · [掌握情况决策](Stage1_Global_Review.md#archive-mastery) · [学生端规范](Student_UI_Standard.md#patterns) · [评审规范](Review_Standard.md)<br>
> **维护责任**　Codex 核实证据与样板，用户确认方案<br>
> **评审记录**　2026-12-30 核对第一单元首页与档案联动，保留需要真实业务数据验证的边界。第二批已通过，见[整体复查](Stage3_Student_Consistency.md)<br>
> **写作规范**　[设计文档规范 v1.1](../../../../top/DeerMind_Design_Document_Standard_v1.1.md)<br>
> **更新日期**　2026-12-30<br>
> **修订说明**　同步已通过的批次状态，保留原样板和验证依据。

---

**优先看同一项能力在不同页面里的位置。** 在[学习目标](student-archive/index.html?scene=goals)里，「用乘倒数法计算分数除法」在第一节和第二节都应该找得到。再到[迁移待加强](student-archive/index.html?scene=aspects)，「已知部分量和分率求整体」整体已达标，迁移仍可练习。两种情况下，学生点开的是同一空间里该能力的唯一详情。

## 1. S07 学习目标

**M01 · P2，跨节能力在后一个章节里消失。** 取[当前组件的隔离样本](../../../../../output/playwright/m1-student-archive-v01/before/README.md)，按顺序查看四节。30 项能力有 32 条章节关联，分别应有 7、14、6、5 项。实际看到 7、13、6、4 项。单元总数依然是 30。仅检查单元总数发现不了这个偏差。

[教材组件合并方法与出处](../../../../../src/m1/clients/src/student/components/BookReader.vue#L229)时按能力编号和版本合并，保留首行章节。随后[档案入口](../../../../../src/m1/clients/src/student/layouts/LearningWorkspace.vue#L1314)接收汇总列表，[目标页](../../../../../src/m1/clients/src/student/components/StudentLearning.vue#L79)再按单个章节分组。第二节漏掉「用乘倒数法计算分数除法」，复习漏掉「比较商与被除数的大小」。这是给定输入的可重复现象，不能据此推算真实教材重复项的数量。

**调整与复验。** 沿用已确认的[同一套章节关联](Stage1_Global_Review.md#d1)。在每个章节内按能力身份计一次，单元合计再按身份计一次。同一小节的两个出处不重复列项。先展开前两节，分别打开乘倒数法，名称、要求、状态、出处和依据应相同。点首页「看看有哪些」只列 18 项未评价能力，清除筛选后恢复 30 项。没有评价也能查看能力要求。对照[原目标页](../../../../../output/playwright/m1-student-archive-v01/before/S07-768.png)与[样板目标页](../../../../../output/playwright/m1-student-archive-v01/mastery-goals-768.png)。

**M02 · P2，读不到材料与确实没有结果应分开。** [当前入口](../../../../../src/m1/clients/src/student/layouts/LearningWorkspace.vue#L1310)需要教材对象才能展示目标。分别核对[教材读不到](student-archive/index.html?scene=bookError)、[目标读不到](student-archive/index.html?scene=goalError)和[已学习但未评价](student-archive/index.html?scene=notYet)。前两种说明失败环节并给重试。最后一种可以去目标看能力，不能要求学生反复刷新。

## 2. S08 掌握情况

**M03 · P2，首页和档案各自生成统计。** [首页](../../../../../src/m1/clients/src/student/components/StudentHome.vue#L41)从目标项读取评价，[档案](../../../../../src/m1/clients/src/student/components/StudentLearning.vue#L39)先把教材任务匹配到采用的目标项，再按[现有状态列表](../../../../../src/m1/clients/src/student/components/StudentLearning.vue#L92)筛选。实际有两处组装逻辑。当前样本整体同为 12 项已评价，不能因此断言两处现有数字必然冲突。后续实施应统一前端计算，保留[版本和评价修订匹配](../../../../../src/m1/clients/src/student/features/book/taskProgress.ts#L21)，不在界面重算业务判据。

**M04 · P2，已知整体状态时仍难找到薄弱方面。** 在[现有界面](../../../../../output/playwright/m1-student-archive-v01/before/S08-1366.png)按整体状态筛选，可以查 3 项待加强，却无法按迁移结果筛选。样板上方提供整体、章节和评价方面 3 个视图，下方始终只有一份结果列表。与 7 天前的数量变化嵌在整体视图。数据缺失就省略变化量。状态均有文字，不用颜色传达唯一信息。

| 可复查操作 | 样板预期与反例 |
| --- | --- |
| [整体](student-archive/index.html?scene=mastery) → 待加强 | 12 项已评价中，8 项已达标、3 项待加强、1 项暂无法判断。与 7 天前相比分别显示已评价 +2、已达标 +3、待加强 −1、暂无法判断持平。18 项未评价不进入分布条 |
| [按章节](student-archive/index.html?scene=sections) → 第一节待加强 → 按评价方面 → 迁移待加强 | 两次都是 2 项，但「说明分数除以整数的意义」被「已知部分量和分率求整体」替换。后者只在第三节，整体已达标。校验两项的身份才能发现筛选叠加错误 |
| 从迁移待加强切到错题本，再由菜单回档案 | 保留原筛选与位置，突出迁移列。关闭详情后仍是这 2 项。再从首页点整体待加强时替换成原来的 3 项，清除后恢复 12 项。统计区不跟着减少 |
| [按评价方面](student-archive/index.html?scene=aspects) → [建议复测](student-archive/index.html?scene=dueMany) | 迁移只含该方面已评价的 7 项，5 项达标、2 项待加强。复测样例有 3 个到期方面，涉及 2 项能力，因此只列 2 项。保持只提示复测需要 |
| [无匹配](student-archive/index.html?scene=maEmpty)、[暂无可比历史](student-archive/index.html?scene=noPast)、[读取失败](student-archive/index.html?scene=maError) | 依次提供清除条件、省略变化量、重新读取。三种情况不会把未评价写成待加强 |
| [评价未完成](student-archive/index.html?scene=maStale)、[仍在计算](student-archive/index.html?scene=maPending) | 保留原有 12 项。前者模拟重查后未新增结论，后者更新为 13 项，返回首页核对已评价数量同步。不给学生重复作答的提示 |

## 3. S09 能力详情

**M05 · P2，保留来源与选定方面。** [原能力详情](../../../../../src/m1/clients/src/student/components/StudentLearning.vue#L229)保留了教材、要求、知识、综合掌握度、各方面、评价依据和复测说明。[原讲解和检测](../../../../../src/m1/clients/src/student/components/StudentLearning.vue#L292)用能力名发起，无法带上所选方面。[共用详情样板](student-archive/index.html?scene=ability)保留这些信息。默认整项，点一个启用的方面定向检测，再点恢复整项。返回要求如下。

- 两个章节各自能打开相应教材页。从作答或教材返回同一能力，再关闭回到来源列表和条件。回顾只读，不出现新作答。
- 「辨认乘倒数时的错误」有作答但暂无法判断，能看依据，不填虚构的概率。「说明分数除以整数的意义」的理解不适用、迁移未评价。后者可选，前者不能指定检测。综合值含估计时说明。
- [单条依据暂不可读](student-archive/index.html?scene=maMiss)时其他方面仍可看。重试恢复指定记录。[准备题单](student-archive/index.html?scene=maBusy)时避免重复触发。未到期可测一测，到期方面显示复测。开始前保留题单确认。
- 原先横屏滚到最后一项再开详情，转为竖屏后滚动距离变短，转回横屏关闭详情会看不到原行。样板保留触发项和相对位置，三屏复验恢复。

## 4. 证据与范围

[组件截图与输入](../../../../../output/playwright/m1-student-archive-v01/before/README.md)和[样板数据](student-archive/mastery.js#L23)均为第一单元合成样例。章节关联来自[学习室目录](student-room/materials.js#L2)，分项记录沿用[学习室卡片](student-room/cards.js#L3)。本轮整体沿用 8、3、1。独立为 7、4、1，包含乘倒数法的 89% 待加强。与早期纯布局稿中独立的 8、3、1 有一项差异。复测时间、例题作答与估计值仅用于演示。正式业务必须采用服务端按版本提供的结果、是否到期与真实记录，不把样板中的数字写成规则。

[Playwright 检查脚本](../../../../../output/playwright/m1-student-archive-v01/mastery.cjs) · [运行结果](../../../../../output/playwright/m1-student-archive-v01/mastery.json)。Chrome 159，100% 缩放，电脑 1366 × 768、平板横屏 1024 × 768、竖屏 768 × 1024。17 个预设分别核对内容边界与控件，另走 F04 多步联动、关闭与返回、触控旋转、结果更新及失败重试。电脑 94 项、平板各 95 项，合计 284 项通过。断言包含跨尺寸重复检查。使用模拟触控及本地样板，正式范围、评价依据、真实账号隔离与设备实测仍需另验。

## 修订记录

| 版本 | 日期 | 内容 |
| --- | --- | --- |
| v0.1 | 2026-12-30 | 记录 S07–S09 实现核对、调整建议、三屏复验及验证边界。 |
| v0.2 | 2026-12-30 | 同步第二批设计评审通过状态。 |
