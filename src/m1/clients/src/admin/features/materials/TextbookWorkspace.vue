<script setup lang="ts">
import { useMediaQuery, useEventListener } from '@vueuse/core';
import { allowDiscard, catalogTime } from '../domain/catalogDisplay';
import PagedTable from '../PagedTable.vue';
import {
  Plus,
  Search,
  Library,
  LayoutPanelLeft,
  Files,
  BookOpen,
  Network,
  BookMarked,
} from '@lucide/vue';
// 维护课程教材及其原件，区分文件上传、收据登记与教材详情刷新。
import { computed, nextTick, onBeforeUnmount, onMounted, ref, watch } from 'vue';
import { ApiError, get, post } from '../../../shared/api/http';
import { listDomains } from '../domain/api';
import type { DomainRow, DomainSession } from '../domain/api';
import DomainCreateDialog from '../domain/DomainCreateDialog.vue';
import { detail, listTextbooks, readReceipt, receive, upload } from './api';
import type { MaterialDetail, MaterialFile, ReceiveCommand, TextbookRow } from './api';
import {
  ElButton,
  ElMessage,
  ElTag,
  ElEmpty,
  ElTooltip,
  ElDialog,
  ElInput,
  ElLink,
  ElOption,
  ElSelect,
  ElTableColumn,
} from 'element-plus';
import RecordId from '../RecordId.vue';
import BookOriginal from './BookOriginal.vue';
import EditionWorkspace from './EditionWorkspace.vue';
import CourseItemBank from './CourseItemBank.vue';

import type { components } from '../../../../../contracts/generated/http/schema';
const { session, course = undefined } = defineProps<{
  session: DomainSession;
  course?: components['schemas']['CourseRow'];
}>();
const emit = defineEmits<{ changed: [] }>();
const lifecycle = new AbortController();
const books = ref<TextbookRow[]>([]);
const domains = ref<DomainRow[]>([]);
const domainFilter = ref('');
const domainDialog = ref<InstanceType<typeof DomainCreateDialog>>();
const domainNames = computed(
  () => new Map(domains.value.map((row) => [row.object_ref.object_id, row.name])),
);
const listError = ref('');
const loadingBooks = ref(true);
let listRequest: AbortController | undefined;
const selected = ref<MaterialDetail>();
const linkedCourse = ref<components['schemas']['CourseRow']>();
const dialog = ref(false);
const detailsOpen = ref(false);
const compact = useMediaQuery('(max-width: 959px)');
const page = ref(1);
const applied = ref('');
const activeId = ref('');
const savedId = ref('');
const availableCourses = ref<components['schemas']['CourseRow'][]>([]);
const chosenCourse = ref('');
const loadingCourses = ref(false);
const courseError = ref('');
let listScroll = 0;
let courseRequest: AbortController | undefined;
async function loadCourses() {
  if (course || appending.value) return;
  courseRequest?.abort();
  availableCourses.value = [];
  chosenCourse.value = '';
  courseError.value = '';
  loadingCourses.value = false;
  if (!domain.value) return;
  const request = new AbortController();
  courseRequest = request;
  loadingCourses.value = true;
  try {
    const rows = await get('/api/m1/course-catalog', {
      session,
      signal: request.signal,
      query: { domain: domain.value },
    });
    if (!request.signal.aborted) availableCourses.value = rows;
  } catch (cause) {
    if (!request.signal.aborted) courseError.value = message(cause, '无法读取所属课程。');
  } finally {
    if (!request.signal.aborted) loadingCourses.value = false;
  }
}

const deleteDialog = ref(false);
const editionView = ref<InstanceType<typeof EditionWorkspace>>();
function closeAnchors() {
  if (editionView.value) editionView.value.anchorEdition = undefined;
  bookView.value = 'extraction';
}
const viewIcons = {
  bank: Library,
  work: LayoutPanelLeft,
  files: Files,
  tree: BookOpen,
  extraction: Network,
};
const bookViews = [
  { id: 'files', label: '教材原件' },
  { id: 'work', label: '教材解析' },
  { id: 'tree', label: '教材内容' },
  { id: 'extraction', label: '领域模型' },
  { id: 'bank', label: '课程题库' },
] as const;
const params = new URLSearchParams(location.search);
const bookView = ref<keyof typeof viewIcons | 'model'>(
  params.has('failed')
    ? params.get('pending') === 'tree'
      ? 'tree'
      : 'extraction'
    : params.has('bank_tree') || ['reviews', 'bank'].includes(params.get('pending') ?? '')
      ? 'bank'
      : params.has('extraction')
        ? 'model'
        : params.has('tree')
          ? 'work'
          : 'files',
);

const deleting = ref(false);
const checkingDelete = ref(false);
const originalPage = ref(1);
watch(
  () => selected.value?.textbook.textbook_id,
  () => {
    originalPage.value = 1;
  },
);
const deletingBook = ref<MaterialDetail>();
const deleteError = ref('');
let deleteRequest: string | undefined;
const title = ref('');
const domain = ref('');
watch(domain, loadCourses);
const source = ref('');
const edition = ref('');
const filter = ref('');
const files = ref<File[]>([]);
const fileInput = ref<HTMLInputElement>();
const beginningOrder = ref(1);
const busy = ref(false);
const progress = ref('');
const error = ref('');
const resultNotice = ref('');
const pending = ref<ReceiveCommand>();
const appending = ref(false);
const hasBook = computed(() => Boolean(selected.value));
const stages = {
  ready: '待解析',
  processing: '解析中',
  review: '待核对',
  needs_input: '待补充',
  failed: '解析未完成',
  adopted: '教材已采用',
} as const;

