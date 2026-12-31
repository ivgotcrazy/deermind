# M1 阶段 3 · 已采用章节的阅读与引用

> **版本**　v0.2<br>
> **文档性质**　学生端第三批 S17 逐页评审及 F08 验证依据<br>
> **状态**　已随第三批通过设计评审。正式联验待实施<br>
> **上游依据与基线**　[页面和流程清单](Inventory.md#student) · [学生端规范](Student_UI_Standard.md#patterns) · [评审规范](Review_Standard.md)<br>
> **维护责任**　Codex 核对场景与证据，用户确认设计<br>
> **评审记录**　2026-12-30 核对学生阅读分支、引用范围与图表降级。第三批已通过，见[整体复查](Stage3_Student_Consistency.md)<br>
> **写作规范**　[设计文档规范 v1.1](../../../../top/DeerMind_Design_Document_Standard_v1.1.md)<br>
> **更新日期**　2026-12-30<br>
> **修订说明**　同步已通过的批次状态，保留原样板和验证依据。

---

**建议先走 F08。** 从[切换前的学习室](student-reading/index.html?scene=spaceChapter)输入一行草稿，点右上角的学习空间，进入「分数练习 · 章节材料」。第一节的图表暂时打不开，但能看到同一组格数。点「引用此处」，输入「为什么每人分到两格？」并发送。再切到第二节，收起教材，点小鹿老师回复中的引用。应当回到第一节的同一处数据表。切回原空间，先前的草稿仍在。

## 1. S17 的页面职责与现状

本页只在学习空间提供已采用章节、没有可翻阅的教材原页时出现。仍在学习室的「教材」面板阅读。印刷页码只标注出处，不提供翻原页、框选或进入未采用章节的入口。本样板用第一单元情境编写两节材料，图表、空间、对话和故障均为本地样例。

| 正式组件检查结果 | 对学生的影响 | 样板处理与实施建议 |
| --- | --- | --- |
| S17-01 · P2　[学生学习室](../../../../../src/m1/clients/src/student/layouts/LearningWorkspace.vue#L1666)传入 `reading`。[章节组件](../../../../../src/m1/clients/src/shared/content/AdoptedChapter.vue#L141)的「引用本节」要求 `!reading`，因此在这个阅读入口不出现 | 只能逐处引用，想问整节的方法或联系时得自行交代范围 | 有可读内容且允许发送时支持「引用本节」。[段落引用](../../../../../src/m1/clients/src/shared/content/AdoptedChapter.vue#L170)仍须有该段出处。回顾时只读 |
| S17-02 · P2　[读取失败](../../../../../src/m1/clients/src/shared/content/AdoptedChapter.vue#L128)显示错误，学生阅读分支只有一节时隐藏章节导航，组件没有单独的重试入口 | 单节加载失败时，学生在面板里找不到恢复操作 | 在错误处给出「重新读取」。多节时仍可切换，保留[忽略迟到响应](../../../../../src/m1/clients/src/shared/content/AdoptedChapter.vue#L82)的保护 |
| 保留　[图表组件](../../../../../src/m1/clients/src/shared/content/ContentChart.vue#L234)绘制失败时保留表格，正常时允许查看数据 | 读图困难时也能核对原数值 | 图表与表格共用同组数据和出处。连数据也缺失时说明缺口，其他段落仍可阅读 |

以上两项差异来自代码分支核对。下列结果验证的是设计样板，正式运行环境仍须在实施后复验。

## 2. 交互与异常复验

| 可直接打开的场景 | 验证要点 |
| --- | --- |
| [图表改用数据表](student-reading/index.html?scene=adopted) | 显示整张纸 5 格、涂色 4 格、每人 2 格。引用不自动发送。切换章节保留输入和引用，可取消替换、确认替换或移除。学生和教师消息均可回到原处 |
| [图表和原始数据](student-reading/index.html?scene=chapterChart) | 图和表数值一致。展开数据表、放大面板、旋转平板后表格仍可读。放大时引用回到双面板 |
| [只有一节](student-reading/index.html?scene=chapterOnly) | 直接显示节名与整节引用。模拟打开未采用章节或原书页时说明不可用 |
| [无章节](student-reading/index.html?scene=chapterEmpty) · [本节无内容](student-reading/index.html?scene=chapterMissing) | 前者可直接找老师交流，后者可换节。两种空态都不产生空引用 |
| [读取失败](student-reading/index.html?scene=chapterFailure) | 重试时显示正在读取。等待期间切至第二节，第一节返回后不能遮盖第二节 |
| [图表与数据均缺失](student-reading/index.html?scene=chartMissing) · [段落出处缺失](student-reading/index.html?scene=chapterSource) | 不编造格数、不生成无效的局部引用。后者仍可按有效的章节出处引用整节 |
| [只读回顾](student-reading/index.html?scene=chapterClosed) | 可以从旧消息定位材料、查看图表数据，不出现输入框和新增引用按钮 |

## 3. 验证范围

Chrome 159.0.8154.108 本地运行，共 167 项断言通过，无页面脚本错误和外部网络请求。下表统计包含各屏重复检查。触控和旋转通过浏览器模拟。

| 视口与操作 | 通过 | 截图 |
| --- | ---: | --- |
| 1366 × 768，鼠标 | 55 | [图表降级](../../../../../output/playwright/m1-student-reading-v01/excerpt-adopted-1366.png) |
| 1024 × 768，触控 | 56 | [老师回复定位](../../../../../output/playwright/m1-student-reading-v01/excerpt-reply-1024.png) |
| 768 × 1024，触控 | 56 | [展开图表数据](../../../../../output/playwright/m1-student-reading-v01/excerpt-data-768.png) |

[复验脚本](../../../../../output/playwright/m1-student-reading-v01/excerpt.cjs) · [逐项记录](../../../../../output/playwright/m1-student-reading-v01/excerpt.json)。在脚本目录内使用可加载 Playwright 的 Node 环境运行 `node excerpt.cjs`。可追加单文件样板路径复验离线版。

本批验证的是空间切换时在当前样板会话内保留草稿、引用和章节，未测试刷新后的本地存储、真实教材版本变更、跨空间服务授权与在线教师回复。正式实施时需用真实空间验证这些边界，特别是单节断网重试和整节引用的接收与回看。

## 修订记录

| 版本 | 日期 | 变更 |
| --- | --- | --- |
| v0.1 | 2026-12-30 | 核对 S17 阅读与 F08 引用提问，记录两处正式组件差异及三屏证据 |
| v0.2 | 2026-12-30 | 同步第三批设计评审通过状态。 |
