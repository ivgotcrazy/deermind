# 第一单元 KC 去重 v1 · Flash 对照

2026-12-19 · [实验指令](instructions.md) · [事前预期与裁决表](REVIEW.md) · [逐对离线检查](../../../../../.artifacts/prompt-lab/unit1-kc-pair-v1-flash/audit.json)

**本轮建议优先用 DeepSeek Flash。** 两家对 6 对知识的取舍方向都符合预期。DeepSeek 通过整批校验，用时更短。智谱在首对重复输出一个必填字段，后一个值为空，整批无法直接采用。每家只调用一次，不据此估算长期稳定性。

## 成本和耗时

| 官方接口返回的模型 | 输入 | 输出（含推理） | 其中推理 | 合计 token | 响应耗时 | 按官方价估算 |
|---|---:|---:|---:|---:|---:|---:|
| GLM-5.3-FlashX | 4,584 | 15,425 | 13,289 | 20,009 | 92.086 秒 | ¥0.117143 |
| DeepSeek Flash | 4,569 | 16,730 | 15,322 | 21,299 | 73.254 秒 | ¥0.071489 |

北京时间周六 22:29 同时发出，两家均未命中输入缓存。按每百万 token 计，[智谱输入 2 元、输出 7 元](https://docs.bigmodel.cn/cn/guide/start/pricing)，[DeepSeek 闲时输入 1 元、输出 4 元](https://api-docs.deepseek.com/zh-cn/quick_start/pricing/)。两次合计约 ¥0.188632，未核对账单。若用量相同但切到高峰，DeepSeek 约 ¥0.142978，费用高于本轮智谱。

[DeepSeek 官方说明](https://api-docs.deepseek.com/zh-cn/quick_start/pricing/)指出旧 V4 Flash 名称也会路由到 V4.1 Flash。此次响应的模型标识为 `deepseek-flash`，按当日文档对应 V4.1 Flash-1214，未测已下线的 V4 原版。

## 判断与校验

| 项目 | 两家一致的判断方向 | 依据复查 |
|---|---|---|
| P1 分数除以整数与通则 | K02 → K07 | 限定被除数和除数即可得到特例。智谱重复写入 `extra_reason`，第二次为空 |
| P2 除以整数与除以分数 | 本对不合并 | 按教材算式的除数形式可区别。智谱进一步称整数和分数完全互斥，作为数值集合的断言过强 |
| P3 两种画图 | 分别保留 | DeepSeek 明确指出等分的份数必须为正。智谱将非零整数直接用作份数。复习 KC 写有细分方法，n11、n41 本身只给出等分要求和涂色圆 |
| P4 计算法则与推导 | 分别保留 | 两家均指出会计算无法代替说明乘除互逆及等式变形 |
| P5 通则与求整体时的应用 | K13 → K07 | n23 仅展示用法，未建立新关系。与 P1 的宽窄方向相反，双方均判对 |
| P6 比较商与被除数 | K18 → K09 | 同为正数范围，三种大小关系逐项一致 |

方向根据三项枚举离线推算。判断与事前预期相符不代表理由完全正确。两家均按顺序覆盖 6 对，引用编号均在各自一侧的出处集合中。智谱逐对检查为 5/6，DeepSeek 为 6/6。原结构要求整批一次提交，任一条无效则不采纳整批。未修复、重试或实际合并知识。

离线单独加载 Prompt Lab 的 `explore.verify` 和 `structure.py` 校验逻辑，使用 Pydantic 2.14.3 回读原始工具参数。DeepSeek 返回 `schema`，智谱返回 `invalid · output.results.0.extra_reason string_too_short`。另用保留同名键的方式确认 P1 首次写入了理由，随后又写入空串。现有解析器取最后一个值，校验器拦截的是空串。

## 执行边界

- 使用[同一冻结请求正文](../../../../../.artifacts/prompt-lab/unit1-kc-pair-v1-flash/frozen-fallback.json)，含 Prompt Lab v1 正文、样本和输出结构，8 条知识、38 个教材节点、6 对候选。未发送事前预期、相似度和旧分析。
- Prompt Lab 当前没有智谱适配器。本次使用独立脚本直连两家官方接口，共用 `submit_candidate` 工具和 `tool_choice=auto`，不要求供应商强制执行结构。双方均开启思考，`reasoning_effort=max`，`top_p=0.95`，输出上限 65,536。两家同名档位不代表等量推理。未使用 Pro 或 GLM-5.4。
- 两家各返回一次工具调用。保留[智谱原始工具参数与用量](../../../../../.artifacts/prompt-lab/unit1-kc-pair-v1-flash/glm-5.3-flashx.result.json)与 [DeepSeek 原始工具参数与用量](../../../../../.artifacts/prompt-lab/unit1-kc-pair-v1-flash/deepseek-flash.result.json)，不保存推理正文、认证信息。原始参数按字符串保留，检查重复键时应在解析前保留所有键值对，避免默认覆盖。
- 实验文件均在本机，未修改正式配置或生产数据。