function moveFile(index: number, distance: number) {
  const moved = files.value.splice(index, 1);
  files.value.splice(index + distance, 0, ...moved);
}

function message(cause: unknown, fallback: string) {
  return cause instanceof Error ? cause.message : fallback;
}

async function loadBooks() {
  if (course) return;
  listRequest?.abort();
  const request = new AbortController();
  listRequest = request;
  loadingBooks.value = true;
  listError.value = '';
  try {
    const name = filter.value.trim();
    const domainId = domainFilter.value;
    const found: TextbookRow[] = [];
    let cursor: string | undefined;
    do {
      const response = await listTextbooks(
        session,
        { name, domain_id: domainId || undefined, cursor },
        request.signal,
      );
      if (request.signal.aborted) return;
      found.push(...response.items);
      cursor = response.next_cursor ?? undefined;
    } while (cursor);
    books.value = found;
    applied.value = JSON.stringify([name, domainId]);
  } catch (cause) {
    if (!request.signal.aborted) listError.value = message(cause, '无法读取教材列表。');
  } finally {
    if (!request.signal.aborted) loadingBooks.value = false;
  }
}
function resetFilters() {
  filter.value = '';
  domainFilter.value = '';
  void loadBooks();
}
function setAddress(id: string) {
  if (course) return;
  const url = new URL(location.href);
  if (url.searchParams.get('textbook') !== id) {
    url.searchParams.set('textbook', id);
    for (const key of ['bank_tree', 'extraction', 'tree']) url.searchParams.delete(key);
    history.replaceState(history.state, '', url);
  }
}
async function backToList() {
  selected.value = undefined;
  linkedCourse.value = undefined;
  savedId.value = '';
  resultNotice.value = '';
  error.value = '';
  bookView.value = 'files';
  setAddress('');
  await nextTick();
  window.scrollTo(0, listScroll);
  document.getElementById('book-' + activeId.value)?.focus({ preventScroll: true });
}

async function read(id: string, cursor?: string) {
  const response = await detail(session, id, cursor);
  if (cursor && selected.value?.textbook.textbook_id === id) {
    selected.value = {
      ...response.import,
      sources: [...selected.value.sources, ...response.import.sources],
    };
  } else {
    selected.value = response.import;
  }
}

async function openDelete(id: string) {
  deleteError.value = '';
  try {
    deletingBook.value = (await detail(session, id)).import;
    if (deletingBook.value.deletion_block) {
      error.value = deletingBook.value.deletion_block;
      if (selected.value?.textbook.textbook_id === id) selected.value = deletingBook.value;
      return;
    }
    checkingDelete.value = false;
    deleteRequest = undefined;
    deleteDialog.value = true;
  } catch (cause) {
    error.value = message(cause, '无法核对要删除的导入。');
  }
}

async function removeImport() {
  const book = deletingBook.value;
  if (!book || deleting.value) return;
  deleting.value = true;
  deleteError.value = '';
  deleteRequest ??= crypto.randomUUID();
  const opts = { session, signal: lifecycle.signal };
  try {
    if (!checkingDelete.value) {
      try {
        await post(
          '/api/m1/material-imports/{import_id}/delete',
          {
            request_id: deleteRequest,
            expected_revision: book.revision,
            confirmed_scope_ref: book.deletion_scope_ref,
          },
          { ...opts, params: { import_id: book.textbook.import_id } },
        );
      } catch (cause) {
        if (cause instanceof ApiError && cause.status < 500 && cause.status !== 408) {
          if (cause.status === 409) {
            deleteDialog.value = false;
            if (selected.value) await show(book.textbook.textbook_id);
            else await loadBooks();
            error.value = message(cause, '教材状态已变化，请重新核对。');
            return;
          }
          throw cause;
        }
        checkingDelete.value = true;
      }
    }
    if (checkingDelete.value) {
      const receipt = await get('/api/m1/requests/receipt', {
        ...opts,
        query: {
          action: 'product.delete_material_import',
          resource_kind: 'material_import',
          resource_id: book.textbook.import_id,
          request_id: deleteRequest,
        },
      });
      if (receipt.receipt_state === 'accepted') {
        deleteError.value = '正在处理删除请求，请稍后核对结果。';
        return;
      }
      checkingDelete.value = false;
      if (receipt.receipt_state === 'rejected') {
        deleteDialog.value = false;
        if (selected.value) await show(book.textbook.textbook_id);
        else await loadBooks();
        error.value = receipt.error?.message ?? '教材状态已变化，请重新核对。';
        return;
      }
      if (receipt.receipt_state === 'not_found') {
        deleteError.value = '未收到原请求。可以继续本次删除。';
        return;
      }
    }
    deleteDialog.value = false;
    selected.value = undefined;
    setAddress('');
    linkedCourse.value = undefined;
    savedId.value = '';
    resultNotice.value = '';
    ElMessage.success('教材已删除。');
    await loadBooks();
    emit('changed');
  } catch (cause) {
    deleteError.value = message(cause, '无法删除此次导入。');
  } finally {
    deleting.value = false;
  }
}

