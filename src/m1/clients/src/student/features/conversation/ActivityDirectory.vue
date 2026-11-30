<script setup lang="ts">
// 用树形目录浏览活动，展开分页子树与打开活动回看是独立操作。
import { ChevronRight } from '@lucide/vue';
import { computed } from 'vue';
import type { components } from '../../../../../contracts/generated/http/schema';
import { Button } from '../../components/ui/button';
import { activityClock, activityDay, activityLabels } from './activityLabels';

type Activity = components['schemas']['ActivityView'];
type Page = components['schemas']['ActivityPage'];
const props = defineProps<{
  page?: Page;
  branches: Record<string, Page>;
  expanded: Record<string, boolean>;
  matches?: Set<string>;
  currentId?: string;
  historyId?: string;
  answerParentId?: string;
  groupByDay?: boolean;
}>();
const emit = defineEmits<{
  locate: [activity: Activity];
  toggle: [id: string];
  more: [query: { parent?: string; cursor?: string }];
}>();

const groups = computed(() => {
  const grouped = new Map<string, Activity[]>();
  for (const item of props.page?.items ?? []) {
    const day = props.groupByDay ? activityDay(item.started_at) : '';
    const entries = grouped.get(day) ?? [];
    entries.push(item);
    grouped.set(day, entries);
  }
  return [...grouped].map(([label, items]) => ({ label, items }));
});
const status: Record<Activity['run_state'], string> = {
  active: '进行中',
  waiting_child: '子活动中',
  paused: '已暂停',
  completed: '已完成',
  cancelled: '已取消',
  blocked: '受阻',
};
function hasBranch(activity: Activity) {
  return props.matches
    ? !!props.branches[activity.activity_ref.activity_id]?.items.length
    : activity.has_children;
}
// 上下键浏览可见行；左右键只操作分支，Enter 沿用按钮的回看行为。
function move(event: KeyboardEvent, item: Activity) {
  const row = event.currentTarget as HTMLButtonElement;
  const nodes = Array.from(
    row.closest('.directory')!.querySelectorAll<HTMLButtonElement>('.activity-open'),
  );
  const index = nodes.indexOf(row);
  const id = item.activity_ref.activity_id;
  let target: HTMLButtonElement | undefined;
  switch (event.key) {
    case 'ArrowDown':
      target = nodes[index + 1];
      break;
    case 'ArrowUp':
      target = nodes[index - 1];
      break;
    case 'Home':
      target = nodes[0];
      break;
    case 'End':
      target = nodes.at(-1);
      break;
    case 'ArrowRight':
      if (hasBranch(item)) {
        if (props.expanded[id])
          target =
            row.closest('li')?.querySelector<HTMLButtonElement>('ul .activity-open') ?? undefined;
        else emit('toggle', id);
      }
      break;
    case 'ArrowLeft':
      if (hasBranch(item) && props.expanded[id]) emit('toggle', id);
      else
        target =
          row.closest('ul')?.closest('li')?.querySelector<HTMLButtonElement>('.activity-open') ??
          undefined;
      break;
    default:
      return;
  }
  event.preventDefault();
  target?.focus();
}
</script>

<template>
  <div
    v-for="group in groups"
    :key="group.label"
    class="activity-group"
    :class="{ roots: groupByDay }"
  >
    <h4 v-if="group.label">{{ group.label }}</h4>
    <ul class="activities" :class="{ children: !groupByDay }">
      <li
        v-for="item in group.items"
        :key="item.activity_ref.activity_id"
        :data-activity="item.activity_ref.activity_id"
      >
        <div
          class="activity"
          :class="{
            highlighted: (historyId || currentId) === item.activity_ref.activity_id,
            ancestor: matches && !matches.has(item.activity_ref.activity_id),
          }"
        >
          <Button
            v-if="hasBranch(item)"
            variant="ghost"
            size="icon-sm"
            class="tree-toggle"
            :aria-label="
              (expanded[item.activity_ref.activity_id] ? '收起' : '展开') +
              (item.topic || item.name)
            "
            :aria-expanded="!!expanded[item.activity_ref.activity_id]"
            @click="emit('toggle', item.activity_ref.activity_id)"
          >
            <ChevronRight aria-hidden="true" />
          </Button>
          <Button
            variant="ghost"
            class="activity-open"
            :aria-label="item.topic || item.name"
            :aria-describedby="'meta-' + item.activity_ref.activity_id"
            :aria-current="(historyId || currentId) === item.activity_ref.activity_id || undefined"
            @keydown="move($event, item)"
            @click="emit('locate', item)"
          >
            <span class="activity-name" :title="item.topic || item.name">{{
              item.topic || item.name
            }}</span>
            <span :id="'meta-' + item.activity_ref.activity_id" class="metadata">
              <span
                >{{ activityLabels[item.type] }} ·
                <time :datetime="item.started_at">{{
                  activityClock.format(new Date(item.started_at))
                }}</time></span
              >
              <span class="activity-status" :class="item.run_state">{{
                answerParentId === item.activity_ref.activity_id ? '答疑中' : status[item.run_state]
              }}</span>
            </span>
          </Button>
        </div>
        <template v-if="expanded[item.activity_ref.activity_id] && hasBranch(item)">
          <ActivityDirectory
            v-if="branches[item.activity_ref.activity_id]"
            :page="branches[item.activity_ref.activity_id]"
            :branches="branches"
            :expanded="expanded"
            :matches="matches"
            :current-id="currentId"
            :history-id="historyId"
            :answer-parent-id="answerParentId"
            @locate="emit('locate', $event)"
            @toggle="emit('toggle', $event)"
            @more="emit('more', $event)"
          />
          <Button
            v-if="branches[item.activity_ref.activity_id]?.next_cursor"
            variant="ghost"
            size="sm"
            @click="
              emit('more', {
                parent: item.activity_ref.activity_id,
                cursor: branches[item.activity_ref.activity_id]?.next_cursor ?? undefined,
              })
            "
            >更多子活动</Button
          >
        </template>
      </li>
    </ul>
  </div>
