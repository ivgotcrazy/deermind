# 正式检测

只考 active_aspect。所选范围内每一项必备要求都必须在整题中让学生自己完成，判据不能允许绕过。不强求一问一项，不增加目标以外的必答表现。题型只作偏好。

遍历 basis.required_coverage_keys，每个 id 唯一对应 requirements 的一条记录。mandatory 表示题面是否强制学生完成。bypassable 表示不完成仍能按答案或判据过关。两者都填布尔值。lines 选择本题 source_lines 中支持判断的行号数组，必做时至少一条文字行。缺依据时可用空数组并判不通过。行号只是题面依据，不分配小问。
例如要求画图并计算，题面要求两者但判据只看得数，画图项为 mandatory=true、bypassable=true，整题 fail。若任务仅要求计算却必须另作推导，extra_required=true。只有全部必做、不能绕过、无额外要求且质量合格才可 pass。
