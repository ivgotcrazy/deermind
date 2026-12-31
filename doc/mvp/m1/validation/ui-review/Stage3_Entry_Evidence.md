# M1 阶段 3 · 登录与使用确认

> **版本**　v0.2<br>
> **文档性质**　[UI 和交互优化专项](README.md)阶段 3 第一批的实现核对记录，覆盖 [S02、S03](Inventory.md#student) 和 F01 入口，关联 F02、F63<br>
> **状态**　第一批设计已通过，保留正式实施与联验要求<br>
> **上游依据与基线**　[评审规范](Review_Standard.md) · [学生端规范](Student_UI_Standard.md#patterns) · [账号与首次使用](../../engineering/modules/Product_Application_Design.md#L72) · [确认恢复](../../engineering/modules/Client_Design.md#L40)<br>
> **维护责任**　Codex 核对现状与反例，用户确认设计<br>
> **评审记录**　2026-12-30 用户通过第一批登录、使用确认和学习空间管理设计。样板维持 v0.1<br>
> **写作规范**　[设计文档规范 v1.1](../../../../top/DeerMind_Design_Document_Standard_v1.1.md)<br>
> **更新日期**　2026-12-30<br>
> **修订说明**　记录第一批设计评审通过。保留原样板、反例和后续验收边界。

---

## 1. F01 的入口

[学生入口](../../../../../src/m1/clients/src/student/App.vue#L10)首先核实会话。[身份判断](../../../../../src/m1/clients/src/shared/auth/AuthGate.vue#L29)通过后才加载学习空间。未登录展示 S02，管理员显示正确入口和退出，学生仍缺条件时进入 S03。条件齐全后，[空间初始化](../../../../../src/m1/clients/src/student/CourseSelection.vue#L112)先核对地址指定的空间，再按可用的最近空间或可选目标分流。首次使用且没有空间才需要通过 S04 创建。

**反例**　本人刚确认愿意参与，监护人尚未同意。此时本人选择已经保存，仍须留在 S03。若已满足全部条件且有可用空间，重登应直接回到该空间，不能要求重新确认或重复创建。

## 2. S02 登录学习空间

| 操作与现状 | 设计意见和复验判据 |
| --- | --- |
| [登录布局](../../../../../src/m1/clients/src/student/StudentSignIn.vue#L109)采用配图和表单双栏，降至 [47rem](../../../../../src/m1/clients/src/student/StudentSignIn.vue#L254) 才收起配图。默认 16 px 下，768 px 竖屏也保留双栏。 | **P2 调整**　按[入口布局](Student_UI_Standard.md#L163)统一单列。显示品牌、登录标题、使用已分配账号的提示及管理端入口。长错误、横竖切换和键盘占位时仍可找到输入、提交与恢复动作。 |
| [表单](../../../../../src/m1/clients/src/student/StudentSignIn.vue#L20)支持显示或隐藏密码、必填、回车提交。提交即清空密码并恢复隐藏，错误后聚焦密码框。[接口](../../../../../src/m1/server/src/deermind/product/public/authentication.py#L18)限制账号 1–256 字符、密码 15–128 字符。 | **保留并补足**　缺项先定位首个错误字段。账号全空白不能提交。不要截断或去除密码空格。提交中防连击，密码错误时保留账号。遵循[认证拒绝与限流](../../../../../src/m1/server/src/deermind/product/accounts/auth.py#L108)，不区分账号不存在、已停用与密码不正确。尝试过多按服务返回提示等待，服务繁忙可稍后重试。 |
| [会话读取和更新](../../../../../src/m1/clients/src/shared/auth/session.ts#L84)在登录或退出后重新读取会话。非身份错误可能进入连接不可用状态。[身份不符](../../../../../src/m1/clients/src/shared/auth/AuthGate.vue#L54)可前往对应入口或退出。 | **保留**　初查与登录提交分别提示。连接中断时「重新检查连接」只核实会话，不能重发密码。若登录响应丢失但会话已建立，按实际角色继续。管理员不进入学生确认页。 |

## 3. S03 使用确认

仅适用[合成账号测试告知](../../../../../src/m1/server/src/deermind/product/public/notice.py#L5)。展示服务返回的告知全文，长文随正文滚动，保留当前身份和退出。[条件计算](../../../../../src/m1/server/src/deermind/product/accounts/conditions.py#L38)要求监护关系核实、监护人同意、本人愿意参与三项全部满足。学生仅能提交本人的使用意愿。

| 操作与现状 | 设计意见和复验判据 |
| --- | --- |
| [本人选择](../../../../../src/m1/clients/src/shared/auth/UsageConfirmation.vue#L130)当前直接提交。[服务端](../../../../../src/m1/server/src/deermind/product/accounts/usage.py#L144)拒绝重复确认已同意的事项，当前没有撤回同意流程。 | **P2 调整**　参与前让学生知道本轮确认后无法自行撤回，按[不可撤销选择](Student_UI_Standard.md#L351)核对最后一步。取消回原处且不写入。「暂不使用」记录本人选择，不创建空间。重读后若仍[允许本人确认](../../../../../src/m1/server/src/deermind/product/accounts/usage.py#L76)，可以重新选择。 |
| [等待分支](../../../../../src/m1/clients/src/shared/auth/UsageConfirmation.vue#L138)统称等待管理员，重新检查按钮仅在报错且无待核对请求时出现。 | **P2 调整**　区别本人已选择暂不使用、监护关系未核实、监护人尚未确认或未同意。本人已同意时不重复索要意愿。等待页主动提供「重新检查」和「退出登录」。重新检查直接核实条件，不代监护人决定。 |
| [提交和恢复](../../../../../src/m1/clients/src/shared/auth/UsageConfirmation.vue#L33)在提交结果不明时先查回执。[当前确认回执](../../../../../src/m1/server/src/deermind/product/accounts/usage.py#L265)可返回已完成或未查到。 | **保留并明确后果**　读取条件失败提供重新检查。提交中、查结果时锁定决定。未查到或查询失败保留原选择，提供查询和原请求重试。重试沿用原编号、意愿和版本，不自动补交。已完成则重读会话，不能把「已保存」直接显示成「可以进入」。 |
| [告知或条件版本变化](../../../../../src/m1/server/src/deermind/product/accounts/usage.py#L95)可能拒绝旧决定。[现有客户端](../../../../../src/m1/clients/src/shared/auth/UsageConfirmation.vue#L74)在部分拒绝后直接重读，旧错误可能随页面卸载消失。 | **P2 调整**　当前告知或条件已变化时先提示、重读，仅在仍需本人确认时重新选择。登录失效回身份入口。刷新只读服务最新状态，不承诺恢复页面内尚未确认的请求。 |

## 4. 复验边界

按[九项检查](Review_Standard.md#L25)分清三类证据。R1–R4 对照本页的入口、必要操作和分流，R5、R6、R9 在三种尺寸的样板核对单列、提示、焦点、触控与滚动，R7、R8 以各表反例复走。样板能检查状态变化和操作可达性。正式实施须另用隔离账号回读会话与确认记录，验证同一请求只保存一次，另一个窗口换号或退出后[旧响应不再恢复原身份](../../../../../src/m1/clients/src/shared/auth/session.ts#L120)。本次没有接入真实账号或修改业务代码。

## 修订记录

| 版本 | 日期 | 内容 |
| --- | --- | --- |
| v0.1 | 2026-12-30 | S02、S03 现状、调整建议、反例和后续验证边界。 |
| v0.2 | 2026-12-30 | 记录第一批设计评审通过。保留原样板、反例和后续验收边界。 |
