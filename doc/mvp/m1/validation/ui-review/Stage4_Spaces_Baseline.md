# M1 管理端第八批 · 学习空间现状核查

> **版本**　v0.2<br>
> **文档性质**　[UI 和交互优化专项](README.md)阶段 4 第八批现状证据，覆盖 [A63–A68](Inventory.md#admin) 与 F53、F54<br>
> **状态**　第八批设计已通过用户评审。正式实施与联验另行安排<br>
> **上游依据与基线**　[评审规范](Review_Standard.md) · [管理端规范](Admin_UI_Standard.md) · [第七批现状](Stage4_Targets_Baseline.md) · [空间工作区](../../../../../src/m1/clients/src/admin/features/learning/SpaceWorkspace.vue) · [空间事件](../../../../../src/m1/clients/src/admin/features/learning/SpaceEvents.vue) · [评价证据](../../../../../src/m1/clients/src/admin/features/learning/EvidenceDrawer.vue)<br>
> **维护责任**　Codex 维护基线、实测记录与复验要求，用户确认改进方案<br>
> **评审记录**　2026-12-30 第八批学习空间评审通过<br>
> **写作规范**　[设计文档规范](../../../../top/DeerMind_Design_Document_Standard_v1.1.md)<br>
> **更新日期**　2026-12-30<br>
> **修订说明**　登记第八批通过，保留原现状证据和复验边界。

---

## 1. 现状核查范围

从当前管理端入口在独立目录编译 Vue 组件和项目样式。Chrome 159.0.8154.108，默认缩放，电脑用鼠标键盘，平板横竖屏使用触控模拟。Playwright 浏览器上下文离线，静态资源和 GET 请求全部在本地响应，实时连接以合成消息代替。未访问真实服务、学生资料或 K3s，未写入正式数据。

选取 13 个合成空间、4 节教材、4 项任务和 23 条事件。两位学生都叫「陈小禾」，教材、目标和采用版本相同，账号分别为 student601 和 student605。主样例使用前者，目标「分数除法 · 理解与运用」，课程 v2、目标 v3。题目、结果、概率和时刻仅用来核对显示层，未运行评价算法。主截图取不同操作节点，A66 为从目标查序号 145 的原答，A68 为第 2 页的序号 133。另测从事件 145 回查同一份原答。

## 2. 逐页观察

| 页面 | 正式组件中的表现 | 评审和交接重点 |
| --- | --- | --- |
| A63 学习空间列表 | 姓名能搜到两行，账号和空间编号可定位同一行。搜索提示写「空间名称」。空列表和未命中用相同提示。列表返回保留搜索词但丢页码 | [查询实现](../../../../../src/m1/server/src/deermind/product/learning/course_spaces.py#L884)按姓名、登录账号、空间编号、教材、目标及姓名和目标组合匹配，没有单独的空间名称。应标明编号，并区分未搜索、无结果、请求失败 |
| A64 空间教材 | 进入时未选章节。点击「分数除法（二）」可查看表格及印刷页 4、文件第 3 页。无采用章节、无可展示内容、缺表和请求失败有不同提示，再点章节可重读。切到学习目标再返回，章节正文消失 | 同名账号的详情需可区分，采用材料和目标应固定到当前空间。区分书页与文件位置，离开再回时恢复选中章。现状有页码文字，未显示「引用本节」 |
| A65 目标与掌握结果 | 能按知识分组并聚焦任务。资料不全会说明并禁用分组定位。未测方面不显示当前概率。观测与估计、待复测、待计算和评价失败有对应文案。分组仍写「综合任务」，直接露出领域模型长编号 | 对齐任务术语，优先展示采用版本与计算时间。辨明首次等待、更新失败、仍在沿用的旧结果，不能因视图变化重算目标 |
| A66 评价证据 | 可追加证据、回到选择项、刷新恢复原答。能看到用题依据、观测概率变化、未更新、系统帮助与场外帮助未知。请求失败有错误，返回空来源时没有解释 | 明确缺失来源、无访问权限和无证据的差异。严格限制原题补读，保留原答关联与时间，照片不可见时不判作未答 |
| A67 空间事件 | 事件按序号倒排。输入序号 145 或事件 143 的完整编号可各查到一行。输入 x 同时显示「请输入事件序号或完整的事件编号」及「没有符合条件的空间事件」 | 输入无效与查询为空分开。保留已生效筛选、页码、每页条数和首屏序号上界。明确按序号读取，区分发生时间和记录时间 |
| A68 事件详情 | 消息无证据时无跳转。作答能看到原答及多条引用，更新事件能核对观测、估计和判据，目标变化用「需加强」，与 A65「待加强」不一致。打开评价证据时两个抽屉并存 | 统一术语；按实际引用数量显示入口。按来源路径逐层返回，不能让详情指向第 2 页而背景已回第 1 页 |

## 3. 重点反例与验证依据

1. **查找失败后留着上一次学生，P2。** 搜索「分数除法」，第 2 页打开 student611 再返回，关键词仍在，列表回到第 1 页。改搜 student611，模拟失败。列表上方提示暂时无法读取，但首行是 student601 并可点击。[列表读取与错误分支](../../../../../src/m1/clients/src/admin/features/learning/SpaceWorkspace.vue#L112)保留上次成功响应。应明确本次查询未生效，避免管理员把旧行当作新命中。未发现服务越权证据。
2. **目标检查拒绝新数据，旧结果仍显得有效，P2。** 先加载正常结果，再让刷新回包的空间编号不匹配。程序[检查关联](../../../../../src/m1/clients/src/admin/features/learning/SpaceWorkspace.vue#L251)并拒绝替换，上方提示重新进入空间，但绿色「本次评价已完成」仍可见。普通读取异常也会保留旧结果。与「本次评价失败」有明确保留上次结果的情况分别处理，涉及空间错配时停止沿用未确认的目标视图。
3. **F53 来源与资格。** 点击「按知识查看」定位任务，展开第 2 条依据，未更新时有明确说明。第 1 条原答显示 5/6 ÷ 3/4 = 5/6 × 4/3 = 10/9，观测概率 75.0% → 94.0%，返回后焦点回到该证据。来源服务拒绝响应时有错误提醒，成功响应中来源为空则没有反馈，容易误认为点击未生效。取得的文本不证明管理员能读取照片。
4. **F54 从详情返回到另一页，P2。** 第 2 页首项 137，打开 133，再查其 2 条引用。浏览器返回一次，事件仍是 133，背景列表已从序号 147 开始。再次返回仍在第 1 页。[历史恢复](../../../../../src/m1/clients/src/admin/features/learning/SpaceEvents.vue#L159)重新执行[筛选初始化](../../../../../src/m1/clients/src/admin/features/learning/SpaceEvents.vue#L76)，将页码重设为 1 并清除首屏上界。恢复应沿用原位置，显式重新查询才切换结果集。

5. **同名与图像的边界。** 两个账号进入详情后地址中空间编号不同，正文标题、教材和版本完全相同，无法直接分辨，建议详情保留账号和可核实的空间编号。图像作答样例只显示「第 1 问【照片1】」，没有图片。按[作答结构与摘要](../../../../../src/m1/server/src/deermind/spaces/interaction/public.py#L374)、[提交存储](../../../../../src/m1/server/src/deermind/spaces/interaction/answer_feedback.py#L290)与[图像读取范围](../../../../../src/m1/server/src/deermind/entrypoints/api/conversation.py#L343)，学生的图片接口限定学生身份。管理端只能显示获准读取的内容，不能将摘要当作完整作答。模拟证据来源只允许查看作答且未提供题面时，即使正文有原题编号，[证据组件](../../../../../src/m1/clients/src/admin/features/learning/EvidenceDrawer.vue#L167)也未补读该原题，界面明确提示缺少题面。
6. **应保留的交互。** 在事件编号输入 145 尚未提交，翻页仍使用上一次查询，偏移 10，序号上界 147，请求不带新序号。明确筛选后，事件 145 的证据返回与 F53 相同的 15:45 作答。连续按两次 Esc 可逐层退出并保留编号筛选，区别于浏览器历史返回丢失页码。需同时核对两种方式。

## 4. 三屏截图与核验记录

| 现状 | 电脑 1366×768 | 平板横屏 1024×768 | 平板竖屏 768×1024 |
| --- | --- | --- | --- |
| A63 学习空间列表 | [查看](../../../../../output/playwright/m1-admin-spaces-v01/before/A63-1366.png) | [查看](../../../../../output/playwright/m1-admin-spaces-v01/before/A63-1024.png) | [查看](../../../../../output/playwright/m1-admin-spaces-v01/before/A63-768.png) |
| A64 采用教材 | [查看](../../../../../output/playwright/m1-admin-spaces-v01/before/A64-1366.png) | [查看](../../../../../output/playwright/m1-admin-spaces-v01/before/A64-1024.png) | [查看](../../../../../output/playwright/m1-admin-spaces-v01/before/A64-768.png) |
| A65 目标与掌握结果 | [查看](../../../../../output/playwright/m1-admin-spaces-v01/before/A65-1366.png) | [查看](../../../../../output/playwright/m1-admin-spaces-v01/before/A65-1024.png) | [查看](../../../../../output/playwright/m1-admin-spaces-v01/before/A65-768.png) |
| A66 证据原题与原答 | [查看](../../../../../output/playwright/m1-admin-spaces-v01/before/A66-1366.png) | [查看](../../../../../output/playwright/m1-admin-spaces-v01/before/A66-1024.png) | [查看](../../../../../output/playwright/m1-admin-spaces-v01/before/A66-768.png) |
| A67 空间事件 | [查看](../../../../../output/playwright/m1-admin-spaces-v01/before/A67-1366.png) | [查看](../../../../../output/playwright/m1-admin-spaces-v01/before/A67-1024.png) | [查看](../../../../../output/playwright/m1-admin-spaces-v01/before/A67-768.png) |
| A68 事件详情 | [查看](../../../../../output/playwright/m1-admin-spaces-v01/before/A68-1366.png) | [查看](../../../../../output/playwright/m1-admin-spaces-v01/before/A68-1024.png) | [查看](../../../../../output/playwright/m1-admin-spaces-v01/before/A68-768.png) |
| 列表查询失败 | [查看](../../../../../output/playwright/m1-admin-spaces-v01/before/check-list-failed-1366.png) | [查看](../../../../../output/playwright/m1-admin-spaces-v01/before/check-list-failed-1024.png) | [查看](../../../../../output/playwright/m1-admin-spaces-v01/before/check-list-failed-768.png) |
| 教材数据表缺失 | [查看](../../../../../output/playwright/m1-admin-spaces-v01/before/check-table-missing-1366.png) | [查看](../../../../../output/playwright/m1-admin-spaces-v01/before/check-table-missing-1024.png) | [查看](../../../../../output/playwright/m1-admin-spaces-v01/before/check-table-missing-768.png) |
| 本次评价失败 | [查看](../../../../../output/playwright/m1-admin-spaces-v01/before/check-failed-result-1366.png) | [查看](../../../../../output/playwright/m1-admin-spaces-v01/before/check-failed-result-1024.png) | [查看](../../../../../output/playwright/m1-admin-spaces-v01/before/check-failed-result-768.png) |
| 刷新回包空间不符 | [查看](../../../../../output/playwright/m1-admin-spaces-v01/before/check-mismatch-1366.png) | [查看](../../../../../output/playwright/m1-admin-spaces-v01/before/check-mismatch-1024.png) | [查看](../../../../../output/playwright/m1-admin-spaces-v01/before/check-mismatch-768.png) |
| 证据未返回来源 | [查看](../../../../../output/playwright/m1-admin-spaces-v01/before/check-no-source-1366.png) | [查看](../../../../../output/playwright/m1-admin-spaces-v01/before/check-no-source-1024.png) | [查看](../../../../../output/playwright/m1-admin-spaces-v01/before/check-no-source-768.png) |
| 仅有消息 | [查看](../../../../../output/playwright/m1-admin-spaces-v01/before/check-message-1366.png) | [查看](../../../../../output/playwright/m1-admin-spaces-v01/before/check-message-1024.png) | [查看](../../../../../output/playwright/m1-admin-spaces-v01/before/check-message-768.png) |
| 图像作答摘要 | [查看](../../../../../output/playwright/m1-admin-spaces-v01/before/check-image-1366.png) | [查看](../../../../../output/playwright/m1-admin-spaces-v01/before/check-image-1024.png) | [查看](../../../../../output/playwright/m1-admin-spaces-v01/before/check-image-768.png) |

- [主流程](../../../../../output/playwright/m1-admin-spaces-v01/before/metrics.json) 42 项、[异常与筛选](../../../../../output/playwright/m1-admin-spaces-v01/before/additional.json) 99 项、[同名、图像与历史边界](../../../../../output/playwright/m1-admin-spaces-v01/before/boundary.json) 30 项，共 171 项观察。18 张主图、21 张补充图。三组共拦截 312 个模拟 GET。没有额外外部请求，脚本和页面未报未捕获错误。观察数包含复现问题的记录，不能当作通过数。
- 主图均无文档级横向溢出。A63、A67 的管理表格在三种宽度下内部横滚距离均为 0。A66 证据抽屉宽 600 px，A68 事件抽屉宽 620 px。平板横屏和竖屏事件筛选区均换为两行。触控模拟不能替代实体平板和软键盘验证。
- 正式联验须另查实时权限撤回、服务端跨空间隔离、真实照片与多问原答、历史用题版本与判据、迟到事件和并发更新。合成流量只重现界面路径，不能证明服务端口径或生产数据质量。本轮未修改正式代码。

## 修订记录

| 版本 | 日期 | 说明 |
| --- | --- | --- |
| v0.1 | 2026-12-30 | 补齐 A63–A68 现状、F53 与 F54 的三屏走查及正式联验边界。 |
| v0.2 | 2026-12-30 | 登记用户通过第八批设计评审。 |