</template>

<style scoped>
.activity-group + .activity-group {
  margin-top: 16px;
}
.activity-group h4 {
  margin: 0 0 5px 6px;
  color: var(--muted-foreground);
  font: var(--study-font-meta);
  font-weight: 600;
}
.activities {
  list-style: none;
  padding: 0;
  margin: 0;
}
.activities > li {
  position: relative;
  min-width: 0;
}
.roots > .activities > li + li {
  margin-top: 8px;
}
.children {
  margin-inline-start: 16px;
}
.children > li + li {
  padding-top: 2px;
}
/* 竖线仅贯穿同一父项的子树，最后一根短横线明确收尾。 */
.children > li::before,
.children > li::after {
  content: '';
  position: absolute;
  pointer-events: none;
  left: -6px;
  border-color: var(--study-branch);
}
.children > li::before {
  top: 0;
  bottom: 0;
  border-left: 1px solid var(--study-branch);
}
.children > li:last-child::before {
  height: 17px;
}
.children > li::after {
  top: 16px;
  width: 8px;
  border-top: 1px solid var(--study-branch);
}
.children > li:not(:has(> .activity .tree-toggle))::after {
  width: 23px;
}
.activity {
  position: relative;
  display: grid;
  grid-template-columns: 22px minmax(0, 1fr);
  align-items: start;
  border-radius: 6px;
}
.activity:has(> .tree-toggle[aria-expanded='true'])::after {
  content: '';
  position: absolute;
  inset: 25px auto 0 10px;
  border-left: 1px solid var(--study-branch);
  pointer-events: none;
}
.activity:not(:has(> .tree-toggle)) .activity-open {
  grid-column: 1 / -1;
  padding-inline-start: 23px;
}
.activity:hover {
  background: var(--muted);
}
.activity.highlighted {
  background: var(--study-selected);
}
.activity-open {
  grid-column: 2;
  display: flex;
  align-items: stretch;
  flex-direction: column;
  gap: 2px;
  width: 100%;
  height: auto;
  min-height: 48px;
  min-width: 0;
  justify-content: center;
  padding: 5px 8px 5px 1px;
  white-space: normal;
  text-align: left;
  color: var(--foreground);
}
.activity-open:hover,
.highlighted .activity-open:hover {
  background: transparent;
}
.activity-name {
  display: -webkit-box;
  overflow: hidden;
  -webkit-box-orient: vertical;
  -webkit-line-clamp: 2;
  overflow-wrap: anywhere;
  font: var(--study-font-ui);
  font-weight: 600;
  line-height: 1.3;
}
.ancestor:not(.highlighted) .activity-name {
  color: var(--muted-foreground);
  font-weight: 500;
}
.metadata {
  display: flex;
  gap: 2px 6px;
  flex-wrap: wrap;
  align-items: baseline;
  justify-content: space-between;
  color: var(--muted-foreground);
  font: var(--study-font-meta);
  line-height: 1.35;
}
.metadata > span {
  white-space: nowrap;
}
.metadata time {
  font-variant-numeric: tabular-nums;
}
.activity-status.active,
.activity-status.waiting_child {
  color: var(--study-selected-ink);
  font-weight: 600;
}
.activity-status.paused,
.activity-status.blocked {
  color: var(--study-warning);
}
.tree-toggle {
  grid-column: 1;
  grid-row: 1;
  align-self: start;
  width: 24px;
  height: 30px;
  padding: 0;
  margin-top: 1px;
  color: var(--muted-foreground);
}
.tree-toggle svg {
  width: 14px;
  height: 14px;
}
.tree-toggle[aria-expanded='true'] svg {
  transform: rotate(90deg);
}
@media (prefers-reduced-motion: no-preference) {
  .tree-toggle svg {
    transition: transform 120ms ease;
  }
}
</style>
