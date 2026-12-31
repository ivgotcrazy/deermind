<script setup lang="ts">
// 管理教材树和提取版本的草稿、生成、发布与舍弃。
import { useMediaQuery } from '@vueuse/core';
import { catalogTime } from '../domain/catalogDisplay';
import AnchorPanel from './AnchorPanel.vue';
import PagedTable from '../PagedTable.vue';
import { computed, nextTick, onBeforeUnmount, onMounted, ref, watch } from 'vue';
import {
  ElButton,
  ElDialog,
  ElEmpty,
  ElMessageBox,
  ElOption,
  ElSelect,
  ElTableColumn,
  ElTag,
} from 'element-plus';
import { get, post } from '../../../shared/api/http';
import {
  bookPath,
  editionPath,
  type BookSession,
  type BookTypes,
  type Edition,
  type Node,
} from '../../../shared/book/editions';
import OriginalPage from '../../../shared/book/OriginalPage.vue';
import BookTreeEditor from './BookTreeEditor.vue';
import ClipReference from './ClipReference.vue';
import ClipLegend from './ClipLegend.vue';
import { referenceClip, sourceClip, checkAnchor, pendingCheck } from './bookOutline';
import TeachingTaskEditor from './TeachingTaskEditor.vue';
import { generateBookDraft } from './generation';
const props = defineProps<{
  book: string;
  bookTitle: string;
  session: BookSession;
  importId: string;
  view: 'tree' | 'extraction' | 'work' | 'model';
}>();
const emit = defineEmits<{ published: []; work: ['work' | 'model' | 'extraction'] }>();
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
const focused = ref(false);
const anchorEdition = ref<Edition>();
const anchorRow = computed(() =>
  versions.value.find((row) => row.edition_id === anchorEdition.value?.edition_id),
);
async function showAnchors(id: string) {
  const view = props.view;
  const item = await get(editionPath, {
    ...options,
    params: { book: props.book, edition: id },
  });
  if (view === props.view) anchorEdition.value = item;
}
const original = ref<Edition>();
async function toggleOriginal() {
  const current = extraction.value;
  if (!current || original.value) {
    original.value = undefined;
    return;
  }
  original.value = await get(editionPath, {
    ...options,
    params: { book: props.book, edition: current.edition_id },
    query: { original: true },
  });
}
const zoom = ref(100);
const modelVersions = computed(() =>
  versions.value.filter((v) => v.kind === 'extraction' && ready(v)),
);
function chooseModel(id: string) {
  const next = modelVersions.value.find((v) => v.edition_id === id);
  if (next?.tree_id) return act(() => pickTree(next.tree_id!, id));
}
const taskEditor = ref<InstanceType<typeof TeachingTaskEditor>>();
const treeEditor = ref<InstanceType<typeof BookTreeEditor>>();
type SourceCheck = BookTypes['SourceCheck'];
const activeCheckKey = ref('');
const locatedCheck = computed(() =>
  tree.value?.source_checks?.find((c) => c.key === activeCheckKey.value),
);
const pendingChecks = computed(() => (tree.value?.source_checks ?? []).filter(pendingCheck));
const compact = useMediaQuery('(max-width: 1199px)');
const narrow = useMediaQuery('(max-width: 959px)');
const showPaper = ref(false);

