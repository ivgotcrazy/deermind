<script setup lang="ts">
// 学生阅读区的可折叠说明，通过 Reka 触发器同步展开状态与键盘操作。
import { CollapsibleRoot, CollapsibleTrigger, CollapsibleContent } from 'reka-ui';
import { ChevronDown } from '@lucide/vue';
import { Button } from './button';
defineProps<{ title: string; defaultOpen?: boolean }>();
</script>
<template>
  <CollapsibleRoot :default-open="defaultOpen">
    <CollapsibleTrigger as-child>
      <Button variant="ghost" size="sm" class="group">
        {{ title }} <ChevronDown class="group-data-[state=open]:rotate-180" aria-hidden="true" />
      </Button>
    </CollapsibleTrigger>
    <CollapsibleContent><slot /></CollapsibleContent>
  </CollapsibleRoot>
</template>
