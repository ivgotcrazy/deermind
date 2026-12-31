# M1 阶段 3 · 随堂练习的四种题型与混合作答

> **版本**　v0.2<br>
> **文档性质**　学生端第五批 S25–S27 逐页评审及 F12、F13 验证依据<br>
> **状态**　随第五批通过评审。未修改正式代码<br>
> **上游依据与基线**　[页面和流程清单](Inventory.md#student) · [学生端规范](Student_UI_Standard.md) · [评审规范](Review_Standard.md) · [正式检测样板](Stage2_Student_Detection.md)<br>
> **维护责任**　Codex 核对正式实现、交互样板与验证结果，用户确认设计<br>
> **评审记录**　2026-12-30 核对真假选择、混合作答、数学输入和漏答回填<br>
> **写作规范**　[设计文档规范 v1.1](../../../../top/DeerMind_Design_Document_Standard_v1.1.md)<br>
> **更新日期**　2026-12-30<br>
> **修订说明**　首次记录 S25–S27 和 F12、F13 的样板、正式实现差异和联验边界。

---

建议先试[判断并说明](student-practice/index.html?scene=mixed)。选「正确」，理由写「每人分到整张纸的2/5」。提交后对照自己选的答案和小鹿老师的讲评。学生算对了每人分得的量，却同意了「每人拿一半」的说法。这里有两个作答项、一条小问反馈。讲评需要说清楚矛盾出在哪里。

## 1. 逐页核对

| 编号与优先级 | 正式实现和影响 | 本批样板与实施要求 |
| --- | --- | --- |
| S25-01 · P2　重复点按单选会取消选择 | [判断与选择](../../../../../src/m1/clients/src/shared/ChoiceResponse.vue#L18)使用一组按钮，判断与单选再次点按已有选项时发出空值。学生可能在确认答案时意外清空。按钮组也没有原生单选组的方向键切换行为 | 判断和单选使用互斥单选组，再次点按已选项保持原答。多选可逐项取消，取消最后一项后恢复未答。保留原选项文字和顺序，选中态与正确性分开表达 |
| S26-01 · P2　分数展示与作答项计数需对齐 | [行内填空](../../../../../src/m1/clients/src/shared/BlankPrompt.vue#L17)可把分子和分母排成一条分数线。[计数](../../../../../src/m1/clients/src/shared/DeliveredQuestion.vue#L58)和[照片覆盖](../../../../../src/m1/clients/src/shared/questionResponses.ts#L32)依据作答项标识。若整分数空由两项承载，学生看到的一空就可能算作两项。此为结构条件下的风险，尚未在真实题库复现 | 本题明确要求填写一个完整分数，分子、分母是两个输入位置，合计一项，两者都填才完整。补答定位实际缺的那一格。照片可覆盖整个分数空。若题目分别要求填写两个量，仍按题目定义区分 |
| S27 · 保留并对齐　作答项和小问分开 | [作答组件](../../../../../src/m1/clients/src/shared/DeliveredQuestion.vue#L364)已支持同问组合选择与文字。[容量计算](../../../../../src/m1/clients/src/shared/questionResponses.ts#L93)同时检查整份作答的字符和字节余量 | 多句连续推导保留一个输入区。明确的多问才分开编号。选择加说明在同一问内紧邻显示。整题一次提交，未答全可返回补答。正式实施保留整份容量检查 |

本批沿用[题卡](../../../../../src/m1/clients/src/student/features/conversation/QuestionCard.vue#L30)记住当前输入位置的做法和[数学符号](../../../../../src/m1/clients/src/student/features/conversation/MathKeys.vue#L12)的选区编辑能力。数学键盘交互与已确认的正式检测样板一致。在弹层内先试写，点「写入作答」后才改动原值，取消或按 Esc 保留原答。随堂练习只提供讲评，不更新能力评价。

## 2. 可复验路径

| 场景 | 操作与预期 |
| --- | --- |
| F12 · [判断](student-practice/index.html?scene=judge) | 初始两问均未选择。第一问选「错误」，再点同一项，仍算已答。用空格、方向键切换第二问，第一问不变。提交「错误、正确」后，两问均判对，原答只读 |
| F12 · [单选与多选](student-practice/index.html?scene=select) | 单选从 A 改为 B。多选先选 C 再选 A，可取消到全空，再重新选择。原答按题面顺序展示 A、C 和完整文字。反例选 A 和 B 分别答错，保留原选项 |
| F12 · [混合作答](student-practice/index.html?scene=mixed) | 纯空格不算理由。只选判断后补答，焦点落在理由。选「错误」配「每人分到整张纸的1/2」给出判断对、理由错的反馈。改用「每人分到整张纸的2/5」则两项都对。照片只覆盖理由时仍须补判断，照片不自动判对 |
| F13 · [零值与完整分数](student-practice/index.html?scene=blank) | 两问三空。填 0、2 和分子 5，已答两项。提交时提醒第 3 空，返回补答直接定位分母。试用数学键盘输入、退格和写入 12，平板旋转后仍在分母。反过来只漏分子，返回后应在分子。确认仍交时保留「未作答」与已填分母 |
| F13 · [照片与多个空](student-practice/index.html?scene=blank) | 第 2 问使用样图，整分数只占一个勾选项。照片涵盖该问，再手填第 2 空不重复计数。补答仍指向第 1 问 |
| F13 · [连续推导](student-practice/index.html?scene=derivation) | 整段只有一个输入框。写入 3+4，选中加号，数学键盘换为除号斜线，得到 3/4。试退格后按 Esc，原文不变。输入法选词不触发提交，模拟软键盘后仍能看到当前回答。原答保留换行 |
| S27 · [容量将满](student-practice/index.html?scene=longText) | 预填较长的演算记录。接近上限显示余量，可退格和续写。满 4096 后停止新增，删除一字可以继续。提交后可回看到最后一行 |

## 3. 验证记录与边界

[可复验脚本](../../../../../output/playwright/m1-student-practice-v01/items.cjs)分别打开[源样板](student-practice/index.html?scene=judge)和[离线单文件](../../../../../output/playwright/m1-student-practice-v01/DeerMind-Student-Practice-v0.1.html?scene=judge)，使用 Chrome 的鼠标和触控模拟，逐屏走 12 条路径。检查题面和回答无横向挤压，选项、数学键盘及作答工具的点击区域至少 44 × 44 CSS 像素，明确多问间隔约 22 CSS 像素。

| 视口与操作 | 源页面 | 离线单文件 | 截图 |
| --- | --- | --- | --- |
| 1366 × 768 鼠标与键盘 | 72/72 | 72/72 | [单选与多选](../../../../../output/playwright/m1-student-practice-v01/items-select-1366.png) · [照片与讲评](../../../../../output/playwright/m1-student-practice-v01/items-photo-review-1366.png) |
| 1024 × 768 横屏触控 | 74/74 | 74/74 | [分母补答](../../../../../output/playwright/m1-student-practice-v01/items-pad-1024.png) · [分数回看](../../../../../output/playwright/m1-student-practice-v01/items-blank-review-1024.png) |
| 768 × 1024 竖屏触控 | 74/74 | 74/74 | [混合讲评](../../../../../output/playwright/m1-student-practice-v01/items-mixed-review-768.png) · [模拟软键盘](../../../../../output/playwright/m1-student-practice-v01/items-keys-768.png) |

[源页面记录](../../../../../output/playwright/m1-student-practice-v01/items-source.json) · [离线记录](../../../../../output/playwright/m1-student-practice-v01/items.json)。复验时在 `output/playwright/m1-student-practice-v01` 运行 `node items.cjs`，离线版运行 `node items.cjs DeerMind-Student-Practice-v0.1.html`。脚本依赖 Playwright 和本机 Chrome，源页与离线版分别写入 `items-source.json` 和 `items.json`。

本批样题依据第一单元内容编写。混合作答使用表中约定的输入演示反馈，其他自由文本和仅靠照片才能理解的答案保留「待确认」。长文本只演示单框 4096 长度、余量和回看。未验证真实判题、实拍识别、整份答案的字节限制和真机输入法。

## 修订记录

| 日期 | 版本 | 记录 |
| --- | --- | --- |
| 2026-12-30 | v0.1 | 新增 S25–S27、F12、F13 的差异、复验步骤与三屏记录 |
| 2026-12-30 | v0.2 | 登记第五批评审通过。 |
