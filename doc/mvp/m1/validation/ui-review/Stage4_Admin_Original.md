# M1 阶段 4 第二批 · 管理端教材原件

> **版本**　v0.2<br>
> **文档性质**　管理端逐页设计评审，覆盖 A11–A15 和 F32–F33<br>
> **状态**　第二批设计已通过用户评审，正式代码未修改<br>
> **上游依据与基线**　[专项规划](README.md) · [范围清单](Inventory.md#admin) · [评审规范](Review_Standard.md) · [管理端规范 v0.10](Admin_UI_Standard.md#original-review) · [第一批](Stage4_Admin_Entry.md) · [原页面实测](Stage4_Original_Baseline.md)<br>
> **维护责任**　Codex 维护样板和证据，用户确认设计取舍<br>
> **评审记录**　2026-12-30 用户通过第二批 A11–A15 设计。实际服务联验另行安排<br>
> **写作规范**　[设计文档规范 v1.1](../../../../top/DeerMind_Design_Document_Standard_v1.1.md)<br>
> **更新日期**　2026-12-30<br>
> **修订说明**　登记第二批通过，保留教材原件交互结论和实施边界。

---

[三屏逐页对照](../../../../../output/playwright/m1-admin-original-v01/index.html#A14-1366)　·　[本地交互样板](admin-original/index.html)　·　[单文件离线版](../../../../../output/playwright/m1-admin-original-v01/DeerMind-Admin-Original-v0.1.html)　·　[评审工作台](index.html)

## 1. 建议先走三条路径

1. [从未绑定课程开始](admin-original/index.html?scene=unbound)。绑定教材后再导入，先调整文件顺序，导入后对照文件名和页序。换到[部分失败](admin-original/index.html?scene=partial)再点「导入原件」，看哪些已登记、哪些缺失、还有哪些操作可做。
2. [从失效链接改选](admin-original/index.html?scene=invalid)。打开另一份教材，核对课程和地址，刷新后返回列表。再从[教材列表](admin-original/index.html?scene=list)点「创建教材」，看先确定所属课程能否避免无效提交。
3. [查阅原件](admin-original/index.html?scene=preview)。跳至第 4 张，适合宽度、放大、全屏、退出，点删除后取消。再试[确认时已有教材内容](admin-original/index.html?scene=changed)和[删除结果未知](admin-original/index.html?scene=removeLost)，分别看限制原因与结果核对。

对照页可切换屏幕和场景。交互样板顶部的场景、设备切换只用于评审。异常场景可直接进入触发前的状态，按页面主操作观察结果。所有写操作均在浏览器内演示。

## 2. 现状问题与处理建议

以下结论来自[正式组件隔离实测和源码核对](Stage4_Original_Baseline.md)。严重度按现有绕行路径判断，调整仅落实在样板中。

| 编号 | 现状及影响 | 样板处理与复验点 |
| --- | --- | --- |
| OR-01 · P2 | A12 缺少所属课程，填完教材名才被拒绝。可绕回课程页绑定 | 列表保留「创建教材」，先选当前领域内未绑定的课程，复用 A11。课程内打开时跳过选择。此入口方案已确认 |
| OR-02 · P2 | A12 无效地址下改选教材，原页正确，路径和地址未一同更新。刷新又回到错误列表 | 同步教材、课程、地址和返回来源。用第三本教材及不存在的编号反向核对，禁止默认选第一本 |
| OR-03 · P2 | A11 读取失败仍提示正在读取。表单取消重开会丢输入 | 失败后只给重读。已登记但详情读失败时不再提供绑定。表单有改动时先保留输入，明确放弃才清空 |
| OR-04 · P2 | A13 无效文件夹在两张图中间时可能跳过文件并提交余项。已有原件不能追加，纠错成本高 | 可识别错误在导入前处理。提交后逐项回显上传和登记结果。部分成功保留缺项提示，回执未知只查本次请求 |
| OR-05 · P2 | A12 在两种平板下表格内部多出 42、67 px 的横向滚动，行末操作不易发现 | 减少固定宽度，保留对象、归属和操作。三屏下 13 条样本横向溢出均为 0，筛选、表格、分页两侧对齐 |
| OR-06 · P3 | A14 首张原页是教材印刷第 2 页，页码含义容易混淆 | 导航统一称「原页」，同步文件名、总页数、缩略图和大图。保留书上印刷页码，不推算统一偏移量 |

原有翻页联动、全屏返程、禁止删除已有内容的教材均有效，继续保留。A15 重点补充确认期间依赖变化、网络失败和重复提交的反馈。

## 3. 逐页评审

### [A11 绑定与创建教材](../../../../../output/playwright/m1-admin-original-v01/index.html#A11-1366)

[尚未绑定](admin-original/index.html?scene=unbound)时明确所属课程。打开[绑定教材](admin-original/index.html?scene=bind)，填写教材名称、来源说明和版次，只有名称必填。取消或后退时按实际改动保护输入，确认提交期间禁止重复登记。绑定成功后进入「尚未导入」，原件数量与总页数分别呈现。

- [读取失败](admin-original/index.html?scene=bindRead)、[登记被拒](admin-original/index.html?scene=bindRejected)、[他人先绑定](admin-original/index.html?scene=bindRace)分别执行重读、保留输入修改、查看当前绑定。禁止覆盖已有教材。
- [回执中断](admin-original/index.html?scene=bindLost)先核对。只有[未收到原请求](admin-original/index.html?scene=bindMissing)才继续本次登记。[登记成功但重读失败](admin-original/index.html?scene=bindReload)只重读。

### [A12 直达与教材列表](../../../../../output/playwright/m1-admin-original-v01/index.html#A12-768)

保留条件入口，不增加一级菜单。[从目标进入](admin-original/index.html?scene=goal)后可返回原输入。[有效地址](admin-original/index.html?scene=direct)直接查阅。空编号进入列表，失效编号明确提示并允许改选。列表联合搜索领域和教材名，明确提交搜索后生效，支持重置、翻页、跳页和每页 10、20、50、100 条。回列表保留已应用条件、页码和行位置。

- [尚无教材](admin-original/index.html?scene=empty)给创建入口，[筛选无结果](admin-original/index.html?scene=noMatch)给重置。[领域不可用](admin-original/index.html?scene=domainGone)、[领域读取失败](admin-original/index.html?scene=domainError)、[列表读取失败](admin-original/index.html?scene=listError)分别提示可用操作。[搜索失败](admin-original/index.html?scene=searchFail)保留上次结果与本次条件。
- [创建前选课](admin-original/index.html?scene=choose)禁选已有教材的课程。缺领域或课程时沿用第一批表单，完成后带回选择。若本次入口仅用于找教材，可直接返回，不必创建。

### [A13 导入原件与文件排序](../../../../../output/playwright/m1-admin-original-v01/index.html#A13-1024)

[已绑定](admin-original/index.html?scene=registered)后[选文件](admin-original/index.html?scene=pick)，检查名称、格式、空文件、单件与批次限制。[核对顺序](admin-original/index.html?scene=import)可上移、下移、移除，首尾禁用。文件份数和原页数分开，多页 PDF 作为一份原件。导入前可以纠正，导入中显示进度。

| 结果 | 管理员可以做什么 |
| --- | --- |
| [不支持的文件](admin-original/index.html?scene=badFile)、[超过限制](admin-original/index.html?scene=importLimit)、[长名单与多页文件](admin-original/index.html?scene=importLong) | 定位并处理问题文件，保留其他文件的相对顺序。长清单可滚动核对 |
| [全部上传失败](admin-original/index.html?scene=uploadFail)、[登记拒绝](admin-original/index.html?scene=importFail) | 对照失败阶段和原因处理。没有确认登记的文件不计入已保存原件 |
| [结果未知](admin-original/index.html?scene=importLost)、[无法暂存待核对信息](admin-original/index.html?scene=importBlocked) | 对原请求核对结果，避免重传。无法暂存时提示离开风险 |
| [部分成功](admin-original/index.html?scene=partial) | 分别列出已登记、上传失败、登记失败。按实际成功项预览。若需补齐，只能在允许删除时删除整本再绑定导入。已有教材内容必须先清理内容 |

### [A14 教材详情与原件预览](../../../../../output/playwright/m1-admin-original-v01/index.html#A14-1024)

信息区提供教材名、可复制的完整编号、导入时间、原件份数与总页数，详情可查文件顺序。默认适合整页，可收起缩略图、前后翻页、跳页、切换适合宽度、原始大小、手动缩放、拖动和全屏。退出全屏及返回课程内该教材时保持读到的原页。弹窗打开期间方向键不穿透到原页。

- [原页失败](admin-original/index.html?scene=pageError)可单独重试，[缩略图失败](admin-original/index.html?scene=thumbError)仍可读大图。[页目录失败](admin-original/index.html?scene=indexError)可重读，[原页未就绪](admin-original/index.html?scene=noPages)不引导重复上传。
- [120 页](admin-original/index.html?scene=longBook)检查首末页和长列表跟随，[长名称](admin-original/index.html?scene=longTitle)检查信息与操作空间。[已有内容](admin-original/index.html?scene=protected)仍可阅读。

### [A15 删除教材](../../../../../output/playwright/m1-admin-original-v01/index.html#A15-768)

[确认框](admin-original/index.html?scene=remove)明确课程、教材、完整编号、受影响原件与课程保留，初始焦点在取消。取消后原页不变。成功后课程仍在，可重新绑定。[列表发起](admin-original/index.html?scene=listRemove)时返回原列表并更新总数。无单独删除原件、追加或直接重导入口。

- [已有内容](admin-original/index.html?scene=blocked)和[依赖发生变化](admin-original/index.html?scene=changed)都保留教材并说明限制。[核对失败](admin-original/index.html?scene=checkFail)不能删除。
- [删除失败](admin-original/index.html?scene=removeFail)保留原件。[结果未知](admin-original/index.html?scene=removeLost)关闭重进也只核对原操作，核实结果前不重复删除。

## 4. 流程与验收证据

| 流程 | 回读结果 | 关键反例 |
| --- | --- | --- |
| F32 · A10 → A11 → A13 → A14 | 绑定后仍须导入。按调整后的先后顺序预览，刷新后不重复导入。核对名称、原件份数和总页数 | 并发绑定不覆盖，未提交和已登记的文件不混算。关闭重进先查待核对操作 |
| F33 · A12 → A14 → A15 → A10 | 更换教材后刷新仍指向所选对象。删除取消回到原页，成功后课程保留。列表发起只移除指定教材 | 无效地址不回落到第一本。打开确认后新产生依赖时也禁止删除。删除回执中断不重发 |

R1–R4 对照入口、功能、信息层次和操作路径，见第 1–3 节。R5–R6 逐屏核对视觉、留白、表格和组件行为。R7–R8 用空、禁用、失败、回执未知、刷新与并发场景复走两条流程。R9 采用 Chrome 159.0.8154.108，电脑 1366 × 768、平板横屏 1024 × 768、平板竖屏 768 × 1024。平板启用触控模拟。

| 核对项目 | 结果及依据 |
| --- | --- |
| 现状与样板 | [现状采集](../../../../../output/playwright/m1-admin-original-v01/before/metrics.json)包含 42 张截图、48 条观测。[样板逐屏](../../../../../output/playwright/m1-admin-original-v01/pages.json)含 45 个场景 × 3 个视口，135 组。未发现整页横向溢出、受检控件越界、按钮高度不足、图片加载或脚本错误 |
| 列表对齐 | [电脑](../../../../../output/playwright/m1-admin-original-v01/index.html#A12-1366)外距 20 px，首尾内距 12 px。[横屏](../../../../../output/playwright/m1-admin-original-v01/index.html#A12-1024)、[竖屏](../../../../../output/playwright/m1-admin-original-v01/index.html#A12-768)外距 16 px，首尾内距 8 px。筛选、表格和分页左右对齐 |
| 页面和流程 | [主流程](../../../../../output/playwright/m1-admin-original-v01/routes.json)210 项、[导入及异常](../../../../../output/playwright/m1-admin-original-v01/import/checks.json)171 项、[预览及恢复](../../../../../output/playwright/m1-admin-original-v01/reader/integrated/checks.json)151 项、[缩放边界](../../../../../output/playwright/m1-admin-original-v01/reader/limits.json)18 项通过。含多屏重复及交叉断言，不按独立场景累计 |
| 离线交付 | [单文件复跑](../../../../../output/playwright/m1-admin-original-v01/routes-packed.json)与源样板 210 项一致。[对照台检查](../../../../../output/playwright/m1-admin-original-v01/bench.json)加载 27 组前后对照和 135 组单文件场景，另查 9 组可视高度缩短、18 组布局边界，含 959/960、1199/1200 px |
| 工作台 | [入口复查](../../../../../output/playwright/m1-admin-original-v01/workbench/checked.json)本批 15 组对象预览和 24 步流程定位，联查第一批及历史入口。未替用户写入通过状态 |

## 5. 评审边界与交接

使用第一单元 005.jpg–013.jpg 共 9 张教材原图，对应书页 2–10。120 页长教材用这 9 张循环模拟。13 条教材、课程归属与登记结果使用本地样例。选择本地文件只演示文件信息、排序和校验，预览使用样例图。学习目标、课程、待处理入口只验证本批相关的往返。现状通过隔离的正式组件和受控响应复现，样板不连接 K3s，未提交或删除真实数据。

正式实施需联验真实文件解析、多页 PDF 页序和大小限制、上传收据与原请求核对、并发绑定及删除限制、权限与跨账号隔离、学习目标草稿返回、实机触控和系统软键盘。下一批按[原规划](Stage1_Global_Review.md)评审 A16–A26、F34–F37。

## 修订记录

| 版本 | 日期 | 说明 |
| --- | --- | --- |
| v0.1 | 2026-12-30 | 第二批教材原件逐页对照、异常恢复、三屏交互验证及实施交接。 |
| v0.2 | 2026-12-30 | 登记第二批通过，保留教材原件交互结论和实施边界。 |
