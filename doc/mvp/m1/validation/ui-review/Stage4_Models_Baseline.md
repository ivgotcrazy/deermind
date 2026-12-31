# M1 管理端第四批 · 领域模型、知识与任务现状核查

> **版本**　v0.2<br>
> **文档性质**　[UI 和交互优化专项](README.md)阶段 4 第四批现状证据，覆盖 [A27–A40](Inventory.md#admin) 和 F38–F43<br>
> **状态**　正式组件已在本地核查，随第四批设计通过评审<br>
> **上游依据与基线**　[评审规范](Review_Standard.md) · [管理端规范](Admin_UI_Standard.md) · [第三批现状](Stage4_Editions_Baseline.md) · [版本工作区](../../../../../src/m1/clients/src/admin/features/materials/EditionWorkspace.vue) · [知识与任务](../../../../../src/m1/clients/src/admin/features/materials/TeachingTaskEditor.vue)<br>
> **维护责任**　Codex 核对原组件、受控输入和操作结果，用户评审改进方案<br>
> **评审记录**　2026-12-30 使用第一单元教材原图和领域模型样例，第四批设计已通过<br>
> **写作规范**　[设计文档规范](../../../../top/DeerMind_Design_Document_Standard_v1.1.md)<br>
> **更新日期**　2026-12-30<br>
> **修订说明**　用户通过第四批设计，正式实施与真实环境验收仍待后续阶段。

---

## 1. 核查方式

在 Chrome 159.0.8154.108 离线加载现有管理端 Vue 组件及项目样式。浏览器所有 HTTP 请求由本地脚本接管，只允许匹配的本地 GET 响应。实时连接在本地模拟。电脑使用鼠标，平板横竖屏启用触控模拟。操作从课程已绑定的教材进入，始终使用领域模型菜单打开知识与任务。

沿用[第一单元内容树样例](admin-parsing/tree-data.js)和北师大版《分数除法》教材原图。受控输入包括教材内容 v3、领域模型 v12 草稿、v11 已发布、v10 生成失败、v9 历史数组结构。主样例包含 8 项知识、10 项任务、1 项待核对和 1 个未入选候选。提炼依据提供一条示例判据。原稿、状态、版本号、任务关系与核对理由均为本地演示数据。样例数量仅服务交互走查。

## 2. 逐页观察

| 页面 | 现有组件的表现 | 改进时要核对 |
| --- | --- | --- |
| A27 领域模型版本 | 12 个版本分页展示。v12 可见待核对数，v10 有继续提炼，v11 有基准题、复制、删除，缺少已确认的「创建学习目标」。平板两种方向都要横滚才能看见操作 | 名称和关键操作同时可见。从发布版本进入创建目标必须携带所选版本。基准题详审另按 A41–A43 执行 |
| A28 生成模型草稿 | 确认框列出已发布教材内容，说明消耗额度和保留旧版。无可用来源或生成中均禁用生成。无来源时只见「暂无版本」 | 区分缺来源和正在生成，分别给出发布教材和查看进度的去向 |
| A29 工作区 | v12 可切换到只读原稿再返回。只看待核对时结果从 10 条降到 1 条，页签仍写 10。知识无匹配时左侧提示暂无知识，右侧提示请选择 | 区分总量和命中量。无匹配时直接提示清除筛选。区分原稿、草稿和发布只读 |
| A30 知识详情 | 「分数除以整数的等分意义」同时有 1 项直接考查和 1 项教学中运用。打开「说明分数除以整数的意义」后能返回原知识 | 保留两类关系及评价含义。跳转后应保留列表、筛选和阅读位置 |
| A31 提炼依据 | 显示教学意图、理由与原文链接。页签的「1」取自判据总数，当前内容展示意图。源码中有意图引用时，逐条判据处于互斥的另一分支 | 标明数量对应的对象。若数据同时含意图与判据，应能分别回看。缺原记录不推断判定结果 |
| A32 教材出处 | 从知识打开「求 4/7 的一半」，弹窗读到第 3 页 006.jpg 和原文，关闭后保留原知识和「教材出处」。电脑首屏只露出高亮区上部 | 打开即可看清目标位置，核对页码、版本和原文。失效时保留上下文 |
| A33 新增知识 | 新增表单同时带入配套知识理解任务。空表单保存被拦截。编辑时禁用返回模型列表。电脑可滚动内容 2061 px，可见高度 545 px | 入口应直接说明同时创建理解任务，标明分段和必填项。保存失败时定位字段，离开前处理未保存内容 |
| A34 任务详情 | 运用任务「用乘倒数法计算分数除法」展示能力要求、依据和证据不足示例，后面是独立、理解、迁移、保持。屏高 768 px 时首屏没有完整评价要求 | 能定位评估要求和关联依据，理解任务与运用任务区分，迁移待定不显示为已启用 |
| A35 编辑任务 | 新增一行空能力要求再保存，表单提示填写或移除空白条目。当前错误消息未指出行号 | 定位新增的那一行，已有内容应保留。理解目标及理解要求随启用状态校验 |
| A36 关系 | 编辑区区分直接考查、关联知识和前置任务。运用任务没有核心知识，已有一项运用关系与一项前置，能读到理由及教材依据 | 直接考查和教学参考分开。失效引用、自指、循环和重复须分别提示，不能静默删除引用 |
| A37 移除 | 有「画图表示分数平均分的过程」引用时，移除等分意义被拦截。改选「按分数单位个数平均分」能看到知识和唯一配套任务名称，取消后仍可操作 | 区分整组移除与单项删除，显示阻塞对象和版本。移除与发布前核对的结果分别确认 |
| A38 争议核对 | 展开计算与推导争议，核对区有编辑任务和移出操作，底栏同时有编辑和删除。保留现状但未填理由时不能确认 | 写清是仅改任务，还是连同核对项一起处理。已处理、重新打开、跨任务事项应能查到对应记录 |
| A39 未入选候选 | 从知识列表打开抽屉，再选「除数不能是零」查看排除理由及原始依据。可回候选列表或关闭抽屉 | 合并应指明目标，排除应有理由。保留候选与正式条目之间的界限 |
| A40 历史视图 | 从 v9 打开旧版知识，可见含义、条件和相关任务。旧定义使用独立抽屉。v11 当前结构的已发布版不显示编辑和新增 | 区分旧结构和普通只读。仅存名称时保留信息缺失提示，不推断现行关系或能力要求 |

## 3. 视口与证据

表格横向滚动量取表身内容宽度减可见宽度。页面本身无水平滚动时，表格仍可能需要横滚。电脑宽度 1366 px 时表格差值为 0，平板横屏 1024 px 时为 262 px，平板竖屏 768 px 时为 287 px。

| 页面与状态 | 电脑 1366 × 768 | 平板横屏 1024 × 768 | 平板竖屏 768 × 1024 |
| --- | --- | --- | --- |
| A27 · 领域模型版本 | [查看](../../../../../output/playwright/m1-admin-models-v01/before/A27-1366.png) | [查看](../../../../../output/playwright/m1-admin-models-v01/before/A27-1024.png) | [查看](../../../../../output/playwright/m1-admin-models-v01/before/A27-768.png) |
| A28 · 生成草稿 | [查看](../../../../../output/playwright/m1-admin-models-v01/before/A28-1366.png) | [查看](../../../../../output/playwright/m1-admin-models-v01/before/A28-1024.png) | [查看](../../../../../output/playwright/m1-admin-models-v01/before/A28-768.png) |
| A29 · 只看待核对 | [查看](../../../../../output/playwright/m1-admin-models-v01/before/A29-1366.png) | [查看](../../../../../output/playwright/m1-admin-models-v01/before/A29-1024.png) | [查看](../../../../../output/playwright/m1-admin-models-v01/before/A29-768.png) |
| A30 · 知识详情 | [查看](../../../../../output/playwright/m1-admin-models-v01/before/A30-1366.png) | [查看](../../../../../output/playwright/m1-admin-models-v01/before/A30-1024.png) | [查看](../../../../../output/playwright/m1-admin-models-v01/before/A30-768.png) |
| A31 · 提炼依据 | [查看](../../../../../output/playwright/m1-admin-models-v01/before/A31-1366.png) | [查看](../../../../../output/playwright/m1-admin-models-v01/before/A31-1024.png) | [查看](../../../../../output/playwright/m1-admin-models-v01/before/A31-768.png) |
| A32 · 对照原页 | [查看](../../../../../output/playwright/m1-admin-models-v01/before/A32-1366.png) | [查看](../../../../../output/playwright/m1-admin-models-v01/before/A32-1024.png) | [查看](../../../../../output/playwright/m1-admin-models-v01/before/A32-768.png) |
| A33 · 知识与配套任务 | [查看](../../../../../output/playwright/m1-admin-models-v01/before/A33-1366.png) | [查看](../../../../../output/playwright/m1-admin-models-v01/before/A33-1024.png) | [查看](../../../../../output/playwright/m1-admin-models-v01/before/A33-768.png) |
| A34 · 运用任务详情 | [查看](../../../../../output/playwright/m1-admin-models-v01/before/A34-1366.png) | [查看](../../../../../output/playwright/m1-admin-models-v01/before/A34-1024.png) | [查看](../../../../../output/playwright/m1-admin-models-v01/before/A34-768.png) |
| A35 · 编辑运用任务 | [查看](../../../../../output/playwright/m1-admin-models-v01/before/A35-1366.png) | [查看](../../../../../output/playwright/m1-admin-models-v01/before/A35-1024.png) | [查看](../../../../../output/playwright/m1-admin-models-v01/before/A35-768.png) |
| A36 · 关联知识与前置任务 | [查看](../../../../../output/playwright/m1-admin-models-v01/before/A36-1366.png) | [查看](../../../../../output/playwright/m1-admin-models-v01/before/A36-1024.png) | [查看](../../../../../output/playwright/m1-admin-models-v01/before/A36-768.png) |
| A37 · 移除整组确认 | [查看](../../../../../output/playwright/m1-admin-models-v01/before/A37-1366.png) | [查看](../../../../../output/playwright/m1-admin-models-v01/before/A37-1024.png) | [查看](../../../../../output/playwright/m1-admin-models-v01/before/A37-768.png) |
| A38 · 发布前核对 | [查看](../../../../../output/playwright/m1-admin-models-v01/before/A38-1366.png) | [查看](../../../../../output/playwright/m1-admin-models-v01/before/A38-1024.png) | [查看](../../../../../output/playwright/m1-admin-models-v01/before/A38-768.png) |
| A39 · 未入选候选详情 | [查看](../../../../../output/playwright/m1-admin-models-v01/before/A39-1366.png) | [查看](../../../../../output/playwright/m1-admin-models-v01/before/A39-1024.png) | [查看](../../../../../output/playwright/m1-admin-models-v01/before/A39-768.png) |
| A40 · 历史知识详情 | [查看](../../../../../output/playwright/m1-admin-models-v01/before/A40-1366.png) | [查看](../../../../../output/playwright/m1-admin-models-v01/before/A40-1024.png) | [查看](../../../../../output/playwright/m1-admin-models-v01/before/A40-768.png) |

[采集记录](../../../../../output/playwright/m1-admin-models-v01/before/metrics.json)按设备记录 42 张主图和 48 条操作观察。每种尺寸独立验证原稿与发布只读、筛选、原页加载与返回、新建校验、关系阻塞、移除取消、保留理由、无可用来源和生成中等分支。表内对自指、循环、跨任务、缺失资料的改进要求，还需结合样板和正式联验验证。

## 4. 边界

未向 K3s 发起请求，未实际生成、发布、写入、删除或恢复任何数据。F38–F43 中与生成、处理、保存相关的走查均止于正式组件的操作入口、界面校验或确认前，后端回执和状态回读需实施后验证。A18 真实进度、A41–A43 基准题和 A57 目标编辑由各自流程继续承接。虚拟触控视口不能验证实机触感与软键盘遮挡。

## 修订记录

| 版本 | 日期 | 说明 |
| --- | --- | --- |
| v0.1 | 2026-12-30 | 完成 A27–A40 正式组件现状核查，分列已测行为、改进要求与联验范围。 |
| v0.2 | 2026-12-30 | 用户通过第四批设计，正式实施与真实环境验收仍待后续阶段。 |
