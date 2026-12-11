<script setup lang="ts">
// 同一道题的题干、图示和解法共享入口，仍可逐条定位主教学与复用出处。
import { computed } from 'vue';
import { ElButton, ElCollapse, ElCollapseItem } from 'element-plus';
import type { Edition } from '../../../shared/book/editions';
import { bookOutline } from './bookOutline';
import type { Task } from './modelEditing';
const props = defineProps<{ tree: Edition; task: Task }>();
const emit = defineEmits<{ source: [string] }>();
const index = computed(() => bookOutline(props.tree.nodes).byId);
const groups = computed(() => {
  const groups = new Map<
    string,
    {
      id: string;
      label: string;
      page: string;
      items: { id: string; label: string; reused: boolean }[];
    }
  >();
  for (const id of new Set([...props.task.source_nodes, ...props.task.reuse_nodes])) {
    const row = index.value.get(id);
    if (!row) continue;
    let owner = row;
    while (owner.node.parent_id && !['example', 'exercise'].includes(owner.node.node_kind)) {
      const parent = index.value.get(owner.node.parent_id);
      if (!parent || parent.directory) break;
      owner = parent;
    }
    const page = props.tree.pages.find((p) => p.page_id === row.node.covered_page_ids[0]);
    const group = groups.get(owner.id) ?? {
      id: owner.id,
      label: owner.label,
      page: page?.printed ? '第 ' + page.printed + ' 页' : '',
      items: [],
    };
    group.items.push({ id, label: row.label, reused: props.task.reuse_nodes.includes(id) });
    groups.set(owner.id, group);
  }
  return [...groups.values()];
});
</script>
<template>
  <div v-if="groups.length" class="sources">
    <ElCollapse
      ><ElCollapseItem v-for="g in groups" :key="g.id" :name="g.id">
        <template #title
          ><span class="group-title">{{ g.label }}</span
          ><small>{{ g.page }}</small></template
        >
        <div v-for="entry in g.items" :key="entry.id" class="source-row">
          <small>{{ entry.reused ? '复用' : '主教学' }}</small>
          <ElButton link type="primary" @click="emit('source', entry.id)">{{
            entry.label
          }}</ElButton>
        </div>
      </ElCollapseItem></ElCollapse
    >
  </div>
  <p v-else>尚无教材出处</p>
</template>
<style scoped>
.sources :deep(.el-collapse-item__header) {
  gap: 12px;
  line-height: 1.5;
  height: auto;
  min-height: 42px;
  text-align: left;
}
.sources :deep(.el-collapse-item__title) {
  display: flex;
  align-items: baseline;
  gap: 12px;
  text-align: left;
}
.group-title {
  font-weight: 550;
  overflow-wrap: anywhere;
}
small {
  color: var(--el-text-color-secondary);
  white-space: nowrap;
}
.source-row {
  display: flex;
  align-items: baseline;
  gap: 10px;
  margin: 5px 0;
}
.source-row .el-button {
  white-space: normal;
  text-align: left;
  line-height: 1.5;
  height: auto;
}
</style>
