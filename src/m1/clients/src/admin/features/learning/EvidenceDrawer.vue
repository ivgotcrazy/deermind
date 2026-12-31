<script setup lang="ts">
// 从目标或事件追溯评价证据，再沿证据引用查看原始事件。
import AdminDisclosure from '../../components/AdminDisclosure.vue';
import { computed, ref, nextTick } from 'vue';
import { ElButton, ElDrawer } from 'element-plus';
import type { components } from '../../../../../contracts/generated/http/schema';
import { get } from '../../../shared/api/http';
import type { DomainSession } from '../domain/api';
import { methodNames } from './methodNames';
import EvidenceSource from './EvidenceSource.vue';

type Schema = components['schemas'];
const props = defineProps<{
  session: DomainSession;
  spaceId: string;
  methodLabels: Record<string, string>;
  domain?: string;
  subject: string;
  fromEvent: boolean;
  evidenceSubjects: Record<string, string>;
}>();
const extraLabels = ref<Record<string, string>>({});
const trace = ref(false);
const active = ref(false);
const evidenceList = ref<Schema['EvidenceSummary'][]>([]);
const evidence = ref<Schema['EvidenceView']>();
const source = ref<Schema['SourceExcerpt']>();
const evidenceCursor = ref<string>();
const traceError = ref('');
const traceLoading = ref(false);
type Selection =
  | {
      result_id: string;
      item_id: string;
      method_id?: string;
      method_version?: number;
      aspect_code: 'independent' | 'understanding' | 'transfer' | 'retention';
    }
  | { event_id: string };
const traceSelection = ref<Selection>();
const emit = defineEmits<{
  position: [evidence?: string, source?: string];
  close: [];
  closed: [];
  closeAll: [];
}>();
let traceRequest = 0;

const linkedQuestion = ref<Schema['SourceExcerpt']>();
const back = ref<InstanceType<typeof ElButton>>();
const listButtons = ref<HTMLElement>();
const lastChosen = ref('');
const originalTime = computed(() => {
  const item = evidenceList.value.find(
    (row) => row.evidence_ref.id === evidence.value?.evidence_id,
  );
  return source.value && item?.timed_event_id === source.value.event_id ? item.occurred_at : null;
});
const sourceLabels = { detection: '正式检测', answer: '学生作答', teaching: '教学机会' };
const listTime = new Intl.DateTimeFormat('zh-CN', {
  timeZone: 'Asia/Shanghai',
  month: 'long',
  day: 'numeric',
  hour: '2-digit',
  minute: '2-digit',
  hourCycle: 'h23',
});
const aspects: Record<string, string> = {
  independent: '独立',
  understanding: '理解',
  transfer: '迁移',
  retention: '保持',
};
const qualifications: Record<string, string> = {
  eligible: '符合评价条件',
  ineligible: '不符合评价条件',
  unknown: '依据不足',
};

function evidenceState(item: { verdict?: string | null; qualification: string }) {
  if (item.verdict === 'positive') return '正向证据';
  if (item.verdict === 'negative') return '反向证据';
  return qualifications[item.qualification] ?? '待确认';
}

function percent(value?: number | null) {
  return value == null ? '未观测' : `${(100 * value).toFixed(1)}%`;
}

async function openTrace(selection: Selection, evidenceId?: string, sourceId?: string) {
  traceSelection.value = selection;
  evidenceList.value = [];
  evidence.value = undefined;
  source.value = undefined;
  evidenceCursor.value = undefined;
  active.value = true;
  trace.value = true;
  await readEvidenceList();
  while (
    evidenceId &&
    evidenceCursor.value &&
    !evidenceList.value.some((row) => row.evidence_ref.id === evidenceId)
  ) {
    const cursor = evidenceCursor.value;
    await readEvidenceList(cursor);
    if (evidenceCursor.value === cursor) break;
  }
  if (evidenceId && evidenceList.value.some((r) => r.evidence_ref.id === evidenceId))
    await readEvidence(evidenceId, sourceId);
}

