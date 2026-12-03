<script setup lang="ts">
// 管理教材树和提取版本的草稿、生成、发布与舍弃。
import { computed, onBeforeUnmount, onMounted, ref, watch } from 'vue';
import {
  ElButton,
  ElDialog,
  ElEmpty,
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
  sectionOf,
  type BookSession,
  type BookTypes,
  type Edition,
  type Node,
} from '../../../shared/book/editions';
import OriginalPage from '../../../shared/book/OriginalPage.vue';
import BookTreeEditor from './BookTreeEditor.vue';
import TeachingTaskEditor from './TeachingTaskEditor.vue';
import TeachingReviewPanel from './TeachingReviewPanel.vue';
import { generateBookDraft } from './generation';
const props = defineProps<{
  book: string;
  courseId: string;
  bookTitle: string;
  session: BookSession;
  importId: string;
  view: 'tree' | 'extraction' | 'work';
}>();
const emit = defineEmits<{ work: [] }>();
type Info = BookTypes['EditionListItem'];
const versions = ref<Info[]>([]),
  pages = ref<BookTypes['BookPage'][]>([]),
  tree = ref<Edition>(),
  extraction = ref<Edition>();
const page = ref(''),
  node = ref(''),
  error = ref(''),
  feedback = ref(''),
  busy = ref(false),
  createOpen = ref(false),
  sourceTree = ref('');
const viewingModel = ref(false);
const reviewOpen = ref(false),
  reviewKey = ref('');
const taskEditor = ref<InstanceType<typeof TeachingTaskEditor>>();
const pendingReviews = computed(() =>
  (extraction.value?.reviews ?? []).filter((r) => !r.resolution && r.kind !== 'note'),
);
function reviewForObject(key: string) {
  const review = pendingReviews.value.find((r) => r.key === key);
  if (review) {
    reviewKey.value = review.key;
    reviewOpen.value = true;
    if (review.node_ids?.[0]) selectNode(review.node_ids[0]);
  }
}
function toggleReview(open: boolean) {
  reviewKey.value = '';
  reviewOpen.value = open;
}
watch(
  () => extraction.value?.edition_id,
  () => toggleReview(false),
  { flush: 'sync' },
);
watch(
  () => props.view,
  () => {
    viewingModel.value = false;
  },
);
const controller = new AbortController(),
  options = { session: props.session, signal: controller.signal };
