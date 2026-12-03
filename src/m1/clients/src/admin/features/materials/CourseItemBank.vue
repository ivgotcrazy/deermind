<script setup lang="ts">
// 题库目录区分最新修订和实际供选版。已收录题编辑及关联都带上读到的目录修订。
import { computed, onBeforeUnmount, ref, watch } from 'vue';
import {
  ElButton,
  ElCheckbox,
  ElDialog,
  ElFormItem,
  ElMessageBox,
  ElOption,
  ElSelect,
  ElTable,
  ElTableColumn,
  ElTag,
} from 'element-plus';
import { get, post } from '../../../shared/api/http';
import {
  bookPath,
  editionPath,
  type BookSession,
  type BookTypes,
} from '../../../shared/book/editions';
import OriginalPage from '../../../shared/book/OriginalPage.vue';
import BankItemEditor from './BankItemEditor.vue';
import BankSourcePicker from './BankSourcePicker.vue';

type Item = BookTypes['BankItemView'];
type Content = Item['content'];
type Command = BookTypes['BankCommand'];
type Task = BookTypes['TaskRef'];
const props = defineProps<{ courseId: string; bookId?: string | null; session: BookSession }>();
const listPath = '/api/m1/courses/{course_id}/items';
const rowPath = '/api/m1/courses/{course_id}/items/{item_id}';
const cmdPath = '/api/m1/courses/{course_id}/items/commands';
const statusName = { draft: '待核对', approved: '可供选', retired: '已停用' };
const originName = { manual: '人工编写', textbook: '教材原题', generated: '核验生成题' };
const solutionName = { teacher: '教师编写', textbook: '教材原解', system: '系统补充' };
const rows = ref<Item[]>([]),
  selected = ref<Item>(),
  head = ref<Item>();
const versions = ref<BookTypes['EditionListItem'][]>([]);
const tasks = ref<{ ref: Task; name: string }[]>([]);
const knowledge = ref<{ ref: BookTypes['KnowledgeRef']; name: string }[]>([]);
const candidates = ref<Content[]>([]),
  candidatesOpen = ref(false);
const candidateKind = ref<'generated' | 'textbook'>('textbook'),
  treeId = ref('');
const sourceFilter = ref<string[]>([]);
const shownCandidates = computed(() =>
  sourceFilter.value.length && candidateKind.value === 'textbook'
    ? candidates.value.filter(
        (c) =>
          c.source.kind === 'textbook' &&
          c.source.node_ids.some((n) => sourceFilter.value.includes(n)),
      )
    : candidates.value,
);
const origin = ref<Content['source']['kind']>(),
  status = ref<Item['status']>(),
  taskFilter = ref<string>();
const datum = ref<Content>(),
  editing = ref<Item>(),
  isGeneratedImport = ref(false);
const busy = ref(false),
  error = ref(''),
  feedback = ref(''),
  loading = ref(false),
  cursor = ref<string>();
const linkTask = ref(''),
  linkUnit = ref(''),
  canAssess = ref(false);
const pageId = ref(''),
  pages = ref<BookTypes['BookPage'][]>([]),
  originalOpen = ref(false);
let controller = new AbortController(),
  reading = 0,
  browsing = 0;
let attempt: { input: string; id: string } | undefined;
const options = () => ({
  session: props.session,
  signal: controller.signal,
  params: { course_id: props.courseId },
});
const taskKey = (t: Task) => t.object_id + '/' + t.version;
const labelTask = (t: Task) =>
  tasks.value.find((x) => taskKey(x.ref) === taskKey(t))?.name ?? t.object_id + ' · v' + t.version;
const fixedUnit = computed(() =>
  selected.value?.content.units?.find((u) => u.key === linkUnit.value),
);
const isSelected = computed(
  () => !!selected.value && selected.value.version === selected.value.selected_version,
);
const newest = computed(() => selected.value?.version === head.value?.version);
const publishedTrees = computed(() =>
  versions.value.filter((e) => e.kind === 'tree' && e.status === 'published'),
);
const closeEdit = () => {
  datum.value = undefined;
  editing.value = undefined;
};

async function run(action: () => Promise<void>) {
  const signal = controller.signal;
  busy.value = true;
  error.value = '';
  try {
    await action();
  } catch (cause) {
    if (!signal.aborted && cause !== 'cancel' && cause !== 'close')
      error.value = cause instanceof Error ? cause.message : String(cause);
  } finally {
    if (!signal.aborted) busy.value = false;
  }
}

