# M1 阶段 3 · 学习室消息发送与恢复

> **版本**　v0.2<br>
> **文档性质**　第四批 S22 逐页评审与 F10 走查证据，关联 S06、S18、S19<br>
> **状态**　随第四批通过评审，正式实现未变更<br>
> **上游依据与基线**　[学生端清单](Inventory.md#student) · [反馈与异常恢复](Student_UI_Standard.md#recovery) · [学习室样板](Stage2_Student_Room.md)<br>
> **维护责任**　Codex 核实正式行为、样板与复验结果，用户确认设计<br>
> **评审记录**　2026-12-30 核对消息、教材引用和回复分别能恢复到哪一步<br>
> **写作规范**　[设计文档规范](../../../../top/DeerMind_Design_Document_Standard_v1.1.md)<br>
> **更新日期**　2026-12-30<br>
> **修订说明**　补充未发出、送达待核对、已收待回复、重连失败、暂存失败、迟到回执与跨空间返回。

---

[发送时断线](student-study/index.html?scene=reconnect) · [核对超时](student-study/index.html?scene=lost) · [已收但回复中断](student-study/index.html?scene=received) · [迟到的回复](student-study/index.html?scene=delayed)

学生问「等式两边为什么可以同时乘？」时带上了教材第 5 页。**网络恢复后，先查这一条问题有没有送到。** 查询超时可以再查。确认老师收到了，就只跟进回复。只有确认没有送到且仍允许重试，才会出现「重新发送原消息」。

## 1. S22 逐页评审

| 现场与风险 | 正式实现依据 | 样板调整和验收点 |
| --- | --- | --- |
| P2 · 学生把「上次请求未完成」理解为需要重发 | [进度提示](../../../../../src/m1/clients/src/student/layouts/LearningWorkspace.vue#L1617) 使用「上次请求未完成」「重试原请求」等通用词。[原处理重试](../../../../../src/m1/clients/src/student/layouts/LearningWorkspace.vue#L861) 与[发送输入](../../../../../src/m1/clients/src/student/layouts/LearningWorkspace.vue#L967) 的处理不同 | 在原消息下显示一个当前可执行动作。核对送达、查看回复和继续处理用不同文案。处理中撤下该动作，原问题和引用可查，防止重复提交 |
| P1 防错检查 · 若未知时允许重复发送 | [查原请求](../../../../../src/m1/clients/src/student/layouts/LearningWorkspace.vue#L895) 对 `not_found` 继续等待，[查询异常](../../../../../src/m1/clients/src/student/layouts/LearningWorkspace.vue#L933) 也不推测结果 | 超时只给「再查一次」。可重发依赖另外的明确结果，执行前再确认，若已收则转回查看进度。服务无法证明未收且允许重试时，保持待核对 |
| P1 防错检查 · 若迟到回复覆盖另一空间的草稿 | [暂存键](../../../../../src/m1/clients/src/student/layouts/LearningWorkspace.vue#L47) 包含学生和空间。[收据确认](../../../../../src/m1/clients/src/student/layouts/LearningWorkspace.vue#L831) 比对活动与原输入后才清空 | 在原空间、原问题下更新。翻看早先消息时只显示「查看新回复」，不跳到底部。换空间后当前输入保留，回来可见原问题与回复 |
| P2 · 本地保存失败后学生以为刷新仍有草稿 | [切换活动](../../../../../src/m1/clients/src/student/layouts/LearningWorkspace.vue#L600) 单独恢复文字并清除当前引用。[草稿和原请求暂存](../../../../../src/m1/clients/src/student/layouts/LearningWorkspace.vue#L615) 失败后本页仍可用 | 提示留在本页，不承诺刷新后的恢复。明确未发出可修改原稿。已尝试发送但结果未知时，原文与教材引用保留在消息里 |

P1 防错检查用于防止重复提交或覆盖未发内容。当前组件已包含部分保护，现状取证未复现重复消息或跨空间丢稿。

## 2. F10 重放步骤

| 样例 | 学生操作 | 通过条件 |
| --- | --- | --- |
| [断网时继续写](student-study/index.html?scene=offline) | 改写提问，翻书，重新连接，再按两次回车 | 断网时仍能写字，恢复连接不代发。最终只有一条提问，引用仍指向原来的第 2 页 |
| [暂存失败](student-study/index.html?scene=noCache) · [明确未发出](student-study/index.html?scene=sendFailed) | 暂存失败时切首页再回来，发出后核对。另试改写未发出的问题 | 提示位于输入框旁，页内返回保留输入。发出后只核对原问题。未发出时允许修改，发出的是修改后的内容 |
| [发送时断线](student-study/index.html?scene=reconnect) | 发送，点「重新连接」，首次失败后点「再连一次」 | 全局只有一条网络提示。断开期间不允许核对。再次连上先查原问题，确认已收后只查看回复进度 |
| [已收到](student-study/index.html?scene=received) | 核对发送结果，查看回复进度，继续处理 | 从不确定到已收，再到明确回复中断。每一步只出现相应动作，继续处理保留原文和引用，不多发一条提问 |
| [核对超时](student-study/index.html?scene=lost) · [重发前收到回执](student-study/index.html?scene=lateReceipt) | 第一条核对超时，重查并重发。第二条点重发时已经收到原回执 | 首次超时不能重发。明确可重试时沿用原消息。迟到回执到达后直接查看进度。两条路径最终各一问一答 |
| [迟到回复](student-study/index.html?scene=delayed) · [材料引用](student-study/index.html?scene=cite) | 查看进度后向上翻、另试切换学习空间或模拟断网。收到老师引用时留意正在查看的错题 | 等待更久不推断失败。回复只更新原消息，断线前的查询不覆盖新状态。原处阅读不被打断，学生主动点击才打开教材第 5 页 |

**跨页边界。** 有消息待核对时可以看教材或切到首页。此时在首页尝试另发提问或进入检测，允许先留在首页或回原消息处理。留在首页保留新输入，返回学习室仍看到先前的问题。切到另一学习空间时，不带入原问题和引用。

## 3. 验证证据与边界

| 视口 | 证据 |
| --- | --- |
| 电脑 1366 × 768 | [待核对](../../../../../output/playwright/m1-student-study-v01/recovery-received-unknown-1366.png) · [已收到](../../../../../output/playwright/m1-student-study-v01/recovery-received-saved-1366.png) · [继续处理](../../../../../output/playwright/m1-student-study-v01/recovery-received-pause-1366.png) |
| 平板横屏 1024 × 768 | [暂存不可用](../../../../../output/playwright/m1-student-study-v01/recovery-noCache-local-1024.png) · [可改写](../../../../../output/playwright/m1-student-study-v01/recovery-sendFailed-edit-1024.png) · [迟到回复](../../../../../output/playwright/m1-student-study-v01/recovery-delayed-later-1024.png) |
| 平板竖屏 768 × 1024 | [重连失败](../../../../../output/playwright/m1-student-study-v01/recovery-reconnect-failure-768.png) · [核对超时](../../../../../output/playwright/m1-student-study-v01/recovery-lost-timeout-768.png) · [确认可重发](../../../../../output/playwright/m1-student-study-v01/recovery-lost-retry-768.png) |

本地源页与离线版均在 Chrome 159 验证。每屏 109 项断言，每版共 327 项通过。电脑采用鼠标、键盘，平板采用触控模拟，并测试连续按回车。检查发送前后消息数、引用页号、已知结果对应的唯一操作、等待时只读、重连前后是否代发、阅读位置、恢复按钮的 44 像素触控区域及横向越界。未捕获脚本异常和外部网络请求均为零。

[复验脚本](../../../../../output/playwright/m1-student-study-v01/recovery.cjs) · [源页逐项记录](../../../../../output/playwright/m1-student-study-v01/recovery.json) · [离线逐项记录](../../../../../output/playwright/m1-student-study-v01/recovery-offline.json)。在脚本目录，用能加载 Playwright 的 Node 环境运行 `node recovery.cjs`。可追加单文件名再验离线版。

本次验证到浏览器交互为止。断线、暂存失败、可否重发与老师回复由样例模拟。不同学习空间和两个独立浏览器会话分别写入了不同内容，未看到串用。正式验收要用两个真实测试账号和重复窗口核实服务端授权、原请求落库唯一、过期回复归属、浏览器刷新和存储不可用时的恢复效果。实体平板与输入法另验。

## 修订记录

| 版本 | 日期 | 内容 |
| --- | --- | --- |
| v0.1 | 2026-12-30 | 整理 S22 发送状态、F10 恢复与跨空间返回，记录正式实现差异、三屏复验和实施边界 |
| v0.2 | 2026-12-30 | 登记第四批评审通过。 |
