# M1 UI 和交互优化专项

> **版本**：v0.94<br>
> **文档性质**：优先开展的两端体验专项，独立规划、实施和验收，与质量专项共享问题线索<br>
> **状态**：阶段 0–5 已定稿，阶段 6 已通过，阶段 7 已部署并阶段性交接，阶段 8 未签收。<br>
> **上游依据与基线**：[M1 产品与技术质量优化专项](../M1_Quality_Review.md) · [M1 设计目录](../../design/README.md) · 交接标签 `m1-ui-checkpoint-1`（445261d）<br>
> **维护责任**：Codex 维护清单和证据，用户确认关键取舍与设计定稿<br>
> **评审记录**：2026-12-30 用户通过 J01–J04，阶段 0–5 设计定稿。阶段 6 已确认学习室统一引用机制和普通检测完成复测的条件<br>
> **写作规范**：[设计文档规范 v1.1](../../../../top/DeerMind_Design_Document_Standard_v1.1.md)<br>
> **更新日期**：2026-12-31<br>
> **修订说明**：交接阶段 7 原环境成果和未验项，登记下一轮同版验收入口。<br>

---

**[阶段 7 交接与阶段 8 待验项](../../engineering/implementation/UI_Interaction_Implementation.md#checkpoint)** · [质量增量评审](../M1_Quality_Review.md#delta)　[实施边界与影响](../../engineering/implementation/UI_Interaction_Implementation.md) · [统一引用](#room-reference) · [普通检测与复测](#retest-evidence) · [实施批次](../../engineering/implementation/UI_Interaction_Implementation.md#batches) · [验收条件](../../engineering/implementation/UI_Interaction_Implementation.md#acceptance)

**阶段 5 · [设计定稿](Stage5_Joint_Review.md#freeze)，四项整改已通过**　[整改结论](Stage5_Joint_Review.md#joint-fixes) · [三屏对照与样板入口](../../../../../output/playwright/m1-joint-review-v02/index.html)

**阶段 5 · 整改前的联合评审**　[评审结论与复验条件](Stage5_Joint_Review.md) · [六条流程三屏对照](../../../../../output/playwright/m1-joint-review-v01/index.html) · [逐步走查](index.html#F58)

**阶段 4 · 管理端整体整改已通过**　[整改记录](Stage4_Admin_Regression.md) · [三屏前后对照](../../../../../output/playwright/m1-admin-consistency-v02/index.html)

**整改前的复查**　[复查结论与优先级](Stage4_Admin_Consistency.md) · [三屏问题与跨页对照](../../../../../output/playwright/m1-admin-consistency-v01/index.html)。覆盖九批 A01–A78，按 F28–F57 检查流程衔接。

**阶段 4 · 管理端第九批已通过**　[AI 模型管理逐页结论](Stage4_Admin_AI.md) · [本地交互样板](admin-ai/index.html) · [三屏前后对照](../../../../../output/playwright/m1-admin-ai-v01/index.html#A69-1366) · [现状证据](Stage4_AI_Baseline.md)。覆盖 A69–A78、[F55](index.html#F55)、[F56](index.html#F56)、[F57](index.html#F57)。

**阶段 4 · 管理端第八批已通过**　[学习空间逐页结论](Stage4_Admin_Spaces.md) · [本地交互样板](admin-spaces/index.html) · [三屏前后对照](../../../../../output/playwright/m1-admin-spaces-v01/index.html#A63-1366) · [现状证据](Stage4_Spaces_Baseline.md)。覆盖 A63–A68、[F53](index.html#F53)、[F54](index.html#F54)。

**阶段 4 · 管理端第七批已通过**　[学习目标逐页结论](Stage4_Admin_Targets.md) · [本地交互样板](admin-targets/index.html) · [三屏前后对照](../../../../../output/playwright/m1-admin-targets-v01/index.html#A56-1366) · [现状证据](Stage4_Targets_Baseline.md)。覆盖 A56–A62、[F51](index.html#F51)、[F52](index.html#F52)。

**阶段 4 · 管理端第六批已通过**　[课程题库与错题归属审核逐页结论](Stage4_Admin_Questions.md) · [本地交互样板](admin-questions/index.html) · [三屏前后对照](../../../../../output/playwright/m1-admin-questions-v01/index.html#A45-1366) · [现状证据](Stage4_Questions_Baseline.md)。覆盖 A45–A55、F47–F50，联查 [F61](index.html#F61)。

**阶段 4 · 管理端第五批已通过**　[基准题审核逐页结论](Stage4_Admin_Anchors.md) · [本地交互样板](admin-anchors/index.html) · [三屏前后对照](../../../../../output/playwright/m1-admin-anchors-v01/index.html#A41-1366) · [现状证据](Stage4_Anchors_Baseline.md)。覆盖 A41–A44、F44–F46。

**阶段 4 · 管理端第四批已通过**　[领域模型、知识与任务逐页结论](Stage4_Admin_Models.md) · [本地交互样板](admin-models/index.html) · [三屏前后对照](../../../../../output/playwright/m1-admin-models-v01/index.html#A27-1366) · [现状证据](Stage4_Models_Baseline.md)。覆盖 A27–A40、F38–F43，关联 A18。

**阶段 4 · 管理端第三批已通过**　[教材解析逐页结论](Stage4_Admin_Editions.md) · [本地交互样板](admin-editions/index.html) · [三屏前后对照](../../../../../output/playwright/m1-admin-editions-v01/index.html#A19-1366) · [现状证据](Stage4_Editions_Baseline.md)。覆盖 A16–A26、F34–F37，沿用已通过的阶段 2 教材解析样板。

**阶段 4 · 管理端第二批已通过**　[教材原件逐页结论](Stage4_Admin_Original.md) · [本地交互样板](admin-original/index.html) · [三屏前后对照](../../../../../output/playwright/m1-admin-original-v01/index.html#A14-1366) · [现状证据](Stage4_Original_Baseline.md)。覆盖 A11–A15、F32–F33，联查 A10 及学习目标的查看教材入口。

**阶段 4 · 管理端第一批已通过**　[入口、领域与课程逐页结论](Stage4_Admin_Entry.md) · [本地交互样板](admin-entry/index.html) · [三屏前后对照](../../../../../output/playwright/m1-admin-entry-v01/index.html) · [现有实现与复现记录](Stage4_Entry_Baseline.md)。覆盖 A01–A10 和 F28–F31，其他模块只查导航与返回。

**阶段 3 · 学生端跨页整改已通过**　[复验报告](Stage3_Student_Consistency.md) · [三屏整改前后对照](../../../../../output/playwright/m1-student-cross-v02/index.html) · [学生端规范 v0.17](Student_UI_Standard.md#cross-student)。覆盖 S01–S48 和 F01–F27。下列逐批附件保留原评审快照，新样板从报告或工作台进入。

**阶段 3 · 学生端第七批**　[三屏前后对照](../../../../../output/playwright/m1-student-notebook-v01/index.html) · [错题本交互样板](student-notebook/index.html) · [逐页评审记录](Stage3_Student_Notebook.md)。S39–S48 与 F21–F27 已通过。

**阶段 3 · 学生端第六批**　[三屏前后对照](../../../../../output/playwright/m1-student-exam-v01/index.html) · [正式检测与讲评交互样板](student-exam/index.html) · [逐页评审记录](Stage3_Student_Exam.md)。S33–S38 与 F16–F19 已通过，联查 F20。

**阶段 3 · 学生端第五批**　[三屏前后对照](../../../../../output/playwright/m1-student-practice-v01/index.html) · [随堂练习与作答交互样板](student-practice/index.html) · [逐页评审记录](Stage3_Student_Practice.md)。S24–S32 与 F11–F15 已通过。

**阶段 3 · 学生端第四批**　[三屏前后对照](../../../../../output/playwright/m1-student-study-v01/index.html) · [学习室与复测交互样板](student-study/index.html) · [逐页评审记录](Stage3_Student_Study.md)。S18–S23 与 F09、F10、F20 已通过。

**阶段 3 · 学生端第三批**　[三屏前后对照](../../../../../output/playwright/m1-student-reading-v01/index.html) · [教材与能力交互样板](student-reading/index.html) · [逐页评审记录](Stage3_Student_Reading.md)。S12–S17 与 F06–F08 已通过。

**已通过 · 学生端长列表**　[直接体验 19 个场景](student-lists/index.html) · [规范](Student_UI_Standard.md#long-lists) · [逐页检查与三屏结果](Student_Long_Lists.md)。入口、首页、档案与检测 v0.2，学习室 v0.6 已通过，前版对照图保留为历史依据。

**阶段 3 · 学生端第二批**　[逐页评审记录](Stage3_Student_Archive.md) · [首页与学习档案交互样板](student-archive/index.html) · [原版三屏前后对照](../../../../../output/playwright/m1-student-archive-v01/index.html)。S01、S06 空间内切换和 S07–S11 已通过。

**阶段 3 · 学生端第一批**　[逐页评审记录](Stage3_Student_Entry.md) · [登录、确认与学习空间交互样板](student-entry/index.html) · [原版三屏前后对照](../../../../../output/playwright/m1-student-entry-v01/index.html)。S02–S05 与 S06 的空间、账号、连接部分已通过。

**管理端表格复核**　[15 个页面三屏对照](../../../../../output/playwright/m1-admin-table-review/index.html) · [表格规范](Admin_UI_Standard.md#table-spacing) · [检查记录与验证范围](Admin_UI_Standard.md#table-review)。本次仅调整样板，沿用原有入口。

**阶段 2 收尾 · A55 错题归属审核与裁决 v0.1 已通过**　[打开离线样板](../../../../../output/playwright/m1-admin-scope-v01/DeerMind-Admin-Scope-v0.1.html) · [工作区入口](admin-scope/index.html) · [走查方法与评审边界](Stage2_Admin_Scope.md)。[首页](Stage2_Student_Home.md)、[学习室](Stage2_Student_Room.md)、[正式检测作答](Stage2_Student_Detection.md)、[教材解析](Stage2_Admin_Parsing.md)和[课程题库](Stage2_Admin_Bank.md)样板已通过。[两端全局评审](Stage1_Global_Review.md#phase-one-review)、[学生端规范 v0.17](Student_UI_Standard.md)、[管理端规范 v0.10](Admin_UI_Standard.md)继续作为基线。

**[D2 首页四区内容](Stage1_Global_Review.md#home)已确认。** 首页视觉优先级已确认为 **成长感知 → 学习状态 → 学习引导 → 自主学习**。通过[一级菜单](Stage1_Global_Review.md#student-navigation)可从首屏一步进入学习室，首页可以直接提问。[成长感知主卡](Stage1_Global_Review.md#growth)按[寄语规则](Student_Learning_Motivation.md#greeting)反馈一条有依据的学习事实，普通问候使用预设文案。[学习概况](Stage1_Global_Review.md#learning-state)展示已评价项数及其中已达标、待加强、暂无法判断的项数，分别与 7 天前比较。未评价项数单列，点击状态可查对应能力，首页不单独展示具体能力列表。

M1 暂时取消首页教师建议，保留教学活动中的建议。[学习引导](Stage1_Global_Review.md#learning-guidance)只保留三个独立入口。[「接着学」](Stage1_Global_Review.md#resume)按根活动树展示和计数，默认展示最近一条，点击恢复实际断点。[每日挑战](Stage1_Global_Review.md#daily-challenge)是独立的根教学活动，用一道随堂练习巩固已学能力，不计入能力评价。挑战进行中切回学习室可继续，当天暂停后可从挑战卡或学习记录恢复，不计入首页「接着学」，次日不再续做。完成后当天保留卡片。[复测提醒](Stage1_Global_Review.md#retest)只展示一项，学生可暂缓或确认题单后开测。三项都没有时隐藏整个学习引导区，[自主学习区](Stage1_Global_Review.md#self-directed)自然上移。常驻一个提问输入框和「看教材」「测一测」两个快捷入口。

[首页整体复审](Stage1_Global_Review.md#home-review)的两项决定和四项优化已确认。一级菜单按首页、学习室、错题本、学习档案排列。点击「学习室」返回当前学习现场。首页取消重复按钮，直接发送才开启独立自由交谈。学习室不设「新对话」按钮。每日挑战沿用同一套活动切换规则。首页与明细统一状态和计数，复测按具体方面说明，「明天再说」按本空间自然日跨设备生效。紧凑布局须通过电脑和平板横竖屏的首屏验收。见[工作台](index.html#global)和[协作与阶段转换](Stage1_Global_Review.md#next)。

[学习室双面板](Stage1_Global_Review.md#study-room)保留材料和对话。M1 先面向六年级学生。[教材、能力项和错题本](Stage1_Global_Review.md#study-materials)共用引用操作，能力与错题使用[紧凑卡片](Student_UI_Standard.md#room-cards)。能力卡按任务定义展示已启用的方面，未评价仍可选，有依据才显示掌握概率。点某方面只切换操作，不展开卡片。学生可指定检测方面或让老师选择。只在已到期的方面标「待复测」，保持不单列。对话中可直接问进度、表达去留，快捷回复随内容变化。[小鹿老师的发言](Student_UI_Standard.md#room-messages)承载练习题卡，提交后原答留在卡上，老师另发讲评。[教师引用](Stage1_Global_Review.md#teacher-reference)由学生点击后打开。

**[子专题 · 学生学习激励机制](Student_Learning_Motivation.md)**　已确认按学习空间独立累计。首页展示本空间的学习天数，[学习记录与学习日历](Stage1_Global_Review.md#records-calendar)共用一个页签。左侧月历按日期筛选右侧记录，跨天继续同一次学习只列一条。M1 不引入连续打卡，自主阅读教材暂不计入。[每日挑战](Student_Learning_Motivation.md#challenge)只做巩固，当前空间没有学习记录时不提供。已确认三类轮换和去重规则。[学习足迹、错题攻克、本领达标](Student_Learning_Motivation.md#feedback)采用固定门槛。获得时简短庆祝，首页显示最近徽章，学习档案的[「我的成就」](Stage1_Global_Review.md#achievements)按三类展示徽章，每类只提示下一档的进度。见[第一单元场景](Student_Learning_Motivation.md#example)、[累计打卡规则](Student_Learning_Motivation.md#rules)与[整体复审](Student_Learning_Motivation.md#review)。

**[D1 已确认](Stage1_Global_Review.md#d1)**　学习档案中的学习目标和教材目录共用前端统计逻辑，沿用现有 API。跨节能力在每个相关小节各计一次，在单元合计中只计一次。

**[学习档案的分工](Stage1_Global_Review.md#archive-mastery)已确认。** 学习目标展示全部目标能力及要求。掌握情况提供多维统计和具体能力状态，两个页签共用能力详情。[整体、章节、评价方面和时间](Stage1_Global_Review.md#mastery-statistics)按数量、分布条和数量变化展示，不显式展示达标率。[掌握情况](Stage1_Global_Review.md#mastery-layout)默认看整体，可切到按章节、按评价方面查看。三种视图共用一个能力列表。学习档案在能力详情展示分项掌握概率，与学习室能力卡使用同一份结果。

**[跨页面切换与返回](Stage1_Global_Review.md#student-return)已确认。** 本次使用同一学习空间时，切换菜单保留现场，指定入口按本次选择打开，点「返回」回到来源位置。业务结果始终取最新值。从错题本回看原检测只保留「返回原题」，要继续当前学习可点「学习室」。见[学生端整体复审](Stage1_Global_Review.md#student-navigation-review)。

**[D3 管理端全局评审](Stage1_Global_Review.md#admin-navigation)的全局取舍已确认。** 已确认保留全局「学习目标」菜单，支持从指定的已发布领域模型创建目标。[侧栏顺序与命名](Stage1_Global_Review.md#admin-menu-groups)已确认。依据[现状核查](Stage1_Global_Review.md#admin-consistency)完成[管理端设计规范研究与取舍建议](Admin_Design_Study.md)。[基础视觉](admin-visual/index.html#bank/desk/compare)、[全局布局](admin-layout/index.html#parse/desk/compare)和[通用组件规范](Admin_UI_Standard.md#components)已确认，保留[可操作对照](admin-components/index.html#bank/desk/compare/base)。[工作位置恢复](Stage1_Global_Review.md#admin-position)已确认，菜单切回原工作位置，面包屑直达指定层级。[未保存保护](Stage1_Global_Review.md#admin-leave)已确认。[待处理事项](Stage1_Global_Review.md#admin-remaining)全部纳入、按类别展示。管理端逐页评审沿用[管理端设计规范](Admin_UI_Standard.md)。

[打开本地评审工作台](index.html)　·　[页面与交互流程清单](Inventory.md)　·　[评审规范](Review_Standard.md)　·　[验证记录](#check)

## 1. 先看一遍实际用法

双击本目录的 `index.html`，用 Edge 或 Chrome 打开。无需安装、登录、连接 K3s 或启动服务。若编辑器只显示源码，在文件管理器中打开同一文件。

1. 从 [S01 首页](index.html#S01) 了解界面。左侧切换页面或流程，按当前分端搜索名称、编号、操作，按状态或未处理意见筛选。小屏用左上角打开目录。
2. 选 [S39 错题本](index.html#S39)，点“并排对照”。左侧放大查看当前组件在受控数据下的截图，右侧操作第七批样板。可切换电脑、横屏、竖屏。也可在[第七批对照台](../../../../../output/playwright/m1-student-notebook-v01/index.html)选择流程或异常场景。
3. 选 [F61 错题归属审核](index.html#F61)，逐步点进学生提交、管理员裁决和学生回查，再用“返回 F61”回到流程。也可以从页面下方查关联流程。这里跳到对应评审资料，不会执行产品操作。
4. 右侧逐项点名称看标准，点图标记通过、有问题、不适用，再点撤销。意见可以分多条，记录设备、级别和时间。用总览查未处理项。手动选择对象状态，浏览不会自动签收。平板竖屏的记录区在内容下方。
5. 通过“评审记录”导出 JSON 交接，导入时先确认同编号的覆盖范围。记录保存在当前浏览器的当前地址。更换浏览器、移动目录或清除站点数据前先导出。避免同时编辑。若浏览器禁用本地存储，按顶栏提示及时导出。

**证据限制**　工作台读取工作区已有历史留档，图片不入库。没有图片时可以看入口、操作、状态、预期、组件与关联流程。图片按钮可临时选入本地 PNG、JPEG 或 WebP，刷新即清除。需长期保留的证据应另存，意见里写明位置。不能用旧图证明当前版本无问题。管理端基础视觉对照为静态样例，全局布局和通用组件可在本地试用部分操作，交互样板评审状态见本页顶部。

## 2. 范围与追溯

| 评审范围 | 评审对象 | 流程 | 工作重点 |
| --- | --- | --- | --- |
| [学生端](Inventory.md#student) | S01–S48，共 48 项 | F01–F27，共 27 条 | 首次进入、按需学习、看教材、对话、练习、检测、回顾与错题本 |
| [管理端](Inventory.md#admin) | A01–A78，共 78 项 | F28–F57，共 30 条 | 课程、教材与解析、领域模型、基准题、题库、目标、空间和 AI 模型管理 |
| [跨端联动](Inventory.md#flows) | 复用两端编号 | F58–F63，共 6 条 | 目标下发、题面一致、检测与错题、归属审核、基准替换、账号与恢复 |

126 项包括整页、页签、弹窗、抽屉、共用操作和需要独立核对的状态。加上 63 条流程，工作台共有 189 个可记录意见的条目。页面与流程分别统计。流程步骤按[当前清单](Inventory.md#flows)统计，重复进入同一对象保留每次的操作目的。

阶段 0 先由[学生端入口](../../../../../src/m1/clients/src/student/main.ts)和[管理端入口](../../../../../src/m1/clients/src/admin/main.ts)查实际挂载路径，再从主体组件追到条件视图和操作。当时 85 个直接可追溯的业务组件均有映射，12 个界面基础组件并入所属界面。余下 17 个未沿当前入口挂载的业务组件不虚列为菜单，例如旧评估管理、交互活动目录和旧教材接入。旧数据触发但仍挂载的视图保留，例如 S17、A40。当前实现的组件差异见[入口对照](#entry-delta)。此范围未包含开发样板、独立实验工具和未接入产品的历史原型。

### 先后关系

先确定用户看见什么、如何操作和异常时怎么继续。影响数学事实、评价、提交幂等或权限的问题，沿用[质量专项 U 编号](../M1_Quality_Review.md#decision)，本专项交付已定稿行为必需的界面、服务端读写与恢复，按[范围界线](../../engineering/implementation/UI_Interaction_Implementation.md#scope)处理阻断项。质量改进及试用结论另验。

| 质量议题 | 复用的走查入口 | 应核对的行为 |
| --- | --- | --- |
| U01 掌握证据 | F04、F53、F60 | 未评价与未通过可区分，学生结果能追溯至管理员看到的证据 |
| U02 判题与错题 | F12、F49、F60、F61 | 各问作答、讲评与错题归属一致，未答不会被当作答错 |
| U03 检测供题 | F16、F17、F45、F62 | 能认清范围，缺题有出路，变更不会混淆历史题版 |
| U04 教学与讲评 | F09、F11、F25 | 学生知道在解释哪一步，能提问、补练或继续 |
| U05 提交与恢复 | F10、F13、F19、F63 | 已交、未交、结果待确认可辨，恢复后不重复处理 |

## 3. 阶段与决策

| 阶段 | 交付 | 进入下一步前要确认 |
| --- | --- | --- |
| 0　范围准备 | 本文、清单、规范、本地工作台 | 已通过。确认范围与工具不等于签收页面 |
| 1　全局评审 | [两端信息架构、导航、关键路径、全局重复问题](Stage1_Global_Review.md) | 已通过。D1、D2、D3 和两端规范均已确认，见[阶段交接](Stage1_Global_Review.md#phase-one-review) |
| 2　设计基线 | 依据各端规范分别制作三个代表场景的可操作样板 | 六份样板的布局、控件、状态和返回路径均已确认，跨端业务结果留在 F58–F63 验证 |
| 3　学生端 | 七批逐页评审和[跨页整改](Stage3_Student_Consistency.md)已通过 | 学生端每项有明确结论，关键流程在目标尺寸可用 |
| 4　管理端 | 按业务模块核对高频操作、批量工作与低频高风险操作。[第一批](Stage4_Admin_Entry.md)已通过，[第二批](Stage4_Admin_Original.md)已通过，[第三批 A16–A26](Stage4_Admin_Editions.md)已通过，[第四批 A27–A40](Stage4_Admin_Models.md)已通过，[第五批 A41–A44](Stage4_Admin_Anchors.md)已通过，[第六批 A45–A55](Stage4_Admin_Questions.md)已通过，[第七批 A56–A62](Stage4_Admin_Targets.md)已通过，[第八批 A63–A68](Stage4_Admin_Spaces.md)已通过，[第九批 A69–A78](Stage4_Admin_AI.md)已通过。[整体整改](Stage4_Admin_Regression.md)已通过 | 每个现有入口及操作有去向，确认权限、撤销和回执 |
| 5　联合定稿 | [F58–F63 联合评审](Stage5_Joint_Review.md)及 J01–J04 已通过，[定稿及交接](Stage5_Joint_Review.md#freeze)已登记 | 关键冲突解决，定稿及暂缓项得到用户确认 |
| 6　工程规划 | [独立工程设计与实施规划](../../engineering/implementation/UI_Interaction_Implementation.md) v0.9，阶段 6 已通过 | 实施范围与批次获批 |
| 7　分批实施 | 原环境已部署 418，跨版本证据分项交接 | 每批能用确认版本对照，保留功能有回归证据 |
| 8　验收 | 同版两端回归、设备记录、遗留问题与试用建议 | 用户验收并决定是否试用，未验项显式列出 |

阶段 2 的 [S01 首页](Stage2_Student_Home.md)、[S18 学习室双面板](Stage2_Student_Room.md)、[S35 正式检测作答](Stage2_Student_Detection.md)样板已通过。管理端 [A19 教材解析](Stage2_Admin_Parsing.md)、[A45 课程题库](Stage2_Admin_Bank.md)、[A55 错题归属审核与裁决](Stage2_Admin_Scope.md)也已通过，含 A54 申请队列和表格留白调整。

**阶段 3 范围回顾（已通过）**　按[清单](Inventory.md#student)逐项核对 48 个学生端对象和 F01–F27 共 27 条流程。复用现有对照稿，补齐[组合路径和反例](Stage1_Global_Review.md#phase-one-review)。已批准单项设计的范围不变。

<a id="room-reference"></a>
### 3.1 阶段 6 已确认 · 学习室统一引用

每条学生消息最多主动引用一个对象。学生点「引用」后，输入框显示可查看、可移除的引用条。浏览其他材料不替换引用，移除引用保留文字。发送后引用随消息保存，点击可回到当时的位置。引用本身不切换活动。

- **能力项、错题**按标识读取。可以指明评价方面或错题中的某个小问，讲解某一问不改变整题出题规则。
- **教材**可引用章节、节点或原页。学生框选时按实际区域从原页裁图交给老师，不用最相近的节点代替。模型不支持看图时明确报错，保留文字和选区，学生可移除引用再发。无需 OCR 或其他模型中转。
- **快捷操作**先预填，学生点发送后才执行。原话未改就按所选操作处理。改了文字就保留引用，由 AI 按最终提问判断意图。例如把「我想练一练」改成「请先讲一讲」，不能继续自动出题。检测和复测仍须确认题单才开始。

见[工程设计和验收用例](../../engineering/implementation/UI_Interaction_Implementation.md#room-reference)。本项确认不代表整体工程方案通过。

<a id="retest-evidence"></a>
### 3.2 阶段 6 已确认 · 普通检测与复测

普通检测中，只要某次作答为本空间已到期的能力及评价方面提供了符合复测要求的有效评价证据，就算完成该方面的本次复测。学生无需再做一题。完成复测和能力是否达标分开判断，答错也可能形成有效证据。

例如「用乘倒数法计算分数除法」的独立和迁移都已到期。一次单元检测只为独立提供了有效证据，则独立本轮复测完成，迁移仍待复测。跳过、证据不足或只做了随堂练习、每日挑战，均不能完成复测。见[工程处理与验收](../../engineering/implementation/UI_Interaction_Implementation.md#retest-evidence)。

### 3.3 已确认的实施范围与交接

[工程设计与实施规划 v0.9](../../engineering/implementation/UI_Interaction_Implementation.md)记录了服务与数据变更、[跨批交接](../../engineering/implementation/UI_Interaction_Implementation.md#handoff)和[验收及回退](../../engineering/implementation/UI_Interaction_Implementation.md#acceptance)。质量专项 U01–U13 单独决策。

阶段 5 的[指纹清单](Stage5_Baseline.sha256)和样板原样保留。历史文档中的阶段状态以当时交接时点为准。新增验证按已有编号补充，不改变 48 个学生端对象、78 个管理端对象和 63 条流程的范围。阶段 7 自 B00 起按批记录，B11 联验六条跨端流程，阶段 8 用同一候选版本完整复验。第 418 版已部署。过往版本有原环境核对记录的 362 行不能换算为通过率。详见[阶段性交接](../../engineering/implementation/UI_Interaction_Implementation.md#checkpoint)。

<a id="check"></a>

## 4. 验证记录

### 4.1 阶段 0

| 已检查 | 结果与证据边界 |
| --- | --- |
| 清单与工作台一致性 | `sync.py --check` 检查编号、字段、组件、分端、每步引用、对象反向覆盖、九项准则和离线目录。另核对 46 处专项和导航链接，未发现悬空引用 |
| 工作台逐项渲染 | 本机 Edge 自动化，在 1366×768、1024×768、768×1024 下分别打开全部 189 项，核对标题、选中项、检查按钮、流程步骤目标与主要区域宽度。每档 290 个步骤匹配 |
| 历史资料 | 本机可读取 30 个对象的 86 张历史参考图，电脑 30 张、两个平板尺寸各 28 张。A50 电脑原图为 1600×1060，S01 电脑与平板来自不同批次。其余 96 项暂用文字和实现位置。模拟缺图能切换到补图入口，无效图片有提示 |
| 旧原型 | 初查发现浏览器隔离会阻止本地样式和脚本加载。调整工作台后，四组固定原型在三种视口下均能加载。点过教材章节目录、切换例题、添加错题和供应商页签，均有相应内容变化 |
| 操作与交接 | 复验筛选、页面与流程互跳、浏览器返回、弹窗、临时图片、状态和检查标记、意见与草稿刷新保留、处理意见、导出、覆盖确认和无效文件拒绝。使用隔离浏览器，测试记录不带入用户评审 |
| 范围限制 | 本次仅校验评审资料及工具。未连接线上业务，未修改正式代码。模拟视口不代替实体触控和软键盘验证。未做新一轮产品逐页体验验收 |

### 4.2 阶段 1

| 检查项 | 结果与证据边界 |
| --- | --- |
| 评审范围 | 复核全局报告与清单的对应关系。126 个对象、63 条流程均有一个主评审位置，跨端另列交接要求。该检查只证明范围覆盖 |
| 现场证据 | 八组发现关联 31 张本机截图。2026-12-27 初版四个议题的 40 处清单引用均能定位。复核专项与导航中的 121 处本地引用 |
| 工作台 | 2026-12-27 初版在三个模拟尺寸下打开全局评审，逐个切换 D1–D4 与加载图证。回归跳转、个人意见保存、页面刷新、导入导出和异常文件。查看议题不会改动个人记录 |
| 产品评审 | [现场观察、实现依据、待验风险](Stage1_Global_Review.md#walk)分列。D1 已确认统计口径，产品实现和回归仍待完成 |
| 管理端规范研究 | [研究与取舍](Admin_Design_Study.md)及图 1，使用工作树（HEAD `1a8738548665`，含未提交修改）和历史截图。对照官方资料，复算两组配色及表格宽度。Chrome 159.0.8154.108 按 760×198 渲染图 1，文字、数字和色值已核对。样板、线上回归与用户评审尚未进行 |
| 管理端基础视觉 | [检查记录](Admin_UI_Standard.md#verification) · [三页对照](admin-visual/index.html#bank/desk/compare)。9 张建议稿，4 组有同尺寸原图，基础视觉已确认 |
| 管理端全局布局 | [布局规范](Admin_UI_Standard.md#layout) · [四个场景](admin-layout/index.html#parse/desk/compare)。含三个来源列表，浏览器检查 21 种组合，9 组有同尺寸原图。已确认 |
| 管理端通用组件 | [组件规范](Admin_UI_Standard.md#components) · [四个场景](admin-components/index.html#bank/desk/compare/base) · [本地离线版](../../../../../output/playwright/m1-admin-components/DeerMind-Admin-Components-v0.3.html)。包含题库、领域、学习空间和 AI 模型抽屉，6 组同尺寸原图。规范已确认，样板待验 |
| 管理端工作位置 | [返回与刷新规则](Admin_UI_Standard.md#admin-position)已确认。G06、G07 保留改前证据，F28 已在首批样板验证。F47、F51 已通过逐页评审，跨批路径见[整体复查](Stage4_Admin_Consistency.md) |
| 管理端未保存保护 | [离开规则](Admin_UI_Standard.md#leave-protection)已确认。F29、F30 已在首批样板验证。F51、F52 已通过第七批评审。F57 已通过第九批评审，跨批差异见[整体复查](Stage4_Admin_Consistency.md) |
| 管理端待处理事项 | [全量纳入、分类展示](Admin_UI_Standard.md#admin-pending)已确认。首批已验证六分类、部分缺数与直达路径。真实权限和跨端计数留待联验 |
| 学生端基础视觉 | 2026-12-28 [三页方案](Student_UI_Standard.md#samples)已确认。保留[初版字号对照](student-visual/index.html)及基础视觉样例。 |
| 学生端全局布局 | 2026-12-28 [布局规范](Student_UI_Standard.md#layout)和[对照样例](student-layout/index.html)已确认。真机与生产系统另验。 |
| 学生端通用组件 | 2026-12-28 [组件规范](Student_UI_Standard.md#components)和[五组对照](student-components/index.html)已确认。可回看[单文件对照](../../../../../output/playwright/m1-student-components/DeerMind-Student-Components-v0.5.html)。 |
| 学生端反馈与异常恢复 | 2026-12-28 [恢复规范](Student_UI_Standard.md#recovery)与[六组对照](student-recovery/index.html)已确认。[离线样例](../../../../../output/playwright/m1-student-recovery/DeerMind-Student-Recovery-v0.6.html)保留原版本。 |
| 两端规范复审 | 2026-12-28 对齐清单中的状态、回执、焦点、范围和归属。共 126 个对象、63 条流程。见[后续样板建议和取证边界](Stage1_Global_Review.md#phase-one-review)。 |
| 学生端设计研究 | 2026-12-28 [七款产品对照及证据边界](Student_Design_Study.md#products)和[原型实测](Student_Design_Study.md#measure)。两道题共 20 组排版，油桶题再做五组对照。尚未开展学生试用。 |
| 评审工作台 | 2026-12-28 移除 D4 后，在三个模拟尺寸切换 D1、D2、D3。八组发现的 31 张图证均可加载，40 处清单引用可定位。189 个评审条目和九项检查不变。 |
| 阶段 2 · S01 | 2026-12-28 [首页样板与验证记录](Stage2_Student_Home.md)。16 种场景，三种尺寸。已复验入口、跨日、草稿、异常与返回。用户已通过 |
| 阶段 2 · S18 | 2026-12-29 [学习室样板 v0.5 与验证记录](Stage2_Student_Room.md)。从「教材目录 · 继续阅读」核对[章节卡片](Student_UI_Standard.md#room-directory)、第 3 页续读、本节首页和能力筛选。教材「知识汇总」入口保持收起。用户已通过 |
| 阶段 2 · S35 | 2026-12-29 [正式检测作答样板 v0.1](Stage2_Student_Detection.md)已通过用户评审。联查 S33–S38 与 S31，涵盖范围确认、逐题作答、跳过与中断、回执核对和逐问讲评 |
| 阶段 2 · A19 | 2026-12-29 [教材解析样板 v0.1](Stage2_Admin_Parsing.md)已通过用户评审。覆盖原页与内容树联动、参考范围与实际截图、未保存保护和失败恢复 |
| 阶段 2 · A45 | 2026-12-30 [课程题库样板 v0.1](Stage2_Admin_Bank.md)已通过用户评审。覆盖筛选与分页、教材对照、逐问核验、学生预览、修订与返回，以及待处理事项直达 |
| 阶段 2 · A55 | 2026-12-30 [错题归属审核与裁决样板 v0.1](Stage2_Admin_Scope.md)和[表格调整](Admin_UI_Standard.md#table-review)已通过用户评审。联查 A54 申请队列、跨课程待办、通过与驳回、学生撤回、重复收录与返回。跨端实际结果留在阶段 5 的 F61 核对 |

### 4.3 阶段 3

[第一批](Stage3_Student_Entry.md) F01、F02 设计已通过。[第二批](Stage3_Student_Archive.md) 走查 F03–F05、我的成就及相关返回路径，附[目标与掌握](Stage3_Mastery_Evidence.md)、[记录与回顾](Stage3_Records_Evidence.md)的逐页证据。第二批与[长列表](Student_Long_Lists.md)均已通过。[第三批](Stage3_Student_Reading.md)核对教材定位、提问、返回来源和已采用章节。第三批已通过。[第四批](Stage3_Student_Study.md)核对教学推进、消息恢复和到期复测。第四批已通过。[第五批](Stage3_Student_Practice.md)核对随堂练习、每日挑战、分问作答、提交与讲评，附[题型输入](Stage3_Practice_Items.md)和[手写与照片](Stage3_Practice_Media.md)的验证记录。第五批已通过。[第六批](Stage3_Student_Exam.md)核对选范围、开测、逐题作答、中断、恢复和逐问讲评，联查到期复测。第六批已通过。[第七批](Stage3_Student_Notebook.md)通过，核对错题查找、收录、审核、原检测回看、讲练和移出。七批均以当前组件和受控数据比较。后续业务页及 F58–F63 保留各自的联验范围。

[学生端整体整改](Stage3_Student_Consistency.md)已通过。正式实现的 F58–F63 证据与缺口见[阶段性交接](../../engineering/implementation/UI_Interaction_Implementation.md#checkpoint)。

### 4.4 阶段 4

[第一批](Stage4_Admin_Entry.md)核对 A01–A10、F28–F31，含 [G06 现状复现](Stage4_Entry_Baseline.md)、工作位置、待处理事项与未保存保护。已通过用户评审。

[第二批](Stage4_Admin_Original.md)核对 A11–A15、F32–F33，含绑定、条件入口、导入与排序、原件预览和删除。第二批设计已通过。

[第三批](Stage4_Admin_Editions.md)核对 A16–A26、F34–F37，含教材内容生成、原文核对、节点与选区编辑、版本发布及复制。已通过。[第四批](Stage4_Admin_Models.md)核对 A27–A40、F38–F43，已通过。[第五批](Stage4_Admin_Anchors.md)核对基准题 A41–A44、F44–F46，已通过。[第六批](Stage4_Admin_Questions.md)核对课程题库与错题归属 A45–A55、F47–F50，联查 F61，已通过。[第七批](Stage4_Admin_Targets.md)核对学习目标 A56–A62、F51–F52，已通过。[第八批](Stage4_Admin_Spaces.md)核对学习空间 A63–A68、F53–F54，已通过。[第九批](Stage4_Admin_AI.md)核对 AI 模型管理 A69–A78、F55–F57，已通过。管理端[整体一致性复查](Stage4_Admin_Consistency.md)及整改已通过用户评审。

<a id="maintain"></a>

<a id="entry-delta"></a>
### 4.5 阶段 7 源码入口对照（445261d）

**定稿文件指纹全部一致，当前入口校验未通过。** 2026-12-31 执行下节的 `sync.py --check`，页面和流程编号检查通过后，遇到清单与当前入口集合不一致，未执行后续目录内容比较。按同一脚本的 sources 和清单 source 列取差集，旧表 85 个、当前 89 个、交集 84 个。下面是六个组件名的差异，不代表漏了六个页面。

| 现行入口及挂载位置 | 应核对的原编号 | 核对重点 |
| --- | --- | --- |
| [SpaceDirectory](../../../../../src/m1/clients/src/student/SpaceDirectory.vue)，CourseSelection 挂载 | S04、S05、S06 | 选择、创建、切换空间及返回 |
| [LearningCalendar](../../../../../src/m1/clients/src/student/components/LearningCalendar.vue)，StudentHome 与 StudentRecords 复用 | S01、S10 | 同一空间的日期、打卡和按日查记录 |
| [GrowthBadges](../../../../../src/m1/clients/src/student/components/GrowthBadges.vue)，StudentLearning 挂载 | S01、F02 | 从首页或档案查成就，切空间后更新 |
| [RoomCards](../../../../../src/m1/clients/src/student/features/book/RoomCards.vue)，BookReader 挂载 | S15、S16、S18、S39–S40 | 能力分项及错题辅助卡。清单 S16 仍指向 BookTaskDetail，该文件仍在仓库，两个 main.ts 均未追到其挂载 |
| [PendingWork](../../../../../src/m1/clients/src/admin/features/PendingWork.vue)，管理端 App 挂载 | A02、F28 | 待处理分类、数量、直达与返回 |

[设计定稿](Stage5_Joint_Review.md#freeze)中的工作台保留为历史参照。此次只登记差异。下一次更新工作台时，应保留旧快照，按本表校正新版本的组件来源、重建目录、执行只读校验并复查入口。在此之前按上表追踪实现，不以旧工作台声明当前源码映射完整。

## 5. 维护方式

页面及流程只改 [Inventory.md](Inventory.md)，九项检查只改 [Review_Standard.md](Review_Standard.md)，全局议题与图证维护在[阶段 1 报告](Stage1_Global_Review.md)。保留已有编号。新增入口要同时登记所属流程和异常分支，基础控件记录在实际使用处。编目后从仓库根目录运行以下命令，第一条仅重建本目录的 `catalog.js`，第二条只读检查。

```powershell
python -B doc/mvp/m1/validation/ui-review/sync.py
python -B doc/mvp/m1/validation/ui-review/sync.py --check
```

入口检查跟随两个 main.ts 的显式相对路径 Vue 引用。新增动态导入、路由表、路径别名或新的共享入口时需要人工核对并更新检查。不能靠组件个数推断每项行为都已验证。

阶段 3 的学生端对照包括[入口与空间](student-entry/index.html)、[首页与档案](student-archive/index.html)、[教材与能力](student-reading/index.html)、[教学与复测](student-study/index.html)、[练习与作答](student-practice/index.html)、[正式检测与讲评](student-exam/index.html)和[错题本](student-notebook/index.html)。历史[题型](../../design/visual-sample/question-types-v0.1/index.html)、[错题本](../../design/visual-sample/mistake-notebook-v0.2/index.html)和[模型管理](../../design/visual-sample/model-management-v0.1.html)可查原型资料。原型按模块打开，必要时在原型里进一步操作。历史截图来自工作区的 `output/playwright` 和 `.artifacts/question-types`，未随工作台复制。工作台反馈留在本机，已确认的决定才写回专项，并保留关联编号和版本。

## 修订记录

| 版本 | 日期 | 修改 |
| --- | --- | --- |
| v0.1 | 2026-12-27 | 建立子专项，完成阶段 0 准备，等待用户评审。 |
| v0.2 | 2026-12-27 | 阶段 0 通过，完成阶段 1 首轮走查，增加全局议题和对照图。 |
| v0.3 | 2026-12-27 | 确认 D1，记录共用统计逻辑，转入 D2 讨论。 |
| v0.4 | 2026-12-27 | 纳入学生学习激励子专题，关联 D2 与后续首页样板。 |
| v0.5 | 2026-12-27 | 同步累计打卡与日历展示原则。 |
| v0.6 | 2026-12-27 | 确认各学习空间独立打卡。 |
| v0.7 | 2026-12-27 | 同步打卡计入条件，转入每日挑战讨论。 |
| v0.8 | 2026-12-27 | 同步每日挑战的适用范围，补充子专题入口。 |
| v0.9 | 2026-12-27 | 同步每日挑战规则，转入学习成果反馈讨论。 |
| v0.10 | 2026-12-27 | 同步三类成就名称及固定门槛。 |
| v0.11 | 2026-12-27 | 同步学生学习激励机制的展示规则与整体复审，回到首页信息层级讨论。 |
| v0.12 | 2026-12-27 | 确认 D2 首页视觉优先级和学习室直达要求，转入成长感知区域讨论。 |
| v0.13 | 2026-12-27 | 同步 D2 成长感知区的内容和交互，转入寄语选材讨论。 |
| v0.14 | 2026-12-27 | 同步小鹿老师的寄语选材规则，转入学习状态区讨论。 |
| v0.15 | 2026-12-27 | 确认首页能力状态分布，转入能力变化与具体能力讨论。 |
| v0.16 | 2026-12-27 | 确认能力变化按统计项与 7 天前比较，转入具体能力展示讨论。 |
| v0.17 | 2026-12-27 | 确认首页不单独展示具体能力列表，保留按状态查看能力的入口。 |
| v0.18 | 2026-12-27 | 确认接着学、每日挑战、复测提醒和教师建议可以同时展示。 |
| v0.19 | 2026-12-27 | 确认续学记录按根活动树展示，转入每日挑战的首页展示讨论。 |
| v0.20 | 2026-12-27 | 确认每日挑战的首页展示规则，转入复测提醒讨论。 |
| v0.21 | 2026-12-27 | 确认复测提醒的首页展示规则，转入教师建议讨论。 |
| v0.22 | 2026-12-27 | M1 暂时取消首页教师建议，学习引导保留三个独立入口，转入自主学习区讨论。 |
| v0.23 | 2026-12-27 | 确认首页自主学习区内容，关联四区复审、流程清单及样板验证要求。 |
| v0.24 | 2026-12-27 | 首页复审结论已确认，同步入口行为、统计口径、复测与首屏可达要求。 |
| v0.25 | 2026-12-27 | 确认学习室双面板原则，区分一级页面与室内查阅，更新样板范围。 |
| v0.26 | 2026-12-27 | 确认辅助面板的三类材料及统一引用方式。 |
| v0.27 | 2026-12-27 | 明确教师可在消息中引用材料，由学生决定是否打开。 |
| v0.28 | 2026-12-27 | 取消首页重复的学习室按钮，区分菜单导航、首页提问和指定续学。 |
| v0.29 | 2026-12-27 | 分开保留学习目标和掌握情况，确认掌握情况提供统计和能力明细。 |
| v0.30 | 2026-12-27 | 确认掌握情况以数量和分布条呈现，时间看数量变化，保留详情中的掌握概率。 |
| v0.31 | 2026-12-27 | 确认掌握情况的三种视图、单项筛选和能力详情返回规则。 |
| v0.32 | 2026-12-27 | 确认学习记录与月历联动，区分跨天参与的记录数和打卡天数。 |
| v0.33 | 2026-12-27 | 确认「我的成就」按三类展示徽章，每类只提示下一档的进度。 |
| v0.34 | 2026-12-27 | 确认菜单切回、指定跳转与返回来源，记录学生端整体复审结论与两项建议。 |
| v0.35 | 2026-12-27 | 确认每日挑战复用根教学活动和随堂练习，不跨日续做，首页不重复列入「接着学」。 |
| v0.36 | 2026-12-27 | 确认错题回看操作，记录管理端全局评审的议题顺序。 |
| v0.37 | 2026-12-27 | 保留全局学习目标菜单，支持从已发布领域模型创建学习目标。转入侧栏分组讨论。 |
| v0.38 | 2026-12-27 | 确认管理端侧栏取消分类标题，记录规范核查入口，改进建议待讨论。 |
| v0.39 | 2026-12-27 | 新增管理端规范研究 v0.1，阶段 1 全局评审 v0.37 → v0.38，激励文档 v0.35 → v0.36 仅更新引用。建议待评审。 |
| v0.40 | 2026-12-27 | 新增管理端设计规范 v0.1 及基础视觉对照。阶段 1 全局评审 v0.38 → v0.39，激励文档 v0.36 → v0.37 仅更新引用。 |
| v0.41 | 2026-12-27 | 确认基础视觉。管理端规范升至 v0.2，新增全局布局样例。全局评审 v0.40，激励文档 v0.38 仅同步上游版本。 |
| v0.42 | 2026-12-27 | 确认全局布局。管理端规范升至 v0.3，新增通用组件样例。全局评审 v0.41，激励文档 v0.39 仅同步上游版本。 |
| v0.43 | 2026-12-27 | 管理端通用组件规范评审通过。全局评审 v0.42，激励文档 v0.40 仅同步上游版本。 |
| v0.44 | 2026-12-27 | 确认工作位置恢复。管理端规范 v0.4，全局评审 v0.43，清单 v0.19，激励文档 v0.41 仅同步上游版本。 |
| v0.45 | 2026-12-27 | 确认未保存保护。管理端规范 v0.5，全局评审 v0.44，清单 v0.20，激励文档 v0.42 仅同步上游版本。 |
| v0.46 | 2026-12-27 | 确认待处理事项按类别全量展示。管理端规范 v0.6，全局评审 v0.45，清单 v0.21，激励文档 v0.43 仅同步上游版本。 |
| v0.47 | 2026-12-28 | 取消 D4 共用交互规则。全局评审 v0.46，学生端规范 v0.1，评审规范 v0.3，管理端研究 v0.2。激励文档 v0.44 仅同步上游版本。 |
| v0.48 | 2026-12-28 | 基线 HEAD `1a8738548665`，含未提交内容。新增学生端研究 v0.1，学生端规范 v0.1 → v0.2 补充评审候选和验证边界。全局评审 v0.46 → v0.47、激励文档 v0.44 → v0.45 同步引用，既有业务决策不变。 |
| v0.49 | 2026-12-28 | 基线 HEAD `1a8738548665`，含未提交内容。学生端规范 v0.3 记录定位和视觉方案。全局评审 v0.48、激励文档 v0.46 同步引用。 |
| v0.50 | 2026-12-28 | 基线 HEAD `1a8738548665`，含未提交内容。学生端规范 v0.4 确认基础视觉，提交全局布局评审。全局评审 v0.49、激励文档 v0.47 同步引用。 |
| v0.51 | 2026-12-28 | 基线 HEAD `1a8738548665`，含未提交内容。学生端规范 v0.5 确认布局，提交通用组件评审。全局评审 v0.50、激励文档 v0.48 同步引用。 |
| v0.52 | 2026-12-28 | 基线 HEAD `1a8738548665`，含未提交内容。学生端规范 v0.6 确认通用组件，提交反馈与异常恢复评审。全局评审 v0.51、激励文档 v0.49 同步引用。 |
| v0.53 | 2026-12-28 | 阶段 1 两端复审。管理端、学生端规范均升至 v0.7，全局评审 v0.52，清单 v0.22，激励文档 v0.50。用户已确认反馈与异常恢复，阶段转换待确认。 |
| v0.54 | 2026-12-28 | 阶段 1 评审通过，进入阶段 2。提交 S01 首页样板 v0.1，更新全局评审 v0.53、学习激励 v0.51。 |
| v0.55 | 2026-12-28 | S01 评审通过，提交 S18 学习室样板 v0.1。同步全局评审 v0.54 和学习激励 v0.52。 |
| v0.56 | 2026-12-29 | 学习室样板升至 v0.2，同步学生端规范 v0.8、全局评审 v0.55、激励记录 v0.53、清单 v0.23。 |
| v0.57 | 2026-12-29 | 学习室样板升至 v0.3，同步学生端规范 v0.9、全局评审 v0.56、激励记录 v0.54、清单 v0.24。 |
| v0.58 | 2026-12-29 | 学习室样板升至 v0.4，同步学生端规范 v0.10、全局评审 v0.57、激励记录 v0.55、清单 v0.25。 |
| v0.59 | 2026-12-29 | 学习室样板升至 v0.5，同步学生端规范 v0.11、全局评审 v0.58、激励记录 v0.56、清单 v0.26。 |
| v0.60 | 2026-12-29 | S18 样板 v0.5 通过，S35 样板 v0.1 待评审。同步学生端规范 v0.12、全局评审 v0.59、激励记录 v0.57、清单 v0.27。 |
| v0.61 | 2026-12-29 | S35 样板 v0.1 通过，A19 样板 v0.1 待评审。同步学生端规范 v0.13、全局评审 v0.60、激励记录 v0.58、清单 v0.28。 |
| v0.62 | 2026-12-29 | A19 样板 v0.1 通过，A45 样板 v0.1 待评审。同步全局评审 v0.61、清单 v0.29 和教材解析走查记录 v0.2。 |
| v0.63 | 2026-12-30 | A45 样板 v0.1 通过，A55 样板 v0.1 待评审。同步全局评审 v0.62、清单 v0.30 和课程题库走查记录 v0.2。 |
| v0.64 | 2026-12-30 | 管理端规范升至 v0.8，同步六套样例的表格留白及三屏复核记录，A55 待评审。 |
| v0.65 | 2026-12-30 | 表格调整与 A55 样板评审通过。阶段 2 六份样板齐备，下一步为学生端逐页评审。 |
| v0.66 | 2026-12-30 | 开始阶段 3。登记登录、使用确认、选择与切换学习空间和账号恢复的逐页评审与对照样板。 |
| v0.67 | 2026-12-30 | 第一批设计通过，登记第二批首页、档案和空间内菜单的逐页评审、三屏对照与验证。 |
| v0.68 | 2026-12-30 | 关联长列表规范和本批样板，保留已通过版本和历史对照。 |
| v0.69 | 2026-12-30 | 补充 S12–S17、F06–F08 的现状、样板、问题及验证记录。 |
| v0.70 | 2026-12-30 | 第三批通过。新增 S18–S23 与 F09、F10、F20 评审材料。 |
| v0.71 | 2026-12-30 | 第四批通过。新增 S24–S32 与 F11–F15 评审材料。 |
| v0.72 | 2026-12-30 | 第五批通过。新增 S33–S38 与 F16–F19 逐页评审及 F20 联查。 |
| v0.73 | 2026-12-30 | 第六批通过。新增错题本 S39–S48 与 F21–F27 逐页评审。 |
| v0.74 | 2026-12-30 | 第七批通过。补充学生端整体复查，保留逐批结论。 |
| v0.75 | 2026-12-30 | 学生端 11 项跨页整改完成，衔接三屏复验报告。 |
| v0.76 | 2026-12-30 | 阶段 3 设计评审通过。登记阶段 4 第一批 A01–A10、F28–F31。 |
| v0.77 | 2026-12-30 | 确认第一批设计，补充第二批教材原件 A11–A15、F32–F33 的三屏评审入口。 |
| v0.78 | 2026-12-30 | 确认第二批教材原件设计，补充第三批 A16–A26、F34–F37 的三屏对照与交互验证。 |
| v0.79 | 2026-12-30 | 确认第三批教材解析设计，补充第四批 A27–A40、F38–F43 的评审入口及三屏验证。 |
| v0.80 | 2026-12-30 | 确认第四批领域模型、知识与任务设计，补充第五批 A41–A44、F44–F46 的逐页评审与三屏验证。 |
| v0.81 | 2026-12-30 | 确认第五批基准题审核设计，补充第六批 A45–A55、F47–F50 与 F61 的逐页评审和三屏验证。 |
| v0.82 | 2026-12-30 | 确认第六批设计，提交学习目标 A56–A62、F51–F52 逐页结论、工作台入口和三屏验证。 |
| v0.83 | 2026-12-30 | 确认第七批通过。提交学习空间 A63–A68、F53–F54 逐页结论、工作台入口与三屏验证。 |
| v0.84 | 2026-12-30 | 确认第八批通过。提交 AI 模型管理 A69–A78、F55–F57 的逐页评审、交互样板和三屏对照。 |
| v0.85 | 2026-12-30 | 登记第九批通过。九批设计已完成逐页评审，整体一致性复查单独提交。 |
| v0.86 | 2026-12-30 | 集中处理 G01–G14，补充跨页面操作规范和三屏回归证据。 |
| v0.87 | 2026-12-30 | 登记管理端整体整改评审通过，提交阶段 5 六条跨端流程的联合评审和三屏证据。 |
| v0.88 | 2026-12-30 | 同步阶段 5 的 J01–J04 整改和三屏复验入口。 |
| v0.89 | 2026-12-30 | 阶段 5 定稿。UI 专项独立进入阶段 6，登记工程方案与真实联验边界。 |
| v0.90 | 2026-12-30 | 阶段 6 确认学习室统一引用与快捷提问规则。 |
| v0.91 | 2026-12-30 | 确认普通检测可凭符合要求的有效证据完成对应方面的复测。 |
| v0.92 | 2026-12-30 | 阶段 6 工程设计 v0.4 送审，补充跨批验收与阶段 5 冻结范围的关系。 |
| v0.93 | 2026-12-30 | 补记原版本记录。阶段 6 通过，进入阶段 7 正式实施。 |
| v0.94 | 2026-12-31 | 交接阶段 7 原环境成果和未验项，登记下一轮同版验收入口。 |
