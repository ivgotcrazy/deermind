<script setup lang="ts">
// 按解析结果展示导师文字、示意分数和图表，未解析图形保留原文。
import { computed } from 'vue';
import ContentChart from '../../../shared/content/ContentChart.vue';
import { readTutorText } from './tutorMarkdown';

const { text } = defineProps<{ text: string }>();
const passages = computed(() => readTutorText(text));
</script>

<template>
  <div class="tutor-reading">
    <template v-for="(part, index) in passages" :key="index">
      <!-- eslint-disable-next-line vue/no-v-html -- 仅渲染 readTutorText 生成的片段；更换渲染器时须复核 HTML 转义及公式信任设置。 -->
      <div v-if="part.kind === 'prose'" class="reading-prose" v-html="part.html"></div>
      <figure v-else-if="part.kind === 'fraction'" class="fraction">
        <figcaption>{{ part.caption }}</figcaption>
        <div class="segments" aria-hidden="true">
          <span v-for="n in part.total" :key="n" :class="{ taken: n <= part.taken }"></span>
        </div>
        <span class="parts-label">共 {{ part.total }} 等份，取其中 {{ part.taken }} 份</span>
      </figure>
      <ContentChart
        v-else-if="part.kind === 'bars'"
        class="reading-chart"
        fit-width
        :chart="part.chart"
        :table="part.table"
      />
      <figure v-else class="unplotted">
        <figcaption>图示原始数据</figcaption>
        <p>{{ part.source }}</p>
      </figure>
    </template>
  </div>
</template>

<style scoped>
.tutor-reading {
  display: grid;
  gap: 1rem;
  min-width: 0;
  max-width: min(100%, 42em);
  font: var(--study-font-body);
  overflow-wrap: anywhere;
}
.tutor-reading > *,
.reading-prose > :deep(*) {
  min-width: 0;
  margin: 0;
}
.reading-prose {
  display: grid;
  gap: 0.65em;
}
.reading-prose :deep(p) {
  margin: 0;
  font: inherit;
  white-space: normal;
}
.reading-prose :deep(:is(h1, h2, h3, h4, h5, h6)) {
  margin: 0.7em 0 -0.25em;
  font: var(--study-font-section);
}
.reading-prose :deep(:is(h1, h2, h3, h4, h5, h6):first-child) {
  margin-top: 0;
}
.reading-prose :deep(strong) {
  color: var(--foreground);
  font-weight: 680;
}
.reading-prose :deep(:is(ol, ul)) {
  padding-inline-start: 1.65em;
}
.reading-prose :deep(ol) {
  list-style: decimal;
}
.reading-prose :deep(ul) {
  list-style: disc;
}
.reading-prose :deep(li + li) {
  margin-top: 0.35em;
}
.reading-prose :deep(li::marker) {
  color: var(--primary);
  font-weight: 600;
}
.reading-prose :deep(blockquote) {
  border-inline-start: 2px solid var(--primary);
  padding-inline-start: 0.875rem;
}
.reading-prose :deep(.reading-table),
.reading-prose :deep(pre),
.reading-prose :deep(.katex-display) {
  max-width: 100%;
  min-width: 0;
  overflow-x: auto;
}
.reading-prose :deep(table) {
  width: 100%;
  border-collapse: collapse;
  font: var(--study-font-ui);
}
.reading-prose :deep(:is(th, td)) {
  text-align: start;
  vertical-align: top;
  min-width: 5em;
  padding: 0.55rem 0.75rem;
  border-bottom: 1px solid var(--border);
}
.reading-prose :deep(th) {
  background: var(--muted);
  font-weight: 600;
}
.reading-prose :deep(.reading-equation),
.reading-prose :deep(math[display='block']) {
  display: block;
  overflow-x: auto;
  padding-block: 0.4em;
  text-align: start;
}
.fraction,
.reading-chart,
.unplotted {
  border-inline-start: 2px solid var(--primary);
  background: var(--muted);
  padding: 0.8rem 1rem;
}
.fraction {
  display: grid;
  gap: 0.55rem;
}
figcaption {
  font: var(--study-font-section);
}
.segments {
  display: flex;
  gap: 2px;
  max-width: 24rem;
  padding: 2px;
  border: 1px solid var(--primary);
  border-radius: 4px;
}
.segments span {
  flex: 1;
  height: 1.15rem;
  border: 1px solid var(--border);
  background: var(--background);
}
.segments .taken {
  background: var(--primary);
  border-color: var(--primary);
}
.parts-label {
  color: var(--muted-foreground);
  font: var(--study-font-meta);
}
.unplotted p {
  white-space: pre-wrap;
}
</style>