async function readEvidenceList(cursor?: string) {
  const scope_id = props.spaceId;
  const selection = traceSelection.value;
  if (!scope_id || !selection) return;
  const request = ++traceRequest;
  traceLoading.value = true;
  traceError.value = '';
  try {
    const data = await get('/api/m1/evaluation/spaces/{scope_id}/basis', {
      session: props.session,
      params: { scope_id },
      query: { view: 'item_id' in selection ? 'target' : 'event', ...selection, cursor },
    });
    if (request !== traceRequest) return;
    evidenceList.value = cursor
      ? [...evidenceList.value, ...(data.items ?? [])]
      : (data.items ?? []);
    evidenceCursor.value = data.next_cursor ?? undefined;
    if (props.domain) {
      const missing = (data.items ?? []).filter(
        (r) =>
          !props.methodLabels[r.method_id + ':' + r.method_version] &&
          !extraLabels.value[r.method_id + ':' + r.method_version],
      );
      const labels = await methodNames(
        props.session,
        props.domain,
        missing.flatMap((r) =>
          r.method_id && r.method_version
            ? [
                {
                  kind: 'solution' as const,
                  object_id: r.method_id,
                  version: r.method_version,
                },
              ]
            : [],
        ),
      );
      if (request === traceRequest) Object.assign(extraLabels.value, labels);
    }
  } catch (caught) {
    if (request === traceRequest) traceError.value = (caught as Error).message;
  } finally {
    if (request === traceRequest) traceLoading.value = false;
  }
}

async function readEvidence(evidence_id: string, event_id?: string) {
  const scope_id = props.spaceId;
  if (!scope_id) return;
  const request = ++traceRequest;
  source.value = undefined;
  traceLoading.value = true;
  traceError.value = '';
  try {
    const data = await get('/api/m1/evaluation/spaces/{scope_id}/basis', {
      session: props.session,
      params: { scope_id },
      query: { view: 'evidence', evidence_id, event_id },
    });
    if (request !== traceRequest) return;
    linkedQuestion.value = undefined;
    if (data.source && data.evidence) {
      // 只沿服务端列入本条证据的事件引用补读原题，作答正文中的编号本身不足以建立关联。
      const allowed = data.evidence.source_refs.map((ref) => ref.event_id);
      for (const part of data.source.content) {
        if (!part || typeof part !== 'object' || Array.isArray(part)) continue;
        const questionId = 'task_use_event_id' in part ? part.task_use_event_id : undefined;
        if (
          typeof questionId !== 'string' ||
          !allowed.includes(questionId) ||
          questionId === event_id
        )
          continue;
        const linked = await get('/api/m1/evaluation/spaces/{scope_id}/basis', {
          session: props.session,
          params: { scope_id },
          query: { view: 'evidence', evidence_id, event_id: questionId },
        });
        if (request !== traceRequest) return;
        linkedQuestion.value = linked.source ?? undefined;
        break;
      }
    }
    evidence.value = data.evidence ?? undefined;
    source.value = data.source ?? undefined;
  } catch (caught) {
    if (request === traceRequest) traceError.value = (caught as Error).message;
  } finally {
    if (request === traceRequest) traceLoading.value = false;
  }
}

function resetTrace() {
  trace.value = false;
  ++traceRequest;
  traceLoading.value = false;
  traceSelection.value = undefined;
  emit('close');
}

function backToEvidenceList() {
  ++traceRequest;
  traceLoading.value = false;
  traceError.value = '';
  evidence.value = undefined;
  source.value = undefined;
}

