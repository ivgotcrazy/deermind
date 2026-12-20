<script setup lang="ts">
// 在管理端读取学生空间的教材采用、目标评价和事件，支持返回原来的证据位置。
import PagedTable from '../PagedTable.vue';
import { computed, ref, nextTick, onMounted, onBeforeUnmount } from 'vue';
import { ElEmpty, ElButton, ElInput, ElTableColumn } from 'element-plus';
import SpaceEvents from './SpaceEvents.vue';
import { spacePosition, rememberSpace } from './spaceLocation';
import EvidenceDrawer from './EvidenceDrawer.vue';
import type { components } from '../../../../../contracts/generated/http/schema';
import { get } from '../../../shared/api/http';
import AdoptedChapter from '../../../shared/content/AdoptedChapter.vue';
import type { DomainSession } from '../domain/api';
import { methodKey, methodNames } from './methodNames';
import KnowledgeOverview from '../../../shared/book/KnowledgeOverview.vue';

type Schema = components['schemas'];
const props = defineProps<{ session: DomainSession }>();
const spaces = ref<Schema['SpaceRow'][]>();
const search = ref('');
const appliedSearch = ref('');
const selected = ref<Schema['SpaceRow']>();
const adoption = ref<Schema['AdoptionView']>();
const goal = ref<Schema['SpaceGoalView']>();
const byKnowledge = ref(false);
let detailRequest = 0;
function locate(item: Schema['GoalItem']) {
  const card = document.getElementById('goal-' + item.item_id);
  card?.focus({ preventScroll: true });
  card?.scrollIntoView({ block: 'center' });
}
const domainId = ref<string>();
const methodLabels = ref<Record<string, string>>({});
const position = ref(0);
const error = ref('');
const tab = ref<'textbook' | 'goal' | 'events'>('textbook');
type Chosen =
  | {
      result_id: string;
      item_id: string;
      method_id?: string;
      method_version?: number;
      aspect_code: 'independent' | 'understanding' | 'transfer' | 'retention';
    }
  | { event_id: string };
const drawer = ref<InstanceType<typeof EvidenceDrawer>>();
const traceTitle = ref('');
function aspectGroups(item: Schema['ItemDecision']) {
  const groups: { ref?: Schema['SolutionRef']; aspects: Schema['AspectDecision'][] }[] =
    item.methods.map((m) => ({ ref: m.method_ref, aspects: m.aspects }));
  if (item.aspects?.length) groups.push({ aspects: item.aspects });
  return groups;
}
const evidenceSubjects = computed(() => {
  const result: Record<string, string> = {};
  for (const item of goal.value?.current?.result.items ?? []) {
    for (const method of aspectGroups(item)) {
      for (const aspect of method.aspects) {
        const name = method.ref && methodLabels.value[methodKey(method.ref)];
        for (const evidence of aspect.evidence_refs) {
          result[evidence.id] = [
            adoption.value?.snapshot.items.find((i) => i.item_id === item.item_id)?.title,
            aspects[aspect.aspect_code] ?? aspect.aspect_code,
            name,
          ]
            .filter(Boolean)
            .join(' · ');
        }
      }
    }
  }
  return result;
});
function openTrace(selection: Chosen, title: string, push = true) {
  traceTitle.value = title;
  if (push)
    rememberSpace(
      { trace: JSON.stringify(selection), subject: title, evidence: undefined, source: undefined },
      true,
    );
  const q = spacePosition();
  void drawer.value?.openTrace(
    selection,
    q.get('evidence') || undefined,
    q.get('source') || undefined,
  );
}
const aspects: Record<string, string> = {
  independent: '独立',
  understanding: '理解',
  transfer: '迁移',
  retention: '保持',
};
function time(value: string) {
  return new Intl.DateTimeFormat('zh-CN', {
    timeZone: 'Asia/Shanghai',
    year: 'numeric',
    month: '2-digit',
    day: '2-digit',
    hour: '2-digit',
    minute: '2-digit',
    hour12: false,
  }).format(new Date(value));
}
const labels = { textbook: '教材', goal: '学习目标', events: '空间事件' } as const;
function state(entry: { readiness: string; attainment?: string | null }) {
  if (entry.readiness === 'unprepared') return '准备不足';
  if (entry.attainment === 'met') return '已达标';
  if (entry.attainment === 'needs_strengthening') return '待加强';
  return '待确认';
}
let listRequest = 0;
async function list() {
  const ticket = ++listRequest;
  error.value = '';
  try {
    const keyword = search.value.trim();
    const found: Schema['SpaceRow'][] = [];
    let cursor: string | undefined;
    do {
      const data = await get('/api/m1/learning-spaces', {
        session: props.session,
        query: { keyword, cursor, limit: 100 },
      });
      if (ticket !== listRequest) return;
      found.push(...data.items);
      cursor = data.next_cursor ?? undefined;
    } while (cursor);
    appliedSearch.value = keyword;
    spaces.value = found;
  } catch (caught) {
    if (ticket === listRequest) error.value = (caught as Error).message;
  }
}
function searchList() {
  rememberSpace({ q: search.value });
  void list();
}
function leave() {
  selected.value = undefined;
  goal.value = undefined;
  adoption.value = undefined;
  error.value = '';
  rememberSpace(
    {
      space: undefined,
      tab: undefined,
      trace: undefined,
      subject: undefined,
      event: undefined,
      evidence: undefined,
      source: undefined,
      type: undefined,
      day: undefined,
      number: undefined,
      activity: undefined,
    },
    true,
  );
}
// 先恢复空间及对应页签，再等抽屉挂载后打开证据。恢复过程沿用已有历史记录。
async function restore() {
  const q = spacePosition();
  search.value = q.get('q') || '';
  const space = q.get('space');
  await list();
  if (location.hash.split('?')[0] !== '#spaces') return;
  if (!space) {
    selected.value = undefined;
    return;
  }
  try {
    const row =
      spaces.value?.find((x) => x.space_id === space) ??
      (await get('/api/m1/learning-spaces', { session: props.session, query: { space_id: space } }))
        .items[0];
    if (!row) {
      error.value = '找不到此学习空间。';
      selected.value = undefined;
      return;
    }
    if (selected.value?.space_id !== row.space_id) await enter(row, false);
    const t = q.get('tab');
    const requestedTab = t === 'goal' || t === 'events' ? t : 'textbook';
    if (tab.value !== requestedTab) await show(requestedTab, false);
    position.value++;
    await nextTick();
    if (q.has('trace'))
      openTrace(JSON.parse(q.get('trace')!), q.get('subject') || '评价证据', false);
    else drawer.value?.dismiss();
  } catch (e) {
    error.value = (e as Error).message;
  }
}
onMounted(() => {
  void restore();
  window.addEventListener('popstate', restore);
});
onBeforeUnmount(() => window.removeEventListener('popstate', restore));