async function show(id: string, cursor?: string) {
  if (selected.value && selected.value.textbook.textbook_id !== id) bookView.value = 'files';
  busy.value = true;
  error.value = '';
  try {
    if (!selected.value) listScroll = window.scrollY;
    await read(id, cursor);
    activeId.value = id;
    setAddress(id);
    savedId.value = '';
    if (!course && !cursor) {
      linkedCourse.value = undefined;
      const record = selected.value?.textbook;
      if (record) {
        const rows = await get('/api/m1/course-catalog', {
          session,
          signal: lifecycle.signal,
          query: { domain: record.domain_id },
        });
        if (selected.value?.textbook.textbook_id === id)
          linkedCourse.value = rows.find((row) => row.course_id === record.course_id);
      }
    }
  } catch (cause) {
    error.value = message(cause, '无法读取教材。');
  } finally {
    busy.value = false;
  }
}

async function selectCreatedDomain(id: string) {
  busy.value = true;
  domain.value = id;
  error.value = '';
  try {
    domains.value = (await listDomains(session, lifecycle.signal)).items;
  } catch (cause) {
    error.value = message(cause, '领域已创建，暂时无法读取领域列表。');
  } finally {
    busy.value = false;
  }
}

function open(append: boolean) {
  appending.value = append;
  error.value = '';
  resultNotice.value = '';
  title.value = '';
  source.value = '';
  edition.value = '';
  if (!course && !append && domain.value === domainFilter.value) void loadCourses();
  domain.value = append
    ? (selected.value?.textbook.domain_id ?? '')
    : (course?.domain_id ?? domainFilter.value);
  beginningOrder.value = append ? (selected.value?.sources.at(-1)?.order ?? 0) + 1 : 1;
  files.value = [];
  uploadFailures.value = [];
  if (fileInput.value) fileInput.value.value = '';
  dialog.value = true;
}

const dirty = computed(
  () =>
    dialog.value &&
    Boolean(title.value || source.value || edition.value || files.value.length || pending.value),
);
useEventListener(window, 'beforeunload', (event) => {
  if (dirty.value || (busy.value && dialog.value) || deleting.value) event.preventDefault();
});
async function cancelEdit() {
  if (busy.value || pending.value) return;
  if (dirty.value && !(await allowDiscard())) return;
  dialog.value = false;
  error.value = '';
}
const issues = computed(() =>
  files.value.map((file) => {
    if (!['application/pdf', 'image/png', 'image/jpeg'].includes(file.type))
      return '格式不支持，请换成 JPEG、PNG 或 PDF。';
    if (!file.size) return '文件为空，请重新选择。';
    if (!file.name.trim() || [...file.name.trim()].length > 512)
      return '文件名须为 1 至 512 个字符。';
    const limit = file.type === 'application/pdf' ? 512 : 32;
    return file.size > limit * 1024 ** 2 ? '超过单份 ' + limit + ' MiB，请压缩后重选。' : '';
  }),
);
const batchIssue = computed(() => {
  if (files.value.length > 600) return '每次最多导入 600 份，请移除多余文件。';
  if (files.value.reduce((sum, file) => sum + file.size, 0) > 2 * 1024 ** 3)
    return '总量超过 2 GiB，请移除部分文件或压缩后重选。';
  return issues.value.some(Boolean) ? '请先移除或更换有问题的文件。' : '';
});
function choose(event: Event) {
  const input = event.target;
  if (input instanceof HTMLInputElement) {
    files.value.push(...Array.from(input.files ?? []));
    input.value = '';
    error.value = '';
  }
}

const resend = ref(false);
const uploadFailures = ref<string[]>([]);
async function store(command: ReceiveCommand) {
  const checkOnly = Boolean(pending.value && !resend.value);
  resend.value = false;
  pending.value = command;
  let result;
  let cause: unknown;
  if (!checkOnly) {
    try {
      result = (await receive(session, command)).result;
    } catch (problem) {
      cause = problem;
    }
  }
  if (!result) {
    const stored = await readReceipt(session, command);
    if (stored.state === 'rejected') {
      pending.value = undefined;
      throw new Error(stored.error ?? '原件登记被拒绝。', { cause });
    }
    if (!stored.result) {
      if (stored.state === 'not_found') {
        if (cause instanceof ApiError && cause.status < 500 && cause.status !== 408) {
          pending.value = undefined;
          throw cause;
        }
        resend.value = true;
        throw new Error('未收到原请求。可以继续本次登记，无需重新上传。', { cause });
      }
      throw new Error('登记仍在处理中，请稍后再次核对结果。', { cause });
    }
    result = stored.result;
  }
  pending.value = undefined;
  dialog.value = false;
  const summary = `已登记 ${result.received.length} 份原件。`;
  if (uploadFailures.value.length || result.failed.length) {
    resultNotice.value =
      summary +
      (uploadFailures.value.length ? `未上传：${uploadFailures.value.join('；')}。` : '') +
      (result.failed.length
        ? `未登记：${result.failed.map((item) => item.path + ' ' + item.message).join('；')}。`
        : '');
  } else {
    ElMessage.success(command.kind === 'domain' ? '教材已创建，可以导入原件。' : summary);
  }
  await loadBooks();
  savedId.value = result.textbook_id;
  await show(result.textbook_id);
  emit('changed');
}

