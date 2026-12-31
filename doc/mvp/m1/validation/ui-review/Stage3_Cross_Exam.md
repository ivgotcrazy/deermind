# M1 阶段 3 · 正式检测与错题本跨批复查

> **版本**　v0.1　·　2026-12-30　·　[阶段 3 整体复查](Stage3_Student_Consistency.md)　·　原复查留档<br>
> **范围**　S33–S48、F16–F19、F21–F27，联查首页、学习室、学习档案、到期复测与错题攻克。只复查本地样板。<br>
> **依据**　[流程清单](Inventory.md#student) · [跨页约定](Stage1_Global_Review.md#student-return) · [学生端规范](Student_UI_Standard.md#recovery) · [第六批讲评](Stage3_Exam_Report.md) · [第七批错题本](Stage3_Student_Notebook.md) · [评审规范](Review_Standard.md)

**整改前记录**　本文保留 v0.1 现场。最新判断、三屏证据及验证限制见[学生端整改复验](Stage3_Student_Consistency.md)。

## 1. 建议先统一三处交接

以下问题按 P2 记录。原样板保留不动。复查中可以使用页内「返回原题」、重新选择列表项、先完成练习再移出原题。正式联调若确认发生不可恢复的丢答，按 P1 阻断试用。

### 1.1 F24 · 从错题本看同一类历史记录，返回方式不同

- [第六批回看](student-exam/index.html?scene=mistake) 点「返回原题」，再打开原检测，按浏览器后退能回到题目。画面采用检测讲评布局，右上返回，分问标明「回答有误」「回答正确」，可查对应能力。
- [第七批详情](student-notebook/index.html?scene=detail) 点「查看原检测记录」，页内左上「返回原题」能回同一道题。浏览器后退却离开整个样板，三种视口都回到了提前放置的空白页。顶栏显示「学习档案」，反馈用「需要再想想」，没有对应能力入口。
- 两边用不同例题。这里比较的是同一路径的外框、判定用语和返回行为。建议统一沿用 S38 只读回看，显示当时题版、逐问原答和讲评。只保留「返回原题」一条回退路径。浏览器后退与页内返回一致，关最上层详情后才回到来源。能力入口仅在原记录有对应信息时显示。
- 对照 [第六批竖屏](../../../../../output/playwright/m1-student-cross-v01/exam/origin6-768.png) · [第七批竖屏](../../../../../output/playwright/m1-student-cross-v01/exam/origin7-768.png) · [第六批电脑](../../../../../output/playwright/m1-student-cross-v01/exam/origin6-1366.png) · [第七批电脑](../../../../../output/playwright/m1-student-cross-v01/exam/origin7-1366.png)。[第七批回看](student-notebook/notebook.js#L233)重绘本页，浏览器没有可退到的同题详情。此处只能确认样板差异。

### 1.2 F27 · 移出当前错题后，双栏显示了视野外的另一道题

[打开后续批次](student-notebook/index.html?scene=later)，查看原检测，返回，移出当前题。电脑和横屏平板左列仍停在「÷」和「正式检测」筛选末段，能看到 14、16、18 开头的题，右侧却出现首题 4 ÷ 2/3，且能直接重做或移出。两处同名「选择相等的算式」，很容易操作错题。[移出前](../../../../../output/playwright/m1-student-cross-v01/exam/before-remove-1024.png) · [移出后](../../../../../output/playwright/m1-student-cross-v01/exam/removed-1024.png)。

[移出处理](student-notebook/notebook.js#L323)清除当前题标识，[列表重绘](student-notebook/notebook.js#L200)随即选中第一题，滚动位置又被保留。建议移出后保留筛选和邻近位置，双栏右侧显示「请从左侧选择一道题」，竖屏显示列表。不要自动打开另一题。无结果提供清除筛选。

[竖屏实走](../../../../../output/playwright/m1-student-cross-v01/exam/removed-after-pick-768.png)先打开列表，触控进入第 2 批的原题，再移出，能保留邻近位置。直接载入预置详情时未建立竖屏列表滚动位置，移出会回到列表顶部。两种入口分开记录。

### 1.3 F26、F27 · 移出原题后再次进入学习室，未交草稿的去向不清楚

[打开带草稿的重做](student-notebook/index.html?scene=redoReady)，修改第一问，返回原题，点「学习室」，可见刚填的内容。再返回、确认移出、点「学习室」，三个尺寸都看到了「随堂练习 · 继续刚才的作答」，题目却从聪聪的身高变成分纸，草稿也换成了另一份。移出前 [电脑](../../../../../output/playwright/m1-student-cross-v01/exam/draft-1366.png) · [横屏](../../../../../output/playwright/m1-student-cross-v01/exam/draft-1024.png) · [竖屏](../../../../../output/playwright/m1-student-cross-v01/exam/draft-768.png)。移出后 [电脑](../../../../../output/playwright/m1-student-cross-v01/exam/removed-room-1366.png) · [横屏](../../../../../output/playwright/m1-student-cross-v01/exam/removed-room-1024.png) · [竖屏](../../../../../output/playwright/m1-student-cross-v01/exam/removed-room-768.png)。

[样板恢复](student-notebook/study.js#L297)要求题目仍在册，失败时[回到预置草稿](student-notebook/notebook.js#L243)。对三个尺寸的浏览器调试器做只读检查。看到分纸题时，最近练习仍是身高题，答案为「160 未交」「160 ÷ 」，提交标志为假。当前学习室入口无法取回它，原稿仍保留在样板内存中。按[错题移出约定](../../design/interaction/Mistake_Notebook.md#L109)，移出只改变在册关系和推荐。建议保留已开始的练习与草稿，返回错题本时提示「这道题已移出」，回原筛选列表。题版本身停用要单独处理，无论何种状态都不能静默换题。

## 2. 本次实际走查

| 流程 | 三种视口的观察 |
| --- | --- |
| F16 题单 | [已有题单](../../../../../output/playwright/m1-student-cross-v01/exam/pending6-1024.png)先确认或放弃，返回后不会自动开测，放弃后重新选范围。 |
| F17 作答和讲评 | [五题完整作答](../../../../../output/playwright/m1-student-cross-v01/exam/five-1366.png)从开测到提交，漏答返回第 2 问，五份回执无错题。另查[混合结果](../../../../../output/playwright/m1-student-cross-v01/exam/report-768.png)，只提示收录第 2 题，未答、证据不足、跳过、系统未测分开。第 5 题反馈更新时先等待，再看[对应能力](../../../../../output/playwright/m1-student-cross-v01/exam/feedback-1024.png)。 |
| F18、F19 中断和恢复 | 取消跳过、后退取消中断均保留当前选择。[中断报告](../../../../../output/playwright/m1-student-cross-v01/exam/stopped-1366.png)与[历史记录](../../../../../output/playwright/m1-student-cross-v01/exam/record-768.png)区分已交与未测。刷新保留草稿，[另一窗口](../../../../../output/playwright/m1-student-cross-v01/exam/other-1024.png)不能接管，关原页后明确结束。模拟迟到回执仍只有一份记录。 |
| F20 复测 | 复测独立，答对时示例从 89% 到 98%，理解与迁移不变。跳过时仍有提醒，保持无单独概率。[答对](../../../../../output/playwright/m1-student-cross-v01/exam/due-correct-1024.png) · [跳过](../../../../../output/playwright/m1-student-cross-v01/exam/due-skip-1024.png)。这里只验证题单至首页反馈，跨设备和次日重访沿用[第四批场景](Stage3_Retest_Evidence.md)。 |
| F21–F23 上传和审核 | [只选第二题](../../../../../output/playwright/m1-student-cross-v01/exam/selected-768.png)，取消全部勾选不能提交。更正后该题需重新确认，保留其他勾选。零候选框选恢复不自动确认。重复题不重复收录，超范围不可选。[待审](../../../../../output/playwright/m1-student-cross-v01/exam/pending7-1366.png)未算已见。撤回可取消，若审核先完成则定位[已收录原题](../../../../../output/playwright/m1-student-cross-v01/exam/approved-1024.png)。 |
| F24、F25 回看和讲解 | 错题页「返回原题」能回到同题和原筛选，再进学习室保留第二问草稿。[只讲第二问](../../../../../output/playwright/m1-student-cross-v01/exam/explain-768.png)可回到整题。浏览器后退差异见 1.1。 |
| F26、F27 重做和移出 | [首次完整正确](../../../../../output/playwright/m1-student-cross-v01/exam/redo-1-1366.png)增加一次攻克，[再次做对](../../../../../output/playwright/m1-student-cross-v01/exam/redo-2-1366.png)与[同构练习](../../../../../output/playwright/m1-student-cross-v01/exam/similar-1024.png)不再计入。移出保留本地检测记录，旧回执不重收，新错答可重新收录。返回异常见 1.2、1.3。 |

## 3. 证据与限制

[复验脚本](../../../../../output/playwright/m1-student-cross-v01/exam/audit.cjs) · [结果与截图索引](../../../../../output/playwright/m1-student-cross-v01/exam/result.json)。脚本在仓库目录内从自身位置定位各批源页面，需要 Node、Playwright 与本机 Chrome。离线顺次执行，电脑 1366 × 768 使用鼠标，平板 1024 × 768、768 × 1024 使用触控模拟。Chrome 159。本轮 133 次指定断言符合预期，另记 16 项对照观察，含上文三处问题与对照操作。67 张截图的页面宽度与可见按钮未发现横向越界。最终记录无脚本执行错误或外网请求。数字不能用于推算业务通过率。

**测试口径。** 首次操作把已预选的第 2 题当作未选。改为先取消再选回，只提交第 2 题。部分收录后需点「完成」并确认离开，再找原题，竖屏还需先回列表。已按此路径复验，脚本调试记录在结果的 `initialScriptErrors` 中，不计入产品问题。

各批为独立本地样板。检测收录提示、原题回看、学习档案、练习草稿和成就计数各用本地样例。没有把两个样板里的不同题当成串题，没有据此认定真实跨页持久化已通过。正式验收应从同一空间的一次错答走到同一题版、同一小问和原提交，再验移出、重新收录、攻克累计，以及账号或空间切换后的草稿隔离。未接入正式服务，未验证真机、真实识别和异设备同步。
