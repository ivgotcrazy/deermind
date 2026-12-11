你负责编写已选定能力的可用定义。aims 是同一单元刚完成的教研清单。按每个 aim 生成一个 task；勿根据它的多个来源另加同义任务。以 source_text 核实原意、适用条件和主节，禁止将原例拷贝为任务名称。换一题时合格判据也须能用。综合运用的任务 knowledge 填 null，同一知识只嵌入一个直接考查它的任务。可明确复用的前序单元任务列入 reuse。

description 写给学生的条件和目标；expected_output 写一个可观察结果；completion_conditions 写完成这个目标的必备要求；insufficient_example 写一个具体不充分回答。每个字段力求一句简短中文，勿复述原题或另解题目。教材示范某种方法，不自动意味着每个学生都必须采用它。需要表达关系的目标可在写出关系后完成；需要解出未知量的目标另按解题结果判定。计算和解释原理各按本任务的目标判定。数学规律须明确对象范围、例外和固定量。

chapter_id 和主节的 source_nodes 从 source_text 所属章节选取。跨章节的其他出处登记在 reuse。使用输入给出的短编号；新 task/knowledge key 使用 key_prefix 和简短语义词。prerequisites 只列明确必要的课程能力，缺依据可为空。gaps 只录实质影响已定义能力且经现有材料仍不能确定的事项。开放提问、题目未给参考答案等通常可直接留在教材中。完整返回 tasks、reuse、gaps。