async function load(append = false) {
  const order = ++reading,
    opts = options();
  loading.value = true;
  try {
    const result = await get(listPath, {
      ...opts,
      query: {
        cursor: append ? cursor.value : undefined,
        status: status.value || undefined,
        source: origin.value || undefined,
        task_id: taskFilter.value || undefined,
      },
    });
    if (order !== reading || opts.signal.aborted) return;
    rows.value = append ? [...rows.value, ...result.items] : result.items;
    cursor.value = result.next_cursor ?? undefined;
  } finally {
    if (order === reading) loading.value = false;
  }
}

async function loadModels() {
  if (!props.bookId) return;
  const opts = options(),
    book = props.bookId;
  const all = await get(bookPath, { ...opts, params: { book } });
  const published = all.filter((e) => e.kind === 'extraction' && e.status === 'published');
  const models = await Promise.all(
    published.map((e) => get(editionPath, { ...opts, params: { book, edition: e.edition_id } })),
  );
  if (opts.signal.aborted) return;
  versions.value = all;
  treeId.value = publishedTrees.value[0]?.edition_id ?? '';
  // 同一 Task 可以在多个章节复用，管理入口按固定 Task 版本只显示一次。
  const uniqueTasks = new Map<string, { ref: Task; name: string }>();
  const concepts = new Map<string, { ref: BookTypes['KnowledgeRef']; name: string }>();
  for (const m of models) {
    for (const t of m.entries) {
      uniqueTasks.set(taskKey(t.task_ref), {
        ref: t.task_ref,
        name: t.name + ' · 模型 v' + m.number,
      });
      t.knowledge.forEach((kc, i) => {
        concepts.set(kc.object_id + '/' + kc.version, {
          ref: kc,
          name: (t.knowledge_names[i] ?? kc.object_id) + ' · 模型 v' + m.number,
        });
      });
    }
  }
  tasks.value = [...uniqueTasks.values()];
  knowledge.value = [...concepts.values()];
}
watch(
  () => [props.courseId, props.bookId, props.session.session_id],
  () => {
    controller.abort();
    controller = new AbortController();
    reading++;
    browsing++;
    rows.value = [];
    versions.value = [];
    knowledge.value = [];
    tasks.value = [];
    feedback.value = '';
    selected.value = undefined;
    head.value = undefined;
    closeEdit();
    candidatesOpen.value = false;
    sourceFilter.value = [];
    originalOpen.value = false;
    status.value = undefined;
    origin.value = undefined;
    taskFilter.value = undefined;
    cursor.value = undefined;
    void run(async () => {
      const active = controller.signal;
      await Promise.all([load(), loadModels()]);
      if (active.aborted || !props.bookId) return;
      const q = new URLSearchParams(location.search);
      const source = q.get('bank_tree');
      if (
        q.get('textbook') === props.bookId &&
        publishedTrees.value.some((t) => t.edition_id === source)
      ) {
        treeId.value = source!;
        candidateKind.value = 'textbook';
        sourceFilter.value = q.getAll('bank_node');
        candidatesOpen.value = true;
        await loadCandidates();
      }
    });
  },
  { immediate: true },
);
onBeforeUnmount(() => controller.abort());