const ready = (row: Info) => row.status === 'draft' || row.status === 'published';
const trees = computed(() => versions.value.filter((v) => v.kind === 'tree' && ready(v)));
const parsing = computed(() => versions.value.some((v) => v.status === 'processing'));
const stateLabels = {
  processing: '解析中',
  failed: '解析失败',
  draft: '草稿',
  published: '已发布',
  discarded: '已删除',
} as const;
const stateColors = {
  processing: 'primary',
  failed: 'danger',
  draft: 'info',
  published: 'success',
  discarded: 'info',
} as const;
const extracts = computed(() =>
  versions.value.filter(
    (v) => ready(v) && v.kind === 'extraction' && v.tree_id === tree.value?.edition_id,
  ),
);
type VersionKind = Info['kind'];
type Submission = { kind: VersionKind; source?: Info; request: string; message: string };
const submission = ref<Submission>();
const actionIssue = ref({ id: '', message: '' });
const pollIssue = ref('');
const listed = computed(() => {
  const rows = versions.value.filter((v) => v.kind === props.view);
  const pending = submission.value;
  return pending?.kind === props.view ? [pending, ...rows] : rows;
});
const title = (v: Info) => 'v' + v.number + ' · ' + (v.status === 'published' ? '已发布' : '草稿');
const treeName = (id?: string | null) => {
  const row = trees.value.find((v) => v.edition_id === id);
  return row ? '教材内容 v' + row.number : '—';
};
function selectNode(id: string) {
  node.value = id;
  const n = tree.value?.nodes.find((r) => r.node_id === id);
  if (n && !n.covered_page_ids.includes(page.value)) page.value = n.covered_page_ids[0] ?? '';
}
function read(id: string) {
  return get(editionPath, { ...options, params: { book: props.book, edition: id } });
}
// 只列出引用当前树版本的提取版，两个版本均读完后再恢复选中的内容节点。
async function pickTree(id?: string, selected?: string) {
  const next = id ? await read(id) : undefined;
  const choices = versions.value.filter(
    (v) => ready(v) && v.kind === 'extraction' && v.tree_id === id,
  );
  const target = selected ? choices.find((v) => v.edition_id === selected) : choices[0];
  if (selected && !target) throw Error('所选领域模型与教材内容版本不匹配。');
  const nextExtraction = target ? await read(target.edition_id) : undefined;
  tree.value = next;
  extraction.value = nextExtraction;
  if (!next?.nodes.some((n) => n.node_id === node.value))
    node.value = next?.nodes.find((n) => !n.parent_id)?.node_id ?? '';
  selectNode(node.value);
}
let poll: ReturnType<typeof setTimeout> | undefined;
async function loadList() {
  versions.value = await get(bookPath, {
    ...options,
    params: { book: props.book },
    query: { include_generation: true },
  });
  pollIssue.value = '';
  schedulePoll();
}
function schedulePoll() {
  clearTimeout(poll);
  if (controller.signal.aborted || !parsing.value) return;
  poll = setTimeout(async () => {
    if (busy.value) return schedulePoll();
    try {
      await loadList();
      if (props.view === 'work' && !error.value && !tree.value && trees.value[0])
        await pickTree(trees.value[0].edition_id);
    } catch (cause) {
      if (!controller.signal.aborted) {
        pollIssue.value = (cause as Error).message;
        schedulePoll();
      }
    }
  }, 2500);
}
async function refresh(preferTree?: string, preferExtract?: string) {
  await loadList();
  const model = versions.value.find(
    (v) => v.edition_id === preferExtract && v.kind === 'extraction' && ready(v),
  );
  if (preferExtract && !model) throw Error('指定的领域模型版本无法打开，请从版本列表重新选择。');
  const id = preferTree ?? model?.tree_id ?? trees.value[0]?.edition_id;
  if (id && !trees.value.some((v) => v.edition_id === id))
    throw Error('指定的教材内容版本无法打开。');
  await pickTree(id, preferExtract);
}
async function act(fn: () => Promise<void>, rowId = '') {
  if (busy.value) return;
  busy.value = true;
  error.value = '';
  actionIssue.value = { id: '', message: '' };
  feedback.value = '';
  try {
    await fn();
  } catch (e) {
    if (!controller.signal.aborted) {
      feedback.value = '';
      if (rowId) actionIssue.value = { id: rowId, message: (e as Error).message };
      else error.value = (e as Error).message;
    }
  } finally {
    busy.value = false;
  }
}
onMounted(() =>
  act(async () => {
    pages.value = await get('/api/m1/textbooks/{book}/editions/pages', {
      ...options,
      params: { book: props.book },
    });
    page.value = pages.value[0]?.page_id ?? '';
    const url = new URLSearchParams(location.search);
    await refresh(url.get('tree') ?? undefined, url.get('extraction') ?? undefined);
    const source = url.get('node');
    if (source && tree.value?.nodes.some((n) => n.node_id === source)) selectNode(source);
  }),
);
onBeforeUnmount(() => {
  controller.abort();
  clearTimeout(poll);
});
async function command(
  v: BookTypes['EditionInfo'],
  action: BookTypes['EditionCommand']['action'],
  extra: Partial<BookTypes['EditionCommand']> = {},
) {
  const result = await post(
    editionPath,
    { request_id: crypto.randomUUID(), action, revision: v.revision, reason: '', ...extra },
    { ...options, params: { book: props.book, edition: v.edition_id } },
  );
  await refresh(
    v.kind === 'tree'
      ? action === 'discard'
        ? undefined
        : result.edition_id
      : (v.tree_id ?? undefined),
    v.kind === 'extraction' && action !== 'discard' ? result.edition_id : undefined,
  );
  if (props.view === 'tree') return;
  feedback.value =
    action === 'publish' ? '版本已发布。' : action === 'discard' ? '版本已删除。' : '草稿已保存。';
}
async function confirmAction(v: Info, action: 'publish' | 'discard' | 'copy') {
  if (action === 'publish' && v.pending_review_count) return openVersion(v, true);
  const label = action === 'publish' ? '发布' : action === 'discard' ? '删除' : '复制';
  try {
    await ElMessageBox.confirm(
      label +
        '整本' +
        (v.kind === 'tree' ? '教材内容' : '领域模型') +
        ' v' +
        v.number +
        '？' +
        (action === 'publish'
          ? '发布后只能查看。'
          : action === 'copy'
            ? '将创建一份独立草稿。'
            : ''),
      label + '版本',
      {
        confirmButtonText: label,
        cancelButtonText: '取消',
        type: action === 'discard' ? 'warning' : 'info',
      },
    );
  } catch {
    return;
  }
  await act(() => command(v, action), v.edition_id);
}
async function openVersion(v: Info, review = false) {
  await act(async () => {
    await pickTree(
      v.kind === 'tree' ? v.edition_id : v.tree_id!,
      v.kind === 'extraction' ? v.edition_id : undefined,
    );
    if (v.kind === 'extraction' && v.status === 'published') viewingModel.value = true;
    else {
      toggleReview(review);
      emit('work');
    }
  }, v.edition_id);
}
async function generate() {
  const kind = props.view === 'tree' ? 'tree' : 'extraction';
  const source =
    kind === 'extraction' ? trees.value.find((v) => v.edition_id === sourceTree.value) : undefined;
  if (kind === 'extraction' && !source) return;
  const previous = submission.value;
  const request =
    previous?.kind === kind && previous.source?.edition_id === source?.edition_id
      ? previous.request
      : crypto.randomUUID();
  createOpen.value = false;
  await act(async () => {
    submission.value = { kind, source, request, message: '' };
    try {
      await generateBookDraft(
        options,
        props.importId,
        source
          ? { action: 'extract', edition_id: source.edition_id, revision: source.revision }
          : { action: 'tree' },
        source ? '从本版教材内容提炼教学任务。' : '解析整本教材内容。',
        request,
      );
      await loadList();
      submission.value = undefined;
    } catch (cause) {
      if (!controller.signal.aborted)
        submission.value = { kind, source, request, message: (cause as Error).message };
    }
  });
}
function create() {
  if (props.view === 'tree') return generate();
  sourceTree.value = trees.value.find((v) => v.status === 'published')?.edition_id ?? '';
  createOpen.value = true;
}
async function saveTree(nodes: Node[]) {
  if (tree.value) await command(tree.value, 'edit_tree', { nodes });
}
async function saveTasks(teaching: BookTypes['CapabilityModel']) {
  if (extraction.value) await command(extraction.value, 'edit_teaching', { teaching });
}
async function saveReview(extra: Partial<BookTypes['EditionCommand']>) {
  if (!extraction.value || busy.value) throw Error('请等待当前操作完成。');
  busy.value = true;
  try {
    await command(extraction.value, 'review_teaching', extra);
    feedback.value = '';
  } finally {
    busy.value = false;
  }
}
</script>
<template>
  <section class="editions">
    <p v-if="error && view === 'work'" role="alert" class="problem">{{ error }}</p>
    <p v-if="feedback && view === 'work'" role="status">{{ feedback }}</p>
    <section
      v-if="view === 'extraction' && viewingModel && extraction && tree"
      class="version-list"
    >
      <ElButton link type="primary" @click="viewingModel = false">‹ 返回领域模型列表</ElButton>
      <h2>领域模型 v{{ extraction.number }}</h2>
      <p>已发布 · 来源：教材内容 v{{ tree.number }}</p>
      <TeachingTaskEditor
        :key="extraction.edition_id"
        :course-id="courseId"
        :session="session"
        :edition="extraction"
        :tree="tree"
        @source="
          (id: string) => {
            selectNode(id);
            emit('work');
          }
        "
      />
    </section>
    <section v-else-if="view !== 'work'" class="version-list">
      <header>
        <div>
          <h2>{{ view === 'tree' ? '教材内容版本' : '领域模型版本' }}</h2>
          <p v-if="view === 'extraction'">
            从已发布教材内容生成教学任务，整本发布后可用于评估和目标。
          </p>
        </div>
        <ElButton
          type="primary"
          :disabled="
            busy ||
            parsing ||
            !pages.length ||
            (view === 'extraction' && !trees.some((v) => v.status === 'published'))
          "
          @click="create"
          >{{ view === 'tree' ? '创建教材内容' : '生成模型草稿' }}</ElButton
        >
      </header>
      <ElTable
        :data="listed"
        :row-key="
          (row: { edition_id?: string; request?: string }) => row.edition_id ?? row.request ?? ''
        "
        class="edition-versions"
        :empty-text="
          error || (view === 'tree' && !pages.length ? '请先导入教材原件。' : '暂无版本')
        "
      >
        <ElTableColumn label="名称与版本" width="230">
          <template #default="{ row }">
            <ElButton
              v-if="row.edition_id && ready(row as Info)"
              link
              type="primary"
              :disabled="busy"
              @click="openVersion(row as Info)"
              >{{ bookTitle }} · v{{ row.number }}</ElButton
            >
            <span v-else
              >{{ bookTitle }}{{ row.number ? ' · v' + row.number : ' · 创建请求' }}</span
            >
          </template>
        </ElTableColumn>
        <ElTableColumn v-if="view === 'tree'" label="原件" width="92">
          <template #default="{ row }">{{
            row.edition_id ? row.source_count + ' 份' : '—'
          }}</template>
        </ElTableColumn>
        <ElTableColumn v-else label="来源教材内容" width="136">
          <template #default="{ row }">{{
            treeName(row.tree_id ?? row.source?.edition_id)
          }}</template>
        </ElTableColumn>
        <ElTableColumn label="状态" min-width="220">
          <template #default="{ row }">
            <template v-if="row.edition_id">
              <ElTag :type="stateColors[(row as Info).status]">{{
                view === 'extraction' && row.status === 'processing'
                  ? '生成中'
                  : view === 'extraction' && row.status === 'failed'
                    ? '生成失败'
                    : stateLabels[(row as Info).status]
              }}</ElTag>
              <div v-if="row.failure_reason" class="version-issue">{{ row.failure_reason }}</div>
              <div v-if="row.status === 'draft' && row.pending_review_count" class="version-issue">
                发布前还有 {{ row.pending_review_count }} 项需要核对
              </div>
              <div v-if="actionIssue.id === row.edition_id" role="alert" class="version-issue">
                {{ actionIssue.message }}
              </div>
              <div v-if="row.status === 'processing' && pollIssue" class="version-issue">
                状态更新暂中断，正在重连。{{ pollIssue }}
              </div>
            </template>
            <template v-else>
              <ElTag :type="row.message ? 'warning' : 'info'">{{
                row.message ? '提交待核对' : '正在提交'
              }}</ElTag>
              <div v-if="row.message" role="alert" class="version-issue">{{ row.message }}</div>
            </template>
          </template>
        </ElTableColumn>
        <ElTableColumn label="创建时间" width="164">
          <template #default="{ row }">{{
            row.created_at
              ? new Date(row.created_at).toLocaleString('zh-CN', {
                  hour12: false,
                  year: 'numeric',
                  month: '2-digit',
                  day: '2-digit',
                  hour: '2-digit',
                  minute: '2-digit',
                })
              : '—'
          }}</template>
        </ElTableColumn>
        <ElTableColumn label="操作" width="128">
          <template #default="{ row }">
            <ElButton
              v-if="!row.edition_id && row.message"
              link
              type="primary"
              :disabled="busy"
              @click="
                sourceTree = row.source?.edition_id ?? '';
                generate();
              "
              >重试请求</ElButton
            >
            <template v-if="row.edition_id && row.status !== 'processing'">
              <ElButton
                v-if="row.status === 'draft'"
                link
                type="primary"
                :disabled="busy"
                @click="confirmAction(row as Info, 'publish')"
                >{{ row.pending_review_count ? '去核对' : '发布' }}</ElButton
              >
              <ElButton
                v-if="row.status === 'published'"
                link
                :disabled="busy"
                @click="confirmAction(row as Info, 'copy')"
                >复制</ElButton
              >
              <ElButton
                link
                type="danger"
                :disabled="busy"
                @click="confirmAction(row as Info, 'discard')"
                >删除</ElButton
              >
            </template>
          </template>
        </ElTableColumn>
      </ElTable>
    </section>
    <div v-else class="book-columns">
      <section>
        <h3>教材原页</h3>
        <OriginalPage
          v-model="page"
          :pages="tree?.pages ?? pages"
          :session="session"
          :url="'/api/m1/textbooks/' + book + '/editions/pages'"
        />
      </section>
      <section>
        <h3>教材内容</h3>
        <ElSelect
          v-if="trees.length"
          aria-label="教材内容版本"
          :model-value="tree?.edition_id"
          :disabled="busy"
          @change="(id: string) => act(() => pickTree(id))"
          ><ElOption v-for="v in trees" :key="v.edition_id" :label="title(v)" :value="v.edition_id"
        /></ElSelect>
        <BookTreeEditor
          v-if="tree"
          :edition="tree"
          :selected="node"
          :save="saveTree"
          :busy="busy"
          @select="selectNode"
        /><ElEmpty v-else description="尚无教材内容" :image-size="60" />
      </section>
      <section>
        <div class="model-heading">
          <h3>领域模型</h3>
          <ElButton
            v-if="extraction?.reviews?.length"
            size="small"
            :type="pendingReviews.length ? 'warning' : undefined"
            plain
            @click="toggleReview(!reviewOpen)"
          >
            {{
              reviewOpen
                ? '返回模型'
                : pendingReviews.length
                  ? '待核对 ' + pendingReviews.length + ' 项'
                  : '核对记录'
            }}
          </ElButton>
        </div>
        <ElSelect
          v-if="extracts.length"
          aria-label="领域模型版本"
          :model-value="extraction?.edition_id"
          :disabled="busy"
          @change="
            (id: string) =>
              act(async () => {
                extraction = await read(id);
              })
          "
          ><ElOption
            v-for="v in extracts"
            :key="v.edition_id"
            :label="title(v)"
            :value="v.edition_id"
        /></ElSelect>
        <template v-if="tree && extraction">
          <TeachingReviewPanel
            v-if="reviewOpen"
            :edition="extraction"
            :tree="tree"
            :selected="reviewKey"
            :busy="busy"
            :save="saveReview"
            @close="toggleReview(false)"
            @select="reviewKey = $event"
            @source="selectNode"
            @edit="taskEditor?.show($event)"
          />
          <TeachingTaskEditor
            ref="taskEditor"
            :key="extraction.edition_id"
            :course-id="courseId"
            :session="session"
            :edition="extraction"
            :tree="tree"
            :save="saveTasks"
            :list-hidden="reviewOpen"
            show-reviews
            :chapter="sectionOf(tree.nodes, node)"
            @review="reviewForObject"
            @source="selectNode"
          />
        </template>
        <ElEmpty
          v-else
          :description="
            tree?.status === 'draft'
              ? '发布这版教材内容后可创建领域模型'
              : '本版教材内容暂无领域模型'
          "
          :image-size="60"
        />
      </section>
    </div>
    <ElDialog
      v-model="createOpen"
      :title="view === 'tree' ? '创建教材内容' : '生成模型草稿'"
      width="min(470px,92vw)"
      ><p>
        {{
          view === 'tree'
            ? '将重新解析整本原件并保存为新草稿。'
            : '请选择此次提炼依据的已发布教材内容。'
        }}
      </p>
      <ElSelect v-if="view === 'extraction'" v-model="sourceTree" aria-label="依据的教材内容"
        ><ElOption
          v-for="v in trees.filter((r) => r.status === 'published')"
          :key="v.edition_id"
          :label="title(v)"
          :value="v.edition_id"
      /></ElSelect>
      <template #footer
        ><ElButton @click="createOpen = false">取消</ElButton
        ><ElButton type="primary" :disabled="busy" @click="generate">开始生成</ElButton></template
      ></ElDialog
    >
  </section>