// 方法名称按空间采用快照的引用读取。切换空间后，晚到的名称不能写入新空间。
async function enter(space: Schema['SpaceRow'], push = true) {
  selected.value = space;
  byKnowledge.value = false;
  adoption.value = undefined;
  goal.value = undefined;
  methodLabels.value = {};
  if (push) rememberSpace({ space: space.space_id, tab: 'textbook' }, true);
  await show('textbook', false);
  if (adoption.value && selected.value?.space_id === space.space_id) {
    const fixed = adoption.value as Schema['AdoptionView'];
    const data = await get('/api/m1/learning-spaces/{space_id}/goal', {
      session: props.session,
      params: { space_id: space.space_id },
    });
    const labels = await methodNames(
      props.session,
      data.domain_id,
      fixed.snapshot.items.flatMap((i) => (i.methods ?? []).map((m) => m.method_ref)),
    );
    if (selected.value?.space_id === space.space_id) {
      domainId.value = data.domain_id;
      methodLabels.value = labels;
    }
  }
}
async function show(selection: typeof tab.value, push = true) {
  const request = ++detailRequest;
  const space_id = selected.value?.space_id;
  if (!space_id) return;
  if (push && tab.value !== selection)
    rememberSpace(
      {
        tab: selection,
        trace: undefined,
        subject: undefined,
        event: undefined,
        evidence: undefined,
        source: undefined,
      },
      true,
    );
  tab.value = selection;
  error.value = '';
  try {
    const options = { session: props.session, params: { space_id } };
    if (selection === 'textbook') {
      const data = await get('/api/m1/learning-spaces/{space_id}', options);
      if (request === detailRequest && selected.value?.space_id === space_id) adoption.value = data;
    }
    if (selection === 'goal') {
      const fixed = adoption.value ?? (await get('/api/m1/learning-spaces/{space_id}', options));
      const data = await get('/api/m1/learning-spaces/{space_id}/goal', options);
      if (
        data.target_basis_ref.id !== fixed.target_basis_ref.id ||
        (data.extraction_id !== undefined &&
          data.extraction_id !== (fixed.snapshot.extraction_id ?? null)) ||
        (data.current &&
          (data.current.scope_id !== space_id ||
            data.current.target_basis_ref !== fixed.target_basis_ref.id))
      )
        throw new Error('目标版本已变化，请重新进入空间。');
      const labels = await methodNames(
        props.session,
        data.domain_id,
        data.current?.result.items.flatMap((item) =>
          item.methods.map((method) => method.method_ref),
        ) ?? [],
      );
      if (request === detailRequest && selected.value?.space_id === space_id) {
        adoption.value = fixed;
        domainId.value = data.domain_id;
        goal.value = data;
        methodLabels.value = labels;
      }
    }
  } catch (caught) {
    if (request === detailRequest && selected.value?.space_id === space_id)
      error.value = (caught as Error).message;
  }
}
</script>

