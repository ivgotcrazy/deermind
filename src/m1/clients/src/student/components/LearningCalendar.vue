<script setup lang="ts">
import { Button } from './ui/button';
import { ref, computed, watch } from 'vue';
import { ChevronLeft, ChevronRight, Footprints } from '@lucide/vue';
import type { BookSession, BookTypes } from '../../shared/book/editions';
import { get } from '../../shared/api/http';
const props = defineProps<{
  selected?: string;
  growth: BookTypes['LearningGrowth'];
  space: string;
  session: BookSession;
}>();
const emit = defineEmits<{ day: [date: string] }>();
const month = ref(props.selected?.slice(0, 7) || props.growth.month),
  data = ref(props.growth),
  failed = ref(false),
  retry = ref(0);
const start = computed(() => new Date(month.value + '-01T00:00:00Z'));
function shift(n: number) {
  const d = new Date(start.value);
  d.setUTCMonth(d.getUTCMonth() + n);
  return d.toISOString().slice(0, 7);
}
const days = computed(() =>
  Array.from({ length: new Date(Date.parse(shift(1) + '-01') - 86400000).getUTCDate() }, (_, i) => {
    const day = month.value + '-' + String(i + 1).padStart(2, '0');
    return { day, record: data.value.calendar.find((d) => d.day === day) };
  }),
);
watch(
  () => props.selected,
  (v) => {
    if (v) month.value = v.slice(0, 7);
  },
);
watch(
  [month, retry, () => props.growth],
  async (_, __, cleanup) => {
    failed.value = false;
    if (props.growth.month === month.value) {
      data.value = props.growth;
      return;
    }
    const request = new AbortController();
    cleanup(() => request.abort());
    try {
      const result = await get('/api/m1/learning-spaces/{space_id}/growth', {
        params: { space_id: props.space },
        session: props.session,
        query: { month: month.value },
        signal: request.signal,
      });
      if (!request.signal.aborted) data.value = result;
    } catch {
      if (!request.signal.aborted) failed.value = true;
    }
  },
  { immediate: true },
);
</script>
<template>
  <div class="dates">
    <header>
      <Button variant="ghost" aria-label="上个月" @click="month = shift(-1)"><ChevronLeft /></Button
      >{{ month
      }}<Button
        variant="ghost"
        aria-label="下个月"
        :disabled="month >= growth.month"
        @click="month = shift(1)"
      >
        <ChevronRight />
      </Button>
    </header>
    <Button v-if="failed" variant="ghost" @click="retry++">学习记录暂时没连上，重新查看</Button>
    <div v-else-if="month !== data.month" role="status">正在加载…</div>
    <div v-else class="month">
      <span v-for="w in '一二三四五六日'" :key="w">{{ w }}</span><span
        v-for="n in (start.getUTCDay() + 6) % 7"
        :key="n"
      ></span>
      <Button
        v-for="(d, index) in days"
        :key="d.day"
        variant="ghost"
        :class="{ lit: d.record?.credited }"
        :aria-current="d.day === growth.day ? 'date' : undefined"
        :disabled="!d.record"
        :aria-pressed="selected === d.day"
        :aria-label="d.day + (d.record?.credited ? ' 已打卡' : d.record ? ' 有记录' : '')"
        @click="emit('day', d.day)"
      >
        {{ index + 1 }}<Footprints v-if="d.record?.credited" :size="14" />
      </Button>
    </div>
    <p>绿色是打卡日。点有记录的日期，可以回看当天的学习。</p>
  </div>
</template>
<style scoped>
button {
  height: auto;
  font: inherit;
  padding: 0;
  white-space: normal;
}
header,
button {
  display: flex;
  align-items: center;
  justify-content: center;
  min-width: 44px;
  min-height: 44px;
}
header {
  justify-content: space-between;
  font-weight: bold;
  margin-bottom: 12px;
}
.month {
  display: grid;
  grid-template-columns: repeat(7, 1fr);
  text-align: center;
  gap: 4px;
}
button {
  border-radius: 12px;
  color: #315ed8;
  background: #edf4ff;
  gap: 2px;
}
button:disabled {
  background: transparent;
  color: #526580;
}
.lit {
  background: #e5f7f0;
  color: #106356;
}
[aria-current] {
  outline: 2px solid #315ed8;
}
button[aria-pressed='true'] {
  background: #315ed8;
  color: white;
}
.month button {
  position: relative;
}
.month button :deep(svg) {
  position: absolute;
  bottom: 0;
  right: 0;
  width: 12px;
}
p {
  margin: 14px 0 0;
  color: #526580;
}
</style>
