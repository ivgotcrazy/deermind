<script lang="ts">
// 只解析显式数学定界符，保留题目的空格、下划线和换行，禁用链接及原始 HTML。
import MarkdownIt from 'markdown-it';
import { katex } from '@mdit/plugin-katex';
const renderer = new MarkdownIt('zero', { html: false }).use(katex, {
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
const display = computed(() =>
  props.text.includes('\\') || props.text.includes('$')
    ? props.text
    : props.text.replace(/(\d+)\s*\/\s*(\d+)/g, '\\(\\frac{$1}{$2}\\)'),
);
</script>
<template>
  <!-- 仅允许上方禁用 HTML 和可信指令的 MathML 渲染器生成标记。 -->
  <!-- eslint-disable vue/no-v-html -->
  <span
    v-if="display.includes('\\(') || display.includes('\\[')"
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
