# M1 阶段 3 · 选择检测范围与确认题单

> **版本**　v0.2<br>
> **文档性质**　学生端第六批 S33、S34 逐页评审及 F16 验证依据<br>
> **状态**　第六批样板已通过评审。未修改正式代码<br>
> **上游依据与基线**　[页面和流程清单](Inventory.md#student) · [学生端规范](Student_UI_Standard.md#exam-entry) · [阶段 1 的 G05](Stage1_Global_Review.md#phase-one-review) · [正式检测样板](Stage2_Student_Detection.md) · [长列表](Student_Long_Lists.md) · [评审规范](Review_Standard.md)<br>
> **维护责任**　Codex 核对正式实现、交互样板与验证结果，用户确认设计<br>
> **评审记录**　2026-12-30 复查同名能力、跨节去重、范围调整、缺题与连续点按<br>
> **写作规范**　[设计文档规范 v1.1](../../../../top/DeerMind_Design_Document_Standard_v1.1.md)<br>
> **更新日期**　2026-12-30<br>
> **修订说明**　首次记录 S33、S34 和 F16 的正式组件差异、样板操作和验证边界。

---

建议先试[同名能力](student-exam/index.html?scene=scope)。按能力搜「计算」，第一节要找出相等的算式，第二节要用乘倒数法计算。只勾第一行，核对「已选 1 项能力」。两行都选后准备题单，检查题单能否看出两道题分别要测什么。再点「调整范围」，去掉第一行，确认开始后第一题应是乘倒数法的填空题。

## 1. 逐页核对

| 编号与优先级 | 正式实现和影响 | 本批样板与实施要求 |
| --- | --- | --- |
| S33-01 · P2　同名能力一起打勾，跨节归属丢失 | [选择器](../../../../../src/m1/clients/src/student/features/conversation/ScopePicker.vue#L25)按名称切换，[交给老师的请求](../../../../../src/m1/clients/src/student/layouts/LearningWorkspace.vue#L491)也是文字。受控样本中[只点第一行，两行都勾选，计数为 1](../../../../../output/playwright/m1-student-exam-v01/before/same-name-1366.png)。[教材任务合并](../../../../../src/m1/clients/src/student/components/BookReader.vue#L229)后只保留首次出现的章节，导致[四节只显示三节](../../../../../output/playwright/m1-student-exam-v01/before/S33-1366.png) | 保留每项能力归属的所有章节。按任务和版本识别，同名项附章节和具体要求。先限制到当前学习目标，再搜索和分批展示。三种入口共用所选范围，学生可在备题前查看已选项。正式请求应携带明确身份，文本有歧义时先澄清 |
| S33-02 · P2　调整题单时要重新选 | [打开选择器](../../../../../src/m1/clients/src/student/features/conversation/ScopePicker.vue#L20)会清空选择。原有能力多选仅支持名称过滤，按章节点一项就发送范围 | 调整时保留勾选和已指定的方面。由选择器进入的题单还保留筛选词、批次和位置。依[已确认规则](Student_UI_Standard.md#long-lists)每批 20 项。全选写明目标内总数，搜索命中一项也不会把全选含义改成当前结果 |
| S34-01 · P2　无法从题单核实实际方面 | [确认层](../../../../../src/m1/clients/src/student/features/conversation/DetectionPlanCard.vue#L36)显示主题和总题数。[五题样例](../../../../../output/playwright/m1-student-exam-v01/before/S34-1366.png)看不出各测哪一方面、结果用于什么。[服务端](../../../../../src/m1/server/src/deermind/spaces/interaction/detection_preparation.py#L451)按任务标题去重后给出主题，同名项可能被合并 | 每项列出具体要求、实际方面、题量或缺题。单项区分「老师为你选了理解」和「你指定了理解」。说明结果计入能力评价、关页后不能续答。部分缺题由学生明确选择是否只测有题部分，全部缺题不给开测按钮 |
| S34-02 · P2　已有题单与新请求需分清 | [当前题单](../../../../../src/m1/clients/src/student/layouts/LearningWorkspace.vue#L1536)核对活动、题单和版本。[首页入口](../../../../../src/m1/clients/src/student/layouts/LearningWorkspace.vue#L1277)打开选择器时未单独展示旧题单去向。[调整请求](../../../../../src/m1/clients/src/student/layouts/LearningWorkspace.vue#L495)遇到草稿会聚焦输入框，学生不容易知道如何保留草稿继续 | 先看原题单明细，找回再确认，或明确放弃后重新选择。学习室保护原草稿，检测请求只预填，发送由学生决定。准备中只能取消，待确认时可以暂不开始。保留[开测请求去重](../../../../../src/m1/clients/src/student/layouts/LearningWorkspace.vue#L1076)并防止连点误触新页面 |

**G05 的证据边界。** [三屏受控记录](../../../../../output/playwright/m1-student-exam-v01/before/checks.json)复现了选择器的显示和勾选问题。[服务端范围处理](../../../../../src/m1/server/src/deermind/spaces/interaction/detection_plans.py#L52)仍按当前目标过滤，并按任务、版本和方面去重。本次没有向正式服务备题。只选一节时能否按学生指定的身份出题，须联验请求、实际题单和首题，不能据此认定已经越界出题。

## 2. F16 可复验路径

| 入口 | 操作和预期 |
| --- | --- |
| [从首页测一测](student-exam/index.html?scene=home) | 搜「二」并勾选第二节，清空搜索后再选「整理与复习」。判断商的大小属于两节，合计三项。第三节唯一的能力也已包含。点「已选 3 项能力」查看明细，返回后准备题单。取消准备应回到首页，迟到结果不打开确认层 |
| [只选第一节的目标](student-exam/index.html?scene=subset) | 按章节只有第一节，按能力搜「计算」只有等值算式，自己说「我想测乘倒数法」没有匹配。按能力再搜「相等」，全选目标内两项，题单仍限第一节 |
| [自己说](student-exam/index.html?scene=scope) | 输入「我想测圆的面积」，不能准备题单。改成「我想测分数除法的计算」，先从两项中勾选。另试「我想测平均分的理解」，选中后只准备理解 |
| [45 项能力](student-exam/index.html?scene=scopeLong) | 勾第一项「分数除法解决生活情境问题」，搜「检验分配」勾末项，清空搜索。断网加载更多，重连后重试，依次显示 20、40、[45 项](../../../../../output/playwright/m1-student-exam-v01/scope-last-768.png)。点已选项再返回，位置保留。搜「余量」，全选目标内 45 项，准备后 5 项有题、40 项缺题。可滚动核对最后一项 |
| [能力卡](student-exam/index.html?scene=room) · [已有草稿](student-exam/index.html?scene=draft) | 整项请老师选择，再试指定理解，均须发送后核对题单。另选独立，演示该方面无题，不能拿理解题替代。有草稿时先取消，或保留原话填写请求。暂不开始后原话仍在 |
| [已有题单](student-exam/index.html?scene=pending) · [到期复测](student-exam/index.html?scene=due) | 已有题单先核对五项，再找回确认或放弃另选。复测只含乘倒数法的独立，确认前可退出。到期时间与提醒的其他路径见[第四批](Stage3_Retest_Evidence.md) |
| [缺一题](student-exam/index.html?scene=part) · [理解全部缺题](student-exam/index.html?scene=none) | 部分缺题时，调整仍保留五项。选「只测这 4 项」，开测后不含缺题项。指定理解缺题时不出现开测按钮，重试模拟恢复供题，仍只有理解 |
| [准备失败](student-exam/index.html?scene=failed) · [题单过期](student-exam/index.html?scene=expired) | 不能用旧题单开始。重试时模拟断网，原范围保留。恢复网络后重试，核对五题再开始。确认前网络断开时不能开测，重连不代为开始 |

## 3. 验证记录与边界

[复验脚本](../../../../../output/playwright/m1-student-exam-v01/scope.cjs)在本机 Chrome 159 中按三个主尺寸操作。键盘检查 Tab、Shift + Tab、空格、Esc、焦点返回和长题单滚动。平板使用触屏模拟，检查列表滑动、旋转与缩小可见高度。横屏最初连点开测，第二下会[误开第一题的传图弹窗](../../../../../output/playwright/m1-student-exam-v01/scope-before-repeat-1024.png)。样板在核对开测期间保留原层并禁用按钮，复验时同时核对开测次数及第一题没有误开弹窗。

| 视口与操作 | 源页面 | 离线单文件 | 截图 |
| --- | ---: | ---: | --- |
| 1366 × 768 鼠标与键盘 | 106/106 | 106/106 | [同名勾选](../../../../../output/playwright/m1-student-exam-v01/scope-same-name-1366.png) · [同名题单](../../../../../output/playwright/m1-student-exam-v01/scope-same-plan-1366.png) |
| 1024 × 768 横屏触控 | 111/111 | 111/111 | [跨节选择](../../../../../output/playwright/m1-student-exam-v01/scope-chapters-1024.png) · [部分缺题](../../../../../output/playwright/m1-student-exam-v01/scope-part-1024.png) |
| 768 × 1024 竖屏触控 | 111/111 | 111/111 | [先澄清](../../../../../output/playwright/m1-student-exam-v01/scope-clarify-768.png) · [仅测理解](../../../../../output/playwright/m1-student-exam-v01/scope-draft-768.png) · [全部缺题](../../../../../output/playwright/m1-student-exam-v01/scope-none-768.png) |

[源页面记录](../../../../../output/playwright/m1-student-exam-v01/scope-source.json) · [离线记录](../../../../../output/playwright/m1-student-exam-v01/scope.json)。在脚本目录运行 `node scope.cjs` 检查源页，运行 `node scope.cjs DeerMind-Student-Exam-v0.1.html` 检查[离线单文件](../../../../../output/playwright/m1-student-exam-v01/DeerMind-Student-Exam-v0.1.html?scene=home)。两版均使用合成目标和预设题目，每项至多一道仅为示例。自己说用样例词匹配。模拟的备题、网络与过期状态不验证真实模型理解、服务端取消、并发幂等、实际题库供给和评价写入。未用实体平板或系统软键盘。

## 修订记录

| 日期 | 版本 | 记录 |
| --- | --- | --- |
| 2026-12-30 | v0.1 | 新增 S33、S34、F16 的差异、复验步骤和三屏记录 |
| 2026-12-30 | v0.2 | 登记第六批评审通过。 |