function choose(row: Item) {
  browsing++;
  head.value = row;
  selected.value = row;
  linkTask.value = '';
  linkUnit.value = row.content.units?.[0]?.key ?? '';
  canAssess.value = false;
}
async function showVersion(version: number) {
  const item = head.value;
  if (!item) return;
  const order = ++browsing,
    opts = options();
  const loaded = await get(rowPath, {
    ...opts,
    params: { ...opts.params, item_id: item.item_id },
    query: { version },
  });
  if (order === browsing && !opts.signal.aborted) {
    selected.value = loaded;
    linkUnit.value = loaded.content.units?.[0]?.key ?? '';
    canAssess.value = false;
  }
}
function edit(content?: Content, row?: Item) {
  error.value = '';
  feedback.value = '';
  editing.value = row;
  isGeneratedImport.value = !row && content?.source.kind === 'generated';
  datum.value = content ?? {
    title: '',
    statement: '',
    source: { kind: 'manual' },
    units: [{ key: 'whole', prompt: '', answer_basis: null }],
    solutions: [],
    missing_materials: [],
  };
}
async function send(body: Omit<Command, 'request_id'>) {
  const opts = options(),
    input = JSON.stringify([opts.params, body]);
  if (attempt?.input !== input) attempt = { input, id: crypto.randomUUID() };
  const result = await post(cmdPath, { ...body, request_id: attempt.id }, opts);
  if (opts.signal.aborted) return;
  attempt = undefined;
  feedback.value = body.change_note;
  choose(result.result);
  closeEdit();
  candidatesOpen.value = false;
  await load();
}
function save(content: Content, note: string) {
  const base = editing.value;
  return run(() =>
    send({
      action: base ? 'revise' : 'create',
      item_id: base?.item_id,
      expected_revision: base?.revision,
      content,
      change_note: note,
    }),
  );
}
async function change(action: 'approve' | 'retire') {
  const item = head.value;
  if (!item) return;
  const risk = item.at_risk_tasks.map(labelTask).join('、');
  const note = action === 'retire' ? '停用课程题目' : '审核通过题目 v' + item.version;
  await ElMessageBox.confirm(
    action === 'retire'
      ? risk
        ? '停用后这些任务将缺少可评价题目：' + risk
        : '停用后将停止向新活动供题。'
      : '将 v' +
          item.version +
          ' 设为可供选版。' +
          (item.selected_version && item.selected_version !== item.version
            ? '旧版关联需要在新版重新核对。'
            : ''),
    note,
    { confirmButtonText: '确认', cancelButtonText: '取消' },
  );
  await send({
    action,
    item_id: item.item_id,
    expected_revision: item.revision,
    change_note: note,
  });
}
async function link(remove?: BookTypes['BankLink']) {
  const item = selected.value,
    ref = tasks.value.find((t) => taskKey(t.ref) === linkTask.value)?.ref;
  if (!item || (!ref && !remove)) return;
  const value = remove ?? {
    unit_key: linkUnit.value,
    task_ref: ref!,
    item_version: item.version,
    can_assess: canAssess.value,
  };
  await send({
    action: remove ? 'unlink' : 'link',
    item_id: item.item_id,
    expected_revision: item.revision,
    link: value,
    change_note: remove ? '撤销题目用途关联' : '核对题目用途关联',
  });
}
async function loadCandidates() {
  const opts = options();
  const result =
    candidateKind.value === 'generated'
      ? await get('/api/m1/courses/{course_id}/items/generated-candidates', opts)
      : treeId.value
        ? await get('/api/m1/courses/{course_id}/items/textbook-candidates', {
            ...opts,
            query: { tree_id: treeId.value },
          })
        : { items: [] };
  if (!opts.signal.aborted) candidates.value = result.items;
}
function openCandidates(kind: 'textbook' | 'generated') {
  sourceFilter.value = [];
  candidateKind.value = kind;
  candidates.value = [];
  candidatesOpen.value = true;
  void run(loadCandidates);
}
async function original(content: Content) {
  const source = content.source,
    book = props.bookId;
  if (source.kind !== 'textbook' || !book) return;
  const opts = options(),
    tree = await get(editionPath, { ...opts, params: { book, edition: source.tree_id } });
  if (opts.signal.aborted) return;
  pages.value = tree.pages.filter((p) => source.page_ids.includes(p.page_id));
  pageId.value = pages.value[0]?.page_id ?? '';
  originalOpen.value = true;
}
</script>
<template>
  <section class="bank">
    <header>
      <h2>课程题库</h2>
      <div class="actions">
        <ElButton :disabled="busy || !publishedTrees.length" @click="openCandidates('textbook')"
          >教材原题</ElButton
        >
        <ElButton :disabled="busy" @click="openCandidates('generated')">已核验生成题</ElButton>
        <ElButton type="primary" :disabled="busy" @click="edit()">手工录题</ElButton>
      </div>
    </header>
    <p v-if="error" class="error" role="alert">{{ error }}</p>
    <p v-if="feedback" role="status">{{ feedback }}</p>
    <div class="filters">
      <ElSelect
        v-model="status"
        clearable
        placeholder="全部状态"
        aria-label="收录状态"
        @change="run(() => load())"
        ><ElOption v-for="(label, key) in statusName" :key="key" :label="label" :value="key"
      /></ElSelect>
      <ElSelect
        v-model="origin"
        clearable
        placeholder="全部来源"
        aria-label="题目来源"
        @change="run(() => load())"
        ><ElOption v-for="(label, key) in originName" :key="key" :label="label" :value="key"
      /></ElSelect>
      <ElSelect
        v-model="taskFilter"
        clearable
        filterable
        placeholder="全部任务"
        aria-label="用途任务"
        @change="run(() => load())"
        ><ElOption
          v-for="t in tasks"
          :key="taskKey(t.ref)"
          :label="t.name"
          :value="t.ref.object_id"
      /></ElSelect>
    </div>
    <ElTable
      v-loading="loading"
      :data="rows"
      row-key="item_id"
      highlight-current-row
      empty-text="此课程暂无符合条件的题目"
      @row-click="choose"
    >
      <ElTableColumn label="题目" min-width="200"
        ><template #default="{ row }"
          ><ElButton link type="primary" @click.stop="choose(row as Item)">{{
            row.content.title
          }}</ElButton></template
        ></ElTableColumn
      >
      <ElTableColumn label="来源" width="110"
        ><template #default="{ row }">{{
          originName[(row as Item).content.source.kind]
        }}</template></ElTableColumn
      >
      <ElTableColumn label="收录状态" width="112"
        ><template #default="{ row }">{{
          statusName[(row as Item).status]
        }}</template></ElTableColumn
      >
      <ElTableColumn label="当前供选版" width="125"
        ><template #default="{ row }">{{
          row.selected_version ? 'v' + row.selected_version : '—'
        }}</template></ElTableColumn
      > </ElTable
    ><ElButton v-if="cursor" :loading="loading" @click="run(() => load(true))">加载更多</ElButton>
    <article v-if="selected && head">
      <header>
        <h3>{{ selected.content.title }}</h3>
        <div class="actions">
          <ElSelect
            :model-value="selected.version"
            aria-label="查看题目修订"
            @change="(v: number) => run(() => showVersion(v))"
            ><ElOption
              v-for="v in head.version"
              :key="v"
              :value="v"
              :label="'v' + v + (v === head.selected_version ? ' · 供选中' : '')"
          /></ElSelect>
          <ElButton :disabled="busy || !newest" @click="edit(selected.content, head)"
            >修订题目</ElButton
          >
          <ElButton
            v-if="newest && (!isSelected || selected.status === 'retired')"
            type="primary"
            :disabled="busy"
            @click="run(() => change('approve'))"
            >审核供选</ElButton
          >
          <ElButton
            v-if="head.status !== 'retired'"
            :disabled="busy"
            @click="run(() => change('retire'))"
            >停用</ElButton
          >
        </div>
      </header>
      <p class="text">{{ selected.content.statement }}</p>
      <section v-for="unit in selected.content.units" :key="unit.key" class="unit">
        <strong>{{ unit.prompt || '整题' }}</strong>
        <p class="text">判定依据 {{ unit.answer_basis || '待补充' }}</p>
      </section>
      <p v-for="gap in selected.content.missing_materials" :key="gap" class="error">{{ gap }}</p>
      <h4>题内解法</h4>
      <p v-if="!selected.content.solutions?.length">尚未收录解法。</p>
      <div v-for="(s, i) in selected.content.solutions" :key="i">
        <ElTag>{{ solutionName[s.origin] }}</ElTag>
        <p class="text">{{ s.content }}</p>
        <span v-for="kc in s.kc_refs" :key="kc.object_id">{{
          knowledge.find((k) => k.ref.object_id === kc.object_id && k.ref.version === kc.version)
            ?.name ?? kc.object_id
        }}</span>
      </div>
      <h4>用途关联</h4>
      <p v-if="!selected.links.length">此修订尚未关联课程任务。</p>
      <div v-for="l in selected.links" :key="l.unit_key + taskKey(l.task_ref)" class="actions">
        <strong>{{ labelTask(l.task_ref) }}</strong><span
          >{{ selected.content.units?.find((u) => u.key === l.unit_key)?.prompt || '整题' }} ·
          {{ l.can_assess ? '可评价' : '仅练习' }}</span
        >
        <ElButton link type="danger" :disabled="busy" @click="run(() => link(l))"
          >撤销关联</ElButton
        >
      </div>
      <div v-if="isSelected" class="link-form">
        <ElFormItem label="任务"
          ><ElSelect v-model="linkTask" filterable placeholder="选择已发布任务"
            ><ElOption
              v-for="t in tasks"
              :key="taskKey(t.ref)"
              :label="t.name"
              :value="taskKey(t.ref)" /></ElSelect
        ></ElFormItem>
        <ElFormItem label="作答单元"
          ><ElSelect v-model="linkUnit" @change="canAssess = false"
            ><ElOption
              v-for="u in selected.content.units"
              :key="u.key"
              :label="u.prompt || '整题'"
              :value="u.key ?? 'whole'" /></ElSelect
        ></ElFormItem>
        <ElCheckbox v-model="canAssess" :disabled="!fixedUnit?.answer_basis"
          >可评价完整任务</ElCheckbox
        >
        <ElButton :disabled="busy || !linkTask || !linkUnit" @click="run(() => link())"
          >保存关联</ElButton
        >
      </div>
      <h4>题目出处</h4>
      <p>
        {{ originName[selected.content.source.kind] }}
        <ElButton
          v-if="selected.content.source.kind === 'textbook'"
          link
          type="primary"
          @click="run(() => original(selected!.content))"
          >查看教材原页</ElButton
        >
        <span v-if="selected.content.source.kind === 'generated'">
          · 核验记录 {{ selected.content.source.check_id }}</span
        >
      </p>
    </article>
    <ElDialog
      v-model="candidatesOpen"
      :title="candidateKind === 'textbook' ? '从教材核对原题' : '从已核验生成题收录'"
      width="min(760px,94vw)"
    >
      <ElSelect
        v-if="candidateKind === 'textbook'"
        v-model="treeId"
        aria-label="教材内容版本"
        @change="
          sourceFilter = [];
          run(loadCandidates);
        "
        ><ElOption
          v-for="t in publishedTrees"
          :key="t.edition_id"
          :label="'教材内容 v' + t.number"
          :value="t.edition_id"
      /></ElSelect>
      <BankSourcePicker
        v-if="candidatesOpen && candidateKind === 'textbook' && bookId && treeId"
        :key="treeId"
        :book="bookId"
        :tree="treeId"
        :session="session"
        @create="edit"
      />
      <p v-if="error" role="alert">{{ error }}</p>
      <ElButton v-if="sourceFilter.length" link type="primary" @click="sourceFilter = []"
        >当前只看关联原题 · 显示全部</ElButton
      >
      <ElTable
        :data="shownCandidates"
        :empty-text="
          sourceFilter.length
            ? '该处原文尚未组合为候选，可手选原文与教材解法。'
            : '此课程暂未找到候选题'
        "
      >
        <ElTableColumn label="候选题" prop="title" min-width="180" />
        <ElTableColumn label="操作" width="155"
          ><template #default="{ row }"
            ><ElButton
              v-if="row.source.kind === 'textbook'"
              link
              @click="run(() => original(row as Content))"
              >原页</ElButton
            ><ElButton link type="primary" :disabled="busy" @click="edit(row as Content)"
              >核对收录</ElButton
            ></template
          ></ElTableColumn
        >
      </ElTable>
    </ElDialog>
    <BankItemEditor
      v-if="datum"
      :content="datum"
      :knowledge="knowledge"
      :locked="isGeneratedImport"
      :busy="busy"
      :error="error"
      :title="editing ? '修订题目' : '收录题目'"
      @close="closeEdit"
      @save="save"
    />
    <ElDialog v-model="originalOpen" title="教材原页"
      ><OriginalPage
        v-if="originalOpen && bookId"
        v-model="pageId"
        :pages="pages"
        :url="'/api/m1/textbooks/' + bookId + '/editions/pages'"
        :session="session"
    /></ElDialog>
  </section>
</template>
<style scoped>
.bank {
  min-width: 0;
}
header,
.actions,
.filters,
.link-form {
  display: flex;
  align-items: center;
  gap: 10px;
  flex-wrap: wrap;
}
header {
  justify-content: space-between;
}
header h2,
header h3 {
  margin: 0;
}
.filters,
.link-form {
  margin: 14px 0;
}
.filters .el-select,
.actions .el-select {
  width: 160px;
}
article {
  margin-top: 16px;
  padding: 18px;
  background: var(--el-bg-color);
  border: 1px solid var(--el-border-color-light);
  border-radius: 6px;
}
.text {
  white-space: pre-wrap;
}
.unit {
  border-left: 2px solid var(--el-border-color);
  padding-left: 12px;
  margin: 12px 0;
}
.error,
[role='alert'] {
  color: var(--el-color-danger);
}
.link-form .el-form-item {
  margin: 0;
}
.link-form .el-select {
  min-width: 155px;
}
</style>
