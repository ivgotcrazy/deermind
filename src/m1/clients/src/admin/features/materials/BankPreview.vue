<script setup lang="ts">
// 预览、供题按相同的前问顺序展开。只传学生可见的素材和作答要求。
import { computed, ref } from 'vue';
import { ElButton, ElInput } from 'element-plus';
import type { BookTypes } from '../../../shared/book/editions';
import DeliveredQuestion from '../../../shared/DeliveredQuestion.vue';
import { imageStatus } from './modelEditing';
const props = defineProps<{
  content: BookTypes['BankItemView']['content'];
  unitKey?: string;
  formatMath?: boolean;
}>();
const chosen = ref('');
const units = computed(() => props.content.units ?? []);
const choice = computed(() => props.unitKey || chosen.value);
const included = computed(() => {
  if (!choice.value) return units.value;
  const keys = new Set([choice.value]);
  for (const u of [...units.value].reverse())
    if (keys.has(u.key)) u.depends_on?.forEach((k) => keys.add(k));
  return units.value.filter((u) => keys.has(u.key));
});
function pics(key?: string) {
  return (props.content.pictures ?? [])
    .filter((p) => (p.unit_key || undefined) === key)
    .map(({ usage, jpeg }) => ({ usage, jpeg }));
}
const card = computed(() => ({
  stem: props.content.statement,
  pictures: pics(),
  questions: included.value.map((u) => ({
    key: u.key,
    prompt: u.prompt,
    draw: u.draw ?? false,
    pictures: pics(u.key),
  })),
}));
const blocked = computed(
  () =>
    props.content.missing_materials?.length ||
    !included.value.length ||
    included.value.some((u) => imageStatus(props.content, u.key) !== 'text'),
);
const index = (key: string) => units.value.findIndex((u) => u.key === key) + 1;
</script>
<template>
  <div class="preview">
    <aside>
      <h3>出题范围</h3>
      <template v-if="!unitKey"
        ><ElButton native-type="button" :aria-pressed="!chosen" @click="chosen = ''">整题</ElButton
        ><template v-if="units.length > 1"
          ><ElButton
            v-for="(u, n) in units"
            :key="u.key"
            native-type="button"
            :aria-pressed="chosen === u.key"
            @click="chosen = u.key"
          >
            第 {{ n + 1 }} 问
          </ElButton></template
        ></template
      >
      <p v-if="choice && included.length > 1">
        依赖前问，已一并带入第
        {{
          included
            .slice(0, -1)
            .map((u) => index(u.key))
            .join('、')
        }}
        问。
      </p>
      <p v-else-if="units.length > 1">
        {{ choice ? '此问可单独出题。' : '各问共用的条件只展示一次。' }}
      </p>
      <p v-else>本题的作答要求一起出示，一次提交。</p>
    </aside>
    <section>
      <span>学生实际看到的内容</span>
      <div class="sheet">
        <p v-if="blocked" role="alert">
          {{ content.missing_materials?.join('；') || '配图尚未确认或缺失，请先核对题目内容。' }}
        </p>
        <DeliveredQuestion
          v-else
          :key="choice"
          preview
          :card="card"
          :button="ElButton"
          :field="ElInput"
        />
      </div>
    </section>
  </div>
</template>
<style scoped>
.preview {
  display: grid;
  grid-template-columns: 240px minmax(0, 1fr);
  background: #f5f8fa;
  min-height: 420px;
}
aside {
  padding: 20px;
  background: white;
  border-right: 1px solid #e2e7ee;
}
h3 {
  font-size: 16px;
  margin: 0 0 14px;
}
button {
  height: auto;
  justify-content: flex-start;
  display: flex;
  align-items: center;
  gap: 9px;
  width: 100%;
  border: 1px solid #dbe3ed;
  padding: 11px;
  border-radius: 7px;
  background: white;
  margin: 9px 0;
  cursor: pointer;
}
button:before {
  content: '';
  width: 14px;
  height: 14px;
  border: 1px solid #aabae0;
  border-radius: 50%;
  box-sizing: border-box;
}
button[aria-pressed='true'] {
  border-color: #416bdf;
  color: #204dc4;
  background: #f3f7ff;
}
button[aria-pressed='true']:before {
  border: 4px solid #2853d8;
}
p {
  padding: 12px;
  line-height: 1.75;
  background: #f3f7ff;
  border-radius: 7px;
  color: #415777;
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
  aside,
  section,
  .sheet {
    padding: 10px;
  }
  button {
    display: inline-flex;
    width: auto;
    margin: 4px;
  }
}
</style>
