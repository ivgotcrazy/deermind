<script setup lang="ts">
// 展示检测题单和覆盖缺口，由外层决定能否确认开始检测。
import { FileText } from '@lucide/vue';
import { computed } from 'vue';
import type { components } from '../../../../../contracts/generated/http/schema';
import { Button } from '../../components/ui/button';

const props = defineProps<{
  plan: components['schemas']['DetectionPlanPart'];
  canStart: boolean;
  busy: boolean;
}>();

const gapCounts = computed(() => {
  const counts = new Map<string, number>();
  for (const gap of props.plan.gaps) counts.set(gap, (counts.get(gap) ?? 0) + 1);
  return Array.from(counts);
});
const emit = defineEmits<{ start: [] }>();
</script>

<template>
  <section class="plan" aria-label="检测题单">
    <h4><FileText :size="16" aria-hidden="true" />检测题单 · {{ plan.question_count }} 题</h4>
    <ul v-if="plan.gaps.length">
      <li v-for="[gap, count] in gapCounts" :key="gap">
        <strong v-if="count > 1">{{ count }} 项缺题。</strong>{{ gap }}
      </li>
    </ul>
    <Button v-if="canStart" :disabled="busy" type="button" size="sm" @click="emit('start')">
      确认并开始
    </Button>
  </section>
</template>

<style scoped>
.plan {
  display: grid;
  justify-items: start;
  gap: 0.4rem;
}
.plan h4 {
  display: inline-flex;
  align-items: center;
  gap: 0.4rem;
  margin: 0;
  font: var(--study-font-ui);
  color: var(--primary);
}
.plan ul {
  margin: 0;
  padding-inline-start: 1.25rem;
}
:focus-visible {
  outline: 2px solid var(--color-accent);
  outline-offset: 2px;
}
</style>
