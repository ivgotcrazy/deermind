# M1 历史交互原型

> **版本**：v0.10<br>
> **文档性质**：M1 历史交互原型的范围、启动与复用说明<br>
> **状态**：用于查阅早期设计及模拟用例，正式产品以两端 Web 应用为准<br>
> **上游依据与基线**：[现行产品需求](../PRD.md)、[现行交互规格](../design/interaction/Interaction_Design.md)及[原型阶段决策](../../DECISIONS.md#68-domain模型修订与m1原型同步)<br>
> **维护责任**：Codex维护；用户确认重要产品取舍<br>
> **评审记录**：历史检查见决定登记 §68。本次只修订原型定位与引用，待评审<br>
> **写作规范**：[设计文档规范 v1.1](../../../top/DeerMind_Design_Document_Standard_v1.1.md)<br>
> **更新日期**：2026-12-20<br>
> **修订说明**：同步 M1 目录调整后的文档引用。<br>

---

本目录保留 2026 年 11 月的静态样例和模拟交互，便于复看当时的设计取舍。正式管理端与学生端维护在 [src/m1/clients](../../../../src/m1/clients)。本页中的端口、菜单、样例名称和操作仅对应原型。原型内的「新模型」指当时的演示版本。

现行产品按课程维护教材、模型和题库，目标整项选用任务，教学运行时动态选题。原型中的手工关联题目与方法、裁剪目标方面、保持单独计分以及活动蓝图编辑已退出正式主流程。现行截图、真实请求记录和测试边界见[第一单元走查](../../../../src/m1/deploy/environments/local-wsl/evidence/task-assessment/course-bank-rebuild.md)。

## 1. 启动与浏览

在仓库根目录双击`m1-prototype.cmd`，或运行：

```powershell
.\m1-prototype.cmd start
.\m1-prototype.cmd status
.\m1-prototype.cmd restart -NoBrowser
.\m1-prototype.cmd stop
```

也可以在本目录运行`prototype.cmd`。首次启动安装锁定依赖并构建，后台窗口隐藏；`-NoBrowser`只启动服务，`-Port 5183`可改端口。需要已安装Node.js及npm，版本要求见package.json。

默认地址是[http://127.0.0.1:5182/admin/#/textbooks](http://127.0.0.1:5182/admin/#/textbooks)。旧5181仍是旧原型，根目录原来的`prototype.cmd`也仍启动旧版，二者不会互相替换。

**原型样例入口。** 在领域列表点「载入示例领域」，选择「理解 d=v×t · 新模型示例」。可回顾当时的两种方法、多个 KC、按方法适用的先导以及题内参考。样例使用独立领域身份。

**走查路径：** 先在[领域管理](http://127.0.0.1:5182/admin/#/domain)新建领域或载入示例，查看Task、Solution、KC与实例；再在教材管理导入并选择领域，载入真实书页或四例样例，解析并核对。在教材助手中引用内容、说明问题，核对候选并继续修正，采用后选择题目／解法／知识提交领域；处理完回教材添加章节任务及方法关联。

在[评估管理](http://127.0.0.1:5182/admin/#/evaluation)打开四分之一样例，回顾两种方法及四方面评价规则。在[目标管理](http://127.0.0.1:5182/admin/#/targets)打开同一样例，可查看历史设计中的任选或分别达标。

在[交互活动](http://127.0.0.1:5182/admin/#/interaction)回顾讲解、答疑、检测或自由交谈的蓝图、规则与推荐策略。用[原有记录入口](http://127.0.0.1:5182/student/?mode=records)产生固定模拟活动，再到「运行记录」查看。[默认学生端](http://127.0.0.1:5182/student/)的预置活动树独立保存。

**学生端两种浏览方式。** 默认学生端直接显示四次顶层活动、九个节点与十四轮预写交流；可展开子活动并点击定位聊天。右上角“查看原有记录”切回此前保存的数据，没有记录时进入选择教材／目标的初始流程。示例使用`deermind-m1-student-activity-forest-demo-v1`，原有记录仍使用`deermind-m1-student-trial-space-v1`，不清空、不合并。预置历史是原型审阅辅助，不是生产用户首次进入时的内容；刷新保留各自进度。

内置四例会创建独立mock领域，方便复核而不覆盖手动数据。普通文件选择没有OCR，不应把固定样例当成上传结果。题目与解法可分别处理，提取定义和关联题目／参考是不同操作；章节关联另行保存。

页面使用构建结果，修改代码后运行restart。开发时可在本目录执行`npm run dev`，须先停止占用5182的预览服务。浏览器mock保存在本目录服务自己的来源下，使用M1专用存储键；更换端口或浏览器不会自动带入草稿。

## 2. 原型范围与限制

| 范围 | 历史演示行为 |
| --- | --- |
| Domain | 新建／编辑领域；Task、Solution、KC手动维护与搜索；Task责任与可选参数、按方法适用的先导、多KC方法、题内参考解法 |
| 教材 | 必选领域、批量样例、持续助手对话、引用单项／章节、原页和候选对照、继续修正、采用／放弃、刷新恢复；分别提交题目和解法、领域待入库与章节关联仍保留 |
| 内容与模型分工 | 教材保留解析候选；领域复用或补建定义并关联实例；回教材选择章节Task／Solution，KC计算汇总 |
| 评估与目标 | 按领域任务维护 Claim 与判据；按教材章节维护目标、方法覆盖和各方面标准，核对版本及兼容性 |
| 交互活动 | 四类活动的流程图、预置开始／结束、节点条件转移、允许动作、无法继续处理、两层规则与推荐策略；独立配置和保存 |
| 学生与追溯 | 单页聊天＋教材可各自收起；标题显示活动路径，目录显示时间／名称与子活动，定位不切换运行；浏览独立，明确书页请求才附引用；固定检测轮、求助及暂停返回；原有记录可在同浏览器后台追溯 |
| 真实服务 | 助手仅对预设情境返回mock结果，未覆盖要求说明限制；补充材料只存文件名、不上传识别。不调用LLM，不验收真实PDF／全册建模 |

当前使用本浏览器localStorage保存领域、教材、Claim、目标、活动定义及学生 mock 记录。它支持交互审阅，不是生产数据库、账号权限或不可变版本实现。测试用独立浏览器，不操作用户已有数据。历史组件代码仍在目录中，不表示都由当前路由使用；本次文档同步不删除旧组件。

## 3. 原型代码与历史检查

以下命令和通过数均对应各自的采集批次。所称「本轮」「当前构建」均指其原型版本，不能据此判断现行 Web 客户端的运行状态。

- `src/components/domain/`：领域对象、实例和待入库操作。
- `src/components/TextbookImport.vue`、`MaterialContents.vue`、`MaterialAssistant.vue`：导入、助手对话、候选核对及章节关联；`src/model/material-assistant.ts`保存预设对话与候选状态，不是真实Agent。
- `src/model/`：Domain与教材mock、关系计算及样例；`public/materials/`保留真实原页。
- `src/components/ActivityEditor.vue`、`NodeRoutingPanel.vue`、`TeachingBlueprint.vue`：四类活动共用编辑器；`src/model/activity-mock.ts` 与 `teaching-mock.ts` 提供各自默认配置。
- `src/student/`、`ActivityTrace.vue`：固定学生流程及活动树；修改配置不代表这些脚本已变为任意蓝图执行器。
- `scripts/`：启动、静态预览及文档截图；`tests/`为浏览器回归。
- [初始复用清单](reuse-manifest.json)记录独立原型建立时的来源，不代表后来每次新增功能的完整变更清单。

运行`npm run build`及`npm test`。测试默认使用已安装的Edge；可设置`PLAYWRIGHT_CHANNEL`选择其他已安装通道。此前学生批次使用当时构建，运行下列学生相关检查共29项通过，未重跑全部管理功能，不声称真实教学通过。结果见[该批复核](../design/assets/student-forest-v0.1/review.json)。

```powershell
node --test --test-concurrency=1 tests/student-activity-fixture.test.mjs tests/student-activity-directory.test.mjs tests/student-book-context.test.mjs tests/student-activity-heading.test.mjs tests/student-entry.test.mjs tests/activity-flow.test.mjs
```

`npm run test:previous-import-ui`保留被替代工作区的旧测试，不能作为当前产品验收命令；它们尚未删除，也没有算入本批通过数。

本轮截图在`design/assets/domain-model-v0.1/`，由当前领域测试、教材流程测试和`node scripts/capture-domain-revision-evaluation.mjs`采集。历史采集脚本与旧目录保留，不用旧脚本覆盖历史截图或冒充当前页面。

本轮复采：先构建并运行默认测试，再依次执行`node scripts/capture-domain-revision-evaluation.mjs`（合并25张截图清单）、`node scripts/capture-domain-revision-question.mjs`（重采未编辑的题目参考）；Mermaid渲染使用`node scripts/render-domain-revision.mjs`和本轮图源清单。

此前 `scripts/capture-activities-design.mjs` 输出[activities-v0.1](../design/assets/activities-v0.1/capture-manifest.json)的18张配置／运行截图；其中学生入口使用旧默认路径，不能直接用于重采当前学生页面。旧 `capture-teaching-design.mjs` 同样保留历史。本轮不重写这两批采集结果。

当前学生截图从仓库根目录执行以下命令，使用独立浏览器分别采集正常记录与预置示例，不操作用户记录：

```powershell
node src/mvp_foundation/m1/design-reviews/20261109-student-forest/capture.mjs
```

历史采集包含 13 张截图和[采集清单](../design/assets/student-forest-v0.1/capture-manifest.json)。保留当时版本。复采时另设目录并记录构建来源，避免改写历史资产。

教材助手当前走查：载入四例样例并开始整理，在“教材解法”点“请助手修正”，输入“两种解法请分开”；查看修改前后和原页，继续要求核对公式与单位，再采用或不采用。三张统计图可走补漏，缺附页保持待补；浏览其他章节不改变引用，刷新保留消息和输入。采用只更新解析内容，提交领域、处理实例及回教材关联仍是明确操作。

此前教材助手批次复跑下列四个文件共17项通过；TA系列15张截图及采集脚本见[清单](../design/assets/material-assistant-v0.1/capture-manifest.json)，结果见[复核](../design/assets/material-assistant-v0.1/review.json)。该批使用当时已有构建；本轮已修改源码并构建，默认54项结果见[本批复核](../design/assets/domain-model-v0.1/review.json)，未重新进行真实模型实验。

```powershell
node --test --test-concurrency=1 tests/material-assistant.test.mjs tests/material-flow.test.mjs tests/import-lifecycle.test.mjs tests/intake-dialog.test.mjs
```

## 修订记录

| 版本 | 日期 | 修改 |
| --- | --- | --- |
| v0.8 | 2026-11-14 | 同步当时的领域模型、原型入口与检查边界，记录见 MVP 决定登记 §68。 |
| v0.9 | 2026-12-11 | 标明模拟路径适用版本，补充正式 Web 应用与第一单元走查入口。 |
| v0.10 | 2026-12-20 | 同步 M1 目录调整后的文档引用。 |
