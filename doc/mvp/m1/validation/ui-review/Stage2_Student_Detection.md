# M1 阶段 2 · 学生端正式检测作答交互样板

> **版本**　v0.2<br>
> **文档性质**　S35 正式检测作答走查，联查 S25–S31、S33–S38 和 F16–F20 的检测路径<br>
> **状态**　阶段 2 的 S35 正式检测作答样板 v0.1 已通过用户评审<br>
> **上游依据与基线**　[学生端规范](Student_UI_Standard.md#exam-entry)（S35 评审基线 v0.12） · [题卡与作答](Student_UI_Standard.md#components) · [反馈与恢复](Student_UI_Standard.md#recovery) · [阶段 1 复审](Stage1_Global_Review.md#phase-one-review) · [流程清单](Inventory.md#student)<br>
> **维护责任**　Codex 维护样板与走查记录，用户评审交互方案<br>
> **评审记录**　2026-12-29 用户通过正式检测作答样板 v0.1，学生端逐页核对留在阶段 3<br>
> **写作规范**　[设计文档规范 v1.1](../../../../top/DeerMind_Design_Document_Standard_v1.1.md)<br>
> **更新日期**　2026-12-29<br>
> **修订说明**　记录样板评审结论，交接至 [A19 教材解析](Stage2_Admin_Parsing.md)。本次未修改样板。

[打开正式检测 v0.1 离线样板](../../../../../output/playwright/m1-student-detection-v01/DeerMind-Student-Detection-v0.1.html) · [工作区入口](student-detection/index.html) · [学习室](Stage2_Student_Room.md) · [返回专项](README.md)

## 1. 建议先试三条路径

顶部深色栏供评审使用。左侧下拉框可直达 38 个场景，切换场景或重置会载入预设数据。切换尺寸保留当前输入。「纯预览」在新标签中打开所选场景的初始状态，隐藏评审工具。

1. 从「首页 · 选择范围」开始。按能力搜「计算」，同名的两项分别涉及等值算式和乘倒数法。按章节与具体要求选一项，再核对题单。另试「自己说」输入「平均分」和「圆的面积」。前者须勾选确认，后者不能扩大到目标外。
2. 从「确认题单 · 五题全程」开始。只答第一问，提交后返回补答，再试「仍然提交」。观察第 1 题原答只读、每题单独确认收到。继续单选与多选、判断、填空，最后一题判断后可以写理由或在图上画线。末题提交后进入讲评。
3. 从「回执不明 · 已收」开始。首次查询仍不确定，再查才收到回执。对照「回执不明 · 未收」，核实只有明确未收时才能重新提交。再从「讲评 · 多种结果」分别查看第 1、2、5 题，对比未作答、明确错误与迟到反馈。

## 2. 画面和交互

| 项目 | 本轮核对重点 | 电脑 | 平板横屏 | 平板竖屏 |
| --- | --- | --- | --- | --- |
| 范围与题单 | 跨节能力只计一次。同名分开选。指定理解或复测时不临时换测其他方面。 | [查看](../../../../../output/playwright/m1-student-detection-v01/same-name-1366.png) | [查看](../../../../../output/playwright/m1-student-detection-v01/part-1024.png) | [查看](../../../../../output/playwright/m1-student-detection-v01/target-768.png) |
| 解答题 | 读三段条件，每问紧邻作答框。键盘弹起保留当前问。 | [查看](../../../../../output/playwright/m1-student-detection-v01/milk-1366.png) | [查看](../../../../../output/playwright/m1-student-detection-v01/keyboard-1024.png) | [查看](../../../../../output/playwright/m1-student-detection-v01/keys-768.png) |
| 选择与判断 | 单选替换，多选再次点按取消。选择「错误」也算填写一项。 | [查看](../../../../../output/playwright/m1-student-detection-v01/chosen-1366.png) | [查看](../../../../../output/playwright/m1-student-detection-v01/select-1024.png) | [查看](../../../../../output/playwright/m1-student-detection-v01/judge-768.png) |
| 填空 | 0 是有效作答。分子、分母合计一项，缺分母时直接定位。 | [查看](../../../../../output/playwright/m1-student-detection-v01/blank-1366.png) | [查看](../../../../../output/playwright/m1-student-detection-v01/missing-den-1024.png) | [查看](../../../../../output/playwright/m1-student-detection-v01/blank-768.png) |
| 判断与理由 | 单问两项，只给一次讲评。画线可以撤销、清除、取消和提交。 | [查看](../../../../../output/playwright/m1-student-detection-v01/mixed-1366.png) | [查看](../../../../../output/playwright/m1-student-detection-v01/sketch-1024.png) | [查看](../../../../../output/playwright/m1-student-detection-v01/mixed-768.png) |
| 拍照与传图 | 模拟拍照或选择本地图片，调整照片回答的范围。移除一问的引用不影响另一问。 | [查看](../../../../../output/playwright/m1-student-detection-v01/photo-1366.png) | [查看](../../../../../output/playwright/m1-student-detection-v01/upload-error-1024.png) | [查看](../../../../../output/playwright/m1-student-detection-v01/photo-768.png) |
| 收件与离开 | 提交中不能重复提交。回执只说明收到。跳过不补答，中断保留已交记录。 | [查看](../../../../../output/playwright/m1-student-detection-v01/accepted-1366.png) | [查看](../../../../../output/playwright/m1-student-detection-v01/leave-1024.png) | [查看](../../../../../output/playwright/m1-student-detection-v01/last-768.png) |
| 异常恢复 | 先核对原页和回执。照片丢失明确提醒。其他页面不能接管答题。 | [查看](../../../../../output/playwright/m1-student-detection-v01/unknown-1366.png) | [查看](../../../../../output/playwright/m1-student-detection-v01/lost-1024.png) | [查看](../../../../../output/playwright/m1-student-detection-v01/other-768.png) |
| 检测讲评 | 先看题数与已交数。回看原题和各问原答，讲评与能力评价分开展示。 | [查看](../../../../../output/playwright/m1-student-detection-v01/report-1366.png) | [查看](../../../../../output/playwright/m1-student-detection-v01/review-1024.png) | [查看](../../../../../output/playwright/m1-student-detection-v01/complete-768.png) |

**布局。** 检测独占学生画布，隐藏普通菜单、教材、对话与成长反馈。电脑和平板横屏左侧约 39% 显示公共题干，右侧逐问作答。竖屏上下排，题干与作答分别滚动。底部固定操作区单独占位，最后一个输入框和工具可滚入可见区。

**边界。** 全空只允许跳过或结束，部分漏答时说明具体缺项和后果。「我有疑问」只说明操作。非末题跳过或提交成功后等学生点「继续下一题」。末题跳过、漏答确认都说明检测将结束。未测、未答、跳过和证据不足不触发错题收录。从错题回看时只提供「返回原题」作为回退入口。

## 3. 验证记录

- [主尺寸检查](../../../../../output/playwright/m1-student-detection-v01/measurements.json)覆盖电脑 1366 × 768、平板横屏 1024 × 768、竖屏 768 × 1024。每个尺寸 38 个场景，共 114 组。检查布局方向、内容横向溢出、固定栏遮挡、主按钮及选项触控尺寸和图文相邻区域。
- [操作记录](../../../../../output/playwright/m1-student-detection-v01/flows.json)按每个主尺寸 8 组记录，涵盖同名消歧、备题与取消、五题连做、漏答定位、方向键与空格、确认层焦点、照片、笔迹、断网、回执、刷新、中断、讲评与返回。两种平板方向使用触控模拟并互转，核对草稿和输入焦点。
- [补充检查](../../../../../output/playwright/m1-student-detection-v01/extra.json)在 1440 × 900、1280 × 800、960 × 768、912 × 1368、820 × 1180 下逐场景检查溢出，另在三个主尺寸检查数学输入保留换行、评审栏切换尺寸和第二次开测。
- [工作区与离线包对照](../../../../../output/playwright/m1-student-detection-v01/parity.json)在三个主尺寸分别打开多问作答、混合、选范围、讲评、漏答和填空。等待画面稳定后，18 组对应截图一致。
- 走查中修正了选择控件与旧样式冲突、竖屏图标遮挡、回看时错用末题小问、刷新后重回答题、竖屏收起题干后焦点丢失等问题。离线包由工作区同一套 HTML、样式和脚本合成。

## 4. 适用范围

本次使用第一单元分数除法情境编排五项能力和五道示例题。首页、学习室与错题本只保留相关来源和返回片段。语义选范围用示例词匹配。客观题本地比对示例答案，开放作答只给预设原答展示配套讲评，其他内容标为「待老师查看」或说明缺少的证据。未调用模型或真实判题，也没有写入学习档案、错题本或掌握概率。

同页刷新使用标签页内的样板数据。学生自行选择的本地照片不写入会话，刷新后提示重新添加或原图不可用。相机使用模拟取景。异窗占用、关页重进、网络、回执、题单和评价进度均为可复现的预设情境。电脑和平板验证使用 Chrome 与 Playwright，未用实体平板、真机相机或系统软键盘实测。正式产品代码未修改。

## 修订记录

| 版本 | 日期 | 变更 |
| --- | --- | --- |
| v0.1 | 2026-12-29 | 首次提交正式检测高保真交互样板和三种主尺寸的走查记录。 |
| v0.2 | 2026-12-29 | 用户通过 v0.1 样板，阶段 2 转入管理端教材解析评审。 |
