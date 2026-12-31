# M1 阶段 3 · 从错题本进入学习室

> **版本**　v0.2<br>
> **文档性质**　学生端第七批 S46、S47 逐页评审，走查 F25、F26，衔接 S18 和 S24–S32<br>
> **状态**　第七批样板已通过评审，跨批复查单列<br>
> **上游依据与基线**　[清单](Inventory.md#student) · [学生端设计规范](Student_UI_Standard.md) · [错题本专项](../../design/interaction/Mistake_Notebook.md) · [学习激励](Student_Learning_Motivation.md) · [随堂练习与作答](Stage3_Student_Practice.md)<br>
> **维护责任**　Codex 核对页面、交互和复验结果，用户确认设计<br>
> **评审记录**　2026-12-30 第七批已通过，见[学生端整体一致性复查](Stage3_Student_Consistency.md)<br>
> **写作规范**　[设计文档规范](../../../../top/DeerMind_Design_Document_Standard_v1.1.md)<br>
> **更新日期**　2026-12-30<br>
> **修订说明**　登记第七批通过，保留样板与原验证证据。

---

[讲第 2 问](student-notebook/index.html?scene=explain) · [完整重做](student-notebook/index.html?scene=redo) · [照题练](student-notebook/index.html?scene=similar)

聪聪的身高题有两问。讲解时可以只听「爸爸的身高是多少厘米」，老师仍能看到整道题。重做时两问都要展示。照题练默认出彩带题，保留先求黄彩带、再求蓝彩带的两步关系。若学生明确要求「只练计算」，就给两道算式。

## 1. 正式页面与设计判断

| 发现 | 对学生的影响 | 样板改动和判定办法 |
| --- | --- | --- |
| S46-01 · P2　[现有小问选择](../../../../../src/m1/clients/src/student/features/mistakes/MistakeStudy.vue#L115)提供序号，在弹层里看不到对应的问句 | 学生容易忘记第 2 问究竟在问谁，需要关掉弹层查看 | 从详情打开默认整道，单问不出现选择器。选第 2 问后显示问句。提交后对照区标出该问，保留必要图和完整上下文。演示链接预选第 2 问，便于对照 |
| S46-02 · P2　[关闭弹层](../../../../../src/m1/clients/src/student/features/mistakes/MistakeStudy.vue#L34)清空提问及选择 | 键盘误按退出会丢失补充内容 | 已填写或更改选问时先确认。继续填写保留原问、草稿和 500 字限制。空白未改动时直接返回。未发送内容不进入学习室 |
| S46、S47 · P2　[三个入口按钮](../../../../../src/m1/clients/src/student/features/mistakes/MistakeStudy.vue#L165)的样式高度为 42 像素，窄屏 40 像素 | 平板连续选题时点按区域小于已定的 44 像素 | 底部三个操作在本批均按最小 44 像素设置。讲解与练习确认时保留题目名称，说明进入后会做什么 |
| S47-01 · P2　[原题准备](../../../../../src/m1/clients/src/student/features/mistakes/MistakeStudy.vue#L54)已有进度、重试和不可用提示，[正式发送](../../../../../src/m1/clients/src/student/layouts/LearningWorkspace.vue#L939)先切到学习室 | 三种意图都经同一入口发送。学生需要辨认自己的原题是否已备好，以及现在回答的题是否仍是原题 | 显示「错题重做」或「同类新题」，两者都标明只练习。准备进度不明先重新检查。没有合适的新题保留要求，允许修改。旧题变化时回到来源先核对 |

[现有讲解与练习的请求](../../../../../src/m1/clients/src/student/features/mistakes/MistakeStudy.vue#L42)保留题目身份和修订信息。指定小问只改变教师关注的内容。没有证据表明正式服务已选错题或重复计分，实际版本、判据准备及评价写入留待正式联验。

## 2. 按流程复验

| 流程 | 操作与边界 | 通过条件 |
| --- | --- | --- |
| F25 指定小问 | [指定第 2 问](student-notebook/index.html?scene=explain)，切到第 1 问，输入「为什么要用除法」，再切回第 2 问。尝试退出、继续、断线、重连 | 输入仍在，只发送一次。学生发言同时保留原题引用、点名的小问与补充文字。老师说明 160 厘米对应 8 份，爸爸身高对应 9 份 |
| F25 教材式图示 | [绳长题](student-notebook/index.html?scene=figure)打开讲解，收起再打开对照区。输入追问，再点返回原题 | 不能丢掉 12 米对应的 3 段。单问无需选择。宽屏左右对照，竖屏上下对照。返回仍是同一道绳长题 |
| F25 例外 | [题目已变化](student-notebook/index.html?scene=staleStudy)、[正在处理上一项](student-notebook/index.html?scene=studyBusy)、[题目停用](student-notebook/index.html?scene=retired) | 不擅自跳转到其他题。请求占用解除后先确认再发送。停用题允许回看和移出 |
| F26 重做 | [正在核对](student-notebook/index.html?scene=redoWait)时返回。[进度未明](student-notebook/index.html?scene=redoFailed)重新检查。[不可重做](student-notebook/index.html?scene=redoBlocked)可改问老师 | 取消后不发题，重试不重复开始。无法判断完整作答时，不发半题，不偷换成新题。改为讲解需再次确认 |
| F26 漏答与攻克 | [带草稿的重做](student-notebook/index.html?scene=redoReady)返回原题，再从学习室打开。保留第 1 问，删空第 2 问，分别选择仍然提交和返回补答。再试 [全对](student-notebook/index.html?scene=redoDone) | 未答不判错。只有完整答对原题才记一次攻克，重复答对不另计。原题保留，原检测和能力结果不变。图文尚不能判断时只提示待确认 |
| F26 同构练习 | [不填要求](student-notebook/index.html?scene=similar)后答 36、45。再试「换成选择题」选 B、C。试[没有合适的新题](student-notebook/index.html?scene=studyNoMatch)，改成「只练计算」 | 默认保留两问解答题。只有收到明确要求才改变答题形式或简化成算式。没有合适的新题时不发原题。新题即使全对也不增加错题攻克记录 |


## 3. 三屏证据与联验边界

| 屏幕 | 讲解 | 练习 |
| --- | --- | --- |
| 电脑 1366 × 768 | [选问](../../../../../output/playwright/m1-student-notebook-v01/study-explain-1366.png) · [原问对照](../../../../../output/playwright/m1-student-notebook-v01/study-explainRoom-1366.png) | [指定题型](../../../../../output/playwright/m1-student-notebook-v01/study-newChoice-1366.png) · [核对原题](../../../../../output/playwright/m1-student-notebook-v01/study-redoWait-1366.png) |
| 平板横屏 1024 × 768 | [选问](../../../../../output/playwright/m1-student-notebook-v01/study-explain-1024.png) · [原问对照](../../../../../output/playwright/m1-student-notebook-v01/study-explainRoom-1024.png) | [全对后回看](../../../../../output/playwright/m1-student-notebook-v01/study-redoDone-1024.png) · [暂不能重做](../../../../../output/playwright/m1-student-notebook-v01/study-redoBlocked-1024.png) |
| 平板竖屏 768 × 1024 | [选问](../../../../../output/playwright/m1-student-notebook-v01/study-explain-768.png) · [上下对照](../../../../../output/playwright/m1-student-notebook-v01/study-explainRoom-768.png) | [默认同构练习](../../../../../output/playwright/m1-student-notebook-v01/study-newCard-768.png) · [没有合适的新题](../../../../../output/playwright/m1-student-notebook-v01/study-studyNoMatch-768.png) |

[验证脚本](../../../../../output/playwright/m1-student-notebook-v01/study.cjs)在本地 Chrome 运行，电脑用鼠标与键盘，平板使用触控模拟，并在作答中切换视口方向。`node study.cjs` 复验[源页面](../../../../../output/playwright/m1-student-notebook-v01/study-source.json)，`node study.cjs DeerMind-Student-Notebook-v0.1.html` 复验[离线单文件](../../../../../output/playwright/m1-student-notebook-v01/study.json)。每版 14 个可直接打开的场景，每种尺寸另查场景内切换。截图同名保留最近一次结果。

源页与离线版各通过 172 条检查记录。电脑 57 条，平板横屏 58 条，竖屏 57 条。两版均未记录页面脚本异常或外部请求。横屏同时验证分栏宽度和转屏，电脑检查分栏，竖屏检查转屏。

**演示边界。** 在本机按样例匹配请求，身高题支持两种指定练法。开放问答、摄影与判题演示限于本页。结果可直接判断的样例采用预设答案，涉及列式过程、照片或无法识别的输入时提示待确认。随堂练习的完整附件、笔迹及回执演示仍见第五批。跨页只保存本次打开的学习室现场，切换场景会重置。正式验收应另测真实教师讲解、同构题质量、题版变更、网络恢复与身份隔离，并核对攻克计数在移出和重新收录后仍按原题去重。

## 修订记录

| 版本 | 日期 | 内容 |
| --- | --- | --- |
| v0.1 | 2026-12-30 | 核对 S46、S47 的讲解目标与完整出题，记录三屏交互、失败分支和正式联验边界。 |
| v0.2 | 2026-12-30 | 登记第七批评审通过。 |
