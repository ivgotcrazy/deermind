# M1 阶段 4 第七批 · 学习目标

> **版本**　v0.2<br>
> **文档性质**　管理端逐页评审，覆盖 A56–A62、F51–F52，联查 A27 创建入口和已有空间的采用版本说明<br>
> **状态**　用户已通过第七批评审。限设计与本地交互样板<br>
> **上游依据与基线**　[专项规划](README.md) · [目标入口](Stage1_Global_Review.md#admin-navigation) · [范围清单](Inventory.md#admin) · [评审规范](Review_Standard.md) · [管理端规范 v0.15](Admin_UI_Standard.md#targets-review) · [第六批](Stage4_Admin_Questions.md) · [现状证据](Stage4_Targets_Baseline.md)<br>
> **维护责任**　Codex 维护样板与验证记录，用户确认设计<br>
> **评审记录**　2026-12-30 第七批已通过，进入学习空间逐页评审<br>
> **写作规范**　[设计文档规范 v1.1](../../../../top/DeerMind_Design_Document_Standard_v1.1.md)<br>
> **更新日期**　2026-12-30<br>
> **修订说明**　登记第七批设计通过，保留正式联验边界。

## 1. 建议先走三条路径

[逐页前后对照](../../../../../output/playwright/m1-admin-targets-v01/index.html#A56-1366)　·　[独立离线样板](../../../../../output/playwright/m1-admin-targets-v01/DeerMind-Admin-Targets-v0.1.html)　·　[本地源版](admin-targets/index.html)　·　[评审工作台](index.html#A56)

1. [从较早的发布版发起](admin-targets/index.html?scene=models)。在领域模型 v11 点击「创建学习目标」，填写名称，进入第二步。核对选中的仍是 v11。勾选一项，再尝试切到 v12，分别验证取消与确认。
2. [自动保存失败](admin-targets/index.html?scene=saveFail)。修改名称，立即切换侧栏。先留在原页确认输入仍在，再重试并离开。返回学习目标，检查标题与步骤。
3. [发布回执丢失](admin-targets/index.html?scene=unknown)。点击「确认发布」，选择「稍后核对」，返回列表并刷新。从「发布待核对」的记录进入，查询原请求。对比[仍在处理](admin-targets/index.html?scene=processing)与[明确未受理](admin-targets/index.html?scene=absent)允许采取的动作。

对照页的左图来自正式组件，右图来自本地样板。两边分别使用受控数据，数量与版本号不同。正式组件使用发布版 v13、v12 和草稿 v14。样板用第一单元任务构造发布版 v12、v11 和草稿 v13，便于观察版本切换后可用任务变化。跨步连续操作请在一个场景内完成。工作台按步骤载入独立样例，切换预设会重置本地演示数据。

## 2. 逐页结论

页面名进入样板，尺寸链接打开同一页的调整前后对照。P1、P2 描述现状风险。样板演示建议处理方式，正式客户端尚未整改。

| 页面 | 现状和影响 | 设计及复验要点 | 对照 |
| --- | --- | --- | --- |
| [A56 学习目标列表](admin-targets/index.html?scene=list) | P2　未选课草稿可能被显示为第一门未绑定教材的课程，搜索也会匹配。第 2 页打开再返回落回第 1 页。读取失败与空列表混在一起 | 课程必须有有效关联才显示名称。列表可找未选课草稿。筛选、新建、结果和分页同一面板。竖屏把领域课程放到名称下，返回原行与有效页 | [电脑](../../../../../output/playwright/m1-admin-targets-v01/index.html#A56-1366) · [横屏](../../../../../output/playwright/m1-admin-targets-v01/index.html#A56-1024) · [竖屏](../../../../../output/playwright/m1-admin-targets-v01/index.html#A56-768) |
| [A57 选择课程与目标名称](admin-targets/index.html?scene=course) | P1　同一草稿保存失败后，点正文返回会留页，立即切侧栏却会丢失最新输入。全局入口不能验证从指定版本直达 | 两入口共用编辑页。预选不创建。菜单、列表和后退走同一保存判断。失败可留页、重试或明确放弃。切换课程先说明将清空的任务数 | [电脑](../../../../../output/playwright/m1-admin-targets-v01/index.html#A57-1366) · [横屏](../../../../../output/playwright/m1-admin-targets-v01/index.html#A57-1024) · [竖屏](../../../../../output/playwright/m1-admin-targets-v01/index.html#A57-768) |
| [A58 达标要求与任务选择](admin-targets/index.html?scene=tasks) | P2　原版保留跨章选择，但整项采用和仅看任务详情容易混淆，缺模型时难以直接去正确课程 | 左侧勾选与查看分离，右侧展示完整能力要求和评价方面。按章节或任务、知识筛选，支持仅看已选。换版取消不丢选择，缺判据时阻止进入发布 | [电脑](../../../../../output/playwright/m1-admin-targets-v01/index.html#A58-1366) · [横屏](../../../../../output/playwright/m1-admin-targets-v01/index.html#A58-1024) · [竖屏](../../../../../output/playwright/m1-admin-targets-v01/index.html#A58-768) |
| [A59 目标学生端预览](admin-targets/index.html?scene=preview) | P2　10 项长预览的原弹窗高 942 px，返回按钮在首屏外。预览缺少保持说明 | 按所选范围预览，能力、要求、理解专项与延时复测分开呈现。标题和返回操作固定，长正文滚动。关闭后回到原选择和位置 | [电脑](../../../../../output/playwright/m1-admin-targets-v01/index.html#A59-1366) · [横屏](../../../../../output/playwright/m1-admin-targets-v01/index.html#A59-1024) · [竖屏](../../../../../output/playwright/m1-admin-targets-v01/index.html#A59-768) |
| [A60 发布前检查与课程应用](admin-targets/index.html?scene=ready) | P2　现有平板横、竖屏检查表还需横滚 81、91 px。检查成功但不允许发布时没有重新检查入口 | 顶端核对范围，检查结果和达标要求可切换。阻断优先定位到所涉任务。受限与禁止发布分别提示，能否发布按本次检查结论。已发布默认回看采用结果 | [电脑](../../../../../output/playwright/m1-admin-targets-v01/index.html#A60-1366) · [横屏](../../../../../output/playwright/m1-admin-targets-v01/index.html#A60-1024) · [竖屏](../../../../../output/playwright/m1-admin-targets-v01/index.html#A60-768) |
| [A61 确认发布与核对回执](admin-targets/index.html?scene=publish) | P2　未知、处理中和查询失败都可能出现重试。离开重进后原请求入口消失，易重复操作。未证实服务端会重复发布 | 确认列出目标、课程、模型、任务数、章节与原空间影响。原请求未决时，详情、列表和待处理均能继续核对。仅明确未受理且允许重试时沿用原请求 | [电脑](../../../../../output/playwright/m1-admin-targets-v01/index.html#A61-1366) · [横屏](../../../../../output/playwright/m1-admin-targets-v01/index.html#A61-1024) · [竖屏](../../../../../output/playwright/m1-admin-targets-v01/index.html#A61-768) |
| [A62 删除学习目标](admin-targets/index.html?scene=remove) | P2　原确认框初始焦点在删除按钮。仅凭已发布状态无法说明是否存在空间引用，操作时还可能出现并发变化 | 写明对象与后果，取消默认聚焦。引用阻断时无删除确认。版本变化或新增引用时保持原记录。删除末页最后一项回到有效页，结果未知先回读 | [电脑](../../../../../output/playwright/m1-admin-targets-v01/index.html#A62-1366) · [横屏](../../../../../output/playwright/m1-admin-targets-v01/index.html#A62-1024) · [竖屏](../../../../../output/playwright/m1-admin-targets-v01/index.html#A62-768) |

## 3. 跨页走查与异常恢复

| 流程 | 操作与预期 | 异常复验入口 |
| --- | --- | --- |
| [F51 查找与新建](index.html#F51) | 全局新建可带入筛选中的课程。模型入口取明确点击的版本，优先于上次浏览位置。步骤条在三步间切换，顶栏回全局列表。来源独立提供「返回领域模型」 | [未选课草稿](admin-targets/index.html?scene=noCourseDraft) · [旧版直达](admin-targets/index.html?scene=pinned) · [无发布版](admin-targets/index.html?scene=noVersion) |
| F51 选择与预览 | 点任务名只看详情，勾选才纳入。第一、二节共用的「用乘倒数法计算分数除法」只计一次，同时采用两节。清空筛选结果保留其他任务。预览只显示已选能力，不加入前置任务 | [跨节](admin-targets/index.html?scene=cross) · [局部读取失败](admin-targets/index.html?scene=partial) · [更换版本](admin-targets/index.html?scene=switchVersion) · [14 项预览](admin-targets/index.html?scene=longPreview) |
| F51 保存与离开 | 修改名称后立即切菜单，先处理最新修改。失败可继续编辑，重试成功自动离开，明确放弃才丢弃未保存改动。重新打开恢复可用步骤 | [保存冲突](admin-targets/index.html?scene=saveConflict) · [离开拦截](admin-targets/index.html?scene=leave) |
| [F52 检查与发布](index.html#F52) | 按章核对阅读、讲解与答疑、练习反馈、正式检测，整项目标核对评价。受限是否允许发布取决于检查结果。章节未覆盖时优先展示原因并定位受影响的已选项。只点上一步和下一步不能清除问题 | [阻止发布](admin-targets/index.html?scene=blocked) · [阅读受限](admin-targets/index.html?scene=limited) · [确认时已变化](admin-targets/index.html?scene=checkChanged) |
| F52 结果恢复 | 收到成功回执再显示已发布。未决时从待处理、列表或目标详情回到同一请求。处理中、查询失败或回执不全均不能再次确认。重试沿用原请求编号、检查引用和原采用版本 | [稍后核对](admin-targets/index.html?scene=later) · [查询失败](admin-targets/index.html?scene=queryError) · [信息不足](admin-targets/index.html?scene=incomplete) · [相同内容](admin-targets/index.html?scene=same) |
| F52 回看与删除 | 已发布目标先看采用结果，课程与任务只读。确认删除前区分草稿、未被引用的已发布目标和正在使用的目标。操作期间增加引用时保留原目标并解释原因 | [已有空间](admin-targets/index.html?scene=used) · [新增引用](admin-targets/index.html?scene=newUse) · [结果待核对](admin-targets/index.html?scene=deleteUnknown) · [末页删除](admin-targets/index.html?scene=deleteLast) |

### 版本与空间

- **目标修订**区分同一学习目标的保存结果。编辑草稿不会为学生创建新的采用版。
- **领域模型版本**决定可选任务、要求和关联章节。只有可用的已发布模型提供创建入口。
- **采用版本**表示学生可据此创建空间的发布结果。新建其他学习目标不会替换同课程的旧目标。[已有采用版情景](admin-targets/index.html?scene=replace)独立模拟本目标已有历史采用版本。旧空间继续使用创建时的版本。样板没有提供编辑已发布目标的入口。

## 4. 验证记录

| 检查 | 结果和证据 |
| --- | --- |
| R1–R4 目标、功能、信息与操作成本 | [原组件现状](Stage4_Targets_Baseline.md)共 138 项观察，21 张主图和 24 张补充图。包含实际问题。模型入口直接带入领域、课程和发布版本，避免再次选择。草稿回原步骤，已发布目标直接看采用结果 |
| R5、R6 视觉与跨页一致性 | [三屏逐页图册](../../../../../output/playwright/m1-admin-targets-v01/index.html#A56-1366)含 21 组对照。[工作台](../../../../../output/playwright/m1-admin-targets-v01/workbench/checked.json)复核 21 个页面入口、两流程三屏共 39 步及对应 39 次历史返回。[图册入口](../../../../../output/playwright/m1-admin-targets-v01/workbench/gallery.json)按三种尺寸核对 73 个场景 |
| R7–R9 状态、恢复和设备 | [源版布局](../../../../../output/playwright/m1-admin-targets-v01/pages.json) 73 × 3 组场景及 35 组临界宽度，[离线版布局](../../../../../output/playwright/m1-admin-targets-v01/bundle.json) 219 组。检查弹层边界、表格横滚、内容遮挡与焦点，未检出越界 |
| 业务操作 | [源版](../../../../../output/playwright/m1-admin-targets-v01/actions.json)和[离线版](../../../../../output/playwright/m1-admin-targets-v01/actions-pack.json)每屏各 117 项，共各 351 项通过。含列表筛选、草稿保存、预选旧版、逐项和批量选择、预览、检查、发布、回执及删除 |
| 补充边界 | [三屏 42 项](../../../../../output/playwright/m1-admin-targets-v01/edges.json)通过。包含 160 字目标、旋转前后的章筛选和查看项、历史返回、键盘焦点、预览与要求一致性。检查表含边线两侧距离电脑各 21 px、平板各 17 px，内部无横滚 |

Chrome 159。电脑 1366 × 768 使用鼠标和键盘，平板 1024 × 768、768 × 1024 使用浏览器触控模拟。另核对宽度 1200、1199、960、959、820 的 7 个主场景。不同脚本覆盖内容有交叉，不把断言数当作独立业务数量。初次附加检查把「化为最简形式」写成未在任务原文中出现的「化简」，核对实际定义后按原文重跑。

## 5. 正式实施交接

**试用前优先处理草稿丢失。** 对照[当前草稿写入](../../../../../src/m1/clients/src/admin/features/learning/TargetWorkspace.vue#L510)和[工作区导航](../../../../../src/m1/clients/src/admin/App.vue#L65)，同一次离开须等待当前写入和随后发生的最新修改。按网络延迟、首次失败、重试及并发更改分别检查最终请求内容和重开后的数据。

1. **正式数据与绑定。** 课程须有有效教材引用才可关联。验证无权限、绑定变化、跨章整项选择、缺判据和受限提示。核对[目标完整性](../../../../../src/m1/server/src/deermind/product/learning/targets.py#L145)及学生真实可见内容。全局新建带入已筛课程、缺版本直达领域模型是本批建议。
2. **检查与回读。** 按[实际应用逻辑](../../../../../src/m1/clients/src/admin/features/learning/CourseApplication.vue#L174)及服务回执定义验证权限、检查过期、原请求查询、重复点击和重复回执。正式实施须证明既有空间不换版、新建空间使用正确内容，无新增采用版时也能说明原因。
3. **删除。** 复验[版本和空间引用校验](../../../../../src/m1/server/src/deermind/product/learning/targets.py#L429)。当前列表本身没有完整空间引用信息，提前提示须有可靠依据。最终以服务端裁决为准。删除成功后同时回读管理列表和学生可选目标。
4. **范围。** 样板只在本地模拟存储、发布和状态恢复。非本批的课程绑定、领域模型其他操作和学习空间只示范入口与返回。现状检查通过浏览器拦截接口，未写入真实数据。未修改正式代码，未部署 K3s，未在实体平板或真实中文软键盘上测试。

按[原规划](Stage1_Global_Review.md)进入[学习空间逐页评审](Stage4_Admin_Spaces.md)。

## 修订记录

| 版本 | 日期 | 说明 |
| --- | --- | --- |
| v0.1 | 2026-12-30 | 提交学习目标 7 页、2 条流程的现状、交互样板、三屏验证和实施交接。 |
| v0.2 | 2026-12-30 | 第七批设计已通过，进入第八批学习空间评审。 |
