# M1 阶段 3 · 学生端教材阅读、引用与能力追溯

> **版本**　v0.3<br>
> **文档性质**　第三批 S12–S17 逐页评审与 F06–F08 验证记录<br>
> **状态**　第三批样板 v0.1 已通过用户评审。后续见[第四批](Stage3_Student_Study.md)<br>
> **上游依据与基线**　[专项](README.md) · [页面和流程清单](Inventory.md#student) · [评审规范](Review_Standard.md) · [学生端设计规范](Student_UI_Standard.md) · [学习室](Stage2_Student_Room.md) · [长列表](Student_Long_Lists.md)<br>
> **维护责任**　Codex 维护证据与交互样板，用户评审关键取舍<br>
> **评审记录**　2026-12-30 第三批教材与能力通过用户评审<br>
> **写作规范**　[设计文档规范 v1.1](../../../../top/DeerMind_Design_Document_Standard_v1.1.md)<br>
> **更新日期**　2026-12-30<br>
> **修订说明**　同步跨批整改 C07–C09，原评审结论保留。

**跨页复验稿**　[操作样板 v0.2](student-reading/index.html) · [学生端规范 7.6](Student_UI_Standard.md#cross-student) · [本轮复验](Stage3_Student_Consistency.md)。范围为 C07–C09。下文原版附件用于回查已通过的逐页设计，跨批调整待评审。

---

[三屏前后对照](../../../../../output/playwright/m1-student-reading-v01/index.html) · [完整离线样板](../../../../../output/playwright/m1-student-reading-v01/DeerMind-Student-Reading-v0.1.html) · [样板源页](student-reading/index.html) · [逐页记录意见](index.html#S12)

**最值得先看的是学生圈出一道题后，老师实际收到什么。** 当前实现把选区匹配为一个教材节点。即使只圈出某幅图的一部分，也可能引用整幅图。样板把选中、附到输入框、发送分开，保留学生当时框出的原图范围。只在学生点引用时定位，不跟随教师回复自动翻页。

## 1. 三条建议走查的路径

| 入口 | 动手试一试 | 应当看到 |
| --- | --- | --- |
| [F06 从首页查教材](student-reading/index.html?scene=fromHome) | 点「看教材」进入第 3 页。打开目录，分别试「继续阅读」和第一节卡片。再从第二节的 14 项能力中查看「用乘倒数法计算分数除法」的两个出处 | 继续阅读回第 3 页，点章节从第 2 页起读。查能力不翻页，点出处才去第 2 或第 4 页。返回原卡时保留范围和所选方面。从[档案详情](student-reading/index.html?scene=fromArchive)进入则返回该详情 |
| [F07 圈一处问老师](student-reading/index.html?scene=select) | 在第 8 页选「聪聪一家人的身高」，引用后输入半句话。再选长颈鹿题，先取消更换，再确认。翻到别页发送，在消息中回看 | 选题只高亮，确认引用才改变提问对象。取消保留原引用，更换保留文字。消息可返回当时的那一处。还可用[未交作答](student-reading/index.html?scene=selectionDraft)检查草稿和题卡互不覆盖 |
| [F08 切换到章节空间](student-reading/index.html?scene=spaceChapter) | 顶栏切换至「分数练习 · 章节材料」。查看图表不可用时的数据表，引用这一处再换节，回到引用处。对比[图表正常](student-reading/index.html?scene=chapterChart)和[数据也缺失](student-reading/index.html?scene=chartMissing) | 只能访问这个空间已采用的材料。整节和段落可分别引用。有表就保留原始数据，没有数据不猜数值。回原空间时书页、对话和提问互不混用 |

评审工具条可以切换 52 个场景、调整尺寸、模拟断网和重置。切换场景会重建演示数据。验证连续操作请在同一场景里使用学生界面的按钮和顶部菜单。

## 2. 逐页结论与影响

| 对象 | 问题、影响及现状依据 | 本轮样板处理 |
| --- | --- | --- |
| [S12 教材阅读](index.html#S12) | P2 · [现行阅读器](../../../../../src/m1/clients/src/student/components/BookReader.vue#L136)保存空间、教材版本与页码。单靠页码无法回到长页上的具体位置。[加载](../../../../../src/m1/clients/src/student/components/BookReader.vue#L167)还要校验版本 | 在学习室内保留原页、缩放和相对阅读位置。首末页限制翻页，页码直达，支持整页适配。区分[单页失败](student-reading/index.html?scene=pageError)、[版本不符](student-reading/index.html?scene=versionError)和[旧消息](student-reading/index.html?scene=changed)，不把旧引用指向新书同页 |
| [S13 选区提问](index.html#S13) | P1 · [现行框选](../../../../../src/m1/clients/src/student/components/StudyPage.vue#L124)只保留交叠最大的已采用节点。引用可能比原框更大、落在别的题或覆盖未发引用 | 点题、按名称选题、自由框选都先预览。确认更换、移除、重选、整页引用、发送及回看分别验证。第 8 页下方窄题不扩大覆盖邻题，整页缩小时仍可按题名选。[选区证据](Stage3_Selection_Evidence.md) |
| [S14 教材目录](index.html#S14) | P2 · [当前目录](../../../../../src/m1/clients/src/student/features/book/BookDirectory.vue#L112)把阅读、任务和学习状态放在同一层。章节名称相近，读本节与继续上次阅读容易混淆 | 保留原名、首页缩略图、简介、范围和当前页。读章节、查能力和展开下级各有独立动作。核对[长标题](student-reading/index.html?scene=titleLong)、[无关联](student-reading/index.html?scene=noLinks)、[原页缺失](student-reading/index.html?scene=unavailable)、[分层目录](student-reading/index.html?scene=directoryLong) |
| [S15 教材与能力](index.html#S15) | P2 · 需在阅读途中快速找到本节能力，同时区分目标内外、没有评价和读取失败。[现有分组](../../../../../src/m1/clients/src/student/components/BookReader.vue#L218)涉及同一能力的多个章节 | 目录进入时清除之前的状态筛选。第一单元各节 7、14、6、5 项，按身份和版本合计 30 项。每批 10 张。目标外能力可讲、练和引用，不能进入正式检测。无匹配可清除筛选，读取失败原位重试 |
| [S16 评价方面与出处](index.html#S16) | P2 · [现行详情](../../../../../src/m1/clients/src/student/features/book/BookTaskDetail.vue#L218)展示依据、概率和方法，阅读时容易离开原卡。旧方法记录不能代替当前评价 | 卡片原位选择方面，不展开。只有有效结果提供概率。保持仅在对应方面到期时提醒复测。查看出处后返回原卡，含[后批能力](student-reading/index.html?scene=skillLater)和旋转后的定位。[能力证据](Stage3_Skills_Evidence.md) |
| [S17 已采用章节](index.html#S17) | P2 · [正式学生入口](../../../../../src/m1/clients/src/student/layouts/LearningWorkspace.vue#L1666)传入阅读模式，[引用本节](../../../../../src/m1/clients/src/shared/content/AdoptedChapter.vue#L141)被该模式隐藏。只有一节时加载失败也缺少单独的重试入口 | 有效来源可引用整节或单处。原数据可替代图表。没有材料、缺少出处、读取失败、切节时请求迟到和只读历史分别处理。[章节证据](Stage3_Excerpt_Evidence.md) |

### 自查时纠正的问题

- 第 2 页「方法一」早期选区截掉最右侧结果。已按原图校正右界。对第 2–10 页共 14 处定位同时检查题名、原页和选区。
- 第 2 页下半题是平均分成 3 份。原演示回复只看页码，沿用了上方分成 2 份的解释。已按所选题区分，自由框选时使用中性追问。此处检查的是样板内容与引用一致性，实际模型回复留待联验。
- 长页从目录回来易回到页首。用阅读位置恢复，检查 3 种尺寸恢复时的滚动误差。对同一能力的两个出处分别记录，回卡优先找之前点过的出处按钮。
- 章节没有能力关联时，目录提示和能力筛选需要一致。在第四节无关联样例中，仍可阅读，按第四节筛选时不显示其他节的能力。

## 3. 九项评审检查

| 检查项 | 本次核对 |
| --- | --- |
| R1 页面定位 | 学习室、教材页码、当前章节、能力范围和出处返回对象明确，先看来源再决定回卡或回档案 |
| R2 功能合理性 | 学生只浏览材料时不发消息。整页、题目、局部范围、整节与段落各有使用场景 |
| R3 信息架构 | 短目录直接看，长目录按层浏览。章节能力和目标能力分别计数。学习室保留紧凑操作，档案负责深入查看 |
| R4 操作效率 | 页码直达，点题和按题名选题均可定位。跨章节、长列表返回时保留原筛选与已读范围 |
| R5 视觉设计 | 沿用已确认的字号、对比度、图标、浅蓝选中态、阅读卡片和双面板布局。原页保持宽高比，窄栏允许标题换行 |
| R6 交互一致性 | 先选择再引用，草稿和作答分开，分项操作按已确认范围变化。目录查能力和能力查原页双向可返回 |
| R7 状态完整性 | 第一页、末页、长页、无结果、无评价、旧方法、缺失内容、缺图、数据表不可用、只读、待复测和目标外分别覆盖 |
| R8 容错恢复 | 断网保留未发内容，重连不代发。重试中的旧页或旧章响应不能覆盖新选择。版本不符不展示错版原页 |
| R9 设备可用性 | 电脑鼠标及键盘，平板触控模拟、旋转与键盘占位。检查 44 像素操作区、焦点返回、视口边界与遮挡 |

## 4. 验证结果及边界

[当前组件基线](../../../../../output/playwright/m1-student-reading-v01/before/checks.json)由本地学生端组件构建，用受控接口数据打开，18 个页面与尺寸组合均已取图。两侧使用第一单元教材素材和演示资料。当前入口以阅读页为主，新样板在学习室双面板中阅读。S13 对照进入框选与等待选择两种状态，S17 对照单处引用与章节加图表的设计，重点核对操作路径。

| 离线交互检查 | 电脑 1366 × 768 | 横屏 1024 × 768 | 竖屏 768 × 1024 | 合计 |
| --- | ---: | ---: | ---: | ---: |
| [S12、S14 与 F06](../../../../../output/playwright/m1-student-reading-v01/reading-offline.json) | 64 | 64 | 64 | 192 |
| [S13 与 F07](../../../../../output/playwright/m1-student-reading-v01/selection-offline.json) | 169 | 172 | 172 | 513 |
| [S15、S16](../../../../../output/playwright/m1-student-reading-v01/skills.json) | 33 | 33 | 33 | 99 |
| [S17 与 F08](../../../../../output/playwright/m1-student-reading-v01/excerpt.json) | 55 | 56 | 56 | 167 |
| **合计** | **321** | **325** | **325** | **971** |

以上数量是同一批交互按尺寸重复执行的断言。另有[样板布局](../../../../../output/playwright/m1-student-reading-v01/scan-offline.json)的 52 个场景 × 3 个尺寸，[对照台](../../../../../output/playwright/m1-student-reading-v01/gallery.json)的前后图和场景链接，以及[评审工作台](../../../../../output/playwright/m1-student-reading-v01/bench.json)的 18 组入口与 12 组预览切换。采用本机 Chrome 和模拟触控。正式代码与 K3s 保持原状。

**进入实施时先核实选区如何保存和回放。** 要用真实空间确认学生所看的教材版本、页码和框选范围在提问、教师读取、返回原图和重新打开历史时一致。若内容或版本不可用，需要明确反馈。样板用本地状态演示，未验证接口持久化、后端权限、线上教学效果、实体平板输入与辅助技术。评审意见和是否签收由用户决定。

按原计划，下一批覆盖 S18–S23，核对学习室现场、教师与学生消息、活动返回和复测提醒，联查 F09、F10、F20。

## 修订记录

| 版本 | 日期 | 内容 |
| --- | --- | --- |
| v0.1 | 2026-12-30 | 第三批 6 个学生端页面、3 条主流程、三屏对照与逐项验收。 |
| v0.2 | 2026-12-30 | 第三批通过，转入学习室与复测评审。 |
| v0.3 | 2026-12-30 | 更新跨批样板入口与复验范围，保留原逐页基线。 |
