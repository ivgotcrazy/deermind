# M1 阶段 3 · 教材能力卡与出处

> **版本**　v0.2<br>
> **文档性质**　学生端第三批 S15、S16 逐页评审及 F06、F07 的能力相关路径<br>
> **状态**　已随第三批通过设计评审。正式联验待实施<br>
> **上游依据与基线**　[页面和流程清单](Inventory.md#student) · [学生端规范](Student_UI_Standard.md#room-cards) · [评审规范](Review_Standard.md) · [已通过的学习室](Stage2_Student_Room.md)<br>
> **维护责任**　Codex 核实证据与样板，用户确认方案<br>
> **评审记录**　2026-12-30 对照第一单元样例核对教材与能力项、能力项与聊天之间的往返。第三批已通过，见[整体复查](Stage3_Student_Consistency.md)<br>
> **写作规范**　[设计文档规范 v1.1](../../../../top/DeerMind_Design_Document_Standard_v1.1.md)<br>
> **更新日期**　2026-12-30<br>
> **修订说明**　同步已通过的批次状态，保留原样板和验证依据。

---

## 1. 从当前实现到已评方案

学生在学习室需要回答三个问题。正在看哪项能力，自己的哪一方面需要练习，怎样回到教材看原例。保持已经确认的紧凑卡片及分项操作，能力详情和评价依据的深入查看留在学习档案。

| 编号 | 当前实现中可查的依据 | 样板取舍及正式实施时要守住的边界 |
| --- | --- | --- |
| S15 | [能力详情](../../../../../src/m1/clients/src/student/features/book/BookTaskDetail.vue#L150)区分要求与评价信息，另有[当前目标未选取](../../../../../src/m1/clients/src/student/features/book/BookTaskDetail.vue#L204)的说明 | 卡片直接显示名称、能力要求、整体状态和教材出处。从教材目录进入指定范围，清除上次的状态筛选和分项选择。跨节能力在各节可见，单元按同一能力计一次。目标外可引用、讲解、练习，明确说明不计入目标且不检测。 |
| S16 | [评价匹配](../../../../../src/m1/clients/src/student/features/book/taskProgress.ts#L22)核对对象、版本与评价依据。[评价凭据](../../../../../src/m1/clients/src/student/features/book/AspectEvidence.vue#L59)区分方面与证据。[概率说明](../../../../../src/m1/clients/src/student/features/book/BookTaskDetail.vue#L218)涉及估算与未评方面的初始值 | 只在当前适用且有依据的方面显示概率。旧方法记录不能直接充当当前评价，无有效记录不展示初始概率。只在对应方面到期时提示复测。屏蔽当前能力未启用的方面。 |
| S15、S16 | [教材阅读组件](../../../../../src/m1/clients/src/student/components/BookReader.vue#L86)处理读取失败或资料不完整 | 分开处理整组读取失败、评价读取失败、局部资料缺失、有效空结果。只重试受影响内容，保留原筛选和提问。正常卡片不受缺失卡片牵连。 |

上表的现状来自正式源码阅读。以下是样板中的交互验证。未用真实服务确认评价数据、正式检测出题或网络重试。

## 2. 逐项复核路径

| 样例 | 操作与可观察结果 |
| --- | --- |
| [整项与方面](student-reading/index.html?scene=skills) | 整项可以引用、讲解、练习、检测。选中独立或迁移后只留练习、检测。选择理解还可讲解。再点所选方面或卡片非操作区回到整项。切换不增加卡片高度。 |
| [跨节出处与复测](student-reading/index.html?scene=due) | 在第二节选择「用乘倒数法计算分数除法」的独立，只有该方面显示复测。分别打开第 2、4 页出处并返回，仍在第二节且选中独立。改选理解显示常规检测。 |
| [后批返回](student-reading/index.html?scene=skillLater) | 未评价的 18 项先显示 10 项，再加载 8 项。选中第 18 项的独立，打开第 6 页，平板旋转后返回，核对原筛选、已加载数量、选中方面及卡片可见性。再从目录切第二节显示全部 14 项，切全单元显示 30 项。 |
| [多方面未评价](student-reading/index.html?scene=unrated) · [缺少单方面证据](student-reading/index.html?scene=skillEstimate) · [旧方法](student-reading/index.html?scene=skillOld) | 方面由能力定义决定。有记录时可读到估算说明，未评价时仍可选中并检测。旧结果不冒充当前概率，不沿用旧的到期标记。 |
| [目标外](student-reading/index.html?scene=skillOutside) | 单独模拟 1 项未纳入目标的能力。可以练习，不进入评价。看单元汇总时与目标内 30 项分列。 |
| [无匹配项](student-reading/index.html?scene=skillEmpty) · [资料不全](student-reading/index.html?scene=skillMissing) | 有效空结果可清除条件。资料缺失不编造能力要求，不提供依赖缺失信息的操作。仍可查阅已知出处，恢复后留在对应章节。 |
| [列表读取失败](student-reading/index.html?scene=skillListError) · [评价读取失败](student-reading/index.html?scene=skillError) | 列表恢复时保留已写的提问。评价失败时保持原筛选，不报为未评价或零项。断网重试仍可恢复，联网后重试看到原条件匹配的能力。 |
| [引用与更换](student-reading/index.html?scene=skills) · [迁移检测](student-reading/index.html?scene=targeted) | 输入草稿，依次引用两项能力，取消替换后保留原引用，确认后只有一个引用。移除引用保留草稿。选定迁移再点测一测只预填问题和所选范围，确认发送后才请求该项迁移检测。 |

## 3. 验证记录

使用 [Chrome 走查脚本](../../../../../output/playwright/m1-student-reading-v01/skills.cjs)运行本地源页。每种尺寸核对 16 个场景及 33 项交互断言，[记录](../../../../../output/playwright/m1-student-reading-v01/skills-source.json)合计 48 个布局检查、99 项交互断言，未发现失败。每种尺寸的交互断言包含一次全量卡片检查，通过页面脚本遍历 30 张目标能力卡的 83 个有效方面组合，核对分项选择、操作范围及高度。具体往返路径使用鼠标或模拟触控，未在实体平板核验。

| 屏幕 | 输入 | 重点截图 |
| --- | --- | --- |
| 1366 × 768 | 鼠标 | [评价暂时读不到](../../../../../output/playwright/m1-student-reading-v01/skills-skillError-1366.png) |
| 1024 × 768 | 触控 | [旧方法与当前状态](../../../../../output/playwright/m1-student-reading-v01/skills-skillOld-1024.png) |
| 768 × 1024 | 触控 | [目标外卡片](../../../../../output/playwright/m1-student-reading-v01/skills-skillOutside-768.png) · [后批出处](../../../../../output/playwright/m1-student-reading-v01/skills-later-768.png) |

## 修订记录

| 版本 | 日期 | 说明 |
| --- | --- | --- |
| v0.1 | 2026-12-30 | 建立 S15、S16 走查记录，等待学生端第三批样板评审。 |
| v0.2 | 2026-12-30 | 同步第三批设计评审通过状态。 |
