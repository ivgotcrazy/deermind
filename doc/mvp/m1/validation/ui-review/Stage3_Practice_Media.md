# M1 阶段 3 · 配图、笔迹与作答照片

> **版本**　v0.2<br>
> **文档性质**　第五批 S28–S30 逐页评审与 F14、F15 走查证据，关联 S24、S31、S32<br>
> **状态**　随第五批通过评审，正式实现未变更<br>
> **上游依据与基线**　[学生端清单](Inventory.md#student) · [通用组件](Student_UI_Standard.md#components) · [正式检测作答样板](Stage2_Student_Detection.md)<br>
> **维护责任**　Codex 核实正式行为、样板与复验结果，用户确认设计<br>
> **评审记录**　2026-12-30 核对看图、作答、移除、重试及提交后回看<br>
> **写作规范**　[设计文档规范](../../../../top/DeerMind_Design_Document_Standard_v1.1.md)<br>
> **更新日期**　2026-12-30<br>
> **修订说明**　补充三页 12 种场景、原图和照片的不同异常、鼠标及触屏走查。

---

[图上作答](student-practice/index.html?scene=drawing) · [拍照作答](student-practice/index.html?scene=camera) · [两问共用照片](student-practice/index.html?scene=shared)

## 1. 逐页评审

| 页面 | 核对正式实现时关注的问题 | 样板中的处理 |
| --- | --- | --- |
| S28 配图放大与图上作答 | [整题组件](../../../../../src/m1/clients/src/shared/DeliveredQuestion.vue#L178)允许在底图上画，也可在空白区域画。同一题干下的两问能否各画各的，放大后还能读题？ | 原图放大只读。点对应问的「图上作答」打开带本问文字的画布。保存才写回。取消、撤销、清空后重画相互独立。 |
| S29 拍照与上传作答 | [作答照片](../../../../../src/m1/clients/src/student/features/conversation/AnswerPhotos.vue#L100)有相机和选图两条路径。照片能预览时，可能仍未上传成功。 | 两种拍照异常分别说明，均可改用传图。照片先选范围，再显示上传进度。上传中可取消，失败可预览、重试或移除。未处理的上传会拦住提交，文字和笔迹仍保留。 |
| S30 作答照片范围与查看 | [已有图片与作答项的对应关系](../../../../../src/m1/clients/src/shared/DeliveredQuestion.vue#L74)允许一张照片给多问使用。同一份图片从第 2 问移除后，第 1 问还能否看到？ | 默认只覆盖当前问，可勾选到具体作答项，共用照片显示完整范围。「从本问移除」只撤销此问的关联。保留其他问的图片，重新计算已填项和漏答项。已提交仅可放大。 |

上传限制沿用[正式校验](../../../../../src/m1/clients/src/student/features/conversation/AnswerPhotos.vue#L124)和[添加入口](../../../../../src/m1/clients/src/student/features/conversation/AnswerPhotos.vue#L235)。每张 JPG、PNG 不超过 32 MB，整题至多 6 张，共用不增加张数。第二阶段正式检测样板的本地选图限制不同，两处正式落地前应统一。本批未修改之前的样板。

## 2. 建议走查

### F14 · 看图、画线、交出并回看

1. 打开[平分涂色的纸](student-practice/index.html?scene=drawing)。先放大题图，看清蓝色是 4 格。第 1 问在两格和两格之间画一条线。试画第二笔，撤销，再保存。
2. 重新进入第 1 问，清除后取消，原来的一条线应保留。第 2 问分别在蓝色 4 格之间画 3 条线。转屏后线仍贴合原图。整题提交后，回看每一问的原图与笔迹。
3. 把[白纸作图](student-practice/index.html?scene=drawBlank)、[必要图缺失](student-practice/index.html?scene=needPic)和[辅助图缺失](student-practice/index.html?scene=helpPic)放在一起看。没有底图时允许自由画。必要图缺失时保留文字，重新加载才能交。辅助图缺失时文字条件齐全，可以继续提交。

[竖屏画线](../../../../../output/playwright/m1-student-practice-v01/media-drawing-ink-768.png) · [横屏回看](../../../../../output/playwright/m1-student-practice-v01/media-drawing-review-1024.png) · [必要题图没有打开](../../../../../output/playwright/m1-student-practice-v01/media-needPic-missing-1366.png)

### F15 · 拍照、共用、从一问移除并回看

1. 在[模拟拍照](student-practice/index.html?scene=camera)的第 1 问输入 160。点拍照、允许、拍下、重拍。默认范围只有第 1 问。全不选时无法使用照片。勾选两问，旋转后仍保留选择。文字和照片同时覆盖第 1 问，只计一次。
2. 在[两问共图](student-practice/index.html?scene=shared)中移除第 2 问的照片，再从第 1 问复用。再次从第 2 问移除，提交时应只提示缺第 2 问。可返回补答，也可以确认交出。原答里仅第 1 问有图。
3. 对照[只有照片](student-practice/index.html?scene=photoOnly)和[已上传的图片打不开](student-practice/index.html?scene=photoMissing)。仅照片允许提交，样板给出「待确认」。原图暂时打不开时保留已填数量，任一问重新加载后两处都可查。再练一题时不复制旧照片。
4. 试[权限被拒绝](student-practice/index.html?scene=cameraBlocked)和[没有摄像头](student-practice/index.html?scene=cameraMissing)，改用本地文件。另看[上传时取消](student-practice/index.html?scene=uploadSlow)和[上传失败](student-practice/index.html?scene=uploadRetry)。取消后迟到的回执不能把照片加回来。重试成功后仍为同一张照片。

[电脑模拟取景](../../../../../output/playwright/m1-student-practice-v01/media-camera-camera-1366.png) · [竖屏范围](../../../../../output/playwright/m1-student-practice-v01/media-camera-scope-768.png) · [上传中](../../../../../output/playwright/m1-student-practice-v01/media-uploadSlow-busy-1366.png) · [失败重试](../../../../../output/playwright/m1-student-practice-v01/media-uploadRetry-failed-768.png) · [横屏原答](../../../../../output/playwright/m1-student-practice-v01/media-camera-original-1024.png)

## 3. 验证证据

[复验脚本](../../../../../output/playwright/m1-student-practice-v01/media.cjs) · [源页记录](../../../../../output/playwright/m1-student-practice-v01/media.json) · [离线记录](../../../../../output/playwright/m1-student-practice-v01/media-offline.json)

核对小问定位、归属、笔迹坐标、填写数量、焦点、是否能提交、原答只读及横向越界。平板使用 Chrome 触控模拟，实际发出触摸拖动及点按，并在画线和勾选照片范围时切换横竖屏。传图使用浏览器本地文件选择与解码，覆盖 JPG、PNG、类型不符、内容损坏，以及电脑端大于 32 MB 的拒收。样板用本地计时模拟上传和响应，未调用真实设备摄像头、服务器、图片识别或评分服务。照片只用于当前页面演示，脚本不验证持久化或判分准确率。

| 入口 | 电脑 1366 × 768 | 平板横屏 1024 × 768 | 平板竖屏 768 × 1024 | 浏览器错误、失败请求、外网请求 |
| --- | ---: | ---: | ---: | --- |
| 源页 | 89 项通过 | 88 项通过 | 88 项通过 | 均为 0 |
| 离线单文件 | 89 项通过 | 88 项通过 | 88 项通过 | 均为 0 |

两种入口各 265 项断言。使用 Chrome 159.0.8154.108，在脚本目录运行 `node media.cjs` 复验源页，运行 `node media.cjs DeerMind-Student-Practice-v0.1.html` 复验离线版。需要本地 Playwright、Chrome 和教材图片 `.tmp/bnu-books-nov27/6a/011.jpg`。JPG 素材只验证传图和解码，未用来评价身高题的作答。

## 修订记录

| 版本 | 日期 | 内容 |
| --- | --- | --- |
| v0.1 | 2026-12-30 | 新增配图、笔迹和作答照片的评审证据。 |
| v0.2 | 2026-12-30 | 登记第五批评审通过。 |
