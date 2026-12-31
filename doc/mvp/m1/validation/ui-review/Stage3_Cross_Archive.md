# M1 学生端整体复查 · 入口、首页与学习档案

> v0.1 · 2026-12-30 · [阶段 3 整体复查](Stage3_Student_Consistency.md) · 原复查留档
>
> [页面与流程清单](Inventory.md#student) · [全局交互约定](Stage1_Global_Review.md#L355) · [学生端规范](Student_UI_Standard.md#L309) · [复测规则](Stage1_Global_Review.md#retest)

**整改前记录**　本文保留 v0.1 现场。最新判断、三屏证据及验证限制见[学生端整改复验](Stage3_Student_Consistency.md)。

**优先看两个跨批次问题。** 同一个目标退出后重新登录，第二批首页的能力范围变了。依次完成两项复测时，第二批的提示及提醒消除行为也与第四批不一致。这些现象能在本地样板复现，不能据此推断正式系统丢失了学习数据。

## 1. 从首页进入，退出后重新登录

**入口与档案的空间范围不一致。** 打开[第二批的首页](student-archive/index.html?pure&scene=all)，记下分数除法 v2 的总数和已评价数。退出后，用同一示例账号重新登录。始终使用同一浏览器页，不刷新、不切换场景。

| 观察项 | 退出前 | 重新登录 |
| --- | --- | --- |
| 当前目标 | 分数除法 v2 | 分数除法 v2 |
| 总数 / 已评价 | 30 / 12 | 9 / 4 |
| 已达标、待加强、暂无法判断 | 8、3、1 | 2、2、0 |

[第二批的场景定义](student-archive/archive.js#L33)启用了 30 项目标。[第一批的重登逻辑](student-entry/flow.js#L243)仅区分 12 项与其他目标，其他目标都走[9 项示例](student-home/home.js#L35)。因此原目标中的两项待复测能力仍有入口，却不在重建的能力列表里。

**实际阻断。** 此时点击「去复测」，输入 8/15，提交后点击「查看更新」。[更新处理](student-home/interactions.js#L207)找不到能力，读取状态时抛出 `TypeError`，页面停在「评价还在更新」。三种尺寸均复现。[电脑](../../../../../output/playwright/m1-student-cross-v01/archive/1366-retest.png) · [横屏](../../../../../output/playwright/m1-student-cross-v01/archive/1024-retest.png) · [竖屏](../../../../../output/playwright/m1-student-cross-v01/archive/768-retest.png)

**最小处理建议。** 同一目标版本进入、切回与重新登录共用一份目标数据，待复测项也从该目标读取。退出前若有未发消息，重新登录不显示旧输入。已保存学习结果应保留。实施时以目标版本和能力 ID 集合核对，不能只看标题或计数。

## 2. 从首页复测，再从讲评返回档案

按[已确认规则](Stage1_Global_Review.md#L168)，提醒只显示最早到期的一项。确认时必须锁定相同能力与方面，完成后按最新有效结果重新查到期项。

1. 在[第二批](student-archive/index.html?pure&scene=all)点击「去复测」，确认后作答并更新学习概况。下一项是「已知部分量和分率求整体」，首页理由仍是「上次独立算对了」，点开题单却显示「迁移」。[首页截图](../../../../../output/playwright/m1-student-cross-v01/archive/768-second.png) · [确认截图](../../../../../output/playwright/m1-student-cross-v01/archive/768-confirm.png)
2. 第二项按题意填写「文件总大小 × 3/8 = 已下载大小。15 ÷ 3/8 = 40 兆。」提交后回首页更新，仍显示原提醒。[更新后](../../../../../output/playwright/m1-student-cross-v01/archive/768-after.png)
3. 打开[第四批的同类场景](student-study/index.html?pure&scene=retest)。第一项选第一个选项，提交，查看掌握情况，再回首页。独立从 89% 更新至 98%，理解 96%、迁移 97% 未被改动。下一项标明迁移。第二项选第二个选项，提交后经档案回首页，到期提醒消失。[下一项](../../../../../output/playwright/m1-student-cross-v01/archive/768-next.png) · [两项完成后](../../../../../output/playwright/m1-student-cross-v01/archive/768-clear.png)

**应区分两件事。** [旧首页文案](student-home/home.js#L108)写死了独立，与确认范围直接冲突。[第二批的分项提交及更新](student-archive/archive.js#L283)只演示收到回执和沿用上次评价，不能用来验收真实的到期项更新。该批[已声明演示边界](Stage3_Student_Archive.md#L85)。以[第四批复测样板](Stage3_Retest_Evidence.md)为准，将提醒理由、题单、讲评与能力详情绑定到同一能力和方面。已收到作答但尚未获得有效评价时保留等待状态，避免重复发起。

## 3. 头像和切换空间的入口

三种视口都依次点击了顶部头像与当前空间。应沿用[第一批 S06](Stage3_Student_Entry.md#L43)的行为，正式检测独占作答时不显示这两个入口。

| 样板 | 按头像看到的内容 | 判断 |
| --- | --- | --- |
| [第二批档案](../../../../../output/playwright/m1-student-cross-v01/archive/768-user-archive.png) | 姓名、课程与目标版本、切换学习空间、退出登录 | 与第一批账号入口一致 |
| [第三批教材](../../../../../output/playwright/m1-student-cross-v01/archive/768-user-reading.png)、[第四批学习室](../../../../../output/playwright/m1-student-cross-v01/archive/768-user-study.png)、[第五批练习](../../../../../output/playwright/m1-student-cross-v01/archive/768-user-practice.png) | 标题为「我的账号」，下方却是和切换空间相同的两项空间，无法退出 | 局部样板复用了切换选择框，不能代替账号入口。沿用第一批完整账号弹窗即可 |
| [第七批错题本](student-notebook/index.html?pure&scene=list) | 头像和空间都新开第一批入口，显示登录页 | [已声明的外链演示](Stage3_Student_Notebook.md#L91)。联验时应在当前会话内打开对应面板，切回原页不可遗失草稿 |

[顶栏脚本](../../../../../output/playwright/m1-student-cross-v01/archive/top.cjs)和[操作结果](../../../../../output/playwright/m1-student-cross-v01/archive/top.json)另记 5 个样板 × 3 种尺寸的实际弹窗内容或新标签落点，不混入下面的断言数。

## 4. 逐项交接结果

以下检查在电脑、平板横屏和竖屏分别操作。编号后缀只标识本次取证分支，沿用原流程编号。

| 流程 | 跨页操作及结论 |
| --- | --- |
| [F01](student-entry/index.html?pure&scene=start) | 登录后取消参与确认未写入，确认参与并创建一个空间后回到首页，未显示其他学习空间的评价。 |
| [F02](student-entry/index.html?pure&scene=home) | 12 项目标已评 9 项，显示 10 项档。切到 9 项目标后该档隐藏。甲乙两边分别编辑首页草稿，来回切换各自保留，退出进入登录。 |
| [F02b、F02c](student-archive/index.html?pure&scene=draft) | 从学习室切换到未学习的空间，无原空间的挑战、提醒和第二问作答。切回原空间可恢复作答。另测退出后重新登录，目标范围失配，见第 1 节。 |
| [F03](student-archive/index.html?pure&scene=draft) | 身高题第 2 问和追问同时留稿，打开教材、转错题本再回学习室，书页与双稿保留。追问后首页原稿仍在。首页发送开启新话题，未代交身高题，从档案可回第二问。 |
| [F04](student-archive/index.html?pure&scene=all) | 30 项含 18 项未评价，8 + 3 + 1 = 12 项已评价。第一节待加强 2 项，切到迁移待加强 2 项，包含第三节整体已达标、迁移 75% 的能力。错题本切回保留筛选。点首页整体待加强换为 3 项，清除后回 12 项，从讲解返回原能力。 |
| [F05](student-archive/index.html?pure&scene=all) | 12 天日历，周一和周三同一教学、周二闲聊可查但不点亮。由记录恢复到第 2 问，主动结束后只读回看，补讲留在同一条记录。 |
| [F05b](student-archive/index.html?pure&scene=all)、[F05c](student-practice/index.html?pure&scene=daily) | 从首页进入挑战，切菜单不清草稿。从档案转回教学，挑战仍可继续。答错也记完成，不能重交，不改能力评价。第二批可从记录只读回看。第五批验证练习作答。 |
| F04b 与 F20 | 两项连续复测在旧样板和专用样板的差异见第 2 节。 |

## 5. 视觉对照与证据

| 视口 | 新建后首页 | 迁移待加强 | 只读回看 | 重新登录前后 | 第四批复测后 | 第五批挑战完成 |
| --- | --- | --- | --- | --- | --- | --- |
| 1366×768 鼠标 | [入口](../../../../../output/playwright/m1-student-cross-v01/archive/1366-entry.png) | [筛选](../../../../../output/playwright/m1-student-cross-v01/archive/1366-aspects.png) | [记录](../../../../../output/playwright/m1-student-cross-v01/archive/1366-record.png) | [前](../../../../../output/playwright/m1-student-cross-v01/archive/1366-original.png) · [后](../../../../../output/playwright/m1-student-cross-v01/archive/1366-relogin.png) | [第二项](../../../../../output/playwright/m1-student-cross-v01/archive/1366-next.png) · [完成](../../../../../output/playwright/m1-student-cross-v01/archive/1366-clear.png) | [首页](../../../../../output/playwright/m1-student-cross-v01/archive/1366-daily.png) |
| 1024×768 触控模拟 | [入口](../../../../../output/playwright/m1-student-cross-v01/archive/1024-entry.png) | [筛选](../../../../../output/playwright/m1-student-cross-v01/archive/1024-aspects.png) | [记录](../../../../../output/playwright/m1-student-cross-v01/archive/1024-record.png) | [前](../../../../../output/playwright/m1-student-cross-v01/archive/1024-original.png) · [后](../../../../../output/playwright/m1-student-cross-v01/archive/1024-relogin.png) | [第二项](../../../../../output/playwright/m1-student-cross-v01/archive/1024-next.png) · [完成](../../../../../output/playwright/m1-student-cross-v01/archive/1024-clear.png) | [首页](../../../../../output/playwright/m1-student-cross-v01/archive/1024-daily.png) |
| 768×1024 触控模拟 | [入口](../../../../../output/playwright/m1-student-cross-v01/archive/768-entry.png) | [筛选](../../../../../output/playwright/m1-student-cross-v01/archive/768-aspects.png) | [记录](../../../../../output/playwright/m1-student-cross-v01/archive/768-record.png) | [前](../../../../../output/playwright/m1-student-cross-v01/archive/768-original.png) · [后](../../../../../output/playwright/m1-student-cross-v01/archive/768-relogin.png) | [第二项](../../../../../output/playwright/m1-student-cross-v01/archive/768-next.png) · [完成](../../../../../output/playwright/m1-student-cross-v01/archive/768-clear.png) | [首页](../../../../../output/playwright/m1-student-cross-v01/archive/768-daily.png) |

电脑与平板横屏的首页引导横排，竖屏时第三项独占一行。对照标题、菜单高亮、筛选选中态、复测文案和回看区，未发现所测终点的整页横向滚动。各批次演示空间可以不同。同一空间在一次操作中改变范围才记为不一致。

[复查脚本](../../../../../output/playwright/m1-student-cross-v01/archive/check.cjs) · [逐步操作、断言和浏览器错误](../../../../../output/playwright/m1-student-cross-v01/archive/result.json)。Chrome 159 下按三种视口顺序打开本地源样板，使用鼠标或模拟触摸。每种视口 11 个分支、56 项检查，合计 168 项，153 项符合预期。另 15 项为同一组 5 项差异在三屏复现，F02c 有 3 项，F04b 有 2 项。F02c 的 3 次浏览器报错已归入重登影响，未重复计数。

合成数据不跨批次共享，分别从对应场景实测，并对照相同业务条件。真实账号、跨设备持久化、服务端评价回执、实体平板和系统键盘仍须在实施联验中确认。
