# M1 阶段 3 · 教材选区与引用提问

> **版本**　v0.2<br>
> **文档性质**　学生端第三批 S13 逐页评审和 F07 走查证据，关联 S12、S18、S19<br>
> **状态**　已随第三批通过设计评审。正式联验待实施<br>
> **上游依据与基线**　[学生端清单](Inventory.md#student) · [材料与引用](Stage1_Global_Review.md#teacher-reference) · [学生端设计规范](Student_UI_Standard.md) · [学习室样板](Stage2_Student_Room.md)<br>
> **维护责任**　Codex 核对正式实现、样板与验证证据，用户确认方案<br>
> **评审记录**　2026-12-30 对照第一单元教材原页，核对三类引用的选择、发送和回看。第三批已通过，见[整体复查](Stage3_Student_Consistency.md)<br>
> **写作规范**　[设计文档规范](../../../../top/DeerMind_Design_Document_Standard_v1.1.md)<br>
> **更新日期**　2026-12-30<br>
> **修订说明**　同步已通过的批次状态，保留原样板和验证依据。

---

[在第 8 页选题](student-reading/index.html?scene=select) · [更换已有引用](student-reading/index.html?scene=draft) · [保留作答](student-reading/index.html?scene=selectionDraft) · [旧版引用](student-reading/index.html?scene=changed)

学生想问第 8 页的身高题，写到一半又翻回第 7 页看线段图。**发送前输入框保留身高题，发送后老师回复里仍然能找回第 8 页原题。** 选中、附到提问、发送分三步，学生只翻页时不会换掉提问对象。

## 1. S13 逐页评审

| 问题和影响 | 正式实现依据 | 样板调整及验收方法 |
| --- | --- | --- |
| P1 · 学生框了半幅图，老师收到相邻题或整幅图 | [StudyPage](../../../../../src/m1/clients/src/student/components/StudyPage.vue#L124) 拖完只取重合比例最高的教材节点，轻微交叠也可能命中，无交叠时不引用。点题时[直接通知引用](../../../../../src/m1/clients/src/student/components/StudyPage.vue#L202) | 点原页题目或用「选题」按名称定位，只高亮。也可直接拖选任意原图范围。点「引用选区」后才附到提问。微小拖动停留在框选态，允许重试或取消。缩放、跨页后查看同一选区 |
| P1 · 已有引用可能被无意替换 | [学习室](../../../../../src/m1/clients/src/student/layouts/LearningWorkspace.vue#L64) 接到选中内容后直接写入引用。[输入框](../../../../../src/m1/clients/src/student/features/conversation/StudyComposer.vue#L85) 允许移除，[发送](../../../../../src/m1/clients/src/student/layouts/LearningWorkspace.vue#L963) 至多附一份 | 选择另一处并引用时，确认再更换。取消保留原引用，移除引用保留文字。草稿与题卡作答互不覆盖，引用和提问不会代交作答 |
| P1 · 回复能够回到教材页，未必能查到学生当时圈出的部分 | [引用入口](../../../../../src/m1/clients/src/student/layouts/LearningWorkspace.vue#L1498) 按教材节点定位，不能仅据此还原任意框选 | 消息保留发送当时的对象。回复不抢占当前阅读页。由学生打开引用，选区中心应进入可见区域。旧版找不到同一处内容，保留提问，可留在当前页或打开当前目录 |
| P2 · 竖屏整页下题目很小，点选易串题 | 第 8 页第 3、4 题紧邻，第 4 题仅占页高约 7%。直接扩大点击范围可能遮住邻题 | 三屏都有「选题」列表，按名称选择或自己框选。检查原页可点区域大小、重合情况和列表选择后的高亮位置 |

**实施约束。** 教材引用须能区分整页、题目和自由选区。自由选区按原页尺寸保存相对位置，与该页及版本共同定位。能力和错题保留原对象身份，不能只存筛选结果中的第几行。实施时需要验证消息经服务端保存和重载后仍指向同一对象。

## 2. F07 交互复验

| 场景 | 重放步骤与核对点 |
| --- | --- |
| [点题和反向框选](student-reading/index.html?scene=select) | 在第 8 页输入半句话，放大、翻页、最大化再还原。取消框选，再点身高题并引用。尝试换成长颈鹿题，取消后查回身高题。移除，右下往左上拖选，附到提问，翻到第 7 页，收起再打开，平板横竖切换。发送，点老师引用查回第 8 页和同一选区 |
| [更换成功](student-reading/index.html?scene=draft) | 放大第 2 页，框选，确认更换。翻页，点草稿引用回原处。移除引用后选「平均分成 3 份」并发送，老师回复与所选方法一致 |
| [未交作答](student-reading/index.html?scene=selectionDraft) | 在答题框写一半，输入提问，框选并发送，回看选区。原作答仍可继续输入 |
| [能力](student-reading/index.html?scene=skills) | 选第一节，选理解方面，点卡片正文回到整项，引用、移除并重新引用。改筛选后发送，点回复找回同一整项能力 |
| [带图错题](student-reading/index.html?scene=keep) | 已有提问时试用「讲一讲」，先取消，再保留文字并引用。移除，搜「方格」并筛选填空题，引用「算一算」，改变筛选再翻书。发送，点老师引用回同一题，放大核对第 6 页的图。[另验错题默认练同类题](student-reading/index.html?scene=wrong) |
| [断网](student-reading/index.html?scene=offline) · [只读](student-reading/index.html?scene=closed) | 断网期间不能发，翻页、重连保留原稿和引用，不自动发送。已结束的学习记录中不可引用提问 |

## 3. 核对范围与结论

[原页对照图](../../../../../output/playwright/m1-student-reading-v01/selection-pages.png) 取第一单元 9 张原图，均为 1087 × 1536。逐张看纸页号，印刷第 2 至 10 页对应本组文件 005.jpg 至 013.jpg。这个偏移只用于核对本组样例。重点看第 2 页两个方法的完整算式、第 6 页填空题的方格图和第 8 页身高题与长颈鹿题的分界。

样板复验中发现第 2 页「平均分成 3 份」沿用了「每份有 2 格」的两份题回复。已调整示例回复，并对照[原现象](../../../../../output/playwright/m1-student-reading-v01/selection-draft-issue-1366.png)和[复验结果](../../../../../output/playwright/m1-student-reading-v01/selection-draft-p2-1366.png)。

| 视口 | 操作与检查数 | 截图 |
| --- | --- | --- |
| 电脑 1366 × 768 | 鼠标点击、拖动和键盘选题，共 169 项 | [更换引用](../../../../../output/playwright/m1-student-reading-v01/selection-draft-p2-1366.png) · [旧版处理](../../../../../output/playwright/m1-student-reading-v01/selection-changed-old-1366.png) |
| 平板横屏 1024 × 768 | 模拟触控点按、拖动和横竖切换，共 172 项 | [未交作答](../../../../../output/playwright/m1-student-reading-v01/selection-selectionDraft-answer-1024.png) · [原图](../../../../../output/playwright/m1-student-reading-v01/selection-keep-photo-1024.png) |
| 平板竖屏 768 × 1024 | 模拟触控点按、拖动和横竖切换，共 172 项 | [按名称选题](../../../../../output/playwright/m1-student-reading-v01/selection-first-list-768.png) · [发送后看选区](../../../../../output/playwright/m1-student-reading-v01/selection-select-revisit-768.png) · [查看能力](../../../../../output/playwright/m1-student-reading-v01/selection-skills-source-768.png) |

Chrome 159 本地源页与离线版各 513 项断言通过，覆盖本条流程的 10 个样板场景。三屏均从「选题」核对 9 页共 14 组示例定位。分别在正常阅读、放大和有未交作答时反向拖动，在本组 9 次拖选中，按拖动起止位置推算的框与实际选框各边差异均小于原图 1 像素。再从消息或输入框定位，所选范围一致且中心可见。页面无未捕获脚本异常，未请求外网。

[脚本](../../../../../output/playwright/m1-student-reading-v01/selection.cjs) · [源页记录](../../../../../output/playwright/m1-student-reading-v01/selection.json) · [离线复验](../../../../../output/playwright/m1-student-reading-v01/selection-offline.json)。在脚本目录使用可加载 Playwright 的 Node 环境运行 `node selection.cjs`。可追加单文件路径复验离线版。

**验证边界。** 使用浏览器输入事件与页面可见结果核对流程。平板使用 Chrome 的触控模拟，未在实体平板上操作。断网、旧版引用与老师回复均由样板模拟，不覆盖线上消息存储、服务端材料解析、教材版本切换或真实 AI 回复。

## 修订记录

| 版本 | 日期 | 变更 |
| --- | --- | --- |
| v0.1 | 2026-12-30 | 记录 S13 与 F07 的三类材料引用、草稿保护、旧版处理和三屏复验依据 |
| v0.2 | 2026-12-30 | 同步第三批设计评审通过状态。 |
