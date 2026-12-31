# 本机测试环境与增量交付记录

本目录对应独立的`DeerMind-M1` WSL／单节点K3s测试环境，仅用于低并发功能验证，不代表100人试用容量。部署配置保存在本目录的values文件中，交付记录按增量编号组织。

## 当前开发测试环境

2026-12-31，原发布已升级至 418，数据库已迁至 0074，服务端和工作进程使用 `ui7-1231-login`，客户端使用 `ui7-1231p`。原入口 5184 保持不变。临时验收环境及 5284 入口已撤销。

本机开发环境的 `auth.localTestAccounts` 将 `admin` 和 `student` 映射到已有测试账号。别名和原登录名共用密码、限流、权限和学习数据。仅本机 HTTP 模式下的这两个指定账号允许六位密码。密码保存在 WSL 仅所有者可读写的凭据文件中。对外开放前须先把两个账号的密码改回至少 15 位，再移除映射。新建账号时请避开两个别名。

第 0 阶段切换后，当前发布 `deermind-app` 使用 `deermind_nb_01`、文件卷 `dm-nb-files`、消息服务 `dm-nb-nats` 和 Temporal 命名空间 `dm-nb-01`。后续迁移和部署均采用本目录的当前 values。维护目录 `notebook/` 记录首次切换，禁止在已有新学习记录的环境重跑隔离初始化，禁止用旧发布值覆盖当前数据。下方重置命令会清除整个验收库，不属于部署或升级步骤。

## 本机浏览器入口

