# 从任务限制出发，判断每个指定类型是否值得尝试

<!-- shared:anchor_scope/v1 -->

只为 roles 列出的每个类型返回一条 choices。分别对照 reference 整卡与 constraint。reason 写出“原任务允许什么、拟改变什么、变前和变后分别须做什么”。三项须能相互核对。

<!-- shared:anchor_transfer/v1 -->

<!-- shared:anchor_repr/v1 -->

<!-- shared:anchor_noise/v1 -->

<!-- shared:anchor_class/v1 -->

## 决定

每类先找合法实例，decision 再按下列条件选择。
- try 要求已有可复算的可行构造。A 遮住关系后信息确实丢失。B 两个条件必须竞争同一位置。原式已给、只在旁边加说明不成立。C 必须写出原卡成立的简化法在新输入第一次失效的位置。
- exclude 只在原任务的必要限制与类型的必要条件有明确冲突时使用。一个失败例子不足以排除整个类型。
- uncertain 用于尚未找到可行例子又没有排除依据，写明缺哪个检验。不得用越界来凑 try。若要求正整数，改成非整数不合法。若要求非零，改成零也不合法。改成辨错、解释为什么条件失效、改变原本所求，都不是合法变化。

<!-- shared:anchor_exclusion/v1 -->