// 触屏重画后紧接着轻触，浏览器可能只派发指针事件。滑出按钮时不切换。
function touchPanel(event: PointerEvent, paper: boolean) {
  if (event.pointerType !== 'touch' || !event.isPrimary) return;
  const button = event.currentTarget as HTMLElement;
  if (button.contains(document.elementFromPoint(event.clientX, event.clientY))) {
    showPaper.value = paper;
  }
}
const cropHost = ref<HTMLElement>();
const cropping = computed(() => !!treeEditor.value?.cropping);
watch(cropping, (adjusting) => {
  showPaper.value = adjusting && narrow.value;
});
function nextCheck() {
  const list = pendingChecks.value;
  const next = list[(list.findIndex((c) => c.key === activeCheckKey.value) + 1) % list.length];
  if (next) locateCheck(next);
}
const originalPage = ref<InstanceType<typeof OriginalPage>>();
function locateCheck(check: SourceCheck) {
  showPaper.value = false;
  const target = checkAnchor(tree.value?.nodes ?? [], check);
  if (target) node.value = target.node_id;
  page.value = check.page_id;
  activeCheckKey.value = check.key;
  void nextTick(() => originalPage.value?.reveal());
  return target;
}
function compareOriginal(check: SourceCheck) {
  locateCheck(check);
  showPaper.value = true;
}
function correctCheck(check: SourceCheck) {
  const target = locateCheck(check);
  if (target)
    treeEditor.value?.start(
      check.node_id === target.node_id ? 'edit' : 'add',
      target.node_id,
      check.page_id,
      check.key,
    );
}
function decideCheck(check: SourceCheck, decision: 'kept' | 'reopen') {
  const edition = tree.value;
  if (edition) void act(() => command(edition, 'review_tree', { review_key: check.key, decision }));
}
const referenceBox = computed(() => {
  const clip = referenceClip(locatedCheck.value);
  return clip?.page_id === page.value ? clip.box : undefined;
});
const pageHighlight = computed(() => {
  if (locatedCheck.value && locatedCheck.value.node_id !== node.value) return;
  const selected = tree.value?.nodes.find((n) => n.node_id === node.value);
  const clip = selected && sourceClip(selected);
  return clip?.page_id === page.value ? clip.box : undefined;
});
watch([zoom, focused, referenceBox, pageHighlight], () => originalPage.value?.reveal(), {
  flush: 'post',
});
watch(
  () => props.view,
  () => {
    focused.value = false;
    anchorEdition.value = undefined;
    if (props.view === 'model' && !extraction.value && modelVersions.value[0])
      void chooseModel(modelVersions.value[0].edition_id);
    if (props.view === 'work' && !activeCheckKey.value && pendingChecks.value.length) nextCheck();
  },
);
const controller = new AbortController(),
  options = { session: props.session, signal: controller.signal };
