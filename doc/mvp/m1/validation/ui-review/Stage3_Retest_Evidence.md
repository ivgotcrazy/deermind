# M1 阶段 3 · 到期复测

> **版本**　v0.2<br>
> **文档性质**　学生端第四批 S23 逐页评审及 F20 单题复测的验证依据<br>
> **状态**　随第四批通过评审。未修改正式代码<br>
> **上游依据与基线**　[页面和流程清单](Inventory.md#student) · [复测展示决策](Stage1_Global_Review.md#retest) · [学生端规范](Student_UI_Standard.md#room-cards) · [评审规范](Review_Standard.md)<br>
> **维护责任**　Codex 核对正式实现与样板，用户确认设计<br>
> **评审记录**　2026-12-30 核对主动提醒、学生发起、跨日暂缓及单项结果回看<br>
> **写作规范**　[设计文档规范 v1.1](../../../../top/DeerMind_Design_Document_Standard_v1.1.md)<br>
> **更新日期**　2026-12-30<br>
> **修订说明**　首次记录 S23、F20 的样板、正式差异与联验边界。

---

**先看一个容易误解的地方。** 打开[两项到期](student-study/index.html?scene=retest)。首页提醒复测「用乘倒数法计算分数除法」，能力卡仍显示整体已达标。上次独立作答已达标，现在独立的估计值为 89%，理解和迁移分别为 96%、97%。三项平均值为 94%，整体仍达标。学生需要知道这次只测独立，暂缓也不会被算作答错。

## 1. S23 正式实现核对

| 编号与结论 | 依据和影响 | 本批样板与后续处理 |
| --- | --- | --- |
| S23-01 · P2　主动提醒位置与暂缓范围不一致 | [学习室提醒](../../../../../src/m1/clients/src/student/layouts/LearningWorkspace.vue#L1436)在特定交流状态下出现。[暂缓](../../../../../src/m1/clients/src/student/layouts/LearningWorkspace.vue#L201)在本机按单个请求号保存 24 小时。[准备题单](../../../../../src/m1/clients/src/student/layouts/LearningWorkspace.vue#L1047)后也会调用暂缓。当晚换设备可能重复看到，次晨用原设备仍可能被挡住 | 只在首页主动提醒。学生明确点「明天再说」时，依学习空间和自然日暂缓全部主动提醒。实施时由服务保存，换设备读取同一空间的最新状态。打开题单、中断和跳过均不等于选择暂缓 |
| S23-02 · P2　主动复测入口缺少明确的方面 | [能力详情](../../../../../src/m1/clients/src/student/components/StudentLearning.vue#L283)显示是否需要复测，底部只提供讲解和一般检测。[教材侧](../../../../../src/m1/clients/src/student/features/book/BookTaskDetail.vue#L241)能区分到期方面。仅靠通用「测一测」不能从操作上看出是否仍限于该方面 | 能力卡只在到期方面显示「复测」，先预填、由学生发送。档案详情从具体方面进入题单确认。缺题时保留该范围 |
| S23-03 · 待正式联验　中断后重新约题 | [建议生成](../../../../../src/m1/server/src/deermind/product/learning/course_spaces.py#L150)按空间、目标、方面和上次观测生成请求号。[请求受理](../../../../../src/m1/server/src/deermind/spaces/interaction/turn_requests.py#L236)复用已完成的同一请求。中断未产生新观测时，重新发起可能命中旧回执 | 保留网络重试和双击去重。区分同次重试与明确结束后的新请求。须用真实请求和题单标识验证，当前未证明正式系统会重放旧题单 |

沿用[服务端的到期条件及整体计算](../../../../../src/m1/server/src/deermind/spaces/evaluation/goal_calculation.py#L177)和[最早有效观测优先](../../../../../src/m1/server/src/deermind/product/learning/course_spaces.py#L125)。只有当上次有效观测已达标、当前估计低于门槛时，才可能需要复测。未评价或一直未达标不能单凭当前低值触发提醒。保持不单独给概率。

## 2. F20 建议走查顺序

| 入口 | 关键操作与预期结果 |
| --- | --- |
| [两项到期](student-study/index.html?scene=retest) | 最近有效观测分别是 10 天和 7 天前。只提醒最早的独立。22 时暂缓，点评审栏「换设备」。当晚不再提醒，进入学习室没有弹窗，卡片仍可主动复测。做完每日挑战不会消掉到期项。回首页点「到次日」，8 时仍到期则再显示 |
| [从迁移卡片发起](student-study/index.html?scene=rtCard) | 先选理解，应为测一测。改选迁移，点复测，查看预填再发送。题单只含迁移。完成后回卡片看结果，未复测的方面不变 |
| [从掌握情况发起](student-study/index.html?scene=rtArchive) | 点开「用乘倒数法计算分数除法」，复测独立。选第一项可看答对分支，第二项可看答错分支。提交前可改选，断网保留选择，重新连接不会代交。讲评后从「查看掌握情况」回到对应能力 |
| [只有一项到期](student-study/index.html?scene=rtLast) | 选一项，取消中断保留选择。确认中断后不能续答原题，再次发起需重新确认。跳过后不更新能力，最后一项有效完成后首页不再提醒 |
| [无到期项](student-study/index.html?scene=rtNone) · [次日已完成](student-study/index.html?scene=rtShift) | 前者不占提醒位置，仍可主动做普通检测。后者在模拟换设备后跨日，因这项已在别处完成，次晨不恢复旧提醒 |
| [暂时缺题](student-study/index.html?scene=rtNoPaper) · [已有题单](student-study/index.html?scene=rtExisting) · [确认前变化](student-study/index.html?scene=rtExpired) | 缺题重试不换方面。已有迁移题单时，先展示原范围，可以放弃再发起独立。确认前已在另一台设备完成时，旧题单不能开测 |

## 3. 证据及限制

[复验脚本](../../../../../output/playwright/m1-student-study-v01/retest.cjs)覆盖 9 个场景。Chrome 159.0.8154.108 中[源样板](../../../../../output/playwright/m1-student-study-v01/retest-source.json)和[离线单文件](../../../../../output/playwright/m1-student-study-v01/retest.json)各通过 142 项断言，均无页面脚本错误或外部网络请求。触控和旋转以浏览器模拟。下表为每版结果，包含三屏重复检查。

| 环境 | 断言通过 | 截图 |
| --- | ---: | --- |
| 电脑 1366 × 768，鼠标 | 46 | [两项到期](../../../../../output/playwright/m1-student-study-v01/retest-home-1366.png) · [确认范围](../../../../../output/playwright/m1-student-study-v01/retest-plan-1366.png) |
| 平板横屏 1024 × 768，触控 | 48 | [讲评](../../../../../output/playwright/m1-student-study-v01/retest-report-1024.png) · [掌握情况](../../../../../output/playwright/m1-student-study-v01/retest-details-1024.png) |
| 平板竖屏 768 × 1024，触控 | 48 | [迁移卡片与题单](../../../../../output/playwright/m1-student-study-v01/retest-card-768.png) · [专注作答](../../../../../output/playwright/m1-student-study-v01/retest-exam-768.png) |

在脚本目录使用已配置 Playwright 的 Node 环境运行 `node retest.cjs`。传入单文件路径可复验离线版。评审栏的时钟与换设备只模拟同一空间读取暂缓日期。脚本清掉当前界面的暂缓日期再读样例，并检查重现条件。未连真实设备或服务。

本批使用受控单选题和预设评价值，核对了准备、确认、作答、结果回看与提醒刷新。示例的概率不能作为真实评分算法或题目质量证据。正式检测全套题型、评价延迟与失败重算、跨端并发、刷新和关闭检测、错题收录仍需后续联验。

## 修订记录

| 版本 | 日期 | 变更 |
| --- | --- | --- |
| v0.1 | 2026-12-30 | 记录复测提醒、能力卡与档案主动发起、跨日及受控单题验证 |
| v0.2 | 2026-12-30 | 登记第四批评审通过。 |
