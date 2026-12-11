<script setup lang="ts">
// 与供题服务一致，每次只合并公共题干和本问，不将原图、答案或解法拼入学生题面。
import { ref, computed } from 'vue';
import { ElSelect, ElOption } from 'element-plus';
import type { BookTypes } from '../../../shared/book/editions';
import BankText from './BankText.vue';
import { imageStatus } from './modelEditing';
const props = defineProps<{
  content: BookTypes['BankItemView']['content'];
  unitKey?: string;
  formatMath?: boolean;
}>();
const index = ref(0);
const unit = computed(() =>
  props.unitKey
    ? props.content.units?.find((u) => u.key === props.unitKey)
    : (props.content.units?.[index.value] ?? props.content.units?.[0]),
);
const text = computed(() =>
  [props.content.statement, unit.value?.prompt.trim()].filter(Boolean).join('\n'),
);
</script>
<template>
  <section v-if="unit" class="preview">
    <ElSelect
      v-if="!unitKey && (content.units?.length ?? 0) > 1"
      v-model="index"
      aria-label="预览小问"
      ><ElOption
        v-for="(u, i) in content.units"
        :key="u.key"
        :label="'第 ' + (i + 1) + ' 问'"
        :value="i"
    /></ElSelect>
    <p v-if="content.missing_materials?.length" class="warning">题目尚缺材料，下方仅预览文字。</p>
    <p v-else-if="imageStatus(content, unit.key) === 'required'" class="warning">
      作答需要原图。当前学生题卡仅展示文字，暂不能使用本问。
    </p>
    <p v-else-if="imageStatus(content, unit.key) === 'unverified'" class="warning">
      请对照下方题面与教材原图，确认学生能否只用文字作答。
    </p>
    <div>
      <BankText v-if="formatMath" :text="text" /><template v-else>{{ text }}</template>
    </div>
  </section>
</template>
<style scoped>
.preview div {
  white-space: pre-wrap;
  line-height: 1.85;
  overflow-wrap: anywhere;
  background: var(--el-fill-color-lighter);
  border-radius: 6px;
  padding: 14px 18px;
  margin: 10px 0;
}
.el-select {
  width: 150px;
}
.warning {
  color: var(--el-color-warning-dark-2);
}
</style>
