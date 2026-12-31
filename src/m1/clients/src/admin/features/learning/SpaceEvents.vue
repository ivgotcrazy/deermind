<script setup lang="ts">
// 按活动、时间等条件查询空间事件，并从列表打开事件详情。
import { pageSize } from '../tablePage';
import PagedTable from '../PagedTable.vue';
import { ref, watch } from 'vue';
import {
  ElInput,
  ElButton,
  ElDatePicker,
  ElSelect,
  ElOption,
  ElTableColumn,
  ElDrawer,
  ElCollapse,
  ElCollapseItem,
  ElDescriptions,
  ElDescriptionsItem,
} from 'element-plus';
import { get } from '../../../shared/api/http';
import type { DomainSession } from '../domain/api';
import { eventNames, rememberSpace, spacePosition, type AuditEvent } from './spaceLocation';

const props = defineProps<{
  session: DomainSession;
  space: string;
  position: number;
  tracing: boolean;
}>();
const emit = defineEmits<{ trace: [id: string, title: string] }>();
const type = ref(''),
  day = ref(''),
  activity = ref(''),
  number = ref('');
const activities = ref<{ id: string; name: string }[]>([]);
watch(
  () => props.space,
  async (space) => {
    activities.value = [];
    try {
      const data = await get('/api/m1/learning-spaces/{scope_id}/conversation', {
        session: props.session,
        params: { scope_id: space },
        query: { view: 'activity_tree', limit: 100 },
      });
      if (space === props.space && 'items' in data)
        activities.value = data.items.flatMap((x) =>
          'name' in x ? [{ id: x.activity_ref.activity_id, name: x.name }] : [],
        );
    } catch {
      /* 目录暂不可用时仍可输入活动编号筛选。 */
    }
  },
  { immediate: true },
);
const events = ref<AuditEvent[]>([]),
  busy = ref(false),
  error = ref(''),
  page = ref(1),
  total = ref(0),
  upper = ref<number>();
type Detail = {
  event: AuditEvent;
  fields: Record<string, unknown>;
  content?: unknown;
  evidence_count: number;
  changes: Record<string, unknown>[];
};
const detail = ref<Detail>(),
  eventId = ref(''),
  detailError = ref('');
let revision = 0,
  detailRequest = 0;
