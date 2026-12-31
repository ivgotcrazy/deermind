<script setup lang="ts">
// 直接编辑所在输入框的选区，走原有 input 事件保存草稿，避免不同小问共享光标。
import { Calculator, Delete } from '@lucide/vue';
import { ref } from 'vue';
import { Button } from '../../components/ui/button';
const props = defineProps<{
  field: () => HTMLTextAreaElement | HTMLInputElement | undefined;
  disabled?: boolean;
}>();
const open = ref(false);
function insert(key: string) {
  const field = props.field();
  if (!field || field.disabled || props.disabled) return;
  let start = field.selectionStart;
  const end = field.selectionEnd;
  if (start === null || end === null) return;
  const value = field.value;
  if (key === '退格' && start === end)
    start -= Array.from(value.slice(0, start)).at(-1)?.length ?? 0;
  const text = key === '退格' ? '' : key === '分数' ? '/' : key;
  if (field.maxLength >= 0 && value.length - end + start + text.length > field.maxLength) return;
  field.setRangeText(text, start, end, 'end');
  field.dispatchEvent(new Event('input', { bubbles: true }));
  field.focus({ preventScroll: true });
}
</script>
<template>
  <div class="math-tools" @keydown.esc.stop="open = false">
    <Button
      type="button"
      variant="ghost"
      :aria-expanded="open"
      :disabled="disabled"
      @click="open = !open"
      ><Calculator />数学键盘</Button
    >
    <div v-if="open" class="pad" role="group" aria-label="数学键盘">
      <Button
        v-for="key in [
          '1',
          '2',
          '3',
          '+',
          '−',
          '×',
          '÷',
          '4',
          '5',
          '6',
          '(',
          ')',
          '<',
          '>',
          '7',
          '8',
          '9',
          '0',
          '.',
          '=',
          '分数',
          '退格',
        ]"
        :key="key"
        type="button"
        :disabled="disabled"
        :aria-label="key"
        variant="ghost"
        @pointerdown.prevent
        @click="insert(key)"
        ><Delete v-if="key === '退格'" /><template v-else>{{ key }}</template></Button
      >
      <Button type="button" variant="ghost" @click="open = false">收起</Button
      ><small>分数用 / 表示，如 3/4</small>
    </div>
  </div>
</template>
<style scoped>
.math-tools {
  color: #435a82;
}
.math-tools > button {
  padding: 0 4px;
  min-height: 36px;
}
.pad {
  display: grid;
  grid-template-columns: repeat(7, minmax(0, 1fr));
  gap: 5px;
  margin-block: 6px;
}
.pad button {
  background: #edf3ff;
  color: #234cb2;
  border-radius: 9px;
  min-height: 38px;
  padding: 0;
  font-size: 16px;
}
.pad button:hover {
  background: #dbe8ff;
}
.pad button:last-of-type {
  grid-column: span 2;
}
.pad small {
  grid-column: span 4;
  align-self: center;
  font-size: 12px;
}
.math-tools:has(.pad) {
  flex: 1 0 100%;
}
</style>
