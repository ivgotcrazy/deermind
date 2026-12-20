# M1 设计与当前实现差异

> **版本**：v0.2<br>
> **文档性质**：按业务影响排列的独立差异清单<br>
> **状态**：文档与仓库静态核对完成，待评审<br>
> **上游依据与基线**：决定登记 §140、M1 规格、2026-12-11 工作区及第一单元既有证据<br>
> **维护责任**：Codex 维护本批对照结果，产品取舍由用户确认<br>
> **评审记录**：本批尚未进行用户评审<br>
> **写作规范**：[设计文档规范 v1.1](../../../top/DeerMind_Design_Document_Standard_v1.1.md)<br>
> **更新日期**：2026-12-20<br>
> **修订说明**：同步设计文档路径，保留原验证范围、版本及结论。<br>

本清单回答**现在按设计使用，在哪一步会遇到不同结果**。依据为当前工作区源码、生成的 HTTP 契约及[第一单元走查记录](../../../../src/m1/deploy/environments/local-wsl/evidence/task-assessment/course-bank-rebuild.md)。行号定位本次阅读的版本。列出的复验步骤用于后续验证，本次没有部署、操作集群或修改代码。

| 分类 | 编号 | 决策意义 |
| --- | --- | --- |
| 行为或契约偏差 | G01–G04 | 影响管理员判断、学生提问或严格客户端。建议下一轮先处理 |
| 能力只实现了一部分 | G05–G08 | 文字单问试点仍可继续。扩展到图题、组合小问、完整复测和真实学生前需分别验收 |
| 兼容与验证边界 | §3–4 | 说明旧字段为何存在，哪些目标还缺验证数据。单独记录，避免重复计缺陷 |

## 1. 行为或契约偏差

### G01 生成题的登记时间被解释成学生已经使用

