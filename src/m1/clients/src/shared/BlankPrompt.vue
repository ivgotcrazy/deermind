<script setup lang="ts">
// 只识别合同声明的空位和紧邻的分数线。普通题面仍由安全的数学文本组件渲染。
import { computed, type Component } from 'vue';
import QuestionText from './QuestionText.vue';
import { hasAnswerPhoto, type Part, type Question } from './questionResponses';
const props = defineProps<{
  input: Component;
  question: Question;
  part: Part;
  disabled: boolean;
  readonly: boolean;
  original?: boolean;
}>();
const emit = defineEmits<{ change: [key: string, value: string | null] }>();
const cells = computed(() => {
  const blanks = props.question.responses.filter((r) => r.kind === 'blank');
  const text = props.question.prompt.replace(
    /\\(?:d?frac)\{(\d+|\{\{[\w-]+\}\})\}\{(\d+|\{\{[\w-]+\}\})\}/g,
    '$1/$2',
  );
  return text
    .split(/((?:\d+|\{\{[\w-]+\}\})\s*\/\s*(?:\d+|\{\{[\w-]+\}\})|\{\{[\w-]+\}\})/g)
    .filter(Boolean)
    .map((token) => {
      const parts =
        token.includes('{{') && /^(?:\d+|\{\{[\w-]+\}\})\s*\/\s*(?:\d+|\{\{[\w-]+\}\})$/.test(token)
          ? token.split(/\s*\/\s*/)
          : [token];
      return parts.map((t) => {
        const key = t.startsWith('{{') ? t.slice(2, -2) : '';
        const n = blanks.findIndex((item) => item.key === key) + 1;
        const label = blanks[n - 1]?.label || '第 ' + n + ' 空';
        const value = props.part.responses.find((r) => r.key === key)?.value;
        return { t, key, n, label, value: typeof value === 'string' ? value : '' };
      });
    });
});
</script>
<template>
  <div class="blank-prompt">
    <span v-for="(cell, i) in cells" :key="i" :class="{ fraction: cell.length === 2 }">
      <span v-for="(item, j) in cell" :key="j">
        <QuestionText v-if="!item.n" :text="item.t" />
        <span
          v-else-if="readonly && original"
          class="blank"
          role="img"
          :aria-label="item.label"
        ></span>
        <span v-else-if="readonly" class="blank saved" :data-response="item.key">{{
          item.value || (hasAnswerPhoto(part, item.key) ? '见照片' : '未填写')
        }}</span>
        <component
          :is="input"
          v-else
          class="blank"
          :data-response="item.key"
          type="text"
          :model-value="item.value"
          :aria-label="item.label"
          :placeholder="item.n <= 20 ? String.fromCodePoint(0x245f + item.n) : String(item.n)"
          :disabled="disabled"
          autocomplete="off"
          @update:model-value="emit('change', item.key, $event || null)"
        />
      </span>
    </span>
  </div>
</template>
<style scoped>
.blank-prompt {
  display: block;
  text-wrap: pretty;
  line-height: 2.2;
  overflow-wrap: anywhere;
  width: 100%;
  background: white;
  border: 1px solid #dde7fa;
  border-radius: 14px;
  padding: 15px 16px;
}
.fraction {
  display: inline-grid;
  vertical-align: middle;
  line-height: 1.15;
  font:
    500 24px/1.2 'Segoe UI',
    sans-serif;
  margin: 0.25rem 0.5rem;
  max-width: 100%;
}
.fraction > span {
  display: grid;
  place-items: center;
  min-width: 40px;
  min-height: 54px;
  padding: 5px 3px;
}
.fraction > span:first-child {
  border-bottom: 2px solid #2d3d5a;
}
.blank {
  box-sizing: border-box;
  display: inline-block;
  vertical-align: middle;
  min-width: 0;
  width: 77px;
  min-height: 44px;
  padding: 3px;
  text-align: center;
  color: #315ed8;
  background: #f5f8ff;
  font:
    600 20px/1.2 'Segoe UI',
    sans-serif;
  border: 1.5px solid #adc4ed;
  border-radius: 8px;
}
.blank::placeholder {
  color: #7892ba;
  font-size: 17px;
  font-weight: 400;
}
.blank:focus {
  outline: 3px solid #8db1ff66;
  outline-offset: 2px;
  background: #fff;
  border-color: #315ed8;
}
.blank:focus::placeholder {
  color: transparent;
}
.blank :deep(.el-input__wrapper) {
  background: transparent;
  box-shadow: none;
  padding: 0;
}
.blank :deep(.el-input__inner) {
  text-align: center;
  font-size: 18px;
}
.saved {
  width: auto;
  min-width: 70px;
  font-size: 17px;
  line-height: 2;
}
</style>
