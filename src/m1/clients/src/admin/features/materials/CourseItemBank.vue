<script setup lang="ts">
// 题库只展示当前题目。修订与核验携带打开时的修订号，防止覆盖其他人的修改。
import { pageSize } from '../tablePage';
import PagedTable from '../PagedTable.vue';
import { ChevronLeft, ChevronRight, FileText, Shapes, Plus, Search, Ellipsis } from '@lucide/vue';
import { computed, nextTick, onBeforeUnmount, ref, toRaw, watch } from 'vue';
import {
  ElButton,
  ElCollapse,
  ElCollapseItem,
  ElInput,
  ElDropdown,
  ElDropdownMenu,
  ElDropdownItem,
  ElDialog,
  ElMessage,
  ElMessageBox,
  ElOption,
  ElSelect,
  ElTableColumn,
  ElTabs,
  ElTabPane,
  ElTag,
} from 'element-plus';
import { get, post } from '../../../shared/api/http';
import {
  bookPath,
  type Edition,
  outline,
  sectionOf,
  editionPath,
  type BookSession,
  type BookTypes,
} from '../../../shared/book/editions';
import OriginalPage from '../../../shared/book/OriginalPage.vue';
import BankItemEditor from './BankItemEditor.vue';
import { useMediaQuery } from '@vueuse/core';
import ScopeReviews from './ScopeReviews.vue';
import BankSourceClips from './BankSourceClips.vue';
import BankText from './BankText.vue';
import { questionTypes, responseKinds, answerLabel } from '../../../shared/questionResponses';
import BankPreview from './BankPreview.vue';
import { approvalGaps, hasQuestionClip } from './modelEditing';

type Item = BookTypes['BankItemView'];
type Content = Item['content'];
type Command = BookTypes['BankCommand'];
const props = defineProps<{ courseId: string; bookId?: string | null; session: BookSession }>();
const listPath = '/api/m1/courses/{course_id}/items';
const cmdPath = '/api/m1/courses/{course_id}/items/commands';
const statusName = { draft: '待核验', incomplete: '待完善', approved: '已核验', retired: '已停用' };
const statusTone = {
  draft: 'warning',
  incomplete: 'danger',
  approved: 'success',
  retired: 'info',
} as const;
const reviewFocus = {
  textbook: '请对照教材原页，核对题干、各问和配图是否完整、对应。',
  generated: '请独立试做，核对条件是否充分、各问是否清楚，是否符合生成目的。',
  manual: '请核对录入的数字、单位、设问和各问作答项。',
  external: '请核对外部原题的完整性、作答项和必要配图，确认答案、解法与判据适用于这份题面。',
};
const traceLabels: Record<string, string> = {
  independent: '独立',
  understanding: '理解',
  transfer: '迁移',
  retention: '保持',
  example: '讲解示例',
  practice: '练习',
  assessment: '检测',
};
const originName = {
  manual: '人工编写',
  textbook: '教材原题',
  generated: '系统生成',
  external: '外部原题',
};
const solutionName = { teacher: '教师编写', textbook: '教材原解', system: '系统补充' };
const commandResult = {
  create: '题目已保存。',
  revise: '修订已保存，通过核验后可供选。',
  approve: '核验通过，后续学习活动可选用此题。',
  retire: '题目已停用。',
};

const sort = ref(0);
const pageOrder = computed(
  () => '页码' + (sort.value === 1 ? '升序' : sort.value === -1 ? '降序' : '未排序'),
);
function sortByPage() {
  sort.value = sort.value === 1 ? -1 : sort.value === -1 ? 0 : 1;
}
function typeLabel(item: Item) {
  const kind = item.content.question_type;
  return kind ? questionTypes[kind] : '待完善';
}
const rows = ref<Item[]>([]),
  selected = ref<Item>();
const detailOpen = ref(false);
const compact = useMediaQuery('(max-width:959px)');
const parsing = ref(false);
const checkingParse = ref(false);
const parseUnavailable = ref(false);
const locked = computed(() => parsing.value || checkingParse.value || parseUnavailable.value);
let parseGeneration = 0;
const parsePath = '/api/m1/courses/{course_id}/items/{item_id}/parse';
const previewItem = computed(() => selected.value?.content);
let poll: ReturnType<typeof setTimeout> | undefined;
onBeforeUnmount(() => clearTimeout(poll));
function observe(item: Item, opts = options()) {
  clearTimeout(poll);
  const stamp = ++parseGeneration;
  const params = { ...opts.params, item_id: item.item_id };
  const active = () =>
    stamp === parseGeneration &&
    !opts.signal.aborted &&
    detailOpen.value &&
    selected.value?.item_id === item.item_id;
  checkingParse.value = true;
  parseUnavailable.value = false;
  async function refresh() {
    try {
      const state = await get(parsePath, { ...opts, params });
      if (!active()) return;
      if (['ready', 'running', 'waiting'].includes(state)) {
        parsing.value = true;
        poll = setTimeout(refresh, 4000);
        return;
      }
      if (state === 'failed' || state === 'cancelled')
        error.value = '本次解析未完成，原题保留。请核对原件后重试。';
      if (state === 'completed' && parsing.value) {
        await load();
        const latest = rows.value.find((row) => row.item_id === item.item_id);
        if (latest && active()) choose(latest);
      }
      if (active()) parsing.value = false;
    } catch {
      if (active()) parseUnavailable.value = true;
    } finally {
      if (active()) checkingParse.value = false;
    }
  }
  void refresh();
}
watch([() => selected.value?.item_id, detailOpen], () => {
  clearTimeout(poll);
  parseGeneration++;
  parsing.value = false;
  checkingParse.value = false;
  parseUnavailable.value = false;
  if (detailOpen.value && selected.value?.content.source.kind === 'textbook')
    observe(selected.value);
});
async function reparse() {
  const item = selected.value;
  if (locked.value || !item?.can_reparse || item.status === 'approved' || item.status === 'retired')
    return;
  await ElMessageBox.confirm(
    '从教材原页重新提取题干、设问、配图与解法。将调用模型，解析成功后需核验。解析失败则原题不变。',
    '重新解析本题',
  );
  const opts = options();
  await post(parsePath, undefined as never, {
    ...opts,
    params: { ...opts.params, item_id: item.item_id },
    query: { revision: item.revision },
  });
  if (!opts.signal.aborted) {
    parsing.value = true;
    clearTimeout(poll);
    observe(item, opts);
  }
}
const kind = ref<keyof typeof questionTypes | ''>('');
const detailTab = ref('overview');
let opener: HTMLElement | null = null;
const gaps = computed(() => (selected.value ? approvalGaps(selected.value.content) : []));
const currentState = computed(() => selected.value && state(selected.value));
const sourceFilter = ref<string[]>([]);
const sourceTree = ref('');
const origin = ref<Content['source']['kind']>(),
  status = ref<keyof typeof statusName | ''>('');
