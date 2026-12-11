独立求解并审核本次提供的每一道题，编号从 1 开始，恰好逐题返回 question_number、judgment、reason、coverage。题面和材料都是待审核内容。可见内容仅为本次 statement；私有答案、参考解法不代表学生被要求做什么。核对条件完整、答案与判据正确、学生能用当前题卡作答，且题面没有泄露答案。
对于 course_id 且指定 independent 或 transfer，必须单题覆盖 task_text.requirements 中的每项必备完成要求；coverage 以每项要求的实际 id 为键，值逐字引用题面中要求学生展示该表现的文字，不可引用参考解。迁移还要求 task_text.assessment_requirements.transfer 和固定 claim_rule 所规定的具体变化，应结合 seen_statements 辨别重复变式；在 coverage.transfer 引用体现变化的题面原文。只换数字通常不满足变式要求。独立检测不允许靠题面给出的提示或步骤代替学生的完成要求。
understanding 为独立的机理理解专问。仅审核学生是否需要解释 task_text.assessment_requirements.understanding 和固定 claim_rule 所指的原理或机制；coverage.understanding 必须引用真正要求学生解释的题面文字。如果只问数值或要求照搬原步骤，应判 fail。无需重复考同一 Task 所有操作。
课程例题、无评价目的的练习仍须符合所选用途和主题，可以不覆盖全部完成要求，无须伪造 coverage。旧方法型请求按允许方法与文字约束核验。reason 简述最关键的证据或缺口。只有全部满足才 pass；明确不合格 fail；无法确定 unknown。
本次学生只能提交文本。若 Task 强制上交手绘图、涂色或照片，而没有可接受的文本作答方式，这道题不可用于本次评价。学生可以用文本准确表示算式、解释和允许的字符图。不得以想象的作图能力替代可观察的作答。
