# M1 阶段 3 · 添加错题与核对原图

> **版本**　v0.2<br>
> **文档性质**　第七批 S41–S44 逐页评审与 F21、F22 验证，衔接 F23<br>
> **状态**　第七批样板已通过评审，跨批复查单列<br>
> **上游依据与基线**　[页面和流程清单](Inventory.md#student) · [学生端规范](Student_UI_Standard.md) · [错题上传与归属](../../design/interaction/Mistake_Notebook.md#notebook-upload) · [评审规范](Review_Standard.md)<br>
> **维护责任**　Codex 复核现状与交互，用户确认设计<br>
> **评审记录**　2026-12-30 第七批已通过，见[学生端整体一致性复查](Stage3_Student_Consistency.md)<br>
> **写作规范**　[设计文档规范](../../../../top/DeerMind_Design_Document_Standard_v1.1.md)<br>
> **更新日期**　2026-12-30<br>
> **修订说明**　登记第七批通过，保留样板与原验证证据。

---

先试[勾选整题](student-notebook/index.html?scene=choose)。第二题大米题已经勾选。点第一题「对照原图」，确认蓝框移到彩带题，底部仍显示已选 1 题。确认后可以继续处理第一题。再看[分次确认与申请审核](student-notebook/index.html?scene=mixture)，比较新增、已有、需审核和超出范围四种结果。

## 1. 正式界面与样板差异

| 对象 | 现状依据及影响 | 本批样板及后续交付要求 |
| --- | --- | --- |
| S41 · P2 拍照或选图 | [选择图片](../../../../../src/m1/clients/src/student/features/mistakes/MistakePhoto.vue#L31)会先释放已有预览，换入无法解码的文件后需重新选回原图。[操作区](../../../../../src/m1/clients/src/student/features/mistakes/MistakePhoto.vue#L117)固定 42 像素高，大小限制出错后才说明 | 一页可含多题。先看清照片、拍全配图，裁去个人信息和批注。提前说明 JPG 或 PNG、不超过 8 MB 和 2400 万像素。可放大本地照片，取消重拍和换图失败都保留可用预览。主操作热区至少 44 像素。这里沿用错题照片的独立限制 |
| S42 · P2 识别结果与勾选 | [勾选框](../../../../../src/m1/clients/src/student/features/mistakes/MistakeUpload.vue#L164)与只读题面分开，[样式](../../../../../src/m1/clients/src/student/features/mistakes/mistakeUpload.css#L97)为 21 × 21。核对多题需自行找原图位置。[冲突刷新](../../../../../src/m1/clients/src/student/features/mistakes/useRecognition.ts#L87)会清空整批选择 | 一道题一个勾选区域，点题号或完整题面都可选。对照原图只移动定位框。横屏并列，竖屏原图在上。更正、重新识别、版本变化只清除受影响的选择。若正式服务无法证明其他题身份和版本未变，需要重新核对受影响范围 |
| S43 · P2 更正识别 | [更正组件](../../../../../src/m1/clients/src/student/features/mistakes/CandidateEdit.vue#L37)已按原题结构核验空位、题干和选项，原来共用一句错误提示。题面较长时要查找具体哪个字段有误 | 单独更正当前题，保留原图。标明哪个字段为空或应保留几个空位，保存后提示重新勾选。无法从空白新建题。正式实施以最终题面重新校验题型、归属与重复 |
| S44 · P2 框选与补图 | [框选组件](../../../../../src/m1/clients/src/student/features/mistakes/PhotoRegion.vue#L45)支持拖动与键盘。只要宽高大于零就显示有效选区，极小的误触选区可发起识别。这里指前端允许发送，未核实后台会接受 | 区分「框选补识别」「重新框选第几题」与「给第几题补图」。用完整的原图区域框选，局部提示过小、内容不全、跨多题及重复。识别后由学生重新核对。演示阈值为原图宽 8%、高 5%，仅作误触示例，正式实现须用不同照片尺寸校准 |

## 2. 复验路径

| 流程 | 入口与操作 | 期望 |
| --- | --- | --- |
| F21 从一张照片开始 | [拍照](student-notebook/index.html?scene=photo)再取消，或[已有预览](student-notebook/index.html?scene=picked)放大、重拍、选本机文件。再试[权限拒绝](student-notebook/index.html?scene=cameraDenied)、[照片过大](student-notebook/index.html?scene=tooLarge)、[上传超时](student-notebook/index.html?scene=uploadTimeout)和[进度未读到](student-notebook/index.html?scene=recognitionTimeout) | 保留替代操作，未确认不收录，上传失败可重试，已受理只查原进度。断网时可检查照片，连上后再主动识别 |
| F21 勾选和分批确认 | [大米题](student-notebook/index.html?scene=choose)取消唯一选择、用空格键再选、离开后取消、连点确认。再选另一题并回到原题。试[已变化](student-notebook/index.html?scene=changed)、[未读到回执](student-notebook/index.html?scene=unknownCommit)与[过期](student-notebook/index.html?scene=expired) | 空选不可提交。已确认题不再开放更正。回执未知锁定本次提交，断网查询不重复新增。过期换图不撤销已收录的题 |
| F21 → F23 逐题结果 | [同图四道题](student-notebook/index.html?scene=mixture)先确认前两题，再选第三题申请审核。第四题试勾选。可直接看[收录回执](student-notebook/index.html?scene=receipt) | 分别反馈新收录、原有、待审核和超范围数量。审核中可进入收录进度，尚未入本和计入已见。超范围不允许勾选 |
| F22 原图与文字不一致 | [更正大米题](student-notebook/index.html?scene=edit)把 17 改为照片中的 12。试清空题干、断网和取消。另试[空位和选项](student-notebook/index.html?scene=blanks) | 修改前后都保留其他题的勾选，取消不改原题。删除、增加空位均阻止保存。更改数字与选项后不能沿用旧参考答案 |
| F22 漏题与缺图 | [漏题](student-notebook/index.html?scene=crop)框小、框两道、框完整第二题。试[没有识别到题](student-notebook/index.html?scene=noMatch)。[绳长题](student-notebook/index.html?scene=needsFigure)取消框选后改为[补图](student-notebook/index.html?scene=supplement) | 鼠标、触控拖动和键盘均能调整。取消不改其他候选，缺必要图不得收录。补图后核对三等份、两份对应 14 米，收录只保留必要图，不保存照片中的错误作答 |

## 3. 交互与设备核验

检查电脑鼠标、键盘操作和两个平板视口的触控。候选列表可独立滚动，当前勾选与原图位置各自保留。方向键平移选区，Shift 加方向键调整宽高。切到另一种方向后仍保留框选范围。选区按可见图像比例计算，照片两侧留白不计入范围。

| 视口 | 走查依据 |
| --- | --- |
| 电脑 1366 × 768 | [原图与两道题](../../../../../output/playwright/m1-student-notebook-v01/upload-choose-1366.png) · [更正第 2 题](../../../../../output/playwright/m1-student-notebook-v01/upload-edit-1366.png) · [只收录大米题](../../../../../output/playwright/m1-student-notebook-v01/upload-partial-1366.png) |
| 横屏触控 1024 × 768 | [拍后预览](../../../../../output/playwright/m1-student-notebook-v01/upload-picked-1024.png) · [空位变化提醒](../../../../../output/playwright/m1-student-notebook-v01/upload-bad-slot-1024.png) · [缺图](../../../../../output/playwright/m1-student-notebook-v01/upload-needsFigure-1024.png) |
| 竖屏触控 768 × 1024 | [框选第 2 题](../../../../../output/playwright/m1-student-notebook-v01/upload-crop-768.png) · [补图后核对](../../../../../output/playwright/m1-student-notebook-v01/upload-filled-figure-768.png) · [收录结果](../../../../../output/playwright/m1-student-notebook-v01/upload-receipt-768.png) |

**发现和修正。** 过期场景原有两个入口都指向换图，现只保留底部「重新选图」。脚本在模拟快速甩动后立即点按钮时，浏览器收到了触摸起止但未派发点击，已按正常速度拖动并停稳后抬手复验。快速甩动后的触控行为须补真机验证。框选识别完成以候选实际返回为准。

### 复验记录

- 源页使用 Chrome 与 Playwright。[流程记录](../../../../../output/playwright/m1-student-notebook-v01/upload-source.json)包含电脑 50 项、横屏 51 项、竖屏 51 项检查。两个触控视口各多一次转屏后的选区检查。[布局记录](../../../../../output/playwright/m1-student-notebook-v01/upload-scan-source.json)为 18 个场景分别在三种尺寸下核对操作热区、横向越界和关键容器溢出。
- 在 [验证目录](../../../../../output/playwright/m1-student-notebook-v01/) 执行 `node upload.cjs` 和 `node upload-scan.cjs`。在每条命令末尾追加 `DeerMind-Student-Notebook-v0.1.html` 复验单文件。测试使用[已有模拟拍摄多题图](../../../../../output/playwright/qt-handoff/notebook-samples-408/multi.png)和[必要图样例](../../../../../output/playwright/qt-handoff/notebook-samples-408/diagram.png)。空位选项与多种收录结果的试卷为本批受控样例。
- 离线单文件使用 Chrome 159.0.8154.108。[流程复验](../../../../../output/playwright/m1-student-notebook-v01/upload.json) 152 项及[布局复验](../../../../../output/playwright/m1-student-notebook-v01/upload-scan.json) 54 项均通过，与源页一致。流程脚本未记录页面异常或外部网络请求。

### 验证边界

- 真正执行选取本机文件、图片解码、损坏文件和超 8 MB 文件拦截、校正交互、框选与勾选。相机预览、识别、上传和课程归属为本地模拟。另选本机图片只更换预览，识别内容仍使用样例。图中笔迹不作为错题依据。审核进度和回执均为模拟数据。
- 本批按固定样题检查完整性和归属，超出样例的文字更正统一演示为待审核，不带旧答案和解法。正式实现要按完整题版核对实际归属，避免只比较题名或数字。正式联验还需覆盖真机相机和触摸、超像素文件、同批多图定位、真实识别、服务端版本冲突与重复回执，以及审核后的题库和已见记录。

## 修订记录

| 日期 | 版本 | 内容 |
| --- | --- | --- |
| 2026-12-30 | v0.1 | 记录 S41–S44 与 F21、F22 的现状差异、交互、异常和三屏核对结果。 |
| 2026-12-30 | v0.2 | 登记第七批评审通过。 |