const datum = ref<Content>(),
  editing = ref<Item>();
const busy = ref(false),
  error = ref(''),
  loading = ref(false);
const pageId = ref(''),
  pages = ref<BookTypes['BookPage'][]>([]),
  originalOpen = ref(false);
let controller = new AbortController(),
  reading = 0;
let attempt: { input: string; id: string } | undefined;
const options = () => ({
  session: props.session,
  signal: controller.signal,
  params: { course_id: props.courseId },
});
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

const trees = ref<Edition[]>([]);
const search = ref(''),
  chapter = ref(''),
  page = ref(1);
const chapters = computed(() =>
  trees.value.flatMap((t) =>
    outline(t.nodes)
      .filter((o) => ['section', 'chapter', 'unit'].includes(o.node.node_kind))
      .map((o) => ({ key: o.node.node_id, title: o.title, version: t.number })),
  ),
);
// 题目归在节下，筛选上级章或单元时同样应包含它。
const chapterSections = computed(() => {
  const ids = new Set<string>();
  if (!chapter.value) return ids;
  for (const tree of trees.value) {
    for (const { node } of outline(tree.nodes)) {
      if (node.node_id === chapter.value || (node.parent_id && ids.has(node.parent_id)))
        ids.add(node.node_id);
    }
  }
  return ids;
});
function locationOf(c: Content) {
  const a = c.source;
  if (a.kind !== 'textbook') return { section: '', text: '' };
  const tree = trees.value.find((t) => t.edition_id === a.tree_id);
  if (!tree) return { section: '', text: '' };
  const section = sectionOf(tree.nodes, a.question_node_id ?? a.node_ids[0] ?? '');
  const pages = tree.pages
    .filter((p) => a.page_ids.includes(p.page_id))
    .map((p) => (p.printed ? '第 ' + p.printed + ' 页' : p.name));
  return {
    section,
    title: chapters.value.find((o) => o.key === section)?.title,
    text: pages.join('、'),
  };
}
// 待完善和待核验都尚不可供题，区别在于是否有必须先补齐的材料。
function state(item: Item): keyof typeof statusName {
  if (item.status === 'retired') return 'retired';
  if (item.status === 'approved' && item.version === item.selected_version) return 'approved';
  return approvalGaps(item.content).length ? 'incomplete' : 'draft';
}
const matches = computed(() =>
  rows.value.flatMap((i) => {
    const c = i.content,
      loc = locationOf(c);
    if (
      (sourceTree.value &&
        (c.source.kind !== 'textbook' ||
          c.source.tree_id !== sourceTree.value ||
          (sourceFilter.value.length &&
            !c.source.node_ids.some((n) => sourceFilter.value.includes(n)) &&
            !sourceFilter.value.includes(c.source.question_node_id ?? '')))) ||
      (origin.value && c.source.kind !== origin.value) ||
      (kind.value && c.question_type !== kind.value) ||
      (chapter.value && !chapterSections.value.has(loc.section)) ||
      ![c.title, c.statement, ...(c.units ?? []).map((u) => u.prompt)]
        .join(' ')
        .toLowerCase()
        .includes(search.value.trim().toLowerCase())
    )
      return [];
    return [
      {
        ...i,
        loc,
        hasClip: c.units?.some((u) => hasQuestionClip(c, u.key)),
      },
    ];
  }),
);
// 状态计数基于同一组搜索条件，不随选中页签缩小。
const filtered = computed(() => {
  const result = matches.value.filter((i) => !status.value || state(i) === status.value);
  if (sort.value)
    result.sort((a, b) => {
      if (!a.loc.text || !b.loc.text) return Number(!a.loc.text) - Number(!b.loc.text);
      return sort.value * a.loc.text.localeCompare(b.loc.text, 'zh-CN', { numeric: true });
    });
  return result;
});
const position = computed(() =>
  filtered.value.findIndex((i) => i.item_id === selected.value?.item_id),
);
function adjacent(step: number) {
  const index = position.value + step;
  const row = filtered.value[index];
  if (!row || busy.value || position.value < 0) return;
  page.value = Math.floor(index / pageSize.value) + 1;
  choose(row);
  detailTab.value = 'overview';
  error.value = '';
  void nextTick(() => {
    document.querySelector('.bank-review-dialog .el-dialog__body')?.scrollTo(0, 0);
    opener = document.querySelector<HTMLButtonElement>('.bank-title[data-index="' + index + '"]');
  });
}
function clearScope() {
  reset();
  const url = new URL(location.href);
  url.searchParams.delete('bank_tree');
  url.searchParams.delete('bank_node');
  history.replaceState(history.state, '', url);
}
function reset() {
  sort.value = 0;
  page.value = 1;
  search.value = '';
  chapter.value = '';
  kind.value = '';
  origin.value = undefined;
  status.value = '';
  sourceFilter.value = [];
  sourceTree.value = '';
}
watch([search, chapter, origin, status, sort, kind], () => (page.value = 1));
async function load(initial = false) {
  const order = ++reading,
    opts = options(),
    result: Item[] = [];
  loading.value = true;
  try {
    let cursor: string | undefined;
    do {
      const data = await get(listPath, { ...opts, query: { cursor, limit: 100 } });
      if (order !== reading || opts.signal.aborted) return;
      result.push(...data.items);
      cursor = data.next_cursor ?? undefined;
    } while (cursor);
    rows.value = result;
    if (initial) {
      const q = new URLSearchParams(location.search);
      if (q.get('pending') === 'bank' && q.get('textbook') === props.bookId) {
        const next =
          rows.value.find((x) => state(x) === 'incomplete') ??
          rows.value.find((x) => state(x) === 'draft');
        if (next) status.value = state(next);
        else error.value = '这门课程的待完善和待核验题目已处理。';
      }
    }
    if (order > 2) window.dispatchEvent(new Event('pending-changed'));
  } finally {
    if (order === reading) loading.value = false;
  }
}
async function loadTrees() {
  if (!props.bookId) return;
  const opts = options(),
    book = props.bookId;
  const all = await get(bookPath, { ...opts, params: { book } });
  if (opts.signal.aborted) return;
  const publishedTrees = all.filter((e) => e.kind === 'tree' && e.status === 'published');
  const loaded = await Promise.all(
    publishedTrees.map((t) =>
      get(editionPath, { ...opts, params: { book, edition: t.edition_id } }),
    ),
  );
  if (!opts.signal.aborted) trees.value = loaded;
}
watch(
  [() => props.courseId, () => props.bookId, () => props.session.session_id],
  () => {
    controller.abort();
    controller = new AbortController();
    reading++;
    rows.value = [];
    detailOpen.value = false;
    opener = null;
    selected.value = undefined;
    closeEdit();
    originalOpen.value = false;
    status.value = '';
    origin.value = undefined;
    reset();
    trees.value = [];
    page.value = 1;
    void run(async () => {
      const active = controller.signal;
      await Promise.all([load(true), loadTrees()]);
      if (active.aborted || !props.bookId) return;
      const q = new URLSearchParams(location.search);
      const source = q.get('bank_tree');
      if (
        source &&
        q.get('textbook') === props.bookId &&
        trees.value.some((t) => t.edition_id === source)
      ) {
        sourceTree.value = source;
        sourceFilter.value = q.getAll('bank_node');
      }
    });
  },
  { immediate: true },
);
onBeforeUnmount(() => controller.abort());

