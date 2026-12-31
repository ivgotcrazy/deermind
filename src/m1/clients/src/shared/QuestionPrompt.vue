<script setup lang="ts">
// 一问内的列举只影响排版。题卡、答案和反馈仍使用原小问的 key 和原文。
import { computed } from 'vue';
import QuestionText from './QuestionText.vue';

const props = defineProps<{ text: string }>();
const group = computed(() => {
  const text = props.text.trim();
  // 表格和多行公式整体交给题面渲染器。
  if (/[|]|\\\[|\$\$/.test(text)) return;
  const rows = text.split(/\r?\n/);
  const marker = /^\s*[-•]\s+/;
  const start = rows.findIndex((row) => marker.test(row));
  if (start >= 0) {
    let end = start;
    while (end < rows.length && marker.test(rows[end]!)) end++;
    if (end - start < 2 || rows.slice(end).some((row) => marker.test(row))) return;
    return {
      intro: rows.slice(0, start).join('\n').trim(),
      items: rows.slice(start, end).map((row) => row.replace(marker, '')),
      tail: rows.slice(end).join('\n').trim(),
    };
  }
  // 已入库的连续追问没有列表标记，只处理冒号引出、分号并列的同类问句。
  if (rows.length !== 1 || /\\|\$/.test(text)) return;
  const match = /^(.+?：)((?:为什么|如何|怎样).+?[。？])(.*)$/.exec(text);
  if (!match) return;
  const items = match[2]!.split(/(?<=；)/);
  if (items.length < 2 || !items.every((item) => /^\s*(为什么|如何|怎样)/.test(item))) return;
  return { intro: match[1]!, items, tail: match[3]! };
});
</script>
<template>
  <QuestionText v-if="!group" :text="text" />
  <div v-else class="grouped">
    <QuestionText v-if="group.intro" :text="group.intro" />
    <ul>
      <li v-for="(item, index) in group.items" :key="index"><QuestionText :text="item" /></li>
    </ul>
    <QuestionText v-if="group.tail" :text="group.tail" />
  </div>
</template>
<style scoped>
.grouped {
  display: grid;
  gap: 8px;
  min-width: 0;
}
ul {
  margin: 0;
  padding-inline-start: 1.25em;
  list-style: disc;
}
li + li {
  margin-top: 6px;
}
li::marker {
  color: #315ed8;
}
</style>
