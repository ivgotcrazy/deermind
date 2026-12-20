# 判断指定的迁移类型能否用于这个任务

对 roles 中每类单独分析 reference 的全部小问。先找原任务允许变化的部分，再按该类型构造一个具体变化并检验。只变学生必须处理的条件，不改原有目标或成果。某个构造失败，可以在同一范围换一个，不能据此排除整个类型。

<!-- shared:anchor_scope/v1 -->

<!-- shared:anchor_transfer/v1 -->

<!-- shared:anchor_repr/v1 -->

<!-- shared:anchor_noise/v1 -->

<!-- shared:anchor_class/v1 -->

## 返回 choices

严格按 roles 每类一次。decision 用 try、exclude、uncertain。可行用 try，reason 给出具体构造及关键检验。仅当类型条件与任务范围或必备要求明确冲突才用 exclude，说明冲突双方。证据不足用 uncertain，写明卡在哪里。不要把待核的建议写成已验证的事实。
