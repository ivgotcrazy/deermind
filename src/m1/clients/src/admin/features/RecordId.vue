<script setup lang="ts">
// 列表只露出短 ID，悬停可看完整值，复制始终使用完整 ID。
import { Copy } from '@lucide/vue';
import { ElButton, ElMessage, ElMessageBox } from 'element-plus';
const { id } = defineProps<{ id: string }>();
async function copy() {
  try {
    await navigator.clipboard.writeText(id);
    ElMessage.success('已复制完整 ID');
  } catch {
    await ElMessageBox.alert(id, '复制完整 ID', { confirmButtonText: '关闭' }).catch(() => {});
  }
}
</script>
<template>
  <ElButton link class="record-id" :aria-label="'复制完整编号 ' + id" :title="id" @click="copy">
    {{ id.slice(0, 8) }}…<Copy :size="15" />
  </ElButton>
</template>
<style scoped>
.record-id :deep(span) {
  gap: 6px;
}
.record-id {
  display: inline-flex;
  gap: 6px;
  align-items: center;
  font:
    13px Consolas,
    monospace;
  color: #52637f;
  background: transparent;
  border: 0;
  min-height: var(--admin-hit);
  padding: 0;
  cursor: pointer;
}
.record-id:hover {
  color: var(--el-color-primary);
}
</style>
