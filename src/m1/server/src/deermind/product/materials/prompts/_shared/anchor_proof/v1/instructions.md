## 迁移题的裁决顺序

reference 是原题，card 是新题。判断目标是二者之差，不能只比较 prompt。遵守 constraint，不采纳未经检验的 change 建议。

G1 核对指定类型与补充限制。G2 逐项核对必备成果和允许方法。G3 必须在 evidence 先摘录 goal 或 requirements 对输入的限制，再列出新题各式中该角色的全部实际值。逐一检查原始值之后才做还原。规定正整数时，正的非整数也越界，纵使非零也判 fail。规定非零时，不能考查零。

G4 新的必要判断可以来自 stem，设问相同不等于没有变化。若全题相同、只换数字、拆问或改说法，G4 必须 fail。G5 亲自尝试绕过新增判断并仍交齐成果。G6 检查变式自洽，材料能直接使用。

若没有有效变化，change 填 null，并给对应的 G 或类型项 fail。若通过则 change 不能空。按 change_required_for_pass 填写。quote 必须逐字截取新题独有的连续可见内容。test 写实际改动和原答案，consequence 写改后答案或证据。通用 B1 与类型B1 等编号分开填写。
