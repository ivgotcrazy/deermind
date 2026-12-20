<script setup lang="ts">
// 仅在有核对范围时标明两条线的含义，避免把参照误认成已保存的内容。
defineProps<{ hasClip: boolean; editing?: boolean }>();
</script>
<template>
  <div class="clip-legend">
    <span v-if="hasClip">{{ editing ? '当前选区（可调整）' : '节点截图' }}</span>
    <span class="reference">核对参考（只读）</span>
  </div>
</template>
<style scoped>
.clip-legend {
  grid-column: 1/-1;
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 4px 18px;
  color: var(--el-text-color-regular);
  font-size: 13px;
  line-height: 20px;
}
span {
  display: inline-flex;
  align-items: center;
  gap: 6px;
}
span::before {
  content: '';
  width: 20px;
  border-top: 2px solid var(--el-color-primary);
}
.reference::before {
  border-top: 2px dashed #ac5700;
}
</style>
