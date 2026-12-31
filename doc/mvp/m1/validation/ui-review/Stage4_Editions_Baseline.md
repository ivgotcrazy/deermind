# M1 管理端第三批 · 教材内容与解析现状核查

> **版本**　v0.2<br>
> **文档性质**　[UI 和交互优化专项](README.md)阶段 4 第三批现状证据，覆盖 [A16–A26](Inventory.md#admin) 和 F34–F37<br>
> **状态**　正式组件已在本地核查，随第三批样板通过设计评审<br>
> **上游依据与基线**　[评审规范](Review_Standard.md) · [管理端规范](Admin_UI_Standard.md) · [第二批现状](Stage4_Original_Baseline.md) · [阶段 2 样板](Stage2_Admin_Parsing.md) · [版本工作区](../../../../../src/m1/clients/src/admin/features/materials/EditionWorkspace.vue)<br>
> **维护责任**　Codex 核对原组件、受控输入和操作结果，用户评审改进方案<br>
> **评审记录**　2026-12-30 第三批通过。已对照第一单元原图和同一组待核对项<br>
> **写作规范**　[设计文档规范 v1.1](../../../../top/DeerMind_Design_Document_Standard_v1.1.md)<br>
> **更新日期**　2026-12-30<br>
> **修订说明**　确认第三批设计通过，保留现状证据和正式实施联验要求。

---

## 1. 核查方式

在本地隔离加载现有管理端 Vue 组件和项目样式，使用 Chrome 159.0.8154.108。每种尺寸均从课程绑定的教材进入。平板启用触控模拟。浏览器离线，拦截所有 HTTP 请求并提供样例响应，实时连接也仅在本地模拟。禁止外部请求和服务端写入。核验的是实际组件在受控输入下的表现。

样例来自[第一单元节点](admin-parsing/tree-data.js)和[阶段 2 的五处核对情境](admin-parsing/parsing.js#L44)。使用 005.jpg–013.jpg 共九张教材原图，书页 2–10。v4 草稿按样板移去第 9 页相关小问，保留 147 个节点，给出 5 条核对项，首条为第 8 页身高图。v3 为已发布版本。教材、版本、时间、生成状态和正文结构字段为演示数据。图框从原页百分比换算为现有接口的千分坐标。未运行教材解析或模型调用。

## 2. 对照时要留意的差别

| 对象 | 实测与源码 | 评审重点 |
| --- | --- | --- |
| A16 教材内容 | 从课程的「教材内容」进入。菜单已选中，面包屑停在课程名。草稿、已发布、失败和无待办草稿可区分。两种平板上表格需横向滚动才能看全操作 | 保持版本名和操作同屏。核对从列表返回的位置，避免在相似的版本上操作 |
| A17 创建教材内容 | 弹窗说明会解析 9 页、消耗模型额度、保留已有版本。取消后留在原列表 | 保留这三条信息，同时让管理员能核对教材与课程。实测到确认前，未发送生成请求 |
| A18 解析与提炼进度 | 新增 v5 处理中样例后，「创建教材内容」禁用。列表仅显示「解析中」。一次轮询返回 503 后显示状态中断和重连文案。没有步骤详情和完成比例 | 区分查询失败、请求结果未知和执行失败。正式接入必须先确认服务可提供的进度，不应虚构百分比 |
| A19 教材解析 | 通过教材与版本参数直达 v4，第 8 页、身高图和参考范围一致。核对项已展开，但首次可见的内容很少。专注模式可切换、退出 | 以核对项正文及可操作区域是否可见判断定位效果，仅选中节点还不够 |
| A20 内容树 | 点击「只看待核对」后，祖先路径保留，允许恢复全部节点。竖屏的原页与树上下排列，查看完整树需滚动 | 保持当前选中、原页和筛选条件的关系。竖屏切换时保留阅读位置 |
| A21 原文核对 | 展开第 8 页依据可见「150 cm」及位置。蓝框缺少数值，橙色虚线覆盖数值。切到第 5 页，纸板与男孩场景也有两种框 | 两种边界本来就可以不同。只有影响教材内容时才需要改图。应能直接对照实际保存范围 |
| A22 节点详情 | 打开「根据身高关系求父母身高」可见共用题干、两个小问、示意图和结构化原文入口，节点操作位于各段右侧 | 题目和题内图是不同的操作对象，编辑和删除需明确选中哪个节点 |
| A23 编辑节点 | 从身高图核对项进入编辑，因有参考框自动定位至原页。收起原页可回到表单。更改目录短标题后点取消，未出现放弃修改提示，再次打开恢复原标题 | 应将字段修改和选区修改一起纳入未保存保护 |
| A24 原图选区 | 键盘向右移动一次，蓝框左界从 57.8% 变为 58.8%，宽度维持 20.2%。取消编辑再打开恢复为 57.8% | 证明调整可撤回。核对图只读，移动不能改变参考框。保存后重读需正式联验 |
| A25 删除节点 | 从第 10 页「在方格里填分数除法的商」原文的节点操作发起，确认框仅写删除所选节点及 2 个子节点，未写节点名和版本。取消后仍可看原详情 | 确认时明确对象、子树范围和受影响引用，避免误删。未执行实际删除 |
| A26 版本操作 | 待核对 5 项的 v4 可点发布，确认框只提示整本发布和只读。v3 的复制确认说明创建独立草稿 | 核对项数量、是否允许发布、实际发布结果分开判断。两次均取消，未执行实际发布或复制 |

### 2.1 容易混淆的操作

- [版本列表与轮询](../../../../../src/m1/clients/src/admin/features/materials/EditionWorkspace.vue#L215)和[创建请求](../../../../../src/m1/clients/src/admin/features/materials/EditionWorkspace.vue#L372)有不同的恢复路径。重试待核对的提交可复用请求编号。[服务端的继续提炼](../../../../../src/m1/server/src/deermind/product/materials/editions.py#L502)仅用于可恢复的领域提炼技术故障。不能把它当成教材内容解析失败后的通用续跑。
- [教材内容发布确认](../../../../../src/m1/clients/src/admin/features/materials/EditionWorkspace.vue#L326)允许带原文疑点进入。[待核对数查询](../../../../../src/m1/server/src/deermind/product/materials/editions.py#L293)会统计原文核对项。[发布条件](../../../../../src/m1/server/src/deermind/product/materials/editions.py#L551)另查校正、版本问题、模型复核和结构合法性，不能据列表数字断定实际请求会被服务拦截，也不能据确认框断言已成功发布。正式实施应联验含未校对原文的实际发布结果。
- [删除版本](../../../../../src/m1/server/src/deermind/product/materials/editions.py#L524)检查下游引用。[删除节点](../../../../../src/m1/clients/src/admin/features/materials/BookTreeEditor.vue#L298)计算的是被选节点的整棵子树。两个操作影响范围不同。

## 3. 三屏实测记录

教材内容表格的横向滚动量按表体滚动宽度减可见宽度计算。第 8 页核对项的可见高度按卡片、树滚动容器和屏幕三者的交集计算。数据取自通过指定版本地址进入后的首屏，未手动展开或滚动。A20 与 A21 的截图已滚到对应位置，便于核对内容。A23 在收起原页后回看表单，A24 保留自动进入选区的实际位置。


| 视口 | A16 表格横向滚动 | A19 核对卡首屏可见 / 高度 | A24 选区工具和保存 |
| --- | --- | --- | --- |
| 电脑 1366 × 768 | [0 px](../../../../../output/playwright/m1-admin-editions-v01/before/A16-1366.png) | [28 / 262 px](../../../../../output/playwright/m1-admin-editions-v01/before/A19-1366.png) | [查看原页选区](../../../../../output/playwright/m1-admin-editions-v01/before/A24-1366.png) |
| 平板横屏 1024 × 768 | [116 px](../../../../../output/playwright/m1-admin-editions-v01/before/A16-1024.png) | [28 / 302 px](../../../../../output/playwright/m1-admin-editions-v01/before/A19-1024.png) | [查看原页选区](../../../../../output/playwright/m1-admin-editions-v01/before/A24-1024.png) |
| 平板竖屏 768 × 1024 | [141 px](../../../../../output/playwright/m1-admin-editions-v01/before/A16-768.png) | [0 / 262 px](../../../../../output/playwright/m1-admin-editions-v01/before/A19-768.png) | [查看原页选区](../../../../../output/playwright/m1-admin-editions-v01/before/A24-768.png) |

### 3.1 三屏原组件证据

| 页面及操作 | 电脑 | 平板横屏 | 平板竖屏 |
| --- | --- | --- | --- |
| A16 · 版本列表 | [查看](../../../../../output/playwright/m1-admin-editions-v01/before/A16-1366.png) | [查看](../../../../../output/playwright/m1-admin-editions-v01/before/A16-1024.png) | [查看](../../../../../output/playwright/m1-admin-editions-v01/before/A16-768.png) |
| A16 · 无教材内容版本 | [查看](../../../../../output/playwright/m1-admin-editions-v01/before/A16-empty-1366.png) | [查看](../../../../../output/playwright/m1-admin-editions-v01/before/A16-empty-1024.png) | [查看](../../../../../output/playwright/m1-admin-editions-v01/before/A16-empty-768.png) |
| A17 · 创建教材内容 | [查看](../../../../../output/playwright/m1-admin-editions-v01/before/A17-1366.png) | [查看](../../../../../output/playwright/m1-admin-editions-v01/before/A17-1024.png) | [查看](../../../../../output/playwright/m1-admin-editions-v01/before/A17-768.png) |
| A18 · 正在解析 | [查看](../../../../../output/playwright/m1-admin-editions-v01/before/A18-1366.png) | [查看](../../../../../output/playwright/m1-admin-editions-v01/before/A18-1024.png) | [查看](../../../../../output/playwright/m1-admin-editions-v01/before/A18-768.png) |
| A18 · 轮询中断 | [查看](../../../../../output/playwright/m1-admin-editions-v01/before/A18-offline-1366.png) | [查看](../../../../../output/playwright/m1-admin-editions-v01/before/A18-offline-1024.png) | [查看](../../../../../output/playwright/m1-admin-editions-v01/before/A18-offline-768.png) |
| A19 · 指定版本进入解析 | [查看](../../../../../output/playwright/m1-admin-editions-v01/before/A19-1366.png) | [查看](../../../../../output/playwright/m1-admin-editions-v01/before/A19-1024.png) | [查看](../../../../../output/playwright/m1-admin-editions-v01/before/A19-768.png) |
| A19 · 专注核对纸板图 | [查看](../../../../../output/playwright/m1-admin-editions-v01/before/A19-focus-1366.png) | [查看](../../../../../output/playwright/m1-admin-editions-v01/before/A19-focus-1024.png) | [查看](../../../../../output/playwright/m1-admin-editions-v01/before/A19-focus-768.png) |
| A20 · 只看待核对 | [查看](../../../../../output/playwright/m1-admin-editions-v01/before/A20-1366.png) | [查看](../../../../../output/playwright/m1-admin-editions-v01/before/A20-1024.png) | [查看](../../../../../output/playwright/m1-admin-editions-v01/before/A20-768.png) |
| A21 · 原页依据 | [查看](../../../../../output/playwright/m1-admin-editions-v01/before/A21-1366.png) | [查看](../../../../../output/playwright/m1-admin-editions-v01/before/A21-1024.png) | [查看](../../../../../output/playwright/m1-admin-editions-v01/before/A21-768.png) |
| A22 · 第 8 页身高题详情 | [查看](../../../../../output/playwright/m1-admin-editions-v01/before/A22-1366.png) | [查看](../../../../../output/playwright/m1-admin-editions-v01/before/A22-1024.png) | [查看](../../../../../output/playwright/m1-admin-editions-v01/before/A22-768.png) |
| A23 · 收起原页后查看表单 | [查看](../../../../../output/playwright/m1-admin-editions-v01/before/A23-1366.png) | [查看](../../../../../output/playwright/m1-admin-editions-v01/before/A23-1024.png) | [查看](../../../../../output/playwright/m1-admin-editions-v01/before/A23-768.png) |
| A24 · 核对项进入选区编辑 | [查看](../../../../../output/playwright/m1-admin-editions-v01/before/A24-1366.png) | [查看](../../../../../output/playwright/m1-admin-editions-v01/before/A24-1024.png) | [查看](../../../../../output/playwright/m1-admin-editions-v01/before/A24-768.png) |
| A25 · 第 10 页填表题删除确认 | [查看](../../../../../output/playwright/m1-admin-editions-v01/before/A25-1366.png) | [查看](../../../../../output/playwright/m1-admin-editions-v01/before/A25-1024.png) | [查看](../../../../../output/playwright/m1-admin-editions-v01/before/A25-768.png) |
| A26 · 含待核对项的发布确认 | [查看](../../../../../output/playwright/m1-admin-editions-v01/before/A26-1366.png) | [查看](../../../../../output/playwright/m1-admin-editions-v01/before/A26-1024.png) | [查看](../../../../../output/playwright/m1-admin-editions-v01/before/A26-768.png) |
| A26 · 复制已发布 v3 | [查看](../../../../../output/playwright/m1-admin-editions-v01/before/A26-copy-1366.png) | [查看](../../../../../output/playwright/m1-admin-editions-v01/before/A26-copy-1024.png) | [查看](../../../../../output/playwright/m1-admin-editions-v01/before/A26-copy-768.png) |

[采集记录](../../../../../output/playwright/m1-admin-editions-v01/before/metrics.json)包含 45 张主图和分支图、21 条操作观测。所有截图尺寸均匹配，未发现整页横向溢出、未处理的脚本异常或未匹配的请求。表格内部横向滚动和工作区的内容可见性单独记录。A25 按第 10 页填表题重采以同步样板。上述结果不覆盖真实后台写入、断线后的真实作业状态、使用权限或实机软键盘。

## 修订记录

| 版本 | 日期 | 说明 |
| --- | --- | --- |
| v0.1 | 2026-12-30 | 完成 A16–A26 正式组件现状记录，区分页面行为与后台联验项。 |
| v0.2 | 2026-12-30 | 用户通过第三批设计，保留正式联验边界。 |
