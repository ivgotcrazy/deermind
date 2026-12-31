# M1 阶段 4 第一批 · 管理端入口、领域与课程

> **版本**　v0.2<br>
> **文档性质**　管理端逐页设计评审，覆盖 A01–A10 和 F28–F31<br>
> **状态**　第一批设计已通过用户评审，未修改正式代码<br>
> **上游依据与基线**　[专项规划](README.md) · [清单](Inventory.md#admin) · [全局评审](Stage1_Global_Review.md#admin-navigation) · [管理端规范 v0.9](Admin_UI_Standard.md#entry-review) · [评审规范](Review_Standard.md) · [原页面实测](Stage4_Entry_Baseline.md)<br>
> **维护责任**　Codex 维护样板和复验依据，用户确认设计取舍<br>
> **评审记录**　2026-12-30 用户通过第一批 A01–A10 设计。正式实施及真实接口复验另行安排。<br>
> **写作规范**　[设计文档规范 v1.1](../../../../top/DeerMind_Design_Document_Standard_v1.1.md)<br>
> **更新日期**　2026-12-30<br>
> **修订说明**　登记第一批设计通过，保留原有证据和实施边界。

---

[三屏逐页对照](../../../../../output/playwright/m1-admin-entry-v01/index.html)　·　[交互样板](admin-entry/index.html)　·　[单文件离线版](../../../../../output/playwright/m1-admin-entry-v01/DeerMind-Admin-Entry-v0.1.html)　·　[评审工作台](index.html)

## 1. 建议先看三条路径

1. [从题库返回](admin-entry/index.html?scene=bank)。在「待核验」第 2 页切去学习目标，点侧栏「领域管理」应回到刚才的题库。点顶栏「小学数学」回课程列表，点顶栏「领域管理」回领域列表。换竖屏试 Tab、Shift+Tab 和 Esc。
2. [核对保存](admin-entry/index.html?scene=domainLost)。新建「小学美术」并填写备注，保存后关闭，刷新页面，再从「核对保存」打开。前三次查询依次演示暂时查不到结果、处理中、已保存。同一笔请求只创建一个领域。对照[明确未收到](admin-entry/index.html?scene=domainMissing)和[无法暂存](admin-entry/index.html?scene=domainBlocked)。
3. [跨课程处理](admin-entry/index.html?scene=jobs)。从分数除法进入分数乘法的申请 021，再返回原工作位置。对照[已撤回](admin-entry/index.html?scene=jobGone)和[部分数量不可用](admin-entry/index.html?scene=jobPartial)。核对退回时原课程、状态和页码。

场景选择器和尺寸切换只供评审。重置场景会重建本地数据。验证同一笔操作时请使用业务按钮、浏览器前进后退或刷新。登录使用「填入示例」。可在[对照台](../../../../../output/playwright/m1-admin-entry-v01/index.html)按页面、尺寸切换，点截图放大。

## 2. 现状问题与判断

[原页面采集记录](../../../../../output/playwright/m1-admin-entry-v01/before/metrics.json)来自当前管理端 Vue 组件。使用本地受控响应复现了四处问题。两处丢输入合并为同一条设计意见，分别复验。下表的「已验证」只表示**调整后的样板**达到预期。

| 意见及优先级 | 环境和操作 | 现场表现与影响 | 样板复验 |
| --- | --- | --- | --- |
| E01 · P2 · A02 / F28 | 768 宽打开菜单，连续 Tab 再按 Esc | 焦点越过遮罩到背景搜索，Esc 后仍停在那里，可能误改筛选 | 临时菜单正反向锁焦，Esc 还给入口。电脑常驻侧栏允许 Tab 移出。[导航记录](../../../../../output/playwright/m1-admin-entry-v01/nav.json) |
| E02 · P2 · A05、A08 / F29、F30 | 三屏分别新建领域和改课程名，填写后按 Esc 再打开 | 两处均直接丢失修改，需重新填写 | 仅变更未保存时询问，默认继续编辑。已改回原值能直接关闭。浏览器后退同样保护。[表单](../../../../../output/playwright/m1-admin-entry-v01/forms/checks.json) · [连续操作](../../../../../output/playwright/m1-admin-entry-v01/forms/flows.json) |
| E03 · P2 · A10 / F28、F30 | 三屏进入分数除法题库后刷新 | 返回上一级课程列表，需重新查找 | 刷新保留课程、菜单、筛选和页码。失效位置退回可达上级并解释原因。[三屏位置验证](../../../../../output/playwright/m1-admin-entry-v01/nav-packed.json) |
| E04 · P3 · A03、A07 | 横屏和竖屏核对课程的备注与操作 | 原表有 72、97 px 内部横向滚动余量，固定操作列旁边可能只露出部分备注 | 收起侧栏，竖屏把时间并入编号列。三屏表内横滚均为 0，长备注能打开全文。[表格实测](../../../../../output/playwright/m1-admin-entry-v01/layout.json) |

另有两项按已确认的全局设计补齐。原全局菜单仍有分类标题，缺少统一待处理入口。此次演示四个平铺菜单、六类待处理及目标直达。横屏换模块需要先点一次菜单，换来的宽度可供列表同时显示关键列。真实待办数量、权限及办理结果留待业务联验。

## 3. 逐页评审

每行先点编号看调整前后，再点场景操作。表中保留现有业务功能和字段边界。A02、A10 演示下游页面的进入、状态定位和返回，下游编辑与审核仍按原批次单独验收。

| 对象 | 建议保留及调整 | 分支与恢复 |
| --- | --- | --- |
| [A01 登录](../../../../../output/playwright/m1-admin-entry-v01/index.html#A01-1366) | 保留账号、密码显隐、登录与学生端入口。确认管理员身份后才显示业务区。 | [登录中](admin-entry/index.html?scene=authBusy)、[凭据错误](admin-entry/index.html?scene=authWrong)、[身份不符](admin-entry/index.html?scene=authRole)、[连接不可用](admin-entry/index.html?scene=authOffline)、[登录回执中断](admin-entry/index.html?scene=authLost)、[过期](admin-entry/index.html?scene=authExpired)、[退出待核对](admin-entry/index.html?scene=authOut)。网络异常先查结果。 |
| [A02 全局导航](../../../../../output/playwright/m1-admin-entry-v01/index.html#A02-768) | 平铺领域管理、学习目标、学习空间、AI 模型管理。路径置顶。临时菜单隔离背景。账号菜单退出前可取消。 | E01。[断线重连](admin-entry/index.html?scene=offline)时保留可读内容，禁止写入。[失效地址](admin-entry/index.html?scene=stale)有退路。[无待办](admin-entry/index.html?scene=jobNone)与暂不可读分开。 |
| [A03 通用操作](../../../../../output/playwright/m1-admin-entry-v01/index.html#A03-1024) | 名称或编号搜索，中文组词完成再筛。支持 10、20、50、100 条以及跳页。短编号点按复制全文。 | [复制受限](admin-entry/index.html?scene=copyDenied)可全选。[长内容](admin-entry/index.html?scene=long)可查全文。[末页删空](admin-entry/index.html?scene=last)回最后有效页。 |
| [A04 领域列表](../../../../../output/playwright/m1-admin-entry-v01/index.html#A04-1366) | 保留编号、名称、创建时间、备注和操作。点击名称进入详情。搜索栏、表格与分页外沿对齐。 | [首次为空](admin-entry/index.html?scene=blank)指向新建，[未匹配](admin-entry/index.html?scene=empty)可清筛选，[读取中](admin-entry/index.html?scene=loading)不报零，[失败](admin-entry/index.html?scene=loadError)保留重读入口。 |
| [A05 新建领域](../../../../../output/playwright/m1-admin-entry-v01/index.html#A05-1366) | 必填、同名就地提示。备注限 500 字。[教材登记入口](admin-entry/index.html?scene=fromBook)保留额外说明，创建后选用。 | E02。[保存失败](admin-entry/index.html?scene=domainFail)保留输入。[待核对](admin-entry/index.html?scene=domainPending)锁定原值。可恢复时允许稍后查，无法暂存时提示离开风险。 |
| [A06 删除领域](../../../../../output/playwright/m1-admin-entry-v01/index.html#A06-768) | 名称和编号共同定位，默认聚焦取消。允许删除空领域。 | [已有课程](admin-entry/index.html?scene=domainLinked)说明限制。[确认时新增依赖](admin-entry/index.html?scene=domainConflict)停止删除，返回原筛选。 |
| [A07 领域与课程](../../../../../output/playwright/m1-admin-entry-v01/index.html#A07-768) | 先显示领域信息，下面单列课程页签。按课程名称或编号查找，绑定与操作同屏。 | E04。[暂无课程](admin-entry/index.html?scene=courseEmpty)可创建。[读取失败](admin-entry/index.html?scene=courseError)可重读或返回。已绑定教材的课程就地说明不能删除。 |
| [A08 创建与编辑课程](../../../../../output/playwright/m1-admin-entry-v01/index.html#A08-1024) | 共用表单，明确所属领域，主按钮区分[创建](admin-entry/index.html?scene=courseCreate)和[编辑](admin-entry/index.html?scene=courseEdit)。名称限 120 字，备注限 500 字。 | E02。空白、同名、连击、[保存失败](admin-entry/index.html?scene=courseFail)、旋转屏幕及取消均核对。成功后按编号验证新名称、备注与课程路径。 |
| [A09 删除课程](../../../../../output/playwright/m1-admin-entry-v01/index.html#A09-1366) | 核对课程名称和编号。空课程先取消再确认，保留同领域其他课程。 | [已绑定](admin-entry/index.html?scene=courseLinked)演示受限入口。[提交时才绑定](admin-entry/index.html?scene=courseConflict)中止删除并显示原因。 |
| [A10 课程导航](../../../../../output/playwright/m1-admin-entry-v01/index.html#A10-768) | 课程名下依次列教材原件、教材解析、教材内容、领域模型、课程题库。分隔线下留全局入口。知识与任务由领域模型进入。 | E03。[未绑定](admin-entry/index.html?scene=unbound)时只开放原件和题库，提示其余入口所需条件。[超长名称](admin-entry/index.html?scene=longPath)保留末级菜单和完整名称。 |

## 4. 流程与验收证据

| 流程 | 通过条件及本地结果 |
| --- | --- |
| F28 登录与全局导航 | 登录与退出、角色限制、菜单切换、前进后退、刷新、重连、分页和复制均已走查。样例 25 件，题库 16 件待核验、4 件待完善，另五类各 1 件。点击进入相应状态。待核对保存同时出现在提示与抽屉时只加 1，完成后恢复 25。 |
| F29 新建并查找领域 | 正常创建后按名称、完整编号分别找回。丢回执后刷新不重发，恢复同一编号，连续核对只新增一条。 |
| F30 创建与改名 | 从新领域创建课程，改名后按名称和编号核对，再打开课程检查领域和新名称。另试非首页条目改名、取消离开、旋转后保留草稿。 |
| F31 删除课程与领域 | 领域有课程时删除被拒绝。先取消删除空课程，再确认删除，最后删除空领域。核对筛选与其他记录不变。另测已绑定及提交时依赖变化。 |

按 R1–R4 检查定位、功能、信息层级与操作步骤，见第 1、3 节。R5–R6 按同一份样例数据核对视觉、表格、名称和交互。R7–R8 逐项复走空、错、禁用、取消和恢复。R9 记录如下。工作台的人工确认状态仍由评审人维护。

| 验证内容 | 本地结果与可复查材料 |
| --- | --- |
| 现状与样板 | Chrome 159，默认缩放。电脑 1366 × 768，平板 1024 × 768、768 × 1024 使用触控模拟。每屏 13 组前后对照、47 个样板场景。共 [39 张现状图](../../../../../output/playwright/m1-admin-entry-v01/before/metrics.json)和 [141 张样板图](../../../../../output/playwright/m1-admin-entry-v01/pages.json)。未发现页面横向溢出或控件裁切。 |
| 页面与流程 | [登录](../../../../../output/playwright/m1-admin-entry-v01/auth/result.json) 96 项、[退出重登](../../../../../output/playwright/m1-admin-entry-v01/auth/logout.json) 15 项、[表单](../../../../../output/playwright/m1-admin-entry-v01/forms/checks.json) 177 项、[跨页操作](../../../../../output/playwright/m1-admin-entry-v01/forms/flows.json) 54 项、[导航和列表](../../../../../output/playwright/m1-admin-entry-v01/nav.json) 247 项，共 589 项断言通过。含三屏重复验证。平板按回车跳页曾重复渲染，统一经一次失焦提交后已复验。 |
| 表格与恢复 | [六组表格度量与 12 项恢复](../../../../../output/playwright/m1-admin-entry-v01/layout.json)。电脑外距 20、首尾内距 12，平板分别为 16、8。筛选、表格、分页两端均对齐。 |
| 交付物 | [离线版复跑](../../../../../output/playwright/m1-admin-entry-v01/nav-packed.json) 247 项通过，未计入上面总数。[对照台与单文件](../../../../../output/playwright/m1-admin-entry-v01/bench.json)逐一加载 39 组图片、141 个场景视口组合，检查 9 次缩短可视高度和 18 组布局边界。[工作台](../../../../../output/playwright/m1-admin-entry-v01/workbench/checked.json)检查 30 组新旧预览、45 步流程定位与返回和 30 项历史回归。 |

## 5. 评审边界与交接

本批确认范围为页面设计。现状和样板共用 23 个领域和 13 门课程的本地样例。A10 空题库用于现状对照，有数据的题库和六类待处理用于导航验证。登录、连接、保存、删除及并发结果由本地演示，未连接真实服务。工作台、登录样板中的学生端出口和下游导航示例不能代替跨端业务测试。

正式实施后须复验真实身份与授权、原请求核对和幂等性、跨账号隔离、待处理全量计数与处置回写、实际设备及软键盘。下一批按清单进入 A11–A15 教材原件和 F32–F33。

## 修订记录

| 版本 | 日期 | 说明 |
| --- | --- | --- |
| v0.1 | 2026-12-30 | 首批对照、交互样板及验证记录，提交用户评审。 |
| v0.2 | 2026-12-30 | 登记第一批设计通过，保留原有证据和实施边界。 |
