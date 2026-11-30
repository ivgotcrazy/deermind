<script setup lang="ts">
// 编辑历史活动的状态、类型和日期条件，交由目录查询。
import { Check, ChevronDown, ListFilter, X } from '@lucide/vue';
import { computed } from 'vue';
import {
  DropdownMenuRoot,
  DropdownMenuTrigger,
  DropdownMenuPortal,
  DropdownMenuContent,
  DropdownMenuLabel,
  DropdownMenuRadioGroup,
  DropdownMenuRadioItem,
  DropdownMenuItemIndicator,
} from 'reka-ui';
import { Button } from '../../components/ui/button';
import { activityLabels } from './activityLabels';
import type { HistoryFilters } from './activitySearch';

const filters = defineModel<HistoryFilters>({ required: true });
const emit = defineEmits<{ clear: [] }>();
const labels = { state: '状态', kind: '类型', days: '时间' };
const choices: Record<keyof HistoryFilters, Record<string, string>> = {
  state: {
    all: '全部状态',
    active: '进行中',
    paused: '已暂停',
    completed: '已完成',
    cancelled: '已取消',
    blocked: '受阻',
  },
  kind: { all: '全部类型', ...activityLabels },
  days: { all: '全部时间', today: '今天', week: '近 7 天', month: '近 30 天' },
};
const keys = ['state', 'kind', 'days'] as const;
const menus = [...keys, 'all'] as const;
const count = computed(
  () => Object.values(filters.value).filter((value) => value !== 'all').length,
);
function select(key: keyof HistoryFilters, value: unknown) {
  if (typeof value === 'string' && Object.hasOwn(choices[key], value)) {
    filters.value = { ...filters.value, [key]: value };
  }
}
</script>

<template>
  <div class="filter-bar" :class="{ applied: count }" role="group" aria-label="筛选活动历史">
    <DropdownMenuRoot v-for="menu in menus" :key="menu">
      <DropdownMenuTrigger as-child>
        <Button
          variant="ghost"
          size="xs"
          class="filter-trigger"
          :class="{
            compact: menu === 'all',
            chosen: menu === 'all' ? count : filters[menu] !== 'all',
          }"
          :aria-label="menu === 'all' ? '筛选活动，已选 ' + count + ' 项' : labels[menu] + '筛选'"
        >
          <ListFilter v-if="menu === 'all'" aria-hidden="true" />
          <span>{{
            menu === 'all'
              ? count
                ? '筛选 · ' + count
                : '筛选'
              : filters[menu] === 'all'
                ? labels[menu]
                : choices[menu][filters[menu]]
          }}</span>
          <ChevronDown aria-hidden="true" />
        </Button>
      </DropdownMenuTrigger>
      <DropdownMenuPortal>
        <DropdownMenuContent
          align="start"
          :side-offset="4"
          :collision-padding="8"
          class="activity-history-menu"
        >
          <div v-for="key in menu === 'all' ? keys : [menu]" :key="key" class="filter-group">
            <DropdownMenuLabel v-if="menu === 'all'" class="filter-label">{{
              labels[key]
            }}</DropdownMenuLabel>
            <DropdownMenuRadioGroup
              :model-value="filters[key]"
              :aria-label="labels[key]"
              @update:model-value="select(key, $event)"
            >
              <DropdownMenuRadioItem
                v-for="(name, value) in choices[key]"
                :key="value"
                :value="String(value)"
                class="filter-option"
              >
                {{ name }}
                <DropdownMenuItemIndicator
                  ><Check aria-hidden="true" :size="14"
                /></DropdownMenuItemIndicator>
              </DropdownMenuRadioItem>
            </DropdownMenuRadioGroup>
          </div>
        </DropdownMenuContent>
      </DropdownMenuPortal>
    </DropdownMenuRoot>
    <Button
      v-if="count"
      variant="ghost"
      size="icon-xs"
      class="clear"
      aria-label="清除筛选"
      title="清除筛选"
      @click="emit('clear')"
      ><X aria-hidden="true"
    /></Button>
  </div>
</template>

<style scoped>
.filter-bar {
  display: flex;
  align-items: center;
  gap: 3px;
  padding: 6px 9px;
  border-bottom: 1px solid var(--border);
}
.filter-trigger {
  height: 28px;
  padding-inline: 6px;
  gap: 3px;
  min-width: 0;
  font: var(--study-font-meta);
  color: var(--muted-foreground);
}
.filter-trigger svg {
  width: 12px;
  height: 12px;
}
.filter-trigger.compact {
  display: none;
}
.filter-trigger.chosen {
  color: var(--study-selected-ink);
  background: var(--study-selected);
}
.clear {
  margin-left: auto;
  color: var(--muted-foreground);
}
@container activity-history (max-width: 205px) {
  .filter-trigger:not(.compact) {
    display: none;
  }
  .filter-trigger.compact {
    display: inline-flex;
  }
}
@container activity-history (max-width: 259px) {
  .applied .filter-trigger:not(.compact) {
    display: none;
  }
  .applied .filter-trigger.compact {
    display: inline-flex;
  }
}
</style>

<!-- 菜单挂载到 body，使用专属类定位弹层及选项。 -->
<style>
.activity-history-menu {
  z-index: 60;
  box-sizing: border-box;
  min-width: 132px;
  max-height: min(26rem, var(--reka-dropdown-menu-content-available-height));
  overflow: auto;
  padding: 4px;
  background: var(--study-raised);
  border: 1px solid var(--border);
  border-radius: 8px;
  box-shadow: 0 4px 14px color-mix(in srgb, var(--foreground) 12%, transparent);
  color: var(--foreground);
  font: var(--study-font-ui);
}
.activity-history-menu .filter-group + .filter-group {
  border-top: 1px solid var(--border);
  margin-top: 4px;
  padding-top: 4px;
}
.activity-history-menu .filter-label {
  padding: 2px 8px;
  color: var(--muted-foreground);
  font: var(--study-font-meta);
}
.activity-history-menu .filter-option {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 5px 8px;
  gap: 10px;
  border-radius: 4px;
  cursor: pointer;
}
.activity-history-menu .filter-option[data-highlighted] {
  outline: none;
  background: var(--accent);
}
.activity-history-menu .filter-option[data-state='checked'] {
  color: var(--study-selected-ink);
  font-weight: 600;
}
</style>
