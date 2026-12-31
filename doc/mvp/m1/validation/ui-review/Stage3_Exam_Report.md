# M1 阶段 3 · 正式检测讲评与回看

> **版本**　v0.2<br>
> **文档性质**　学生端第六批 S38 逐页评审，联查 F17、F18、F20 的检测结果与回看路径<br>
> **状态**　第六批样板已通过评审。未修改正式代码<br>
> **上游依据与基线**　[页面和流程清单](Inventory.md#student) · [学生端规范](Student_UI_Standard.md#recovery) · [跨页返回](Stage1_Global_Review.md#student-return) · [检测作答](Stage2_Student_Detection.md) · [到期复测](Stage3_Retest_Evidence.md) · [评审规范](Review_Standard.md)<br>
> **维护责任**　Codex 核对正式实现、样板与验证结果，用户确认设计<br>
> **评审记录**　2026-12-30 核对提交数、分问反馈、迟到结果与不同入口的返回位置<br>
> **写作规范**　[设计文档规范 v1.1](../../../../top/DeerMind_Design_Document_Standard_v1.1.md)<br>
> **更新日期**　2026-12-30<br>
> **修订说明**　首次记录 S38 的正式页面差异、复验步骤和验证边界。

---

先打开[五题讲评](student-exam/index.html?scene=report)。学生提交了 3 题，跳过 1 题，另有 1 题系统未测。第 1 题的第 2 问留空，第 3 问照片里的算式看不清。第 2 题第一问选错，第二问选对。**只有第 2 题有明确错答。** 点第 1 题的「第 3 问」放大照片，再点「下一题」，可以对照自己的选择看懂哪一步需要调整。

## 1. S38 正式页面核对

| 编号与优先级 | 实现依据和实际影响 | 本批样板和后续核验 |
| --- | --- | --- |
| S38-01 · P2　讲评不便对照原答，追问固定在推荐题 | [讲评行](../../../../../src/m1/clients/src/student/features/conversation/DetectionReport.vue#L116)展开后读得到分问反馈。原答在[对话题卡](../../../../../src/m1/clients/src/student/layouts/LearningWorkspace.vue#L1514)中。打开其他行不会改变[默认推荐题](../../../../../src/m1/clients/src/student/features/conversation/DetectionReport.vue#L86)，[讲解按钮](../../../../../src/m1/clients/src/student/features/conversation/DetectionReport.vue#L131)仍指向推荐题。此例中，即使正展开第 1 题，快捷按钮仍会问第 2 题 | 总览在同题不同结果旁写明小问或空位序号。详情把题面、只读原答和反馈放在一起，题内可定位到具体一问。只有已提交题在本次讲评中能点「讲讲第 N 题」，随当前题变化。记录和错题回看只读 |
| S38-02 · P2　完成通知依赖文案，提前中断缺少同等的核对入口 | [报告入口](../../../../../src/m1/clients/src/student/layouts/LearningWorkspace.vue#L1502)要求特定的完成提示开头。[已交数](../../../../../src/m1/clients/src/student/features/conversation/DetectionReport.vue#L97)依据反馈行排除跳过和系统未测。五题样本计数正确。中断记录、未核实的提交不能照搬这条推算规则 | 按收到回执的题数统计。提前结束单列中断未测和未开始的范围，未能确认收到的另列待核对。学习记录回读同一份结果。实施时须对照题单和提交记录逐题核数 |
| S38-03 · P2　讲评与掌握情况之间缺少题目对应的入口 | [正式讲评](../../../../../src/m1/clients/src/student/features/conversation/DetectionReport.vue#L119)提醒去掌握情况查看评价，学生还要自行查找能力。先拿到讲评时，难以判断这次评价是否完成 | 报告列实际检测方面，逐题打开相关能力和要求。有可信的档案结果再展示概率。等待讲评和等待能力评价可分别查看，评价未完成不提前给出新概率。复测可从总览直接查看掌握情况 |
| S38-04 · 沿用已确认的返回约定 | 从错题看原检测时，原页面的[返回错题本](../../../../../src/m1/clients/src/student/layouts/LearningWorkspace.vue#L1373)和[回到当前学习](../../../../../src/m1/clients/src/student/layouts/LearningWorkspace.vue#L1432)可能并列。详见[阶段 1](Stage1_Global_Review.md#student-return) | 错题回看定位当时出示的题，唯一回退为「返回原题」。从学习记录进入则经讲评返回该记录。普通检测可返回首页或学习室。历史回看不接续检测 |

**保留原题更新方式。** [正式实现](../../../../../src/m1/clients/src/student/layouts/LearningWorkspace.vue#L278)按原消息更新检测题卡，[分问反馈](../../../../../src/m1/clients/src/student/features/conversation/DetectionReport.vue#L45)按小问标识匹配。[题卡数量不符](../../../../../src/m1/clients/src/student/features/conversation/DetectionReport.vue#L35)时不强行配对。后续仍须核对历史分页不完整、原题版不可读、旧结果在另一场检测期间到达等情形。

## 2. 可复验路径

| 场景 | 操作与预期 |
| --- | --- |
| F17 · [多种结果](student-exam/index.html?scene=report) | 先看第 1 题三问，放大照片后关闭。点「讲讲第 1 题」，返回后换到第 2 题，再看讲解与「查看对应能力」。应为等值算式的独立作答。第 3 题已跳过。第 4 题系统未测，不出现题面或解法。第 5 题可看判断和理由，只有一条反馈 |
| F17 · [讲评迟到](student-exam/index.html?scene=delayed) | 打开第 1 题，模拟断网再恢复。点「继续讲评」只补第 1 问，第 2 问仍未作答，第 3 问仍证据不足。返回总览并刷新，第 5 题仍在等讲评。点「查看进度」拿到该题讲评，能力评价仍在处理。再查才更新评价，已交数和错题数量不变 |
| F17 · [判断与理由](student-exam/index.html?scene=mixed) | 改选「正确」，留空理由，确认仍然提交。判断已明确有误，理由未答，只收录一题。参见[第 5 题反馈](../../../../../output/playwright/m1-student-exam-v01/report-mixed-768.png)。反向试[从学习室测理解](student-exam/index.html?scene=target)，选「错误」后不写理由，只标证据不足。详见[收录依据](../../design/interaction/Mistake_Notebook.md#L46) |
| F18 · [已交后中断](student-exam/index.html?scene=stopped) · [学习记录](student-exam/index.html?scene=record) | 首题已交可查看，第二题中断未交，后三题未开始。点「查看学习记录」再回看，不能续答、追问或查看丢弃的草稿。另验[首题中断](student-exam/index.html?scene=firstStop)、[全部跳过](student-exam/index.html?scene=skipped)、[末题跳过](student-exam/index.html?scene=last)、[末题缺题](student-exam/index.html?scene=lastMiss)与[回执未核实](student-exam/index.html?scene=invalid) |
| F20 · [只复测独立](student-exam/index.html?scene=due) | 填 4、0、5/12，提交后查掌握情况。独立为 98%，理解和迁移仍是 96%、97%。把第一空改填 3 时独立为 72%。跳过时仍为 89% 并保留提醒。保持只提示复测需要，三个分支返回首页核对。数值沿用[第四批示例](Stage3_Retest_Evidence.md) |
| 返回原题 · [错题回看](student-exam/index.html?scene=mistake) | 单独回看第 2 题，能核对原选项和教师反馈。点「返回原题」，错题详情只显示题面。再次打开原检测仍是同一道题。[错题原检测画面](../../../../../output/playwright/m1-student-exam-v01/report-mistake-768.png)只联查 F24 的返回片段 |

## 3. 验证记录与边界

正式页面使用现有 Vue 组件和样例数据[本地渲染](../../../../../output/playwright/m1-student-exam-v01/before/bundle.cjs)。两版均为五题、三题已交。正式页默认展开第 2 题，样板默认显示总览。第 1 题第 3 问原页面使用不完整的文字，样板改用难辨认的照片。两者用来核对同一类证据缺口。正式页可见的「部分正确」可能同时包含做对、做错或漏答，须回看各问结论才能判断收录依据。

| 设备与操作 | 正式组件 | 源页 / 离线版通过项 | 样板截图 |
| --- | --- | --- | --- |
| 1366 × 768，鼠标与键盘 | [讲评](../../../../../output/playwright/m1-student-exam-v01/before/S38-1366.png) | 63 / 63 | [总览](../../../../../output/playwright/m1-student-exam-v01/report-overview-1366.png) · [照片和证据不足](../../../../../output/playwright/m1-student-exam-v01/report-photo-1366.png) · [第 1 题讲解](../../../../../output/playwright/m1-student-exam-v01/report-teach1-1366.png) |
| 1024 × 768，横屏触控 | [讲评](../../../../../output/playwright/m1-student-exam-v01/before/S38-1024.png) | 66 / 66 | [迟到结果](../../../../../output/playwright/m1-student-exam-v01/report-resume-1024.png) · [等待能力评价](../../../../../output/playwright/m1-student-exam-v01/report-updating-1024.png) · [复测详情](../../../../../output/playwright/m1-student-exam-v01/report-due-1024.png) |
| 768 × 1024，竖屏触控 | [讲评](../../../../../output/playwright/m1-student-exam-v01/before/S38-768.png) | 66 / 66 | [第 2 题原答](../../../../../output/playwright/m1-student-exam-v01/report-second-768.png) · [第 2 题讲解](../../../../../output/playwright/m1-student-exam-v01/report-teach2-768.png) · [中断记录回看](../../../../../output/playwright/m1-student-exam-v01/report-record-768.png) · [错题回看](../../../../../output/playwright/m1-student-exam-v01/report-mistake-768.png) |

[复验脚本](../../../../../output/playwright/m1-student-exam-v01/report.cjs)使用 Chrome 159.0.8154.108，缩放 100%。[源页记录](../../../../../output/playwright/m1-student-exam-v01/report-source.json)和[离线记录](../../../../../output/playwright/m1-student-exam-v01/report.json)各 195 项断言，含三屏重复操作。检查了触控滑动、旋转、键盘焦点、关闭弹层、返回来源、提交数及按钮热区。并行检查曾出现一次竖屏末题页面载入超过 4 秒，复验改为逐屏运行，单步超时上限 15 秒。两版均无页面脚本错误和外部网络请求。两版分别写入记录，截图由后一次复验更新。复验时在 `output/playwright/m1-student-exam-v01` 的 Playwright 环境运行 `node report.cjs` 和 `node report.cjs DeerMind-Student-Exam-v0.1.html`。

**范围限制。** 客观项在本页比对样例，开放作答仅预设原答有配套讲评，其他内容等待老师查看。讲解、能力详情、错题本和学习记录只演示本题关联片段，图示概率来自样例。查看进度时模拟读到既有更新。讲解使用当前题对应的预设方法，未发出对话消息。未接入教师、评价或错题服务，未验证真实收录、重复回执去重、跨设备同步和实体平板操作。正式验收仍需按原提交、原题版、原能力和评价方面回读实际记录。

## 修订记录

| 日期 | 版本 | 记录 |
| --- | --- | --- |
| 2026-12-30 | v0.1 | 新增 S38 逐页核对、F17、F18、F20 回看路径和三屏复验记录 |
| 2026-12-30 | v0.2 | 登记第六批评审通过。 |
