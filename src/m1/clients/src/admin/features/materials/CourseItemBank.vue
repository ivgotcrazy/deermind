<script setup lang="ts">
// 题库目录区分最新修订和实际供选版。修订与审核使用打开题目时的版本。
import { computed, onBeforeUnmount, ref, watch } from 'vue';
import {
  ElButton,
  ElInput,
  ElPagination,
  ElDialog,
  ElMessage,
  ElMessageBox,
  ElOption,
  ElSelect,
  ElTable,
  ElTableColumn,
  ElTabs,
  ElTabPane,
  ElTag,
  vLoading,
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
import BankSourceClips from './BankSourceClips.vue';
import BankText from './BankText.vue';
import BankPreview from './BankPreview.vue';
import { assessmentGap, approvalGap, imageStatus, hasQuestionClip } from './modelEditing';

type Item = BookTypes['BankItemView'];
type Content = Item['content'];
type Command = BookTypes['BankCommand'];
const props = defineProps<{ courseId: string; bookId?: string | null; session: BookSession }>();
const listPath = '/api/m1/courses/{course_id}/items';
const rowPath = '/api/m1/courses/{course_id}/items/{item_id}';
const cmdPath = '/api/m1/courses/{course_id}/items/commands';
const statusName = { draft: '待核验', approved: '已核验', retired: '已停用' };
const originName = { manual: '人工编写', textbook: '教材原题', generated: '系统生成' };
const solutionName = { teacher: '教师编写', textbook: '教材原解', system: '系统补充' };
const commandResult = {
  create: '题目已保存，等待核验。',
  revise: '新版本已保存，等待核验。',
  approve: '核验通过，后续学习活动可选用此题。',
  retire: '题目已停用。',
};
const rows = ref<Item[]>([]),
  selected = ref<Item>(),
  head = ref<Item>();
const detailOpen = ref(false);
const detailTab = ref('overview');
let opener: HTMLElement | null = null;
const blocksApproval = computed(() => (selected.value ? approvalGap(selected.value.content) : ''));
const sourceFilter = ref<string[]>([]);
const sourceTree = ref('');
const origin = ref<Content['source']['kind']>(),
  status = ref<Item['status']>();
const datum = ref<Content>(),
  editing = ref<Item>();
const busy = ref(false),
  error = ref(''),
  loading = ref(false);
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
const isSelected = computed(
  () => !!selected.value && selected.value.version === selected.value.selected_version,
);
const newest = computed(() => selected.value?.version === head.value?.version);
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
    text: [chapters.value.find((o) => o.key === section)?.title, ...pages]
      .filter(Boolean)
      .join(' · '),
  };
}
const state = (i: Item) =>
  i.status === 'retired' ? 'retired' : i.version === i.selected_version ? 'approved' : 'draft';
