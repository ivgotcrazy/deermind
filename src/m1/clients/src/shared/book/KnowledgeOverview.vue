<script setup lang="ts">
// 两端共用服务端的目标分母。章节和状态只筛选可见任务，不重算分组结果。
import { computed, type Component } from 'vue';
import type { BookTypes } from './editions';

type Item = BookTypes['GoalItem'];
type Group = BookTypes['KnowledgeProgress'];
const props = defineProps<{
  goal: BookTypes['SpaceGoalView'];
  items: Item[];
  visible?: Set<string>;
  admin?: boolean;
  control: Component;
}>();
defineEmits<{ open: [item: Item] }>();
const labels: Record<Group['status'], string> = {
  met: '已达标',
  needs_strengthening: '待加强',
  partial: '部分未测',
  untested: '未测',
  unavailable: '暂不能评价',
  pending: '等待评价',
  failed: '暂不能更新',
};
const results = computed(
  () => new Map(props.goal.current?.result.items.map((r) => [r.item_id, r])),
);
const sections = computed(() => {
  const sections: { name: string; key: string; rows: Item[]; group?: Group }[] = [];
  const items = new Map(props.items.map((i) => [i.item_id, i]));
  const add = (name: string, key: string, ids: string[], group?: Group) => {
    const rows = ids.flatMap((id) => {
      const item = items.get(id);
      return item && (!props.visible || props.visible.has(id)) ? [item] : [];
    });
    if (rows.length) sections.push({ name, key, rows, group });
  };
  for (const group of props.goal.knowledge_groups) {
    add(
      group.name,
      group.knowledge_ref.object_id + ':' + group.knowledge_ref.version,
      group.item_ids,
      group,
    );
  }
  add('综合任务', 'composite', props.goal.composite_item_ids);
  return sections;
});
function percent(value: string | number) {
  return (Number(value) * 100).toFixed(1) + '%';
}
function summary(item: Item) {
  if (props.goal.incomplete_item_ids.includes(item.item_id)) return '暂不能评价';
  const result = results.value.get(item.item_id);
  if (!result) return '等待评价';
  if (result.attainment === 'unknown') {
    return result.aspects?.some(
      (a) => a.evidence_refs.length || a.reasons.includes('condition_unknown'),
    )
      ? '作答依据不足'
      : '未测';
  }
  const due = result.aspects?.some((a) => a.retest_due);
  const status = result.attainment === 'met' ? '已达标' : '待加强';
  return [
    result.current_probability != null ? percent(result.current_probability) : '',
    status,
    due ? '待复测' : '',
  ]
    .filter(Boolean)
    .join(' · ');
}
</script>
<template>
  <div class="knowledge-overview" :class="{ admin }">
    <p v-if="goal.incomplete_item_ids.length" role="status">
      目标资料不完整，部分知识暂不能评价。
      <template v-if="admin">
        请核对领域模型中的任务要求。
        <span v-for="id in goal.incomplete_item_ids" :key="id">
          {{ items.find((i) => i.item_id === id)?.title || '未找到对应的目标任务' }}
        </span>
      </template>
    </p>
    <p v-else-if="!goal.knowledge_groups.length">
      本目标没有直接考查的知识，综合任务按自身要求评价。
    </p>
    <section v-for="{ name, key, rows, group } in sections" :key="key">
      <header>
        <strong>{{ name }}</strong>
        <span v-if="group">
          <b v-if="group.mean != null"
            >{{ group.selected_count > 1 ? '平均 ' : '' }}{{ percent(group.mean) }}</b
          >
          {{ labels[group.status] }}
          <span v-if="!goal.pending && group.status !== 'unavailable'">
            · 已达标 {{ group.met_count }}/{{ group.selected_count }}</span
          >
        </span>
      </header>
      <component
        :is="control"
        v-for="item in rows"
        :key="item.item_id"
        v-bind="admin ? { link: true } : { variant: 'ghost' }"
        class="result-row"
        :disabled="
          admin && (!results.has(item.item_id) || goal.incomplete_item_ids.includes(item.item_id))
        "
        :data-goal-item="item.item_id"
        @click="$emit('open', item)"
      >
        <span>{{ item.title }}</span>
        <span>{{ summary(item) }} ›</span>
      </component>
    </section>
  </div>
</template>
<style scoped>
.knowledge-overview {
  --accent: var(--primary);
  --line: var(--border);
  overflow-wrap: anywhere;
  container-type: inline-size;
}
.admin {
  --accent: var(--el-color-primary);
  --line: var(--el-border-color-light);
}
section {
  margin-block: 18px;
}
p > span {
  display: block;
}
header,
.result-row,
.admin .result-row :deep(> span) {
  display: flex;
  flex-wrap: wrap;
  align-items: baseline;
  justify-content: space-between;
  gap: 4px 14px;
  text-align: left;
}
header {
  padding-bottom: 8px;
}
header > span,
.result-row > span:last-child,
.admin .result-row :deep(> span > span:last-child),
a {
  color: var(--accent);
}
.result-row {
  margin: 0;
  height: auto;
  white-space: normal;
  background: none;
  font: inherit;
  color: inherit;
  width: 100%;
  min-height: 44px;
  padding: 10px 2px;
  border: 0;
  border-top: 1px solid var(--line);
  cursor: pointer;
}
.admin .result-row :deep(> span) {
  width: 100%;
}
.result-row:disabled {
  cursor: default;
}
.result-row:not(:disabled):hover > span:first-child {
  text-decoration: underline;
}
@container (max-width: 370px) {
  header,
  .result-row,
  .admin .result-row :deep(> span) {
    flex-direction: column;
  }
}
</style>
