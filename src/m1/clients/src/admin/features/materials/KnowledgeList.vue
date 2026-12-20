<script setup lang="ts">
// 按调用方提供的知识条目键报告选择，详情由所在模型视图打开。
import { ElButton } from 'element-plus';
defineProps<{ active?: string; items: { key: string; name: string }[] }>();
defineEmits<{ select: [key: string] }>();
</script>

<template>
  <ul class="knowledge-list" aria-label="知识列表">
    <li v-for="(item, index) in items" :key="item.key" :class="{ active: active === item.key }">
      <ElButton
        link
        type="primary"
        :aria-current="active === item.key ? 'true' : undefined"
        @click="$emit('select', item.key)"
      >
        <span v-if="active" aria-hidden="true" class="ordinal">{{
          String(index + 1).padStart(2, '0')
        }}</span><span>{{ item.name }}</span>
        <span aria-hidden="true">›</span>
      </ElButton>
      <slot name="action" :item="item" />
    </li>
  </ul>
</template>

<style scoped>
.knowledge-list {
  margin: 0;
  padding: 0;
  list-style: none;
}
.knowledge-list li {
  border-bottom: 1px solid var(--el-border-color-lighter);
  display: flex;
  align-items: center;
}
.knowledge-list li > button:first-child {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
  width: 100%;
  min-height: 44px;
  padding: 8px;
  border: 0;
  background: transparent;
  color: var(--el-color-primary);
  font: inherit;
  text-align: left;
  overflow-wrap: anywhere;
  cursor: pointer;
}
.knowledge-list :deep(.el-button > span) {
  width: 100%;
  justify-content: space-between;
}
.knowledge-list button:hover,
.knowledge-list button:focus-visible {
  background: var(--el-fill-color-light);
}
.knowledge-list button:focus-visible {
  outline: 2px solid var(--el-color-primary);
  outline-offset: -2px;
}
.knowledge-list li:has(.ordinal) {
  display: block;
  position: relative;
  border: 0;
  padding: 10px 12px 12px 36px;
  border-radius: 8px;
  margin: 3px 0;
}
.knowledge-list li:has(.ordinal) button {
  padding: 0;
  min-height: unset;
  text-wrap: balance;
  color: var(--el-text-color-primary);
}
.knowledge-list li.active,
.knowledge-list li:has(.ordinal):hover {
  background: var(--admin-selected);
}
.knowledge-list li.active button {
  font-weight: 600;
  color: var(--el-color-primary);
}
.ordinal {
  position: absolute;
  left: 10px;
  top: 12px;
  color: var(--color-muted);
  font-size: 12px;
}
</style>