</template>
<style scoped>
.editions {
  margin-top: 18px;
}
.model-heading {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 8px;
  margin-bottom: 12px;
}
.book-columns .model-heading h3 {
  margin: 0;
}
.version-list,
.book-columns > section {
  background: var(--el-bg-color);
  border: 1px solid var(--el-border-color-light);
  border-radius: 6px;
  padding: 18px;
  min-width: 0;
}
.version-list header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 16px;
  margin-bottom: 15px;
}
.version-list h2,
.book-columns h3 {
  margin: 0;
  font-size: 16px;
}
.version-list header p {
  color: var(--el-text-color-secondary);
  margin: 5px 0 0;
  font-size: 13px;
}
.version-issue {
  white-space: normal;
  overflow-wrap: anywhere;
  margin-top: 4px;
  color: var(--el-text-color-secondary);
  line-height: 1.5;
}
.book-columns {
  display: grid;
  grid-template-columns: minmax(0, 1.05fr) minmax(0, 1fr) minmax(0, 1fr);
  gap: 12px;
}
.book-columns > section {
  min-height: 340px;
}
.book-columns h3 {
  margin-bottom: 14px;
}
.book-columns .el-select {
  margin-bottom: 10px;
}
.problem {
  color: var(--el-color-danger);
}
@media (max-width: 1000px) {
  .book-columns {
    grid-template-columns: repeat(3, minmax(235px, 1fr));
    overflow-x: auto;
  }
}
</style>