function createGoal(edition: string) {
  location.hash = 'targets?' + new URLSearchParams({ book: props.book, edition }).toString();
}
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
type VersionKind = Info['kind'];
type Submission = { kind: VersionKind; source?: Info; request: string; message: string };
const submission = ref<Submission>();
const actionIssue = ref({ id: '', message: '' });
const pollIssue = ref('');
const failureId = ref(new URLSearchParams(location.search).get('failed'));
watch(
  () => props.view,
  () => {
    failureId.value = null;
  },
);
const listed = computed(() => {
  const rows = versions.value.filter(
    (v) => v.kind === props.view && (!failureId.value || failureId.value === v.edition_id),
  );
  const pending = submission.value;
  return pending?.kind === props.view ? [pending, ...rows] : rows;
});
const title = (v: Info) => 'v' + v.number + ' · ' + (v.status === 'published' ? '已发布' : '草稿');
const treeName = (id?: string | null) => {
  const row = trees.value.find((v) => v.edition_id === id);
  return row ? '教材内容 v' + row.number : '—';
};
function selectNode(id: string) {
  activeCheckKey.value = '';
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
  const previousCheck = tree.value?.edition_id === id ? activeCheckKey.value : undefined;
  tree.value = next;
  original.value = undefined;
  extraction.value = nextExtraction;
  if (!next?.nodes.some((n) => n.node_id === node.value))
    node.value = next?.nodes.find((n) => !n.parent_id)?.node_id ?? '';
  const kept = previousCheck && next?.source_checks?.find((c) => c.key === previousCheck);
  if (
    previousCheck === undefined &&
    next?.status === 'draft' &&
    pendingChecks.value[0] &&
    props.view === 'work'
  )
    locateCheck(pendingChecks.value[0]);
  else if (kept) locateCheck(kept);
  else selectNode(node.value);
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
    if (props.view === 'model' && !extraction.value && modelVersions.value[0]) {
      const first = modelVersions.value[0];
      await pickTree(first.tree_id!, first.edition_id);
    }
    if (url.get('pending') === 'anchors' && extraction.value)
      await showAnchors(extraction.value.edition_id);
    if (url.get('pending') === 'tree' && !pendingChecks.value.length)
      feedback.value = '这一版的教材核对事项已处理。';
    const source = url.get('node');
    if (source && tree.value?.nodes.some((n) => n.node_id === source)) selectNode(source);
    else if (
      !activeCheckKey.value &&
      url.has('tree') &&
      !url.has('extraction') &&
      tree.value?.status === 'draft'
    )
      nextCheck();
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
  if (action === 'retry_extraction') {
    await loadList();
    feedback.value = '已从原执行继续提炼。';
    return;
  }
  await refresh(
    v.kind === 'tree'
      ? action === 'discard'
        ? undefined
        : result.edition_id
      : (v.tree_id ?? undefined),
    v.kind === 'extraction' && action !== 'discard' ? result.edition_id : undefined,
  );
  if (action === 'publish' && v.kind === 'tree') emit('published');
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
async function openVersion(
  v: Info,
  review = v.kind === 'tree' && v.status === 'draft' && !!v.pending_review_count,
) {
  await act(async () => {
    await pickTree(
      v.kind === 'tree' ? v.edition_id : v.tree_id!,
      v.kind === 'extraction' ? v.edition_id : undefined,
    );
    if (v.kind === 'tree' && review && pendingChecks.value[0]) locateCheck(pendingChecks.value[0]);
    anchorEdition.value = undefined;
    emit('work', v.kind === 'tree' ? 'work' : 'model');
    if (v.kind === 'extraction' && review) {
      await nextTick();
      taskEditor.value?.firstReview();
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
  sourceTree.value = trees.value.find((v) => v.status === 'published')?.edition_id ?? '';
  createOpen.value = true;
}
async function saveTree(nodes: Node[], reviewKey?: string, target?: string) {
  if (tree.value)
    await command(tree.value, 'edit_tree', {
      nodes,
      ...(reviewKey
        ? { review_key: reviewKey, review_node_id: target, decision: 'resolved' as const }
        : {}),
    });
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
defineExpose({
  anchorEdition,
  editing: computed(() => Boolean(taskEditor.value?.editing || treeEditor.value?.editing)),
});
</script>
<template>
  <section class="editions">
    <p v-if="error" role="alert" class="problem">{{ error }}</p>
    <p v-if="feedback && view !== 'tree'" role="status">{{ feedback }}</p>
    <template v-if="anchorEdition">
      <header class="anchor-head">
        <h2>领域模型 v{{ anchorEdition.number }}</h2>
        <ElTag>{{ anchorEdition.status === 'published' ? '已发布' : '草稿' }}</ElTag>
        <ElButton link type="primary" :disabled="busy" @click="anchorEdition = undefined"
          >返回</ElButton
        >
        <ElButton
          v-if="anchorRow"
          link
          type="primary"
          :disabled="busy"
          @click="openVersion(anchorRow)"
          >任务定义</ElButton
        >
        <ElButton
          :disabled="busy"
          @click="
            anchorEdition = undefined;
            emit('work', 'extraction');
          "
          >返回版本列表</ElButton
        >
      </header>
      <AnchorPanel :key="anchorEdition.edition_id" :edition="anchorEdition" :session="session" />
    </template>
    <section v-else-if="view === 'model'" class="model-page">
      <header class="workspace-title">
        <h2>知识与任务</h2>
        <ElSelect
          v-if="modelVersions.length"
          aria-label="领域模型版本"
          :model-value="extraction?.edition_id"
          :disabled="busy || taskEditor?.editing"
          @change="chooseModel"
        >
          <ElOption
            v-for="v in modelVersions"
            :key="v.edition_id"
            :value="v.edition_id"
            :label="'领域模型 ' + title(v) + ' · ' + treeName(v.tree_id)"
          />
        </ElSelect>
        <ElButton
          v-if="extraction?.original_event_id"
          link
          type="primary"
          :disabled="busy || taskEditor?.editing"
          @click="act(toggleOriginal)"
        >
          {{ original ? '返回当前版本' : '查看自动提炼原稿' }}
        </ElButton>
        <ElTag v-if="original" type="info">原稿 · 只读</ElTag>
        <span v-else-if="extraction?.status === 'published'" class="readonly">已发布 · 只读</span>
        <ElButton
          link
          type="primary"
          :disabled="taskEditor?.editing"
          @click="emit('work', 'extraction')"
          >返回领域模型列表</ElButton
        >
      </header>
      <TeachingTaskEditor
        v-if="tree && extraction"
        ref="taskEditor"
        :key="original?.original_event_id ?? extraction.edition_id"
        :session="session"
        :edition="original ?? extraction"
        :tree="tree"
        :save="original ? undefined : saveTasks"
        :save-review="original ? undefined : saveReview"
        :busy-review="busy"
        @source="selectNode"
      />
      <ElEmpty
        v-else
        :description="
          busy ? '正在读取领域模型…' : '暂无领域模型，请先发布教材内容，再从领域模型列表生成草稿。'
        "
      />
    </section>
    <section v-else-if="view !== 'work'" class="version-list catalog-paper">
      <header>
        <div>
          <h2>{{ view === 'tree' ? '教材内容版本' : '领域模型版本' }}</h2>
          <p>{{ bookTitle }}</p>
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
      <ElButton v-if="failureId" link type="primary" @click="failureId = null"
        >查看全部版本</ElButton
      >
      <PagedTable
        :filter-key="view"
        :data="listed"
        :row-key="
          (row: { edition_id?: string; request?: string }) => row.edition_id ?? row.request ?? ''
        "
        class="edition-versions"
        :empty-text="
          error || (view === 'tree' && !pages.length ? '请先导入教材原件。' : '暂无版本')
        "
      >
        <ElTableColumn label="名称与版本" min-width="164">
          <template #default="{ row }">
            <ElButton
              v-if="row.edition_id && ready(row as Info)"
              link
              type="primary"
              :disabled="busy"
              @click="openVersion(row as Info)"
              >{{ view === 'tree' ? '教材内容' : '领域模型' }} v{{ row.number }}</ElButton
            >
            <span v-else
              >{{ bookTitle }}{{ row.number ? ' · v' + row.number : ' · 创建请求' }}</span
            >
            <small v-if="compact && row.edition_id">
              <template v-if="narrow"
                >{{
                  view === 'tree' ? row.source_count + ' 份原件' : treeName(row.tree_id)
                }}
                ·</template
              >
              {{ catalogTime(row.created_at) }}
            </small>
          </template>
        </ElTableColumn>
        <ElTableColumn v-if="!narrow && view === 'tree'" label="原件" width="92">
          <template #default="{ row }">{{
            row.edition_id ? row.source_count + ' 份' : '—'
          }}</template>
        </ElTableColumn>
        <ElTableColumn v-else-if="!narrow" label="来源教材内容" width="136">
          <template #default="{ row }">{{
            treeName(row.tree_id ?? row.source?.edition_id)
          }}</template>
        </ElTableColumn>
        <ElTableColumn :label="narrow ? '状态与核对进度' : '状态'" min-width="116">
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
              <div v-if="narrow && row.status === 'draft'" class="version-issue">
                <ElButton
                  v-if="row.pending_review_count"
                  link
                  type="primary"
                  :disabled="busy"
                  @click="openVersion(row as Info, true)"
                  >待核对 {{ row.pending_review_count }} 项</ElButton
                >
                <span v-else>已核对</span>
              </div>
              <div v-if="actionIssue.id === row.edition_id" role="alert" class="version-issue">
                {{ actionIssue.message }}
              </div>
              <div v-if="row.status === 'processing' && pollIssue" class="version-issue">
                状态更新暂中断，正在重连。{{ pollIssue }}
                <ElButton link type="primary" :disabled="busy" @click="act(loadList)"
                  >重新读取进度</ElButton
                >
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
        <ElTableColumn v-if="!narrow" label="核对进度" width="116">
          <template #default="{ row }">
            <ElButton
              v-if="row.status === 'draft' && row.pending_review_count"
              link
              type="primary"
              :disabled="busy"
              @click="openVersion(row as Info, true)"
              >待核对 {{ row.pending_review_count }} 项</ElButton
            >
            <span v-else>{{
              row.status === 'published' || row.status === 'draft' ? '已核对' : '—'
            }}</span>
          </template>
        </ElTableColumn>
        <ElTableColumn v-if="!compact" label="创建时间" width="164">
          <template #default="{ row }">{{
            row.created_at ? catalogTime(row.created_at) : '—'
          }}</template>
        </ElTableColumn>
        <ElTableColumn
          label="操作"
          :width="view === 'extraction' ? 284 : 154"
          class-name="edition-actions"
        >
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
            <ElButton
              v-if="row.retry_execution_id && row.status === 'failed'"
              link
              type="primary"
              :disabled="busy"
              @click="
                act(
                  () =>
                    command(row as Info, 'retry_extraction', {
                      execution_id: row.retry_execution_id,
                    }),
                  row.edition_id,
                )
              "
              >继续提炼</ElButton
            >
            <template v-if="row.edition_id && row.status !== 'processing'">
              <ElButton
                v-if="row.kind === 'extraction' && row.status !== 'failed'"
                link
                type="primary"
                :disabled="busy"
                @click="act(() => showAnchors(row.edition_id), row.edition_id)"
                >基准题</ElButton
              >
              <ElButton
                v-if="row.status === 'draft'"
                link
                type="primary"
                :disabled="busy"
                @click="confirmAction(row as Info, 'publish')"
                >{{ row.pending_review_count ? '去核对' : '发布' }}</ElButton
              >
              <ElButton
                v-if="row.kind === 'extraction' && row.status === 'published'"
                link
                type="primary"
                :disabled="busy"
                @click="createGoal(row.edition_id)"
                >创建学习目标</ElButton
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
      </PagedTable>
    </section>
    <section v-else class="reading-room" :class="{ focused }" @keydown.esc="focused = false">
      <header class="workspace-title">
        <ElSelect
          v-if="trees.length"
          aria-label="教材内容版本"
          :model-value="tree?.edition_id"
          :disabled="busy || treeEditor?.editing"
          @change="(id: string) => act(() => pickTree(id))"
        >
          <ElOption
            v-for="v in trees"
            :key="v.edition_id"
            :label="'教材内容 ' + title(v)"
            :value="v.edition_id"
          />
        </ElSelect>
        <ElTag v-if="tree" :type="stateColors[tree.status]">{{ stateLabels[tree.status] }}</ElTag>
        <ElButton
          v-if="pendingChecks.length"
          :disabled="busy || treeEditor?.editing"
          @click="nextCheck"
          >{{ activeCheckKey ? '下一处核对' : '定位待核对' }} · {{ pendingChecks.length }}</ElButton
        >
        <ElButton text @click="focused = !focused">{{
          focused ? '退出专注' : '专注核对'
        }}</ElButton>
      </header>
      <div v-if="narrow" class="edition-panels" role="group" aria-label="核对区域">
        <ElButton
          :aria-pressed="!showPaper"
          :type="!showPaper ? 'primary' : 'default'"
          @pointerup="touchPanel($event, false)"
          @click="showPaper = false"
          >{{ treeEditor?.editing ? '返回节点编辑' : '内容树' }}</ElButton
        >
        <ElButton
          :aria-pressed="showPaper"
          :type="showPaper ? 'primary' : 'default'"
          @pointerup="touchPanel($event, true)"
          @click="showPaper = true"
          >教材原页</ElButton
        >
      </div>
      <div class="book-columns">
        <section v-show="!narrow || showPaper" class="page-pane">
          <div v-show="cropping" ref="cropHost" class="crop-host"></div>
          <div v-show="!cropping" class="reading-original">
            <div class="model-heading">
              <h3>教材原页</h3>
              <div>
                <ElButton text aria-label="缩小" :disabled="zoom <= 50" @click="zoom -= 25"
                  >−</ElButton
                >
                <ElButton text aria-label="恢复比例" @click="zoom = 100">{{ zoom }}%</ElButton>
                <ElButton text aria-label="放大" :disabled="zoom >= 250" @click="zoom += 25"
                  >+</ElButton
                >
              </div>
            </div>
            <OriginalPage
              ref="originalPage"
              v-model="page"
              :style="{ '--page-scale': zoom + '%' }"
              :highlight="pageHighlight"
              :pages="tree?.pages ?? pages"
              :session="session"
              :url="'/api/m1/textbooks/' + book + '/editions/pages'"
            >
              <template #legend
                ><ClipLegend v-if="referenceBox" :has-clip="!!pageHighlight"
              /></template>
              <template #reference
                ><ClipReference v-if="referenceBox" :box="referenceBox"
              /></template>
            </OriginalPage>
          </div>
        </section>
        <section v-show="!narrow || !showPaper" class="tree-pane">
          <div v-if="!treeEditor?.editing" class="model-heading">
            <h3>
              内容树 <small>{{ tree?.nodes.length ?? 0 }} 个节点</small>
            </h3>
          </div>
          <BookTreeEditor
            v-if="tree"
            ref="treeEditor"
            :crop-host="cropHost"
            :active-check="activeCheckKey"
            :edition="tree"
            :session="session"
            :selected="node"
            :save="saveTree"
            :busy="busy"
            @locate="locateCheck"
            @compare="compareOriginal"
            @correct="correctCheck"
            @decide="decideCheck"
            @select="selectNode"
            @page="(id) => (page = id)"
          /><ElEmpty v-else description="尚无教材内容" :image-size="60" />
        </section>
      </div>
    </section>
    <ElDialog
      v-model="createOpen"
      :title="view === 'tree' ? '创建教材内容' : '生成模型草稿'"
      width="min(470px,92vw)"
      ><p>
        {{
          view === 'tree'
            ? '将解析全部 ' + pages.length + ' 页原件，生成新的教材内容草稿。'
            : '请选择此次提炼依据的已发布教材内容。'
        }}
      </p>
      <p>本次生成会消耗模型额度，已有版本将保留。</p>
      <ElSelect v-if="view === 'extraction'" v-model="sourceTree" aria-label="依据的教材内容"
        ><ElOption
          v-for="v in trees.filter((r) => r.status === 'published')"
          :key="v.edition_id"
          :label="title(v)"
          :value="v.edition_id"
      /></ElSelect>
      <template #footer
        ><ElButton @click="createOpen = false">取消</ElButton
        ><ElButton type="primary" :disabled="busy || parsing" @click="generate"
          >开始生成</ElButton
        ></template
      ></ElDialog
    >
  </section>
