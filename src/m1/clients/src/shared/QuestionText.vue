<script lang="ts">
// 仅启用表格和数学公式，保留题目的空格、下划线和换行，禁用链接及原始 HTML。
import MarkdownIt from 'markdown-it';
import { katex } from '@mdit/plugin-katex';
import { formulaText } from './content/formulaText';
const renderer = new MarkdownIt('zero', { html: false }).enable('table').use(katex, {
  delimiters: 'all',
  output: 'mathml',
  trust: false,
  maxExpand: 150,
  maxSize: 8,
});
</script>
<script setup lang="ts">
import { computed } from 'vue';
const props = defineProps<{ text: string }>();
const display = computed(() => {
  const text = formulaText(props.text);
  return text.includes('\\') || text.includes('$')
    ? text
    : text.replace(/(\d+)\s*\/\s*(\d+)/g, '\\(\\frac{$1}{$2}\\)');
});
const table = computed(() => {
  if (!/^ {0,3}(?:\|[ \t]*)?:?-+:?[ \t]*\|[ \t]*:?-+:?/m.test(display.value)) return '';
  const html = renderer.render(display.value);
  return html.includes('<table>') ? html : '';
});
</script>
<template>
  <!-- 仅允许上方禁用 HTML 和可信指令的 MathML 渲染器生成标记。 -->
  <!-- eslint-disable vue/no-v-html -->
  <div v-if="table" class="formula tabular" v-html="table"></div>
  <span
    v-else-if="display.includes('\\(') || display.includes('\\[') || display.includes('$')"
    class="formula"
    v-html="renderer.renderInline(display.replaceAll('\\[', '\\(').replaceAll('\\]', '\\)'))"
  ></span
  ><span v-else class="formula">{{ display }}</span>
  <!-- eslint-enable vue/no-v-html -->
</template>
<style scoped>
.formula {
  white-space: pre-wrap;
  overflow-wrap: anywhere;
}
.tabular {
  max-width: 100%;
  overflow-x: auto;
  white-space: normal;
}
.tabular :deep(p) {
  white-space: pre-wrap;
  margin: 0.35em 0;
}
.tabular :deep(table) {
  border-collapse: collapse;
  margin-block: 0.65em;
}
.tabular :deep(th),
.tabular :deep(td) {
  border: 1px solid currentColor;
  min-width: 2.4em;
  padding: 0.28em 0.6em;
  text-align: center;
  overflow-wrap: normal;
}
.formula :deep(math) {
  overflow: visible;
  font-size: 1.1em;
  math-style: normal;
}
.formula :deep(.katex) {
  display: inline-block;
  max-width: 100%;
  vertical-align: middle;
  padding: 0.24em 0.08em;
  overflow-x: auto;
  overflow-y: hidden;
  line-height: 1.65;
}
</style>