function choose(row: Item) {
  if (!detailOpen.value) {
    detailTab.value = 'overview';
    error.value = '';
    if (!opener && document.activeElement instanceof HTMLElement) opener = document.activeElement;
  }
  selected.value = row;
  detailOpen.value = true;
}
function openRow(row: Item, event: Event) {
  const target = event.target instanceof Element ? event.target : null;
  opener = target?.closest('button') ?? target?.closest('tr')?.querySelector('button') ?? null;
  choose(row);
}
function leaveDetail() {
  if (detailOpen.value) return;
  opener?.focus({ preventScroll: true });
  opener = null;
}
function editLabel(row: Item) {
  if (row.status === 'approved' || row.status === 'retired') return '';
  if (row.edit_mode === 'answers') return '补充答案与依据';
  if (row.edit_mode === 'full') return '修订题目';
  return '';
}
function edit(content?: Content, row?: Item) {
  if (row && (!editLabel(row) || (detailOpen.value && locked.value))) return;
  error.value = '';
  editing.value = row;
  datum.value = content
    ? { ...toRaw(content), structured: true }
    : {
        title: '',
        structured: true,
        statement: '',
        source: { kind: 'manual' },
        units: [
          {
            key: 'whole',
            draw: false,
            prompt: '',
            answer_basis: null,
            responses: [{ kind: 'free', key: 'r1', options: [] }],
            answer_key: {},
            solutions: [],
          },
        ],
        missing_materials: [],
      };
}
async function send(
  body: Omit<Command, 'request_id' | 'action'> & { action: keyof typeof commandResult },
) {
  const opts = options(),
    input = JSON.stringify([opts.params, body]);
  if (attempt?.input !== input) attempt = { input, id: crypto.randomUUID() };
  const result = await post(cmdPath, { ...body, request_id: attempt.id }, opts);
  if (opts.signal.aborted) return;
  attempt = undefined;
  ElMessage.success(commandResult[body.action]);
  choose(result.result);
  detailTab.value = 'overview';
  closeEdit();
  await load();
  if (body.action === 'approve' || body.action === 'retire') detailOpen.value = false;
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
async function change(action: 'approve' | 'retire', item = selected.value) {
  if (
    (detailOpen.value && locked.value) ||
    !item ||
    item.status === 'retired' ||
    (action === 'approve' && !item.can_approve)
  )
    return;
  let reason: 'ordinary' | 'item_error' | undefined;
  if (action === 'retire') {
    const choice = await ElMessageBox.confirm(
      '题目错误会使依赖该题且尚未完成评价的作答不计分、不收错。普通停用保留已交作答的评价。',
      '请选择停用原因',
      {
        confirmButtonText: '题目错误',
        cancelButtonText: '普通停用',
        distinguishCancelAndClose: true,
      },
    ).catch((v: unknown) => (v === 'cancel' ? 'ordinary' : undefined));
    if (!choice) return;
    reason = choice === 'ordinary' ? 'ordinary' : 'item_error';
  }
  const note = action === 'retire' ? '停用课程题目' : '确认通过核验？';
  await ElMessageBox.confirm(
    action === 'retire'
      ? reason === 'item_error'
        ? '本题及依赖它的题不再供测。未提交的题需跳过，尚未完成评价的作答不计分、不收错。已完成的评价保留。'
        : '后续不再选用本题。已经出示的题目仍可作答，已提交的作答和评价记录保留。'
      : '请确认题面、答案与解法和学生预览均已核对。通过后，后续学习活动可选用此题。',
    note,
    { confirmButtonText: '确认', cancelButtonText: '取消' },
  );
  await send({
    action,
    item_id: item.item_id,
    expected_revision: item.revision,
    retirement_reason: reason,
    change_note: action === 'approve' ? '核验通过' : note,
  });
}
async function original(content: Content, targetPage?: string) {
  const source = content.source,
    book = props.bookId;
  if (source.kind !== 'textbook' || !book) return;
  const opts = options(),
    tree = await get(editionPath, { ...opts, params: { book, edition: source.tree_id } });
  if (opts.signal.aborted) return;
  pages.value = tree.pages.filter((p) => source.page_ids.includes(p.page_id));
  pageId.value =
    pages.value.find((p) => p.page_id === targetPage)?.page_id ?? pages.value[0]?.page_id ?? '';
  originalOpen.value = true;
}
// 教材发布会收录新原题，更新列表时保留用户当前筛选。
defineExpose({
  refresh: () =>
    run(async () => {
      await Promise.all([load(), loadTrees()]);
    }),
});
</script>
<template>
  <section class="bank">
    <p v-if="error && !detailOpen && !datum" class="error" role="alert">
      {{ error }}
    </p>
    <div class="bank-sheet">
      <div class="states" aria-label="题目状态">
        <ElButton link :aria-pressed="!status" @click="status = ''">
          全部题目 <small>{{ matches.length }}</small>
        </ElButton>
        <ElButton
          v-for="(label, key) in statusName"
          :key="key"
          link
          :aria-pressed="status === key"
          @click="status = key"
        >
          {{ label }} <small>{{ matches.filter((i) => state(i) === key).length }}</small>
        </ElButton>
        <div class="scope-tools">
          <ScopeReviews
            :key="courseId"
            :session="session"
            :course="courseId"
            @approved="run(load)"
          />
        </div>
      </div>
      <div class="filters">
        <ElInput
          v-model="search"
          :prefix-icon="Search"
          clearable
          placeholder="搜索题名或题干"
          aria-label="搜索题名或题干"
        />
        <ElSelect
          v-model="chapter"
          clearable
          filterable
          placeholder="全部章节"
          aria-label="教材章节"
          ><ElOption
            v-for="c in chapters"
            :key="c.key"
            :label="c.title + (trees.length > 1 ? ' · v' + c.version : '')"
            :value="c.key"
        /></ElSelect>
        <ElSelect v-model="origin" clearable placeholder="全部来源" aria-label="题目来源"
          ><ElOption v-for="(label, key) in originName" :key="key" :label="label" :value="key"
        /></ElSelect>
        <ElSelect v-model="kind" placeholder="全部题型" aria-label="题型筛选"
          ><ElOption label="全部题型" value="" /><ElOption
            v-for="(label, k) in questionTypes"
            :key="k"
            :label="label"
            :value="k"
        /></ElSelect>
        <ElSelect v-model="status" placeholder="全部状态" aria-label="题目状态筛选">
          <ElOption label="全部状态" value="" />
          <ElOption v-for="(label, key) in statusName" :key="key" :label="label" :value="key" />
        </ElSelect>
        <ElButton link type="primary" @click="clearScope">重置</ElButton>
        <ElButton type="primary" :disabled="busy" @click="edit()"
          ><Plus :size="16" />手工录题</ElButton
        >
      </div>
      <p v-if="sourceTree || loading" class="caption">
        {{ loading ? '正在读取课程题库…' : '共 ' + filtered.length + ' 题' }}
        <template v-if="sourceTree">
          · 已按教材出处筛选
          <ElButton link type="primary" @click="clearScope">查看全课程题目</ElButton></template
        >
      </p>
      <div class="table-inset">
        <PagedTable
          v-model:page="page"
          :loading="loading"
          :data="filtered"
          row-key="item_id"
          highlight-current-row
          :empty-text="
            loading
              ? '正在读取题目…'
              : sourceTree
                ? '此处暂无已收录的原题，可手工录题。'
                : '暂无符合条件的题目'
          "
          @row-click="(row: Item, _column: unknown, event: Event) => openRow(row, event)"
        >
          <ElTableColumn label="题目名称" min-width="192">
            <template #header>
              <span class="title-heading"
                >题目名称<template v-if="compact"
                  ><ElButton link :aria-label="pageOrder + '，切换排序'" @click="sortByPage"
                    >页码 {{ sort === 1 ? '↑' : sort === -1 ? '↓' : '↕' }}</ElButton
                  ></template
                ></span
              >
            </template>
            <template #default="{ row, $index }">
              <div class="question-line">
                <span class="q-icon" :class="{ figure: row.hasClip }"
                  ><component :is="row.hasClip ? Shapes : FileText" :size="17"
                /></span>
                <div>
                  <ElButton
                    class="bank-title"
                    :data-index="(page - 1) * pageSize + $index"
                    link
                    aria-haspopup="dialog"
                    @click.stop="openRow(row as Item, $event)"
                    >{{ row.content.title }}</ElButton
                  >
                  <div class="caption">
                    {{
                      (row.content.units?.length ?? 0) > 1
                        ? (row.content.units?.length ?? 0) + ' 个小问'
                        : '整题'
                    }}{{ row.hasClip ? ' · 含配图' : ''
                    }}<template v-if="compact"> · {{ typeLabel(row as Item) }}</template>
                    <div v-if="compact">
                      {{ row.loc.title || '—' }} ·
                      {{ originName[(row as Item).content.source.kind] }}
                      <template v-if="row.loc.text">
                        ·
                        <ElButton
                          link
                          type="primary"
                          @click.stop="run(() => original(row.content))"
                          >{{ row.loc.text }}</ElButton
                        ></template
                      >
                    </div>
                  </div>
                </div>
              </div>
            </template></ElTableColumn
          >
          <ElTableColumn v-if="!compact" label="题型" min-width="88">
            <template #default="{ row }">{{ typeLabel(row as Item) }}</template>
          </ElTableColumn>
          <ElTableColumn v-if="!compact" label="所属章节" min-width="124"
            ><template #default="{ row }">{{ row.loc.title || '—' }}</template></ElTableColumn
          >
          <ElTableColumn v-if="!compact" label="来源" width="96"
            ><template #default="{ row }">{{
              originName[(row as Item).content.source.kind]
            }}</template></ElTableColumn
          >
          <ElTableColumn v-if="!compact" width="92">
            <template #header
              ><ElButton link :aria-label="pageOrder + '，切换排序'" @click="sortByPage"
                >页码 {{ sort === 1 ? '↑' : sort === -1 ? '↓' : '↕' }}</ElButton
              ></template
            >
            <template #default="{ row }"
              ><ElButton v-if="row.loc.text" link @click.stop="run(() => original(row.content))">{{
                row.loc.text
              }}</ElButton
              ><span v-else>—</span></template
            ></ElTableColumn
          >
          <ElTableColumn label="状态" width="94">
            <template #default="{ row }">
              <ElTag effect="light" size="small" :type="statusTone[state(row as Item)]">{{
                statusName[state(row as Item)]
              }}</ElTag>
            </template>
          </ElTableColumn>
          <ElTableColumn label="操作" width="106">
            <template #default="{ row }">
              <ElButton
                link
                type="primary"
                aria-haspopup="dialog"
                @click.stop="openRow(row as Item, $event)"
                >{{
                  state(row as Item) === 'incomplete'
                    ? '完善'
                    : state(row as Item) === 'draft'
                      ? '核验'
                      : '查看'
                }}</ElButton
              >
              <ElDropdown v-if="row.status !== 'retired'" trigger="click" :disabled="busy"
                ><ElButton link aria-label="更多操作" @click.stop><Ellipsis :size="16" /></ElButton>
                <template #dropdown
                  ><ElDropdownMenu>
                    <ElDropdownItem
                      v-if="editLabel(row as Item)"
                      @click="edit(row.content, row as Item)"
                      >{{ editLabel(row as Item) }}</ElDropdownItem
                    >
                    <ElDropdownItem @click="run(() => change('retire', row as Item))"
                      >停用</ElDropdownItem
                    >
                  </ElDropdownMenu></template
                ></ElDropdown
              >
            </template>
          </ElTableColumn>
        </PagedTable>
      </div>
    </div>
    <ElDialog
      v-if="!datum"
      v-model="detailOpen"
      append-to-body
      destroy-on-close
      align-center
      class="bank-review-dialog"
      width="min(1200px, calc(100vw - 24px))"
      :title="selected?.content.title"
      @closed="leaveDetail"
    >
      <template v-if="selected" #header="{ titleId }">
        <div class="review-meta">
          <ElTag v-if="currentState" size="small" effect="plain" :type="statusTone[currentState]">{{
            statusName[currentState]
          }}</ElTag>
          <span>{{ originName[selected.content.source.kind] }}</span>
        </div>
        <h2 :id="titleId" class="review-title">{{ selected.content.title }}</h2>
      </template>
      <template v-if="selected">
        <p v-if="error && !datum" role="alert">{{ error }}</p>
        <section
          v-if="selected.can_approve && gaps.length"
          class="review-notice"
          aria-label="待补内容"
        >
          <div class="rline">
            <strong>请先补齐以下内容，再通过核验</strong>
            <ElButton
              link
              type="primary"
              :disabled="busy || locked"
              @click="edit(selected.content, selected)"
              >去完善</ElButton
            >
          </div>
          <ul>
            <li v-for="(gap, index) in gaps" :key="index">{{ gap }}</li>
          </ul>
        </section>
        <section v-else-if="selected.can_approve" class="review-notice ready" aria-label="人工核验">
          <strong>系统检查未发现缺项，请人工核验</strong>
          <p>{{ reviewFocus[selected.content.source.kind] }}</p>
          <p>逐问检查答案、解法和判定依据，再预览学生看到的题目。核验通过后才可供题。</p>
        </section>
        <ElTabs v-model="detailTab" class="review-tabs">
          <ElTabPane name="overview" label="题目内容">
            <div class="review08" :class="{ single: selected.content.source.kind !== 'textbook' }">
              <section>
                <div class="rline">
                  <h3>
                    {{
                      selected.content.statement
                        ? selected.content.structured
                          ? '公共题干'
                          : '原始题面'
                        : '设问与作答要求'
                    }}
                  </h3>
                  <ElButton
                    v-if="selected.edit_mode === 'full' && editLabel(selected)"
                    link
                    type="primary"
                    :disabled="busy || locked"
                    @click="edit(selected.content, selected)"
                    >编辑</ElButton
                  >
                </div>
                <BankText v-if="selected.content.statement" :text="selected.content.statement" />
                <template v-if="selected.content.structured">
                  <div v-if="selected.content.statement" class="rline separator">
                    <h3>{{ (selected.content.units?.length ?? 0) > 1 ? '小问' : '作答要求' }}</h3>
                    <ElTag v-if="selected.content.question_type"
                      >{{ questionTypes[selected.content.question_type] }} · 整题出示</ElTag
                    >
                  </div>
                  <article v-for="(u, n) in selected.content.units" :key="u.key" class="reviewq">
                    <b>{{ n + 1 }}</b>
                    <div>
                      <strong>第 {{ n + 1 }} 问</strong>
                      <ElTag v-for="r in u.responses" :key="r.key" size="small">{{
                        responseKinds[r.kind]
                      }}</ElTag>
                      <ElTag v-if="u.draw" size="small">需画图</ElTag>
                      <p><BankText :text="u.prompt || '待补充设问'" /></p>
                      <template v-for="r in u.responses" :key="r.key">
                        <p v-for="(o, i) in r.options" :key="o.key">
                          {{ String.fromCharCode(65 + i) }}. <BankText :text="o.text" />
                        </p>
                      </template>
                    </div>
                  </article>
                </template>
                <ElCollapse
                  v-if="selected.trace && selected.content.source.kind !== 'textbook'"
                  :key="selected.item_id"
                  class="source-trace"
                >
                  <ElCollapseItem
                    :title="
                      selected.content.source.kind === 'generated' ? '查看生成依据' : '查看录入信息'
                    "
                  >
                    <dl>
                      <dt>
                        {{ selected.content.source.kind === 'generated' ? '生成时间' : '录入时间' }}
                      </dt>
                      <dd>
                        {{
                          new Date(selected.trace.created_at).toLocaleString('zh-CN', {
                            hour12: false,
                          })
                        }}
                      </dd>
                      <template v-if="selected.content.source.kind === 'generated'">
                        <dt>出题任务</dt>
                        <dd>{{ selected.trace.task || '原记录未注明' }}</dd>
                        <dt>出题目的</dt>
                        <dd>
                          {{ traceLabels[selected.trace.purpose ?? ''] || '原记录未注明'
                          }}<span v-if="selected.trace.aspect">
                            ·
                            {{ traceLabels[selected.trace.aspect] || selected.trace.aspect }}</span
                          >
                        </dd>
                        <dt>首次核验</dt>
                        <dd>
                          <span v-if="selected.version > 1">以下是首次出题时的记录。</span>
                          <BankText :text="selected.trace.review || '原记录未注明'" />
                        </dd>
                      </template>
                      <template v-else
                        ><dt>录入人 ID</dt>
                        <dd>{{ selected.trace.author || '原记录未注明' }}</dd>
                        <dt>录入备注</dt>
                        <dd>{{ selected.trace.note }}</dd></template
                      >
                    </dl>
                  </ElCollapseItem></ElCollapse
                >
              </section>
              <aside v-if="selected.content.source.kind === 'textbook' && bookId">
                <div class="rline">
                  <h3>教材原题</h3>
                  <ElButton type="primary" link @click="run(() => original(selected!.content))"
                    >查看原页</ElButton
                  >
                </div>
                <ElAlert
                  v-if="selected.trace?.review"
                  type="warning"
                  :closable="false"
                  :title="selected.trace.review"
                />
                <template v-if="selected.content.initial_clips">
                  <h3>初读选区</h3>
                  <p v-if="!selected.content.initial_clips.length">无可展示的初读选区。</p>
                  <BankSourceClips
                    initial
                    :source="{ ...selected.content.source, clips: selected.content.initial_clips }"
                    :units="[]"
                    :book="bookId"
                    :session="session"
                    @page="(id) => run(() => original(selected!.content, id))"
                  />
                </template>
                <BankSourceClips
                  v-if="selected.content.source.clips?.length"
                  :source="selected.content.source"
                  :units="selected.content.units ?? []"
                  :book="bookId"
                  :session="session"
                  @page="(id) => run(() => original(selected!.content, id))"
                />
                <div class="rline separator">
                  <h3>{{ selected.content.initial_clips ? '复核后配图' : '学生可见的配图' }}</h3>
                  <ElButton link type="primary" @click="detailTab = 'preview'">查看题卡 ›</ElButton>
                </div>
                <p v-if="!selected.content.pictures?.length">本题未配学生用图。</p>
                <div v-for="(pic, k) in selected.content.pictures" :key="k" class="material08">
                  <img :src="'data:image/jpeg;base64,' + pic.jpeg" alt="学生配图" />
                  <div>
                    <ElTag :type="pic.usage === 'optional' ? 'success' : 'warning'">{{
                      pic.usage === 'optional'
                        ? '辅助素材'
                        : pic.usage === 'canvas'
                          ? '作答底图'
                          : '必要素材'
                    }}</ElTag>
                    {{
                      pic.unit_key
                        ? '第 ' +
                          ((selected.content.units?.findIndex((u) => u.key === pic.unit_key) ?? 0) +
                            1) +
                          ' 问'
                        : '共用'
                    }}
                    <p>{{ pic.description }}</p>
                  </div>
                </div>
              </aside>
            </div>
          </ElTabPane>
          <ElTabPane name="answers" label="答案与解法">
            <section class="answers08">
              <div class="rline">
                <h3>逐问判定</h3>
                <ElButton
                  v-if="editLabel(selected)"
                  link
                  type="primary"
                  :disabled="busy || locked"
                  @click="edit(selected.content, selected)"
                  >修订答案与依据</ElButton
                >
              </div>
              <p class="tip08">按题目实际要求判定，允许其他符合题意的正确解法。</p>
              <ElCollapse v-if="selected.proof_units?.length">
                <ElCollapseItem title="查看已核实判据" name="proof">
                  <p>仅用于核对本版原题，仍需人工核验后才能供题。</p>
                  <article v-for="(u, n) in selected.proof_units" :key="u.key">
                    <b>第 {{ n + 1 }} 问</b>
                    <dl>
                      <template
                        v-for="r in u.responses?.filter((r) =>
                          ['single', 'multiple', 'boolean'].includes(r.kind),
                        )"
                        :key="r.key"
                      >
                        <dt>{{ responseKinds[r.kind] }}答案</dt>
                        <dd>{{ answerLabel(r, u.answer_key?.[r.key]) }}</dd>
                      </template>
                      <template v-if="u.answer"
                        ><dt>参考答案</dt>
                        <dd><BankText :text="u.answer" /></dd
                      ></template>
                      <dt>判定依据</dt>
                      <dd><BankText :text="u.answer_basis || '尚缺判定依据'" /></dd>
                      <dt>参考解法</dt>
                      <dd>
                        <p v-for="(s, j) in u.solutions" :key="j"><BankText :text="s.content" /></p>
                      </dd>
                    </dl>
                  </article>
                </ElCollapseItem>
              </ElCollapse>
              <article v-for="(u, n) in selected.content.units" :key="u.key">
                <header>
                  <b>第 {{ n + 1 }} 问</b
                  ><BankText
                    :text="
                      (u.prompt || selected.content.statement).replace(/\{\{[\w-]+\}\}/g, '____')
                    "
                  /><ElTag v-if="u.answer_origin" size="small">{{
                    solutionName[u.answer_origin]
                  }}</ElTag>
                </header>
                <dl>
                  <template
                    v-for="r in u.responses?.filter((r) =>
                      ['single', 'multiple', 'boolean'].includes(r.kind),
                    )"
                    :key="r.key"
                  >
                    <dt>{{ responseKinds[r.kind] }}答案</dt>
                    <dd>{{ answerLabel(r, u.answer_key?.[r.key]) }}</dd>
                  </template>
                  <template
                    v-if="u.answer || u.responses?.some((r) => ['blank', 'free'].includes(r.kind))"
                    ><dt>参考答案</dt>
                    <dd class="result08"><BankText :text="u.answer || '待补充'" /></dd
                  ></template>
                  <dt>判定依据</dt>
                  <dd><BankText :text="u.answer_basis || '尚缺判定依据'" /></dd>
                  <dt>参考解法</dt>
                  <dd>
                    <p v-for="(s, j) in u.solutions" :key="j">
                      <BankText :text="s.content" /> <small>{{ solutionName[s.origin] }}</small>
                    </p>
                    <span v-if="!u.solutions?.length">尚未补充</span>
                  </dd>
                </dl>
              </article>
            </section>
          </ElTabPane>
          <ElTabPane label="学生预览" name="preview"
            ><BankPreview
              v-if="previewItem && detailTab === 'preview'"
              :key="selected.item_id + selected.version"
              :content="previewItem"
          /></ElTabPane>
        </ElTabs>
      </template>
      <template v-if="selected" #footer>
        <div class="review-actions">
          <template v-if="position >= 0">
            <ElButton aria-label="上一题" :disabled="busy || position === 0" @click="adjacent(-1)"
              ><ChevronLeft :size="14"
            /></ElButton>
            <span>{{ position + 1 }} / {{ filtered.length }}</span>
            <ElButton
              aria-label="下一题"
              :disabled="busy || position + 1 === filtered.length"
              @click="adjacent(1)"
              ><ChevronRight :size="14"
            /></ElButton>
          </template>
          <ElButton
            v-if="parseUnavailable"
            type="primary"
            plain
            :disabled="busy"
            @click="observe(selected)"
            >无法读取解析进度，重新读取</ElButton
          >
          <ElButton
            v-if="selected.status !== 'retired'"
            link
            type="danger"
            :disabled="busy || locked"
            @click="run(() => change('retire'))"
            >停用</ElButton
          >
          <ElButton
            v-if="
              selected.can_reparse &&
              selected.status !== 'approved' &&
              selected.status !== 'retired'
            "
            link
            type="primary"
            :loading="parsing"
            :disabled="busy || locked"
            @click="run(reparse)"
            >{{ parsing ? '解析中' : '重新解析' }}</ElButton
          >
          <span class="spacer"></span>
          <ElButton
            v-if="editLabel(selected)"
            :type="gaps.length ? 'primary' : undefined"
            :disabled="busy || locked"
            @click="edit(selected.content, selected)"
            >{{ editLabel(selected) }}</ElButton
          >
          <ElButton
            v-if="selected.can_approve"
            :type="!gaps.length ? 'primary' : undefined"
            :disabled="busy || locked || gaps.length > 0"
            @click="run(() => change('approve'))"
            >通过核验</ElButton
          >
        </div>
      </template>
    </ElDialog>
    <BankItemEditor
      v-if="datum"
      :course-id="courseId"
      :edition="
        trees.find(
          (t) => datum?.source.kind === 'textbook' && t.edition_id === datum.source.tree_id,
        )
      "
      :content="datum"
      :book="bookId"
      :session="session"
      :revising="!!editing"
      :busy="busy"
      :error="error"
      :title="editing ? editLabel(editing) : '手工录题'"
      :answers-only="editing?.edit_mode === 'answers'"
      @page="(id) => run(() => original(datum!, id))"
      @close="closeEdit"
      @save="save"
    />
    <ElDialog
      v-model="originalOpen"
      append-to-body
      title="教材原页"
      width="min(880px,94vw)"
      top="4dvh"
      class="bank-original"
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
:global(.el-dialog.bank-original) {
  display: flex;
  flex-direction: column;
  height: 92dvh;
  margin-bottom: 0;
}
:global(.bank-original .el-dialog__body) {
  display: flex;
  flex-direction: column;
  flex: 1;
  min-height: 0;
  overflow: auto;
}
:global(.bank-original .original-view) {
  flex: 1;
  min-height: 0;
  height: 100%;
  overflow: auto;
}
.source-trace {
  margin-top: 18px;
  border-top: 1px solid var(--color-line);
  padding-top: 12px;
}
.source-trace dl {
  display: grid;
  grid-template-columns: 5em minmax(0, 1fr);
  gap: 10px 16px;
  line-height: 1.7;
  padding: 16px;
  background: #f6f8fb;
  border-radius: 8px;
}
.source-trace dt {
  color: var(--el-text-color-secondary);
}
.source-trace dd {
  margin: 0;
  overflow-wrap: anywhere;
}
.bank {
  min-width: 0;
}
header,
.actions,
.filters {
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
.table-inset {
  padding-inline: var(--admin-card-pad);
}
.bank-sheet {
  border-radius: 8px;
  background: white;
  border: 1px solid var(--el-border-color);
  overflow: hidden;
}
.states,
.question-line {
  display: flex;
  align-items: center;
  gap: 12px;
}
.states {
  gap: 26px;
  border-bottom: 1px solid var(--color-line);
  padding: 0 var(--admin-card-pad);
  overflow: auto;
}
.bank .states .el-button {
  white-space: nowrap;
  border: 0;
  background: white;
  color: var(--el-text-color-regular);
  font: inherit;
  font-size: 14px;
  border-bottom: 3px solid transparent;
  cursor: pointer;
  margin: 0;
  height: 59px;
  border-radius: 0;
  padding: 16px 0 12px;
}
.bank .states .el-button[aria-pressed='true'] {
  color: var(--el-color-primary);
  border-color: currentColor;
  font-weight: 600;
}
.states small {
  margin-left: 7px;
  font-size: 12px;
}
.scope-tools {
  margin-left: auto;
}
.states small,
.bank h2 small {
  border-radius: 5px;
  background: #eef2f8;
  padding: 2px 6px;
  font-weight: 500;
}
.filters {
  display: grid;
  grid-template-columns:
    minmax(196px, 2fr) minmax(140px, 1.28fr) repeat(3, minmax(110px, 1fr))
    auto auto;
  gap: 12px;
  padding: 16px var(--admin-card-pad);
}
.filters .el-button {
  margin: 0;
  height: var(--admin-control);
}
.filters .el-button.is-link {
  padding-inline: 4px;
}
.filters .el-button:not(.is-link) {
  padding-inline: 14px;
  font-weight: 600;
}
.title-heading {
  display: flex;
  justify-content: space-between;
  align-items: center;
}
.question-line > div {
  min-width: 0;
}
.question-line .bank-title {
  max-width: 100%;
  font-weight: 600;
  color: var(--el-text-color-primary);
}
.q-icon {
  display: grid;
  place-items: center;
  width: 34px;
  height: 34px;
  border-radius: 7px;
  background: #e8f6f2;
  color: #087267;
  flex-shrink: 0;
}
.figure {
  background: #f2efff;
  color: #6548bd;
}
.question-line .caption {
  margin: 1px 0 0;
  font-size: 12px;
}
.bank :deep(.el-table th.el-table__cell) {
  background: #f6f8fc;
  font-weight: 500;
}
.bank :deep(.el-table td.el-table__cell) {
  padding: 10px 0;
  font-size: 13px;
}
.bank :deep(.el-dropdown) {
  margin-left: 10px;
}
.bank :deep(.el-tag) {
  border: none;
}
.review-actions {
  flex-wrap: wrap;
}
@media (max-width: 1199px) {
  .filters {
    gap: 8px;
    grid-template-columns:
      minmax(178px, 1.6fr) minmax(140px, 1.2fr) repeat(3, minmax(108px, 1fr))
      auto auto;
  }
}
@media (max-width: 959px) {
  .question-line {
    align-items: flex-start;
  }
  .states {
    gap: 20px;
  }
  .filters {
    gap: 12px;
    grid-template-columns: 1.3fr repeat(3, minmax(0, 1fr)) auto auto;
  }
  .filters .el-input {
    grid-column: 1/-1;
  }
}
@media (max-width: 620px) {
  .table-inset {
    padding-inline: 12px;
  }
  .filters {
    grid-template-columns: 1fr 1fr;
    padding: 12px;
  }
  .states {
    padding: 0 12px;
    gap: 14px;
  }
}
.filters .el-input,
.filters .el-select {
  width: 100%;
}
.caption {
  font-size: 13px;
  color: #586b81;
  margin: 4px 0;
  line-height: 1.5;
}
.bank :deep(.el-table .el-button) {
  white-space: normal;
  text-align: left;
  line-height: 1.5;
  justify-content: flex-start;
  height: auto;
  overflow-wrap: anywhere;
}
.actions .el-select {
  width: 160px;
}
.review-meta,
.review-actions {
  display: flex;
  gap: 10px;
  align-items: center;
}
.review-meta {
  color: var(--el-text-color-secondary);
  font-size: 13px;
}
.review-title {
  font-size: 21px;
  line-height: 1.45;
  margin: 7px 32px 0 0;
  overflow-wrap: anywhere;
}
.review-actions .spacer {
  flex: 1;
}
.review-actions .el-button {
  margin: 0;
}
.review-grid {
  padding-block: 6px 8px;
}
.review-grid.with-source {
  display: grid;
  grid-template-columns: minmax(0, 1fr) minmax(0, 1fr);
  gap: 26px;
}
.review-grid h3 {
  font-size: 16px;
  margin: 0 0 14px;
  color: var(--el-text-color-primary);
}
.review-grid h4 {
  font-size: 14px;
  margin: 0 0 6px;
}
.review-statement {
  font-size: 16px;
}
.review-statement,
.text {
  white-space: pre-wrap;
  overflow-wrap: anywhere;
  line-height: 1.8;
  margin: 4px 0;
}
.review-source {
  padding-left: 22px;
  border-left: 1px solid var(--el-border-color-lighter);
}
.review-notice {
  margin: 8px 0;
  padding: 12px 16px;
  background: var(--el-color-warning-light-9);
  border-left: 3px solid var(--el-color-warning);
  border-radius: 4px;
}
.review-notice .rline {
  margin-bottom: 0;
}
.review-notice strong {
  color: var(--el-text-color-primary);
}
.review-notice p,
.review-notice ul {
  margin: 4px 0 0;
  line-height: 1.65;
}
.review-notice.ready {
  background: var(--el-color-primary-light-9);
  border-left-color: var(--el-color-primary);
}
.review-notice ul {
  padding-left: 18px;
  overflow-wrap: anywhere;
}
:global(.el-dialog.bank-review-dialog) {
  display: flex;
  flex-direction: column;
  max-height: calc(100dvh - 32px);
  padding: 0;
  overflow: hidden;
}
:global(.bank-review-dialog .el-dialog__header) {
  padding: 20px 24px 8px;
}
:global(.bank-review-dialog .el-dialog__body) {
  min-height: 0;
  overflow: auto;
  overscroll-behavior: contain;
  padding: 0 24px 16px;
}
:global(.bank-review-dialog .el-dialog__footer) {
  border-top: 1px solid var(--el-border-color-lighter);
  padding: 12px 24px;
}
:deep(.review-tabs > .el-tabs__header) {
  position: sticky;
  top: 0;
  z-index: 1;
  background: var(--el-bg-color);
  margin-bottom: 16px;
}
@media (max-width: 700px) {
  .review-grid.with-source {
    grid-template-columns: minmax(0, 1fr);
    gap: 16px;
  }
  .review-source {
    border: 0;
    border-top: 1px solid var(--el-border-color-lighter);
    padding: 14px 0 0;
  }
  .review-title {
    font-size: 18px;
  }
  :global(.bank-review-dialog .el-dialog__header) {
    padding: 14px 16px 4px;
  }
  :global(.bank-review-dialog .el-dialog__body) {
    padding: 0 16px 12px;
  }
  :global(.bank-review-dialog .el-dialog__footer) {
    padding: 10px 16px;
  }
}
.error,
[role='alert'] {
  color: var(--el-color-danger);
}
.bank :deep(.el-table .caption) {
  line-height: 1.25;
  margin: 3px 0 0;
  font-size: 12px;
}
.bank :deep(.el-table .el-tag::before) {
  content: '';
  width: 6px;
  height: 6px;
  border-radius: 50%;
  background: currentColor;
  margin-right: 5px;
}
.bank :deep(.el-table .el-tag) {
  font-weight: 500;
}
.bank .filters :deep(.el-input__wrapper),
.bank .filters :deep(.el-select__wrapper) {
  min-height: var(--admin-control);
  box-shadow: 0 0 0 1px #8492a9 inset;
}
.bank .filters :deep(.is-focused),
.bank .filters :deep(.is-focus) {
  box-shadow:
    0 0 0 1px #2954da inset,
    0 0 0 2px #dae5ff;
}
@media (max-width: 620px) {
  .review-actions {
    flex-wrap: wrap;
    gap: 6px;
  }
  .review-actions .el-button {
    padding: 6px;
  }
  .review-actions .spacer {
    display: none;
  }
}

.review08 {
  display: grid;
  grid-template-columns: 1.08fr 1fr;
  line-height: 1.85;
  font-size: 15px;
  color: #192c48;
  overflow-wrap: anywhere;
}
.review08.single {
  grid-template-columns: 1fr;
}
.review08 > section,
.review08 > aside,
.answers08 {
  padding: 21px 26px;
  min-width: 0;
}
.review08 > aside {
  background: #f6f9fe;
  border-left: 1px solid #dfe7f3;
}
.rline,
.reviewq,
.material08,
.answers08 header {
  display: flex;
  gap: 12px;
  align-items: center;
}
.rline {
  justify-content: space-between;
  margin-bottom: 14px;
}
.rline h3 {
  margin: 0;
  font-size: 16px;
}
.separator {
  margin-top: 20px;
  padding-top: 20px;
  border-top: 1px solid #dbe4f1;
}
.reviewq {
  margin: 20px 0;
  align-items: flex-start;
}
.reviewq b {
  color: #2852c8;
  background: #edf3ff;
  padding: 0 8px;
  border-radius: 8px;
}
.reviewq p,
.material08 p {
  margin: 6px 0;
}
.tip08 {
  color: #385675;
  background: #f2f6ff;
  padding: 13px;
  border-radius: 8px;
  font-size: 14px;
}
.material08,
.answers08 article {
  border-radius: 10px;
  background: white;
  border: 1px solid #dae4f2;
  margin: 14px 0;
  overflow: hidden;
}
.material08 {
  padding: 12px;
  font-size: 13px;
}
.material08 img {
  width: 32%;
  max-height: 160px;
  object-fit: contain;
}
.answers08 header {
  padding: 12px 16px;
  background: #f5f8fd;
  flex-wrap: wrap;
}
.answers08 header span:last-child {
  margin-left: auto;
}
.answers08 dl {
  display: grid;
  grid-template-columns: 120px 1fr;
  padding: 6px 18px;
  gap: 14px;
  font-size: 15px;
  line-height: 1.8;
  overflow-wrap: anywhere;
}
.answers08 dt,
.answers08 small {
  color: #63748a;
}
.answers08 dd,
.answers08 p {
  margin: 0;
}
.result08 {
  color: #056c57;
  font-size: 17px;
  font-weight: 600;
}
@media (max-width: 740px) {
  .review08 {
    grid-template-columns: 100%;
  }
  .review08 > section,
  .review08 > aside,
  .answers08 {
    padding: 12px;
  }
  .answers08 dl {
    grid-template-columns: 1fr;
    gap: 5px;
  }
}
</style>