<template>
  <section aria-label="学习空间" class="space-workspace">
    <p v-if="error" role="alert">{{ error }}</p>
    <template v-if="!selected">
      <form class="admin-list-toolbar" @submit.prevent="searchList">
        <label for="student-search">查找空间</label>
        <ElInput
          id="student-search"
          v-model="search"
          placeholder="学生姓名、账号、空间名称、教材或目标"
          clearable
        />
        <ElButton type="primary" native-type="submit">搜索</ElButton>
      </form>
      <ElEmpty
        v-if="spaces && !spaces.length"
        description="没有符合条件的学习空间。"
        :image-size="72"
      />
      <PagedTable
        v-else-if="spaces"
        class="admin-list-table"
        :filter-key="appliedSearch"
        :data="spaces"
        row-key="space_id"
      >
        <ElTableColumn label="学生" min-width="126"
          ><template #default="{ row: space }"
            ><ElButton link type="primary" @click="enter(space as Schema['SpaceRow'])">{{
              space.student_name
            }}</ElButton
            ><small class="student-login">{{ space.student_login }}</small></template
          ></ElTableColumn
        >
        <ElTableColumn label="教材" min-width="126"
          ><template #default="{ row: space }">{{ space.textbook_title }}</template></ElTableColumn
        >
        <ElTableColumn label="学习目标" min-width="126"
          ><template #default="{ row: space }"
            >{{ space.target_title }} · 课程 v{{ space.application_version }} · 目标 v{{
              space.target_revision
            }}</template
          ></ElTableColumn
        ><ElTableColumn label="最近学习" min-width="145"
          ><template #default="{ row }">{{
            row.last_studied_at ? time(row.last_studied_at) : '暂无学习记录'
          }}</template></ElTableColumn
        ></PagedTable
      >
    </template>
    <template v-else>
      <header class="space-heading">
        <nav aria-label="面包屑" class="admin-crumb">
          <ElButton link aria-label="返回空间列表" @click="leave">学习空间</ElButton>
          /
          <span aria-current="page">{{ selected.student_name }} · {{ selected.target_title }}</span>
        </nav>

        <p>{{ selected.student_name }} · {{ selected.textbook_title }}</p>
        <div class="space-versions">
          <span>课程 v{{ selected.application_version }}</span
          ><span>目标 v{{ selected.target_revision }}</span>
        </div>
      </header>
      <nav aria-label="空间详情" class="space-tabs">
        <ElButton
          v-for="(label, key) in labels"
          :key="key"
          :aria-pressed="tab === key"
          @click="show(key)"
        >
          {{ label }}
        </ElButton>
      </nav>
      <AdoptedChapter
        v-if="tab === 'textbook' && adoption"
        :session="session"
        :space="selected.space_id"
        :chapters="adoption.snapshot.chapters"
      />
      <template v-else-if="tab === 'goal' && goal">
        <section class="result-overview" aria-label="当前目标结果">
          <div>
            <p>当前目标结果</p>
            <strong role="status">{{
              goal.current ? state(goal.current.result) : '待计算'
            }}</strong>
          </div>
          <div class="evaluation-status">
            <span
              class="status-badge"
              :data-kind="
                !goal.pending && !goal.evaluation_processing && goal.current ? 'met' : 'pending'
              "
              >{{
                goal.evaluation_processing === 'failed'
                  ? '本次评价失败'
                  : goal.pending || goal.evaluation_processing === 'pending' || !goal.current
                    ? '等待评价'
                    : '本次评价已完成'
              }}</span
            >
            <small v-if="goal.current"
              >已沿用该空间创建时选用的要求 · {{ time(goal.current.created_at) }}</small
            >
            <small v-if="goal.evaluation_processing"
              >暂时无法确定涉及哪些任务。{{ goal.current ? '当前保留上一次结果。' : '' }}</small
            >
            <ElButton link @click="show('goal')">刷新结果</ElButton>
          </div>
        </section>
        <section
          v-if="goal.knowledge_groups && adoption?.snapshot.items.some((i) => i.task_ref)"
          class="knowledge-panel"
        >
          <ElButton :aria-expanded="byKnowledge" @click="byKnowledge = !byKnowledge">{{
            byKnowledge ? '收起知识汇总' : '按知识查看'
          }}</ElButton>
          <small> 计算于 {{ time(goal.calculated_at) }} · 领域模型 {{ goal.extraction_id }}</small>
          <KnowledgeOverview
            v-if="byKnowledge"
            :control="ElButton"
            admin
            :goal="goal"
            :items="adoption.snapshot.items"
            @open="locate"
          />
        </section>
        <template v-if="goal.current">
          <article
            v-for="item in goal.current.result.items"
            :id="'goal-' + item.item_id"
            :key="item.item_id"
            class="goal-card"
            tabindex="-1"
          >
            <header>
              <h2>
                {{
                  adoption?.snapshot.items.find((entry) => entry.item_id === item.item_id)?.title ??
                  goal.target_title
                }}
              </h2>
              <span v-if="goal.incomplete_item_ids?.includes(item.item_id)">暂不能评价</span>
              <span v-else-if="item.attainment === 'unknown' && item.aspects?.length">{{
                item.aspects.some((a) => a.evidence_refs.length) ? '作答依据不足' : '未测'
              }}</span>
              <span v-else-if="item.current_probability != null">
                当前综合掌握度 {{ (Number(item.current_probability) * 100).toFixed(1) }}%
                <small v-if="item.aspects?.some((a) => a.attainment === 'unknown')">
                  含尚未测得方面的初始估计
                </small>
              </span>
            </header>
            <section
              v-for="(method, index) in aspectGroups(item)"
              :key="method.ref ? methodKey(method.ref) : item.item_id"
              class="goal-method"
            >
              <p v-if="method.ref">
                {{ methodLabels[methodKey(method.ref)] ?? '方法 ' + (index + 1) }}
              </p>
              <div v-for="aspect in method.aspects" :key="aspect.aspect_code" class="aspect-row">
                <strong>{{ aspects[aspect.aspect_code] ?? aspect.aspect_code }}</strong><span
                  v-if="aspect.current_probability != null && aspect.attainment !== 'unknown'"
                  >当前掌握度 {{ (Number(aspect.current_probability) * 100).toFixed(1) }}%</span
                ><span v-else-if="aspect.p_obs != null && aspect.evidence_refs.length"
                  >观测概率 {{ (Number(aspect.p_obs) * 100).toFixed(1) }}%</span
                >
                <span class="status-badge" :data-kind="aspect.attainment">{{
                  aspect.retest_due
                    ? '待复测'
                    : aspect.attainment === 'unknown'
                      ? aspect.evidence_refs.length
                        ? '作答依据不足'
                        : '未测'
                      : state(aspect)
                }}</span>
                <ElButton
                  v-if="aspect.evidence_refs.length"
                  link
                  type="primary"
                  @click="
                    openTrace(
                      {
                        result_id: goal.current.goal_evaluation_id,
                        item_id: item.item_id,
                        method_id: method.ref?.object_id,
                        method_version: method.ref?.version,
                        aspect_code: aspect.aspect_code as
                          'independent' | 'understanding' | 'transfer' | 'retention',
                      },
                      [
                        adoption?.snapshot.items.find((i) => i.item_id === item.item_id)?.title,
                        method.ref && methodLabels[methodKey(method.ref)],
                        aspects[aspect.aspect_code],
                      ]
                        .filter(Boolean)
                        .join(' · '),
                    )
                  "
                  >查看 {{ aspect.evidence_refs.length }} 条评价证据</ElButton
                ><span v-else>暂无有效证据</span>
              </div>
            </section>
            <p v-if="!item.methods.length && !item.aspects?.length">{{ state(item) }}</p>
          </article>
        </template>
      </template>
      <SpaceEvents
        v-else-if="tab === 'events'"
        :position="position"
        :space="selected.space_id"
        :session="session"
        @trace="(id, title) => openTrace({ event_id: id }, title)"
      />
    </template>
    <EvidenceDrawer
      v-if="selected"
      ref="drawer"
      :key="selected.space_id"
      :session="session"
      :space-id="selected.space_id"
      :subject="traceTitle"
      :evidence-subjects="evidenceSubjects"
      :method-labels="methodLabels"
      :domain="domainId"
      @position="(evidence, source) => rememberSpace({ evidence, source })"
      @close="
        rememberSpace({
          trace: undefined,
          subject: undefined,
          evidence: undefined,
          source: undefined,
        })
      "
    />
  </section>
