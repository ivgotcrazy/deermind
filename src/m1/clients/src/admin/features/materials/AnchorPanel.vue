<script setup lang="ts">
import { useMediaQuery } from '@vueuse/core';
import { allowDiscard } from '../domain/catalogDisplay';
import ResponseEditor from './ResponseEditor.vue';
import { computed, ref, onMounted, onBeforeUnmount } from 'vue';
import {
  ElButton,
  ElCheckbox,
  ElDialog,
  ElInput,
  ElMessageBox,
  ElOption,
  ElSelect,
  ElTableColumn,
  ElTag,
} from 'element-plus';
import { get, post } from '../../../shared/api/http';
import type { BookSession, BookTypes, Edition } from '../../../shared/book/editions';
import AdminDisclosure from '../../components/AdminDisclosure.vue';
import AnchorReview from './AnchorReview.vue';
import PagedTable from '../PagedTable.vue';
type Row = BookTypes['Anchor'];
type Command = BookTypes['AnchorCommand'];
const props = defineProps<{ edition: Edition; session: BookSession; taskKey?: string }>();
const path = '/api/m1/textbooks/{book}/editions/{edition}/anchors';
const controller = new AbortController();
const options = {
  session: props.session,
  params: { book: props.edition.textbook_id, edition: props.edition.edition_id },
  signal: controller.signal,
};
const board = ref<BookTypes['AnchorBoard']>(),
  busy = ref(false),
  error = ref(''),
  query = ref(''),
  filter = ref(new URLSearchParams(location.search).get('pending') === 'anchors' ? 'todo' : '');
const roleFilter = ref('');
const labels = { independent: '独立', A: 'A · 解读表征', B: 'B · 辨别条件', C: 'C · 输入类别' };
const states = {
  confirmation: '待确认',
  waiting: '待处理',
  stale: '待补定义',
  accepted: '已通过',
  review: '待复核',
  excluded: '已排除',
  rejected: '已否决',
};
const stages = {
  idle: '尚未开始',
  running: '正在生成与复核',
  stopping: '本步完成后停止',
  finished: '本轮结束',
  stopped: '已停止',
  failed: '处理失败',
};
const narrow = useMediaQuery('(max-width:959px)');
const changed = computed(() => board.value && board.value.revision !== props.edition.revision);
const published = props.edition.status === 'published';
const tasks = computed(() =>
  Array.isArray(props.edition.teaching) ? [] : (props.edition.teaching?.tasks ?? []),
);
function task(a: Row) {
  return tasks.value.find((t) => t.key === a.task);
}
const all = computed(() =>
  (board.value?.rows ?? []).filter((a) => !props.taskKey || a.task === props.taskKey),
);
const running = computed(
  () => board.value?.state === 'running' || board.value?.state === 'stopping',
);
const inactive = (a: Row) => board.value?.inactive?.includes(a.task + '/' + a.role);
const needs = (a: Row) => !['accepted', 'excluded'].includes(a.status) || inactive(a);
const readyTasks = computed(
  () =>
    new Set(
      all.value
        .filter((a) => !all.value.some((b) => a.task === b.task && needs(b)))
        .map((a) => a.task),
    ).size,
);
const pending = computed(() =>
  all.value.some(
    (a) =>
      a.status === 'waiting' &&
      (a.role === 'independent' ||
        all.value.some(
          (b) => b.task === a.task && b.role === 'independent' && b.status === 'accepted',
        )),
  ),
);
const blocked = computed(() => all.value.filter(needs).length);
const rows = computed(() =>
  all.value.filter(
    (a) =>
      (!filter.value || (filter.value === 'todo' ? needs(a) : a.status === filter.value)) &&
      (!roleFilter.value || roleFilter.value === a.role) &&
      (!query.value.trim() ||
        task(a)?.name.includes(query.value.trim()) ||
        a.card?.title.includes(query.value.trim())),
  ),
);
const queue = computed(() => rows.value.filter((a) => a.status === 'confirmation'));
const selected = ref<Row>(),
  draft = ref<BookTypes['Card']>(),
  mode = ref<Command['action']>(),
  approvalNote = ref(''),
  reason = ref(''),
  response = ref(''),
  opened = ref(false);