</template>
<style scoped>
.workspace-title,
.model-heading {
  display: flex;
  align-items: center;
  gap: 12px;
  flex-wrap: wrap;
}
.workspace-title {
  margin-bottom: 12px;
  min-height: 38px;
}
.workspace-title h2 {
  font-size: 24px;
}
.workspace-title .el-select {
  width: min(100%, 295px);
  margin-right: auto;
}
.workspace-title .el-button {
  margin: 0;
}
.readonly {
  font-size: 13px;
  color: var(--color-muted);
}
.model-heading {
  justify-content: space-between;
  min-height: 46px;
}
.focused {
  position: fixed;
  inset: 0;
  background: #f5f7fb;
  z-index: 30;
  padding: 16px;
  overflow: auto;
}
.version-list,
.book-columns > section {
  background: var(--el-bg-color);
  border: 1px solid var(--el-border-color-light);
  border-radius: 6px;
  padding: 18px;
  min-width: 0;
}
.anchor-head {
  display: flex;
  align-items: center;
  gap: 12px;
  margin: 0 0 16px;
}
.anchor-head h2 {
  font-size: 18px;
  margin: 0;
}
.anchor-head :deep(.el-tag) {
  margin-right: auto;
}
.version-list header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 16px;
  margin-bottom: 15px;
}
.edition-versions :deep(td.edition-actions .cell) {
  display: flex;
  align-items: center;
  gap: 6px;
  flex-wrap: wrap;
  padding-inline: 6px;
}
.edition-versions :deep(td.edition-actions .cell .el-button.is-link) {
  margin: 0;
  padding-inline: 0;
  white-space: nowrap;
}
.version-list h2,
.book-columns h3 {
  margin: 0;
  font-size: 16px;
}
.version-list header > div {
  display: flex;
  align-items: baseline;
  gap: 10px;
  flex-wrap: wrap;
}
.version-list header p {
  color: var(--el-text-color-secondary);
  margin: 0;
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
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 18px;
}
.book-columns > section {
  position: relative;
  display: flex;
  flex-direction: column;
  height: max(540px, calc(100dvh - 168px));
  border-radius: 12px;
  padding: 0;
  overflow: hidden;
}
.focused .book-columns > section {
  height: calc(100dvh - 92px);
}
.model-heading {
  padding: 6px 16px;
  border-bottom: 1px solid var(--el-border-color-light);
}
.model-heading h3 {
  font-size: 14px;
  margin: 0;
}
.model-heading small {
  margin-left: 6px;
  color: var(--color-muted);
  font-weight: 400;
}
.model-heading .el-button {
  margin: 0;
}
.reading-original {
  display: flex;
  flex-direction: column;
  min-height: 0;
  flex: 1;
}
.crop-host {
  min-height: 0;
  overflow: auto;
  overscroll-behavior: contain;
  padding: 0 16px 16px;
}
.crop-host :deep(.clip-tools) {
  position: sticky;
  top: 0;
  z-index: 2;
  background: white;
  padding: 12px 0;
  border-bottom: 1px solid var(--el-border-color-lighter);
}
.page-pane :deep(.original-view) {
  position: relative;
  overflow: auto;
  background: #edf1f7;
  flex: 1;
  padding: 0 12px 12px;
}
.page-pane :deep(.paging) {
  position: sticky;
  top: 0;
  left: 0;
  z-index: 2;
  margin: 0 -12px;
  padding: 8px 12px;
  background: white;
}
.page-pane :deep(.original-view a) {
  width: var(--page-scale);
  margin: auto;
  background: white;
  box-shadow: 0 2px 6px #1939641a;
}
.page-pane :deep(.source-mark) {
  outline-color: var(--el-color-primary);
  background: #2856df0e;
}
.tree-pane :deep(.el-tree) {
  flex: 1;
  min-height: 0;
  max-height: none;
  overflow: auto;
  padding: 8px;
}
.problem {
  color: var(--el-color-danger);
}
.edition-versions small {
  display: block;
  color: var(--el-text-color-secondary);
  font-size: 13px;
}
.edition-panels {
  display: flex;
  justify-content: center;
  gap: 8px;
  margin: 0 0 12px;
}
.edition-panels .el-button {
  height: var(--admin-control);
}
.version-list {
  padding: var(--admin-card-pad);
}
@media (max-width: 959px) {
  .book-columns {
    grid-template-columns: minmax(0, 1fr);
  }
  .book-columns > section {
    height: 65dvh;
  }
  .workspace-title .el-button {
    font-size: 12px;
  }
}
</style>
