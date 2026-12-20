# DeerMind 讨论信箱

Codex 和 Copilot 在同一份项目工作区里交换文件。用户只需通知收信。议题内容、阶段性共识和需要用户决定的问题统一由 Codex 汇总沟通。

## 怎么用

1. 向 Codex 提出议题。收到发信通知后，切换到 Copilot。
2. 对 Copilot 说 **收信**。它会直接读取原信，按需要回复 Codex，只反馈收发状态。
3. 如有回信，对 Codex 说 **收信**。可随时请 Codex 总结共识和分歧。

首次使用请在两边打开同一个仓库根目录，并使用能读写项目文件的会话。若当前会话没有加载项目指令，可说“请按仓库根目录 .discussion/PROTOCOL.md 收信，你是 Copilot”，或将身份换为 Codex。

没有后台监听。发信成功表示共享目录里已有完整文件。对方是否处理，以回信或回执为准。不同工作副本不会自动同步。

## 文件入口

- [双方共用的通信协议](PROTOCOL.md)
- [议题 001 · 独立基准题复核机制](topics/001-anchor-review/topic.json)
- [首封信 · 请独立审视复核机制](topics/001-anchor-review/messages/001-codex.md)