const filtered = computed(() =>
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
      (status.value && state(i) !== status.value) ||
      (origin.value && c.source.kind !== origin.value) ||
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
        gap: c.missing_materials?.length
          ? '材料待补齐'
          : c.units?.every((unit) => imageStatus(c, unit.key) !== 'text')
            ? c.units.some((unit) => imageStatus(c, unit.key) === 'unverified')
              ? '原图用途待确认'
              : '学生题卡缺少图表'
            : approvalGap(c)
              ? '缺少判定依据'
              : '',
      },
    ];
  }),
);
function reset() {
  search.value = '';
  chapter.value = '';
  origin.value = undefined;
  status.value = undefined;
  sourceFilter.value = [];
  sourceTree.value = '';
}
watch([search, chapter, origin, status], () => (page.value = 1));
watch(
  filtered,
  (list) => (page.value = Math.min(page.value, Math.max(1, Math.ceil(list.length / 50)))),
);
async function load() {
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
  () => [props.courseId, props.bookId, props.session.session_id],
  () => {
    controller.abort();
    controller = new AbortController();
    reading++;
    browsing++;
    rows.value = [];
    detailOpen.value = false;
    opener = null;
    selected.value = undefined;
    head.value = undefined;
    closeEdit();
    originalOpen.value = false;
    status.value = undefined;
    origin.value = undefined;
    reset();
    trees.value = [];
    page.value = 1;
    void run(async () => {
      const active = controller.signal;
      await Promise.all([load(), loadTrees()]);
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
  browsing++;
  if (!detailOpen.value) {
    detailTab.value = 'overview';
    error.value = '';
    if (!opener && document.activeElement instanceof HTMLElement) opener = document.activeElement;
  }
  head.value = row;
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
  browsing++;
  opener?.focus({ preventScroll: true });
  opener = null;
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
    if (head.value)
      head.value = {
        ...head.value,
        revision: loaded.revision,
        status: loaded.status,
        selected_version: loaded.selected_version,
      };
  }
}
function edit(content?: Content, row?: Item) {
  error.value = '';
  editing.value = row;
  datum.value = content ?? {
    title: '',
    statement: '',
    source: { kind: 'manual' },
    units: [{ key: 'whole', prompt: '', answer_basis: null }],
    solutions: [],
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
  const note = action === 'retire' ? '停用课程题目' : '核验通过题目 v' + item.version;
  await ElMessageBox.confirm(
    action === 'retire'
      ? '停用后，新活动将无法选用这道题。历史作答仍可回看。'
      : '通过核验后，后续学习活动可按任务要求选用 v' + item.version + '。',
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
</script>
<template>
  <section class="bank">
    <header>
      <h2>课程题库</h2>
      <div class="actions">
        <ElButton type="primary" :disabled="busy" @click="edit()">手工录题</ElButton>
      </div>
    </header>
    <p v-if="error && !detailOpen && !datum" class="error" role="alert">
      {{ error }}
    </p>
    <div class="filters">
      <ElInput
        v-model="search"
        clearable
        placeholder="搜索题名或题干"
        aria-label="搜索题名或题干"
      />
      <ElSelect v-model="chapter" clearable filterable placeholder="全部章节" aria-label="教材章节"
        ><ElOption
          v-for="c in chapters"
          :key="c.key"
          :label="c.title + (trees.length > 1 ? ' · v' + c.version : '')"
          :value="c.key"
      /></ElSelect>
      <ElSelect v-model="status" clearable placeholder="全部状态" aria-label="题目状态"
        ><ElOption v-for="(label, key) in statusName" :key="key" :label="label" :value="key"
      /></ElSelect>
      <ElSelect v-model="origin" clearable placeholder="全部来源" aria-label="题目来源"
        ><ElOption v-for="(label, key) in originName" :key="key" :label="label" :value="key"
      /></ElSelect>
      <ElButton link type="primary" @click="reset">重置</ElButton>
    </div>
    <p class="caption">
      {{ loading ? '正在读取课程题库…' : '共 ' + filtered.length + ' 题' }}
      <template v-if="sourceTree">
        · 已按教材出处筛选
        <ElButton link type="primary" @click="reset">查看全课程题目</ElButton></template
      >
    </p>
    <ElTable
      v-loading="loading"
      :data="filtered.slice((page - 1) * 50, page * 50)"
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
      <ElTableColumn label="题目" min-width="240"
        ><template #default="{ row }">
          <ElButton
            link
            type="primary"
            aria-haspopup="dialog"
            @click.stop="openRow(row as Item, $event)"
            >{{ row.content.title }}</ElButton
          >
          <div class="caption">
            {{ originName[(row as Item).content.source.kind] }} {{ row.loc.text }} ·
            {{ row.content.units.length }} 问
          </div>
        </template></ElTableColumn
      >
      <ElTableColumn label="版本" width="120">
        <template #default="{ row }"
          >v{{ row.version }}
          <div v-if="row.selected_version && row.version !== row.selected_version" class="caption">
            供选 v{{ row.selected_version }}
          </div>
        </template>
      </ElTableColumn>
      <ElTableColumn label="状态" min-width="145">
        <template #default="{ row }">
          <ElTag
            effect="light"
            size="small"
            :type="
              state(row as Item) === 'draft'
                ? 'warning'
                : state(row as Item) === 'approved'
                  ? 'success'
                  : 'info'
            "
            >{{ statusName[state(row as Item)] }}</ElTag
          >
          <div v-if="state(row as Item) === 'draft' && row.gap" class="caption">{{ row.gap }}</div>
        </template>
      </ElTableColumn>
      <ElTableColumn label="操作" width="88" fixed="right">
        <template #default="{ row }">
          <ElButton
            link
            type="primary"
            aria-haspopup="dialog"
            @click.stop="openRow(row as Item, $event)"
            >{{ state(row as Item) === 'draft' ? '核验' : '查看' }}</ElButton
          >
        </template>
      </ElTableColumn>
    </ElTable>
    <ElPagination
      v-if="filtered.length > 50"
      v-model:current-page="page"
      :page-size="50"
      :total="filtered.length"
      layout="prev,pager,next"
    />
    <ElDialog
      v-if="!datum"
      v-model="detailOpen"
      append-to-body
      destroy-on-close
      align-center
      class="bank-review-dialog"
      width="min(980px, calc(100vw - 24px))"
      :title="selected?.content.title"
      @closed="leaveDetail"
    >
      <template v-if="selected && head" #header="{ titleId }">
        <div class="review-meta">
          <ElTag
            size="small"
            effect="plain"
            :type="
              isSelected ? 'success' : newest && selected.status !== 'retired' ? 'warning' : 'info'
            "
            >{{
              isSelected
                ? '已核验'
                : !newest
                  ? '历史版本'
                  : selected.status === 'retired'
                    ? '已停用'
                    : '待核验'
            }}</ElTag
          >
          <span>{{ originName[selected.content.source.kind] }}</span>
          <span v-if="head.version === 1">v{{ selected.version }}</span>
          <ElSelect
            v-else
            size="small"
            :model-value="selected.version"
            aria-label="查看题目修订"
            @change="(v: number) => run(() => showVersion(v))"
          >
            <ElOption
              v-for="v in head.version"
              :key="v"
              :value="v"
              :label="'v' + v + (v === head.selected_version ? ' · 供选中' : '')"
            />
          </ElSelect>
        </div>
        <p
          v-if="head.selected_version && head.selected_version !== selected.version"
          class="caption"
        >
          当前供选 v{{ head.selected_version }} · 最新修订 v{{ head.version }}
        </p>
        <h2 :id="titleId" class="review-title">{{ selected.content.title }}</h2>
      </template>
      <template v-if="selected && head">
        <p v-if="error && !datum" role="alert">{{ error }}</p>
        <ElTabs v-model="detailTab" class="review-tabs">
          <ElTabPane name="overview" label="核验内容">
            <section
              v-if="newest && !isSelected && (selected.status !== 'retired' || blocksApproval)"
              class="review-notice"
            >
              <strong>{{ blocksApproval ? '核验前需要补充' : '待人工核验' }}</strong>
              <p>
                {{
                  blocksApproval ||
                  '请对照学生题卡、作答要求和判定依据。通过核验后，后续活动可选用本题。'
                }}
              </p>
              <ul v-if="selected.content.missing_materials?.length">
                <li v-for="gap in selected.content.missing_materials" :key="gap">{{ gap }}</li>
              </ul>
            </section>
            <p
              v-if="
                selected.content.source.kind === 'generated' &&
                newest &&
                !isSelected &&
                selected.status === 'draft'
              "
              class="caption"
            >
              本题已用于生成时的学习活动，等待核验期间不会再次供题。
            </p>
            <div
              class="review-grid"
              :class="{ 'with-source': selected.content.source.kind === 'textbook' && bookId }"
            >
              <section class="review-question">
                <h3>题面与作答要求</h3>
                <p class="caption">{{ locationOf(selected.content).text }}</p>
                <p class="review-statement"><BankText :text="selected.content.statement" /></p>
                <template v-for="(u, i) in selected.content.units" :key="u.key"
                  ><section class="review-unit">
                    <h4>
                      {{
                        (selected.content.units?.length ?? 0) > 1 ? '小问 ' + (i + 1) : '整题作答'
                      }}
                    </h4>
                    <p v-if="u.prompt"><BankText :text="u.prompt" /></p>
                    <p v-if="hasQuestionClip(selected.content, u.key)">
                      <strong>教材原图</strong>&emsp;{{
                        imageStatus(selected.content, u.key) === 'required'
                          ? '作答需要原图'
                          : u.requires_source_image === false
                            ? '仅供对照原文'
                            : '用途待确认'
                      }}
                    </p>
                    <p>
                      <strong>判定依据</strong>&emsp;{{ u.answer_basis || '未填写，不能用于评价' }}
                    </p>
                    <p class="caption">
                      {{
                        assessmentGap(selected, u.key) ||
                        '已具备判分条件，评价还需完整覆盖任务要求。'
                      }}
                    </p>
                  </section>
                </template>
                <section v-if="selected.content.solutions?.length" class="review-unit">
                  <h4>题内解法</h4>
                  <div v-for="(s, i) in selected.content.solutions" :key="i">
                    <ElTag>{{ solutionName[s.origin] }}</ElTag>
                    <p class="text"><BankText :text="s.content" /></p>
                  </div>
                </section>
              </section>
              <aside
                v-if="selected.content.source.kind === 'textbook' && bookId"
                class="review-source"
              >
                <h3>教材原文对照</h3>
                <BankSourceClips
                  v-if="
                    bookId &&
                    selected.content.source.kind === 'textbook' &&
                    selected.content.source.clips?.length
                  "
                  :source="selected.content.source"
                  :units="selected.content.units ?? []"
                  :solutions="selected.content.solutions ?? []"
                  :book="bookId"
                  :session="session"
                  @page="(id) => run(() => original(selected!.content, id))"
                />

                <ElButton v-else link type="primary" @click="run(() => original(selected!.content))"
                  >查看教材原页</ElButton
                >
              </aside>
            </div>
          </ElTabPane>
          <ElTabPane label="学生题卡预览" name="preview"
            ><BankPreview :content="selected.content"
          /></ElTabPane>
          <ElTabPane v-if="head.version > 1" label="版本对照" name="history">
            <p>
              当前供选版 {{ head.selected_version ? 'v' + head.selected_version : '无' }} · 最新版
              v{{ head.version }}。通过上方版本选择器切换要对照的历史版本。
            </p>
            <p v-if="newest">请先在上方选择历史版本。</p>
            <template v-else
              ><section v-for="v in [selected, head]" :key="v.version" class="review-unit">
                <h3>v{{ v.version }} {{ v.content.title }}</h3>
                <p>{{ v.content.statement }}</p>
                <p v-for="(u, i) in v.content.units" :key="u.key">
                  第 {{ i + 1 }} 问 {{ u.prompt }} 判定依据 {{ u.answer_basis || '未填写' }}
                </p>
                <p v-for="(s, i) in v.content.solutions" :key="i">
                  解法 {{ i + 1 }} {{ s.content }}
                </p>
                <p>{{ v.content.missing_materials?.join('、') }}</p>
              </section></template
            ></ElTabPane
          >
        </ElTabs>
      </template>
      <template v-if="selected && head" #footer>
        <div class="review-actions">
          <ElButton
            v-if="head.status !== 'retired' && newest"
            link
            type="danger"
            :disabled="busy"
            @click="run(() => change('retire'))"
            >停用</ElButton
          >
          <span class="spacer"></span>
          <ElButton
            v-if="newest"
            :type="blocksApproval && !isSelected ? 'primary' : undefined"
            :disabled="busy"
            @click="edit(selected.content, head)"
            >修订题目</ElButton
          >
          <ElButton
            v-if="newest && (!isSelected || selected.status === 'retired')"
            :type="!blocksApproval ? 'primary' : undefined"
            :disabled="busy || !!blocksApproval"
            @click="run(() => change('approve'))"
            >{{ selected.status === 'retired' ? '重新核验启用' : '通过核验' }}</ElButton
          >
          <ElButton v-if="!newest" @click="detailOpen = false">关闭</ElButton>
        </div>
      </template>
    </ElDialog>
    <BankItemEditor
      v-if="datum"
      :content="datum"
      :book="bookId"
      :session="session"
      :revising="!!editing"
      :busy="busy"
      :error="error"
      :title="editing ? '修订题目' : '手工录题'"
      @page="(id) => run(() => original(datum!, id))"
      @close="closeEdit"
      @save="save"
    />
    <ElDialog v-model="originalOpen" append-to-body title="教材原页"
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
.filters {
  display: grid;
  grid-template-columns: minmax(165px, 1.5fr) repeat(3, minmax(100px, 1fr)) auto;
  margin: 14px 0;
  background: var(--el-bg-color);
  padding: 14px;
  border: 1px solid var(--el-border-color-lighter);
  border-radius: 6px;
}
.filters .el-button {
  justify-self: start;
}
@media (max-width: 960px) {
  .filters {
    grid-template-columns: repeat(2, minmax(0, 1fr));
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
.review-meta .el-select {
  width: 130px;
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
.review-unit {
  line-height: 1.8;
}
.review-unit .caption {
  color: #586b81;
}
.review-statement,
.review-unit p,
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
  margin: 0 0 18px;
  padding: 12px 16px;
  background: var(--el-color-warning-light-9);
  border-left: 3px solid var(--el-color-warning);
  border-radius: 4px;
}
.review-notice strong {
  color: var(--el-text-color-primary);
}
.review-notice p,
.review-notice ul {
  margin: 4px 0 0;
  line-height: 1.65;
}
.review-unit {
  margin-top: 16px;
  border-top: 1px solid var(--el-border-color-lighter);
  padding-top: 12px;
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
</style>
