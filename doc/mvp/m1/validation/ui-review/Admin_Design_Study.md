# M1 管理端设计规范研究与取舍建议

> **版本**：v0.3<br>
> **文档性质**：UI 和交互优化专项的阶段 1 研究，供 D3 管理端全局评审与阶段 2 管理端样板设计使用<br>
> **状态**：调研完成。已确认的取舍见[管理端设计规范](Admin_UI_Standard.md)，研究仅供管理端使用<br>
> **上游依据与基线**：[专项](README.md) · [已确认的侧栏与入口](Stage1_Global_Review.md#admin-navigation) · [现状核查](Stage1_Global_Review.md#admin-consistency) · [评审清单](Inventory.md#admin) · [客户端设计](../../engineering/modules/Client_Design.md#L23) · 当前工作树，未冻结<br>
> **维护责任**：Codex 核对官方资料和项目证据，用户决定产品取舍<br>
> **评审记录**：2026-12-28 明确两端分别设计，既有研究证据保留<br>
> **写作规范**：[设计文档规范 v1.1](../../../../top/DeerMind_Design_Document_Standard_v1.1.md)<br>
> **更新日期**：2026-12-30<br>
> **修订说明**：同步已确认的表格外沿与首列内容对齐规则，保留原调研证据。

---

[三套体系怎么选](#choices) · [题库的两个实证](#evidence) · [界面与操作建议](#rules) · [页面如何归类](#patterns) · [先验证什么](#checks)

<a id="choices"></a>

## 1. 三套体系怎么选

建议保留 DeerMind 的浅色界面、品牌蓝和 Element Plus。**中文后台页面如何组织，优先参考 Ant Design。密集数据、异常状态和连续审核，优先参考 Carbon。组件如何实现，沿用 Element Plus。** 三者冲突时，先守住业务后果和已经确认的操作，再用同一组真实任务比较可读性、误操作和返回成本。

| 官方资料中最有用的部分 | DeerMind 如何取舍 |
| --- | --- |
| Ant Design 按查找、比较、录入等任务给出不同模板。复杂表单可按相关性分组，有前后顺序的可分步。[列表页](https://ant.design/docs/spec/research-list-cn/) · [表单页](https://ant.design/docs/spec/research-form-cn/) | 让领域、目标、空间共享列表结构。发布目标沿用三步。教材原页与内容树需要对照，保留双栏。无需换组件库或增设后台首页。 |
| Carbon 将表格的工具栏、表头、行、分页和行操作一起设计，区分即时筛选与集中应用。[数据表格](https://www.carbondesignsystem.com/building-blocks/core/components/data-table/guidelines) · [筛选](https://www.carbondesignsystem.com/building-blocks/core/patterns/filtering) | 用这套分工减少管理员逐页学习的成本。保留中文动作、统一分页和逐题审阅。批量勾选与批量通过会改变审核责任，本轮不引入。 |
| Element Plus 提供一致性、反馈、效率和可控性原则，支持通过变量定制主题。[设计原则](https://element-plus.org/zh-CN/guide/design.html) · [主题](https://element-plus.org/zh-CN/guide/theming.html) | 复用[锁定的 2.14.8](../../../../../src/m1/clients/package.json#L22)、[主题](../../../../../src/m1/clients/src/admin/admin-theme.css#L1)和[分页表格](../../../../../src/m1/clients/src/admin/features/PagedTable.vue#L14)。默认颜色、弹窗关闭和分页选项仍需通过业务验收。 |

**为什么不完整套用其中一家？** 例如 Ant 按操作区限制主按钮，Carbon 默认希望整页只有一个主按钮，并对表格、向导另给位置建议。[Ant 按钮](https://ant.design/docs/spec/buttons-cn/) · [Carbon 按钮](https://www.carbondesignsystem.com/building-blocks/core/components/button/guidelines) 对 DeerMind，教材解析的翻页、缩放、节点定位应始终可用，但不必和「保存并完成核对」同时以实心蓝色争夺注意。建议每个当前任务最多一个强调动作，纯浏览允许没有，打开确认层后强调点随之转移。

<a id="evidence"></a>

## 2. 两个可以复核的题库问题

下列证据来自阶段 1 留存的 [1366×768 题库](../../../../../output/playwright/m1-ui1/08-bank.png)、[768×1024 题库](../../../../../output/playwright/m1-ui1/18-bank-port.png)和当前工作树。没有重跑 K3s 或进行用户访谈，样本不代表全站通过率。

### 2.1 状态文字偏淡

题库将待核验映射到警告色、已核验映射到成功色，行内使用浅底小号标签。见[状态映射](../../../../../src/m1/clients/src/admin/features/materials/CourseItemBank.vue#L50)、[渲染位置](../../../../../src/m1/clients/src/admin/features/materials/CourseItemBank.vue#L634)和 [Element Plus 标签](https://element-plus.org/en-US/component/tag.html)。本次核对了本机安装版的默认样式及截图中两组前景和背景像素。两组普通文字均低于 WCAG 2.2 AA 的 4.5∶1 参考下限。[W3C 文字对比度](https://www.w3.org/WAI/WCAG22/Understanding/contrast-minimum.html)

**图 1　A45 题库状态标签的文字对比度**　左列复现样本配色，右列仅加深前景，便于隔离颜色的影响。

![待核验从 2.04∶1 提高到 6.38∶1，已核验从 2.08∶1 提高到 7.58∶1](admin-status-contrast.svg)

警告底色为 `#FDF6EC`，成功底色为 `#F0F9EB`。按相对亮度计算，两项候选值均留有余量，成功文字可沿用[现有深绿](../../../../../src/m1/clients/src/admin/admin-theme.css#L15)。图中的标签已放大。样板仍须按实际字号检查普通、悬停、选中等状态，以及待完善、已停用等其他标签。只靠颜色区分状态仍不合格。

### 2.2 竖屏无法同时看清题目、状态与操作

[题库列定义](../../../../../src/m1/clients/src/admin/features/materials/CourseItemBank.vue#L580)的七列按最小宽度或固定宽度相加为 **192 + 88 + 124 + 96 + 92 + 94 + 106 = 792 px**，已超出竖屏整页宽度，还没扣除页边距。右侧固定操作列能保障按钮可见，但在当前宽度下，状态列仍在初始视野之外。[Element Plus 固定列](https://element-plus.org/zh-CN/component/table.html)

建议把题名、状态、主要操作列为不可丢失的信息，题型、章节、来源和页码按空间转到副行或可展开详情。优先按表格实际可用宽度做取舍。验收时管理员无需横向滚动，便能判断这一行该「查看」「核验」还是「完善」，且仍能找到教材页码。缩小全表字号无法解决列的优先级问题。

<a id="rules"></a>

## 3. 建议写入规范的共用规则

本节的具体数值、位置及流程属于 DeerMind 候选设计。链接指向取舍依据。已确认的全局菜单和创建学习目标入口继续按 [D3 决定](Stage1_Global_Review.md#admin-menu-groups)执行。

### 3.1 让同一层级的信息从同一位置开始

Ant 的左右布局允许导航与工作区采用不同的伸缩方式，字体按作用区分。Carbon 为高频工作提供紧凑的文字层级，用间距表达关联。[Ant 布局](https://ant.design/docs/spec/layout-cn/) · [Ant 字体](https://ant.design/docs/spec/font-cn/) · [Carbon 排版](https://www.carbondesignsystem.com/building-blocks/foundations/typography/overview) · [Carbon 间距](https://www.carbondesignsystem.com/building-blocks/foundations/spacing/overview)

| 样板起点 | 建议 | 何时允许不同 |
| --- | --- | --- |
| 页面结构 | 沿用 60 px 顶栏。筛选、表格、分页共用内容边界。列表放在同一白底区域，工具栏与数据区以细线分隔。筛选与表格外沿对齐，第一列表头与行内首项对齐，详见[表格规范](Admin_UI_Standard.md#table-spacing) | 双栏各自有独立滚动和操作，可分成两块。不同权限或保存范围需视觉区分时才另分组 |
| 间距 | 先试 4 px 标签与说明、8 px 同组动作、12 px 筛选项、16 px 区内留白、24 px 桌面页边距。窄屏外边距先收至 16 px | 不强制每个控件尺寸都为 8 的倍数。保留[现有表格正文上下内边距 10 px](../../../../../src/m1/clients/src/admin/admin-theme.css#L221)，用真实题名和公式校正 |
| 文字 | 先试 20 px 对象标题、16 px 分区标题、14 px 正文与操作、13 px 补充信息。正文和链接用字重、颜色区分，状态有文字 | 原文、上下分数、图片标注及教师说明优先保证可读。允许多行与行高增长。状态、短操作不拆字，长名称可折行并能查看全文 |
| 颜色与层次 | 蓝色用于当前选中、可点击链接和主要动作。只读信息保持中性。状态按含义配文字和底色。危险色用于执行有损操作或需纠正的错误 | 待审核只说明仍要处理。正常待办、未评价、空列表使用中性提示。行内低频删除可收进「更多」 |

### 3.2 导航说明归属，返回恢复工作位置

Ant 建议减少重复导航，Carbon 区分层级路径和实际访问路径。[Ant 导航](https://ant.design/docs/spec/navigation-cn/) · [Carbon 面包屑](https://www.carbondesignsystem.com/building-blocks/core/components/breadcrumb/guidelines)

- **顶栏回答“我在哪里”。** 一级页只写当前名称。课程页示例为「领域管理 / 小学数学 / 分数除法 / 课程题库」。正文不重复菜单名。版本影响工作对象时，版本选择和状态留在对象旁。窄屏先折叠中间层级，保留课程和当前页。
- **面包屑回上级，返回回来源。** 从已发布模型创建目标后，顶栏按「学习目标 / 创建学习目标」定位，正文可核对已带入的课程和版本。「返回领域模型」回发起版本。直接从目标列表进入则回原筛选和页码。未保存内容先走退出判断。
- **原位置失效有去处。** 已处理的题离开待核验列表后，返回仍保留条件，优先定位邻近有效行。最后一页变空则退至有效页。有权限变化时重新校验，不能恢复不可见对象。跨模块后退和刷新需分别验证，见 [G06、G07](Stage1_Global_Review.md#walk)。

### 3.3 列表按相同习惯操作

[Ant 数据展示](https://ant.design/docs/spec/data-display-cn/)以信息重要性、频率和关联度决定顺序。[Carbon 表格](https://www.carbondesignsystem.com/building-blocks/core/components/data-table/guidelines)区分整表和行操作。Carbon 允许分页按需选择，DeerMind 已明确所有表格要有分页能力。

| 场景 | 建议与验证要点 |
| --- | --- |
| 筛选与新建 | 筛选在左，操作在右，先给主操作留空间。同宽的[领域管理](../../../../../output/playwright/m1-ui1/07-domain.png)与[学习目标](../../../../../output/playwright/m1-ui1/10-target.png)做对照。字段先弹性缩放，确需换行时把有关联的筛选成组换行。避免只剩一个按钮占一整行 |
| 即时或提交搜索 | [学习目标本地筛选](../../../../../src/m1/clients/src/admin/features/learning/TargetWorkspace.vue#L203)即时生效。[学习空间远程搜索](../../../../../src/m1/clients/src/admin/features/learning/SpaceWorkspace.vue#L116)用「搜索」或回车提交。改词未提交时标明结果仍对应的已用条件，清空恢复默认，输入中文时不误提交。条件改变从第一页开始，单纯返回保留原页。[Carbon 筛选](https://www.carbondesignsystem.com/building-blocks/core/patterns/filtering) |
| 题库状态选择 | Ant 允许按业务状态组织页签，Carbon 建议将同一批数据的过滤视作切换条件。[Ant 导航](https://ant.design/docs/spec/navigation-cn/) · [Carbon 页签](https://www.carbondesignsystem.com/building-blocks/core/components/tabs/guidelines) 沿用已有[状态快捷按钮](../../../../../src/m1/clients/src/admin/features/materials/CourseItemBank.vue#L495)和[下拉框](../../../../../src/m1/clients/src/admin/features/materials/CourseItemBank.vue#L548)共用一个值，窄屏优先收起重复显示。重置两处同步，状态计数始终基于相同的其他筛选条件 |
| 分页与行操作 | 分页紧接表尾，统一总数、[每页 10、20、50、100 条](../../../../../src/m1/clients/src/admin/features/tablePage.ts#L4)、翻页和跳页。只有页大小共享。单行高频动作直接显示文字，次要动作进「更多」，触控也能打开。[Element Plus 分页](https://element-plus.org/zh-CN/component/pagination.html) |
| 配置表的冲突 | [模型分配步骤表](../../../../../src/m1/clients/src/admin/features/models/ModelWorkspace.vue#L251)需要跨行比较。按现有要求补分页时，跨页暂存不丢，「检查更改」展示全部受影响项。先验证切页成本，不预设免分页例外 |
| 空白与异常 | 首次空给创建入口，有筛选无结果给重置，缺少前提给处理路径，读取失败给重试。保留筛选和列表位置，数据区显示对应说明，零条不提供可操作的翻页按钮。空审核队列不引导创建申请。[Carbon 空状态](https://www.carbondesignsystem.com/building-blocks/core/patterns/empty-states) |

### 3.4 编辑、审核、发布分别说明后果

**选择容器先看要对照什么。** 创建课程只填名称和备注，短弹窗能保留列表。学习空间查证据，抽屉关闭后回原条目。创建目标存在明确先后关系，沿用[选择课程、达标要求、检查与发布](../../../../../src/m1/clients/src/admin/features/learning/TargetWorkspace.vue#L40)。教材解析需要同时看原页和内容树，不能套用逐步向导。[Ant 表单页](https://ant.design/docs/spec/research-form-cn/) · [Carbon 对话框](https://www.carbondesignsystem.com/building-blocks/core/patterns/dialogs) · [Element Plus 抽屉](https://element-plus.org/zh-CN/component/drawer.html)

**审核先给证据，再给决定。** Carbon 提醒高频重复工作会放大弹窗反复开关的成本。建议保留题库内的归属审核入口，在同一处理区域切换队列与详情。宽屏并排看，窄屏返回保留队列。已处理后明确回执，提供「下一条」，不自动代做下一次裁决。先用两条真实申请验证，不强制重做现有容器。下列三类入口可以共用版式，动作和结果必须分开。

| 管理员在判断什么 | 提交前首先看什么 | 提交后要能核对什么 |
| --- | --- | --- |
| A54–A55 课程归属 | 当前课程、外部原题与申请依据。驳回意见学生可见，驳回须有原因 | [通过并收录](../../../../../src/m1/clients/src/admin/features/materials/ScopeReviews.vue#L223)只说明课程接收，题目质量另行核验 |
| A46–A53 题目质量 | 题干、小问、配图、答案和学生预览。缺项直达对应位置 | 核对本题当前版本与核验状态，能否供选仍看实际资格 |
| A41–A44 基准题 | 模型版本、任务要求、对应基准题与复核意见 | 对应任务的基准题准备状态。题库已核验不能替代基准题逐张确认 |

**一件操作有多个出口时，后果要相同。** [Element Plus 对话框](https://element-plus.org/zh-CN/component/dialog.html)提醒底部自定义按钮要单独接入关闭逻辑。当前[题目编辑](../../../../../src/m1/clients/src/admin/features/materials/BankItemEditor.vue#L198)已有放弃修改确认与保存中保护，[课程编辑](../../../../../src/m1/clients/src/admin/features/domain/CourseCatalogPanel.vue#L169)的取消按钮直接关闭。后者存在请求已发出、用户却以为取消的风险，未实测数据丢失。

- 无改动直接离开。存在未保存修改时，取消、关闭、Esc、遮罩、切换菜单及站内后退用同一判断。已可靠保存的草稿不反复确认。校验失败保留输入，定位首个错误。滚动和键盘焦点分别核对。[Element Plus 表单](https://element-plus.org/zh-CN/component/form.html)
- 请求进行中不重复提交，不让「关闭」暗示撤回已发请求。长任务如解析显示实际阶段及回查入口。无可靠进度数据时不虚构百分比。发布结果未知时沿用[查询本次结果和原请求重试](../../../../../src/m1/clients/src/admin/features/learning/CourseApplication.vue#L299)。AI 模型分配区分[暂存、检查和确认生效](../../../../../src/m1/clients/src/admin/features/models/ModelWorkspace.vue#L428)，保存供应商不表示分配已生效。
- 筛选已更新无需再弹成功消息。需要处理的错误留在对应位置，说明失败对象与下一步。删除确认点名对象和影响，默认焦点落在安全动作。[Ant 反馈](https://ant.design/docs/spec/feedback-cn/) · [Carbon 通知](https://www.carbondesignsystem.com/building-blocks/core/components/notification/guidelines) · [Carbon 模态焦点](https://www.carbondesignsystem.com/building-blocks/core/components/modal/accessibility)
- 遮罩层打开时键盘不能操作背景，关闭后焦点回到触发控件或有效的相邻行。复用[证据详情返回原条目](../../../../../src/m1/clients/src/admin/features/learning/EvidenceDrawer.vue#L222)的做法。常驻侧栏和并排工作区允许正常切换焦点，见 [G08](Stage1_Global_Review.md#walk)。[W3C 模态对话框](https://www.w3.org/WAI/ARIA/apg/patterns/dialog-modal/)

<a id="patterns"></a>

## 4. 用四类页面和共用交互覆盖管理端

先选页面结构，再决定是否需要弹窗、抽屉、步骤条或确认操作。四类结构供设计选用，不要求开发四套新框架。以下按主要工作分配[清单](Inventory.md#admin)的 78 个对象，每个对象列一次。详情含有子表格时继续沿用列表规则。

| 主要工作 | 对象 | 桌面布局与窄屏取舍 |
| --- | --- | --- |
| 查找与比较 | A04、A07、A12、A16、A27、A45、A56、A63、A74–A75 | 上方条件和操作，中间结果，下方分页。窄屏先收次要列，筛选可收起但显示生效条件 |
| 对照与追溯 | A14、A19–A24、A29–A36、A38–A40、A64–A68 | 主对象和相关材料相邻。[教材解析](../../../../../output/playwright/m1-ui1/27-parse.png)保留原图与树的联动。窄屏先收侧栏，仍不足时切换原图和节点，保持页码、选区和选中项。先验证现有分栏，再决定是否需要[可调面板](https://element-plus.org/zh-CN/component/splitter.html) |
| 审核与裁决 | A41–A44、A46–A49、A53–A55 | 队列定位对象，详情靠近证据，操作紧跟当前决定。窄屏一次读一条，返回定位到来源。学生预览保留学生端渲染 |
| 编辑与生效 | A05、A08、A11、A13、A17、A28、A50–A52、A57–A61、A69–A73、A76–A78 | 简短输入放弹窗，长编辑按业务分区，按顺序完成的任务用步骤条。窄屏字段纵向排列，底部动作不得盖住正在编辑的字段 |
| 跨页面共用 | A01–A03、A06、A09–A10、A15、A18、A25–A26、A37、A62 | 登录保持独立。导航、分页、进度反馈、删除和版本确认按共用规则检查，不单独衍生页面模板 |

<a id="checks"></a>

## 5. 优先级和验证办法

**先解决会让人看错对象、看错结果、丢失工作的问题。** 顺序是本次研究建议，沿用现有阶段与[评审准则](Review_Standard.md#L30)，不新增业务上线条件。

| 次序 | 用哪些现有流程验证 | 一次可复现的通过条件 |
| --- | --- | --- |
| 先定全局行为 | F28、F47、F51、F57、F63 | 题库筛选后切目标再返回，原课程、条件和页码可辨。打开窄屏菜单按 Tab 和 Enter 不改变背景。目标、课程、模型配置在未保存、保存中和失败时逐个试退出 |
| 以 A45 验证列表 | F47–F50，交叉看 A04、A56、A63、A69 | 在三种尺寸辨认首行名称、状态和动作。用长题名、含图题、零结果、末页移除和跨页暂存检查列、分页与回位。两种搜索都能确认条件并恢复全部 |
| 以 A19 验证对照 | F34–F35、F39 | 第一单元从内容树定位原图，放大、切换面板、返回，仍能指出同一页和节点。区分解析进度与内容版本，已发布只读，编辑另用草稿 |
| 以 A55 验证决定 | F61，交叉看 F44、F49、F52、F56 | 隔离样本分别通过与驳回，确认可见意见、队列变化和收录后仍待质量核验。发布结果未知先查询。模型暂存与已生效可辨 |
| 再统一视觉和维护 | 全部样板与后续逐页评审 | 在 1366×768、1024×768、768×1024 下对照对齐、长文本、公式、状态对比度、键盘与触控。自动查菜单、路径、焦点、回位及颜色。人工查证据是否充分、结果文案是否与实际后果一致 |

**控制成本。** 先用现有三个管理端样板验证。目标向导、学习空间和 AI 模型配置用关键状态交叉检查，避免每种组合都制作独立样板。暂不引入第二套组件库、可配置密度、全局工作台或新通知中心。实施时更新[仍引用旧菜单的检查](../../../../../src/m1/tests/browser/admin/consistency.cjs#L22)，现阶段保留原脚本。

**证据边界。** 官方资料支持具体设计方法，未证明 DeerMind 用户偏好或效率提升。此次检查包含本地代码与历史截图对读、图 1 的 Chrome 159 渲染及色值复算、清单编号和链接检查。没有用历史截图认定新规则通过，尚待产品评审、样板验证和真实使用反馈。

## 修订记录

| 版本 | 日期 | 修改 |
| --- | --- | --- |
| v0.1 | 2026-12-27 | 初稿，记录三套官方规范的取舍、题库实证、页面归类和样板验证建议。 |
| v0.2 | 2026-12-28 | 取消跨端共用交互规则后，明确本研究供管理端使用。 |
| v0.3 | 2026-12-30 | 更新管理端页面结构建议，区分表格外沿与首列内距。 |
