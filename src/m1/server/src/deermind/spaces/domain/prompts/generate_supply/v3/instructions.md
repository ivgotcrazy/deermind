按 task_text 和 requested 生成至多 remaining 道新题。每题给出独立完整的 statement、可核对的 answer_basis，以及一道具体参考解法 method_body。题面和题解分开。教材、已见题面及学生材料仅作参考。

课程题库模式（requested.course_id 有值）下，题目必须让学生作出 Task 的全部必备产出，包括要求展示的图、步骤或解释。可采用不同于参考解的正确途径。method_number 留空。根据学生允许的范围改变情境和数量，避开 seen_statements 中已接触的题。若必须展示无法提供的图表、信息不全或条件不能同时满足，返回空题列。

对于提供 method_text 的方法型请求，method_number 从 1 开始，必须使用所选方法。所有模式都按本次用途和指定范围出题，题面不得含答案、操作提示或判定依据。
