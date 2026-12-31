# M1 管理端第七批 · 学习目标现状核查

> **版本**　v0.2<br>
> **文档性质**　[UI 和交互优化专项](README.md)阶段 4 第七批现状证据，覆盖 [A56–A62](Inventory.md#admin) 与 F51、F52<br>
> **状态**　正式组件已在本地核查，随第七批设计通过评审<br>
> **上游依据与基线**　[评审规范](Review_Standard.md) · [管理端规范](Admin_UI_Standard.md) · [第六批现状](Stage4_Questions_Baseline.md) · [学习目标](../../../../../src/m1/clients/src/admin/features/learning/TargetWorkspace.vue) · [发布检查](../../../../../src/m1/clients/src/admin/features/learning/CourseApplication.vue)<br>
> **维护责任**　Codex 维护现状记录与复验依据，用户评审改进方案<br>
> **评审记录**　2026-12-30 管理端正式组件三种视口逐页对照，第七批已通过<br>
> **写作规范**　[设计文档规范](../../../../top/DeerMind_Design_Document_Standard_v1.1.md)<br>
> **更新日期**　2026-12-30<br>
> **修订说明**　登记第七批设计通过，保留正式联验边界。

---

## 1. 核查范围

在本地编译当前管理端入口、Vue 组件和项目样式。Chrome 159.0.8154.108 使用离线浏览器上下文，电脑通过鼠标操作，平板通过触控模拟。请求由 Playwright 在浏览器侧拦截，实时通道也由本地模拟。读取、草稿保存、检查、发布和删除的反馈均来自样例，没有连接 K3s、调用真实接口或写入业务数据。

以「小学数学 · 分数除法」为例，设置 12 个目标、4 节教材内容、2 个已发布领域模型 v13 与 v12、1 个草稿模型 v14。主草稿 v4 已选 5 项任务，使用 v13，现有课程应用为 v2。目标修订、领域模型和应用版本各有含义。另设未选课草稿和未绑定教材的课程，用于核对是否误配。样例控制展示与响应，不能用于推断线上题量、目标数或发布结果。

## 2. 逐页观察

| 页面 | 正式组件中的表现 | 设计与实施复验重点 |
| --- | --- | --- |
| A56 列表 | 可按领域、课程及关键词查找，表格有分页。1366 宽新建按钮单独占一行，768 宽「学习目标」标签和输入框分行。第 2 页打开再返回实际落到第 1 页。列表读取失败时同时显示错误和「还没有学习目标」 | 标签与控件同组。无数据、无匹配和加载失败分开。返回保留有效页、筛选及目标行。未绑定对象不能互相匹配 |
| A57 名称与课程 | 草稿信息齐全时从第 3 步打开，未选课时回第 1 步。配置中有正文面包屑，顶栏只显示学习目标。未绑定课程禁选，存在其他已绑定课程时没有去绑定的入口。更换课程前确认，取消保留原课程 | 顶栏指明当前目标。处理教材绑定可回原草稿。区分从全局新建和从指定已发布模型创建 |
| A58 达标要求 | 实际候选仅 v13、v12。取消更换保留 v13 和 5 项任务，确认切至 v12 后清空已选，显示 9 项，预览禁用。无可用版本或任务时有提示。页面仍出现「综合任务」 | 明确模型来源、切换损失和全选范围。任务术语统一。查看要求时无需先加入目标，不自动纳入前置任务 |
| A59 学生端预览 | 5 项选择对应 5 项预览。10 项长预览关闭后仍保留 10 项。预览列出每项已启用的评价方面，未出现右侧详情中的延时复测说明 | 核对学生读到的要求和目标范围。保持以延时复测说明呈现。长预览正文独立滚动，返回操作始终可达 |
| A60 发布检查 | 已发布目标默认进入第 3 步，回看任务不能修改。讲解与答疑合为一项。样例 3 节共 15 行结果，按 10 行分页。请求失败时能重新检查，正常返回「暂不能发布」时只有不可用的发布按钮 | 检查结果应先明确是否可发布，阻断项能定位原因。补齐依赖后允许重新检查。平板表格无需横滚才能读完缺项 |
| A61 确认发布 | 能看教材、章节、目标修订和旧空间说明。缺少目标名称和领域模型的同屏核对。确认后异常时提供查询与原请求重试；离开再进丢失原请求入口 | 先核对本次请求，查询失败或处理未完成均不提示重复提交。可稍后回读最终结果。区分已有空间保留版本和新空间可选版本 |
| A62 删除 | 弹窗列出目标名称和删除后无法再选用的影响。初始焦点在蓝色「删除」按钮。取消无删除请求。模拟已被空间引用时拒绝删除并保留列表对象 | 加上课程、版本和状态，默认聚焦取消。已知限制提前说明，并发变化以服务回执为准。删除成功后重读列表与可选目标 |

## 3. 重点反例和复验方法

1. **F51 未选课却显示课程。** 未选课目标和未绑定课程的教材编号均为空。列表把「分数除法 · 拓展练习」错误显示为「整理与复习 · 教学课程」，搜「整理与复习」还会命中它。打开目标则没有已选课程。原因可追至[课程名查找](../../../../../src/m1/clients/src/admin/features/learning/TargetWorkspace.vue#L202)，未先排除空编号。三屏均可复现。
2. **F51 保存失败的退出路径不一致。** 输入新标题，模拟保存失败。通过正文面包屑离开会停在草稿并保留输入。修改标题后立即切换到侧栏「领域管理」，应用已经离开，再回来未保留最新标题。两次尝试均发送旧快照。对照[工作区导航](../../../../../src/m1/clients/src/admin/App.vue#L65)和[卸载时保存](../../../../../src/m1/clients/src/admin/features/learning/TargetWorkspace.vue#L581)，后者无法阻止已经发生的切换。该测试验证的是客户端保留与请求内容，未依据模拟列表判断服务端是否落库。
3. **F51 章筛选与整项采用。** v13 初始选中 5 项，筛至第一节后可见 4 项。清空筛选结果仍保留其他节的 2 项，再全选当前结果共 6 项。搜索无结果仍保留选择。此行为应保留。现有[新建入口](../../../../../src/m1/clients/src/admin/features/learning/TargetWorkspace.vue#L295)重置领域、课程和版本，指定旧发布版的创建路径需随 A27 一并验收。
4. **F52 结果未明仍然能重试。** 模拟发布回执丢失，查询返回已受理、仍在处理中、无许可动作，页面提示「尚未查到应用结果，可以用原请求重试」。再模拟查询失败，重试按钮依然可用。点击「稍后核对」留在本页仍可查询，返回列表重新打开时查询消失，发布又可点。[原请求状态](../../../../../src/m1/clients/src/admin/features/learning/CourseApplication.vue#L27)仅保留在当前实例，[查询分支](../../../../../src/m1/clients/src/admin/features/learning/CourseApplication.vue#L236)对未完成结果采用相同提示。已观察到重复操作风险，未模拟服务端重复生效。
5. **F52 校验失败与依赖缺项。** 检查请求报错时「重新检查」可用，重试成功才能发布。服务正常返回正式检测受阻时，页面列出缺项且禁用发布，但[重新检查入口](../../../../../src/m1/clients/src/admin/features/learning/CourseApplication.vue#L292)只在调用错误时开放。删除时服务还会核对[目标修订和已有空间](../../../../../src/m1/server/src/deermind/product/learning/targets.py#L429)，前端不应仅凭是否发布判断可删。

## 4. 三屏证据

| 场景 | 电脑 1366 × 768 | 平板横屏 1024 × 768 | 平板竖屏 768 × 1024 |
| --- | --- | --- | --- |
| A56 学习目标列表 | [查看](../../../../../output/playwright/m1-admin-targets-v01/before/A56-1366.png) | [查看](../../../../../output/playwright/m1-admin-targets-v01/before/A56-1024.png) | [查看](../../../../../output/playwright/m1-admin-targets-v01/before/A56-768.png) |
| A57 课程与目标名称 | [查看](../../../../../output/playwright/m1-admin-targets-v01/before/A57-1366.png) | [查看](../../../../../output/playwright/m1-admin-targets-v01/before/A57-1024.png) | [查看](../../../../../output/playwright/m1-admin-targets-v01/before/A57-768.png) |
| A58 达标要求与任务 | [查看](../../../../../output/playwright/m1-admin-targets-v01/before/A58-1366.png) | [查看](../../../../../output/playwright/m1-admin-targets-v01/before/A58-1024.png) | [查看](../../../../../output/playwright/m1-admin-targets-v01/before/A58-768.png) |
| A59 学生端预览 | [查看](../../../../../output/playwright/m1-admin-targets-v01/before/A59-1366.png) | [查看](../../../../../output/playwright/m1-admin-targets-v01/before/A59-1024.png) | [查看](../../../../../output/playwright/m1-admin-targets-v01/before/A59-768.png) |
| A60 发布检查 | [查看](../../../../../output/playwright/m1-admin-targets-v01/before/A60-1366.png) | [查看](../../../../../output/playwright/m1-admin-targets-v01/before/A60-1024.png) | [查看](../../../../../output/playwright/m1-admin-targets-v01/before/A60-768.png) |
| A61 确认发布 | [查看](../../../../../output/playwright/m1-admin-targets-v01/before/A61-1366.png) | [查看](../../../../../output/playwright/m1-admin-targets-v01/before/A61-1024.png) | [查看](../../../../../output/playwright/m1-admin-targets-v01/before/A61-768.png) |
| A62 删除目标 | [查看](../../../../../output/playwright/m1-admin-targets-v01/before/A62-1366.png) | [查看](../../../../../output/playwright/m1-admin-targets-v01/before/A62-1024.png) | [查看](../../../../../output/playwright/m1-admin-targets-v01/before/A62-768.png) |
| 未选课草稿 | [查看](../../../../../output/playwright/m1-admin-targets-v01/before/check-draft-no-course-1366.png) | [查看](../../../../../output/playwright/m1-admin-targets-v01/before/check-draft-no-course-1024.png) | [查看](../../../../../output/playwright/m1-admin-targets-v01/before/check-draft-no-course-768.png) |
| 列表读取失败 | [查看](../../../../../output/playwright/m1-admin-targets-v01/before/check-list-error-1366.png) | [查看](../../../../../output/playwright/m1-admin-targets-v01/before/check-list-error-1024.png) | [查看](../../../../../output/playwright/m1-admin-targets-v01/before/check-list-error-768.png) |
| 没有已发布模型 | [查看](../../../../../output/playwright/m1-admin-targets-v01/before/check-no-model-1366.png) | [查看](../../../../../output/playwright/m1-admin-targets-v01/before/check-no-model-1024.png) | [查看](../../../../../output/playwright/m1-admin-targets-v01/before/check-no-model-768.png) |
| 没有可选任务 | [查看](../../../../../output/playwright/m1-admin-targets-v01/before/check-no-task-1366.png) | [查看](../../../../../output/playwright/m1-admin-targets-v01/before/check-no-task-1024.png) | [查看](../../../../../output/playwright/m1-admin-targets-v01/before/check-no-task-768.png) |
| 10 项任务的长预览 | [查看](../../../../../output/playwright/m1-admin-targets-v01/before/check-long-preview-1366.png) | [查看](../../../../../output/playwright/m1-admin-targets-v01/before/check-long-preview-1024.png) | [查看](../../../../../output/playwright/m1-admin-targets-v01/before/check-long-preview-768.png) |
| 发布受阻 | [查看](../../../../../output/playwright/m1-admin-targets-v01/before/check-blocked-1366.png) | [查看](../../../../../output/playwright/m1-admin-targets-v01/before/check-blocked-1024.png) | [查看](../../../../../output/playwright/m1-admin-targets-v01/before/check-blocked-768.png) |
| 已受理且仍在处理 | [查看](../../../../../output/playwright/m1-admin-targets-v01/before/check-pending-1366.png) | [查看](../../../../../output/playwright/m1-admin-targets-v01/before/check-pending-1024.png) | [查看](../../../../../output/playwright/m1-admin-targets-v01/before/check-pending-768.png) |
| 已有空间，删除被拒 | [查看](../../../../../output/playwright/m1-admin-targets-v01/before/check-delete-denied-1366.png) | [查看](../../../../../output/playwright/m1-admin-targets-v01/before/check-delete-denied-1024.png) | [查看](../../../../../output/playwright/m1-admin-targets-v01/before/check-delete-denied-768.png) |

- 10 项预览三屏弹窗高均为 942 px，返回按钮上沿分别在 y=1009、1009、1048。可以通过滚动到达，但首屏不可见。A60 检查表内部水平滚动距离依次为 0、81、91 px。图中 A60 已滚至检查结果。
- [主流程记录](../../../../../output/playwright/m1-admin-targets-v01/before/metrics.json) 39 项、[操作与异常记录](../../../../../output/playwright/m1-admin-targets-v01/before/additional.json) 78 项、[边界记录](../../../../../output/playwright/m1-admin-targets-v01/before/boundary.json) 21 项，共 138 项观察，附 21 张主截图和 24 张补充截图。三组共拦截 507 个模拟 GET 和 48 个模拟 POST。记录项包含实际问题，不按通过项统计。
- 真实权限、数据库版本冲突、重试幂等性、空间引用与新旧版本的实际供选、实体平板输入法留给正式联验。未修改正式代码。

## 修订记录

| 版本 | 日期 | 说明 |
| --- | --- | --- |
| v0.1 | 2026-12-30 | 记录 A56–A62 三屏现状、F51 与 F52 的重点反例及联验边界。 |
| v0.2 | 2026-12-30 | 第七批设计已通过，进入第八批学习空间评审。 |
