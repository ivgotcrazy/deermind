# 学生端整体复查 · 从学习室到随堂练习与复测

> v0.1　·　2026-12-30　·　[整体复查](Stage3_Student_Consistency.md)<br>
> 阶段 3　学生端第 3–5 批与阶段 2 学习室样板交接，待用户评审<br>
> 依据为[流程清单](Inventory.md)、[学生端规范](Student_UI_Standard.md)、[学习室](Stage2_Student_Room.md)、[教材与能力](Stage3_Student_Reading.md)、[教学与复测](Stage3_Student_Study.md)、[练习](Stage3_Student_Practice.md)和[检测](Stage3_Student_Exam.md)。

**整改前记录**　本文保留 v0.1 现场。最新判断、三屏证据及验证限制见[学生端整改复验](Stage3_Student_Consistency.md)。

## 先看一条会误导学生的路径

**已完成的每日挑战会被普通练习重新打开。** 电脑、平板横屏和竖屏均可复现。答对后当场再练、答错后从学习记录回看，两条入口都能触发。影响是学生已看到完成提示，回首页却又被要求继续挑战。这个结论限于样板，未证实正式系统也会更改挑战记录。

1. 进入[已完成挑战](student-practice/index.html?pure&scene=dailyDone)，首页显示「今日挑战已完成」。从学习档案里的学习记录回看当天挑战。
2. 在输入框直接发「我想练一练」，老师提示今天只有一道。留在原页，从「能力项」选择「用乘倒数法计算分数除法」，点「练一练」再发送。
3. 标题仍是「每日挑战」，同一条记录下却多了一张随堂练习。切回首页，「继续挑战」重新出现。对照[进入前](../../../../../output/playwright/m1-student-cross-v01/learning/F11-home-complete-1366.png)、[竖屏追加的题卡](../../../../../output/playwright/m1-student-cross-v01/learning/F11-next-after-768.png)、[返回后](../../../../../output/playwright/m1-student-cross-v01/learning/F11-home-return-1366.png)。