async function selectEvidence(id: string) {
  emit('position', id);
  lastChosen.value = id;
  await readEvidence(id);
  if (evidence.value) {
    await nextTick();
    back.value?.ref?.focus();
  }
}
async function returnToList() {
  emit('position');
  backToEvidenceList();
  await nextTick();
  listButtons.value
    ?.querySelector<HTMLButtonElement>(`[data-evidence="${lastChosen.value}"]`)
    ?.focus();
}
const listSubject = computed(() => {
  const groups = new Set(
    evidenceList.value.map((item) => props.evidenceSubjects[item.evidence_ref.id]),
  );
  return groups.size === 1 ? [...groups][0] || props.subject : props.subject;
});
const sources = computed(() => {
  const refs = evidence.value?.source_refs ?? [];
  return [...new Set(refs.map((ref) => ref.event_id))].map((id) => ({
    id,
    answer: refs.some((ref) => ref.event_id === id && ref.path === '/answer'),
  }));
});
function backOneLevel(done: () => void) {
  if (evidence.value) void returnToList();
  else done();
}
function closeAll() {
  if (props.fromEvent) emit('closeAll');
  trace.value = false;
}
function closed() {
  if (trace.value) return;
  active.value = false;
  emit('closed');
}
defineExpose({
  active,
  openTrace,
  dismiss: () => {
    trace.value = false;
  },
});
</script>
<template>
  <ElDrawer
    v-model="trace"
    class="trace-drawer"
    :title="evidence ? '证据详情' : '评价证据'"
    :before-close="backOneLevel"
    :show-close="false"
    :close-on-click-modal="false"
    :close-on-press-escape="true"
    size="min(600px, 96vw)"
    @close="resetTrace"
    @closed="closed"
  >
    <template #header="{ titleId, titleClass }">
      <span :id="titleId" :class="titleClass">{{ evidence ? '证据详情' : '评价证据' }}</span>
      <ElButton text aria-label="关闭全部详情" @click="closeAll">×</ElButton>
    </template>
    <header>
      <p>{{ (evidence && evidenceSubjects[evidence.evidence_id]) || listSubject }}</p>
    </header>
    <p v-if="traceLoading" role="status">正在读取评价依据。</p>
    <p v-if="traceError" role="alert">{{ traceError }}</p>
    <template v-if="evidence">
      <span class="trace-tag" :data-verdict="evidence.verdict">{{ evidenceState(evidence) }}</span>
      <h3>{{ evidence.qualification === 'eligible' ? '评价依据' : '资格判定依据' }}</h3>
      <p>{{ evidence.reason }}</p>
      <AdminDisclosure v-if="evidence.use_review" title="这次为什么用这道题">
        <h4>
          {{ evidence.use_review.title }} ·
          {{ evidence.use_review.generated ? '本次生成' : '课程题库' }}
        </h4>
        <p>{{ evidence.use_review.reason }}</p>
        <blockquote>{{ evidence.use_review.prompt }}</blockquote>
        <ul v-if="Object.keys(evidence.use_review.coverage).length">
          <li v-for="(quote, requirement) in evidence.use_review.coverage" :key="requirement">
            <strong>{{ requirement }}</strong> · {{ quote }}
          </li>
        </ul>
      </AdminDisclosure>
      <div class="trace-change">
        {{ aspects[evidence.aspect_code] ?? evidence.aspect_code }} ·
        <template v-if="evidence.belief_change?.update_kind === 'observation'"
          >观测概率 {{ percent(evidence.belief_change.p_obs_before) }} →
          {{ percent(evidence.belief_change.p_obs_after) }}</template
        >
        <template v-else-if="evidence.belief_change"
          >教学后的估计 {{ percent(evidence.belief_change.p_current_before) }} →
          {{ percent(evidence.belief_change.p_current_after) }}</template
        >
        <template v-else>本条证据未更新概率。</template>
      </div>
      <h4>来源事件</h4>
      <div class="source-actions">
        <ElButton
          v-for="(item, index) in sources"
          :key="item.id"
          link
          type="primary"
          @click="
            emit('position', evidence.evidence_id, item.id);
            readEvidence(evidence.evidence_id, item.id);
          "
          >{{
            item.answer
              ? '查看原始作答'
              : '查看来源事实' + (sources.length > 1 ? ' ' + (index + 1) : '')
          }}</ElButton
        >
      </div>
      <EvidenceSource
        v-if="source"
        :excerpt="source"
        :paths="evidence.source_refs.filter((ref) => ref.event_id === source?.event_id)"
        :question="linkedQuestion"
        :issued-prompt="evidence.use_review?.prompt"
        :occurred-at="originalTime"
      />
      <AdminDisclosure v-if="source && evidence.source_spans.length" title="评价引用的原文">
        <p v-for="span in evidence.source_spans" :key="span.ref.event_id + span.quote">
          {{ span.quote }}
        </p>
      </AdminDisclosure>
    </template>
    <div v-else ref="listButtons" class="trace-list">
      <div v-for="item in evidenceList" :key="item.evidence_ref.id">
        <p v-if="item.occurred_at || item.source_activity" class="trace-origin">
          <time v-if="item.occurred_at" :datetime="item.occurred_at">{{
            listTime.format(new Date(item.occurred_at))
          }}</time>
          <span v-if="item.occurred_at && item.source_activity" aria-hidden="true"> · </span>
          {{ item.source_activity ? sourceLabels[item.source_activity] : '' }}
        </p>
        <article>
          <ElButton
            :data-evidence="item.evidence_ref.id"
            @click="selectEvidence(item.evidence_ref.id)"
          >
            {{ aspects[item.aspect_code] ?? item.aspect_code }} · {{ evidenceState(item) }}
          </ElButton>
          <p>
            {{
              evidenceSubjects[item.evidence_ref.id] ||
              [
                item.task_title,
                item.method_id &&
                  (methodLabels[item.method_id + ':' + item.method_version] ||
                    extraLabels[item.method_id + ':' + item.method_version] ||
                    '方法 ' + item.method_id),
                aspects[item.aspect_code],
              ]
                .filter(Boolean)
                .join(' · ')
            }}
          </p>
          <p>{{ item.reason }}</p>
        </article>
      </div>
      <p v-if="!evidenceList.length && !traceLoading && !traceError">暂无相关证据。</p>
      <ElButton v-if="evidenceCursor" @click="readEvidenceList(evidenceCursor)">更多证据</ElButton>
    </div>
    <template #footer>
      <ElButton v-if="evidence" ref="back" @click="returnToList">返回证据列表</ElButton>
      <ElButton v-else-if="fromEvent" @click="trace = false">返回事件详情</ElButton>
      <ElButton @click="closeAll">关闭</ElButton>
    </template>
  </ElDrawer>
