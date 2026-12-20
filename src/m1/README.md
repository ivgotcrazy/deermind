# DeerMind M1 工程

> **版本**：v0.2<br>
> **状态**：工程入口，第一单元试点已部署，整册验收见实施计划<br>
> **维护与评审**：Codex 整理，用户评审<br>
> **写作规范**：[工程设计规范](../../doc/top/DeerMind_System_Design_Writing_Standard.md)<br>
> **更新日期**：2026-12-20<br>
> **修订说明**：同步 M1 目录调整后的文档引用。<br>

从[课程模型与用题](../../doc/mvp/m1/design/Content_and_Model_Reference.md)和[实施计划 §1.12](../../doc/mvp/m1/engineering/Delivery_Plan.md#112-课程能力题库与评价)进入当前 M1。两个浏览器入口共用服务端和接口合同。部署批次的实际结果见[第一单元重建](deploy/environments/local-wsl/evidence/task-assessment/course-bank-rebuild.md)，[实现差异](../../doc/mvp/m1/validation/Design_Implementation_Gaps.md)另列待复验事项。

应用遵循[编程规范](../../doc/mvp/m1/engineering/standards/Coding_Standard.md)。E01-03的安装、启动、复核和自检见[应用交付](deploy/environments/local-wsl/E01-03-application.md)，检查工具见[quality说明](quality/README.md)。E01-04的迁移命令、范围和验证见[数据库交付](deploy/environments/local-wsl/E01-04-database.md)；E01-05的事务测试、实施范围和复核见[原子保存交付](deploy/environments/local-wsl/E01-05-facts.md)。

| 目录 | 用途 |
| :--- | :--- |
| `scripts/check-target.sh` | 只读检查指定集群、命名空间和节点就绪情况 |
| `scripts/deploy.sh` | 显式目标下部署一个Helm release，不自动执行迁移或删库 |
| `scripts/check.sh` / `scripts/test.sh` | 静态检查、本地正反样例及显式目标回归 |
| `quality/` | 独立开发检查依赖、规则和版本锁；不包含应用 |
| `server/` | 唯一Python安装包、uv锁文件及严格类型测试 |
| `clients/` | Vue双入口、共享组件与样式、npm锁文件 |
| `contracts/generated/http/` | 实际FastAPI生成的OpenAPI快照及自动生成的TypeScript类型 |
| `deploy/images/` / `scripts/build-app.sh` | 锁定基础镜像和仅产物构建入口 |
| `deploy/helm/` | 基础组件、自有应用及显式初始化Job |
| `server/migrations/` | 单一业务库迁移链，随后端wheel发布 |
| `tests/migrations/` | 临时数据库中的升级、原子提交、防重、回滚、权限和服务启动测试 |
| `tests/deployment/` | 目标检查、组件重启持久化、权限及共享卷测试 |
| `deploy/components/manifest.yaml` | 本批实际安装版本、来源与文件校验值 |
| `deploy/environments/local-wsl/` | 本机初始化与复核说明 |
| `.artifacts/` | 本机测试输出，不提交凭据或大文件 |

基础组件：[部署与复核](deploy/environments/local-wsl/E01-02-components.md)。

初版认证参数、复核命令及结果见[登录交付](deploy/environments/local-wsl/E01-09-auth.md)。

开始使用：[本机环境说明](deploy/environments/local-wsl/README.md)。脚本在 WSL/Linux 执行；Windows 不另实现一套部署逻辑。

安装检查工具后，在本目录执行：

```bash
bash scripts/check.sh
bash scripts/test.sh local
```

## 修订记录

| 版本 | 日期 | 修改 |
| --- | --- | --- |
| v0.1 | 2026-12-11 | 补登记当前工程入口，关联课程模型、部署验证与实现差异。 |
| v0.2 | 2026-12-20 | 同步 M1 目录调整后的文档引用。 |
