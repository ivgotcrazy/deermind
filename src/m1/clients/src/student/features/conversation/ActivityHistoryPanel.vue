<script setup lang="ts">
// 在活动目录和筛选结果间切换，用分页返回的祖先恢复结果树。
import { computed, nextTick, onBeforeUnmount, ref, watch } from 'vue';
import type { components } from '../../../../../contracts/generated/http/schema';
import { get } from '../../../shared/api/http';
import { Button } from '../../components/ui/button';
import ActivityDirectory from './ActivityDirectory.vue';
import ActivityHistoryFilters from './ActivityHistoryFilters.vue';
import { allActivities, historyQuery, searchTree } from './activitySearch';

type Schema = components['schemas'];
const props = defineProps<{
  scope: string;
  session: Pick<Schema['SessionView'], 'session_id' | 'csrf_token'>;
  page?: Schema['ActivityPage'];
  branches: Record<string, Schema['ActivityPage']>;
  expanded: Record<string, boolean>;
  currentId?: string;
  historyId?: string;
  answerParentId?: string;
}>();
const emit = defineEmits<{
  locate: [activity: Schema['ActivityView']];
  toggle: [id: string];
  more: [query: { parent?: string; cursor?: string }];
}>();
const filters = ref({ ...allActivities });
const filtered = computed(() => Object.values(filters.value).some((value) => value !== 'all'));
const query = computed(() => historyQuery(filters.value));
const pages = ref<Schema['ActivitySearchPage'][]>([]);
const tree = computed(() => searchTree(pages.value));
const collapsed = ref<Record<string, boolean>>({});
const visibleBranches = computed(() => (filtered.value ? tree.value.branches : props.branches));
const expandedBranches = computed(() =>
  filtered.value
    ? Object.fromEntries(Object.keys(tree.value.branches).map((id) => [id, !collapsed.value[id]]))
    : props.expanded,
);
const roots = computed(() => (filtered.value ? tree.value.roots : props.page));
const directory = ref<HTMLElement>();
let originalOffset = 0;
let request: AbortController | undefined;
const loading = ref(false);
const problem = ref('');
let retryMore = false;
onBeforeUnmount(() => request?.abort());

async function read(append = false) {
  request?.abort();
  const operation = new AbortController();
  request = operation;
  loading.value = true;
  problem.value = '';
  retryMore = append;
  try {
    // 后台刷新时保留已翻到的页数。切换条件会放弃旧请求。
    const result = append ? [...pages.value] : [];
    const count = append ? 1 : Math.max(1, pages.value.length);
    for (let page = 0; page < count; page++) {
      const next = await get('/api/m1/learning-spaces/{scope_id}/activity-history', {
        session: props.session,
        signal: operation.signal,
        params: { scope_id: props.scope },
        query: { ...query.value, cursor: result.at(-1)?.next_cursor ?? undefined },
      });
      result.push(next);
      if (!next.next_cursor) break;
    }
    if (!operation.signal.aborted) pages.value = result;
  } catch (reason) {
    if (!operation.signal.aborted)
      problem.value = reason instanceof Error ? reason.message : '活动历史读取失败。';
  } finally {
    if (!operation.signal.aborted) loading.value = false;
  }
}
watch(filters, async (_, previous) => {
  if (Object.values(previous).every((v) => v === 'all'))
    originalOffset = directory.value?.scrollTop ?? 0;
  request?.abort();
  pages.value = [];
  collapsed.value = {};
  problem.value = '';
  loading.value = false;
  if (filtered.value) void read();
  await nextTick();
  if (directory.value) directory.value.scrollTop = filtered.value ? 0 : originalOffset;
});
watch(
  () => props.page,
  () => {
    if (filtered.value) void read();
  },
);
function clear() {
  if (filtered.value) filters.value = { ...allActivities };
}
defineExpose({ clear });
function toggle(id: string) {
  if (filtered.value) collapsed.value[id] = !collapsed.value[id];
  else emit('toggle', id);
}
</script>

<template>
  <ActivityHistoryFilters v-model="filters" @clear="clear" />
  <div ref="directory" class="directory" :aria-busy="loading">
    <ActivityDirectory
      v-if="roots?.items.length"
      group-by-day
      :page="roots"
      :branches="visibleBranches"
      :expanded="expandedBranches"
      :matches="filtered ? tree.matches : undefined"
      :current-id="currentId"
      :history-id="historyId"
      :answer-parent-id="answerParentId"
      @locate="emit('locate', $event)"
      @toggle="toggle"
      @more="emit('more', $event)"
    />
    <p v-if="loading && !pages.length" role="status">正在查找活动…</p>
    <p v-if="problem" role="alert">
      {{ problem }} <Button variant="link" size="sm" @click="read(retryMore)">重试</Button>
    </p>
    <p v-else-if="!loading && roots && !roots.items.length">
      {{ filtered ? '没有符合条件的活动。' : '开始学习后，活动会按时间出现在这里。' }}
      <Button v-if="filtered" variant="link" size="sm" @click="clear">清除条件</Button>
    </p>
    <Button
      v-if="filtered && pages.at(-1)?.next_cursor"
      variant="ghost"
      size="sm"
      :disabled="loading"
      @click="read(true)"
      >更多匹配活动</Button
    >
    <Button
      v-else-if="!filtered && page?.next_cursor"
      variant="ghost"
      size="sm"
      @click="emit('more', { cursor: page.next_cursor })"
      >更多活动</Button
    >
  </div>
</template>

<style scoped>
.directory {
  flex: 1 1 auto;
  min-height: 0;
  overflow: auto;
  overscroll-behavior: contain;
  scrollbar-gutter: stable;
  padding: 10px 5px 14px 8px;
  --study-branch: color-mix(in srgb, var(--input) 62%, var(--study-shell));
}
.directory > p {
  margin: 6px;
  color: var(--muted-foreground);
  font: var(--study-font-ui);
}
</style>
