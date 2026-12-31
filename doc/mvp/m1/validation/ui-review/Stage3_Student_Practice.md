# M1 阶段 3 · 学生端随堂练习与作答

> **版本**　v0.3<br>
> **文档性质**　第五批 S24–S32 逐页评审与 F11–F15 流程验证<br>
> **状态**　第五批已通过，交互样板保留 v0.1<br>
> **上游依据与基线**　[专项](README.md) · [页面和流程](Inventory.md#student) · [评审规范](Review_Standard.md) · [学生端设计规范](Student_UI_Standard.md) · [学习室与复测](Stage3_Student_Study.md) · [正式检测作答](Stage2_Student_Detection.md) · [每日挑战](Stage1_Global_Review.md#daily-challenge)<br>
> **维护责任**　Codex 对照实现、制作样板并核验，用户确认设计<br>
> **评审记录**　2026-12-30 用第一单元受控场景完成三屏走查<br>
> **写作规范**　[设计文档规范 v1.1](../../../../top/DeerMind_Design_Document_Standard_v1.1.md)<br>
> **更新日期**　2026-12-30<br>
> **修订说明**　同步跨批整改 C03、C07–C09、C11，原评审结论保留。

**跨页复验稿**　[操作样板 v0.2](student-practice/index.html) · [学生端规范 7.6](Student_UI_Standard.md#cross-student) · [本轮复验](Stage3_Student_Consistency.md)。范围为 C03、C07–C09、C11。下文原版附件用于回查已通过的逐页设计，跨批调整待评审。

---

[三屏前后对照](../../../../../output/playwright/m1-student-practice-v01/index.html) · [单文件交互样板](../../../../../output/playwright/m1-student-practice-v01/DeerMind-Student-Practice-v0.1.html) · [样板源页](student-practice/index.html) · [现状取证说明](../../../../../output/playwright/m1-student-practice-v01/before/README.md)

## 1. 建议先试这三处

1. [身高题只写了第一问](student-practice/index.html?scene=missing)。点「提交作答」，选择「返回补答」。光标回到爸爸身高一问，妈妈身高 160 厘米还在。填入 `160 × 8/9` 再交，看看小鹿老师怎样指出问题。重置后试「仍然提交」，对照第二问的讲评。
2. [一张照片回答两问](student-practice/index.html?scene=shared)。只从第二问移除照片，检查第一问仍可打开原图，提交时仅提醒第二问。再试[需要看图才能答](student-practice/index.html?scene=needPic)，对照[辅助图未打开](student-practice/index.html?scene=helpPic)。
3. [提交结果未知](student-practice/index.html?scene=uncertain)。第一次核对没查到，第二次确认已收。再看[明确未收到](student-practice/index.html?scene=retry)与[讲评中断](student-practice/index.html?scene=interrupted)，三个场景给学生的下一步各不相同。

对照台左侧取自当前工作树中的正式组件，使用本地受控数据。右侧是本次设计。两侧题目和操作点的差别写在各页说明里。S25、S26、S28–S30 主要比较同类操作，不能据此断定同一道题在两个版本下的判题差异。切换场景、重置或刷新会重建样例。评审栏可切屏、模拟断网和键盘，纯预览隐藏评审工具。

## 2. 逐页结论

| 对象 | 现状、影响与优先级 | 建议设计与复验重点 |
| --- | --- | --- |
| [S24 随堂练习题卡](index.html#S24) | P2　[现有题卡](../../../../../src/m1/clients/src/student/features/conversation/QuestionCard.vue#L91)已有练习标识和整题输入。对照中，学生还要分辨题目是谁发的、回复老师是否会交卷。首页每日挑战是本轮设计新增路径 | [从讲解试一试](student-practice/index.html?scene=request)，引导语和题卡同属小鹿老师的一次发言。每道题写明只练习。聊天草稿和作答分开保留。另查[题卡前后都有发言](student-practice/index.html?scene=talk)、[错题重做](student-practice/index.html?scene=wrong)、[暂时无题](student-practice/index.html?scene=noTask) |
| [S25 判断与选择](index.html#S25) | P2　正式单选和判断重复点已选项会清空，易误触 | [判断](student-practice/index.html?scene=judge)选「错误」仍计已答。单选只能改选，多选可撤销到空。提交后按题面顺序显示原选项 |
| [S26 填空与数学输入](index.html#S26) | P2 条件风险　若一整个分数空被拆成两项，填写计数、漏答、照片范围可能各算一套。尚未在实际题库确认发生 | [零和分数](student-practice/index.html?scene=blank)中 0 算已填。一个完整分数算一项，缺分子或分母就指向实际空格。数学符号插到当前光标处 |
| [S27 解答与混合](index.html#S27) | 保留现有同问多项作答。只看选项会掩盖判断和理由相互矛盾的情况 | [判断加理由](student-practice/index.html?scene=mixed)一问两项，合起来讲评。[连续推导](student-practice/index.html?scene=derivation)保留一问。[长回答](student-practice/index.html?scene=longText)能改末尾、交卷和回看最后一行 |
| [S28 看图与笔迹](index.html#S28) | P2　缺必要图会影响学生能否作答，辅助图失败不应阻断流程 | 放大只读。[图上作答](student-practice/index.html?scene=drawing)按问保存笔迹，取消不覆盖上次保存。无底图时可用白纸。必要图重载后恢复，辅助图失败可继续 |
| [S29 拍照与传图](index.html#S29) | P2　学生看见预览，仍有上传未完成的可能。相机不可用不应丢失现有作答 | [模拟取景](student-practice/index.html?scene=camera)可以重拍、选范围、取消，权限拒绝和无摄像头可传图。上传未完成或失败要说明原因，重试或移除后再提交 |
| [S30 照片范围与查看](index.html#S30) | 保留正式组件的作答项关联。共用照片要能区分移除本问和删除整张 | 预览标出回答范围，其他问可复用。[仅照片作答](student-practice/index.html?scene=photoOnly)也计已填写。交卷后只能查看，不能再改范围 |
| [S31 漏答与提交恢复](index.html#S31) | P2　[已有漏答确认](../../../../../src/m1/clients/src/student/features/conversation/QuestionCard.vue#L125)可保留。[核对并重试原作答](../../../../../src/m1/clients/src/student/features/conversation/QuestionCard.vue#L221)把两种后果写在同一按钮上，学生无法预知是否会再交一次。尚无重复落库的证据 | 全空禁交，漏答先列出缺项，默认回到第一个缺项。核对与重新提交分开，已收到只处理讲评。交卷中、未知或失效时锁定原答 |
| [S32 反馈与解法](index.html#S32) | P2　[现有讲评和解法](../../../../../src/m1/clients/src/student/features/conversation/QuestionCard.vue#L213)在题卡内。隔着几条对话收到反馈时，需明确是哪道题、哪一问 | [讲评单独发出](student-practice/index.html?scene=feedback)，可直接回看原题、展开解法与追问。再练另开空白题卡。未答、没答全、待确认、答错分开写。[已关闭记录](student-practice/index.html?scene=history)只读 |

逐控件依据见[四种题型与混合作答](Stage3_Practice_Items.md)和[配图、笔迹与照片](Stage3_Practice_Media.md)。P2 是本批建议优先处理的体验问题或已注明条件的风险。样板通过不能代替正式实现复验。

## 3. 五条流程与异常分支

| 流程 | 建议走法 | 必须保持的结果 |
| --- | --- | --- |
| F11 练习与讲评 | 从讲解点「我想试一试」并发送。写第一问后发「第二问是求谁的身高？」。交题、追问、再练。另走错题和每日挑战入口 | 发送聊天不交题，提交不代发聊天。原题与讲评分别保留。切页后到达的讲评回到原题，练习不计能力评价 |
| F12 客观与混合 | 判断改选、单选重复点、多选逆序点再取消。分别试选对却说错和选错却说对 | 交卷前只表达选择。交卷后能分清判断与理由，讲评能指出矛盾 |
| F13 数学输入与漏答 | 填 0、2 和 5/12。先漏分母，再试漏分子。补答或留空交卷 | 逐项计数，焦点回实际空位。只填了一半的分数保留已写部分。未答不记错 |
| F14 看图与画线 | 放大、画线、撤销、保存，切另一问，转屏再回看 | 两问原图、笔迹和文字各归各问。缺必要图时允许保留已写内容和重新加载 |
| F15 拍照与共用 | 拍下、重拍、改用本机图片，共用后仅移除第二问。另测超限、上传失败、取消和回看原图失败 | 上传状态与关联范围可见，失败可恢复。另一问已上传的照片仍有效 |

### 每日挑战如何继续

从[首页](student-practice/index.html?scene=daily)可以略过挑战。开始后临时查错题，再点「学习室」回同一道题。通过学习记录恢复之前的讲解，挑战就暂停，当天由「继续挑战」或学习记录接回。挑战在首页只出现一次。试[当天未完成](student-practice/index.html?scene=dailyOpen)，答 `3/14` 会得到提示，交题被接收即完成。当天不再加题，不改能力状态。评审栏点「模拟次日」或打开[昨日记录](student-practice/index.html?scene=yesterday)，旧草稿只读。

### 提交时怎样避免多交一次

| 已知事实 | 保留内容和可用操作 |
| --- | --- |
| [离线但还没交](student-practice/index.html?scene=offline) | 继续填写。重连后学生自己提交 |
| [交卷时断线](student-practice/index.html?scene=disconnect)，或查询暂时失败 | 冻结这一份原答。联网后先查，仍不清楚就再查一次 |
| 明确未收到且可以重试 | 重新提交原答。若[迟到的回执](student-practice/index.html?scene=late)已确认收到，直接跟进讲评 |
| [已收到](student-practice/index.html?scene=pending)或讲评中断 | 只查看进度或继续讲评。只保留一条对应的反馈 |
| [题目已失效](student-practice/index.html?scene=expired) | 只读回看已写原答，不再提供提交和补交 |

## 4. 自查与复验

| 准则 | 本批检查结果 |
| --- | --- |
| R1 页面定位 | 随堂练习保留教学上下文。学生可提问、看材料、交题。正式检测的独占与延后反馈规则继续在 S33–S38 验证 |
| R2 功能合理性 | 练习、重做、挑战都不更新能力状态。每日挑战可略过，已交不因答错而要求加题 |
| R3 信息架构 | 引导语与题卡在同一次教师发言中，讲评另发。小问有编号，作答项靠近各自的问题，整题只有一个提交入口 |
| R4 操作效率 | 补答直接回缺项，共用照片无需重复上传，讲评可跳回原题 |
| R5 视觉设计 | 复用已确认的双面板、教师标识、时间和分数排版。独立消息间距 20 px，小问与输入间距 8–12 px，相邻小问间距 20–24 px。状态带文字 |
| R6 交互一致性 | 鼠标、方向键、触控分别检查选择与改选，聊天和答案不串写。重做与再练保留上一份原答 |
| R7 状态完整性 | 核对 40 种入口场景，包含准备失败、未填、填写中、漏答、提交中、等待讲评、部分作答、待确认和关闭后只读 |
| R8 容错恢复 | 断线后不自动交题。回执未定只查，明确未收才重交，讲评中断只继续处理原答。检查迟到反馈不会把学生拉离当前页 |
| R9 设备可用性 | 三屏检查可见控件尺寸、图片、溢出和滚动，另测转屏与模拟键盘。初查相机底部「取消」宽 32 px，样板补至至少 44 px，三屏复验通过 |

| 离线样板交互断言 | 电脑 1366 × 768 | 平板横屏 1024 × 768 | 平板竖屏 768 × 1024 | 合计 |
| --- | ---: | ---: | ---: | ---: |
| [随堂练习、挑战、提交与讲评](../../../../../output/playwright/m1-student-practice-v01/practice-offline.json) | 89 | 89 | 89 | 267 |
| [四种题型与混合输入](../../../../../output/playwright/m1-student-practice-v01/items.json) | 72 | 74 | 74 | 220 |
| [题图、手写与照片](../../../../../output/playwright/m1-student-practice-v01/media-offline.json) | 89 | 88 | 88 | 265 |
| 合计 | 250 | 251 | 251 | 752 |

以上按脚本断言计数。同一个业务场景包含多条断言，源页复跑不重复计数。另查[布局与图片](../../../../../output/playwright/m1-student-practice-v01/scan-offline.json) 40 × 3 组、[对照台](../../../../../output/playwright/m1-student-practice-v01/gallery.json) 27 组前后图与 120 次场景实开、[专项工作台](../../../../../output/playwright/m1-student-practice-v01/bench.json) 27 处对照及 12 种窗口和预览尺寸组合。三个入口均可从本地文件打开。

终查发现原答区在等待学生发起查询时也写着「正在核对」。已改为「已保留原答 · 暂时只读」，只由下方状态区告知进度。另做[回执文案复验](../../../../../output/playwright/m1-student-practice-v01/receipt.json)，源页和离线版各核对三屏的「再查一次」与「重新提交原答」，共 12 组，不计入上表。

使用本地 Chrome 和 Playwright。复验脚本与记录在[样板输出目录](../../../../../output/playwright/m1-student-practice-v01/)。在此目录运行 `node pack.cjs` 重建单文件，需本地第一单元教材原图。把单文件名依次传给 `practice.cjs`、`items.cjs`、`media.cjs`、`scan.cjs` 可复验离线版，省略文件名验证源页。最后运行 `node gallery.cjs` 和 `node bench.cjs` 核对两个评审入口。

## 5. 正式落地前还要验证什么

- **提交与回执。** 接真实服务验证同一作答只保存一次。分别模拟交卷未送达、服务已收但回执丢失、重新提交前收到旧回执、讲评服务中断。不能仅凭页面文案判断服务端已具备这些能力。
- **同一套作答控件。** [第六批](Stage3_Student_Exam.md)联查正式检测中的 S25–S31。第五批按现有组件采用 JPG、PNG、每张不超过 32 MB、整题至多 6 张。第二阶段检测样板的本地文件限制不同，已在第六批样板中对齐。检测仍保留独立的跳过、中断和讲评时机。
- **设备和真实数据。** 平板使用浏览器模拟触控、视口和转屏。本机图片选择和解码已经验证，相机、上传响应、断线、跨日和教师讲评均用受控样例。需补真机摄像头、系统输入法、刷新与跨设备恢复、真实题库和判题联验。图片或开放作答超出演示范围时保留原答并提示待确认，样板不能用来衡量识别率或判题质量。

第五批设计和交互样板已通过评审，未改正式代码，未部署 K3s。[第六批 S33–S38 正式检测与讲评](Stage3_Student_Exam.md)联查 F16–F19 和第四批的复测返回路径。

## 修订记录

| 版本 | 日期 | 内容 |
| --- | --- | --- |
| v0.1 | 2026-12-30 | 记录第五批九个对象、五条流程、三屏对照与正式联验边界。 |
| v0.2 | 2026-12-30 | 登记第五批评审通过。 |
| v0.3 | 2026-12-30 | 更新跨批样板入口与复验范围，保留原逐页基线。 |
