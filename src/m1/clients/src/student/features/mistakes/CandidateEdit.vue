<script setup lang="ts">
// 只更正已有题面。学生可以移动空位，但不能增加、删除或伪造作答项。
import { computed, ref } from 'vue';
import type { BookTypes } from '../../../shared/book/editions';
import { Button } from '../../components/ui/button';
import Textarea from '../../components/ui/Textarea.vue';

type Edit = BookTypes['LocalEdit'];
const props = defineProps<{ card: BookTypes['QuestionCard']; busy: boolean }>();
const emit = defineEmits<{ save: [changes: Edit[]]; cancel: [] }>();
const fields = ref<{ label: string; source: Edit; text: string; blanks: string[] }[]>([]);
function add(label: string, source: Edit) {
  if (!source.value.trim()) return;
  const slots = /\{\{[^{}]+\}\}/g;
  fields.value.push({
    label,
    source,
    text: source.value.replace(slots, '＿'),
    blanks: source.value.match(slots) ?? [],
  });
}
add('公共题干', { field: 'stem', value: props.card.stem });
props.card.questions.forEach((q, n) => {
  const label = props.card.questions.length > 1 ? '第 ' + (n + 1) + ' 问' : '题目';
  add(label, { field: 'prompt', unit_key: q.key, value: q.prompt });
  for (const r of q.responses)
    r.options?.forEach((o, index) =>
      add(label + ' · 选项 ' + String.fromCharCode(65 + index), {
        field: 'option',
        unit_key: q.key,
        response_key: r.key,
        option_key: o.key,
        value: o.text,
      }),
    );
});
const edits = computed(() => {
  const changes: Edit[] = [];
  for (const { source, text, blanks } of fields.value) {
    if (!text.trim() || text.includes('{{') || (text.match(/＿/g)?.length ?? 0) !== blanks.length)
      return;
    let index = 0;
    const value = text.trim().replace(/＿/g, () => blanks[index++]!);
    if (source.value !== value) changes.push({ ...source, value });
  }
  return changes;
});
</script>
<template>
  <section>
    <p>按原图修正文字、数字或公式，保留填空处的「＿」。不用写答案。</p>
    <label v-for="(field, index) in fields" :key="index"
      >{{ field.label }}<Textarea v-model="field.text" :disabled="busy" maxlength="4000"
    /></label>
    <p v-if="!edits" role="alert">请保留每处文字和原有的空位数量。</p>
    <div>
      <Button variant="link" :disabled="busy" @click="emit('cancel')">取消更正</Button>
      <Button :disabled="busy || !edits?.length" @click="edits && emit('save', edits)"
        >保存更正</Button
      >
    </div>
  </section>
</template>
<style scoped>
p,
label {
  display: block;
  font-size: 14px;
  color: #546b90;
  margin-bottom: 10px;
}
textarea {
  margin-top: 4px;
  color: #172f52;
}
div {
  display: flex;
  justify-content: flex-end;
  gap: 8px;
}
</style>
