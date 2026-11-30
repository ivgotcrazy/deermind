<script setup lang="ts">
// 为阅读区提供单选控件，触发器留在正文，选项由弹层展示。
import { Check, ChevronDown } from '@lucide/vue';
import {
  SelectRoot,
  SelectTrigger,
  SelectValue,
  SelectIcon,
  SelectPortal,
  SelectContent,
  SelectViewport,
  SelectGroup,
  SelectItem,
  SelectItemText,
  SelectItemIndicator,
} from 'reka-ui';
import { Button } from './button';

defineOptions({ inheritAttrs: false });
defineProps<{
  options: { label: string; value: string; count?: number }[];
  placeholder?: string;
  disabled?: boolean;
  prefix?: string;
}>();
const value = defineModel<string>({ required: true });
</script>
<template>
  <SelectRoot v-model="value" :disabled="disabled">
    <SelectTrigger as-child>
      <Button
        v-bind="$attrs"
        type="button"
        variant="outline"
        class="min-w-0"
        :class="{ 'w-full justify-between': !prefix }"
      >
        <span v-if="prefix" class="reading-prefix">{{ prefix }} ·</span>
        <SelectValue class="truncate" :placeholder="placeholder" />
        <SelectIcon as-child><ChevronDown aria-hidden="true" /></SelectIcon>
      </Button>
    </SelectTrigger>
    <SelectPortal>
      <SelectContent
        position="popper"
        :align="prefix ? 'end' : 'start'"
        :side-offset="4"
        :collision-padding="8"
        class="reading-choices"
      >
        <SelectViewport
          ><SelectGroup>
            <SelectItem
              v-for="item in options"
              :key="item.value"
              :value="item.value"
              class="reading-option"
            >
              <SelectItemText>{{ item.label }}</SelectItemText>
              <span v-if="item.count !== undefined" class="reading-count">{{ item.count }}</span>
              <SelectItemIndicator class="reading-indicator"
                ><Check :size="16" aria-hidden="true"
              /></SelectItemIndicator>
            </SelectItem> </SelectGroup
        ></SelectViewport>
      </SelectContent>
    </SelectPortal>
  </SelectRoot>
</template>
<!-- 选项挂载在 body 上，弹层和计数使用独立类名。 -->
<style>
.reading-prefix,
.reading-count {
  color: var(--muted-foreground);
}
.reading-count {
  margin-inline-start: auto;
  font-variant-numeric: tabular-nums;
}
.reading-choices {
  z-index: 60;
  width: var(--reka-select-trigger-width);
  min-width: min(11rem, var(--reka-select-content-available-width));
  max-height: min(18rem, var(--reka-select-content-available-height));
  overflow: auto;
  padding: 0.25rem;
  border: 1px solid var(--border);
  border-radius: var(--radius);
  background: var(--study-raised);
  color: var(--foreground);
  box-shadow: 0 4px 14px color-mix(in srgb, var(--foreground) 12%, transparent);
  font: var(--study-font-ui);
}
.reading-option {
  position: relative;
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 0.5rem;
  padding: 0.45rem 0.6rem;
  padding-inline-end: 1.8rem;
  border-radius: 0.3rem;
  cursor: pointer;
  overflow-wrap: anywhere;
}
.reading-indicator {
  position: absolute;
  inset-inline-end: 0.4rem;
}
.reading-option[data-state='checked'] {
  background: var(--study-selected);
  color: var(--study-selected-ink);
}
.reading-option[data-highlighted] {
  outline: none;
  background: var(--accent);
}
</style>