[练习请求](student-practice/practice.js#L229)先放行带材料的提问，后面才检查挑战限制。[卡片请求](student-study/requests.js#L53)看到原题已交就追加题卡。[首页按钮](student-practice/practice.js#L249)恰好读取最后一张题卡的提交状态。三个判断在同一条链上相互影响。

**建议在交接前统一。** 挑战的状态只认当天原题的回执。已结束的记录只读回看。需要提问或另练时，从普通学习发起，不能改写原挑战。若本轮只覆盖回看，先让卡片与纯文本给出相同提示即可。回归时从纯文本、能力卡、错题卡分别尝试，并核对首页、记录、学习室的题数和完成状态。

## 跨页核对

| 流程 | 实际操作和结果 | 样例 |
| --- | --- | --- |
| F06 | 首页看教材，继续读第 3 页，点第一节到第 2 页。分节为 7、14、6、5 项，单元去重 30 项。第二节 14 项首批显示 10 项。选择「理解」后打开第 4 页出处，切到错题本再回来，原页、提问草稿和返回后的筛选均保留。 | [平板横屏](../../../../../output/playwright/m1-student-cross-v01/learning/F06-source-1024.png) |
| F07 | 错题卡引用后翻教材、切换学习档案，再从学习室发送。学生原话和引用指向同一道错题。 | [竖屏](../../../../../output/playwright/m1-student-cross-v01/learning/F07-ref-768.png) |
| F08 | 切到只采用章节的空间，引用第二节、留草稿，切回原空间再切回。两边互不覆盖，重新从首页看教材仍能带引用提问。 | [电脑](../../../../../output/playwright/m1-student-cross-v01/learning/F08-chapter-1366.png) |
| F09 | 老师提供第 5 页引用时未替换错题，点击后才打开。补讲中去学习档案，记录未多出子活动。返回补讲、说「明白了，返回」后定位原进度。 | [横屏](../../../../../output/playwright/m1-student-cross-v01/learning/F09-parent-1024.png) |
| F10 | 消息结果未知期间切走再回来，禁止重复发送。依次核对到已收、中断、继续处理，最后学生发言和教师回复均只新增一次。 | [竖屏](../../../../../output/playwright/m1-student-cross-v01/learning/F10-recovered-768.png) |
| F11 | 普通学习中从能力卡练习、从错题练同类题与重做原题，三条入口题干正确。挑战进行中切错题、恢复原教学，再回挑战，草稿仍在。提交后成绩未改掌握状态。完成后追加练习有上面的缺陷。 | [随堂练习](../../../../../output/playwright/m1-student-cross-v01/learning/F11-skill-parts-1366.png) · [当天提交](../../../../../output/playwright/m1-student-cross-v01/learning/F11-active-done-1024.png) |
| F12 | 单选和多选切至档案再回，选择顺序与题面一致。混合题漏填理由能直接补答，切回后选项与文字均在，反馈合为一问。 | [混合作答](../../../../../output/playwright/m1-student-cross-v01/learning/F12-mixed-review-768.png) |
| F13 | 填 0、整数和分子，切到错题本再切回，提交后只提示分母缺失，补答后能完整回看分数。 | [填空回看](../../../../../output/playwright/m1-student-cross-v01/learning/F13-review-1024.png) |
| F14 | 放大题图，写两笔、撤销一笔，保存后查错题再重开。第一问保留一笔，第二问从空白开始，提交后原卡只读。 | [看图作答](../../../../../output/playwright/m1-student-cross-v01/learning/F14-review-768.png) |
| F15 | 复用照片至第二问，切入档案后返回，移除第二问照片并补文字。提交后第一问仍有照片，第二问只用文字。 | [按问回看](../../../../../output/playwright/m1-student-cross-v01/learning/F15-review-1366.png) |
| F20 | 能力卡未到期方面可「测一测」，到期的迁移可「复测」。发送、确认、作答后从讲评查档案，再切回同一张卡，迁移新值和提醒同步。另测中断、跳过仍保留到期。 | [能力详情](../../../../../output/playwright/m1-student-cross-v01/learning/F20-archive-1366.png) |

## 样板交接边界

- 四个学习室样板都试了同一动作。[阶段 2](../../../../../output/playwright/m1-student-cross-v01/learning/F06-card-room-compare-1024.png)、[教材](../../../../../output/playwright/m1-student-cross-v01/learning/F06-card-reading-compare-1024.png)、[教学](../../../../../output/playwright/m1-student-cross-v01/learning/F06-card-study-compare-1024.png)和[练习](../../../../../output/playwright/m1-student-cross-v01/learning/F06-card-practice-compare-1024.png)点「用乘倒数法计算分数除法」的「独立」，均仅预填复测，确认页保留该方面。同一尺寸下四个样板的材料面板等宽，三屏分别约 557、420、744 像素。紧凑卡片的分项、整项操作和复测提示一致。阶段 2 只标章节，第三批起同时标注第 2、4 页，建议沿用后者，便于辨认跨节出处。完整的评价依据在档案查看。
- 同为复测，从[普通能力卡](../../../../../output/playwright/m1-student-cross-v01/learning/F06-card-practice-handover-1366.png)发起后得到精简题页，显示「中断检测」「跳过此题」「提交检测」，没有疑问入口。从[复测专用场景](../../../../../output/playwright/m1-student-cross-v01/learning/F20-exam-1366.png)发起后得到「结束检测」「我有疑问」「跳过本题」「提交并结束」。题型可以不同，检测去留和求助的入口需要一致。后续应统一按[第六批正式检测](Stage3_Student_Exam.md)接管答题、恢复与讲评，复测只额外传递原能力、方面与来源。
- [邻页首页的测一测](../../../../../output/playwright/m1-student-cross-v01/learning/F06-stats-boundary-1366.png)明确提示单独体验完整检测。[邻页中的未评价入口](../../../../../output/playwright/m1-student-cross-v01/learning/F06-stats-unrated-1024.png)能切到目标并过滤，但只显示章节总数，未标明正在看 18 项未评价。以[第二批档案](Stage3_Student_Archive.md)的真实筛选和返回方式为准，避免照搬邻页。当前样板按本地文件各自持有状态，以上路径只证明同一份样板内的操作。未验证跨文件传递、真实数据回执、设备同步或实机键盘。

## 复核方式

Chrome 浏览器按 1366 × 768 电脑鼠标、1024 × 768 平板横屏触摸、768 × 1024 平板竖屏触摸依序执行。共 23 个场景、69 次运行，留存 96 张截图。219 个检查中 210 个符合预期，另外 9 个均为同一项挑战状态问题的三条路径在三屏下重复出现。无脚本异常或页面未捕获错误。本次在原有逐页走查之上增加跨页路径和反例，未修改样板或正式代码。

[教材、引用与挑战](../../../../../output/playwright/m1-student-cross-v01/learning/routes.cjs) · [同步与恢复](../../../../../output/playwright/m1-student-cross-v01/learning/handoff.cjs) · [分问作答与能力卡对照](../../../../../output/playwright/m1-student-cross-v01/learning/cards.cjs) · [汇总脚本](../../../../../output/playwright/m1-student-cross-v01/learning/merge.cjs) · [逐次操作、断言和截图索引](../../../../../output/playwright/m1-student-cross-v01/learning/result.json)

