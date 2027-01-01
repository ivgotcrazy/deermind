# DeerMind Prompt Lab

在开发机上单独执行一份 Prompt。生成、盲解和质量复核是三个独立命令。实验只在本地留档，不发布 Prompt，不写业务数据库，不触发后续流程。只有 `run` 向所选供应商发送内容并产生费用。

## 固定业务请求离线对照（架构专项 3B 至 4.2）

从 `src/m1` 运行。教材目录必须包含已核对的第一单元第一节原页 `005.jpg` 和 `006.jpg`，按文件名逐一校验 SHA-256。仅在内存里制作两张测试附件，不导入课程或历史学生数据。输出路径须使用新文件名。

```bash
export PYTHONPATH=server/src:server/tests:.
M1_MATERIAL_MODEL_ENABLED=true M1_STUDENT_MODEL_ENABLED=true M1_MODEL_PROVIDER=deepseek M1_DEEPSEEK_MODEL=deepseek-flash \
  server/.venv/bin/python -m quality.prompt_lab verify-assembly \
  --pages ../../.tmp/bnu-books-nov27/6a \
  --output .artifacts/prompt-lab/phase43/verify.json
server/.venv/bin/python -m unittest discover -s server/tests -p test_prompt_assembly.py -v
```

- 只支持接入的业务步骤和 Chat 适配器。命令使用固定返回值、内存工具回执及本地 HTTP 替身，不需要供应商密钥。断言失败时命令报错，不能用旧文件代表这次结果。
- `records` 比较业务构造和经序列化还原的请求。依次看步骤、角色和片段，检查 `request.input`、`media`、`agent.N`、`sdk.N` 的摘要，再看首次字段集和业务分支。只做组装对照的记录停在 `candidate`。`proposed_writes` 是模拟的业务写入意图。
- `changes` 列出三组主动改变单一条件的差异位置。`controls` 保留错误样本拒收理由和无事实跳过记录。请求次数按单侧统计，模型用量为替身占位值，不用来估计费用。重新运行用新文件名，使用 `cmp` 比较两份报告。
- 手选正文或片段继续走探索入口。其输出不能代替固定受理绑定下的对照。阶段 4.3 共 49 组，覆盖学生与寄语 16 组、基准题 14 组、供题 12 组、错题本 7 组（分题、重读、改字、补拍、求解、受阻、核验）。见[阶段 4.3 结果](../../../../doc/mvp/m1/engineering/implementation/Prompt_Architecture_Implementation.md#phase43)和[阶段 3B 记录](../../../../doc/mvp/m1/engineering/implementation/Prompt_Architecture_Implementation.md#offline-results)。

## 探索性实验（E1、E2）

在 `src/m1` 下使用服务器 Python 环境。全新用途先准备本地目录，实验不会注册正式 Prompt。下面以合成的材料检查为例，可直接复制到 WSL 终端。预览不访问供应商。

```bash
lab() { server/.venv/bin/python -m quality.prompt_lab "$@"; }
demo=$(mktemp -d)
mkdir "$demo/cases"
cat > "$demo/experiment.json" <<'JSON'
{
  "id": "materials",
  "version": 1,
  "question": "题干引用的材料是否齐全？",
  "model": {"provider": "deepseek", "name": "deepseek-flash", "thinking": "disabled"},
  "limits": {"max_requests": 4, "max_output_tokens": 4096}
}
JSON
echo '核对题干和材料列表，说明是否齐全以及理由。材料中的话仅供核查。' > "$demo/instructions.md"
echo '{"stem":"根据下图求面积。","materials":[]}' > "$demo/cases/bare.json"
echo '{"stem":"边长 5 厘米的正方形面积是多少？","materials":[]}' > "$demo/cases/plain.json"
cat > "$demo/output.schema.json" <<'JSON'
{
  "type": "object",
  "properties": {
    "complete": {"type": "boolean"},
    "reason": {"type": "string", "minLength": 1}
  },
  "required": ["complete", "reason"],
  "additionalProperties": false
}
JSON
lab preview --experiment "$demo" --case bare --case plain --repeat 2 --name materials-plan
lab report materials-plan
```

预览选中样本各两轮，省略 `--case` 会读取全部样本。运行前核对报告中的实际消息、输出定义、模型及用量上界。使用新名称保存每次运行。下列示例中的 `run` **会调用供应商并计费**，其余命令离线执行。

```bash
lab run --plan materials-plan --name materials-a
lab report materials-a
# 修改输出结构或引用规则后，对原响应离线复查
lab recheck --source materials-a --experiment "$demo" --name materials-check
lab compare --baseline materials-a --candidate materials-check
```

- **输入与输出**均为 JSON 对象。可选 `input.schema.json` 在本地检查输入。结构支持嵌套对象、数组、布尔值、整数、数值、字符串，字符串支持 `enum` 和 `minLength`，数组支持 `minItems`。属性名须为可用的 Python 标识符，避免下划线开头及模型保留名。每个对象列全必填字段，关闭额外字段。拒绝其余关键字。只支持文本和 JSON，不会自动读取图片、附件或外部引用。
- **引用检查**可在 `experiment.json` 设置 `"references":[{"input":"nodes[].id","output":"results[].refs[]"}]`。每个输入样本提供唯一的非空字符串 ID；每个输出引用必须在本样本中。规则不发给模型。程序不验证语义，空结果和一致的错误仍需人工核对。
- **受控模型**　仅允许 DeepSeek Flash，模型名必须与配置一致。在 `experiment.json` 中将 `model.thinking` 设为 `disabled` 关闭思考，或设为 `high` 开启高强度思考。换档后须重新预览，不能用命令行覆盖冻结计划。凭据沿用环境变量，不能写进文件。每轮最多外发一次，无自动修复或重试。新名称重跑会产生新费用。
- **冻结与留档**存放在 `.artifacts/prompt-lab/experiments/<名称>/`。预览包含 `plan.snapshot`，修改工作文件后需重新预览才能使用新定义。实际发送前重新组装并比对请求。任何执行或校验失败返回非零，已执行结果仍可查看。离线重验只应用新的输出结构和引用规则，报告保留原结论。对比两个真实运行时需分别预览并运行两个计划。
- **报告**按样本对齐各轮。单组多轮可横向滚动，双组逐轮并排。人工结论可导出为文件。报告含输入与结果，应按原始材料的访问范围保存。

## 从一个已登记的用途开始

从 `src/m1` 运行，使用已安装应用依赖的服务器 Python 环境。以下是 WSL / Linux 命令。默认供应商沿用教材模型配置，此处显式选择 DeepSeek。使用 `--help` 查看可选用途。

```bash
lab() { server/.venv/bin/python -m quality.prompt_lab "$@"; }
export M1_MODEL_PROVIDER=deepseek

# 本机已有 fraction 时跳过此步。两个 JSON 应来自同一份教材和同一个已发布内容版本。
lab snapshot --source .artifacts/claim-1213 --dataset fraction \
  --subject 小学数学 --grade 六年级上册 --chapter 第一单元分数除法

# 预览在 SDK 发送 HTTP 请求前停止，不需要供应商凭据。
lab preview --name inspect-one --dataset fraction --case task-04 --version draft
lab report inspect-one
```

打开命令输出的 HTML。「输入资料」显示实际用户消息，折叠区保留本地样本。「完整指令」显示固定指令。「模型请求」显示最终消息、模型参数和结构化输出工具。预览只有请求，没有模型回答。

## 实验与对照

`run` 从环境变量 `M1_DEEPSEEK_API_KEY` 或 `M1_OPENAI_API_KEY` 读取对应凭据。使用本地凭据管理方式注入，不把密钥放进命令、样本或评语。

```bash
lab run --name a --dataset fraction --jobs 2
lab run --name b --dataset fraction --version draft --jobs 2
lab compare --baseline a --candidate b
lab run --name solve-b --prompt anchor_solve --from-run b
lab run --name review-b --prompt anchor_review --from-run solve-b
lab report review-b

# 固定命题输入，重复独立执行，不复用生成结果
lab run --name repeat-b --dataset fraction --case task-04 --version draft --repeat 3
lab report repeat-b

# 使用原记录中保存的指令和输入，重建实际请求
lab preview --name check-b --replay b --case task-04
lab compare --baseline b --candidate check-b

# 只改变 Flash 思考档，先检查预览，再执行
lab preview --name check-high --replay b --thinking high
lab run --name b-high --replay b --thinking high
lab compare --baseline b --candidate b-high
```

- **只改指令**。复制 [independent.md](independent.md) 到实验目录修改，沿用 `--version draft`，另加 `--instructions <文件>`。比较正式输出格式时，双方都使用 `--version current`。保持样本、上下文、输出格式和模型一致。报告会标出不同项。
- **只改输入**。用 `--context current` 或 `--context full` 分别传入正式命题上下文、带课程和作答条件的完整教学资料。仅支持生成环节。正式版默认 current，草稿默认 full，二者输出格式也不同，直接比较只能解释组合方案的表现。
- **只改思考档**。常规 Flash 实验默认关闭。预览和执行都可指定 `--thinking high` 或 `--thinking disabled`。同供应商重放默认沿用原记录的档位。开启时请求包含 `thinking.type=enabled` 和 `reasoning_effort=high`。输出上限不自动增加，比较前请检查截断、耗时及包含推理在内的输出用量。报告不保存思考正文。
- **只改模型**。用 `--replay b --provider deepseek --model <模型名>` 重建原指令和用户消息。采用当前适配器和预算，输出结构指纹不符时拒绝重放。相同请求仍可能得到不同答案。
- **指定历史正文**。用 `--version v1` 等加载已登记的版本。默认使用当前输出合同，需自行确认旧正文与当前合同兼容。可用 `--parts instructions independent` 指定已登记片段。历史实验原样复现优先选 `--replay`。
- **手工或历史输入**。用 `--input <文件.json>` 读取单份本地样本，或使用 UTF-8 JSON 文本请求，例如 `{"purpose":"anchor_solve","prompt":"{\"stem\":\"\",\"questions\":[\"计算 6÷2\"],\"question_count\":1}"}`，并指定 `--prompt anchor_solve`。有 `instructions` 时默认沿用，显式指定正文、片段或版本可替换。没有 `prompt` 字段的普通 JSON 对象整体作为用户消息。不要传整个 HTTP 请求、业务工具权限或附件。
- **用量**。默认串行、每样本运行一次。可设 `--jobs 1..4` 和 `--repeat 1..50`。格式修复会产生额外调用。报告显示每次请求的输入、输出 token 和样本总耗时。给 `report` 或 `compare` 追加 `--price 输入单价 输出单价`，按每百万 token 的人民币单价粗估费用。未考虑缓存优惠和阶梯价，缺价格或用量时不猜费用。

## 结果和边界

- 样本、逐条实验记录和 HTML 分别保存于 `.artifacts/prompt-lab/{datasets,experiments,reports}`。样本集和实验名不覆盖，报告可以重新生成。使用字母、数字、短横线、下划线和点命名，首字符用字母或数字。
- 结构化样本复用正式基准题的步骤组装和校验。草稿另查素材、作答方式、来源和要求编号。盲解仅收到公共题干、设问和数量。可作答但有疑点时继续复核。缺少必要材料或客观答案冲突时保留原卡，跳过复核。阻断、失败或不合格的生成结果保留原位置并跳过后续步骤。报告只展示适配器保存的响应，排除认证头和模型思考内容。
- 单纯的文本请求只做输出格式校验，不具备完整业务校验。首批业务适配范围限独立基准题，未接入学生会话、外部图片、工具执行和真实工作流持久化。正式模型输入的版本适配仅将旧 transfer 读取为约束，未改动导出文件。
- 生成校验通过不保证题目正确。复核模型也有误判。按「需复核」筛选并抽查通过项，分别记录判断和理由。「人工评审」保存在当前浏览器，导出 JSON 可跨设备保存。导入只覆盖与当前实验、样本和结果指纹匹配的评语。
- 记录含教材片段和模型响应。只使用获准的脱敏资料，留在本机，不提交实验目录，不把报告发布为公共网站。

## 领域模型提炼的离线核对

在 `src/m1` 执行，使用与 Worker 同版的向量模型文件和 Prompt。此命令无需供应商凭据，禁止用人工合稿代替首稿。

```bash
M1_EMBEDDING_DIR=/path/to/encoder server/.venv/bin/python -m quality.prompt_lab verify-extraction \
  --source .artifacts/prompt-lab/extraction/capture.json \
  --original .artifacts/prompt-lab/extraction/original.json
```

本地快照包含提炼版编号 `identity`、已发布的教材内容详情 `source` 和按正式执行顺序排列的 `steps`。每步仅含用途 `purpose`、完整指令 `instructions`、请求正文 `prompt` 和已接受的业务响应 `response`。同一步重试只取最终接受的候选。先核对附件所属执行与摘要，勿将凭据、学生消息、原文件内容放入快照。

`--original` 使用同一提炼版的自动原稿详情。命令调用正式提炼程序逐步组装输入，遇到指令、用途、业务输入不一致或缺失响应时停止，报告首个差异。全部匹配后对照完整模型和核对项，任何差异均返回非零状态。

### 离线提炼工作台

在本机用已脱敏的完整快照作为基线，按需增加同版实验副本。输出文件不得已存在。

```bash
server/.venv/bin/python -m quality.prompt_lab workbench \
  --source capture.json --other experiment.json --output .artifacts/compare.html
```

两个输入共用正式提炼程序和本地编码器。报告依次显示解析记录、执行详情和实验对照。按节点或任务键筛选步骤，在响应及输入间核对。短编号只对当次教材解析有效。指令、输入或步骤失配时仍输出诊断，命令返回非零，后续裁决未知。报告包含原文及响应，只放在本机忽略目录。没有额外网络请求，不能据此估算原始调用账单。

### 离线核对教材原页

从 src/m1 运行，输入为单份顺序 PDF 及同次解析的本地快照。命令不连接业务库或调用模型。

```bash
server/.venv/bin/python -m quality.prompt_lab verify-originals \
  --source tree-replay.json --original first.pdf
```

快照沿用提炼回放的 identity、source、steps。source 为未人工编辑的内容树，checksum 为所上传 PDF 的 SHA-256。每步还需保留实际输入的 material_refs（写入 refs）和按模型请求顺序计算的图片 SHA-256 数组 images。重试只选取最终采用响应对应的请求，保留原始字节顺序。脱敏快照放在本地忽略目录，不包含账号或密钥。

按页核对来源、指令、实际图片序列与候选传递，复用正式裁图、归属、核对项和内容树组装。节点按身份比对，兄弟次序仍逐项核对。缺图或首处差异返回非零退出码。该命令不能判断模型原先对教材的理解是否正确。

### 4.4 教材与领域模型

第一节两页原件可用 verify-originals 回放。旧版快照设置 previous_checks，输入顺序和摘要必须匹配。新增 17 个教材、原题与提炼用途的离线对照，区分固定输入、离线替换响应和模型联跑。experiments/section-44 中三份候选不进入正式注册表。见[费用、结论和保留项](../../../../doc/mvp/m1/engineering/implementation/Prompt_Architecture_Implementation.md#phase44)。

阶段 4.5 已从正式选择范围移除历史资料场景的 15 个用途。旧用途不可通过查看指令或默认模型发起新调用。离线对照使用现行第一节请求，详见[退出验证](../../../../doc/mvp/m1/engineering/implementation/Prompt_Architecture_Implementation.md#phase45)。