let timer: ReturnType<typeof setTimeout> | undefined;
const block = computed(() =>
  selected.value
    ? board.value?.confirmation_blocks?.[selected.value.task + '/' + selected.value.role]
    : '',
);
const criteria = computed(() => {
  const role = selected.value?.role;
  if (!role || role === 'independent') return [];
  return [
    'G1',
    'G2',
    'G3',
    'G4',
    'G5',
    ...Array.from({ length: { A: 3, B: 4, C: 5 }[role] }, (_, i) => role + (i + 1)),
  ];
});
const constraint = ref('');
const criterion = ref('');
const mustRespond = computed(
  () =>
    selected.value?.initial?.decision === 'try' ||
    (!!selected.value?.counter && selected.value.counter.decision !== 'exclude'),
);
const invalidDecision = computed(() =>
  mode.value === 'exclude'
    ? !constraint.value.trim() ||
      !criteria.value.includes(criterion.value) ||
      !/^\S{5}/u.test(reason.value.trim()) ||
      (mustRespond.value && !response.value.trim())
    : mode.value === 'reject' && !reason.value.trim(),
);
let initialCard = '';
async function leaveReview(close = true) {
  if (busy.value) return;
  const dirty =
    reason.value.trim() ||
    response.value.trim() ||
    criterion.value ||
    (close && approvalNote.value.trim()) ||
    (mode.value === 'edit' && initialCard !== JSON.stringify(draft.value));
  if (dirty && !(await allowDiscard())) return;
  mode.value = undefined;
  constraint.value = '';
  reason.value = '';
  response.value = '';
  criterion.value = '';
  if (close) opened.value = false;
}
let tick = 0;
async function load() {
  clearTimeout(timer);
  const stamp = ++tick;
  try {
    const value = await get(path, options);
    if (stamp !== tick) return;
    board.value = value;
    if (opened.value && !mode.value)
      selected.value = value.rows.find(
        (a) => a.task === selected.value?.task && a.role === selected.value?.role,
      );
    error.value = '';
    if (value.revision !== props.edition.revision) error.value = '领域模型已修改，请重新打开。';
    if (!changed.value && running.value) timer = setTimeout(load, 3000);
  } catch (e) {
    if (!controller.signal.aborted) error.value = String(e);
  }
}
onMounted(load);
onBeforeUnmount(() => {
  controller.abort();
  clearTimeout(timer);
});
function inspect(row: Row | undefined) {
  if (!row) return;
  selected.value = row;
  opened.value = true;
  mode.value = undefined;
  criterion.value = '';
  approvalNote.value = '';
  constraint.value = '';
  reason.value = '';
  response.value = '';
  draft.value = undefined;
}
async function skipReview() {
  if (approvalNote.value.trim() && !(await allowDiscard())) return;
  inspect(nextReview());
}
function nextReview() {
  const index = queue.value.findIndex(
    (a) => a.task === selected.value?.task && a.role === selected.value?.role,
  );
  return queue.value[index + 1] ?? queue.value[0];
}
const blank = (): BookTypes['Card']['parts'][number] => ({
  responses: [{ key: 'r1', kind: 'free', options: [] }],
  answer_key: {},
  prompt: '',
  draw: false,
  answer: '',
  basis: '',
  solution: '',
});
function edit() {
  draft.value = selected.value?.card
    ? JSON.parse(JSON.stringify(selected.value.card))
    : { title: '', stem: '', parts: [blank()] };
  initialCard = JSON.stringify(draft.value);
  mode.value = 'edit';
}
async function send(action: Command['action'], a?: Row) {
  const current = board.value;
  if (!current || busy.value || changed.value || invalidDecision.value) return;
  if (action === 'confirm' && (block.value || (a?.reason.trim() && !approvalNote.value.trim())))
    return;
  if (action === 'exclude' && a) {
    try {
      await ElMessageBox.confirm(
        '排除「' + labels[a.role] + '」后，本任务不再采用此类迁移题。确认排除？',
        '排除迁移类型',
        { confirmButtonText: '确认排除', cancelButtonText: '取消' },
      );
    } catch {
      return;
    }
  }
  if (action === 'replace' || action === 'regenerate') {
    try {
      await ElMessageBox.confirm(
        action === 'replace'
          ? '整套启用新基准？旧套及其同构题不再用于新检测，历史记录保留。'
          : published
            ? '重新生成本任务的整套基准，逐张确认后切换。'
            : '重新生成这张题并复核？独立题变动后会重新核对各迁移类型。',
        '确认操作',
      );
    } catch {
      return;
    }
  }
  busy.value = true;
  const next = action === 'confirm' && queue.value.length > 1 ? nextReview() : undefined;
  try {
    await post(
      path,
      {
        request_id: crypto.randomUUID(),
        revision: current.revision,
        generation: current.generation,
        action,
        role: a?.role,
        task: a?.task ?? props.taskKey,
        reason:
          action === 'confirm'
            ? approvalNote.value
            : action === 'exclude'
              ? criterion.value + ' ' + reason.value.trim()
              : action === 'reject'
                ? reason.value.trim()
                : '',
        type_basis:
          action === 'exclude'
            ? {
                criterion: criterion.value,
                constraint: constraint.value.trim(),
                necessity: reason.value.trim(),
              }
            : undefined,
        response: action === 'exclude' && mustRespond.value ? response.value.trim() : '',
        card: action === 'edit' ? draft.value : action === 'confirm' ? a?.card : undefined,
      },
      options,
    );
    if (!next) opened.value = false;
    await load();
    if (action === 'confirm' && !error.value) {
      const following = queue.value.find((r) => r.task === next?.task && r.role === next.role);
      if (following) inspect(following);
      else {
        opened.value = false;
      }
    }
  } catch (e) {
    error.value = String(e);
  } finally {
    busy.value = false;
  }
}
</script>
<template>
  <section class="anchors">
    <div :class="{ 'catalog-paper': !taskKey }">
      <p v-if="taskKey && all.length" class="meta">
        迁移评价 ·
        {{
          blocked
            ? '等待基准题核验'
            : all.some((a) => a.role !== 'independent' && a.status === 'accepted')
              ? '开启'
              : '三类均已排除，关闭'
        }}
      </p>
      <header>
        <div>
          <strong>{{
            board ? stages[board.state] : error ? '基准题读取失败' : '读取基准题…'
          }}</strong>
          <p v-if="board">
            任务就绪 {{ readyTasks }} / {{ taskKey ? 1 : tasks.length }} · 已通过
            {{ all.filter((a) => a.status === 'accepted').length }} 张 · 已排除
            {{ all.filter((a) => a.status === 'excluded').length }} 类 · 待处理 {{ blocked }} 项
          </p>
        </div>
        <div v-if="board && !changed && !error" class="commands">
          <ElButton
            v-if="queue.length && !running"
            type="primary"
            :disabled="busy"
            @click="inspect(queue[0])"
          >
            审核基准题 · {{ queue.length }}
          </ElButton>
          <ElButton
            v-if="running"
            :disabled="busy || board?.state === 'stopping'"
            @click="send('stop')"
            >停止本批</ElButton
          >
          <ElButton
            v-else-if="!published || pending"
            :type="queue.length ? 'default' : 'primary'"
            :disabled="busy || !pending"
            @click="send('prepare')"
            >{{ board?.generation ? '继续未完成项' : '生成基准题' }}</ElButton
          >
        </div>
      </header>
      <p v-if="!running && queue.length" class="meta">
        确认独立题后，点击「继续未完成项」生成迁移题。拟采用的迁移题也需逐张确认。
      </p>
      <p v-if="board?.generation" class="meta">
        最近一批 · {{ board.seconds }} 秒 · {{ board.requests }} 次请求 ·
        {{ board.tokens.toLocaleString() }} Token
      </p>
      <p v-if="board?.error || error" role="alert">
        {{ error || board?.error }} <ElButton link @click="load">刷新</ElButton>
      </p>
    </div>
    <div v-if="board" :class="{ 'catalog-paper': !taskKey }">
      <div class="filters">
        <ElInput
          v-if="!taskKey"
          v-model="query"
          clearable
          aria-label="搜索任务或题名"
          placeholder="搜索任务或题名"
        />
        <ElSelect v-model="filter" aria-label="按状态筛选" clearable placeholder="全部状态"
          ><ElOption value="todo" label="需处理" /><ElOption
            v-for="(label, k) in states"
            :key="k"
            :value="k"
            :label="label"
        /></ElSelect>
        <ElSelect v-model="roleFilter" clearable aria-label="按角色筛选" placeholder="全部角色">
          <ElOption v-for="(label, key) in labels" :key="key" :value="key" :label="label" />
        </ElSelect>
        <ElButton
          link
          type="primary"
          @click="
            roleFilter = '';
            filter = '';
            query = '';
          "
          >重置</ElButton
        >
        <span>{{ rows.length }} 项</span>
      </div>
      <PagedTable
        v-if="board"
        :data="rows"
        :filter-key="JSON.stringify([query, filter, roleFilter])"
        empty-text="暂无符合条件的基准题"
      >
        <ElTableColumn v-if="!taskKey && !narrow" label="任务" min-width="160"
          ><template #default="{ row }">{{ task(row as Row)?.name }}</template></ElTableColumn
        >
        <ElTableColumn label="角色" width="138"
          ><template #default="{ row }">{{ labels[(row as Row).role] }}</template></ElTableColumn
        >
        <ElTableColumn label="基准题" min-width="145"
          ><template #default="{ row }"
            ><small v-if="narrow && !taskKey" class="task-caption">{{
              task(row as Row)?.name
            }}</small
            >{{ row.card?.title || '—' }}
            <p v-if="row.reason && row.status !== 'accepted'" class="hint">
              {{ row.reason }}
            </p></template
          ></ElTableColumn
        >
        <ElTableColumn label="状态" width="108"
          ><template #default="{ row }"
            ><ElTag
              :type="needs(row as Row) ? 'warning' : row.status === 'accepted' ? 'success' : 'info'"
              >{{ inactive(row as Row) ? '原题停用' : states[(row as Row).status] }}</ElTag
            ></template
          ></ElTableColumn
        >
        <ElTableColumn label="操作" width="72"
          ><template #default="{ row }"
            ><ElButton link type="primary" @click="inspect(row as Row)">{{
              row.status === 'confirmation' ? '审核' : needs(row as Row) ? '处理' : '查看'
            }}</ElButton></template
          ></ElTableColumn
        >
      </PagedTable>
    </div>
    <AdminDisclosure v-if="board?.history?.length" title="处理记录">
      <p v-for="(h, i) in board.history" :key="i">{{ h }}</p>
    </AdminDisclosure>
    <ElDialog
      v-model="opened"
      :before-close="() => leaveReview()"
      append-to-body
      destroy-on-close
      width="min(1160px,95vw)"
      top="5vh"
      :title="
        selected
          ? 'v' + edition.number + ' · ' + labels[selected.role] + ' · ' + task(selected)?.name
          : ''
      "
    >
      <section v-if="selected" class="inspect">
        <p v-if="error" role="alert">{{ error }}</p>
        <p v-if="block" role="alert">{{ block }}</p>
        <AnchorReview
          v-if="selected.card && mode !== 'edit'"
          :key="selected.task + selected.role + selected.attempt"
          :reference="
            selected.role === 'independent'
              ? undefined
              : all.find((a) => a.role === 'independent' && a.task === selected?.task)?.card
          "
          :row="selected"
          :requirements="task(selected)?.capability_requirements ?? []"
          :description="task(selected)?.description ?? ''"
        />
        <p v-else-if="selected.reason" class="reason">{{ selected.reason }}</p>
        <div v-if="!selected.card || mode === 'edit'" class="comparison">
          <article v-if="mode === 'edit' && draft">
            <h4>修订题面</h4>
            <ElInput v-model="draft.title" placeholder="题名" /><ElInput
              v-model="draft.stem"
              type="textarea"
              :autosize="{ minRows: 2 }"
              placeholder="公共题干"
            />
            <section v-for="(p, i) in draft.parts" :key="i">
              <h4>
                第 {{ i + 1 }} 问
                <ElButton
                  v-if="draft.parts.length > 1"
                  link
                  type="danger"
                  @click="draft.parts.splice(i, 1)"
                  >移除</ElButton
                >
              </h4>
              <ResponseEditor
                v-model:items="p.responses"
                v-model:answers="p.answer_key"
                v-model:question="p.prompt"
              />
              <ElCheckbox v-model="p.draw">需要画图作答</ElCheckbox>
              <label
                v-for="(label, k) in {
                  prompt: '设问',
                  answer: '答案',
                  solution: '解法',
                  basis: '判定依据',
                }"
                :key="k"
                >{{ label }}<ElInput v-model="p[k]" type="textarea" autosize
              /></label>
            </section>
            <ElButton :disabled="draft.parts.length >= 8" @click="draft.parts.push(blank())"
              >添加小问</ElButton
            >
          </article>
          <article v-else>
            <h4>尚无候选题</h4>
            <AdminDisclosure v-if="selected.role !== 'independent'" title="对照独立题">
              <template
                v-for="refRow in all.filter(
                  (a) => a.role === 'independent' && a.task === selected?.task,
                )"
                :key="refRow.task"
                ><p>{{ refRow.card?.stem }}</p>
                <p v-for="p in refRow.card?.parts" :key="p.prompt">{{ p.prompt }}</p></template
              >
            </AdminDisclosure>
          </article>
          <article>
            <h4>能力要求</h4>
            <p v-for="r in task(selected)?.capability_requirements" :key="r.id">
              {{ r.id }} · {{ r.text }}
            </p>
            <p v-if="selected.initial">适用性 · {{ selected.initial.reason }}</p>
            <template v-if="selected.audit?.change">
              <h4>迁移对照</h4>
              <p>题面原文 · {{ selected.audit.change.quote }}</p>
              <p>{{ selected.audit.change.test }}</p>
              <p>{{ selected.audit.change.consequence }}</p>
            </template>
            <p v-if="selected.counter">反向复核 · {{ selected.counter.reason }}</p>
            <AdminDisclosure
              v-if="selected.audit"
              :title="'逐项核验 · ' + selected.audit.findings.length"
            >
              <p v-for="f in selected.audit.findings" :key="f.code">
                <strong
                  >{{ f.code }} ·
                  {{
                    f.verdict === 'pass' ? '通过' : f.verdict === 'fail' ? '不通过' : '不确定'
                  }}</strong
                ><br />{{ f.evidence }}
              </p>
            </AdminDisclosure>
          </article>
        </div>
        <template v-if="mode === 'exclude' || mode === 'reject'">
          <p>
            {{
              mode === 'exclude'
                ? '排除本任务的这一类迁移题，请说明与判据的具体冲突。'
                : '只否决这张题，保留该基准位置。'
            }}
          </p>
          <ElSelect
            v-if="mode === 'exclude'"
            v-model="criterion"
            aria-label="排除判据"
            placeholder="选择排除判据"
          >
            <ElOption v-for="code in criteria" :key="code" :label="code" :value="code" />
          </ElSelect>
          <ElInput
            v-if="mode === 'exclude'"
            v-model="constraint"
            placeholder="任务范围或能力限制"
          />
          <ElInput
            v-model="reason"
            type="textarea"
            :maxlength="1996"
            :placeholder="
              mode === 'exclude'
                ? '写明具体冲突，开头至少连续 5 个非空白字符'
                : '写明否决这张题的理由'
            "
          />
          <ElInput
            v-if="mode === 'exclude' && mustRespond"
            v-model="response"
            type="textarea"
            maxlength="2000"
            placeholder="已有可行方案为什么不成立？"
          />
        </template>
        <ElInput
          v-if="!mode && selected.status === 'confirmation' && selected.reason"
          v-model="approvalNote"
          class="approval-note"
          maxlength="2000"
          placeholder="核实为误报时，请说明通过理由。确有问题请修订或重出。"
          aria-label="核实后通过的理由"
        />
        <p v-if="selected.status === 'stale'" class="reason">请先在任务定义中补全缺项。</p>
        <p
          v-else-if="
            selected.role !== 'independent' &&
            !all.some(
              (a) =>
                a.task === selected?.task && a.role === 'independent' && a.status === 'accepted',
            )
          "
          class="reason"
        >
          请先处理本任务的独立基准。
        </p>
        <p v-else-if="published && selected.status === 'excluded'" class="reason">
          已发布的迁移类型不可增减，请复制为新草稿后调整。
        </p>
        <footer v-else-if="!running && !changed">
          <template v-if="mode"
            ><ElButton @click="leaveReview(false)">取消</ElButton
            ><ElButton
              type="primary"
              :disabled="invalidDecision"
              :loading="busy"
              @click="send(mode, selected)"
              >{{ mode === 'edit' ? '保存并重新复核' : '提交裁决' }}</ElButton
            ></template
          >
          <template v-else-if="selected.status === 'confirmation'">
            <span class="meta">剩余 {{ queue.length }} 张待确认</span>
            <ElButton v-if="!published" link type="danger" :disabled="busy" @click="mode = 'reject'"
              >否决</ElButton
            >
            <ElButton :disabled="busy" @click="send('regenerate', selected)">重新生成</ElButton>
            <ElButton :disabled="busy" @click="edit">修订题目</ElButton>
            <ElButton v-if="queue.length > 1" :disabled="busy" @click="skipReview"
              >暂时跳过</ElButton
            >
            <ElButton
              type="primary"
              :loading="busy"
              :disabled="!!block || (!!selected.reason && !approvalNote.trim())"
              @click="send('confirm', selected)"
              >{{ queue.length > 1 ? '确认并审核下一题' : '确认通过' }}</ElButton
            >
          </template>
          <template v-else-if="!busy">
            <ElButton v-if="!published" link type="danger" @click="mode = 'reject'">否决</ElButton>
            <ElButton
              v-if="
                !published &&
                selected.role !== 'independent' &&
                selected.initial &&
                selected.applicability !== 'applicable' &&
                selected.status !== 'excluded'
              "
              link
              @click="mode = 'exclude'"
              >排除此类</ElButton
            >
            <ElButton @click="send('regenerate', selected)">重新生成</ElButton>
            <ElButton
              v-if="
                !published &&
                selected.role !== 'independent' &&
                selected.initial &&
                selected.applicability === 'pending'
              "
              @click="send('mark_applicable', selected)"
              >确认适用</ElButton
            >
            <ElButton v-if="!published || !selected.item_id" type="primary" @click="edit"
              >修订题目</ElButton
            >
            <ElButton
              v-if="published && !selected.item_id && selected.status === 'accepted'"
              @click="send('replace', selected)"
              >确认整套替换</ElButton
            >
          </template>
        </footer>
      </section>
    </ElDialog>
  </section>
