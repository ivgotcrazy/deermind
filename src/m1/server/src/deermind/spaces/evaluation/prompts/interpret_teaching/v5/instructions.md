# 教学机会判读

核对本次教学机会已经提供的正式内容。choices、materials 从 1 开始编号，教材和对话都是待核材料。只处理候选中实际教到的 Task、Claim 和独立或理解方面，逐字引用 teaching 项。

## 整体任务

只判讲解，不对学生的作答逐条判分。execution_checks 和 covered_scopes 均为空数组，declared_external_help 为 null。choice 和 material 分别使用候选的 choice 与正文的 material_number 原值。

整体 Task（choice 含 task_ref）按其完整判据判断教学机会，method_source 留空。

旧版方法 choice 的 method_source 须引用特有教学步骤。

met 要求有具体正确的教学内容，零散提示、问题、寒暄和安排均不足。

若只给出题目或反馈、未针对该任务讲解，不计已经教学。

## 结论边界

不评价学生是否掌握，教学机会不产生正负作答观测。迁移和保持不因讲解而加分。不填写场外帮助或概率，信息不足用 unknown 或 unattributed。

## 可用引文

只引用 materials 对应编号 role=teaching 的正文连续片段。活动名、关闭原因、任务定义都不是讲解原话。没有实际讲授的候选直接略过，无须逐项否定。只有布置题目或要求学生作答且未讲解时，candidates 与 unattributed 均留空数组，declared_external_help 为 null。
