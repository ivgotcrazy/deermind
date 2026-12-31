# M1 管理端第六批 · 课程题库与错题归属审核现状核查

> **版本**　v0.2<br>
> **文档性质**　[UI 和交互优化专项](README.md)阶段 4 第六批现状证据，覆盖 [A45–A55](Inventory.md#admin)、F47–F50，联查 F61 管理端<br>
> **状态**　正式组件已在本地核查，第六批设计已通过评审<br>
> **上游依据与基线**　[评审规范](Review_Standard.md) · [管理端规范](Admin_UI_Standard.md) · [第五批现状](Stage4_Anchors_Baseline.md) · [课程题库](../../../../../src/m1/clients/src/admin/features/materials/CourseItemBank.vue) · [课程归属](../../../../../src/m1/clients/src/admin/features/materials/ScopeReviews.vue)<br>
> **维护责任**　Codex 维护现状记录与复验依据，用户评审改进方案<br>
> **评审记录**　2026-12-30 管理端正式组件三种视口逐页对照，第六批评审通过<br>
> **写作规范**　[设计文档规范](../../../../top/DeerMind_Design_Document_Standard_v1.1.md)<br>
> **更新日期**　2026-12-30<br>
> **修订说明**　第六批用户评审通过，保留现状与正式联验边界。学习目标转入第七批。

---

## 1. 核查方式

本地构建当前管理端的 Vue 组件和项目样式，在 Chrome 159.0.8154.108 离线执行。电脑用鼠标，平板横竖屏使用浏览器触控模拟。浏览器拦截所有请求，只返回本地前端资源、教材原页和模拟 GET 响应。实时连接为本地模拟。涉及服务写入的操作停在确认前。

题目取自[第二阶段样板](admin-bank/data.js)，映射到当前题库数据结构。30 道题包含教材、系统、人工和外部四种来源，覆盖四种整题题型和混合作答。核验状态由正式组件依据受控样例计算。归属队列另设 16 条申请，其中待审核 12 条。沿用《第一单元 分数除法》教材内容树和原页，用第 8 页 011.jpg 的身高题核对学生可见配图与教材选区。节点绑定、题库记录、归属依据和状态均为演示用数据，不能据此推断线上各类题的数量、解析准确率或申请归属结论。

## 2. 逐页观察

| 页面 | 在现有组件上观察到的行为 | 本轮评审关注点 |
| --- | --- | --- |
| A45 课程题库 | 首屏按每页 10 题展示，全部 30 题下含待核验 16、待完善 5、已核验 7、已停用 2。页签与下拉共用同一状态。来源筛选重置后地址仍保留教材版本和节点 | 切菜单、详情返回、刷新和清除来源范围应使用同一组有效筛选，避免重开后重新套用旧来源。平板需同时可读题名、状态及操作 |
| A46 题目内容 | 身高题呈现公共题干、2 个小问、1 个教材选区和 1 张学生用图。提示区区分人工核验与先补缺。页脚提供相邻题、停用、重新解析、修订与通过 | 优先呈现阻塞项及处理入口，说明哪些内容已锁定。题库详情要与课程归属详情区分 |
| A47 原题与配图 | 从身高题进入教材原页，显示书页 8 · 011.jpg，退出后能继续核对当前题。原页列表只取教材来源记录内的页码 | 显示出处、当前页与范围。多来源页、缺图、读取失败需分别处理，不应把原文截图直接当作学生用图 |
| A48 答案与解法 | 2 问分别对应 160 厘米和 180 厘米，各有 2 种参考解法。判据和解法与学生预览分开。较长内容需在弹窗内滚动 | 保持题面、答案和解法映射，可快速定位缺项。已核验只读、仅可补答案和可修订应有明确区别 |
| A49 学生预览 | 身高题有 2 个独立输入。只填第一问后「模拟提交」出现漏答提醒。点击「仍然提交」后提示模拟完成，不保存或判分 | 缺必要图时应告知缺什么、从哪里补。正式判分与管理员模拟反馈不可混淆 |
| A50 手工录题与修订 | 题型按作答项推算。输入题名后取消会询问是否放弃，选择继续编辑能保留题名 | 延续未保存保护。区分不能保存的题面结构问题和保存后仍需完善的答案、材料 |
| A51 作答项与选项 | 双问选择题显示单选与多选两组，共 8 个选项，支持上移、移除、添加和选择正确答案。长题编辑器需要滚动寻找下一问 | 选项次序变化时答案按稳定标识对应，小问切换时保留内容。移除已选项和空位不一致需即时提示 |
| A52 配图与材料 | 在修订页点「调整配图」会出现原页和选区。电脑首屏选区起点约在 y=736，右侧区域底部约 y=563，需要在侧区滚动才能看到选区。截图为滚动后 | 打开时定位当前选区。区分共用图、小问图、作答底图和仅核原文材料。材料缺失不等于整题不可保存 |
| A53 核验、停用与重解析 | 身高题重新解析前提示模型调用、成功后需核验和失败保留原题。按钮为「确定」，没有标明对象与动作。取消后可回原题 | 进入确认时显示对象、动作和影响。执行中避免同题并发操作，失败保留原题，旧回执不得改动下一题 |
| A54 归属审核 | 独立入口显示待审数，默认筛选待审核。队列含申请内容、时间、状态、说明与审核操作。列表提醒收录后还需质量核验 | 归属处理数量与课程题库质量待办分别统计。读失败、空队列、筛选无结果和处理中需要不同提示 |
| A55 归属裁决 | 未填意见时驳回禁用，有题卡时可通过。输入意见后点「返回列表」，再打开同一申请，意见清空，未弹出放弃提示 | 明示学生能看到的意见。驳回原因应可定位。离开保护和已被撤回、失效、并发已处理时的恢复需要单测 |


## 3. 重点反例与联验边界

| 流程 | 已观察到 | 后续需验 |
| --- | --- | --- |
| F47 位置与来源 | 三屏在同一课程切到教材原件再回题库，搜索「聪聪」仍在。通过带 `bank_tree`、`bank_node` 的地址进入，初始 2 题，重置回 30 题，再输入「聪聪」并刷新，搜索消失且原出处筛选恢复为 2 题。第 10 题切到下一题已能进入第 11 题 | 明确退出教材范围时清理对应地址。回到有效分页和目标行。真实权限变更或教材版本删除时应有说明 |
| F48 录题与图文 | 录题更改题名后取消触发保护。[题目编辑器](../../../../../src/m1/clients/src/admin/features/materials/BankItemEditor.vue#L195)检查正文变动或备注。教材题调整配图时未实际裁切提交。外部锁面题题名只读，不能加小问，可补答案 | 核对题型计算、作答键与选项变动、正在调整但未确认的选区保护、图像裁切保存和重新读取。手工题能否补图需与正式能力核实，当前编辑器只为教材来源提供原页选区 |
| F49 逐问核验 | 第 2 问缺必要配图时通过禁用，预览提示配图尚未确认或缺失。已核验题仅余停用操作。正式[模拟提交](../../../../../src/m1/clients/src/shared/DeliveredQuestion.vue#L228)返回提示，未送出学生答案 | 已核验签名、学生真实出题、评分输入隔离、锁面约束与补图核验需真实后端验证 |
| F50 重解析与停用 | [解析失败](../../../../../src/m1/clients/src/admin/features/materials/CourseItemBank.vue#L112)仍能看到原题。三屏解析中均禁用通过，修订和停用仍可点。停用前提示新活动禁选及历史保留。已停用题无新写入动作 | 复核解析中是否允许并发改动，明确同题写入约束。现有按钮状态不能用来推断服务端会接受冲突操作。需验证旧回执、并发修订和停用影响 |
| F61 归属与质量 | [归属审核](../../../../../src/m1/clients/src/admin/features/materials/ScopeReviews.vue#L148)队列读取失败时错误与「没有符合条件的申请」同时出现。详情失败后可重试。队列和详情均不显示学生原作答。审核意见离开未保留 | 核对意见可见性、同题复用、申请撤回、检测期间暂缓、裁决回执恢复。学生收录与已见记录、课程题库供选应分别回读 |

题库读取失败也会同时显示错误、各状态 0 题、暂无符合条件的题目。不能将读取失败呈现为确定的零条结果。见[失败页面](../../../../../output/playwright/m1-admin-questions-v01/before/check-load-fail-768.png)与[解析中](../../../../../output/playwright/m1-admin-questions-v01/before/check-running-1024.png)。

## 4. 三屏截图与测量

| 对象 | 电脑 1366 × 768 | 平板横屏 1024 × 768 | 平板竖屏 768 × 1024 |
| --- | --- | --- | --- |
| A45 课程题库列表 | [查看](../../../../../output/playwright/m1-admin-questions-v01/before/A45-1366.png) | [查看](../../../../../output/playwright/m1-admin-questions-v01/before/A45-1024.png) | [查看](../../../../../output/playwright/m1-admin-questions-v01/before/A45-768.png) |
| A46 题目内容与核验提示 | [查看](../../../../../output/playwright/m1-admin-questions-v01/before/A46-1366.png) | [查看](../../../../../output/playwright/m1-admin-questions-v01/before/A46-1024.png) | [查看](../../../../../output/playwright/m1-admin-questions-v01/before/A46-768.png) |
| A47 教材原页对照 | [查看](../../../../../output/playwright/m1-admin-questions-v01/before/A47-1366.png) | [查看](../../../../../output/playwright/m1-admin-questions-v01/before/A47-1024.png) | [查看](../../../../../output/playwright/m1-admin-questions-v01/before/A47-768.png) |
| A48 答案与解法 | [查看](../../../../../output/playwright/m1-admin-questions-v01/before/A48-1366.png) | [查看](../../../../../output/playwright/m1-admin-questions-v01/before/A48-1024.png) | [查看](../../../../../output/playwright/m1-admin-questions-v01/before/A48-768.png) |
| A49 学生预览 | [查看](../../../../../output/playwright/m1-admin-questions-v01/before/A49-1366.png) | [查看](../../../../../output/playwright/m1-admin-questions-v01/before/A49-1024.png) | [查看](../../../../../output/playwright/m1-admin-questions-v01/before/A49-768.png) |
| A50 录题与修订 | [查看](../../../../../output/playwright/m1-admin-questions-v01/before/A50-1366.png) | [查看](../../../../../output/playwright/m1-admin-questions-v01/before/A50-1024.png) | [查看](../../../../../output/playwright/m1-admin-questions-v01/before/A50-768.png) |
| A51 作答项与选项 | [查看](../../../../../output/playwright/m1-admin-questions-v01/before/A51-1366.png) | [查看](../../../../../output/playwright/m1-admin-questions-v01/before/A51-1024.png) | [查看](../../../../../output/playwright/m1-admin-questions-v01/before/A51-768.png) |
| A52 调整配图 | [查看](../../../../../output/playwright/m1-admin-questions-v01/before/A52-1366.png) | [查看](../../../../../output/playwright/m1-admin-questions-v01/before/A52-1024.png) | [查看](../../../../../output/playwright/m1-admin-questions-v01/before/A52-768.png) |
| A53 重解析确认 | [查看](../../../../../output/playwright/m1-admin-questions-v01/before/A53-1366.png) | [查看](../../../../../output/playwright/m1-admin-questions-v01/before/A53-1024.png) | [查看](../../../../../output/playwright/m1-admin-questions-v01/before/A53-768.png) |
| A54 归属审核队列 | [查看](../../../../../output/playwright/m1-admin-questions-v01/before/A54-1366.png) | [查看](../../../../../output/playwright/m1-admin-questions-v01/before/A54-1024.png) | [查看](../../../../../output/playwright/m1-admin-questions-v01/before/A54-768.png) |
| A55 归属审核详情 | [查看](../../../../../output/playwright/m1-admin-questions-v01/before/A55-1366.png) | [查看](../../../../../output/playwright/m1-admin-questions-v01/before/A55-1024.png) | [查看](../../../../../output/playwright/m1-admin-questions-v01/before/A55-768.png) |

- A45 列表内部横向滚动距离依次为 0、82、107 px。平板竖屏左端位置，固定操作列前方看不到状态列。整页宽度检测无法发现这一问题。
- A47 原页弹窗依次为 683 × 1040、512 × 798 和 384 × 617 px。电脑和横屏弹窗顶部约在 y=115，底部超出视口，竖屏对照原页较小。
- A51 双问选择题在弹窗主体内还需滚动约 1795、1795、1539 px。A52 调整配图时电脑和横屏选区起点均低于图框底边。平板 A46、A50 和 A55 的页脚主操作高度均为 32 px。
- [主路径](../../../../../output/playwright/m1-admin-questions-v01/before/metrics.json)记录 33 张截图、42 项操作观察。[补充核查](../../../../../output/playwright/m1-admin-questions-v01/before/secondary.json)记录 54 项操作观察。两次合计 303 条本地模拟 GET 请求，未向外部发送请求。初次脚本未展开竖屏导航，补充展开动作后重跑并按视口汇总。
- 未调用真实审核、裁图、解析、收录或停用服务。本次验证不能证明服务器权限、并发保护、数据库状态、学生端回读和真实平板输入法均已符合要求。

## 修订记录

| 版本 | 日期 | 说明 |
| --- | --- | --- |
| v0.1 | 2026-12-30 | 完成 A45–A55 的原组件逐页采集、重点反例与后续联验范围。 |
| v0.2 | 2026-12-30 | 第六批用户评审通过，保留现状与正式联验边界。学习目标转入第七批。 |