- **设计**　[交互 §1.4](../design/interaction/Interaction_Design.md#14-课程题库核验与修订)要求分开记录当次采纳、实际出示和提交。在组好题单、尚未开始时，管理员只能确定该题已登记。
- **现状**　[供题提交 L489–528](../../../../src/m1/server/src/deermind/spaces/domain/supply_generation.py)将题目与待核验记录一同保存。[题目详情 L565–574](../../../../src/m1/clients/src/admin/features/materials/CourseItemBank.vue)根据生成来源、版本及草稿状态显示「本题已用于生成时的学习活动」，未检查题卡出示或提交事件。该提示不足以证明学生已经看过题。
- **影响与复验**　保留一份尚未确认的检测题单。同一题在确认前、已展示未作答、已提交三种情况下分别核对。无出示依据时只显示「已为本次活动生成，核验后可再次选用」，实际使用情况由活动记录证明。待核验入库时点无需后移。

### G02 新教材阅读器没有把学生明确指向的当前页带入提问

- **设计**　[PRD §4.1](../PRD.md#41-选用课程与阅读教材m1-r10)规定，学生明确说“讲讲这一页”时随请求固定当时的教材、章节和页码。仅翻页不自动引用。
- **现状**　[教材阅读器 L372、459–460](../../../../src/m1/clients/src/student/components/BookReader.vue)只在旧阅读器插槽接入材料引用。新任务入口在[学习工作区 L603–613、812–818、1163–1180](../../../../src/m1/clients/src/student/layouts/LearningWorkspace.vue)预填任务名称。发送时只从已有引用构造 `explicit_refs`，普通消息未携带新阅读器的可见页。仅凭对话可能猜中，无法保证定位到正确页。
- **影响与复验**　分别停在印刷第 4 页和第 7 页发送相同请求，对照请求引用及回复。翻页后旧消息仍指原页，阅读器收起时遇到不明确指代先澄清。无需恢复已取消的引用下拉框。

### G03 管理员回看证据时不能直接核对当时采用的判据正文

- **设计**　[内容规格 §4.22](../design/Content_and_Model_Reference.md#422-evaluation处理留痕与只读证据投影)要求能按授权追到当时判据，区分为何选题和为何判定。
- **现状**　[证据抽屉 L272–326](../../../../src/m1/clients/src/admin/features/learning/EvidenceDrawer.vue)已有选题理由、覆盖引用、判定理由、概率变化及原答。[空间事件 L315–317](../../../../src/m1/clients/src/admin/features/learning/SpaceEvents.vue)展示 Claim 编号和修订号。该路径没有完整判据正文或直达该修订的入口，需人工另查标准。缺口在查阅过程，不能由此推断证据没有存版本。
- **影响与复验**　在同一任务存在多套标准时，从一次历史作答打开评价依据，核对指定方面的原判据和原答，确保不会打开后来改过的标准。学生侧仍只公开适合回看的反馈。

### G04 评价依据接口可能省略契约要求出现的字段

- **设计**　[评价 API](../engineering/contracts/Evaluation_API.md)及[仓库 OpenAPI](../../../../src/m1/contracts/generated/http/openapi.json)需让消费者区分缺键和允许为空。`EvidenceSummary.required` 包含 `method_id` 与 `method_version`。
- **现状**　[响应定义 L246–252](../../../../src/m1/server/src/deermind/spaces/evaluation/public.py)将两键定义为必需、值可为空。任务级证据无方法，[依据查询 L118–124](../../../../src/m1/server/src/deermind/entrypoints/api/evaluation.py)配置 `response_model_exclude_none=True`，序列化时会省略空值。依赖必需键的客户端存在解码风险。本次为静态推演，没有观察到线上崩溃。
- **影响与复验**　分别用新任务证据、旧方法证据及未决结论请求 `GET /api/m1/evaluation/spaces/{scope_id}/basis`。将实际 HTTP 响应按发布的 Schema 严格校验，覆盖嵌套字段。兼容字段应统一选择“必有键、允许空值”或“允许省略”并同步生成类型。

## 2. 已有部分实现的设计要求

### G05 能保存多个小问，不能按需联合选用多个作答单元

[内容规格 §4.8](../design/Content_and_Model_Reference.md#48-同一道题的若干小问)允许一道题内多个相依小问形成一次完整提交。当前[检索候选 L161–208](../../../../src/m1/server/src/deermind/spaces/domain/bank_queries.py)逐单元返回，[固化题面 L469–486](../../../../src/m1/server/src/deermind/spaces/domain/supply_generation.py)每次取一个 `unit_key`。若共同题干和一个整题单元已包含所有要求，可以整体发出。分别存为两个单元时，缺少按选择范围合并呈现、联合回答和整体核对的路径。

**复验 V-T06**　用共用条件下的两个小问，分别试单选、后问依赖前问、两问联合提交。无法完整出示时拒用该组合，不能把两道题的部分证据拼成一个观测。

### G06 教材原图可核对，学生题卡尚不能承载必需图示与画图作答

[PRD §3.7](../PRD.md#37-准备题目和参考m1-r07)和[内容规格 §4.12](../design/Content_and_Model_Reference.md#412-同一任务的不同解法)要求题面材料及作答渠道足以表达完成要求。[可呈现判断 L86–102](../../../../src/m1/server/src/deermind/spaces/domain/item_bank/public.py)及[选题过滤 L184–188](../../../../src/m1/server/src/deermind/spaces/domain/bank_queries.py)跳过依赖原图的单元。[学生题卡 L38–50](../../../../src/m1/clients/src/student/features/conversation/QuestionCard.vue)支持文本输入，未提供绘图或上传作答。讲解中的富文本图形和管理端预览不能代替答题底图。

**复验 V-T06**　分别检查纯装饰图、图中给出必要条件、学生必须在底图涂色三种题。当前拒用材料不全的题是正确保护。后续支持图题时要验证学生实际所见、所交和证据回放一致，不能只放开筛选。

### G07 当前复测卡尚不能履行通用主动任务的跨端承诺

[PRD §4.6](../PRD.md#46-系统主动安排任务m1-r15)规划按自然日暂缓、明确拒绝和依据失效复核。当前[空间查询 L102–132](../../../../src/m1/server/src/deermind/product/learning/course_spaces.py)按到期方面选出一项，生成稳定请求编号。[复测提示 L152–172、962–984](../../../../src/m1/clients/src/student/layouts/LearningWorkspace.vue)提供开始和「明天再说」，在当前浏览器保存 24 小时，没有跨设备的暂缓或拒绝记录。不能把这条路径视为 E06 全部完成。

**复验 V-T13**　当晚 23 点暂缓，次日早上进入同一空间，再换浏览器进入。分别验证自然日、同一依据不重复、明确拒绝、观察更新后旧提醒失效。提示本身不改分，真正接受后仍需确认题单。

### G08 当前受控开户仅支持合成学生

[PRD §3.1](../PRD.md#31-初次启动与试用账号m1-r01)描述真实试用前的身份、监护、告知和学生本人确认。[开户校验 L209–216](../../../../src/m1/server/src/deermind/product/accounts/manage.py)明确拒绝非合成学生。现有[测试告知 L1–12](../../../../src/m1/server/src/deermind/product/public/notice.py)和[使用确认 L123–131](../../../../src/m1/clients/src/shared/auth/UsageConfirmation.vue)均用于合成账号。这是当前阶段的主动限制，真实学生试用前必须另行处理。

**复验**　正式试用条件确定后，覆盖监护确认缺失、本人拒绝、正常授权和账号恢复。不能用清库脚本的合成监护记录替代授权，也不能为完成验收绕开现有限制。

## 3. 容易误判为设计冲突的现有边界

| 观察 | 核实结果 |
| --- | --- |
| 合同里还有 `link` 和 `unlink` | [共享命令 L22、133–143](../../../../src/m1/server/src/deermind/spaces/domain/item_bank/public.py)保留旧动作，[服务端 L462–465](../../../../src/m1/server/src/deermind/spaces/domain/item_bank/service.py)明确返回 422。新课程不依赖预配。生成客户端仍会列出这些值，宜标明不可再写。 |
| 教材原题没有答案也能核验 | [核验 L78–91](../../../../src/m1/server/src/deermind/spaces/domain/item_bank/service.py)要求材料齐全且至少一问可呈现。教材原题可供非评价使用，正式评价还需所选单元有判据。手工与生成题的核验条件更严格。 |
| 已核验的理解题不保证下一次被抽到 | [供题准备 L338–361](../../../../src/m1/server/src/deermind/spaces/domain/supply.py)对理解专问按任务要求临时生成。核验授予以后被考虑的资格，不保证任何一次、任何用途都会选中。 |
| 教材内容还有原页核对提示仍能发布 | [版本发布 L198–210、397–415](../../../../src/m1/server/src/deermind/product/materials/editions.py)单独统计原页疑点。结构错误、未完成修改和领域模型阻断项另行拦截。页面的待核对总数不能直接当成阻断数量。 |

## 4. 仍需证据的事项

[第一单元重建](../../../../src/m1/deploy/environments/local-wsl/evidence/task-assessment/course-bank-rebuild.md)中的自动稿与人工核对稿不同。人工修订后能发布，只能证明修订链可用。首轮五题来自一个合成学生的两个完整任务，第二轮只证实题单恢复。自动提炼质量、整册覆盖、讲解练习取证、跨日复测、真实学习效果、试用容量与故障恢复分别按[验证计划](Validation_Plan.md)补证。缺少复验记录不能据此断言程序失败。

**需复验的历史反例**　[重置前的实际用题记录](../../../../src/m1/deploy/environments/local-wsl/evidence/fraction-chapter/task-runtime-assessment.md#复核时发现的缺陷)中，模型曾让一道果园应用题通过核验。题目同时说苹果树占 3/8、面积为 480 平方米，其余梨树占 500 平方米。按两类面积相加总面积为 980 平方米，苹果树占比与 3/8 不符。学生指出矛盾后结束，未提交也没有评价。把该例作为 V-T05 的生成题反例，在现版本复验全部条件是否一致。该历史缺陷尚不能认定已在修订 322 复现或修复。

改动立项时按编号复验，在[交付计划](../engineering/Delivery_Plan.md#112-课程能力题库与评价)登记版本、结果和依据，再标记关闭。文档自检范围见[自查记录](Documentation_Review.md)。

## 修订记录

| 版本 | 日期 | 修改 |
| --- | --- | --- |
| v0.1 | 2026-12-11 | 登记四项行为或契约差异、四项未完整交付能力及验证边界。 |
| v0.2 | 2026-12-20 | 同步设计文档路径，保留原验证范围、版本及结论。 |
