# M1 阶段 4 第八批 · 学习空间

> **版本**　v0.2<br>
> **文档性质**　管理端逐页评审，覆盖 A63–A68、F53–F54，联查第七批的空间采用版本和学生端的证据显示<br>
> **状态**　第八批设计已通过用户评审。正式实施与联验另行安排<br>
> **上游依据与基线**　[专项规划](README.md) · [管理端规范 v0.16](Admin_UI_Standard.md#spaces-review) · [清单](Inventory.md#admin) · [评审规范](Review_Standard.md) · [第七批](Stage4_Admin_Targets.md) · [现状与复现记录](Stage4_Spaces_Baseline.md)<br>
> **维护责任**　Codex 维护样板、现状证据与验证记录，用户决定设计取舍<br>
> **评审记录**　2026-12-30 第八批学习空间评审通过<br>
> **写作规范**　[设计文档规范 v1.1](../../../../top/DeerMind_Design_Document_Standard_v1.1.md)<br>
> **更新日期**　2026-12-30<br>
> **修订说明**　登记第八批通过，保留原现状证据和复验边界。

## 1. 建议先走两条路径

[逐页对照](../../../../../output/playwright/m1-admin-spaces-v01/index.html#A63-1366)　·　[独立离线样板](../../../../../output/playwright/m1-admin-spaces-v01/DeerMind-Admin-Spaces-v0.1.html)　·　[本地源版](admin-spaces/index.html)　·　[评审工作台](index.html#A63)

1. **[F53　从学习目标查原答](index.html#F53)**。查「陈小禾」，选择账号 math.6101，核对课程 v2 和目标 v3。切换教材章节，再到学习目标点「按知识查看」。从单独评价的任务中定位「用乘倒数法计算分数除法」，打开独立的两条证据，进入 E-87。核对题目 Q-36 v2、作答、用题和判据。再看理解方面的 E-88。同一份答卷，算对不代表解释了为什么。
2. **[F54　从事件反查证据](index.html#F54)**。进入同一空间，切到空间事件，选择「分数除法单元检测」，点筛选，翻至第 2 页。查看第 123 号提交的详情，沿两条引用查看原答。依次返回证据列表、事件详情、原表，核对筛选、页码、原行与焦点。换用浏览器后退试一次。
3. **建议优先试的反例**　[改词未搜索](admin-spaces/index.html?scene=editing) · [计算失败保留旧结果](admin-spaces/index.html?scene=retained) · [结果与版本不符](admin-spaces/index.html?scene=changed) · [已交图片但不可见](admin-spaces/index.html?scene=picture) · [原题缺失](admin-spaces/index.html?scene=noQuestion) · [新事件到达](admin-spaces/index.html?scene=newEvents)。

对照现状使用真实前端组件和本地拦截响应，样板采用独立的合成记录。两边采用相同的第一单元主题和关键作答，事件编号、记录数和滚动位置有差别。先按业务动作和同侧编号核对，不能把两张图的数值差异当成业务回归。现状 171 项为观察数，包含成功复现的问题。

## 2. 逐页结论

| 对象 | 现状问题与影响 | 建议稿与验收操作 |
| --- | --- | --- |
| [A63 学习空间列表](admin-spaces/index.html?scene=list) | 同名学生进详情后身份难辨。前端提示「空间名称」，[查询实现](../../../../../src/m1/server/src/deermind/product/learning/course_spaces.py#L860)实际查空间编号、姓名、账号、教材、目标和「学生 · 目标」组合。新条件请求失败仍可点开旧行，容易看错学生。 | 保留提交搜索，输入中明确结果尚未切换。失败隐藏旧行并保留条件，重试或重置。学生下放账号，目标下并列课程与目标版本。按编号查时补全命中编号。最近学习只反映学生发言或交答，没有记录时写明。试[失败](admin-spaces/index.html?scene=failed)、[长名称](admin-spaces/index.html?scene=long)、[次页返回](admin-spaces/index.html?scene=second)。 |
| [A64 空间教材](admin-spaces/index.html?scene=book) | 管理员看到的版本由空间决定。现状来回切页签会丢掉选中章节，阅读定位要重做。 | 姓名、账号、教材和目标版本固定在三个页签上方。只看已采用的内容，电脑与横屏左选右读，竖屏上选下读。章节切换后可核对教材页码，回到原章节。对照[旧版](admin-spaces/index.html?scene=older)、[数据表降级](admin-spaces/index.html?scene=chart)、[插图失败](admin-spaces/index.html?scene=broken)和[空章节](admin-spaces/index.html?scene=blank)。不增加学生用的引用教学操作。 |
| [A65 目标与掌握结果](admin-spaces/index.html?scene=goal) | 计算已完成不等于已达标。现状拒绝不匹配的刷新结果，但旧的「本次评价已完成」仍可与错误并存。 | 分列目标结果、处理状态和计算时点。同空间同版本才可明确保留上一次，任务层也标为上次。版本不符收起结果，返回重选。按知识定位仅汇总直接考查，单独任务独立列出。区分[未测和依据不足](admin-spaces/index.html?scene=unmeasured)、[资料不全](admin-spaces/index.html?scene=notReady)、[按方法查看](admin-spaces/index.html?scene=methods)。 |
| [A66 评价证据与来源](admin-spaces/index.html?scene=evidence) | 现状缺来源时可无反馈。图像示例只有摘要，不能据此判断没回答。 | 列表保留范围，详情按评价资格、判读、概率变化、当次题面与作答排列。展开判据、用题和引用。区分[未更新](admin-spaces/index.html?scene=ineligible)、[教学估计](admin-spaces/index.html?scene=estimate)、[来源权限失效](admin-spaces/index.html?scene=sourceDenied)。加载更多失败保留已读条目，重试后续。原题缺失不拿新题补齐。 |
| [A67 空间事件](admin-spaces/index.html?scene=events) | 现状回查会丢页码和序号上限。非法编号会同时显示输入错误与无匹配。 | 按发生日期、类型、活动及序号或完整编号筛选。发生日期按北京时间，排序按空间序号。输入中、非法输入保留上次有效条件与行，提交后才换表。按次冻结列表序号上限，主动刷新才纳入新事件。试[活动目录失败](admin-spaces/index.html?scene=directory)、[非法输入](admin-spaces/index.html?scene=invalid)、[无匹配](admin-spaces/index.html?scene=noMatch)。 |
| [A68 事件详情](admin-spaces/index.html?scene=detail) | 两个抽屉叠放，返回可丢原页，目标状态在不同页用词有差异。 | 单个抽屉逐层查看，保留触发点。事件显示序号、发生和记录时间以及对应内容，关联编号按需展开。区分[仅消息](admin-spaces/index.html?scene=message)、[目标变化](admin-spaces/index.html?scene=change)、[掌握状态变化](admin-spaces/index.html?scene=update)、[待确认](admin-spaces/index.html?scene=unconfirmed)。无引用不提供空跳转。 |

## 3. 验收口径与交接

| 优先级 | 需要保留的判断 | 后续正式验收 |
| --- | --- | --- |
| P2 · 身份与版本 | 同名学生的姓名、教材、目标和版本可能都相同。进入空间仍须看见账号。新搜索失败不能在新条件下继续点开旧名单。空间查不到时回列表，不代选同名者。 | 先搜旧条件再改搜，分别模拟失败、交错响应、退出重登与权限失效。核对实际请求、空间编号和学生端正在使用的目标，覆盖 F58、F63。 |
| P2 · 评价状态 | 评价失败、尚未完成、上次可用、目标待确认是不同事实。[版本校验](../../../../../src/m1/clients/src/admin/features/learning/SpaceWorkspace.vue#L251)已经存在，补齐界面失效处理。数据不匹配时收起旧结果，展示恢复入口。 | 对照[目标计算](../../../../../src/m1/server/src/deermind/spaces/evaluation/goal_calculation.py#L161)与[知识汇总](../../../../../src/m1/server/src/deermind/product/learning/knowledge_progress.py#L84)。只显示已启用方面。「保持」按对应方面的复测提示体现。示例中迁移观测 94%，当前估计 87%，提示待复测。综合值如含未测方面的初始估计须注明，不向未测方面填概率。 |
| P2 · 原答与引用 | 以当次出题、提交、判据和引用事件为准。[来源显示](../../../../../src/m1/clients/src/admin/features/learning/EvidenceSource.vue#L53)不能拿空响应推断未答。一个事件可能被多条证据引用，不共用结论。 | 复查 F60、F62 的多小问、跳过、部分作答、题目停用与历史题版。当前[取图接口](../../../../../src/m1/server/src/deermind/entrypoints/api/conversation.py#L336)限定学生本人。样板仅示意提交标记和不可见原因。若后续需要管理员查看原图，须另行确认授权及绑定方式。 |
| P2 · 工作位置 | 章节、已应用条件、序号上限、页码和返回焦点按空间保存。事件回查一层一退，关闭直接回入口。浏览器后退和前进按历史记录恢复。 | 对照[事件查询](../../../../../src/m1/clients/src/admin/features/learning/SpaceEvents.vue#L74)和[位置恢复](../../../../../src/m1/clients/src/admin/features/learning/spaceLocation.ts#L2)，补验插入事件和引用数变化。列表冻结的是事件范围，详情须回读最新获准的引用。 |
| P3 · 文案与可读性 | 「待加强」全程一致。编号格式错误不显示「无匹配」。状态先于技术标识，提交图片不可见时明确指出哪一问。 | 用真实长姓名、教材、活动名、截断的历史标识以及不同字形复查行高和换行。 |

本批均为查阅路径，不新增改分、切换空间采用版、重新判题或向学生发消息的入口。无写入、无放弃草稿或删除确认，未对这些不适用项计通过。发现的现状问题保留至正式实施和联验，样板通过不能关闭正式缺陷。

## 4. 验证记录

[现状记录和截图](Stage4_Spaces_Baseline.md)　·　[前后逐页对照](../../../../../output/playwright/m1-admin-spaces-v01/index.html)　·　[样板场景清单](admin-spaces/sample-data.js)

| 验证项 | 范围与结果 |
| --- | --- |
| R1–R3 定位、职责与信息 | 6 页，2 条主流程。清单与工作台共用编号。以同名空间、原目标版本、证据资格与事件互查识别易混信息。账户、课程、目标、模型的版本或标识分开表达。 |
| R4、R6 操作与一致性 | [源版](../../../../../output/playwright/m1-admin-spaces-v01/actions.json)与[离线版](../../../../../output/playwright/m1-admin-spaces-v01/actions-pack.json)各完成 383 项检查，电脑 127、两种触控尺寸各 128。含筛选、分页、知识定位、证据加载及双向追溯、键盘返回、页面刷新、旋转，分别通过。 |
| R5、R9 布局与设备 | Chrome 159，默认缩放，1366×768、1024×768、768×1024。71 个场景逐屏检查，[源版](../../../../../output/playwright/m1-admin-spaces-v01/pages.json)另加 1200、1199、960、959、820 五种宽度，合计 243 组。[离线版](../../../../../output/playwright/m1-admin-spaces-v01/bundle.json)三屏共 213 组。竖屏调整编号输入宽度后补查[源版](../../../../../output/playwright/m1-admin-spaces-v01/portrait-ops.json)与[离线版](../../../../../output/playwright/m1-admin-spaces-v01/portrait-ops-pack.json)。 |
| R7–R9 异常、恢复与触控 | [56 项补查](../../../../../output/playwright/m1-admin-spaces-v01/edges.json)覆盖表格边距、合成输入事件、非法页码、键盘循环、触控滚动、按钮高度、查询完成、切页后迟到响应、来源权限等。另查[教材原表与来源](../../../../../output/playwright/m1-admin-spaces-v01/materials.json)，切到分数除法（二）核对分数与结果、印刷页和文件页、每页条数及返回章节。 |
| 评审入口 | [工作台](../../../../../output/playwright/m1-admin-spaces-v01/workbench/checked.json)三屏共 18 组对照入口、39 次步骤跳转与 39 次浏览器返回，另查 12 次关联入口。[画册](../../../../../output/playwright/m1-admin-spaces-v01/workbench/gallery.json)覆盖 18 组主图及全部场景链接。 |

**验证边界**　平板使用浏览器触控模拟，未做实体平板、系统输入法和软键盘验证。业务记录和异常由本地样例控制，其他模块只交接入口。未验证真实权限、服务端返回、跨账号隔离、实时学习数据或概率算法。未修改正式代码，未部署 K3s。

第八批已通过。按[原规划](Stage1_Global_Review.md)进入[第九批 AI 模型管理](Stage4_Admin_AI.md)。

## 修订记录

| 版本 | 日期 | 说明 |
| --- | --- | --- |
| v0.1 | 2026-12-30 | 提交学习空间六页、两条流程、现状、交互样板与三屏检查。 |
| v0.2 | 2026-12-30 | 登记用户通过第八批设计评审。 |