在 Windows 上打开[管理后台](http://127.0.0.1:5184/admin/)或[学生端](http://127.0.0.1:5184/student/)。两个页面、登录 API 和 WebSocket 共用一个入口。关闭终端后仍可访问。

首次配置或重建本机集群后，在仓库根目录用当前 Windows 用户的 PowerShell 执行一次。前提是 `DeerMind-M1` 的 K3s、内置 Traefik 和 `deermind-app` 已部署。

```powershell
.\src\m1\deploy\environments\local-wsl\ingress\install.ps1
```

安装器可以重复执行。它在现有 Traefik 上增加专用入口，由 WSL 中的 systemd 监听 `127.0.0.1:5184`，路由到 `deermind-app-client:8080`。节点的公共 80、443 端口不承载这条路由。配置在[入口清单](ingress/traefik.yaml)。

安装器还会为当前 Windows 用户建立登录启动项 `DeerMind-M1 local cluster`。如果手动终止过 WSL，可以在 Windows 的 `shell:startup` 中双击该启动项。若仍无法访问，可在 PowerShell 执行以下检查。第一条应返回 `active`，第二条应显示 Traefik 有可用副本，第三条应返回 HTTP 200。

```powershell
wsl -d DeerMind-M1 -u root --exec systemctl is-active deermind-ingress.socket
wsl -d DeerMind-M1 -u root --exec kubectl -n kube-system get deploy traefik
curl.exe --noproxy "*" -I http://127.0.0.1:5184/admin/
```

## 切换模型供应商

本机 [部署配置](application.values.yaml) 选用 DeepSeek Flash，关闭思考。新受理的教材、对话、供题、建题和评价请求均沿用同一模型。教材长输出用途最多 65,536 个输出 Token，实际取用途与执行上限中较小值。超时还受执行剩余时间限制，最长 160 秒。配置不符或图像不可读时先处理故障，禁止自动切换模型。

修改后，在 WSL 的 `src/m1` 目录重新部署。API 和 Worker 会对新受理的任务使用该型号，历史调用记录保留原模型名。

```bash
bash scripts/deploy.sh --kubeconfig /root/.kube/deermind-m1.yaml --context deermind-m1 \
  --namespace deermind-m1 --release deermind-app --chart deploy/helm/application \
  --values deploy/environments/local-wsl/application.values.yaml
```

Worker 只挂载当前供应商的 `existingSecret`，从其 `api-key` 读取凭据。DeepSeek 采用 Chat Completions；OpenAI 采用 Responses API 并使用 `openai.proxyUrl`。切换前应确认此前受理的模型任务已结束，因为这些任务固定了原供应商的凭据引用。

## 一键重新初始化开发数据库

在 PowerShell 运行：

```powershell
wsl -d DeerMind-M1 -u root -- python3 /mnt/d/code/deermind/deermind/src/m1/scripts/reset-local-db.py
```

命令会删除本机 K3s 当前的业务库 `deermind_nb_01`，创建同名空库并执行全部迁移。执行期间 API 和 Worker 暂停。旧登录会话、教材、领域、目标、学习空间、聊天及评价随业务库清空。本环境的 Temporal 工作命名空间和两条 JetStream 消息流重新建立，避免旧任务或消息写入新库。

新库预置一名测试管理员和一名合成学生，包含该合成学生的测试监护关系与监护确认。学生首次进入网页时自行确认使用意愿。账号密码沿用 WSL 的 `/root/.config/deermind-review-e02/accounts.json`；首次使用且文件不存在时生成。重置后会实际验证两种角色登录。文件卷中的原始文件、模型凭据、其他数据库及历史验收截图保留；旧验收链接中的业务 ID 已失效。

命令在删除前核对集群、业务库及迁移包。若停服后清理或建库失败，先看终端报错，修复后重新运行同一命令即可。每次运行都会从空库重新开始。

## 增量目录

| 编号 | 交付内容 | 记录 |
| :--- | :--- | :--- |
| E01-01 | 本机测试集群、访问与环境复核 | [E01-01-local-cluster.md](E01-01-local-cluster.md) |
| E01-02 | PostgreSQL、Temporal、NATS及共享卷 | [E01-02-components.md](E01-02-components.md) |
| E01-03 | API、Worker、客户端与应用构建 | [E01-03-application.md](E01-03-application.md) |
| E01-04 | 模块schema、数据库迁移和权限 | [E01-04-database.md](E01-04-database.md) |
| E01-05 | 事件、生产者投影与请求收据原子保存 | [E01-05-facts.md](E01-05-facts.md) |
| E01-06 | 文件、事实附件完整性与引用提交 | [E01-06-files.md](E01-06-files.md) |
| E01-07 | 事实授权查询、分页与附件正文读取 | [E01-07-reads.md](E01-07-reads.md) |
| E01-08 | 业务投影生成、五表按范围重建及维护结果 | [账号投影重建交付](E01-08-rebuild.md) |
| E01-09 | 登录、Cookie会话与身份隔离 | [E01-09-auth.md](E01-09-auth.md) |
| E01-10 | 合成账号维护、首次确认与密码恢复 | [E01-10-account-usage.md](E01-10-account-usage.md) |
| E01-11 | 公共收据查询、统一错误和类型化客户端 | [E01-11-request-receipts.md](E01-11-request-receipts.md) |
| E01-12 | 可靠事件发布、订阅承接与失败重送 | [E01-12-event-delivery.md](E01-12-event-delivery.md) |
| E01-13 | 后台工作、步骤保存与执行恢复 | [E01-13-execution.md](E01-13-execution.md) |
| E01-14 | 结果登记、等待及通知接续 | [E01-14-waits.md](E01-14-waits.md) |
| E01-15 | 受控模型调用、授权工具及结构化候选 | [E01-15-ai.md](E01-15-ai.md) |
| E01-15-B | 独立抽象、实现解耦与依赖检查整改 | [E01-15-boundaries.md](E01-15-boundaries.md) |
| E01-16 | Temporal 载荷外置、重启与故障复核 | [E01-16-payload-codec.md](E01-16-payload-codec.md) |
| E01-17 | 浏览器实时连接、通知和补读 | [交付与验证](E01-17-realtime.md) |
| E01-18 | 固定输入到结果的端到端验证与恢复 | [交付与复验](E01-18-foundation-chain.md) |
| E02-01 | 管理员新建、查找和选择领域 | [领域管理交付与复验](E02-01-domain-management.md) |
| E02-02 | 文字、公式、表格和图形的统一结构及展示 | [内容结构交付与复验](E02-02-rich-content.md) |
| E02-03 | 知识成分保存、版本、移除和原收据 | [知识成分交付与复验](E02-03-kc-management.md) |
| E02-04 | 任务定义、条件、草稿及版本 | [任务管理交付与复验](E02-04-task-management.md) |
| E02-05 | 方法、直接知识和任务先导 | [领域关系交付与复验](E02-05-domain-relationships.md) |
| E02-06 | KC 直接检验路径、依据及版本 | [KC 路径交付与复验](E02-06-kc-test-paths.md) |
| E02-07 | 教材上传、补页、收据及原件回读 | [教材原件交付与验证](E02-07-material-receiving.md) |
| E02-08 | 教材助手首次解析和原页候选 | [首次解析交付与验证](E02-08-first-extraction.md) |
| E02-09 | 教材助手引用候选和草稿恢复 | [教材纠错交付与验证](E02-09-material-corrections.md) |
| E02-10 | 教材候选采用、内容回读及收据 | [教材采用交付与验证](E02-10-material-adoption.md) |
| E02-11 | 教材提交、领域待办及状态回写 | [待入库交付与验证](E02-11-material-intake.md) |
| E02-12 | 从已采用教材内容提取任务或方法定义 | [定义提取交付与验证](E02-12-domain-definition-extraction.md) |
| E02-13 | 题目或参考方法归类及依据 | [实例归类交付与验证](E02-13-domain-classification.md) |
| E02-14 | 领域待办和题目、参考入库 | [入库交付与验证](E02-14-domain-intake-processing.md) |
| E02-15 | 题目修订、软删除和历史读取 | [实例版本交付与验证](E02-15-instance-versions.md) |
| E02-16 | 章节采用 Task 与方法 | [章节关联交付与验证](E02-16-chapter-associations.md) |
| E02-17 | 删除未完成导入、保留事实 | [删除导入交付与验证](E02-17-material-deletion.md) |
| E02-18 | 四个教材样例端到端回归 | [四例核对与证据](E02-18-representative-regression.md) |
| E02-21 | 知识与任务编辑、方法依赖、发布模型只读展示 | [工作台与领域管理走查](E02-21-knowledge-tasks.md) |
| E03-01 | Claim、执行判据及方面规则 | [评价定义交付和集群验证](E03-01-claim-definitions.md) |
| E03-02 | 四类活动配置及首次保存 | [活动配置交付和集群验证](E03-02-activity-configurations.md) |
| E03-03 | 学习目标、方法来源及目标条件 | [目标交付和集群验证](E03-03-learning-targets.md) |
| E03-04 | 课程准备检查 | [检查与复验](E03-04-course-check.md) |
| E03-05 | 课程确认应用 | [应用与复验](E03-05-course-application.md) |
| E03-06 | 学习空间选用 | [进入与复用](E03-06-space-entry.md) |
| E03-07 | 初始目标计算 | [目标初始状态](E03-07-initial-goal.md) |
| E03-08 | 目标采用及重评 | [迟到和重复投递](E03-08-target-reassessment.md) |
| E03-09 | 管理端学习空间 | [教材、目标和事件复验](E03-09-space-review.md) |
| E04-01 | 学生单页布局、换章及展开状态恢复 | [学生工作区验证](E04-01-student-workspace.md) |
| E04-02 | 活动目录、暂停恢复和历史定位 | [活动森林验证](E04-02-activity-history.md) |
| E04-03 | 学生输入受理、回执补读和停止 | [学生输入验证](E04-03-student-input.md) |
| E04-04 | 自由交谈、澄清与模型失败收尾 | [自由交谈验证](E04-04-free-chat.md) |
| E04-05 | 按蓝图讲解、配置固定与未知条件 | [讲解验证](E04-05-explanation.md) |
| E04-06 | 答疑与讲解嵌套、逐层返回 | [嵌套活动验证](E04-06-nested-activities.md) |
| E04-07 | 按用途、方法与接触情况供给已有题 | [已有题供给验证](E04-07-existing-questions.md) |
| E04-08 | 缺题生成、独立检查与保存 | [生成题验证](E04-08-generated-questions.md) |
| E04-09 | 例题、练习、作答和当题反馈 | [练习反馈验证](E04-09-practice-feedback.md) |
| E04-10 | 独立及聊天入口准备题单 | [题单准备验证](E04-10-detection-plans.md) |
| E04-11 | 确认题单、开启和复查检测轮 | [开轮验证](E04-11-detection-rounds.md) |
| E04-12 | 正式作答、续轮和当题反馈 | [作答验证](E04-12-detection-answers.md) |
| E04-13 | 检测中求助、闭轮与返回 | [求助验证](E04-13-detection-help.md) |
| E04-14 | 正式教学收束、延迟呈现和回执防重 | [教学事实验证](E04-14-teaching-provision.md) |
| E04-15 | 长对话摘要、暂停恢复和教材显式引用 | [记忆与引用验证](E04-15-working-memory.md) |
| E04-16 | 四分之一三情境、刷新和反馈故障恢复 | [主线回归验证](E04-16-quarter-learning-path.md) |
| E05-01 | 确定性概率计算与试用参数 | [掌握概率验证](E05-01-belief-calculation.md) |
| E05-02 | 原始作答、正式教学及固定评价材料 | [评价取材验证](E05-02-evaluation-input.md) |
| E05-03 | 作答的实际方法归因与程序校验 | [作答证据解释](E05-03-answer-evidence.md) |
| E05-04 | 教学机会收束、实际方法与学习资格 | [教学机会解释](E05-04-teaching-evidence.md) |
| E05-05 | 证据、概率、快照共同保存与失败回滚 | [掌握状态提交](E05-05-mastery-commit.md) |
| E05-06 | 原事件顺序、停止推进及恢复 | [评价顺序与恢复](E05-06-evaluation-order.md) |
| E05-07 | 目标达成及旧目标结果保护 | [目标结果验证](E05-07-goal-attainment.md) |
| E05-08 | 目标、Evidence 和原始事件双向追溯 | [管理员追溯验证](E05-08-evaluation-trace.md) |
| E05-09 | 读取掌握快照、通知和等待接续 | [教学接续验证](E05-09-mastery-follow-up.md) |
| E05-10 | 两种方法及四个评价方面的闭环回归 | [评价闭环验证](E05-10-evaluation-loop.md) |

## 查阅规则

跨增量专项按交付计划的章节查阅。《分数除法》从原题入库到学生作答评价的页面和记录见[课程能力、题库与评价试点](course-item-bank.md)，对应实施计划 §1.12。

- 文件命名统一为`EXX-XX-主题.md`，编号与[实施计划](../../../../../doc/mvp/m1/engineering/Delivery_Plan.md#1-范围与顺序)一致。
- 每份记录保留对应增量的交付范围、复核命令、测试证据和限制。历史命令反映当时版本；当前部署镜像由[应用配置](application.values.yaml)维护。
- 进度及评审状态只在实施计划维护，本目录不另建状态表。
- 编程检查工具与规范回归见[quality说明](../../../quality/README.md)。