</template>
<style scoped>
header {
  border-bottom: 1px solid var(--el-border-color);
  padding-bottom: 16px;
  margin-bottom: 22px;
}
h2 {
  font-size: 21px;
  line-height: 30px;
  margin: 13px 0 10px;
}
header p,
article p {
  font-size: 13px;
  color: var(--el-text-color-secondary);
  margin: 0;
}
.trace-list {
  display: grid;
  gap: 16px;
}
.trace-origin {
  margin: 0 0 10px;
  color: var(--el-text-color-secondary);
  font-size: 13px;
}
article,
.trace-change {
  background: var(--el-fill-color-light);
  border: 1px solid var(--el-border-color);
  border-radius: 4px;
  padding: 13px;
  overflow-wrap: anywhere;
}
article {
  min-height: 100px;
}
article button {
  background: none;
  padding: 0;
  border: 0;
  font: inherit;
  font-size: 14px;
  font-weight: 600;
  color: var(--el-color-primary);
  cursor: pointer;
  text-align: left;
}
article p {
  margin-top: 12px;
}
.trace-tag {
  display: inline-flex;
  padding: 4px 16px;
  font-size: 12px;
  border-radius: 4px;
  background: #fff0d6;
}
.trace-tag[data-verdict='positive'] {
  background: var(--admin-success-bg);
  color: var(--admin-success-text);
}
h3 {
  font-size: 18px;
  margin: 18px 0 10px;
}
h3 + p {
  margin: 0;
}
.trace-change {
  margin: 35px 0 27px;
  padding: 18px 14px;
  font-size: 14px;
  font-weight: 600;
}
h4 {
  font-size: 15px;
  margin: 0 0 16px;
}
.source-actions {
  display: flex;
  gap: 14px;
  flex-wrap: wrap;
}
details {
  margin-top: 15px;
  color: var(--el-text-color-secondary);
  font-size: 13px;
}
</style>
