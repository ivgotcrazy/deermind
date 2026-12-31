<script setup lang="ts">
import type { Component } from 'vue';
import { Check, X } from '@lucide/vue';
import QuestionText from './QuestionText.vue';
import { responseKinds, type Response, type Value } from './questionResponses';
const props = defineProps<{
  item: Response;
  button: Component;
  preview?: boolean;
  value: Value;
  disabled: boolean;
}>();
const emit = defineEmits<{ change: [value: Value] }>();

function selected(key: string) {
  return Array.isArray(props.value) ? props.value.some((v) => v === key) : props.value === key;
}
function toggle(key: string) {
  if (props.item.kind === 'single') {
    emit('change', selected(key) ? null : key);
    return;
  }
  // 多选提交按题面排序，取消最后一个选项即留空。
  const keys = (props.item.options ?? [])
    .filter((o) => selected(o.key) !== (o.key === key))
    .map((o) => o.key);
  emit('change', keys.length ? keys : null);
}
</script>
<template>
  <div class="choices" :class="item.kind" role="group" :aria-label="responseKinds[item.kind]">
    <template v-if="item.kind === 'boolean'">
      <component
        :is="button"
        v-for="b in [true, false]"
        :key="String(b)"
        :type="preview ? undefined : 'button'"
        :disabled="disabled"
        :aria-pressed="b === value"
        @click="emit('change', b === value ? null : b)"
      >
        <component :is="b ? Check : X" :size="22" />{{ b ? '正确' : '错误' }}
      </component>
    </template>
    <template v-else>
      <component
        :is="button"
        v-for="(o, i) in item.options"
        :key="o.key"
        :type="preview ? undefined : 'button'"
        :disabled="disabled"
        :aria-pressed="selected(o.key)"
        @click="toggle(o.key)"
      >
        <span class="letter">{{ String.fromCharCode(65 + i) }}</span>
        <QuestionText :text="o.text" />
        <Check v-if="selected(o.key)" class="check" :size="18" />
      </component>
    </template>
  </div>
</template>
<style scoped>
.choices {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 10px;
  min-width: 0;
}
.choices button {
  display: flex;
  width: 100%;
  height: auto;
  margin: 0;
  box-shadow: none;
  align-items: center;
  text-align: left;
  min-width: 0;
  cursor: pointer;
  gap: 11px;
  border: 1.5px solid #cddaf0;
  border-radius: 14px;
  background: white;
  padding: 9px 12px;
  line-height: 1.5;
  min-height: 62px;
  color: #18345a;
  font-size: 17px;
  font-weight: 500;
  white-space: normal;
}
.choices :deep(.el-button > span) {
  display: flex;
  align-items: center;
  gap: 10px;
  white-space: normal;
}
.choices button > :deep(.formula) {
  min-width: 0;
}
.boolean button {
  justify-content: center;
  min-height: 56px;
}
.choices button:disabled {
  cursor: default;
  opacity: 1;
}
.choices button:not(:disabled):hover {
  border-color: #648cea;
  background: #f1f6ff;
}
.choices button[aria-pressed='true'] {
  border-color: #315ed8;
  box-shadow: inset 0 0 0 0.5px #315ed8;
  background: #edf3ff;
  color: #214bbb;
}
.letter {
  display: grid;
  place-items: center;
  flex: none;
  font-size: 15px;
  font-weight: 650;
  border: 1px solid #d2ddf0;
  color: #51688a;
  border-radius: 50%;
  width: 31px;
  height: 31px;
}
.multiple .letter {
  border-radius: 8px;
}
button[aria-pressed='true'] .letter {
  background: #315ed8;
  color: white;
  border-color: #315ed8;
}
.check {
  margin-left: auto;
  flex: none;
}
.choices button:focus-visible {
  outline: 3px solid #8db1ff66;
  outline-offset: 2px;
}
@container question (max-width:390px) {
  .choices:not(.boolean) {
    grid-template-columns: minmax(0, 1fr);
  }
}
</style>
