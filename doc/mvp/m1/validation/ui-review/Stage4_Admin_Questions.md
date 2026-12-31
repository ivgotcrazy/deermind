# M1 阶段 4 第六批 · 课程题库与错题归属审核

> **版本**　v0.2<br>
> **文档性质**　管理端逐页评审，覆盖 A45–A55、F47–F50，联查 F61 的学生端与管理端回执<br>
> **状态**　用户评审通过。限设计与本地交互样板<br>
> **上游依据与基线**　[专项规划](README.md) · [管理端顺序](Stage1_Global_Review.md) · [范围清单](Inventory.md#admin) · [评审规范](Review_Standard.md) · [管理端规范 v0.14](Admin_UI_Standard.md#questions-review) · [第五批](Stage4_Admin_Anchors.md) · [现状证据](Stage4_Questions_Baseline.md)<br>
> **维护责任**　Codex 维护样板与验证记录，用户确认设计<br>
> **评审记录**　2026-12-30 第六批用户评审通过<br>
> **写作规范**　[设计文档规范 v1.1](../../../../top/DeerMind_Design_Document_Standard_v1.1.md)<br>
> **更新日期**　2026-12-30<br>
> **修订说明**　第六批用户评审通过，保留现状与正式联验边界。学习目标转入第七批。

## 1. 建议先体验的三个操作

[三屏逐页对照](../../../../../output/playwright/m1-admin-questions-v01/index.html#A45-1366)　·　[独立离线样板](../../../../../output/playwright/m1-admin-questions-v01/DeerMind-Admin-Questions-v0.1.html)　·　[本地源版](admin-questions/index.html)　·　[评审工作台](index.html#A45)

1. [平板竖屏查题](admin-questions/index.html?scene=chapter&device=768)。从第 8 页进入，检查题名、状态、操作。打开身高题的教材原页，分清整道原题和学生配图。返回后重置、刷新，确认旧教材范围不会重新出现。
2. [试改一道选择题](admin-questions/index.html?scene=editChoice)。移动正确选项，看正确答案是否随之移动。对比[缺少作答底图](admin-questions/index.html?scene=editPics)与[锁定题面](admin-questions/index.html?scene=editLocked)允许做哪些修改。
3. [审核学生上传的果汁题](admin-questions/index.html?scene=scope-student)。核对原题，选择「通过并收录」，查看对应题库记录。学生可以看到已收录的原题，这道新题仍待完善，不能直接用于出题。再试[复用已有题](admin-questions/index.html?scene=scope-reuse)和[驳回意见保护](admin-questions/index.html?scene=scope-dirty)。

切换评审场景会装入独立样例。要检查返回位置和状态延续，请在同一场景内操作。工作台的流程步骤用于单步对照，跨端回执验证见第 4 节。

## 2. 逐页结论

正式组件读取本地样例。30 道题包含教材、系统、手工、外部四类来源。现状及样板各有 33 张主页面截图。点击页面名进入样板，点击尺寸查看前后对照。优先级描述现状问题的影响，本批设计已通过评审。

| 页面 | 观察与影响 | 拟定交互与复验重点 | 前后对照 |
| --- | --- | --- | --- |
| [A45 课程题库列表](admin-questions/index.html?scene=list) | P2　平板横、竖屏的表格内部需横向滚动 82、107 px。竖屏固定操作列遮住状态。重置后刷新又带回旧教材范围 | 题名下收纳次要信息，保留页码、状态和操作。页签、下拉同步，退出来源范围后刷新仍有效。区分空库、无匹配和读取失败 | [电脑](../../../../../output/playwright/m1-admin-questions-v01/index.html#A45-1366) · [横屏](../../../../../output/playwright/m1-admin-questions-v01/index.html#A45-1024) · [竖屏](../../../../../output/playwright/m1-admin-questions-v01/index.html#A45-768) |
| [A46 题目内容与核验提示](admin-questions/index.html?scene=height) | P2　核验人要分清缺项、锁面与可核验题。仅看题名无法区分同名不同来源 | 内容页就近说明缺口和可做的动作。教材看原页，系统看生成依据，手工看录入记录。已核验只读，外部锁面题仅按允许范围补充 | [电脑](../../../../../output/playwright/m1-admin-questions-v01/index.html#A46-1366) · [横屏](../../../../../output/playwright/m1-admin-questions-v01/index.html#A46-1024) · [竖屏](../../../../../output/playwright/m1-admin-questions-v01/index.html#A46-768) |
| [A47 原题与配图对照](admin-questions/index.html?scene=original) | P2　原页对话框在电脑上高 1040 px，横屏高 798 px，首屏对照不全。容易把教材原题和学生配图混为一谈 | 限制弹窗高度，打开先定位原题。虚线标整题、实线标学生图。支持缩放、多页切换和失败重载，关闭回当前题 | [电脑](../../../../../output/playwright/m1-admin-questions-v01/index.html#A47-1366) · [横屏](../../../../../output/playwright/m1-admin-questions-v01/index.html#A47-1024) · [竖屏](../../../../../output/playwright/m1-admin-questions-v01/index.html#A47-768) |
| [A48 答案与解法](admin-questions/index.html?scene=answers) | 保留　身高题两问各有两种解法，长题需要逐问对照 | 逐问排列答案、依据与解法，核对 160 厘米、180 厘米及顺序。外部题的已核实判据可单独展开，不能据此直接通过 | [电脑](../../../../../output/playwright/m1-admin-questions-v01/index.html#A48-1366) · [横屏](../../../../../output/playwright/m1-admin-questions-v01/index.html#A48-1024) · [竖屏](../../../../../output/playwright/m1-admin-questions-v01/index.html#A48-768) |
| [A49 学生预览与模拟提交](admin-questions/index.html?scene=mixed) | 保留　已有整题模拟和漏答提醒。题目缺图时需知道为何无法作答 | 验证选择、判断、填空、解答和混合输入，漏答可返回或确认提交。必要图不全时阻止误验。模拟不保存、不评价，切题不沿用试答 | [电脑](../../../../../output/playwright/m1-admin-questions-v01/index.html#A49-1366) · [横屏](../../../../../output/playwright/m1-admin-questions-v01/index.html#A49-1024) · [竖屏](../../../../../output/playwright/m1-admin-questions-v01/index.html#A49-768) |
| [A50 手工录题与修订](admin-questions/index.html?scene=revise) | 保留　现有取消保护和锁面限制有效。结构错误和允许稍后补齐的内容要分别处理 | 创建与修订共用编辑器。缺项允许暂存时说明后果，结构错误定位到字段。取消、切换和保存失败后可保留输入 | [电脑](../../../../../output/playwright/m1-admin-questions-v01/index.html#A50-1366) · [横屏](../../../../../output/playwright/m1-admin-questions-v01/index.html#A50-1024) · [竖屏](../../../../../output/playwright/m1-admin-questions-v01/index.html#A50-768) |
| [A51 作答项与选项编辑](admin-questions/index.html?scene=editChoice) | P2　两问八选项在原弹窗内还要滚动约 1539–1795 px，易错看题号、改错答案 | 小问就近切换。按作答项推算整题类型。移动选项保留正确答案，删除后检查缺项，核对空位与作答项数量 | [电脑](../../../../../output/playwright/m1-admin-questions-v01/index.html#A51-1366) · [横屏](../../../../../output/playwright/m1-admin-questions-v01/index.html#A51-1024) · [竖屏](../../../../../output/playwright/m1-admin-questions-v01/index.html#A51-768) |
| [A52 题图与待补材料](admin-questions/index.html?scene=editPics) | P2　电脑首次打开选区时，选区起点在侧区可见底部以下 | 定位选区，注明用途及归属。区分仅核原文、辅助图、必需图和作答底图。缩放、旋转、取消后检查选区与题图信息 | [电脑](../../../../../output/playwright/m1-admin-questions-v01/index.html#A52-1366) · [横屏](../../../../../output/playwright/m1-admin-questions-v01/index.html#A52-1024) · [竖屏](../../../../../output/playwright/m1-admin-questions-v01/index.html#A52-768) |
| [A53 核验、停用与重新解析](admin-questions/index.html?scene=stop) | P2　解析中通过按钮禁用，仍能触发修订和停用。存在并发覆盖风险，尚未对真实服务写入 | 分别确认核验、重解析、停用。解析中阻止冲突写入，失败可查原题，未知先查回执。停用后退出供选并保留历史 | [电脑](../../../../../output/playwright/m1-admin-questions-v01/index.html#A53-1366) · [横屏](../../../../../output/playwright/m1-admin-questions-v01/index.html#A53-1024) · [竖屏](../../../../../output/playwright/m1-admin-questions-v01/index.html#A53-768) |
| [A54 课程归属审核队列](admin-questions/index.html?scene=scope-queue) | P2　申请读取失败时仍出现无匹配提示，可能误认待办已清空 | 按申请计数，待审核与题库待核验分别统计。区分加载、空队列、筛选无结果、失败和部分不可用。返回保留位置 | [电脑](../../../../../output/playwright/m1-admin-questions-v01/index.html#A54-1366) · [横屏](../../../../../output/playwright/m1-admin-questions-v01/index.html#A54-1024) · [竖屏](../../../../../output/playwright/m1-admin-questions-v01/index.html#A54-768) |
| [A55 归属审核详情与裁决](admin-questions/index.html?scene=scope-main) | P2　填意见后返回列表再打开，原意见清空且无确认。归属通过后易误以为题目也已核验 | 保护未提交原因，注明对学生可见。通过后说明新题、同题复用和学生已收录的不同结果。撤回、抢先处理及超时需核对最终状态 | [电脑](../../../../../output/playwright/m1-admin-questions-v01/index.html#A55-1366) · [横屏](../../../../../output/playwright/m1-admin-questions-v01/index.html#A55-1024) · [竖屏](../../../../../output/playwright/m1-admin-questions-v01/index.html#A55-768) |

## 3. 跨页面与异常恢复

| 流程 | 高频操作与返回位置 | 反例和恢复 |
| --- | --- | --- |
| [F47 查题](index.html#F47) | 在题库点题名打开详情，再点「对照原页」。关闭原页回同一题，可直接切相邻题，无需回列表。关闭详情回原页码和行 | 同名不同页、跨页题、原图读取失败和非教材来源分别演示。刷新恢复工作位置，不重新执行操作。侧栏打开时背景不可操作 |
| [F48 编辑](index.html#F48) | 从列表进入录题或修订，在同一编辑器内维护小问、作答项和题图。选择图片位置后先确认选区，再保存整题 | 删除正确选项、空位不匹配、取消选区和未保存退出。保存失败保留编辑内容。无原页时不提供教材裁切 |
| [F49 核验](index.html#F49) | 在同一题切换内容、答案与解法、学生预览。通过需确认。处理后按原筛选继续，当前页清空时退回有效页 | 缺图或答案未齐不能误放行。版本变化须先读取最新题目。[回执未知](admin-questions/index.html?scene=receipt)刷新后先查原请求 |
| [F50 重解析与停用](index.html#F50) | 从教材题发起重解析，待完成再核对新结果。另选可停用题，先说明供选与历史影响再确认 | 取消不写入。断线先查进度，解析失败保留旧题。停用失败保留原状态，重试重新核对影响 |
| [F61 归属与收录](index.html#F61) | 学生选中「果汁的体积」→ 管理员核原题与课程归属 → 学生查已收录 → 管理员查待完善。审核完回对应申请或队列，不自动切到下一份 | 新题、同题复用、已在错题本内分别确认。撤回或驳回不新增收录。检测占用可稍后重试。其他管理员先处理时仅回读，结果未知时核对同一请求 |

**数量口径。** 题库按题目计数，课程归属按申请计数，顶栏待处理还包含其他课程。现状的本课程待审核为 12 条，样板用 11 条测试末页最后一条移出。两侧使用独立的归属申请样例，数量差异不代表审核结果变化。

**暂未解决的跨端差异。** 学生端原样板 S45 用通用文案演示驳回，管理端样板已标明具体原因对学生可见。正式学生组件有原因展示入口。实施联验需用同一条实际驳回意见比对两端。此次保留学生端原样板，不将模拟通过路径当成驳回文字已贯通。

## 4. 验证与证据

- R1–R4 核对任务、功能、信息和步骤。原组件通过拦截读取请求装入本地样例，核查 30 道题和独立的申请队列。见[现状与限制](Stage4_Questions_Baseline.md)。原组件实测共 96 项观察，未提交业务写入。
- R5、R6 核对三屏排版、一致性和跨端含义。题库和归属表的左右内边距电脑各 20 px、平板各 16 px，题库另有 1 px 外框。工作台分别定位 F50 两次不同的确认，F61 六步使用同一果汁题。对照图按现有组件和样板分别采集。
- R7–R9 核对状态、恢复和设备操作。Chrome 电脑 1366 × 768 用鼠标及键盘，平板 1024 × 768、768 × 1024 用浏览器触控模拟。另查 1200、1199、960、959、820 宽度的 11 个主场景。旋转后核对选区、编辑内容与审核意见。缩短可用高度检查底部操作可达。

| 证据 | 范围与结果 |
| --- | --- |
| [源版布局](../../../../../output/playwright/m1-admin-questions-v01/pages.json) · [离线布局](../../../../../output/playwright/m1-admin-questions-v01/bundle.json) | 93 个场景 × 3 屏，源版和离线版各 279 组，源版另测 55 组临界宽度。检查范围含弹层、内部表格、截断、缺图与焦点。未检测到异常 |
| [题库操作](../../../../../output/playwright/m1-admin-questions-v01/verify-source.json) · [离线复验](../../../../../output/playwright/m1-admin-questions-v01/verify.json) · [学生预览](../../../../../output/playwright/m1-admin-questions-v01/pv-full.json) | 源版和离线版各 504 项操作断言，含逐题打开内容、答案与预览。另有 270 项预览检查，含漏答、混合输入、手写、照片和提交后状态，均通过 |
| [编辑](../../../../../output/playwright/m1-admin-questions-v01/editor/ed-full.json) · [控件](../../../../../output/playwright/m1-admin-questions-v01/editor/controls.json) · [选区](../../../../../output/playwright/m1-admin-questions-v01/editor/placement.json) | 分别通过 84、117、37 项检查。包括选项重排、正确答案随动、题面锁定、选区调整与旋转 |
| [归属队列与裁决](../../../../../output/playwright/m1-admin-questions-v01/scope/verify.json) · [跨端回执](../../../../../output/playwright/m1-admin-questions-v01/scope/bridge.json) | 324 项队列、裁决与恢复检查，另有 27 项跨端检查，均通过。脚本在两个本地样板之间传同一模拟回执，重复传递未重复收录 |
| [逐页工作台](../../../../../output/playwright/m1-admin-questions-v01/workbench/checked.json) · [流程复验](../../../../../output/playwright/m1-admin-questions-v01/workbench/flows.json) · [补充核查](../../../../../output/playwright/m1-admin-questions-v01/extra.json) | 33 个页面对照入口，5 条流程每屏 24 步。另查对照图、表格边距、键盘导航、来源重置、审核信息与预览隔离、核验回执和停用重试，均通过 |

上述数字按各脚本分别统计，存在交叉，不相加为独立业务用例。屏幕验证使用浏览器模拟，未连接物理平板或真实输入法。

## 5. 交接与范围

本批仅更新评审工作台、设计规范、报告和本地交互样板。未修改正式代码，未连接 K3s，未调用实际模型、裁图、收录、核验或停用接口。正式组件的观察和样板的预期结果分别保留。后续实施至少要回读以下事实。

1. 在真实课程带来源进入、重置和刷新，确认地址栏、当前筛选及定位一致。验证权限变化和旧来源失效的回退。
2. 持久化选项、正确答案和裁图后重新打开，比对管理员预览与学生实收内容。核验、重解析、停用分别检查权限、写入冲突、历史保留与供题资格。
3. 通过、驳回、撤回、复用、重复回执及检测占用分别核对申请、错题本、已见记录与题库状态。只有实际成功收录才因本次申请计入已见。驳回原因在两端按原文核对。

后续见[第七批学习目标](Stage4_Admin_Targets.md)。

## 修订记录

| 版本 | 日期 | 说明 |
| --- | --- | --- |
| v0.1 | 2026-12-30 | 提交课程题库与错题归属审核 11 页、4 条主流程和 F61 跨端联查的样板、结论与验证记录。 |
| v0.2 | 2026-12-30 | 第六批用户评审通过，保留现状与正式联验边界。学习目标转入第七批。 |