async function submit() {
  if (busy.value) return;
  busy.value = true;
  error.value = '';
  try {
    if (pending.value) {
      await store(pending.value);
      return;
    }
    const chosen = domains.value.find((row) => row.object_ref.object_id === domain.value);
    if (!chosen) throw new Error('请先选择有效领域。');
    if (!appending.value) {
      const target =
        course ??
        availableCourses.value.find(
          (row) => row.course_id === chosenCourse.value && !row.textbook_id,
        );
      if (!target || target.domain_id !== domain.value)
        throw new Error('请选择尚未绑定教材的课程。');
      if (!title.value.trim()) throw new Error('请填写教材名称。');
      await store({
        kind: 'domain',
        scope: chosen.object_ref.object_id,
        body: {
          request_id: crypto.randomUUID(),
          files: [],
          domain_ref: chosen.object_ref,
          course_id: target.course_id,
          title: title.value,
          source: source.value || title.value,
          edition: edition.value || null,
        },
      });
      return;
    }
    if (!files.value.length) throw new Error('请选择教材文件。');
    if (batchIssue.value) throw new Error(batchIssue.value);
    const current = appending.value ? selected.value : undefined;
    const accepted: MaterialFile[] = [];
    const failed: string[] = [];
    // 保留选择时的原件顺序。单个上传失败记入结果，已取得收据的原件仍可登记。
    for (const [index, file] of files.value.entries()) {
      progress.value = `正在上传 ${index + 1}/${files.value.length}`;
      try {
        accepted.push(
          await upload(
            session,
            file,
            chosen.object_ref,
            beginningOrder.value + index,
            current?.textbook.import_id,
          ),
        );
      } catch (cause) {
        failed.push(`${file.name}（${message(cause, '上传失败')}）`);
      }
    }
    if (!accepted.length) throw new Error(failed.join('；'));
    progress.value = '正在登记原件';
    const command = { request_id: crypto.randomUUID(), files: accepted };
    if (!current) throw new Error('教材尚未选定。');
    uploadFailures.value = failed;
    await store({
      kind: 'material_import',
      scope: current.textbook.import_id,
      body: { ...command, expected_revision: current.source_revision },
    });
  } catch (cause) {
    error.value = message(cause, '未能确定保存结果，请重试本次登记。');
  } finally {
    busy.value = false;
    progress.value = '';
  }
}

const bank = ref<InstanceType<typeof CourseItemBank>>();
const bankVisited = ref(bookView.value === 'bank');
let bankScroll = 0;
// 同一课程内复用题库，离开课程时组件自然销毁，避免串用筛选和题目。
watch(bookView, (next, last) => {
  if (last === 'bank') bankScroll = window.scrollY;
  if (next === 'bank') bankVisited.value = true;
  void nextTick(() => window.scrollTo(0, next === 'bank' ? bankScroll : 0));
  if (next === 'files' && selected.value) void show(selected.value.textbook.textbook_id);
});
async function loadInitial() {
  error.value = '';
  void loadBooks();
  try {
    domains.value = (await listDomains(session, lifecycle.signal)).items;
    const book =
      savedId.value ||
      (course ? course.textbook_id : new URLSearchParams(window.location.search).get('textbook'));
    if (book) {
      await show(book);
    }
  } catch (cause) {
    error.value = message(cause, '无法读取课程教材。');
  }
}
onMounted(loadInitial);
onBeforeUnmount(() => {
  courseRequest?.abort();
  lifecycle.abort();
  listRequest?.abort();
});
</script>

