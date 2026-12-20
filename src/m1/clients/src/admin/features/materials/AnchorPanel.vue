<script setup lang="ts">
import { computed, ref, onMounted, onBeforeUnmount } from 'vue';
import {
  ElButton,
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
  filter = ref('');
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
      (!query.value || task(a)?.name.includes(query.value.trim())),
  ),
);
const queue = computed(() =>
  all.value.filter(
    (a) =>
      a.status === 'confirmation' && (!query.value || task(a)?.name.includes(query.value.trim())),
  ),
);
const selected = ref<Row>(),
  draft = ref<BookTypes['Card']>(),
  mode = ref<Command['action']>(),
  approvalNote = ref(''),
  reason = ref(''),
  response = ref(''),
  opened = ref(false);
let timer: ReturnType<typeof setTimeout> | undefined;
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
    if (running.value) timer = setTimeout(load, 3000);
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
  approvalNote.value = '';
  reason.value = '';
  response.value = '';
  draft.value = row.card ? JSON.parse(JSON.stringify(row.card)) : undefined;
}
function nextReview() {
  const index = queue.value.findIndex((a) => a.task === selected.value?.task);
  return queue.value[index + 1] ?? queue.value[0];
}
const blank = () => ({ prompt: '', answer: '', basis: '', solution: '' });
function edit() {
  if (!draft.value) draft.value = { title: '', stem: '', parts: [blank()] };
  mode.value = 'edit';
}
async function send(action: Command['action'], a?: Row) {
  const current = board.value;
  if (!current || busy.value || current.revision !== props.edition.revision) return;
  if (action === 'replace' || action === 'regenerate') {
    try {
      await ElMessageBox.confirm(
        action === 'replace'
          ? '用本任务已复核的基准替换当前引用？原题版和作答记录仍保留。'
          : '重新生成这张题并复核？独立题变动后会重新核对各迁移类型。',
        '确认操作',
      );
    } catch {
      return;
    }
  }
  busy.value = true;
  const next = action === 'confirm' && queue.value.length > 1 ? nextReview()?.task : undefined;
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
            : action === 'reject' || action === 'exclude'
              ? reason.value
              : '',
        response: action === 'exclude' ? response.value : '',
        card: action === 'edit' ? draft.value : action === 'confirm' ? a?.card : undefined,
      },
      options,
    );
    if (!next) opened.value = false;
    await load();
    if (action === 'confirm' && !error.value) {
      const following = queue.value.find((r) => r.task === next);
      if (following) inspect(following);
      else {
        opened.value = false;
        if (!queue.value.length && filter.value === 'confirmation') filter.value = '';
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
        <strong>{{ board ? stages[board.state] : '读取基准题…' }}</strong>
        <p v-if="board">
          任务就绪 {{ readyTasks }} / {{ taskKey ? 1 : tasks.length }} · 已通过
          {{ all.filter((a) => a.status === 'accepted').length }} 张 · 已排除
          {{ all.filter((a) => a.status === 'excluded').length }} 类 · 待处理 {{ blocked }} 项
        </p>
      </div>
      <div class="commands">
        <ElButton
          v-if="queue.length && !running"
          type="primary"
          :disabled="busy"
          @click="inspect(queue[0])"
        >
          审核独立题 · {{ queue.length }}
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
      逐张确认独立题后，点击「继续未完成项」生成对应的迁移题。
    </p>
    <p v-if="board?.generation" class="meta">
      最近一批 · {{ board.seconds }} 秒 · {{ board.requests }} 次请求 ·
      {{ board.tokens.toLocaleString() }} Token
    </p>
    <p v-if="board?.error || error" role="alert">
      {{ error || board?.error }} <ElButton link @click="load">刷新</ElButton>
    </p>
    <div class="filters">
      <ElInput v-if="!taskKey" v-model="query" clearable placeholder="按任务名称搜索" />
      <ElSelect v-model="filter" clearable placeholder="全部状态"
        ><ElOption value="todo" label="需处理" /><ElOption
          v-for="(label, k) in states"
          :key="k"
          :value="k"
          :label="label"
      /></ElSelect>
    </div>
    <PagedTable :data="rows" :filter-key="query + filter" empty-text="暂无符合条件的基准题">
      <ElTableColumn v-if="!taskKey" label="任务" min-width="160"
        ><template #default="{ row }">{{ task(row as Row)?.name }}</template></ElTableColumn
      >
      <ElTableColumn label="角色" width="127"
        ><template #default="{ row }">{{ labels[(row as Row).role] }}</template></ElTableColumn
      >
      <ElTableColumn label="基准题" min-width="145"
        ><template #default="{ row }"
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
    <AdminDisclosure v-if="board?.history?.length" title="处理记录">
      <p v-for="(h, i) in board.history" :key="i">{{ h }}</p>
    </AdminDisclosure>
    <ElDialog
      v-model="opened"
      append-to-body
      destroy-on-close
      width="min(1160px,95vw)"
      top="5vh"
      :title="selected ? labels[selected.role] + ' · ' + task(selected)?.name : ''"
    >
      <section v-if="selected" class="inspect">
        <p v-if="error" role="alert">{{ error }}</p>
        <AnchorReview
          v-if="selected.role === 'independent' && selected.card && mode !== 'edit'"
          :key="selected.task + selected.attempt"
          :row="selected"
          :requirements="task(selected)?.requirements ?? []"
          :description="task(selected)?.description ?? ''"
        />
        <p v-else-if="selected.reason" class="reason">{{ selected.reason }}</p>
        <div
          v-if="selected.role !== 'independent' || !selected.card || mode === 'edit'"
          class="comparison"
        >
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
            <h4>{{ selected.card?.title || '尚无候选题' }}</h4>
            <p>{{ selected.card?.stem }}</p>
            <section v-for="(p, i) in selected.card?.parts" :key="i">
              <p>{{ i + 1 }}. {{ p.prompt }}</p>
              <AdminDisclosure title="答案与盲解对照">
                <p>参考答案 · {{ p.answer }}</p>
                <p>参考解法 · {{ p.solution }}</p>
                <p>判定依据 · {{ p.basis }}</p>
                <p>独立盲解 · {{ selected.blind?.answers[i] || '暂无' }}</p>
              </AdminDisclosure>
            </section>
            <p v-if="selected.blind?.issue">{{ selected.blind.issue }}</p>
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
            <h4>任务完成要求</h4>
            <p v-for="r in task(selected)?.requirements" :key="r.id">{{ r.id }} · {{ r.text }}</p>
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
        <template v-if="mode === 'exclude' || mode === 'reject'"
          ><ElInput
            v-model="reason"
            type="textarea"
            placeholder="写明不满足的标准编号和理由" /><ElInput
            v-if="mode === 'exclude'"
            v-model="response"
            type="textarea"
            placeholder="已有可行方案为什么不成立？"
        /></template>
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
        <footer v-else-if="!running">
          <template v-if="mode"
            ><ElButton @click="mode = undefined">取消</ElButton
            ><ElButton type="primary" :loading="busy" @click="send(mode, selected)">{{
              mode === 'edit' ? '保存并重新复核' : '提交裁决'
            }}</ElButton></template
          >
          <template v-else-if="selected.status === 'confirmation'">
            <span class="meta">剩余 {{ queue.length }} 张待确认</span>
            <ElButton v-if="!published" link type="danger" :disabled="busy" @click="mode = 'reject'"
              >否决</ElButton
            >
            <ElButton :disabled="busy" @click="send('regenerate', selected)">重新生成</ElButton>
            <ElButton :disabled="busy" @click="edit">修订题目</ElButton>
            <ElButton v-if="queue.length > 1" :disabled="busy" @click="inspect(nextReview())"
              >暂时跳过</ElButton
            >
            <ElButton
              type="primary"
              :loading="busy"
              :disabled="!!selected.reason && !approvalNote.trim()"
              @click="send('confirm', selected)"
              >{{ queue.length > 1 ? '确认并审核下一题' : '确认通过' }}</ElButton
            >
          </template>
          <template v-else-if="!busy">
            <ElButton v-if="!published" link type="danger" @click="mode = 'reject'">否决</ElButton>
            <ElButton
              v-if="!published && selected.role !== 'independent' && selected.initial"
              link
              @click="mode = 'exclude'"
              >排除此类</ElButton
            >
            <ElButton @click="send('regenerate', selected)">重新生成</ElButton>
            <ElButton type="primary" @click="edit">修订题目</ElButton>
            <ElButton
              v-if="published && !selected.item_id && selected.status === 'accepted'"
              @click="send('replace', selected)"
              >确认替换</ElButton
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
.filters {
  margin: 16px 0;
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
.inspect :deep(.el-textarea) {
  margin: 6px 0 12px;
}
@media (max-width: 800px) {
  .comparison {
    grid-template-columns: 1fr;
  }
}
</style>
