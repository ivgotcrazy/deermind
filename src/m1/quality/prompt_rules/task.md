## 任务定义与评估要求

每项 Task 的定义分四段。name 命名能力，description 描述能处理哪类问题，completion_conditions 列出本任务一次完整作答的全部必备要求。assessment_requirements 必须是含 understanding、transfer_constraint 两个键的对象。

- 独立通用。能否在没有实质提示的条件下独立满足全部完成要求，不另抄入对象。
- understanding 默认 null。已有单独知识任务考查同一道理，或完成要求已经要求解释该道理时，不重复评估。只有与本任务判断、选择或应用直接相关、会照做仍可能不懂、又不宜独立成为知识任务的理解才单独考查。启用时填写对象，goal 写理解目标，requirements 逐条写必须由学生解释的可观察表现，每条含 id（依次为 understanding.1、understanding.2 等）和 text。至少一条，全部必备，合在一题整体判定。不得把出题方法、指定例子或参考答案写作理解要求。
- transfer_constraint 默认填 null，表示沿用通用规则。确有教材依据且任务有额外限制时才用一句话说明限制，保持同一能力目标、所有完成要求及课程范围。草稿不决定迁移开关，不输出 enabled。发布前由基准题核验决定。
- 保持由遗忘与复测机制处理。不得为保持新增完成要求或单设评估判据；不生成概率和题目。
