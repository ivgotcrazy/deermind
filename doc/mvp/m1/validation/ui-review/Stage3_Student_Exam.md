# M1 阶段 3 · 学生端正式检测与讲评

> **版本**　v0.3<br>
> **文档性质**　第六批 S33–S38 逐页评审与 F16–F19 流程验证，联查 S25–S31 和 F20<br>
> **状态**　第六批样板已通过评审<br>
> **上游依据与基线**　[专项](README.md) · [清单](Inventory.md#student) · [评审规范](Review_Standard.md) · [学生端设计规范](Student_UI_Standard.md) · [已确认的作答样板](Stage2_Student_Detection.md) · [长列表](Student_Long_Lists.md) · [到期复测](Stage3_Retest_Evidence.md) · [第五批作答控件](Stage3_Student_Practice.md)<br>
> **维护责任**　Codex 复核现状、制作样板和验证，用户确认设计<br>
> **评审记录**　2026-12-30 第一单元受控样例，电脑及平板横竖屏对照<br>
> **写作规范**　[设计文档规范 v1.1](../../../../top/DeerMind_Design_Document_Standard_v1.1.md)<br>
> **更新日期**　2026-12-30<br>
> **修订说明**　同步跨批整改 C06–C09、C11，原评审结论保留。

**跨页复验稿**　[操作样板 v0.2](student-exam/index.html) · [学生端规范 7.6](Student_UI_Standard.md#cross-student) · [本轮复验](Stage3_Student_Consistency.md)。范围为 C06–C09、C11。下文原版附件用于回查已通过的逐页设计，跨批调整待评审。

---

[三屏前后对照](../../../../../output/playwright/m1-student-exam-v01/index.html) · [离线单文件](../../../../../output/playwright/m1-student-exam-v01/DeerMind-Student-Exam-v0.1.html) · [样板源页](student-exam/index.html) · [现状采集说明](../../../../../output/playwright/m1-student-exam-v01/before/README.md)

## 1. 建议先试这三处

1. [按能力选](student-exam/index.html?scene=scope)。搜索「计算」，只选「分数除法（二）」里用乘倒数法计算的能力。确认另一项没被勾选，再核对题单。回到按章节选，选「分数除法（三）」与「整理与复习」，跨节能力只算一次。
2. [开两个标签页](student-exam/index.html?scene=window)。先写一问，刷新原页，点评审栏的「另开一页」。在新页重新检查，再关闭原答题页。确认新页没有接管答题的选项。重置后还可以试从第二页中断，观察原页。
3. [查看五题讲评](student-exam/index.html?scene=report)。先核对「已提交 3 题」和各问结果，再点第 1 题比较未作答与证据不足。第 5 题的讲评和评价分两次到达。对照[已中断的记录](student-exam/index.html?scene=record)，看哪些题可以回看。

对照台左侧由正式 Vue 组件与受控响应生成，右侧为本轮交互样板。两侧都用第一单元内容，范围、输入和操作位置的差异见采集说明。来源页只呈现本批有关的操作。切换场景或重置会重建本次演示。建议在单独窗口里试刷新、后退和异窗占用。

## 2. 逐页判断

| 页面 | 现状证据与影响 | 样板处理与验收 |
| --- | --- | --- |
| [S33 选择范围](index.html#S33) | P2　[现有选择器的同名样例](../../../../../output/playwright/m1-student-exam-v01/before/same-name-1366.png)中，点第一项两行同时打勾，确认只计 1 项。四节材料中「整理与复习」只含跨节能力，[现有章节列表](../../../../../output/playwright/m1-student-exam-v01/before/S33-1366.png)只列三节。未向后端发题单请求 | 按能力标识选择。同名项补章节与能力要求，学生可以分别勾选。同一个能力保留所有对应章节，合并选择时只计一次。[仅第一节目标](student-exam/index.html?scene=subset)和[跨批选择](student-exam/index.html?scene=scopeLong)分别检查范围和长列表 |
| [S34 题单](index.html#S34) | P2　现状题单只显示主题与总题数，无法核实指定的评价方面。按名称合并主题可能隐藏同名能力之间的区别，实际备题结果待联验 | 逐项对照能力、方面与题量。明确评价用途，缺题说明缺了什么。[部分可用](student-exam/index.html?scene=part)需学生确认，[全缺题](student-exam/index.html?scene=none)不开测。备题失败可重试，过期重备，待确认的原题单可以找回或放弃 |
| [S35 检测答题](index.html#S35) | P2　[现有对话框](../../../../../src/m1/clients/src/student/layouts/LearningWorkspace.vue#L1209)把题干、作答与操作排在同一滚动区。长题下要往返查条件和操作。保留已有的整题提交、按问作答和收到后继续 | 独占答题，横屏左侧约 39% 看题，竖屏上方看题。答题与材料分开滚动，头尾不盖住最后一问。区分题序与已填项数。收到后只显示回执，无正误提示。[末题无法提供](student-exam/index.html?scene=lastMiss)直接结束看报告 |
| [S36 疑问、跳过与中断](index.html#S36) | P2　[现有确认区](../../../../../src/m1/clients/src/student/layouts/LearningWorkspace.vue#L1246)排在题卡下面。长题要滚动找确认，取消后还需回到原位置 | 「我有疑问」只讲操作。跳过说明整题不能补答，末题另说明检测结束。中断说明未交内容与已交内容如何处理。主操作为「继续答题」。[提交和中断相遇](student-exam/index.html?scene=race)时先核对回执 |
| [S37 刷新与占用](index.html#S37) | P2　[正式实现](../../../../../src/m1/clients/src/student/layouts/LearningWorkspace.vue#L125)已按会话恢复草稿并优先使用提交收据。原组件复现的是已上传照片读取 404，三问都出现图片警告，计数仍为 2/3。无法由此前端现象推断附件已丢失 | 样板演示两类恢复。作答已收到但照片无法预览时，在原问内只读提示。未交草稿缺附件时说明已找回的内容。缺少照片的空白小问不计已答，可直接定位重添。另一页只能核对原页或确认结束，不提供接管 |
| [S38 讲评与逐题回看](index.html#S38) | P2　[现有报告](../../../../../output/playwright/m1-student-exam-v01/before/S38-1024.png)能展示逐问反馈，回看原答、定位其他题并追问仍需切换上下文。中断记录也需要入口 | 先看共几题、已交几题，再按原题号逐问回看。明确答错才提示收进错题本。缺题、跳过、未作答、证据不足、待反馈各有说明。学习记录只读，错题入口只返回原题 |

详见[范围与题单](Stage3_Exam_Scope.md)和[讲评与回看](Stage3_Exam_Report.md)。P2 是针对现有界面的改进优先级。正式验收若查实越界出题、错误计分、作答丢失或异窗重复提交，应按 P1 阻断处理。

## 3. 流程与异常

| 流程 | 走查起点与分支 | 核对标准 |
| --- | --- | --- |
| F16 选范围与确认 | [首页](student-exam/index.html?scene=home)按章、按能力、自己说。[学习室](student-exam/index.html?scene=room)选整项或理解。[已有草稿](student-exam/index.html?scene=draft)先保留再发。另走[准备失败](student-exam/index.html?scene=failed)、[过期](student-exam/index.html?scene=expired)、[原题单](student-exam/index.html?scene=pending) | 目标限定三种入口。学生选定方面不被换测。调整范围保留选择，暂不开始回来源。连点准备和开始只生效一次 |
| F17 正常完成 | [确认五题](student-exam/index.html?scene=plan)依次做三问解答、选择、判断、填空、判断加理由。漏答时试补答和保留空白。继续下一题，到末题交卷后逐题查看 | 每题只交一次，未收回执不得继续。选「错误」和填 0 算已答。分数是一空，写一半回缺位。等待讲评和能力更新分开 |
| F18 疑问与离开 | [首题](student-exam/index.html?scene=milk)点有疑问，再取消跳过并确认跳过。试[首题中断](student-exam/index.html?scene=firstStop)、[已交两题](student-exam/index.html?scene=leave)、[末题跳过](student-exam/index.html?scene=last)和浏览器后退 | 取消回当前题，原答保留。确认跳过不可补答。中断保留已交结果，未交内容不进入讲评。回记录不能续答 |
| F19 恢复与占用 | [原页刷新](student-exam/index.html?scene=restore)、[缺附件](student-exam/index.html?scene=lost)、[原题已变化](student-exam/index.html?scene=mismatch)、[刷新时断网](student-exam/index.html?scene=refreshOffline)、[原页已关闭](student-exam/index.html?scene=closed)及真实两标签页 | 原答只回匹配的题。未确认先查，原页面仍活跃时只能回原页面继续。关闭后重进不能续答，明确中断才结束 |
| F20 复测联查 | [独立到期](student-exam/index.html?scene=due)只出一道题。分别答对、明确答错、跳过或中断，回看能力与来源 | 仅在得到可用结果时更新对应方面，其他方面不变。跳过、取消和中断不代表已复测达标，不代替首页的主动暂缓 |

### 作答与恢复的关键区别

- **提交与判定分开。** 收到后原题只读。没有回执先查，查不到仍可再查。只有[确认未收](student-exam/index.html?scene=rejected)才可重新提交原答。[重交前已收到](student-exam/index.html?scene=lateReceipt)保留一次收件。[原题失效](student-exam/index.html?scene=invalid)无法确认时，不算已交或答错。
- **跳过与未测分开。** 学生跳过属于主动选择。系统没有提供题目时显示「系统未测」。中途缺题仍可继续下一题，末题缺失不再出现下一题。三种情况均不推断学生做错。
- **输入与材料。** 沿用第五批上传范围，每张 JPG 或 PNG 不超过 32 MB，整题最多 6 张。覆盖图上作答、取消、重拍、共享、调整、仅移除一问。题图是必要条件时，加载失败保留已填项，重读后恢复提交。样板检查文本长度，实际服务端的整份作答字节与笔迹容量需单独联验。


## 4. 自查与复验

| 准则 | 本批检查结果 |
| --- | --- |
| R1 页面定位 | 开始前可调整或返回，开始后只做本次检测，结束后再看结果与提问。复测和普通检测都说明是否计入评价 |
| R2 功能合理性 | 必备题目缺失时说明可测范围。学生不接受缩减可以返回。检测中不提前讲题，跳过和中断都有可取消的确认 |
| R3 信息架构 | 范围、题单、题序、题内填写进度和报告的已交题数各有单位。每问的作答和反馈与原问对齐 |
| R4 操作效率 | 搜索、跨批勾选、返回修改都保留选择。补答定位首个漏项。讲评可直接查看某问或请老师讲当前题 |
| R5 视觉设计 | 核对蓝色主操作、次要操作、带文字的警示、分数竖排与作答区层级。重点看[横屏确认](../../../../../output/playwright/m1-student-exam-v01/S36-1024.png)和[竖屏恢复](../../../../../output/playwright/m1-student-exam-v01/S37-768.png) |
| R6 交互一致性 | 与第五批对照四种题型、混合输入、图片共享和整题提交。核对焦点、键盘、触控、后退、关闭与返回。横屏开测时拦截落到新题「传图」的第二次点击 |
| R7 状态完整性 | 检查 51 个可切换场景及场景内分支。讲评分别展示等待反馈、部分未答、证据不足、明确错误和迟到结果 |
| R8 容错恢复 | 提交状态未知时核对回执。原题变化时阻止套用草稿。单独验证重载、原页关闭、异窗中断后原页失去作答入口 |
| R9 设备可用性 | 三种视口均检查主操作可见、弹窗可操作、长内容可滚动、最后一问可达。转屏保留输入与焦点。另查五种宽高下的容器溢出 |

### 4.1 三屏验证记录

| 验证项 | 电脑 1366 × 768 | 横屏 1024 × 768 | 竖屏 768 × 1024 |
| --- | ---: | ---: | ---: |
| [场景布局](../../../../../output/playwright/m1-student-exam-v01/measurements.json) | 51 | 51 | 51 |
| [范围与题单](Stage3_Exam_Scope.md) · 源页与单文件各 | 106 | 111 | 111 |
| [作答、交卷、恢复与评审工具](../../../../../output/playwright/m1-student-exam-v01/flows.json) | 59 | 60 | 60 |
| [两个标签页](../../../../../output/playwright/m1-student-exam-v01/windows.json) · 源页与[单文件](../../../../../output/playwright/m1-student-exam-v01/windows-offline.json)各 | 12 | 12 | 12 |
| [讲评、回看与复测](Stage3_Exam_Report.md) · 源页与单文件各 | 63 | 66 | 66 |
| [源页与离线版截图一致](../../../../../output/playwright/m1-student-exam-v01/parity.json) | 6 | 6 | 6 |

表中按各脚本记录计数，全部通过。作答的 179 条含流程小结。不同脚本会覆盖同一操作，不相加作为独立用例数。对照台提供 6 个对象的 18 组前后对照。单文件抽查选择范围、首题、混合、讲评、漏答、填空 6 个场景的截图一致性。

- [补充尺寸](../../../../../output/playwright/m1-student-exam-v01/extra.json)覆盖 1440 × 900、1280 × 800、960 × 768、912 × 1368、820 × 1180，每种各扫描 51 个场景，未发现检查范围内的布局溢出。
- [专项工作台](../../../../../output/playwright/m1-student-exam-v01/bench.json)核对 18 个页面入口组合和 12 组视口切换。[第六批对照台](../../../../../output/playwright/m1-student-exam-v01/gallery.json)逐项检查前后截图、三屏切换、场景链接与评审说明。
- 横屏连点误触传图在样板中已修正。离线复验中，模拟备题结束后才读取按钮状态会错过禁用期，改在首次点击事件内取值，源页与单文件都通过。讲评脚本曾遇并行载入超时，单独复验两版均通过。

### 4.2 复验方法

本机 Chrome 159 与 Playwright。在 [验证目录](../../../../../output/playwright/m1-student-exam-v01/) 中，先用 `node pack.cjs` 生成单文件，再按下表串行执行。变更样板后须重新生成和核对，避免沿用前版截图。

| 入口 | 检查内容 |
| --- | --- |
| `node scan.cjs`、`node verify.cjs`、`node extra.cjs` | 三屏截图、正常和异常分支、补充尺寸 |
| `node scope.cjs`、`node windows.cjs`、`node report.cjs` | 先检查源页。各命令末尾再加 `DeerMind-Student-Exam-v0.1.html` 复验离线版 |
| `node parity.cjs`、`node bench.cjs` | 源页与离线版截图、专项工作台 |
| `node gallery.cjs --sync`、`node gallery.cjs` | 同步场景清单后核对三屏对照台。左侧截图生成方法见[现状采集说明](../../../../../output/playwright/m1-student-exam-v01/before/README.md) |

## 5. 评审边界与交接

- **正式实施前先核对三件事。** 同名与跨节的选择结果能否按能力标识原样传到备题服务。未提交且本页缺少照片、已有附件但预览失败、已收件三种状态能否按问区分。讲评请求能否携带当前题和原题版本，定位到正确的原答与能力。
- **本地验证范围。** 电脑使用鼠标和键盘。平板使用浏览器视口、模拟触控、转屏和可视高度变化。本地选图、输入、刷新、浏览器后退和双标签页实际操作。异窗演示只在本机交换占用状态。摄像头、备题、回执、判题、能力更新与教师回复为受控样例。正式验收需补实体平板、系统键盘、相机、真实账号、服务端提交去重、异窗占用与断网恢复。
- **本批交付。** 第五批已通过。第六批已通过评审。未修改正式代码，未部署 K3s。后续错题本评审沿用 S38 的原检测只读、按原问回看和「返回原题」规则。

## 修订记录

| 版本 | 日期 | 内容 |
| --- | --- | --- |
| v0.1 | 2026-12-30 | 新增第六批 S33–S38、F16–F19 与 F20 联查结果、校验记录和正式联验事项。 |
| v0.2 | 2026-12-30 | 登记第六批评审通过。 |
| v0.3 | 2026-12-30 | 更新跨批样板入口与复验范围，保留原逐页基线。 |