<template>
  <section class="admin-editor material-workspace" aria-label="课程教材">
    <Teleport v-if="!course && !selected" defer to="#admin-path"
      ><nav class="admin-crumb" aria-label="面包屑">
        <ElLink type="primary" href="/admin/#domain">领域管理</ElLink> /
        <span aria-current="page">教材列表</span>
      </nav></Teleport
    >
    <Teleport v-if="!course && selected" to="#admin-path"
      ><nav aria-label="面包屑" class="admin-crumb">
        <ElLink type="primary" href="/admin/#domain">领域管理</ElLink>
        <template v-if="selected.textbook.domain_id">
          /
          <ElLink
            type="primary"
            :href="'/admin/#domain?domain=' + encodeURIComponent(selected.textbook.domain_id)"
            >{{ domainNames.get(selected.textbook.domain_id) ?? '所属领域' }}</ElLink
          >
        </template>
        /
        <span id="course-path"></span></nav
    ></Teleport>
    <p v-if="resultNotice && (!selected || bookView === 'files')" role="status">
      {{ resultNotice }}
    </p>
    <p v-if="error && !dialog" role="alert">
      {{ error }} <ElButton :disabled="busy" @click="loadInitial">重新读取</ElButton>
    </p>
    <ElButton
      v-if="!course && (selected || savedId) && bookView === 'files'"
      link
      type="primary"
      :disabled="busy || editionView?.editing"
      @click="backToList"
      >返回教材列表</ElButton
    >

    <template v-if="course || selected">
      <Teleport defer to="#course-path">
        <ElButton
          link
          type="primary"
          :disabled="editionView?.editing"
          @click="bookView = 'files'"
          >{{ course?.name ?? linkedCourse?.name ?? selected?.textbook.metadata.title }}</ElButton
        >
        <template v-if="editionView?.anchorEdition">
          / <ElButton link type="primary" @click="closeAnchors">领域模型</ElButton> /
          <span aria-current="page">基准题审核</span></template
        >
        <template v-else-if="bookView === 'model'">
          /
          <ElButton
            link
            type="primary"
            :disabled="editionView?.editing"
            @click="bookView = 'extraction'"
            >领域模型</ElButton
          >
          / <span aria-current="page">知识与任务</span>
        </template>
        <template v-else>
          /
          <span aria-current="page">{{
            bookViews.find((view) => view.id === bookView)?.label
          }}</span></template
        >
      </Teleport>
      <Teleport to="#course-nav">
        <div class="course-card">
          <BookMarked :size="23" /><strong>{{
            course?.name ?? linkedCourse?.name ?? selected?.textbook.metadata.title
          }}</strong>
        </div>
        <nav class="admin-nav-group" aria-label="教材详情视图">
          <ElButton
            v-for="view in bookViews"
            :key="view.id"
            text
            :aria-pressed="(bookView === 'model' ? 'extraction' : bookView) === view.id"
            :disabled="
              editionView?.editing || (!hasBook && view.id !== 'files' && view.id !== 'bank')
            "
            @click="bookView = view.id"
          >
            <component :is="viewIcons[view.id]" :size="17" />{{ view.label }}
          </ElButton>
        </nav></Teleport
      >
    </template>
    <CourseItemBank
      v-if="bankVisited && (course || selected)"
      v-show="bookView === 'bank'"
      ref="bank"
      :key="course?.course_id ?? selected!.textbook.course_id"
      :course-id="course?.course_id ?? selected!.textbook.course_id"
      :book-id="selected?.textbook.textbook_id"
      :session="session"
    />
    <template v-if="bookView !== 'bank'">
      <section v-if="(course || savedId) && !hasBook" class="catalog-paper material-launch">
        <BookMarked :size="32" />
        <template v-if="savedId || course?.textbook_id || error">
          <h2>{{ error ? '暂时无法读取教材' : '正在读取教材…' }}</h2>
          <p v-if="savedId">登记已完成，请重新读取教材，无需再次提交。</p>
        </template>
        <template v-else>
          <h2>这门课程尚未绑定教材</h2>
          <p>先登记教材名称和来源，再导入原件。每门课程只能绑定一本教材。</p>
          <ElButton type="primary" :disabled="busy || !domains.length" @click="open(false)"
            >绑定教材</ElButton
          >
        </template>
      </section>
      <section v-else-if="!hasBook" class="catalog-paper">
        <form class="admin-list-toolbar textbook-filters" @submit.prevent="loadBooks()">
          <label for="textbook-domain">领域</label>
          <ElSelect
            id="textbook-domain"
            v-model="domainFilter"
            :empty-values="[null, undefined]"
            aria-label="按领域查找"
          >
            <ElOption value="" label="全部领域" />
            <ElOption
              v-for="row in domains"
              :key="row.object_ref.object_id"
              :value="row.object_ref.object_id"
              :label="row.name"
            />
          </ElSelect>
          <label for="textbook-name">教材名称</label
          ><ElInput
            id="textbook-name"
            v-model="filter"
            type="search"
            maxlength="512"
            :prefix-icon="Search"
            placeholder="按教材名称搜索"
          />
          <div class="book-search-actions">
            <ElButton type="primary" plain native-type="submit" :disabled="busy || loadingBooks"
              >搜索</ElButton
            >
            <ElButton text type="primary" :disabled="busy" @click="resetFilters">重置</ElButton>
            <ElButton
              type="primary"
              :icon="Plus"
              class="toolbar-end"
              :disabled="busy"
              @click="open(false)"
            >
              创建教材
            </ElButton>
          </div>
        </form>
        <p v-if="listError" role="alert">
          {{ listError }} <ElButton @click="loadBooks()">重新读取</ElButton>
        </p>
        <PagedTable
          v-if="books.length"
          v-model:page="page"
          :loading="loadingBooks"
          class="admin-list-table original-items"
          aria-label="教材列表"
          :filter-key="applied"
          :data="books"
          row-key="textbook_id"
        >
          <ElTableColumn label="教材名称" min-width="188">
            <template #header>教材名称<small v-if="compact">来源及版次</small></template>
            <template #default="{ row }">
              <ElButton
                :id="'book-' + row.textbook_id"
                link
                type="primary"
                :disabled="busy || !domainNames.has(row.domain_id)"
                @click="show(row.textbook_id)"
                >{{ row.metadata.title }}</ElButton
              >
              <small>{{ row.textbook_id.slice(0, 8) }}…</small>
              <small v-if="compact"
                >{{ row.metadata.source }} · {{ row.metadata.edition || '—' }}</small
              >
            </template>
          </ElTableColumn>
          <ElTableColumn label="所属领域与课程" :width="compact ? 182 : undefined" min-width="156">
            <template #default="{ row }"
              >{{ domainNames.get(row.domain_id) ?? '领域不可用'
              }}<small>{{ row.course_name || '课程不可用' }}</small></template
            >
          </ElTableColumn>
          <ElTableColumn v-if="!compact" label="版次" width="102"
            ><template #default="{ row }">{{
              row.metadata.edition || '—'
            }}</template></ElTableColumn
          >
          <ElTableColumn v-if="!compact" label="来源" prop="metadata.source" min-width="100" />
          <ElTableColumn label="处理状态" width="126">
            <template #default="{ row }">
              <ElTag
                :type="
                  row.processing === 'adopted'
                    ? 'success'
                    : row.processing === 'failed'
                      ? 'danger'
                      : ['review', 'needs_input'].includes(row.processing)
                        ? 'warning'
                        : 'info'
                "
              >
                {{
                  row.processing === 'ready' && row.has_sources === false
                    ? '待导入'
                    : stages[(row as TextbookRow).processing]
                }}
              </ElTag>
            </template>
          </ElTableColumn>
          <ElTableColumn label="操作" width="108" align="right">
            <template #default="{ row }">
              <ElButton
                v-if="!domainNames.has(row.domain_id)"
                link
                :disabled="busy"
                @click="loadInitial"
                >重新读取</ElButton
              >
              <ElButton
                v-else
                link
                type="danger"
                :disabled="busy || !!row.deletion_block"
                @click="openDelete(row.textbook_id)"
                >删除</ElButton
              >
              <small v-if="row.deletion_block" :title="row.deletion_block">{{
                row.deletion_block.includes('教材内容') ? '已有内容' : '暂不可删'
              }}</small>
            </template>
          </ElTableColumn>
        </PagedTable>
        <p v-else-if="loadingBooks" class="editor-empty" role="status">正在读取教材…</p>
        <p v-else-if="!listError" class="editor-empty" role="status">
          {{
            filter.trim()
              ? '没有符合条件的教材。'
              : domainFilter
                ? '该领域暂无教材。'
                : '暂无教材。'
          }}
        </p>
      </section>

      <template v-else-if="selected">
        <section v-if="bookView === 'files'" class="originals" aria-label="教材原件">
          <section class="catalog-card">
            <div class="book-title">
              <h2>{{ selected.textbook.metadata.title }}</h2>
              <span v-if="selected.deletion_block" class="book-block">{{
                selected.deletion_block
              }}</span>
              <ElTooltip
                :disabled="!selected.deletion_block"
                :content="selected.deletion_block || ''"
                placement="left"
              >
                <span tabindex="0" :title="selected.deletion_block || undefined">
                  <ElButton
                    link
                    type="danger"
                    :disabled="busy || !!selected.deletion_block"
                    @click="openDelete(selected.textbook.textbook_id)"
                    >删除教材</ElButton
                  >
                </span></ElTooltip
              >
            </div>
            <div class="catalog-info">
              <span>教材 ID <RecordId :id="selected.textbook.textbook_id" /></span>
              <span
                >导入时间
                <b>{{
                  selected.imported_at ? catalogTime(selected.imported_at) : '尚未导入'
                }}</b></span
              >
              <span
                >原件 <b>{{ selected.source_count }} 份</b></span
              >
              <span
                >总页数
                <b>{{
                  selected.total_pages
                    ? selected.total_pages + ' 页'
                    : selected.source_count
                      ? '待确认'
                      : '—'
                }}</b></span
              >
              <ElButton link type="primary" @click="detailsOpen = true">教材详情</ElButton>
            </div>
          </section>
          <ElDialog v-model="detailsOpen" title="教材详情" width="min(560px,94vw)" append-to-body>
            <dl class="material-detail">
              <dt>教材名称</dt>
              <dd>{{ selected.textbook.metadata.title }}</dd>
              <dt>所属课程</dt>
              <dd>{{ course?.name ?? linkedCourse?.name ?? '—' }}</dd>
              <dt>教材 ID</dt>
              <dd>{{ selected.textbook.textbook_id }}</dd>
              <dt>来源说明</dt>
              <dd>{{ selected.textbook.metadata.source }}</dd>
              <dt>版次</dt>
              <dd>{{ selected.textbook.metadata.edition || '—' }}</dd>
              <dt>文件顺序</dt>
              <dd>
                <ol>
                  <li v-for="file in selected.sources" :key="file.order" :value="file.order">
                    {{ file.original_name }}
                  </li>
                </ol>
                <span v-if="!selected.sources.length">未导入</span>
                <ElButton
                  v-if="selected.next_source_cursor"
                  :disabled="busy"
                  @click="show(selected.textbook.textbook_id, selected.next_source_cursor)"
                  >加载更多</ElButton
                >
              </dd>
            </dl>
          </ElDialog>
          <BookOriginal
            v-if="selected.sources.length"
            :key="selected.source_revision"
            v-model:page="originalPage"
            :book="selected.textbook.textbook_id"
            :session="session"
          />
          <ElEmpty v-else description="尚未导入教材原件"
            ><ElButton type="primary" @click="open(true)">导入原件</ElButton></ElEmpty
          >
        </section>
        <EditionWorkspace
          v-else
          ref="editionView"
          :key="selected.textbook.textbook_id"
          :view="bookView"
          :book-title="selected.textbook.metadata.title"
          :book="selected.textbook.textbook_id"
          :import-id="selected.textbook.import_id"
          :session="session"
          @published="bank?.refresh()"
          @work="bookView = $event"
        />
      </template>
    </template>
    <ElDialog
      v-model="deleteDialog"
      class="admin-form-dialog"
      title="删除教材"
      :close-on-press-escape="!deleting && !checkingDelete"
      :show-close="false"
      :close-on-click-modal="false"
      width="min(560px, 94vw)"
    >
      <form class="material-form" @submit.prevent="removeImport">
        <dl v-if="deletingBook" class="material-detail">
          <dt>教材名称</dt>
          <dd>{{ deletingBook.textbook.metadata.title }}</dd>
          <dt>所属课程</dt>
          <dd>
            {{
              course?.name ??
              linkedCourse?.name ??
              books.find((b) => b.textbook_id === deletingBook?.textbook.textbook_id)
                ?.course_name ??
              '—'
            }}
          </dd>
          <dt>教材 ID</dt>
          <dd>{{ deletingBook.textbook.textbook_id }}</dd>
        </dl>
        <p>将同时移除 {{ deletingBook?.source_count }} 份原件，课程保留，可重新绑定教材。</p>
        <p v-if="deleteError" role="alert">{{ deleteError }}</p>
        <footer class="editor-footer">
          <ElButton :disabled="deleting || checkingDelete" @click="deleteDialog = false">
            取消</ElButton
          ><ElButton type="danger" native-type="submit" :disabled="deleting">{{
            checkingDelete ? '核对删除结果' : '确认删除'
          }}</ElButton>
        </footer>
      </form>
    </ElDialog>
    <ElDialog
      v-model="dialog"
      class="admin-form-dialog"
      :title="appending ? '导入原件' : '绑定教材'"
      :show-close="!busy && !pending"
      :before-close="cancelEdit"
      :close-on-click-modal="false"
      width="min(560px, 94vw)"
    >
      <form class="material-form" @submit.prevent="submit">
        <template v-if="!appending">
          <div v-if="!course" class="upload-domain">
            <label
              >所属领域
              <ElSelect v-model="domain" required :disabled="busy || Boolean(pending)">
                <ElOption value="" label="请选择领域" />
                <ElOption
                  v-for="row in domains"
                  :key="row.object_ref.object_id"
                  :value="row.object_ref.object_id"
                  :label="row.name"
                /> </ElSelect
            ></label>
            <ElButton :disabled="busy || !!pending" @click="domainDialog?.open()">
              新建领域
            </ElButton>
          </div>
          <template v-if="!course">
            <label
              >所属课程
              <ElSelect
                v-model="chosenCourse"
                :disabled="busy || !!pending || !domain || loadingCourses"
                :loading="loadingCourses"
                placeholder="请选择尚未绑定教材的课程"
              >
                <ElOption
                  v-for="row in availableCourses"
                  :key="row.course_id"
                  :value="row.course_id"
                  :disabled="!!row.textbook_id"
                  :label="row.name + (row.textbook_id ? ' · 已绑定' : '')"
                /> </ElSelect
            ></label>
            <p v-if="courseError" role="alert">
              {{ courseError }} <ElButton @click="loadCourses">重新读取</ElButton>
            </p>
            <p
              v-else-if="
                domain && !loadingCourses && !availableCourses.some((row) => !row.textbook_id)
              "
            >
              暂无可选课程。<ElLink
                type="primary"
                :href="'/admin/#domain?domain=' + encodeURIComponent(domain)"
                target="_blank"
                >创建课程</ElLink
              ><ElButton link type="primary" @click="loadCourses">刷新课程</ElButton>
            </p>
          </template>
          <ElButton
            v-if="domain && !domainNames.has(domain)"
            :disabled="busy"
            @click="selectCreatedDomain(domain)"
          >
            重新读取所属领域
          </ElButton>
          <label
            >教材名称
            <ElInput
              v-model.trim="title"
              required
              maxlength="512"
              :disabled="busy || Boolean(pending)"
          /></label>
          <label
            >来源说明
            <ElInput v-model.trim="source" maxlength="512" :disabled="busy || Boolean(pending)"
          /></label>
          <label
            >版次
            <ElInput v-model.trim="edition" maxlength="512" :disabled="busy || Boolean(pending)"
          /></label>
        </template>
        <div v-if="appending">
          <p>
            JPEG、PNG 每份最多 32 MiB，PDF 每份最多 512 MiB。每次最多 600 份，总量不超过 2 GiB。
          </p>
          <p v-if="batchIssue" role="alert">{{ batchIssue }}</p>
          <ElButton :disabled="busy || Boolean(pending)" @click="fileInput?.click()"
            >选择教材文件</ElButton
          >
          <!-- eslint-disable-next-line vue/no-restricted-syntax -- 原生文件选择器由选择教材文件按钮触发。 -->
          <input
            ref="fileInput"
            hidden
            aria-label="教材文件"
            type="file"
            accept="application/pdf,image/png,image/jpeg"
            multiple
            :disabled="busy || Boolean(pending)"
            @change="choose"
          />
        </div>
        <ol v-if="files.length" class="upload-order" aria-label="原件顺序">
          <li v-for="(file, index) in files" :key="file.name + index">
            <span
              >{{ index + 1 }}. {{ file.name
              }}<small v-if="issues[index]" role="alert">{{ issues[index] }}</small></span
            >
            <ElButton :disabled="busy || !!pending || index === 0" @click="moveFile(index, -1)">
              上移
            </ElButton>
            <ElButton
              :disabled="busy || !!pending || index === files.length - 1"
              @click="moveFile(index, 1)"
            >
              下移
            </ElButton>
            <ElButton
              :disabled="busy || !!pending"
              link
              type="danger"
              @click="files.splice(index, 1)"
              >移除</ElButton
            >
          </li>
        </ol>
        <p v-if="progress" role="status">{{ progress }}</p>
        <p v-if="error" role="alert">{{ error }}</p>
        <div class="material-actions">
          <ElButton :disabled="busy || Boolean(pending)" @click="cancelEdit"> 取消 </ElButton>
          <ElButton
            type="primary"
            native-type="submit"
            :disabled="
              busy ||
              (!pending &&
                (!domainNames.has(domain) ||
                  (appending
                    ? !files.length || !!batchIssue
                    : !title.trim() || (!course && !chosenCourse))))
            "
          >
            {{
              pending
                ? resend
                  ? '继续本次登记'
                  : '核对登记结果'
                : appending
                  ? '导入原件'
                  : '绑定教材'
            }}
          </ElButton>
        </div>
      </form>
    </ElDialog>
    <DomainCreateDialog
      ref="domainDialog"
      :session="session"
      select-on-save
      @saved="selectCreatedDomain"
    />
  </section>
