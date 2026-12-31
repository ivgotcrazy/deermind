<script setup lang="ts">
// 列、行事件和样式透传给原表格。提供 total 时服务端已切页，不能二次截取。
import { computed, watch } from 'vue';
import { ElPagination, ElTable, vLoading } from 'element-plus';
import { pageSize, pageSizes, setPageSize } from './tablePage';

defineOptions({ inheritAttrs: false });
const props = defineProps<{
  data: object[];
  total?: number;
  loading?: boolean;
  filterKey?: string;
}>();
const page = defineModel<number>('page', { default: 1 });
const total = computed(() => props.total ?? props.data.length);
const last = computed(() => Math.max(1, Math.ceil(total.value / pageSize.value)));
const visible = computed(() => {
  if (props.total !== undefined) return props.data;
  const start = (page.value - 1) * pageSize.value;
  return props.data.slice(start, start + pageSize.value);
});

watch([pageSize, () => props.filterKey], () => (page.value = 1));
watch(
  last,
  (end) => {
    if (page.value > end) page.value = end;
  },
  { immediate: true },
);
</script>

<template>
  <ElTable v-loading="loading" v-bind="$attrs" :data="visible"
    ><slot /><template v-if="$slots.empty" #empty><slot name="empty" /></template
  ></ElTable>
  <div class="table-footer">
    <nav aria-label="表格分页">
      <span aria-live="polite">共 {{ total }} 条</span>
      <ElPagination
        v-model:current-page="page"
        background
        :page-size="pageSize"
        :page-sizes="pageSizes"
        :total="total"
        :pager-count="5"
        :disabled="loading"
        layout="sizes, prev, pager, next, jumper"
        @update:page-size="setPageSize"
      />
    </nav>
  </div>
</template>

<style scoped>
.table-footer {
  container-type: inline-size;
  min-width: 0;
  width: 100%;
}
nav {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  justify-content: space-between;
  gap: 10px 16px;
  padding: 14px 0;
  font-size: 13px;
  color: var(--el-text-color-regular);
}
:deep(.el-pagination) {
  flex-wrap: wrap;
  justify-content: flex-end;
  row-gap: 10px;
}
:deep(.el-pagination__sizes) {
  margin-left: 0;
}
:deep(.el-pagination) {
  --el-pagination-button-width: 36px;
  --el-pagination-button-height: 36px;
}
:deep(.el-pagination__sizes .el-select) {
  width: 100px;
}
:deep(.el-select__wrapper),
:deep(.el-pagination .el-input__wrapper) {
  min-height: 36px;
}
@media (max-width: 1199px) {
  :deep(.el-pagination) {
    --el-pagination-button-width: 40px;
    --el-pagination-button-height: 40px;
  }
  :deep(.el-select__wrapper),
  :deep(.el-pagination .el-input__wrapper) {
    min-height: 40px;
  }
}
@container (max-width: 640px) {
  :deep(.el-pagination) {
    width: 100%;
    justify-content: center;
  }
  :deep(.el-pagination__jump) {
    margin-left: 8px;
  }
}
@container (max-width: 520px) {
  :deep(.el-pagination__sizes) {
    width: 100%;
    text-align: center;
    margin: 0;
  }
  :deep(.el-pagination__jump) {
    justify-content: center;
    width: 100%;
    margin: 0;
  }
  :deep(.el-pager li),
  :deep(.el-pagination button) {
    min-width: 26px;
    padding-inline: 3px;
  }
}
</style>