</template>
<style scoped>
.anchors,
.inspect {
  font-size: 14px;
  line-height: 1.65;
  color: #243550;
}
header,
.filters,
footer {
  display: flex;
  gap: 12px;
  align-items: center;
}
header {
  justify-content: space-between;
}
header strong {
  font-size: 17px;
}
p {
  margin: 6px 0;
  overflow-wrap: anywhere;
  white-space: pre-wrap;
}
.meta,
.hint {
  font-size: 13px;
  color: #596980;
}
.hint {
  display: -webkit-box;
  -webkit-line-clamp: 2;
  -webkit-box-orient: vertical;
  overflow: hidden;
}
.anchors > .catalog-paper + .catalog-paper {
  margin-top: 16px;
}
.filters {
  margin: 0 0 16px;
  flex-wrap: wrap;
}
.filters .el-input {
  flex: 2 1 160px;
}
.filters .el-select {
  flex: 1 1 110px;
}
.filters > span {
  margin-left: auto;
  color: var(--el-text-color-secondary);
}

.filters > * {
  max-width: 240px;
}
.comparison {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 24px;
  max-height: 54vh;
  overflow: auto;
}
article {
  min-width: 0;
  padding: 16px;
  background: #f6f8fc;
  border-radius: 8px;
}
article p {
  margin: 12px 0;
}
h4 {
  margin: 0 0 10px;
}
.reason,
[role='alert'] {
  background: #fff6ea;
  padding: 12px 16px;
  border-radius: 6px;
  color: #874410;
}
footer {
  margin-top: 18px;
  justify-content: flex-end;
  flex-wrap: wrap;
}
.commands {
  display: flex;
  align-items: center;
}
.approval-note {
  margin-top: 12px;
}
footer .meta {
  margin-right: auto;
}
footer :deep(.el-button + .el-button) {
  margin-left: 0;
}
.task-caption {
  display: block;
  color: var(--el-text-color-secondary);
}
.inspect :deep(.el-textarea) {
  margin: 6px 0 12px;
}
@media (max-width: 800px) {
  .comparison {
    grid-template-columns: 1fr;
  }
}
</style>