</template>

<style scoped>
.original-items :deep(.el-table__header th) {
  height: var(--admin-hit);
}
@media (max-width: 959px) {
  .original-items :deep(.el-table__header th) {
    height: 60px;
  }
}
.material-launch {
  display: grid;
  place-items: center;
  align-content: center;
  min-height: 360px;
  gap: 16px;
}
.material-launch h2,
.material-launch p {
  margin: 0;
}
.material-launch svg {
  color: var(--el-color-primary);
}
.material-launch p,
.book-block,
.catalog-paper small {
  color: var(--el-text-color-secondary);
}
.catalog-paper small,
.upload-order small {
  display: block;
  font-size: 13px;
  line-height: 20px;
}
.book-title h2,
.upload-order li span {
  min-width: 0;
  overflow-wrap: anywhere;
}
.upload-order li span {
  flex: 1;
}
.upload-order li {
  display: flex;
  align-items: center;
  padding: 10px 0;
}
.upload-order {
  max-height: 36dvh;
  overflow: auto;
  padding: 0;
}
.material-detail {
  display: grid;
  grid-template-columns: 90px minmax(0, 1fr);
  gap: 12px;
}
.material-detail dd,
.material-detail ol {
  margin: 0;
  overflow-wrap: anywhere;
}
.material-detail ol {
  padding-left: 24px;
  overflow: auto;
  max-height: 34dvh;
}
.material-workspace .textbook-filters {
  display: grid;
  grid-template-columns: auto minmax(100px, 180px) auto minmax(140px, 1fr) auto;
  align-items: center;
  gap: 8px;
}
.textbook-filters :deep(.el-select__wrapper) {
  min-height: var(--admin-control);
}
.material-workspace .textbook-filters :deep(.el-input) {
  width: 100%;
}
.book-search-actions {
  display: flex;
  align-items: center;
  gap: 8px;
}
.book-search-actions .el-button {
  margin: 0;
}
.original-items :deep(.el-table__body .cell small) {
  margin-top: 4px;
}
@media (max-width: 959px) {
  .material-workspace .textbook-filters {
    grid-template-columns: auto 98px auto minmax(0, 1fr);
  }
  .book-search-actions {
    grid-column: 1/-1;
  }
  .book-search-actions .toolbar-end {
    margin-left: auto;
  }
}
.originals {
  height: max(420px, calc(100dvh - var(--admin-topbar-height) - 48px));
  grid-template-rows: auto minmax(0, 1fr);
  display: grid;
  gap: 16px;
  min-width: 0;
  grid-template-columns: minmax(0, 1fr);
}
.book-title {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 16px;
}
.book-title span {
  flex: none;
}
.originals .el-empty {
  min-height: 300px;
}
.upload-domain {
  display: grid;
  grid-template-columns: minmax(0, 1fr) auto;
  gap: 12px;
  align-items: end;
}
.textbook-filters input,
.textbook-filters select {
  flex: 1 1 10rem;
  min-width: 0;
}
.material-actions,
.material-list li {
  display: flex;
  align-items: center;
  gap: 12px;
  flex-wrap: wrap;
}
.material-actions h3 {
  margin-right: auto;
}
.material-list {
  padding: 0;
  list-style: none;
  margin: 12px 0 0;
}
.material-list li {
  padding: 8px 0;
  border-top: 1px solid var(--el-border-color-light);
}
.material-list span {
  margin-left: auto;
  color: var(--el-text-color-secondary);
}
.course-book {
  color: var(--el-text-color-secondary);
  font-size: 14px;
  margin: 4px 0 16px;
}
.material-workspace > .editor-tabs {
  margin: 20px 0 16px;
}
</style>
