<script setup lang="ts">
// 整题预览，只传学生可见的素材和作答要求。
import { computed } from 'vue';
import { ElButton, ElInput } from 'element-plus';
import type { BookTypes } from '../../../shared/book/editions';
import DeliveredQuestion from '../../../shared/DeliveredQuestion.vue';
import { imageStatus } from './modelEditing';
const props = defineProps<{
  content: BookTypes['BankItemView']['content'];
}>();
const units = computed(() => props.content.units ?? []);
function pics(key?: string) {
  return (props.content.pictures ?? [])
    .filter((p) => (p.unit_key || undefined) === key)
    .map(({ usage, jpeg }) => ({ usage, jpeg }));
}
const card = computed(() => ({
  question_type: props.content.question_type!,
  stem: props.content.statement,
  pictures: pics(),
  questions: units.value.map((u) => ({
    key: u.key,
    responses: u.responses ?? [],
    prompt: u.prompt,
    draw: u.draw ?? false,
    pictures: pics(u.key),
  })),
}));
const blocked = computed(
  () =>
    props.content.missing_materials?.length ||
    !props.content.question_type ||
    !units.value.length ||
    units.value.some((u) => imageStatus(props.content, u.key) !== 'text'),
);
</script>
<template>
  <div class="preview">
    <section>
      <span>学生实际看到的内容 · 整题出示，一次提交</span>
      <div class="sheet">
        <p v-if="blocked" role="alert">
          {{
            content.missing_materials?.join('；') ||
            (!content.question_type
              ? '请先补全各问作答项。'
              : '配图尚未确认或缺失，请先核对题目内容。')
          }}
        </p>
        <DeliveredQuestion v-else preview :card="card" :button="ElButton" :field="ElInput" />
      </div>
    </section>
  </div>
</template>
<style scoped>
.preview {
  display: grid;
  grid-template-columns: minmax(0, 1fr);
  background: #f5f8fa;
  min-height: 420px;
}
p[role='alert'] {
  color: #924817;
  background: #fff6eb;
}
section {
  padding: 24px;
  min-width: 0;
  color: #55706b;
}
.sheet {
  border: 1px solid #dbe6df;
  background: white;
  border-radius: 12px;
  padding: 20px 24px;
  margin: 12px 0;
}
@media (max-width: 740px) {
  .preview {
    grid-template-columns: 100%;
  }
  section,
  .sheet {
    padding: 10px;
  }
}
</style>
