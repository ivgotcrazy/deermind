<script setup lang="ts">
import { studyTitle } from '../features/conversation/activityLabels';
import { computed, nextTick, ref, watch } from 'vue';
import { BookOpen, ClipboardCheck, MessagesSquare, ChevronRight, Mountain } from '@lucide/vue';
import type { BookSession, BookTypes } from '../../shared/book/editions';
import { get } from '../../shared/api/http';
import { Button } from './ui/button';
import ReadingSelect from './ui/ReadingSelect.vue';
import Input from './ui/Input.vue';
import LearningCalendar from './LearningCalendar.vue';

type RecordInfo = BookTypes['LearningRecord'];
const props = defineProps<{
  scope: string;
  session: BookSession;
  busy: boolean;
  refresh: number;
  activityId?: string;
  request?: { day: string; teaching: boolean };
}>();
const emit = defineEmits<{ select: [item: BookTypes['ActivityView'], resume: boolean] }>();
const kinds = {
  teaching: '教学',
  detection: '检测',
  chat: '自由交谈',
  challenge: '每日挑战',
} as const;
const icons = {
  teaching: BookOpen,
  detection: ClipboardCheck,
  chat: MessagesSquare,
  challenge: Mountain,
};
const statuses = {
  active: '进行中',
  paused: '待继续',
  ended: '已结束',
  done: '已完成',
  expired: '已过期',
  interrupted: '已中断',
  pending: '待确认',
};
const options = (label: string, values: Record<string, string>) => [
  { label, value: 'all' },
  ...Object.entries(values).map(([value, label]) => ({ label, value })),
];
const types = options('全部类型', kinds);
const states = options('全部状态', statuses);
const kind = ref<RecordInfo['kind'] | 'all'>('all');
const status = ref<RecordInfo['status'] | 'all'>('all');
const keyword = ref('');
const day = ref('');
const growth = ref<BookTypes['LearningGrowth']>();
const calendarError = ref(false);
const retry = ref(0);
const results = ref<HTMLElement>();
const filtered = computed(
  () => !!(day.value || keyword.value || status.value !== 'all' || kind.value !== 'all'),
);
function clear() {
  keyword.value = '';
  day.value = '';
  kind.value = 'all';
  status.value = 'all';
}
watch(
  () => props.request,
  (r) => {
    if (!r) return;
    clear();
    day.value = r.day;
    if (r.teaching) kind.value = 'teaching';
  },
  { immediate: true },
);
watch(
  [retry, () => props.refresh],
  async (_, __, cleanup) => {
    const op = new AbortController();
    cleanup(() => op.abort());
    calendarError.value = false;
    try {
      const value = await get('/api/m1/learning-spaces/{space_id}/growth', {
        params: { space_id: props.scope },
        session: props.session,
        signal: op.signal,
      });
      if (!op.signal.aborted) growth.value = value;
    } catch {
      if (!op.signal.aborted) calendarError.value = true;
    }
  },
  { immediate: true },
);
const pages = ref<BookTypes['ActivitySearchPage'][]>([]);
const rows = computed(() =>
  pages.value.flatMap((p) =>
    p.items.flatMap((item) => {
      const info = p.records?.find((r) => r.root_id === item.root_id);
      return info ? [{ info, item }] : [];
    }),
  ),
);
const loading = ref(false);
const error = ref(false);
let controller: AbortController | undefined;
async function load() {
  controller?.abort();
  const op = new AbortController();
  controller = op;
  loading.value = true;
  error.value = false;
  const first = rows.value.length;
  try {
    const page = await get('/api/m1/learning-spaces/{scope_id}/activity-history', {
      params: { scope_id: props.scope },
      session: props.session,
      signal: op.signal,
      query: {
        record_type: kind.value,
        record_status: status.value === 'all' ? undefined : status.value,
        day: day.value || undefined,
        keyword: keyword.value.trim(),
        cursor: pages.value.at(-1)?.next_cursor ?? undefined,
        limit: 20,
      },
    });
    if (op.signal.aborted) return;
    if (!page.records || page.records.length !== page.items.length) throw Error();
    pages.value.push(page);
    if (first) {
      await nextTick();
      results.value?.querySelectorAll<HTMLButtonElement>('.record')[first]?.focus();
    }
  } catch {
    if (!op.signal.aborted) error.value = true;
  } finally {
    if (!op.signal.aborted) loading.value = false;
  }
}
watch(
  [day, kind, status, keyword, () => props.refresh, () => props.activityId],
  (_, __, cleanup) => {
    pages.value = [];
    loading.value = true;
    error.value = false;
    const timer = setTimeout(load, keyword.value ? 250 : 0);
    cleanup(() => {
      clearTimeout(timer);
      controller?.abort();
    });
  },
  { immediate: true },
);
const date = new Intl.DateTimeFormat('zh-CN', {
  timeZone: 'Asia/Shanghai',
  month: 'long',
  day: 'numeric',
  hour: '2-digit',
  minute: '2-digit',
});
</script>
<template>
  <div class="history">
    <section class="calendar" aria-label="学习日历">
      <Button v-if="calendarError" variant="ghost" @click="retry++"
        >暂时无法读取学习日历，重新查看</Button
      >
      <LearningCalendar
        v-else-if="growth"
        :growth="growth"
        :space="scope"
        :session="session"
        :selected="day"
        @day="day = day === $event ? '' : $event"
      />
      <span v-else role="status">正在读取学习日历…</span>
    </section>
    <section ref="results" class="results" aria-label="学习记录">
      <header>
        <h3>{{ day || '全部日期' }}</h3>
        <Button variant="ghost" @click="clear">清除筛选</Button>
      </header>
      <div class="filters">
        <Input
          v-model="keyword"
          maxlength="100"
          type="search"
          aria-label="搜索学习记录"
          placeholder="搜索学习记录"
        />
        <ReadingSelect v-model="kind" :options="types" aria-label="类型" />
        <ReadingSelect v-model="status" :options="states" aria-label="状态" />
      </div>
      <small v-if="pages.length" role="status">共 {{ pages[0]?.record_count }} 条</small>
      <Button
        v-for="{ item, info } in rows"
        :key="info.root_id"
        class="record"
        variant="ghost"
        :disabled="!!info.resume && busy"
        @click="emit('select', info.resume ?? item, !!info.resume)"
      >
        <span class="icon"><component :is="icons[info.kind]" /></span>
        <span
          ><b>{{ studyTitle(item.topic || item.name) }}</b>
          <small
            >{{ kinds[info.kind] }} · {{ statuses[info.status] }} · 最近
            {{ date.format(new Date(info.last_at)) }}</small
          ></span
        >
        <span class="go">{{ info.resume ? '继续' : '回顾' }} <ChevronRight /></span>
      </Button>
      <p v-if="loading" role="status">正在读取…</p>
      <p v-else-if="error" role="alert">
        暂时无法读取学习记录。<Button variant="ghost" @click="load">重试</Button>
      </p>
      <div v-else-if="!rows.length" class="empty">
        <b>{{ filtered ? '没有符合条件的记录' : '还没有学习记录' }}</b>
        <p>
          {{
            filtered
              ? '可以换个条件，或点上方的「清除筛选」。'
              : '有了第一次学习，就可以在这里回顾。'
          }}
        </p>
      </div>
      <Button v-else-if="pages.at(-1)?.next_cursor" variant="ghost" @click="load">加载更多</Button>
    </section>
  </div>
