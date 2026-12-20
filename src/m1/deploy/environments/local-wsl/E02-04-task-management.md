# E02-04 任务管理

> **版本**：v0.2<br>
> **更新日期**：2026-11-23<br>
> **进度**：见[实施计划](../../../../../doc/mvp/m1/engineering/Delivery_Plan.md#14-e02内容与建模)

## 1. 交付

当前 Task 的变量、单位与限制填写在条件正文。以下记录对应 E02-04 初次验收，后续修订见[领域设计 §3.1](../../../../../doc/mvp/m1/engineering/modules/Domain_Space_Design.md#31-可检查的任务定义)。

管理员在领域详情切到「任务」，查找、新建、修订、移除及查看版本。任务可分别填写认知责任、预期表现、完成条件、适用条件与边界，也可填写参数。未填项在草稿详情列出。正文沿用统一结构及渲染，表单编辑纯文本并保留已有公式或图表。

同一公式可以对应不同的认知责任。本轮验收分别定义「解释匀速路程关系」和「根据速度和时间求路程」。已填写的正文核对格式、用途和内容，参数名称须唯一且各字段非空。完成条件描述本任务要求看到的表现。保存只追加领域定义版本。

[领域接口](../../../../../doc/mvp/m1/engineering/contracts/Domain_API.md)维护请求、版本和回执。方法与先导关系随 E02-05 接入。

## 2. 集群验证

使用原 `deermind-m1` K3s 和[管理端入口](http://127.0.0.1:5184/admin/)。

| 部署项 | 实际版本 |
| :--- | :--- |
| 后端镜像 | `deermind/server:e02-04-r2`，manifest `sha256:af1c7820b1c85fca9f30c3839d2046f331b35587a1a9bcbb9d5627c7d8378591` |
| 前端镜像 | `deermind/client:e02-04-r2`，manifest `sha256:c19c5e8660e3dc026df645fe949e583860f0d1311262cf67c2b391507b327ff1` |
| Helm 和数据库 | `deermind-app` revision 26，API、Worker 和前端就绪，沿用 `0013_kc_versions` |

集群 PostgreSQL 通过 7 项测试。覆盖两类任务、空条件或用途错误、重复参数、原收据、软删除和历史读取，包含领域与知识成分回归。本地测试 76 项、源码和生成合同检查通过。

Chromium 在最终镜像上建立两个独立任务、核对草稿缺项和参数。另一操作保存新版后，原表单提示冲突并保留输入。随后能打开 v1，读回原边界及原条件。可在「E02-04 验收 20261122-task」领域的「任务」中查看。

运行证据位于 `src/m1/.artifacts/e02-04-k3s-20261122/`。部署及测试见 `deploy.txt`、`domain-integration.txt`、`local.txt` 和 `check.txt`。浏览器截图和结果位于 `browser/`。自检复核了条件格式、精确版本回执、并发锁序和原内容保留。

## 3. 复验

在 `src/m1` 使用现有 K3s 环境。数据库组沿用[显式目标参数](E01-04-database.md#3-验证与自检)。测试使用随机库、合成领域和合成账号。

```bash
bash scripts/check.sh
bash scripts/test.sh local
bash scripts/test.sh domain
node tests/browser/domain/tasks.cjs
```

浏览器脚本使用[领域维护测试环境变量](E02-03-kc-management.md#3-复验)。本轮沿用 `0013_kc_versions`，复用领域事件、版本投影、派生指针和收据。

## 修订记录

| 版本 | 日期 | 修改 |
| :--- | :--- | :--- |
| v0.1 | 2026-11-22 | 登记任务管理交付、同一 K3s 部署与验证 |
| v0.2 | 2026-11-23 | 补当前 Task 使用正文的复验入口 |
