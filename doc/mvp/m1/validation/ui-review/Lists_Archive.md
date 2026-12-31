# M1 学生端长列表 · 学习档案逐页复验

> **版本**　v0.2<br>
> **文档性质**　S07–S11 的长列表补充评审记录，对应档案样板 v0.2<br>
> **状态**　学习档案 v0.2 长列表设计已通过<br>
> **上游依据与基线**　[学生端规范](Student_UI_Standard.md) · [第二批](Stage3_Student_Archive.md) · [目标与掌握](Stage3_Mastery_Evidence.md) · [记录与回顾](Stage3_Records_Evidence.md)<br>
> **维护责任**　Codex 维护对照与验证，用户确认设计<br>
> **评审记录**　2026-12-30 学习档案 v0.2 长列表设计已通过。<br>
> **写作规范**　[设计文档规范 v1.1](../../../../top/DeerMind_Design_Document_Standard_v1.1.md)<br>
> **更新日期**　2026-12-30<br>
> **修订说明**　学习档案 v0.2 长列表设计已通过。

---

[离线样板](../../../../../output/playwright/m1-student-archive-v02/DeerMind-Student-Archive-v0.2.html)顶部切换场景，场景切换会重置示例。下表的入口直接打开对应源页。

## 1. 操作及判断依据

| 场景 | 怎么试 | 应该看到 |
| --- | --- | --- |
| [S07 学习目标](student-archive/index.html?scene=goalsLong) | 展开第一节，滑到底重试，打开第二批中的能力，关闭后折叠并重新展开，再加载一批 | 66 项能力，第一节共 43 项，依次显示 20、40、43。展开其他章节不影响当前批次。切到只看未评价可找到全部 18 项，返回全部目标从首批开始 |
| [S08 掌握情况](student-archive/index.html?scene=maLong) | 依次查看整体、第一节和独立达标。加载时切换视图。回首页点已达标 | 全空间已评 48 项，整体达标 44 项，第一节已评 41 项，独立达标 43 项。每个统计按完整集合计算。迟到的结果不会扩展新条件下的列表 |
| S09 能力详情 | 打开上面任一列表的第 33 项。横竖旋转后关闭详情。切到错题本再回来 | 短详情不再分批。源列表保留 40 项、筛选和原位置。末批显示完毕后保留回到顶部 |
| [S10 学习记录](student-archive/index.html?scene=recordLong) | 搜索「课堂回顾」，查看末批，回看最后一条后返回，再选 12 月 2 日 | 48 条根记录中有 33 条匹配。末批中的 3 条可由日期直接查到。搜索、日期和月份切换后回到新结果的第一批 |
| [S10 追加失败](student-archive/index.html?scene=recordMore) | 拉到底点加载更多，再重试，继续到末批 | 20 条旧记录仍可查看，重试只补入 20 条，最后一次补入 8 条。无更多记录时不再出现加载按钮。原来的短例 14 条一次展示 |
| [S11 学习回顾](student-archive/index.html?scene=storyLong) | 从顶部看更早的消息，失败后重试。向上滚动再读一批，点回到最新 | 先看最近 20 条，再读前 20 条和最早 6 条。每次插入后，之前第一条可见消息的屏幕位置保持。全程只读，返回原记录列表 |

长例在原 30 项上增加 36 项演示数据，按不同量与学习要求构造，供验证内容长度、身份、筛选和跨页返回。它们不作为第一单元真实能力提炼结论。记录和日期也只用于交互走查。

## 2. 三屏验证

本地 Chrome 159，电脑 1366 × 768 使用鼠标，平板横屏 1024 × 768 和竖屏 768 × 1024 使用触控模拟。另检查平板旋转后的详情、重试控件和列表边界。S10 沿用整页滚动，宽屏月历随页面滚出。滚到列表末端点回到顶部，可到达月历和筛选区。

| 电脑 | 平板横屏 | 平板竖屏 |
| --- | --- | --- |
| [长章节第一批](../../../../../output/playwright/m1-student-archive-v02/goalsLong-first-1366.png) | [筛选后末批](../../../../../output/playwright/m1-student-archive-v02/recordLong-filter-1024.png) | [能力追加失败](../../../../../output/playwright/m1-student-archive-v02/maLong-retry-768.png) |
| [回顾最早消息](../../../../../output/playwright/m1-student-archive-v02/storyLong-earliest-1366.png) | [第二批能力详情](../../../../../output/playwright/m1-student-archive-v02/maLong-detail-1024.png) | [章节已全部显示](../../../../../output/playwright/m1-student-archive-v02/goalsLong-end-768.png) |

[长列表脚本](../../../../../output/playwright/m1-student-archive-v02/archive-lists.cjs)在[源页](../../../../../output/playwright/m1-student-archive-v02/archive-lists.json)和[独立版](../../../../../output/playwright/m1-student-archive-v02/archive-lists-offline.json)对上述三种视口分别执行 76、78、78 项断言，两版各 232 项通过。[掌握情况回归](../../../../../output/playwright/m1-student-archive-v02/mastery.json) 296 项、[学习记录回归](../../../../../output/playwright/m1-student-archive-v02/records.json) 178 项通过。记录回归按每批 20 条更新，保留参与日期、跨天去重、恢复、中断和只读检查。计数含重复尺寸，不代表真实用户样本。

正式实施仍需验证服务端筛选和计数、后续批次出现新增记录时的顺序与去重、实际回执和设备。此次没有修改生产组件与业务接口。

## 修订记录

| 版本 | 日期 | 内容 |
| --- | --- | --- |
| v0.1 | 2026-12-30 | 记录档案的长例、三屏尝试及返回与重试检查。 |
| v0.2 | 2026-12-30 | 学习档案 v0.2 长列表设计已通过。 |