</template>
<style scoped>
.history {
  display: grid;
  grid-template-columns: 370px minmax(0, 1fr);
  gap: 16px;
  align-items: start;
}
.history section {
  background: white;
  border: 1px solid #dce6fa;
  border-radius: 18px;
  padding: 16px;
  min-width: 0;
}
header,
.go,
.icon {
  display: flex;
  align-items: center;
  gap: 8px;
}
header {
  justify-content: space-between;
  margin-bottom: 10px;
}
h3 {
  font-size: 18px;
  font-weight: 600;
}
.filters {
  display: grid;
  grid-template-columns: minmax(0, 1fr) repeat(2, 130px);
  gap: 10px;
}
.filters :is(input, button) {
  width: 100%;
  min-width: 0;
  min-height: 44px;
  font: inherit;
  padding: 8px;
  border: 1px solid #cedaf2;
  border-radius: 12px;
  background: white;
}
button {
  color: #315ed8;
  min-height: 44px;
}
.empty {
  text-align: center;
  padding: 42px 8px;
}
.record {
  width: 100%;
  height: auto;
  min-height: 76px;
  padding: 13px 4px;
  gap: 12px;
  justify-content: flex-start;
  border-radius: 0;
  text-align: left;
  white-space: normal;
  font-size: 18px;
  color: #182e52;
  border-bottom: 1px solid #ebf0fa;
}
.record b {
  font-weight: 600;
  overflow-wrap: anywhere;
  line-height: 1.6;
}
small {
  display: block;
  color: #546a90;
  margin-top: 6px;
  font-size: 15px;
  font-weight: 400;
  line-height: 1.55;
}
.go {
  margin-left: auto;
  white-space: nowrap;
  color: #315ed8;
  font-size: 16px;
  font-weight: 600;
}
.icon {
  width: 44px;
  height: 44px;
  flex-shrink: 0;
  justify-content: center;
  color: #315ed8;
  background: #eef3ff;
  border-radius: 12px;
}
@media (max-width: 959px) {
  .history {
    grid-template-columns: 1fr;
  }
  .calendar {
    padding-inline: 22px;
  }
}
</style>