const uuid = /^[\da-f]{8}-[\da-f]{4}-[\da-f]{4}-[\da-f]{4}-[\da-f]{12}$/i;
function time(s: string | null) {
  return s
    ? new Date(s).toLocaleString('zh-CN', { timeZone: 'Asia/Shanghai', hour12: false })
    : '未记录';
}
// 翻页沿用已提交的筛选和首屏序号上界，不带入输入框里尚未提交的改动。
const applied = ref({ type: '', day: '', activity: '', number: '' });
function applyFilters() {
  applied.value = {
    type: type.value,
    day: day.value,
    activity: activity.value,
    number: number.value,
  };
  upper.value = undefined;
  page.value = 1;
}
watch(pageSize, () => (page.value = 1));
watch([applied, page, pageSize], list);
async function list() {
  const ticket = ++revision;
  error.value = '';
  busy.value = true;
  events.value = [];
  const q = applied.value;
  try {
    const value = q.number.trim(),
      act = q.activity?.trim();
    if (act && !uuid.test(act)) throw Error('请输入完整的活动编号。');
    if (
      value &&
      !uuid.test(value) &&
      !(/^[1-9]\d*$/.test(value) && Number.isSafeInteger(Number(value)))
    )
      throw Error('请输入事件序号或完整的事件编号。');
    const data = await get('/api/m1/learning-spaces/{space_id}/events', {
      session: props.session,
      params: { space_id: props.space },
      query: {
        newest_first: true,
        event_type: q.type ? [q.type] : undefined,
        day: q.day || undefined,
        activity_id: act || undefined,
        event_id: uuid.test(value) ? value : undefined,
        sequence: value && !uuid.test(value) ? Number(value) : undefined,
        offset: (page.value - 1) * pageSize.value,
        limit: pageSize.value,
        upper_seq: upper.value,
      },
    });
    if (ticket !== revision) return;
    events.value = data.items as AuditEvent[];
    total.value = Number(data.total);
    upper.value = Number(data.upper_seq);
  } catch (e) {
    if (ticket === revision) {
      total.value = 0;
      error.value = (e as Error).message;
    }
  } finally {
    if (ticket === revision) busy.value = false;
  }
}
function filter() {
  rememberSpace({
    type: type.value,
    day: day.value,
    activity: activity.value,
    number: number.value,
  });
  applyFilters();
}
let origin = '';
function restoreFocus() {
  if (!eventId.value && origin) document.getElementById('event-open-' + origin)?.focus();
}
function closeEvent() {
  void open('', false);
  rememberSpace({ event: undefined });
}
defineExpose({ eventId, closeEvent, restoreFocus });
async function open(id: string, push = true) {
  const ticket = ++detailRequest;
  if (id) origin = id;
  eventId.value = id;
  detail.value = undefined;
  detailError.value = '';
  if (push) rememberSpace({ event: id }, true);
  if (!id) return;
  try {
    const data = await get('/api/m1/learning-spaces/{space_id}/events/{event_id}', {
      session: props.session,
      params: { space_id: props.space, event_id: id },
    });
    if (ticket === detailRequest) detail.value = data as unknown as Detail;
  } catch (e) {
    if (ticket === detailRequest) detailError.value = (e as Error).message;
  }
}
watch(
  () => [props.space, props.position],
  (_, prior) => {
    const q = spacePosition();
    type.value = q.get('type') || '';
    day.value = q.get('day') || '';
    activity.value = q.get('activity') || '';
    number.value = q.get('number') || '';
    // 抽屉前进、后退保持原页和序号上界，只有空间或筛选条件变化才重查。
    const last = applied.value;
    if (
      prior?.[0] !== props.space ||
      type.value !== last.type ||
      day.value !== last.day ||
      activity.value !== last.activity ||
      number.value !== last.number
    )
      applyFilters();
    const id = q.get('event') || '';
    if (id !== eventId.value || prior?.[0] !== props.space) void open(id, false);
  },
  { immediate: true },
);
const goalStates: Record<string, string> = {
  met: '已达标',
  needs_strengthening: '需加强',
  unknown: '待确认',
};
const fieldNames: Record<string, string> = {
  reason: '原因',
  reason_code: '原因',
  role: '发言人',
  node_id: '活动节点',
  outcome: '处理结果',
  activity_ref: '活动',
  message_ref: '消息',
  submission_ref: '作答',
  task_use_ref: '本次出题',
  round_ref: '检测轮',
  plan_ref: '题单',
  adoption_ref: '空间采用版本',
  current_state_applied: '已更新当前状态',
  target_basis_ref: '目标依据',
  input_ref: '输入',
  result_ref: '结果',
  snapshot_ref: '掌握快照',
  goal_evaluation_ref: '目标评价',
  previous_current_ref: '上次评价',
  help_basis_ref: '帮助记录',
};
const aspectNames: Record<string, string> = {
  independent: '独立',
  understanding: '理解',
  transfer: '迁移',
  retention: '保持',
};
function display(value: unknown): string {
  if (value == null) return '未知';
  if (Array.isArray(value)) return value.map(display).join('\n');
  if (typeof value === 'object') {
    const x = value as Record<string, unknown>;
    return String(x.text ?? x.id ?? JSON.stringify(x));
  }
  return String(value);
}
function percent(value: unknown) {
  return value == null ? '尚无观测' : (Number(value) * 100).toFixed(1) + '%';
}
</script>
<template>
  <form class="admin-list-toolbar" @submit.prevent="filter">
    <label
      >发生日期<ElDatePicker
        v-model="day"
        type="date"
        value-format="YYYY-MM-DD"
        placeholder="全部日期"
    /></label>
    <label
      >事件类型<ElSelect v-model="type" clearable filterable allow-create placeholder="全部类型"
        ><ElOption
          v-for="(name, key) in eventNames"
          :key="key"
          :label="name"
          :value="key" /></ElSelect
    ></label>
    <label
      >活动<ElSelect
        v-model="activity"
        clearable
        filterable
        allow-create
        default-first-option
        placeholder="选择活动或输入编号"
        ><ElOption v-for="a in activities" :key="a.id" :label="a.name" :value="a.id" /></ElSelect
    ></label>
    <label>事件编号<ElInput v-model="number" clearable placeholder="输入序号或事件编号" /></label
    ><ElButton native-type="submit" type="primary">筛选</ElButton>
  </form>
  <p v-if="error" role="alert">
    {{ error }} <ElButton link type="primary" @click="list">重新读取</ElButton>
  </p>
  <PagedTable
    v-else
    v-model:page="page"
    :total="total"
    :loading="busy"
    :data="events"
    class="admin-list-table"
    row-key="event_id"
    :empty-text="busy ? '正在读取空间事件…' : '没有符合条件的空间事件。'"
  >
    <ElTableColumn prop="scope_event_seq" label="序号" width="76" />
    <ElTableColumn label="事件" min-width="140"
      ><template #default="{ row }">{{
        eventNames[row.event_type] ?? row.event_type
      }}</template></ElTableColumn
    >
    <ElTableColumn label="发生时间" min-width="158"
      ><template #default="{ row }">{{ time(row.occurred_at) }}</template></ElTableColumn
    >
    <ElTableColumn label="证据引用" min-width="132"
      ><template #default="{ row }"
        ><ElButton
          v-if="row.evidence_count"
          link
          type="primary"
          @click="emit('trace', row.event_id, eventNames[row.event_type] ?? row.event_type)"
          >被 {{ row.evidence_count }} 条评价证据引用</ElButton
        >
      </template></ElTableColumn
    >
    <ElTableColumn label="操作" width="100"
      ><template #default="{ row }"
        ><ElButton
          :id="'event-open-' + row.event_id"
          link
          type="primary"
          @click="open(row.event_id)"
          >查看详情</ElButton
        ></template
      ></ElTableColumn
    >
  </PagedTable>
  <ElDrawer
    v-if="!tracing"
    :model-value="!!eventId"
    title="事件详情"
    size="min(620px, 95vw)"
    @closed="restoreFocus"
    @update:model-value="
      (v) => {
        if (!v) closeEvent();
      }
    "
  >
    <p v-if="detailError" role="alert">{{ detailError }}</p>
    <p v-else-if="!detail">正在读取事件…</p>
    <template v-else
      ><h3>{{ eventNames[detail.event.event_type] ?? detail.event.event_type }}</h3>
      <ElDescriptions :column="1" border
        ><ElDescriptionsItem label="序号">{{ detail.event.scope_event_seq }}</ElDescriptionsItem>
        <ElDescriptionsItem label="发生时间">{{
          time(detail.event.occurred_at)
        }}</ElDescriptionsItem><ElDescriptionsItem label="记录时间">{{
          time(detail.event.recorded_at)
        }}</ElDescriptionsItem>
      </ElDescriptions>
      <section v-if="detail.content && detail.event.event_type !== 'GoalEvaluationCompleted'">
        <h4>
          {{ detail.event.event_type === 'AnswerSubmitted' ? '原始作答' : '消息内容' }}
        </h4>
        <p class="fact-text">{{ display(detail.content) }}</p>
      </section>
      <section v-for="(change, i) of detail.changes" :key="i">
        <h4>
          {{
            change.kind === 'goal'
              ? '目标状态变化'
              : (aspectNames[String(change.aspect_code)] ?? '评价更新')
          }}
        </h4>
        <p v-if="change.kind === 'goal'">
          {{ change.before ? goalStates[String(change.before)] : '首次计算' }} →
          {{ goalStates[String(change.after)] ?? '待确认' }}
        </p>
        <template v-else
          ><p>观测概率 {{ percent(change.p_obs_before) }} → {{ percent(change.p_obs_after) }}</p>
          <p>
            掌握估计 {{ percent(change.p_current_before) }} → {{ percent(change.p_current_after) }}
          </p></template
        >
        <p v-if="change.claim_id">
          评价判据 {{ change.claim_id }} · v{{ change.claim_revision }}
          <template v-if="change.method_id">
            · 方法 {{ change.method_id }} · v{{ change.method_version }}</template
          >
        </p>
        <p v-if="change.algorithm_ref">
          算法 {{ change.algorithm_ref }} · 参数 {{ change.parameter_ref }}
        </p>
      </section>
      <ElButton
        v-if="detail.evidence_count"
        link
        type="primary"
        @click="
          emit('trace', eventId, eventNames[detail.event.event_type] ?? detail.event.event_type)
        "
        >被 {{ detail.evidence_count }} 条评价证据引用</ElButton
      >
      <ElCollapse :key="eventId" class="identifiers">
        <ElCollapseItem title="事件编号与关联记录" name="references">
          <ElDescriptions :column="1" border>
            <ElDescriptionsItem label="事件编号">{{ detail.event.event_id }}</ElDescriptionsItem>
            <ElDescriptionsItem label="记录模块">{{ detail.event.producer }}</ElDescriptionsItem>
            <ElDescriptionsItem
              v-for="(value, key) in detail.fields"
              :key="key"
              :label="fieldNames[key] ?? key"
              >{{ display(value) }}</ElDescriptionsItem
            >
          </ElDescriptions>
        </ElCollapseItem>
      </ElCollapse>
    </template>
    <template #footer><ElButton @click="closeEvent">关闭</ElButton></template>
  </ElDrawer>
</template>
<style scoped>
.admin-list-toolbar {
  flex-wrap: wrap;
  align-items: end;
  gap: 12px;
}
.admin-list-toolbar label {
  display: grid;
  gap: 5px;
}
.el-select {
  width: 160px;
}
.identifiers {
  margin-top: 20px;
}
.fact-text {
  white-space: pre-wrap;
  overflow-wrap: anywhere;
}
</style>
