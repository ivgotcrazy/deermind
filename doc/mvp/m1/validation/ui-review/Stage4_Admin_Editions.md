# M1 阶段 4 第三批 · 管理端教材解析

> **版本**　v0.2<br>
> **文档性质**　管理端逐页设计评审，覆盖 A16–A26 和 F34–F37<br>
> **状态**　第三批交互样板已通过，正式代码未修改<br>
> **上游依据与基线**　[专项规划](README.md) · [范围清单](Inventory.md#admin) · [评审规范](Review_Standard.md) · [管理端规范 v0.11](Admin_UI_Standard.md#editions-review) · [阶段 2 教材解析](Stage2_Admin_Parsing.md) · [教材原件](Stage4_Admin_Original.md) · [正式组件实测](Stage4_Editions_Baseline.md)<br>
> **维护责任**　Codex 维护样板与证据，用户确认设计取舍<br>
> **评审记录**　2026-12-30 第三批评审通过，交接到领域模型与知识任务<br>
> **写作规范**　[设计文档规范 v1.1](../../../../top/DeerMind_Design_Document_Standard_v1.1.md)<br>
> **更新日期**　2026-12-30<br>
> **修订说明**　确认第三批设计通过，保留现状证据和正式实施联验要求。

---

[打开逐页对照](../../../../../output/playwright/m1-admin-editions-v01/index.html#A19-1366)　·　[单文件交互样板](../../../../../output/playwright/m1-admin-editions-v01/DeerMind-Admin-Editions-v0.1.html)　·　[源样板](admin-editions/index.html)　·　[评审工作台](index.html)

## 1. 建议先看三处

1. **同样是图没截全，处理可以不同。** [第 8 页身高图](admin-editions/index.html?scene=label)的蓝框缺少 150 cm。点「编辑节点 → 调整原图选区」，把右边界拖到标注右侧，确认选区，再保存。核对数量应从 5 变成 4。[第 5 页纸板](admin-editions/index.html?scene=focusDecor)只少装饰人物，若等式完整，标记原内容正确即可。虚线范围在两次操作中都不写入教材截图。
2. **一次请求只能处理一次。** 从[回执未知](admin-editions/index.html?scene=unknown)核对原请求，查看进度并打开生成的草稿。对比[进度中断](admin-editions/index.html?scene=disconnected)和[明确失败](admin-editions/index.html?scene=failed)。第一种重连，第二种需确认是否另开一次解析。
3. **发布前看清对象和后果。** 先看[还有 5 处待核对的版本](admin-editions/index.html?scene=publishBlocked)，点「去核对」应落在该草稿。再试[已完成核对](admin-editions/index.html?scene=publishReady)，确认发布并复制，检查 v4 保持只读，新草稿可修改。

深色工具栏用于选场景、切设备和重置。切尺寸保留正在处理的内容，切场景重建该样例。竖屏在「教材原页」与「内容树」间切换。评审工具不进入正式产品。

## 2. 现状问题与处理建议

严重度以[原组件的本地观测](Stage4_Editions_Baseline.md)为据。以下调整只体现在评审样板中。

| 编号 | 现状与影响 | 样板处理及检查方法 |
| --- | --- | --- |
| EP01 · P2 | A16 平板横屏和竖屏的版本表分别有 116、141 px 的内部横向滚动。看操作时可能丢失版本信息 | 同时看版本、状态、核对进度和操作。竖屏将原件数和创建时间并入版本名下方。检查长列表、分页与行操作 |
| EP02 · P2 | A18 当前版本行只显示解析状态，查询连接中断时仍有「解析中」。管理员难以判断该等、重连还是重新创建 | 分开展示请求受理、执行进度、连接及结果。查看原请求不会创建新版本。具体页数只在有真实进度时显示 |
| EP03 · P2 | A19 直达草稿时第 8 页和节点正确，但卡片在电脑、横屏只露出 28 px，竖屏不可见 | 同时定位节点和核对卡。验收时测量可见高度，核对意见与主操作应同时进入视口 |
| EP04 · P2 | A23、A24 改标题与移动选区后取消，无放弃提示。重开时标题与蓝框都回到原值 | 一并保护文字、节点层级、来源页和裁图。分别验证「继续编辑」、放弃和保存失败。确认选区只更新编辑稿 |
| EP05 · P2 | A25 旧确认框说明下级数量，但没有节点名和版本。同名结构易误删 | 列出版本、所在书页、标题与下级数量。先处理核对关联或引用。取消不移位，未确认成功不减节点 |
| EP06 · P2 | A26 带 5 项待核对的草稿可进入发布确认，确认时看不到尚未处理的事项 | 延续阶段 2 的方案，先转入该版待核对。完成后才展示发布确认。需要联验真实服务的判定条件 |
| EP07 · P3 | 课程菜单已选中，面包屑却止于课程名 | 顶栏末级随当前页切换。教材内容管理版本，教材解析查看执行进度与核对原文。专注模式退出后恢复导航 |

**发布边界。** [原文待核对计数](../../../../../src/m1/server/src/deermind/product/materials/editions.py#L293)和[发布校验](../../../../../src/m1/server/src/deermind/product/materials/editions.py#L551)所用字段不同。现状演示停在确认框。正式实施时要使用结构完整、仅有一条未处理原文核对意见的草稿，验证列表、确认框和服务端返回一致，再完成该条重试。本次没有向正式服务发送发布请求。

## 3. 逐页评审

表中编号打开前后对照。各行场景可从本地样板直接进入。阶段 2 的原样板保持原样，供复查已确认的方案。

| 页面 | 重点与正常路径 | 状态、异常与恢复 |
| --- | --- | --- |
| [A16 教材内容版本](../../../../../output/playwright/m1-admin-editions-v01/index.html#A16-768) | [版本列表](admin-editions/index.html?scene=versions)可按名称打开，按数量进入待核对。保留每页 10、20、50、100 条、跳页和列表位置 | [长列表](admin-editions/index.html?scene=versionsLong)、[多份草稿](admin-editions/index.html?scene=versionOld)、[正在读取](admin-editions/index.html?scene=versionLoad)、[读取失败](admin-editions/index.html?scene=versionRead)、[暂无版本](admin-editions/index.html?scene=empty) |
| [A17 创建教材内容](../../../../../output/playwright/m1-admin-editions-v01/index.html#A17-1366) | [确认生成](admin-editions/index.html?scene=confirm)前核对教材、原件页数、额度与已有版本保留。取消不发请求，受理期间防止重复创建 | [未绑定](admin-editions/index.html?scene=unbound)与[未导入](admin-editions/index.html?scene=noOriginal)区分提示，前往上一批原件样板。[提交中](admin-editions/index.html?scene=submitting)重进先核对 |
| [A18 解析与提炼进度](../../../../../output/playwright/m1-admin-editions-v01/index.html#A18-1024) | [排队](admin-editions/index.html?scene=queued) → [解析](admin-editions/index.html?scene=parsing) → [完成](admin-editions/index.html?scene=finished)。保留请求编号、执行对象、最后确认的步骤 | [查询失败](admin-editions/index.html?scene=queryFail)只查原请求。[明确可重试](admin-editions/index.html?scene=retryable)才重试原请求。只有[领域提炼技术故障](admin-editions/index.html?scene=extractionRetry)演示继续原执行 |
| [A19 教材解析](../../../../../output/playwright/m1-admin-editions-v01/index.html#A19-1366) | 原页和树联动，切版本、翻页、缩放、[专注核对](admin-editions/index.html?scene=focus)、下一处、回列表。竖屏保留书页及当前节点 | [版本失效](admin-editions/index.html?scene=treeMissing)回列表重选，[读取失败](admin-editions/index.html?scene=treeFail)就地重试，[原页加载失败](admin-editions/index.html?scene=imageFail)保留树。[发布版](admin-editions/index.html?scene=published)只读 |
| [A20 内容树](../../../../../output/playwright/m1-admin-editions-v01/index.html#A20-1024) | [只看待核对](admin-editions/index.html?scene=pendingTree)保留祖先路径，[折叠分支](admin-editions/index.html?scene=folded)显示待核对数，点数量直达第一处。[跨页栏目](admin-editions/index.html?scene=multi)切页保持节点 | [仅目录](admin-editions/index.html?scene=outline)、[暂无内容](admin-editions/index.html?scene=blank)、[筛选无匹配](admin-editions/index.html?scene=noMatch)分别保留目录、提供列表入口或恢复全部节点 |
| [A21 原文核对项](../../../../../output/playwright/m1-admin-editions-v01/index.html#A21-1024) | [核对依据](admin-editions/index.html?scene=proof)含正文、节点截图和书页。可编辑、[补录](admin-editions/index.html?scene=missing)、保留或[重新核对](admin-editions/index.html?scene=done)。[同节点两条意见](admin-editions/index.html?scene=paired)按条记录 | [无精确位置](admin-editions/index.html?scene=unlocated)只定位书页。[提交失败](admin-editions/index.html?scene=decisionFail)、[结果未知](admin-editions/index.html?scene=decisionLost)、[重开失败](admin-editions/index.html?scene=reopenFail)不提前改变判定。未知时可从待处理返回原项 |
| [A22 节点详情](../../../../../output/playwright/m1-admin-editions-v01/index.html#A22-768) | [身高题](admin-editions/index.html?scene=detail)一起查看题干、题内图和两问，可从详情回原件或编辑具体节点。长内容仅在抽屉正文滚动 | [表格题](admin-editions/index.html?scene=detailFold)、[无图正文](admin-editions/index.html?scene=detailText)、[已发布](admin-editions/index.html?scene=detailRead)、[截图失败](admin-editions/index.html?scene=detailError) |
| [A23 新增与编辑](../../../../../output/playwright/m1-admin-editions-v01/index.html#A23-1366) | [编辑](admin-editions/index.html?scene=edit)、[同级](admin-editions/index.html?scene=addSibling)、[下级](admin-editions/index.html?scene=addChild)、[补录](admin-editions/index.html?scene=supplement)核对挂载位置、性质、标题、正文、结构和来源页。普通保存与完成核对分开 | [必填](admin-editions/index.html?scene=invalid)、[结构错误](admin-editions/index.html?scene=badData)、[多页范围](admin-editions/index.html?scene=multiEdit)、[未保存](admin-editions/index.html?scene=dirty)、[保存失败](admin-editions/index.html?scene=saveFail)、[断连](admin-editions/index.html?scene=offline) |
| [A24 选区编辑](../../../../../output/playwright/m1-admin-editions-v01/index.html#A24-768) | [调整选区](admin-editions/index.html?scene=crop)支持重画、拖边、移动、方向键微调、清除、撤销和取消。确认后回编辑，再保存节点才改变结果 | [多来源页](admin-editions/index.html?scene=cropMulti)换页时保护已有截图。[清除后撤销](admin-editions/index.html?scene=cropClear)检查范围恢复。[原图失败](admin-editions/index.html?scene=cropError)可重试 |
| [A25 删除节点](../../../../../output/playwright/m1-admin-editions-v01/index.html#A25-1024) | [整题和两个下级](admin-editions/index.html?scene=deleteTree)与[叶节点](admin-editions/index.html?scene=deleteLeaf)明确区分。取消保留节点，成功后重定位 | [受引用](admin-editions/index.html?scene=protected)、[关联核对记录](admin-editions/index.html?scene=deleteCheck)说明限制，[删除失败](admin-editions/index.html?scene=deleteFail)保留原树并重试 |
| [A26 版本操作](../../../../../output/playwright/m1-admin-editions-v01/index.html#A26-1366) | [发布](admin-editions/index.html?scene=publishReady)、[复制](admin-editions/index.html?scene=versionCopy)和[删除草稿](admin-editions/index.html?scene=versionDrop)明确对象和后果。发布后只读，删除资格另查引用 | [已有引用](admin-editions/index.html?scene=versionUsed)、[确认时版本变化](admin-editions/index.html?scene=publishConflict)、[删除失败](admin-editions/index.html?scene=versionFail)、[复制结果未知](admin-editions/index.html?scene=versionLost)分别说明限制、要求重读、重新确认或核对原请求 |

## 4. 流程与复验依据

| 流程 | 验收结果 |
| --- | --- |
| F34 · A16 → A17 → A18 → A19 | 新建后仍能查到同一执行，从进度去列表再返回时请求与版本不变。提交回执未知先核对，进度断连不创建新版本，已确认失败的原记录保留 |
| F35 · A19 → A20 → A21 → A23 → A24 → A21 | [装饰](admin-editions/index.html?scene=decor)可保留。必要标注由编辑稿校正。确认选区时原节点仍是旧值，保存后才减少一处。核对意见可重新打开 |
| F36 · A20 → A22 → A23 → A25 → A21 | 新增同级、下级和补录检查位置及数量。非叶节点删除说明影响，受阻、失败不移除内容。重新核对不回滚已保存的正文 |
| F37 · A16 → A26 → A16 → A19 | [全部核对完成](admin-editions/index.html?scene=clear)后可发布。副本使用新版本号，原版仍只读。受引用版本保留，冲突先重读，未决先查回执 |

### 三屏前后对照

使用本地 Chrome 159.0.8154.108，平板启用触控模拟。A16 测量表格可滚区域宽度与可视宽度之差，独立核对卡片左右外距与首尾单元格内距。A19 测量首次定位第 8 页时核对卡落在树视口内的高度。卡片自身高度随布局变化，判断依据为问题及操作区能否完整看到。

| 视口 | A16 横向溢出，现状 → 样板 | A16 外距 / 内距 | A19 首屏可见 / 卡高，现状 → 样板 |
| --- | --- | --- | --- |
| 电脑 1366 × 768 | [0 → 0 px](../../../../../output/playwright/m1-admin-editions-v01/index.html#A16-1366) | 20 / 12 px | [28 / 262 → 211 / 211 px](../../../../../output/playwright/m1-admin-editions-v01/index.html#A19-1366) |
| 平板横屏 1024 × 768 | [116 → 0 px](../../../../../output/playwright/m1-admin-editions-v01/index.html#A16-1024) | 16 / 8 px | [28 / 302 → 231 / 231 px](../../../../../output/playwright/m1-admin-editions-v01/index.html#A19-1024) |
| 平板竖屏 768 × 1024 | [141 → 0 px](../../../../../output/playwright/m1-admin-editions-v01/index.html#A16-768) | 16 / 8 px | [0 / 262 → 231 / 231 px](../../../../../output/playwright/m1-admin-editions-v01/index.html#A19-768) |

### 验证记录

R1–R4 查看入口、对象、功能与操作路径，R5–R6 检查视觉层级、术语与组件行为，R7–R8 复走正常、空、只读、断连、失败、重试和回读，R9 核对三屏及高度变化。计数包含三屏重复与跨脚本重复，不能相加当作独立场景。

| 范围 | 本地证据 |
| --- | --- |
| 现状和样板 | [现状](../../../../../output/playwright/m1-admin-editions-v01/before/metrics.json)45 张主图与分支图、21 条观测。[样板](../../../../../output/playwright/m1-admin-editions-v01/pages.json)74 个场景 × 3 个视口，共 222 组。检查受检区域横向滚动、控件裁切、按钮高度、首屏定位与弹层边界 |
| 版本、节点 | [版本场景](../../../../../output/playwright/m1-admin-editions-v01/versions/screens.json)81 组及 6 项冲突和恢复，[版本流程](../../../../../output/playwright/m1-admin-editions-v01/versions/checks.json)162 项。[节点详情、编辑、选区与删除](../../../../../output/playwright/m1-admin-editions-v01/nodes/source/checks.json)69 组、156 项 |
| 连续操作 | [源样板](../../../../../output/playwright/m1-admin-editions-v01/routes.json)和[单文件](../../../../../output/playwright/m1-admin-editions-v01/routes-packed.json)各 201 项结果一致。验证状态切换、同一节点多项决策、刷新、待处理返回、屏幕旋转及发布复制 |
| 整条流程 | [三屏连续走查](../../../../../output/playwright/m1-admin-editions-v01/journey.json)各 17 步，合计 51 步。从未生成开始，连续修正 2 张截图、保留 2 项原内容、补录 1 个小问，发布 v1、复制 v2、刷新再回看 v1。第 9 页的 3 个小问和 1 段说明分别核验 |
| 对照与入口 | [对照台及离线样板](../../../../../output/playwright/m1-admin-editions-v01/bench.json)检查 45 组对照、222 组场景、9 组可用高度缩短及 18 组布局边界。[评审工作台](../../../../../output/playwright/m1-admin-editions-v01/workbench/checked.json)复查前三批 78 组对象、30 组流程及 30 项历史入口。第三批占 33 组对象和 57 步流程定位。人工评审状态仍由评审人维护 |

## 5. 范围与交接

教材原图取自六年级第一单元 005.jpg–013.jpg，共 9 张，对应书页 2–10。按[原样板的内容树](admin-parsing/tree-data.js)构造 v4 草稿 147 个节点、5 条原文核对项，v3 为发布版。长列表、运行中版本号和日期等示例因场景而异。生成步骤和请求结果在浏览器内演示。上一批原件样板独立打开，两个样板不共享演示数据。

正式实施需核实以下事项。

1. 用真实回执验证进度来源、同一请求的重复提交、断线重连及计费边界。只有步骤信息时只展示步骤，不推算完成百分比。
2. 写入后重读节点层级、选区坐标、核对人和核对时间，复验多页来源、关联引用、版本并发和删除保护。核对 EP06 的发布条件。
3. 联验真实授权、跨账号与课程隔离、实机触控与系统软键盘。本轮没有连接 K3s、调用模型或修改正式代码。

本批覆盖 A18 的领域提炼恢复入口，模型版本、知识与任务的交互见[第四批 A27–A40、F38–F43](Stage4_Admin_Models.md)。

## 修订记录

| 版本 | 日期 | 说明 |
| --- | --- | --- |
| v0.1 | 2026-12-30 | 完成第三批教材解析逐页设计、异常恢复与三屏对照，提交用户评审。 |
| v0.2 | 2026-12-30 | 用户通过第三批设计，保留正式联验边界。 |
