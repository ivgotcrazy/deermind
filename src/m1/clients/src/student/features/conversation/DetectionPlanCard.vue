<script setup lang="ts">
// 展示检测题单和覆盖缺口，由外层决定能否确认开始检测。
import { FileText, ClipboardCheck, Check } from '@lucide/vue';
import { Dialog, DialogContent, DialogTitle, DialogDescription } from '../../components/ui/dialog';
import { ref, computed } from 'vue';
import type { components } from '../../../../../contracts/generated/http/schema';
import { Button } from '../../components/ui/button';

const props = defineProps<{
  plan: components['schemas']['DetectionPlanPart'];
  canStart: boolean;
  busy: boolean;
}>();

const preview = ref(false);
const gapCounts = computed(() => {
  const counts = new Map<string, number>();
  for (const gap of props.plan.gaps) counts.set(gap, (counts.get(gap) ?? 0) + 1);
  return Array.from(counts);
});
const emit = defineEmits<{ start: []; adjust: [] }>();
</script>

<template>
  <section class="plan" aria-label="检测题单">
    <h4><FileText :size="16" aria-hidden="true" />检测题单 · {{ plan.question_count }} 题</h4>
    <p v-if="plan.topics?.length">{{ plan.topics.join('、') }}</p>
    <ul v-if="plan.gaps.length">
      <li v-for="[gap, count] in gapCounts" :key="gap">
        <strong v-if="count > 1">{{ count }} 项缺题。</strong>{{ gap }}
      </li>
    </ul>
    <Button v-if="canStart" :disabled="busy" type="button" size="sm" @click="preview = true">
      确认检测范围
    </Button>
    <Dialog v-if="canStart" v-model:open="preview">
      <DialogContent class="quiz-plan rounded-3xl bg-white p-6">
        <DialogTitle>确认检测范围</DialogTitle>
        <div class="rounded-xl bg-blue-50 p-4 text-base font-semibold">
          <strong class="plan-heading"
            ><ClipboardCheck />{{ plan.topics?.length === 1 ? plan.topics[0] : '本次检测' }}</strong
          >
          <small>{{ plan.topics?.length || 0 }} 项能力 · 共 {{ plan.question_count }} 题</small>
        </div>
        <ul class="m-0 list-none p-0 grid gap-2 overflow-auto max-h-[36vh]">
          <li v-for="topic in plan.topics" :key="topic"><Check /> {{ topic }}</li>
          <li v-for="[gap] in gapCounts" :key="gap">{{ gap }}</li>
        </ul>
        <DialogDescription
          >每次提交一整题，结束后一起看反馈。跳过后不能补答，关闭页面后无法继续。</DialogDescription
        >
        <div class="flex flex-wrap items-center justify-end gap-2">
          <Button
            variant="ghost"
            class="mr-auto"
            @click="
              preview = false;
              emit('adjust');
            "
            >调整范围</Button
          >
          <Button variant="outline" @click="preview = false">暂不开始</Button>
          <Button
            :disabled="busy"
            @click="
              preview = false;
              emit('start');
            "
            >确认并开始</Button
          >
        </div>
      </DialogContent>
    </Dialog>
  </section>
</template>

<style scoped>
.plan-heading {
  display: flex;
  gap: 10px;
  align-items: center;
  font-size: 18px;
}
.plan-heading svg {
  color: #315ed8;
  flex: none;
}
small {
  display: block;
  margin: 6px 0 0 34px;
  color: #566f95;
  font-size: 14px;
}
li {
  display: flex;
  gap: 8px;
  align-items: center;
  font-size: 15px;
  line-height: 1.8;
}
li svg {
  color: #148169;
  width: 18px;
  flex: none;
}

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
