# M1 阶段 3 · 学习记录与学习回顾

> **版本**　v0.2<br>
> **文档性质**　S10、S11 逐页评审与 F05 走查证据，关联首页、能力详情和错题本<br>
> **状态**　已随第二批通过设计评审。正式联验待实施<br>
> **上游依据与基线**　[学生端清单](Inventory.md#student) · [日历与记录](Stage1_Global_Review.md#records-calendar) · [页面规范](Student_UI_Standard.md#patterns) · [交互活动](../../design/interaction/Interaction_Activities.md#L1617)<br>
> **维护责任**　Codex 核对样板、源码和复验条件，用户确认取舍<br>
> **评审记录**　2026-12-30 完成 F05 设计核对。正式服务的记录归属与打卡仍待联验。第二批已通过，见[整体复查](Stage3_Student_Consistency.md)<br>
> **写作规范**　[设计文档规范](../../../../top/DeerMind_Design_Document_Standard_v1.1.md)<br>
> **更新日期**　2026-12-30<br>
> **修订说明**　同步已通过的批次状态，保留原样板和验证依据。

---

[进入学习记录](student-archive/index.html?scene=records) · [跨天教学回顾](student-archive/index.html?scene=recordReview) · [当天和过期挑战](student-archive/index.html?scene=recordChallenge)

**最值得验证的区别是发生过学习、留下了记录和当天打了卡。** 周一听讲，周三在同一次教学里提交随堂练习，两天都应查到同一条教学。周二学生只和老师聊足球，日历上没有打卡点，点这一天仍能找到这次交谈。

## 1. S10 学习记录与学习日历

| 现场操作 | 当前实现与影响 | 样板调整和复验依据 |
| --- | --- | --- |
| P2 · 从首页学习天数找到身高题 | [现有组件](../../../../../src/m1/clients/src/student/components/StudentRecords.vue#L83)以右侧抽屉分开教学记录、自由交谈和全部记录。可搜关键词、只看待继续，但没有按日期查找入口 | 首页进入档案的学习记录，初次不限制日期。电脑、横屏月历分别占 364、340 px，竖屏月历在上。列表可组合搜索、类型和状态筛选。点选日期带边框，打卡点独立显示。再点取消该日期，清除筛选恢复全部记录 |
| P2 · 先选 14 日再选 16 日 | [搜索接口](../../../../../src/m1/server/src/deermind/entrypoints/api/conversation.py#L114)的时间条件和[分页排序](../../../../../src/m1/server/src/deermind/spaces/interaction/history.py#L385)采用活动开始时间。当前[活动摘要](../../../../../src/m1/server/src/deermind/spaces/interaction/public.py#L144)缺少实际参与日期和最后学习时间。只按开始或结束日筛选会漏掉跨天学习 | 两天均命中同一条记录。右侧显示整次学习最近时间。只切换月份时取消旧日期，保留其他条件。前往 11 月可查前月交谈 |
| P2 · 查找补讲与同名教学 | [搜索结果](../../../../../src/m1/server/src/deermind/spaces/interaction/public.py#L516)给出匹配项和祖先。[当前展示](../../../../../src/m1/clients/src/student/components/StudentRecords.vue#L19)逐项取命中项，无法据此保证每棵教学树恰好一行，尤其当父子命中不同页时 | 选择 14 日搜「补讲」，只得到身高题这条教学。清除日期后搜「身高」，展示两次独立开始的同名学习。按根活动身份区分，补讲和随堂检测留在所属教学内。只列有消息的单独自由交谈 |
| P2 · 读取失败、无匹配和更多 | [当前翻页](../../../../../src/m1/clients/src/student/components/StudentRecords.vue#L31)保留已读内容和游标，抽屉没有匹配时只提示找不到记录 | 保留原有重试能力。区分[新空间](student-archive/index.html?scene=recordEmpty)、[初读失败](student-archive/index.html?scene=recordError)、[读取中](student-archive/index.html?scene=recordSlow)、筛选无结果与[追加失败](student-archive/index.html?scene=recordMore)。读取慢时改条件，最终显示最新条件。追加失败时原记录仍可操作，重试只接下一批 |

**后续工程约束。** 应先核实学生在当前空间实际参与的事件及时间口径，按根活动汇总后再做分页和最近时间排序。已加载的一页记录不足以计算整月打卡，更不能用最后更新时间代替参与日。打卡按[激励规则](Student_Learning_Motivation.md#rules)另算。工程设计时核实哪些数据可以从既有事实取得，本次没有新建接口。

## 2. S11 继续与只读回顾

| 现场操作 | 当前实现与影响 | 样板调整和复验依据 |
| --- | --- | --- |
| P2 · 继续同一次教学 | [继续或定位历史](../../../../../src/m1/clients/src/student/layouts/LearningWorkspace.vue#L678)已有分流。仅凭当前状态名称判断可继续会误开已过期挑战，或遗漏仍可恢复的教学 | 选择身高题直接回到第 2 问，保留已保存的草稿。当天未做完的挑战可续做，昨日挑战和中断的检测只读。普通教学结束后从首页续学移除，原记录留存 |
| P2 · 回看历史再关闭 | [当前回看](../../../../../src/m1/clients/src/student/layouts/LearningWorkspace.vue#L1429)有「回到当前学习」，[从错题进入时](../../../../../src/m1/clients/src/student/layouts/LearningWorkspace.vue#L1367)还可能显示「返回错题本」。这两个目的地都不能直接返回刚才的错题详情 | 来源为记录时回原日期、搜索、页数与位置，来源为评价依据时回能力详情，来源为错题时仅留「返回原题」。当前学习可通过一级菜单找回。回看不输入、不重答、不打卡，也不恢复历史教学 |
| P2 · 图片与失效 | [已有历史定位](../../../../../src/m1/clients/src/student/layouts/LearningWorkspace.vue#L720)尝试定位消息和恢复之前的视图。原条目缺失时不能自动选中另一条 | [只有图片](student-archive/index.html?scene=recordPhoto)时保留图片及放大入口，关闭后仍在回顾。使用示例作答图。[记录无法查看](student-archive/index.html?scene=recordMissing)时只解释缺口并返回来源 |

## 3. F05 复走顺序

1. 从首页点击累计学习天数。选 12 月 14 日和 16 日，均看到「根据身高求整体」。选 15 日，可查到独立闲聊但当天没有打卡。切到 11 月检查另一条闲聊。
2. 清除筛选，搜索「身高」，选 14 日并继续。核对第二问和已保存的草稿。在学习室输入「结束本次教学」，回到原条件，原记录已转为回顾。加载更早的补讲，返回后不重复进入教学。
3. 切到每日挑战样例，先回顾过期挑战，再继续当天挑战。切回首页继续普通教学，从记录再回当天挑战，原输入保留。提交后仅可回顾。
4. 切到追加失败样例，重试后到列表尾部，切走再回。选末条只读回顾，按浏览器后退或页内返回，仍停在原列表位置。


## 4. 验证结果

使用 Chrome 159 运行[逐项操作脚本](../../../../../output/playwright/m1-student-archive-v01/records.cjs)，[F05 及相邻路径记录](../../../../../output/playwright/m1-student-archive-v01/records.json)共 178 项断言。电脑 1366 × 768 通过 60 项，平板横屏 1024 × 768 和竖屏 768 × 1024 各通过 59 项。电脑核对键盘切换和返回，平板用触控模拟并分别旋转。首次检查发现直接打开图片回顾时按 Esc 多退出一层，已将该回顾纳入返回路径，三屏重跑通过。

- [电脑跨天教学](../../../../../output/playwright/m1-student-archive-v01/records-closed-1366.png) · [横屏追加失败](../../../../../output/playwright/m1-student-archive-v01/records-moreFailed-1024.png) · [竖屏未打卡交谈](../../../../../output/playwright/m1-student-archive-v01/records-chatOnly-768.png)
- 测试结果只覆盖本地交互。跨端回执、真实消息分页、每个时区的日界线、服务端筛选及实体平板另行验证，不能用本地样例计数证明实际数据正确。

## 修订记录

| 版本 | 日期 | 内容 |
| --- | --- | --- |
| v0.1 | 2026-12-30 | 登记 S10、S11 现状、调整、F05 复走方法与三屏结果。 |
| v0.2 | 2026-12-30 | 同步第二批设计评审通过状态。 |