</template>
<style scoped>
.knowledge-panel {
  margin-top: 16px;
  padding: 16px;
  background: white;
  overflow-wrap: anywhere;
}
.knowledge-panel small {
  color: var(--el-text-color-regular);
}
.goal-card:focus {
  outline: 2px solid var(--el-color-primary);
}
.student-login {
  display: block;
  color: var(--el-text-color-secondary);
}
.space-workspace {
  font-size: 14px;
  line-height: 1.55;
  color: var(--el-text-color-primary);
}
.space-workspace :deep(.adopted-content) {
  background: white;
  border: 1px solid var(--el-border-color);
  border-radius: 4px;
  padding: 18px;
}
.space-workspace :deep(.adopted-content nav) {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
}
.space-workspace :deep(.adopted-content button) {
  border: 1px solid var(--el-border-color);
  background: white;
  color: var(--el-text-color-regular);
  padding: 8px 14px;
  cursor: pointer;
  font: inherit;
}
.space-workspace :deep(.adopted-content button[aria-pressed='true']) {
  color: var(--el-color-primary);
  background: var(--admin-selected);
}
.space-workspace > .el-button {
  margin-top: 16px;
}
.space-heading p {
  margin: 6px 0 11px;
  color: var(--el-text-color-secondary);
}
.space-heading .space-crumb {
  margin: 0 0 12px;
  font-size: 13px;
}
.space-crumb :deep(.el-button) {
  color: inherit;
  font-size: inherit;
}
.space-versions {
  display: flex;
  gap: 10px;
}
.space-versions span,
.status-badge {
  display: inline-block;
  justify-self: start;
  text-align: center;
  font-size: 12px;
  border-radius: 4px;
  line-height: 24px;
  padding: 0 14px;
  background: var(--el-fill-color-light);
}
.space-versions span:first-child {
  color: var(--el-color-primary);
  background: var(--admin-selected);
}
.space-tabs {
  display: flex;
  margin: 26px 0 22px;
  background: white;
  border-bottom: 1px solid var(--el-border-color);
}
.space-tabs button {
  height: 42px;
  padding: 0 14px;
  margin-right: 25px;
  background: none;
  border: 0;
  border-bottom: 2px solid transparent;
  font: inherit;
  color: var(--el-text-color-regular);
  cursor: pointer;
}
.space-tabs button[aria-pressed='true'] {
  border-color: var(--el-color-primary);
  color: var(--el-color-primary);
  font-weight: 600;
}
.result-overview,
.goal-card {
  border: 1px solid var(--el-border-color);
  background: white;
  border-radius: 4px;
  padding: 14px 16px;
}
.result-overview {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 16px;
  min-height: 96px;
}
.result-overview p,
.goal-method p {
  color: var(--el-text-color-secondary);
  margin: 0 0 7px;
}
.result-overview strong {
  font-size: 22px;
}
.evaluation-status {
  display: grid;
  justify-items: end;
  gap: 12px;
  text-align: right;
}
.evaluation-status .status-badge {
  justify-self: end;
}
.evaluation-status small {
  font-size: 12px;
  color: var(--el-text-color-secondary);
}
.status-badge {
  background: #fff0d6;
  color: #71491c;
}
.status-badge[data-kind='met'] {
  background: var(--admin-success-bg);
  color: var(--admin-success-text);
}
.goal-card {
  margin-top: 26px;
  min-height: 170px;
}
.goal-card header {
  display: flex;
  gap: 16px;
  align-items: start;
  justify-content: space-between;
  position: relative;
  padding-right: 135px;
}
.goal-card h2 {
  margin: 0;
  font-size: 17px;
  line-height: 24px;
}
.goal-card header :deep(.el-button) {
  position: absolute;
  right: 4px;
  height: 40px;
  border-radius: 0;
}
.goal-method p {
  margin: 8px 135px 22px 0;
}
.aspect-row {
  display: grid;
  grid-template-columns: minmax(130px, 24%) minmax(100px, 19%) 1fr;
  align-items: center;
  gap: 0;
  min-height: 60px;
  border-top: 1px solid var(--el-border-color);
  font-size: 13px;
}
.aspect-row > span:last-child {
  color: var(--el-text-color-secondary);
}
@media (max-width: 700px) {
  .result-overview {
    align-items: start;
    flex-direction: column;
  }
  .aspect-row {
    grid-template-columns: 1fr 1fr;
    gap: 6px;
  }
  .goal-card header {
    padding-right: 0;
    flex-wrap: wrap;
  }
  .goal-card header :deep(.el-button) {
    position: static;
  }
  .goal-method p {
    margin-right: 0;
  }
}
</style>
