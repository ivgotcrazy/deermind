# M1 阶段 3 · 学生端错题本

> **版本**　v0.3<br>
> **文档性质**　第七批 S39–S48 逐页评审，覆盖 F21–F27，联查原检测记录与学习室<br>
> **状态**　第七批样板已通过评审，跨批复查单列<br>
> **上游依据与基线**　[专项](README.md) · [清单](Inventory.md#student) · [评审规范](Review_Standard.md) · [学生端设计规范](Student_UI_Standard.md) · [长列表](Student_Long_Lists.md) · [错题本业务设计](../../design/interaction/Mistake_Notebook.md) · [第五批作答](Stage3_Student_Practice.md) · [第六批讲评](Stage3_Student_Exam.md)<br>
> **维护责任**　Codex 复核现状、制作样板和验证，用户确认设计<br>
> **评审记录**　2026-12-30 第七批已通过，见[学生端整体一致性复查](Stage3_Student_Consistency.md)<br>
> **写作规范**　[设计文档规范 v1.1](../../../../top/DeerMind_Design_Document_Standard_v1.1.md)<br>
> **更新日期**　2026-12-30<br>
> **修订说明**　同步跨批整改 C04–C06、C08、C09、C11，原评审结论保留。

**跨页复验稿**　[操作样板 v0.2](student-notebook/index.html) · [学生端规范 7.6](Student_UI_Standard.md#cross-student) · [本轮复验](Stage3_Student_Consistency.md)。范围为 C04–C06、C08、C09、C11。下文原版附件用于回查已通过的逐页设计，跨批调整待评审。

---

[三屏前后对照](../../../../../output/playwright/m1-student-notebook-v01/index.html) · [离线单文件](../../../../../output/playwright/m1-student-notebook-v01/DeerMind-Student-Notebook-v0.1.html) · [交互样板源页](student-notebook/index.html) · [现状取证说明](../../../../../output/playwright/m1-student-notebook-v01/before/README.md)

## 1. 建议先试这四处

1. [从第二批题里返回](student-notebook/index.html?scene=later)。打开原检测记录，点「返回原题」。竖屏再点「错题列表」。看同一道题、来源、关键词和已读位置。进入学习室查看第 2 问的草稿。
2. [核对一张照片里的两道题](student-notebook/index.html?scene=choose)。对照原图，试试只勾选第 2 题，再切到[更正数字](student-notebook/index.html?scene=edit)和[必要图不全](student-notebook/index.html?scene=needsFigure)。观察保存后哪些题要重新确认。
3. [撤回时审核先完成](student-notebook/index.html?scene=firstApproved)。点确认撤回，核对页面最终显示的状态，再查看已收录的原题。对比[撤回回执未到](student-notebook/index.html?scene=unsure)。
4. [只讲第 2 问](student-notebook/index.html?scene=explain)。看清问句，补充「为什么除以 8/9」，进入学习室再返回。比较[重做原题](student-notebook/index.html?scene=redo)和[另练一道](student-notebook/index.html?scene=similar)，看看什么情况下能获得错题攻克。

左图取自现有 Vue 组件，右图是本次设计。两边使用受控数据。列表题量、照片、部分小问的回答与状态不同，比较重点是同一个操作能否看清、完成和返回。样板顶栏可切换场景、屏幕尺寸、键盘和断网。重置或切换场景会恢复示例。

## 2. 逐页评审

| 对象 | 现状与风险 | 建议与核对标准 |
| --- | --- | --- |
| [S39 列表](index.html#S39) | [竖屏现状](../../../../../output/playwright/m1-student-notebook-v01/before/S39-768.png)仍并排放列表与详情。[现有选择器和请求](../../../../../src/m1/clients/src/student/components/StudentMistakes.vue#L135)一次请求 20 条，当前 12 题示例未触发下一批 | 电脑、横屏保留双栏。竖屏点题后整页读题，返回列表定位原卡。每批显示 10 张。示例 27 道，正式检测 19 道、自己记录 13 道，其中 5 道有两个来源。全部按题去重，来源各自包含双来源题 |
| [S40 原题](index.html#S40) | [原检测竖屏](../../../../../output/playwright/m1-student-notebook-v01/before/history-768.png)存在「返回错题本」和「回到当前学习」两个入口。学生从错题详情进来，返回目的地不明确 | 原题仅保留题面、小问、选项、必要图。检测记录只读，内容区仅「返回原题」。自己记录的题不伪造原检测。停用仍能回看和移出，重收后历史保持原题版 |
| [S41 拍照或选图](index.html#S41) | 现有选图已支持取消和替换。小屏预览需要兼顾整张照片与关键数字 | 先检查照片。提供放大、重拍和本地选图。相机拒绝可切换选图。文件过大、上传超时、识别结果未知分别给出恢复入口 |
| [S42 勾选收录](index.html#S42) | 竖屏现状原图约 266 px 宽，勾选框约 21 × 21 px。学生要来回找题与核对位置 | 原图和候选关联定位，提供放大。整题选择和「对照原图」分开，候选操作可触控。只收完整且勾选的原题。待审核、未完成和超范围分开显示 |
| [S43 更正](index.html#S43) | 现有更正保留原结构，版本变化后需辨认哪些题仍可信 | 原位修改题干、问句、数字、选项，保护空位。取消恢复之前的内容。无法确认身份和版本未变的候选一律重新勾选 |
| [S44 框选与补图](index.html#S44) | [现有框选](../../../../../src/m1/clients/src/student/features/mistakes/PhotoRegion.vue#L45)允许极小选区。漏题、选区截断和缺图需要不同处理 | 漏题用框选补识别。单题缺条件先重新框选，必要图缺失时可单独补图。取消不覆盖其他候选。小框提醒仅演示防误触，实际可辨认性仍待实拍联验 |
| [S45 收录进度](index.html#S45) | [现有进度](../../../../../src/m1/clients/src/student/features/mistakes/NotebookReviews.vue)支持列表、刷新、撤回和查看通过的题。查找历史申请时还要逐行判断 | 按状态切换，展开原题。待审只看申请。通过且收录后才能查看错题。审核先完成要读回实际结果，未确认的撤回先查询 |
| [S46 指定讲解](index.html#S46) | 原弹窗按序号选小问，核对内容时被遮住。竖屏选择和确认按钮高度约 36 px | 选择整题或具体小问，选中时直接显示问句。带入必要图和学生追问，教师聚焦所选原问，返回不丢原卡 |
| [S47 重做与照题练](index.html#S47) | 使用同一原题发起两种练习，若不明示来源和结果，学生容易把新题做对当成原题已经攻克 | 重做使用固定原题，照题练默认另出同构题，允许指定题型。练习不更新掌握。只有原题首次完整重做正确才计一次攻克，保留原错题 |
| [S48 移出](index.html#S48) | [原有确认](../../../../../src/m1/clients/src/student/components/StudentMistakes.vue#L484)已说明双来源及历史保留。若回执未到或来源刚变化，需避免误移出 | 明确两种来源一起移出，取消留在原题。遇到新增来源先重新核对。旧反馈不让错题重新出现。后续新错答可按新来源收录 |

以上为 P2 体验改进与既有规则的核对。错误收录、覆盖其他候选、待审提前计入已见、练习改动正式评价、旧回执恢复已移出记录等若在联验中得到证实，按 P1 处理。受控样板不能证明这些问题已经在服务端发生。


## 3. 七条流程及异常分支

| 流程 | 本地起点与操作 | 重点核对 |
| --- | --- | --- |
| F21 上传与收录 | 从[空本](student-notebook/index.html?scene=empty)添加。另试[相机拒绝](student-notebook/index.html?scene=cameraDenied)、[图片过大](student-notebook/index.html?scene=tooLarge)、[上传超时](student-notebook/index.html?scene=uploadTimeout)、[识别进度未知](student-notebook/index.html?scene=recognitionTimeout)、[混合结果](student-notebook/index.html?scene=mixture)和[收录回执未到](student-notebook/index.html?scene=unknownCommit) | 预览、识别、确认分开。确认前不收录。逐项说明新增、已有、待审核与范围外。核对已有回执后再决定是否重试 |
| F22 更正与补图 | [更正](student-notebook/index.html?scene=edit)后改数字、试删[空位](student-notebook/index.html?scene=blanks)，再分别试[整页漏识别](student-notebook/index.html?scene=noMatch)、[补图](student-notebook/index.html?scene=supplement)、[版本变化](student-notebook/index.html?scene=changed)和[过期](student-notebook/index.html?scene=expired) | 键盘或触控框选，过小选区有提示。取消不影响其他题。改过题面不得按旧答案判题，更新后重新勾选 |
| F23 收录进度 | [按状态筛选](student-notebook/index.html?scene=progress)，读原题、取消再确认撤回。另试[无申请](student-notebook/index.html?scene=noProgress)、[读取失败](student-notebook/index.html?scene=progressError)、[刷新获批](student-notebook/index.html?scene=approved)、[撤回时已通过](student-notebook/index.html?scene=firstApproved)与[结果未知](student-notebook/index.html?scene=unsure) | 待审核不计已见。确认收录后才计入。反复刷新只收一份。审核先完成时给出已收录状态和原题去向 |
| F24 回看原检测 | [双来源原题](student-notebook/index.html?scene=detail)、[仅上传带图](student-notebook/index.html?scene=figure)、[停用](student-notebook/index.html?scene=retired)、[重收](student-notebook/index.html?scene=edition)、[记录不可读](student-notebook/index.html?scene=originError) | 查资料不改变学习进度。文字检索覆盖题干、小问和选项，按来源和题型筛选。载入十张后只追加下一批，失败时保留已读卡片。返回核对位置与未交草稿 |
| F25 讲解 | [指定第 2 问](student-notebook/index.html?scene=explain)，试着填写后放弃、保留和发送，进入[讲解](student-notebook/index.html?scene=explainRoom)。另试[忙碌](student-notebook/index.html?scene=studyBusy)和[原题变化](student-notebook/index.html?scene=staleStudy) | 能核对讲解对象和问句，追问可留空。无法核实原题时回原条目。返回仍是原来的筛选位置 |
| F26 重做与另练 | [原题未备好](student-notebook/index.html?scene=redoBlocked)、[重做草稿](student-notebook/index.html?scene=redoReady)、[重做全对](student-notebook/index.html?scene=redoDone)、[指定选择题](student-notebook/index.html?scene=newChoice)、[无匹配](student-notebook/index.html?scene=studyNoMatch) | 不偷换题、题型或教学目标。半个分数和漏问均提示补答。原题和新题分别反馈，不覆盖上次检测或自动移出原题 |
| F27 移出与重收 | 试[两个来源](student-notebook/index.html?scene=remove)、[仅自己记录](student-notebook/index.html?scene=single)、[新增来源](student-notebook/index.html?scene=changedSource)、[已在别处移出](student-notebook/index.html?scene=gone)、[回执未到](student-notebook/index.html?scene=unknownRemoval)。再到[后续答错](student-notebook/index.html?scene=recollect)确认移出，依次点评审栏「旧回执」「新错答」 | 取消不改数据。重新确认只针对最新来源。原申请、检测和评价仍保留，重复旧反馈不重收，新的有效错答只记该次来源 |

## 4. 按九项准则自查

| 准则 | 结论 |
| --- | --- |
| R1 页面定位 | 错题本集中找题、记录、管理和回看。讲解与练习在学习室进行，题目可作为教学材料 |
| R2 功能合理性 | 只收原题。传图无须原答，外部作答不参与评价。讲练、收录和正式评价分开 |
| R3 信息架构 | 列表显示来源、题型与内容摘要。详情读完整题目，历史检测另查。题库核验状态不混入学生的归属审核进度 |
| R4 操作效率 | 来源、题型、关键词可组合，长列表手动追加。只讲第 2 问时直接展示问句，避免学生反复开关弹窗 |
| R5 视觉设计 | 沿用已确认的顶栏、蓝色主操作、卡片边界、数学排版和带文字的状态。低风险操作和移出确认分级 |
| R6 交互一致性 | 复用长列表末尾操作。更正、撤回、移出都能取消。核对原检测和离开讲练均能回到原题 |
| R7 状态完整性 | 空本、无匹配、加载中、读取失败、待确认、已收录、已失效、部分成功和原题不可用分别处理 |
| R8 容错恢复 | 复验发现快速加载下一批时，滚动事件可能晚于重绘。改为在动作发生时读取位置。撤回和移出回执未知先查结果，防止旧确认覆盖新状态 |
| R9 设备可用性 | 电脑与横屏分栏。竖屏列表和详情切换，原图在候选上方，放大与框选使用独立空间。键盘、鼠标、模拟触控与转屏分别核对 |

### 三屏验证

| 验证项目 | 电脑 1366 × 768 | 横屏 1024 × 768 | 竖屏 768 × 1024 |
| --- | ---: | ---: | ---: |
| [场景布局](../../../../../output/playwright/m1-student-notebook-v01/measurements.json) | 58 | 58 | 58 |
| [查找、原记录、进度与移出](../../../../../output/playwright/m1-student-notebook-v01/flows-source.json)及[离线复验](../../../../../output/playwright/m1-student-notebook-v01/flows.json) | 55 | 56 | 56 |
| [上传、勾选、编辑与补图](Stage3_Notebook_Upload.md) | 50 | 51 | 51 |
| [讲解、重做和另练](Stage3_Notebook_Study.md) | 57 | 58 | 57 |

上表记录通过的场景或检查项。后三行分别在源页、离线版执行，每版各计一次。不同脚本会检查同一个交互，不相加作为独立用例数。正式组件的三屏原图与尺寸见[现状检查](../../../../../output/playwright/m1-student-notebook-v01/before/checks.json)。[工作台](../../../../../output/playwright/m1-student-notebook-v01/bench.json)已检查 30 个对象与屏幕组合、12 组预览切换。


### 复验资料

- [源页对离线版](../../../../../output/playwright/m1-student-notebook-v01/parity.json)核对十个对象在三种尺寸的截图，30 组一致。[补充尺寸](../../../../../output/playwright/m1-student-notebook-v01/extra.json)另查 1440 × 900、1280 × 800、960 × 768、912 × 1368、820 × 1180 的 58 个场景，共 290 次容器检查。[模拟键盘](../../../../../output/playwright/m1-student-notebook-v01/keyboard.json)核对查找、更正、讲解、照题练、进度，三屏共 15 组。
- [三屏对照台复验](../../../../../output/playwright/m1-student-notebook-v01/gallery.json)按屏检查原图、样板、放大与还原，打开十个页面和七个流程起点。全部场景逐项核对文件、场景键和设备参数，再通过单文件中的场景选择器切换。
- 本轮使用本机 Chrome 159 和 Playwright。在[验证目录](../../../../../output/playwright/m1-student-notebook-v01/)运行 `node pack.cjs` 嵌入样板资源。分别运行 `node verify.cjs`、`node upload.cjs`、`node upload-scan.cjs`、`node study.cjs` 检查源页。在各条命令末尾加 `DeerMind-Student-Notebook-v0.1.html` 复验离线版。用 `node scan.cjs`、`node extra.cjs`、`node keyboard.cjs`、`node parity.cjs` 和 `node bench.cjs` 核对视口、输入避让、主图一致性及工作台。更新场景后用 `node gallery.cjs --sync` 同步目录，再运行 `node gallery.cjs`。

## 5. 边界与交接

1. **触控复查。** 模拟快速甩动选区后立即点按钮，Chrome 曾收到触摸起止却未派发点击。按正常速度拖动、停稳后抬手再操作，横竖屏均通过。真机应补测快速拖动后的第一次点击、系统手势、软键盘、转屏和相机权限。此次没有使用实体平板。
2. **业务验证。** 样板实际操作本机文件选择、解码、勾选、编辑、滚动与作答。拍照、识别、归属审核、讲解、出题、判题和状态更新使用本地样例。上传自己的照片会改变预览，识别结果仍是预设题。界面只演示当前空间内的变化，切换场景会重置。首页、档案等外部入口使用仓库中的相邻样板，学习室聚焦本批讲练和草稿返回。
3. **正式实施时验证。** 必须核对照片只入原题、版本冲突时保留选项的依据、审核与撤回先后、收录和已见写入、停用与新题版、历史检测定位、移出后的重复回执、个人空间隔离，以及重做攻克去重。服务端仍可分页取 20 条，学生可见的追加步长按 10 张验证。跨端事实与权限留在阶段 5 联查。
4. **阶段进度。** 学生端七批已通过，S01–S48、F01–F27 均有逐页或流程记录。[跨批复查](Stage3_Student_Consistency.md)单独记录新发现与复验要求。未修改正式代码，未部署 K3s。

## 修订记录

| 版本 | 日期 | 内容 |
| --- | --- | --- |
| v0.1 | 2026-12-30 | 记录 S39–S48、F21–F27 逐页评审、三屏样板、验证结果与真机复查项。 |
| v0.2 | 2026-12-30 | 登记第七批评审通过。 |
| v0.3 | 2026-12-30 | 更新跨批样板入口与复验范围，保留原逐页基线。 |
