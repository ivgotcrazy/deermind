# M1 阶段 3 · 学生端学习室对话、消息恢复与到期复测

> **版本**　v0.3<br>
> **文档性质**　第四批 S18–S23 逐页评审与 F09、F10、F20 验证记录<br>
> **状态**　第四批已通过，交互样板保留 v0.1<br>
> **上游依据与基线**　[专项](README.md) · [页面与流程](Inventory.md#student) · [评审规范](Review_Standard.md) · [学生端设计规范](Student_UI_Standard.md) · [学习室样板](Stage2_Student_Room.md) · [长列表](Student_Long_Lists.md) · [教材与能力](Stage3_Student_Reading.md)<br>
> **维护责任**　Codex 核对现状、交互样板与证据，用户确认设计<br>
> **评审记录**　2026-12-30 用户通过第四批评审<br>
> **写作规范**　[设计文档规范 v1.1](../../../../top/DeerMind_Design_Document_Standard_v1.1.md)<br>
> **更新日期**　2026-12-30<br>
> **修订说明**　同步跨批整改 C03、C07–C09，原评审结论保留。

**跨页复验稿**　[操作样板 v0.2](student-study/index.html) · [学生端规范 7.6](Student_UI_Standard.md#cross-student) · [本轮复验](Stage3_Student_Consistency.md)。范围为 C03、C07–C09。下文原版附件用于回查已通过的逐页设计，跨批调整待评审。

---

[三屏前后对照](../../../../../output/playwright/m1-student-study-v01/index.html) · [可离线打开的交互样板](../../../../../output/playwright/m1-student-study-v01/DeerMind-Student-Study-v0.1.html) · [本地样板源页](student-study/index.html) · [现状取证方法](../../../../../output/playwright/m1-student-study-v01/before/README.md)

## 1. 建议先走三条路径

打开样板，在评审栏点「走查提示」。切换场景或点「重置」会重建演示数据。点「纯预览」可以查看学生实际看到的区域。教师回应按本页预设的说法演示。

1. **[F09 教学推进与补讲返回](student-study/index.html?scene=cite)**　正在看错题时，点「查看回复进度」。老师引用了第 5 页，学生仍在原来的错题旁。写下「换一种方法」，点回复里的教材出处，核对第 5 页。收起材料后发送，再问「我们学到哪里了」「倒数怎么找」。接受补讲，发「还没明白」，再发「明白了，返回」。应回到原步骤，能展开回看补讲，原来的材料保持收起。另试[拒绝补讲](student-study/index.html?scene=supplement)和[换话题](student-study/index.html?scene=topic)。
2. **[F10 发送时断线](student-study/index.html?scene=reconnect)**　带着引用发送，第一次连接失败，再试一次。核对后跟进原问题。再看[查不到回执](student-study/index.html?scene=lost)、[迟到回执](student-study/index.html?scene=lateReceipt)和[已收但回复中断](student-study/index.html?scene=received)。比较三种情况下唯一适合的下一步。[完整恢复记录](Stage3_Recovery_Evidence.md)
3. **[F20 到期复测](student-study/index.html?scene=retest)**　22 时点「明天再说」。模拟换设备、次日早晨，核对是否仍有到期项。试着提交一道复测题，回看讲评和掌握情况。另从[能力卡](student-study/index.html?scene=rtCard)只选迁移，或从[档案详情](student-study/index.html?scene=rtArchive)选独立，对照题单范围。[完整复测记录](Stage3_Retest_Evidence.md)

## 2. 逐页结论与影响

优先级按[评审规范](Review_Standard.md)标注。能从现行源文件或本地组件复现的差异写在中栏，仍需正式环境核实的风险另列。每行编号可进工作台切换对照尺寸。

| 页面 | 现状与影响 | 样板取舍及检查入口 |
| --- | --- | --- |
| [S18 学习室](index.html#S18) | P2　[现有阅读模式](../../../../../src/m1/clients/src/student/layouts/LearningWorkspace.vue#L48)让学生先决定看哪种布局。对照材料时仍需要保留原话题和作答 | 在同一处查看教材、能力项、错题。电脑、横屏左右分栏，竖屏上下分区。收起、放大、恢复材料不重启提问。首页发送新问题进入新的自由交谈，一级菜单保留[最近的挑战](student-study/index.html?scene=daily)。[长对话](student-study/index.html?scene=chatLong)与[带图错题](student-study/index.html?scene=wrongLong)按需加载 |
| [S19 消息与回复](index.html#S19) | P2　[现有快捷回复](../../../../../src/m1/clients/src/student/layouts/LearningWorkspace.vue#L1589)在普通讲解中固定给出四句。回答练习或尚无主题时，部分建议不贴合上下文。[输入法保护](../../../../../src/m1/clients/src/student/features/conversation/StudyComposer.vue#L40)已有，保留 | 随内容提供 0–3 条建议，点击只预填，可改写。已有草稿时隐藏建议。分别检查[引用和换行](student-study/index.html?scene=draft)、[长公式](student-study/index.html?scene=proof)、[老师发题](student-study/index.html?scene=practice)。出处由学生点击才打开，独立消息间距 20 px |
| [S20 进度与确认](index.html#S20) | P2　[进度弹窗](../../../../../src/m1/clients/src/student/layouts/LearningWorkspace.vue#L1390)与确认的自然语言入口不同。固定步骤也容易让学生误以为必须照原计划走 | 学生主动问进度。回答点出现在和下一步。[没有计划](student-study/index.html?scene=noPlan)时不编造步骤，[调整安排](student-study/index.html?scene=changedPlan)后按新方法回答。[等待反馈](student-study/index.html?scene=waiting)时可以追问。「还没懂」保留讲解，明确继续才进入示例练习 |
| [S21 补讲、继续与结束](index.html#S21) | P2　[现有工具栏](../../../../../src/m1/clients/src/student/layouts/LearningWorkspace.vue#L1415)直接展示去留操作。[历史回看](../../../../../src/m1/clients/src/student/layouts/LearningWorkspace.vue#L1431)有返回能力，需保留原问题与阅读位置 | 补讲只在老师邀请时出现。可拒绝，可从根记录[接着补讲](student-study/index.html?scene=child)，返回后保留父问题草稿和只读补讲。新主题可从学习记录切回。[先休息](student-study/index.html?scene=paused)保留断点，[明确结束](student-study/index.html?scene=closed)只能看记录与出处 |
| [S22 消息恢复](index.html#S22) | P2　[原请求状态](../../../../../src/m1/clients/src/student/layouts/LearningWorkspace.vue#L1617)文案难以分辨查询、继续处理和重新发送。现状截屏用受控 503 和查询不到回执复现，未观察到多发消息 | 每次只显示一个当前可用动作。确认前不能另开请求。保留文字、引用与原空间。暂存失败明确告知仅本页可用。看旧消息时[新回复](student-study/index.html?scene=delayed)不抢位置。[送达与回复状态表](Stage3_Recovery_Evidence.md) |
| [S23 复测提醒](index.html#S23) | P2　[提醒](../../../../../src/m1/clients/src/student/layouts/LearningWorkspace.vue#L1436)出现在部分对话里。[本机暂缓](../../../../../src/m1/clients/src/student/layouts/LearningWorkspace.vue#L201)按请求号延迟 24 小时，与同一空间只暂缓到次日的约定不一致 | 首页一次提醒一项。未到期不打扰，主动复测仍可从能力卡或档案进入。只更新指定方面。覆盖[缺题](student-study/index.html?scene=rtNoPaper)、[已有题单](student-study/index.html?scene=rtExisting)、[确认前更新](student-study/index.html?scene=rtExpired)与[次日不再到期](student-study/index.html?scene=rtShift) |

## 3. 九项评审检查

| 检查项 | 本批验收点 |
| --- | --- |
| R1 页面定位 | 学习室保留当前主题和提问入口。主动复测提醒归首页，学生也可从具体方面出发 |
| R2 功能合理性 | 查阅材料不发消息。进度按需说明，补讲可拒绝，暂缓复测不计失败 |
| R3 信息架构 | 学习记录按主问题组织。补讲可回看，不额外生成与原问题并列的续学入口 |
| R4 操作效率 | 消息出处直接定位，建议可改写。只跟进原问题，不让学生反复填写 |
| R5 视觉设计 | 沿用已确认的双面板、教师标识、时间、公式排版、题卡和状态色。消息上下留 20 px，状态同时用文字表述 |
| R6 交互一致性 | 切材料、转屏和回看不改题目与已写答案。点能力卡复测只预填，核对范围后再开测 |
| R7 状态完整性 | 新空间、长历史、无计划、等待、调整、补讲、暂离、换主题、已结束、每日挑战和复测的到期与无到期 |
| R8 容错恢复 | 明确未发出、结果未知、已接收、回复中断分别处理。迟到回执先核对，重连不代发新草稿。复测中断后可重新约题 |
| R9 设备可用性 | 电脑鼠标、键盘，平板模拟触控与转屏。核对 44 × 44 CSS 像素触控区、图示、长文本、键盘遮挡和焦点 |

## 4. 自查与验收边界

- 错题搜索时弹出模拟键盘，原先会隐藏正在输入的搜索框。按当前编辑位置保留材料或对话，键盘收起后恢复原布局。
- 分纸原例除以 2，补讲和回到原题时都用 2 的倒数。验证「没明白」不会误结束，补讲中途切到档案不会被迟到回复拉回。
- 快速离开对话后，旧窗口排队的滚动事件曾读取已经移除的消息区。三屏均可[稳定复现](../../../../../output/playwright/m1-student-study-v01/late-scroll-before.json)。样板改为仅处理仍在页面上的原消息区，补充[离开后收到滚动事件的回归](../../../../../output/playwright/m1-student-study-v01/late-scroll.json)。
- 当前组件的 S21 截图是补讲后的合成记录，样板从邀请处开始。S23 另附当前对话内的实际提醒。前后对照用于核对入口和状态，不据截图推断教学判断或判题质量。

## 5. 验证记录


三种尺寸均用本机 Chrome 159 执行，电脑使用鼠标、键盘，平板使用触控模拟。下表按断言实际执行次数统计。不同尺寸重复走查同一操作，源页与离线版只统计离线版一次。

| 离线交互验证 | 电脑 1366 × 768 | 平板横屏 1024 × 768 | 平板竖屏 768 × 1024 | 合计 |
| --- | ---: | ---: | ---: | ---: |
| [S18–S19 面板、长列表与输入](../../../../../output/playwright/m1-student-study-v01/panels.json) | 30 | 34 | 32 | 96 |
| [S18–S21 与 F09](../../../../../output/playwright/m1-student-study-v01/study-offline.json) | 57 | 57 | 57 | 171 |
| [S22 与 F10](../../../../../output/playwright/m1-student-study-v01/recovery-offline.json) | 109 | 109 | 109 | 327 |
| [S23 与 F20](../../../../../output/playwright/m1-student-study-v01/retest.json) | 46 | 48 | 48 | 142 |
| **合计** | **242** | **248** | **246** | **736** |

- [现有组件](../../../../../output/playwright/m1-student-study-v01/before/checks.json)使用受控接口数据。六页三种尺寸共 18 组前后对照，另附三张学习室内旧复测入口的截图。
- [布局检查](../../../../../output/playwright/m1-student-study-v01/scan-offline.json)覆盖 40 个场景 × 3 个尺寸。检查操作区大小、控件文字、页面宽度、图片加载和浏览器错误。另用 [F09 返回示例](../../../../../output/playwright/m1-student-study-v01/f09-return-768.png)核对历史补讲与教师回复。
- [评审工作台](../../../../../output/playwright/m1-student-study-v01/bench.json)核对六页三屏对照及 12 组设备切换。[本批对照台](../../../../../output/playwright/m1-student-study-v01/gallery.json)检查 18 组图片、3 个旧提醒入口及 56 次场景打开。

### 正式实施需联验

1. 不明送达结果只能继续核对。若服务无法证明原消息未收且可以重试，就不提供重发。验证学生切换空间、刷新、服务迟到回执时同一条消息只落一次，引用仍归原问题。
2. 暂缓应随学习空间跨设备生效。需实测 22 时暂缓、同晚换设备、次日 8 时回访。复测中断后重新发起，要验证收到新题单，同一次尝试的双击仍去重。
3. 试用前需真机核对系统输入法、键盘和旋转。样板采用本地场景、预设回复、模拟网络与受控复测，未验证线上模型、真实判题、跨端持久化或服务端并发。正式代码和现有 K3s 保持原状。

[第五批](Stage3_Student_Practice.md)按原规划走查 S24–S32 与 F11–F15，重点是随堂练习、分问作答、图片、提交和反馈恢复。

## 修订记录

| 版本 | 日期 | 内容 |
| --- | --- | --- |
| v0.1 | 2026-12-30 | 第四批六个页面与区块、三条流程、三屏对照和正式联验边界。 |
| v0.2 | 2026-12-30 | 用户通过第四批设计评审，开始第五批。 |
| v0.3 | 2026-12-30 | 更新跨批样板入口与复验范围，保留原逐页基线。 |
