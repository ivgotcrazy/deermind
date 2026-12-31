# M1 学生端长列表逐页检查与验证记录

> **版本**　v0.2<br>
> **文档性质**　学生端高保真样板的跨页评审记录<br>
> **状态**　长列表及跨页返回样板已通过。正式业务留待实施验收<br>
> **上游依据与基线**　[学生端规范第 6.6 节](Student_UI_Standard.md#long-lists) · [页面清单](Inventory.md#student) · [UI 和交互优化专项](README.md)<br>
> **维护责任**　Codex 维护样板、操作路径及验证证据，用户确认交互<br>
> **评审记录**　2026-12-30 长列表及跨页返回样板已通过。正式业务留待实施验收。<br>
> **写作规范**　[设计文档规范 v1.1](../../../../top/DeerMind_Design_Document_Standard_v1.1.md)<br>
> **更新日期**　2026-12-30<br>
> **修订说明**　长列表及跨页返回样板已通过。正式业务留待实施验收。

---

[打开离线评审台](../../../../../output/playwright/m1-student-lists-v01/index.html) · [打开源样板评审台](student-lists/index.html) · [设计规则](Student_UI_Standard.md#long-lists)

## 1. 建议先体验这四条路径

评审台包含 19 个场景。可直接切换设备尺寸，或点「打开样板」单独操作。刷新样板可重置演示数据。

1. [掌握情况](student-lists/index.html?scene=maLong)　滑到底部加载更多，失败后原位重试。打开第二批中的能力再返回，看统计、筛选、已读范围和位置是否保留。
2. [错题本](student-lists/index.html?scene=notebookLong)　首批仅显示 10 道时搜索「8/11」，可以直接找到第 26 道。清除后依次加载到 20、26 道，打开原题再返回。
3. [选择检测范围](student-lists/index.html?scene=scopeLong)　先勾一项，再搜索「检验分配」勾选末批能力。清空搜索后已选两项应保留。查看缺题提示并决定是否继续。
4. [学习室对话](student-lists/index.html?scene=chatLong)　请输入一段未发送的文字，向上查看更早的消息，核对原来读到的句子和草稿，再回到最新。

## 2. 逐页处理结果

| 页面及入口 | 调整与验证重点 | 详情 |
| --- | --- | --- |
| S02–S06 登录、使用确认、选择目标、切换空间及账号 | 登录与确认没有结果列表。原先 8 项目标也会分批，现在一屏范围内可滚动看完这一批。25 项目标和空间均按 10、20、25 追加，整页和浮层分别记位置，换空间后不串用旧状态 | [入口检查](Lists_Entry.md) |
| S01 首页、接着学 | 6 条未完成教学默认展示最近一条，展开合计最多 3 条，更多内容转到教学记录。首页独立样板也检查了目标简表 20、30 项及返回 | [首页示例](student-lists/index.html?scene=homeLong) |
| S07–S11 学习档案、详情、历史回顾及成就墙 | 学习目标各节独立追加，第一节 43 项。掌握情况的统计覆盖完整集合。48 条根记录可按日期或关键词查找，46 条回顾消息向上加载。单项详情和固定成就整体展示 | [档案检查](Lists_Archive.md) |
| 学习室的教材、能力、错题、对话及相邻简表 | 教材按层级展开，11 个原页位置可直接到达。30 项能力、27 道错题按 10 张一批。45 条对话从最近 20 条开始向上查看。保留卡片选择、引用、草稿及阅读位置 | [学习室检查](Lists_Room.md) |
| S33–S35 选择范围、准备题单与作答 | 45 项能力按 20、40、45 展示，跨批勾选、搜索和全选均按明确范围操作。只有 5 项配有演示题，缺题须在开始前说明。保留原来的按题导航，同一道题的小问和反馈一起展示 | [范围示例](student-lists/index.html?scene=scopeLong) |
| S39 错题本及返回原题 | 两个来源各有 16 道，其中 6 道重合，共 26 道。验证来源、题型和全文筛选、加载中改条件、失败重试、横屏对照、竖屏返回和跨菜单恢复 | [重试示例](student-lists/index.html?scene=notebookMore) |

短列表没有多余的翻页控件。长列表末尾显示已读数量和总量，支持手动追加和回到顶部。聊天记录从较早一端追加。详情、成就和题卡内部不按行拆分。

## 3. 三种屏幕尺寸的检查结果

使用本地 Chrome 159。电脑用鼠标和键盘，平板使用触控模拟。下表按屏幕尺寸汇总交互断言，同一场景跨尺寸重复验证。档案的源页与离线版只计一次。

| 检查记录 | 电脑 1366 × 768 | 横屏 1024 × 768 | 竖屏 768 × 1024 | 合计通过 |
| --- | ---: | ---: | ---: | ---: |
| [选择目标及空间](../../../../../output/playwright/m1-student-entry-v02/lists.json) | 61 | 63 | 63 | 187 |
| [学习档案](../../../../../output/playwright/m1-student-archive-v02/archive-lists-offline.json) | 76 | 78 | 78 | 232 |
| [学习室列表和聊天](../../../../../output/playwright/m1-student-room-v06/lists.json) | 25 | 25 | 25 | 75 |
| [教材分层目录](../../../../../output/playwright/m1-student-lists-v01/contents.json) | 7 | 7 | 7 | 21 |
| [首页、错题与检测范围](../../../../../output/playwright/m1-student-lists-v01/paths.json) | 37 | 37 | 37 | 111 |
| **合计** | **206** | **210** | **210** | **626** |

另外检查了[评审台的 114 次场景打开与布局](../../../../../output/playwright/m1-student-lists-v01/gallery.json)，覆盖 19 个场景 × 3 种尺寸 × 源页与离线版，全部通过。

| 电脑 | 平板横屏 | 平板竖屏 |
| --- | --- | --- |
| [失败后保留原题](../../../../../output/playwright/m1-student-lists-v01/retry-1366.png) | [检测勾选](../../../../../output/playwright/m1-student-lists-v01/scope-1024.png) | [末批与回顶](../../../../../output/playwright/m1-student-lists-v01/end-768.png) |
| [首页展开](../../../../../output/playwright/m1-student-lists-v01/home-1366.png) | [能力卡片](../../../../../output/playwright/m1-student-lists-v01/review-skillsLong-1024.png) | [教材目录](../../../../../output/playwright/m1-student-lists-v01/directory-768.png) |

## 4. 版本与评审范围

本轮离线版为[入口 v0.2](../../../../../output/playwright/m1-student-entry-v02/DeerMind-Student-Entry-v0.2.html)、[首页 v0.2](../../../../../output/playwright/m1-student-home-v02/DeerMind-Student-Home-v0.2.html)、[档案 v0.2](../../../../../output/playwright/m1-student-archive-v02/DeerMind-Student-Archive-v0.2.html)、[学习室 v0.6](../../../../../output/playwright/m1-student-room-v06/DeerMind-Student-Room-v0.6.html)及[正式检测 v0.2](../../../../../output/playwright/m1-student-detection-v02/DeerMind-Student-Detection-v0.2.html)。既有评审记录继续保留当时的版本和证据。

样板用本地演示数据模拟长列表、延迟与断网。错题本本轮仅覆盖列表查找、打开和返回，上传、审核与重做等仍按 S39–S48 的逐页计划评审。实际服务的跨批数据变动、真实检测供题与实体平板输入体验留到实施阶段验证。本轮未修改正式代码或部署环境。

## 修订记录

| 版本 | 日期 | 内容 |
| --- | --- | --- |
| v0.1 | 2026-12-30 | 学生端长列表的逐页处理、评审入口与三屏验证结果。 |
| v0.2 | 2026-12-30 | 长列表及跨页返回样板已通过。正式业务留待实施验收。 |
