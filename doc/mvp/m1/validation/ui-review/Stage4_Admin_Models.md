# M1 阶段 4 第四批 · 领域模型、知识与任务

> **版本**　v0.2<br>
> **文档性质**　管理端逐页评审，覆盖 A27–A40 和 F38–F43，联查 A18<br>
> **状态**　用户评审通过。仅更新设计与本地验证材料<br>
> **上游依据与基线**　[专项规划](README.md) · [管理端顺序](Stage1_Global_Review.md) · [范围清单](Inventory.md#admin) · [评审规范](Review_Standard.md) · [管理端规范 v0.12](Admin_UI_Standard.md#models-review) · [第三批](Stage4_Admin_Editions.md) · [原组件实测](Stage4_Models_Baseline.md)<br>
> **维护责任**　Codex 维护样板与验证记录，用户确认设计<br>
> **评审记录**　2026-12-30 用户通过第四批领域模型、知识与任务设计<br>
> **写作规范**　[设计文档规范 v1.1](../../../../top/DeerMind_Design_Document_Standard_v1.1.md)<br>
> **更新日期**　2026-12-30<br>
> **修订说明**　用户通过第四批设计，正式实施与真实环境验收仍待后续阶段。

---

## 1. 评审入口与建议路径

[逐页前后对照](../../../../../output/playwright/m1-admin-models-v01/index.html#A27-1366) · [离线交互样板](../../../../../output/playwright/m1-admin-models-v01/DeerMind-Admin-Models-v0.1.html) · [源文件版](admin-models/index.html) · [评审工作台](index.html)

1. 从[版本列表](admin-models/index.html?scene=models)进入 v12 的「待核对」，选画图争议。查教材、切换关联任务，编辑后保存。核对数应保持，明确处理后才减少。
2. 从[知识详情](admin-models/index.html?scene=knowledge)分别进入直接考查和教学中运用，查看评价要求，返回原知识。试试在竖屏切换，并对照原稿。
3. 从[任务关系](admin-models/index.html?scene=relations)试加一个会形成环的前置任务，再看[整组移除](admin-models/index.html?scene=removeGroup)、[发布阻断](admin-models/index.html?scene=modelStructure)和[历史版](admin-models/index.html?scene=legacyThin)。

顶部深色工具栏只用于评审，选择场景会重置示例。纯预览可按 Alt + R 退出。离线包可单独打开，前后对照需保留同目录图片。

## 2. 现状与方案

| 优先级 | 现状或风险 | 本批设计取舍 |
| --- | --- | --- |
| 高 | 原组件的版本表在横屏、竖屏分别需额外横滚 262、287 px。可用发布版缺少创建学习目标入口 | 电脑、横屏、竖屏从 6 列收为 5、3 列，日期并入版本信息。核对和操作仍在视口内。只有可用发布版提供带版本创建目标 |
| 高 | 版本、原稿、当前稿易混淆。原组件有教学意图时看不到同条的原判据 | 版本选择器保留状态和教材来源。原稿锁定编辑。修订内容、原教学意图、历史判断与争议分开标注，原数据缺项明示 |
| 高 | 知识与任务编辑表单实测约 2061 / 2215 px，常用视区约 545 px。关系错误可能藏在其他字段中 | 按编辑对象、能力要求、评价与关系分区，保留提交区。错误带回相应字段。新增知识和理解任务一起保存 |
| 高 | 现状核对与详情同时出现两套编辑、移出动作，改了内容容易被当作已核对 | 待核对页签仅保留一组相关操作。保存后未决数不变，保留、重开要求说明。只有明确确认「移出并完成核对」才一起处理 |
| 中 | 竖屏同时挤列表和详情、对照原页只看到高亮的一部分，返回容易丢失筛选 | 电脑及横屏分栏，竖屏在列表与详情间切换。返回恢复原筛选与位置。对照定位已知坐标，原页无定位时不画框 |

上表按业务影响安排阅读顺序。现状证据来自同一单元的受控数据和现有组件。样板用独立的状态副本演示，前后两侧按操作对照。A31 分别看知识与任务，A37 分别看整组和单项，A38 的争议样例、A40 的历史版本号存在差异。

## 3. 逐页评审

| 页面 | 页面职责与关键交互 | 重点状态和异常 |
| --- | --- | --- |
| [A27 领域模型版本](admin-models/index.html?scene=models) | 识别教材依据、模型状态、待处理数量、来源及可执行操作。分页、复制、删除、发布、目标交接 | 空列表、读取失败、复制回执丢失、未核对、结构缺项、基准题未就绪、发布冲突、已引用 |
| [A28 生成模型草稿](admin-models/index.html?scene=generate) | 选已发布教材内容，核对消耗后提交，转 A18 看原执行 | 无来源、提交时失效、未受理、受理未知、排队、提炼中、断线、可续、需重建、完成 |
| [A29 知识与任务](admin-models/index.html?scene=workspace) | 侧栏保留领域模型。搜索、章节、任务类型、仅待核对，切原稿或切版本 | 原稿和已发布只读、无搜索结果、待核对筛选、竖屏返回、原稿缺项 |
| [A30 知识详情](admin-models/index.html?scene=knowledge) | 突出知识名称、含义和条件。直接考查用来评价知识，教学中运用只显示引用 | 正常配套、无关联、多个理解任务异常、前后项边界、往返任务 |
| [A31 提炼依据](admin-models/index.html?scene=evidence) | 原稿判断和当前稿可比较，逐条打开有记录的判据，回看原文及分歧 | 手工、缺失、合并、两轮不一致。仅对留有记录的示例展示全部 13 / 12 条旧判据 |
| [A32 教材出处](admin-models/index.html?scene=sources) | 主教学与复用分别展开，查看原题与原页，关闭后回到出处 | 无来源、失效节点、无坐标、多个选区、加载失败重试 |
| [A33 知识与配套任务](admin-models/index.html?scene=newKC) | 核对章节、含义、条件、意图和原文，新增同步填写配套理解任务 | 空提交、缺教学依据、缺任务、已有任务、取消和放弃修改 |
| [A34 任务定义](admin-models/index.html?scene=task) | 目标、全部必备要求和依据，按独立、理解、迁移、保持显示。区分前置与反向关系 | 运用与理解任务、理解未启用、迁移待定、基准题交接和旧方法 |
| [A35 任务编辑](admin-models/index.html?scene=editTask) | 创建运用任务、补配理解任务、增删要求和依据、启停理解、编辑迁移约束 | 必填、互斥、保存失败保留、编辑取消、从核对补建带入来源 |
| [A36 任务关系](admin-models/index.html?scene=relations) | 核心知识、教学运用、前置任务各自处理，关联时核对理由、节点与反向引用 | 失效、重复、自指、成环、唯一直接考查、被其他任务使用 |
| [A37 移除](admin-models/index.html?scene=remove) | 先说明对象、配套条目和依赖，确认后定位保留项 | 取消、整组、单一理解任务、被依赖、失败再试 |
| [A38 发布前核对](admin-models/index.html?scene=review) | 整版待办定位条目，查依据，保留、修订、补建、移出或重开 | 关联多项、原条目消失、补建与核对分开、理由为空、失败保留说明、重新核对 |
| [A39 未入选候选](admin-models/index.html?scene=candidates) | 列表进详情，查看原文、排除原因或合入目标，能回到核对项 | 已排除、已合并、已核对、候选为空、筛选仍在 |
| [A40 旧版定义](admin-models/index.html?scene=legacy) | 只读查知识、任务、原版方法，切回当前草稿 | 只有名称、缺任务、未记录定义。旧版缺少适用数据时不开放创建目标 |

## 4. 六条跨页流程

| 流程 | 验证路径和判定 |
| --- | --- |
| F38 从教材提炼模型 | A27 → A28 → A18 → A29。核对来源，提交未决只能重查，接续保留原执行，完成进入指定草稿。 |
| F39 查阅与对照 | A29 → A30 → A34 → A31 → A32。按章节搜索，下钻任务，核对原稿和出处，返回恢复选择。原稿、发布版不可编辑。 |
| F40 新增知识及直接考查 | A29 → A33 → A35 → A36 → A30。空提交定位缺项，配套任务与知识一起保存，回读直接关系。 |
| F41 配置运用任务 | A29 → A35 → A36 → A34。增删要求、依据，切换理解，选用知识和前置，阻止成环和自指，核对保存结果。 |
| F42 争议与未入选项 | A29 → A39 → A38 → A32 → A38。查合并、排除、回看教材与补建，核对数只随明确结论变化，重开说明可追。 |
| F43 移除与旧版 | A29 → A37 → A29 → A40。先查引用，取消不改动，移除结果仅影响草稿。历史定义能回看、不能编辑。 |

### 三屏对照

对照页可切换尺寸、新开原尺寸截图或进入对应的交互场景。电脑模拟 1366 × 768，平板横屏 1024 × 768，竖屏 768 × 1024。

| 页面 | 电脑 | 平板横屏 | 平板竖屏 |
| --- | --- | --- | --- |
| A27 领域模型版本列表 | [1366](../../../../../output/playwright/m1-admin-models-v01/index.html#A27-1366) | [1024](../../../../../output/playwright/m1-admin-models-v01/index.html#A27-1024) | [768](../../../../../output/playwright/m1-admin-models-v01/index.html#A27-768) |
| A28 生成模型草稿 | [1366](../../../../../output/playwright/m1-admin-models-v01/index.html#A28-1366) | [1024](../../../../../output/playwright/m1-admin-models-v01/index.html#A28-1024) | [768](../../../../../output/playwright/m1-admin-models-v01/index.html#A28-768) |
| A29 知识与任务工作区 | [1366](../../../../../output/playwright/m1-admin-models-v01/index.html#A29-1366) | [1024](../../../../../output/playwright/m1-admin-models-v01/index.html#A29-1024) | [768](../../../../../output/playwright/m1-admin-models-v01/index.html#A29-768) |
| A30 知识详情 | [1366](../../../../../output/playwright/m1-admin-models-v01/index.html#A30-1366) | [1024](../../../../../output/playwright/m1-admin-models-v01/index.html#A30-1024) | [768](../../../../../output/playwright/m1-admin-models-v01/index.html#A30-768) |
| A31 提炼依据 | [1366](../../../../../output/playwright/m1-admin-models-v01/index.html#A31-1366) | [1024](../../../../../output/playwright/m1-admin-models-v01/index.html#A31-1024) | [768](../../../../../output/playwright/m1-admin-models-v01/index.html#A31-768) |
| A32 教材出处 | [1366](../../../../../output/playwright/m1-admin-models-v01/index.html#A32-1366) | [1024](../../../../../output/playwright/m1-admin-models-v01/index.html#A32-1024) | [768](../../../../../output/playwright/m1-admin-models-v01/index.html#A32-768) |
| A33 知识与配套任务编辑 | [1366](../../../../../output/playwright/m1-admin-models-v01/index.html#A33-1366) | [1024](../../../../../output/playwright/m1-admin-models-v01/index.html#A33-1024) | [768](../../../../../output/playwright/m1-admin-models-v01/index.html#A33-768) |
| A34 任务定义与评价要求 | [1366](../../../../../output/playwright/m1-admin-models-v01/index.html#A34-1366) | [1024](../../../../../output/playwright/m1-admin-models-v01/index.html#A34-1024) | [768](../../../../../output/playwright/m1-admin-models-v01/index.html#A34-768) |
| A35 新增与编辑任务 | [1366](../../../../../output/playwright/m1-admin-models-v01/index.html#A35-1366) | [1024](../../../../../output/playwright/m1-admin-models-v01/index.html#A35-1024) | [768](../../../../../output/playwright/m1-admin-models-v01/index.html#A35-768) |
| A36 任务关系 | [1366](../../../../../output/playwright/m1-admin-models-v01/index.html#A36-1366) | [1024](../../../../../output/playwright/m1-admin-models-v01/index.html#A36-1024) | [768](../../../../../output/playwright/m1-admin-models-v01/index.html#A36-768) |
| A37 移除知识或任务 | [1366](../../../../../output/playwright/m1-admin-models-v01/index.html#A37-1366) | [1024](../../../../../output/playwright/m1-admin-models-v01/index.html#A37-1024) | [768](../../../../../output/playwright/m1-admin-models-v01/index.html#A37-768) |
| A38 发布前核对 | [1366](../../../../../output/playwright/m1-admin-models-v01/index.html#A38-1366) | [1024](../../../../../output/playwright/m1-admin-models-v01/index.html#A38-1024) | [768](../../../../../output/playwright/m1-admin-models-v01/index.html#A38-768) |
| A39 未入选候选 | [1366](../../../../../output/playwright/m1-admin-models-v01/index.html#A39-1366) | [1024](../../../../../output/playwright/m1-admin-models-v01/index.html#A39-1024) | [768](../../../../../output/playwright/m1-admin-models-v01/index.html#A39-768) |
| A40 历史模型只读 | [1366](../../../../../output/playwright/m1-admin-models-v01/index.html#A40-1366) | [1024](../../../../../output/playwright/m1-admin-models-v01/index.html#A40-1024) | [768](../../../../../output/playwright/m1-admin-models-v01/index.html#A40-768) |

### 验证记录

使用 Chrome 159，平板开启触控模拟。R1–R4 核对入口、对象、功能与路径，R5–R6 检查视觉层级、组件和交互一致性，R7–R8 覆盖状态与恢复，R9 检查三种尺寸、短视口和宽度边界。以下记录包含重复操作，不能相加作为独立场景数。

| 检查范围 | 结果与复核材料 |
| --- | --- |
| 当前组件 | [原始记录](../../../../../output/playwright/m1-admin-models-v01/before/metrics.json)与[实测说明](Stage4_Models_Baseline.md)。14 页在三屏分别留图，共 42 张。测试只使用本地响应 |
| 布局与操作区 | [场景记录](../../../../../output/playwright/m1-admin-models-v01/pages.json)。67 个入口 × 3 个视口，检查页面横向溢出、按钮高度、弹层可见性和焦点。初查后扩大「待处理」与菜单按钮的操作区，确保竖屏面包屑末级完整 |
| 版本与生成 | 每种尺寸验证 25 个状态的布局和 8 组操作。[电脑](../../../../../output/playwright/m1-admin-models-v01/versions/checks-1366.json) · [横屏](../../../../../output/playwright/m1-admin-models-v01/versions/checks-1024.json) · [竖屏](../../../../../output/playwright/m1-admin-models-v01/versions/checks-768.json) · [交接](../../../../../output/playwright/m1-admin-models-v01/versions/handoff-768.json)。版本表外沿电脑 20、平板 16，首末单元格内距 12 / 8，无横向滚动 |
| 编辑和移除 | [三屏编辑记录](../../../../../output/playwright/m1-admin-models-v01/editor/checks.json)。校验必填、引用来源与理由、要求增删、理解开关、保存失败、唯一关系和移除影响。尝试将后续任务设为前置，核对阻断提示 |
| 连续操作 | [源文件](../../../../../output/playwright/m1-admin-models-v01/routes.json)与[离线包](../../../../../output/playwright/m1-admin-models-v01/routes-offline.json)各 20 组 × 3 屏。修正了从版本列表的「待处理」选择条目后没有进入工作区的问题，另核对从候选查原页返回原候选。脚本只操作最上层可交互按钮 |
| 对照和离线入口 | [入口记录](../../../../../output/playwright/m1-admin-models-v01/bench.json)。42 组前后对照，201 次离线场景打开。模拟可用高度减少 310 px 的 9 组聚焦操作，在 1200、1199、960、959、820、768 宽度下追加 18 组边界检查 |
| 本地工作台 | [工作台记录](../../../../../output/playwright/m1-admin-models-v01/workbench/checked.json)。三屏 42 组页面对照，F38–F43 各走三遍，共 81 步定位与返回。另检查 108 次既有页面或后续批次入口 |

## 5. 数据与交接边界

- 使用[第一单元内容树](admin-editions/tree-data.js)和 9 张教材原图，对应书页 2–10。样板默认模型 v12 草稿、v11 已发布、v10 历史定义，9 项知识、14 项任务、2 处待核对。不同场景单独构造异常数据。判断、数量和历史说明用于评审页面，不代表真实提炼质量。
- 本地状态只用于演示当前页。可验证刷新后已保存数据的回读及未保存离开提示。未提交的输入、抽屉开合和临时选区不承诺跨刷新恢复。切场景或重置会还原样例。
- A18 检查模型生成、继续执行和结果交接。基准题和创建学习目标只核对入口、当前课程与模型版本。基准题审核见[第五批](Stage4_Admin_Anchors.md)。
- 正式实施时需以服务端验证操作权限、来源快照、写入顺序、核对人和时间、并发冲突、版本引用、基准题发布门槛及费用回执。还需在真实平板上联验触控与系统输入法。本批未修改正式代码，未部署或操作 K3s。

## 修订记录

| 版本 | 日期 | 说明 |
| --- | --- | --- |
| v0.1 | 2026-12-30 | 第四批领域模型、知识与任务逐页评审，提交三屏对照、交互样板和验证记录。 |
| v0.2 | 2026-12-30 | 用户通过第四批设计，正式实施与真实环境验收仍待后续阶段。 |
