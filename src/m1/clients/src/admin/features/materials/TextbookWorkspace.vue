<script setup lang="ts">
import PagedTable from '../PagedTable.vue';
import { Library, LayoutPanelLeft, Files, BookOpen, Network, BookMarked } from '@lucide/vue';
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
const deleteDialog = ref(false);
const editionView = ref<InstanceType<typeof EditionWorkspace>>();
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
  params.has('bank_tree')
    ? 'bank'
    : params.has('extraction')
      ? 'model'
      : params.has('tree')
        ? 'work'
        : 'files',
);

const deleting = ref(false);
const deletingBook = ref<MaterialDetail>();
const deleteError = ref('');
let deleteRequest: string | undefined;
const title = ref('');
const domain = ref('');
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
    const found: TextbookRow[] = [];
    let cursor: string | undefined;
    do {
      const response = await listTextbooks(
        session,
        { name: filter.value.trim(), domain_id: domainFilter.value || undefined, cursor },
        request.signal,
      );
      if (request.signal.aborted) return;
      found.push(...response.items);
      cursor = response.next_cursor ?? undefined;
    } while (cursor);
    books.value = found;
  } catch (cause) {
    if (!request.signal.aborted) listError.value = message(cause, '无法读取教材列表。');
  } finally {
    if (!request.signal.aborted) loadingBooks.value = false;
  }
}
watch([domainFilter, filter], () => void loadBooks());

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
      const receipt = await get('/api/m1/requests/receipt', {
        ...opts,
        query: {
          action: 'product.delete_material_import',
          resource_kind: 'material_import',
          resource_id: book.textbook.import_id,
          request_id: deleteRequest,
        },
      });
      if (receipt.receipt_state !== 'completed') throw cause;
    }
    deleteDialog.value = false;
    selected.value = undefined;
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
    await read(id, cursor);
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
  domain.value = append
    ? (selected.value?.textbook.domain_id ?? '')
    : (course?.domain_id ?? domainFilter.value);
  beginningOrder.value = append ? (selected.value?.sources.at(-1)?.order ?? 0) + 1 : 1;
  files.value = [];
  if (fileInput.value) fileInput.value.value = '';
  dialog.value = true;
}

function choose(event: Event) {
  const input = event.target;
  if (input instanceof HTMLInputElement) files.value = Array.from(input.files ?? []);
}

async function store(command: ReceiveCommand, uploadFailures: string[] = []) {
  pending.value = command;
  let result;
  try {
    result = (await receive(session, command)).result;
  } catch (cause) {
    const stored = await readReceipt(session, command);
    if (stored.state === 'rejected') {
      pending.value = undefined;
      throw new Error(stored.error ?? '原件登记被拒绝。', { cause });
    }
    if (!stored.result) {
      if (cause instanceof ApiError && cause.status < 500) pending.value = undefined;
      throw cause;
    }
    result = stored.result;
  }
  pending.value = undefined;
  dialog.value = false;
  const summary = `已登记 ${result.received.length} 份原件。`;
  if (uploadFailures.length || result.failed.length) {
    resultNotice.value =
      summary +
      (uploadFailures.length ? `未上传：${uploadFailures.join('；')}。` : '') +
      (result.failed.length ? `未登记 ${result.failed.length} 份收据。` : '');
  } else {
    ElMessage.success(command.kind === 'domain' ? '教材已创建，可以导入原件。' : summary);
  }
  await loadBooks();
  await read(result.textbook_id);
  emit('changed');
}

async function submit() {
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
      if (!course) throw new Error('请从所属课程绑定教材。');
      await store({
        kind: 'domain',
        scope: chosen.object_ref.object_id,
        body: {
          request_id: crypto.randomUUID(),
          files: [],
          domain_ref: chosen.object_ref,
          course_id: course.course_id,
          title: title.value,
          source: source.value || title.value,
          edition: edition.value || null,
        },
      });
      return;
    }
    if (!files.value.length) throw new Error('请选择教材文件。');
    if (
      files.value.length > 600 ||
      files.value.reduce((sum, file) => sum + file.size, 0) > 2 * 1024 ** 3
    ) {
      throw new Error('一次最多上传 600 份文件且总量不超过 2 GiB。');
    }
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
    await store(
      {
        kind: 'material_import',
        scope: current.textbook.import_id,
        body: { ...command, expected_revision: current.source_revision },
      },
      failed,
    );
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
onMounted(async () => {
  void loadBooks();
  try {
    domains.value = (await listDomains(session, lifecycle.signal)).items;
    const book = course
      ? course.textbook_id
      : new URLSearchParams(window.location.search).get('textbook');
    if (book) {
      await show(book);
      const record = selected.value?.textbook;
      if (!course && record?.domain_id && record.course_id) {
        const courses = await get('/api/m1/course-catalog', {
          session,
          signal: lifecycle.signal,
          query: { domain: record.domain_id },
        });
        linkedCourse.value = courses.find((c) => c.course_id === record.course_id);
      }
    }
  } catch (cause) {
    error.value = message(cause, '无法读取课程教材。');
  }
});
onBeforeUnmount(() => {
  lifecycle.abort();
  listRequest?.abort();
});
</script>

<template>
  <section class="admin-editor material-workspace" aria-label="课程教材">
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
    <p v-if="error && !dialog" role="alert">{{ error }}</p>

    <template v-if="course || selected">
      <Teleport defer to="#course-path">
        <span :aria-current="bookView === 'model' ? undefined : 'page'">{{
          course?.name ?? linkedCourse?.name ?? selected?.textbook.metadata.title
        }}</span>
        <template v-if="bookView === 'model'">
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
      </Teleport>
      <Teleport to="#course-nav">
        <div class="course-card">
          <BookMarked :size="23" /><strong>{{
            course?.name ?? linkedCourse?.name ?? selected?.textbook.metadata.title
          }}</strong>
        </div>
        <nav class="admin-nav-group" aria-label="教材详情视图">
          <p>课程管理</p>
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
      <ElEmpty
        v-if="course && !hasBook"
        :description="course.textbook_id ? '正在读取教材…' : '这门课程尚未绑定教材'"
        :image-size="76"
        ><ElButton v-if="!course.textbook_id" type="primary" @click="open(false)"
          >绑定教材</ElButton
        ></ElEmpty
      >
      <template v-else-if="!hasBook">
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
            placeholder="按教材名称搜索"
          />
          <ElButton type="primary" native-type="submit" :disabled="busy">搜索</ElButton>
          <ElButton class="primary toolbar-end" :disabled="busy" @click="open(false)">
            创建教材
          </ElButton>
        </form>
        <p v-if="listError" role="alert">{{ listError }}</p>
        <PagedTable
          v-if="books.length"
          :loading="loadingBooks"
          class="admin-list-table"
          aria-label="教材列表"
          :filter-key="JSON.stringify([filter, domainFilter])"
          :data="books"
          row-key="textbook_id"
        >
          <ElTableColumn label="教材名称" min-width="126"
            ><template #default="{ row: book }"
              ><ElButton link type="primary" :disabled="busy" @click="show(book.textbook_id)">
                {{ book.metadata.title }}
              </ElButton></template
            ></ElTableColumn
          >
          <ElTableColumn label="所属领域" min-width="126"
            ><template #default="{ row: book }">{{
              domainNames.get(book.domain_id) ?? '领域不可用'
            }}</template></ElTableColumn
          >
          <ElTableColumn label="版次" min-width="126"
            ><template #default="{ row: book }">{{
              book.metadata.edition || '—'
            }}</template></ElTableColumn
          >
          <ElTableColumn label="来源" min-width="126"
            ><template #default="{ row: book }">{{ book.metadata.source }}</template></ElTableColumn
          >
          <ElTableColumn label="导入进度" min-width="126"
            ><template #default="{ row: book }">{{
              stages[(book as TextbookRow).processing]
            }}</template></ElTableColumn
          >
          <ElTableColumn label="操作" min-width="168"
            ><template #default="{ row: book }"
              ><ElButton link type="primary" :disabled="busy" @click="show(book.textbook_id)">
                查看教材
              </ElButton>
              <ElButton link type="danger" :disabled="busy" @click="openDelete(book.textbook_id)"
                >删除</ElButton
              ></template
            ></ElTableColumn
          ></PagedTable
        >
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
      </template>

      <template v-else-if="selected">
        <section v-if="bookView === 'files'" class="originals" aria-label="教材原件">
          <section class="catalog-card">
            <div class="book-title">
              <h2>{{ selected.textbook.metadata.title }}</h2>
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
                  selected.imported_at
                    ? new Date(selected.imported_at).toLocaleString('zh-CN', { hour12: false })
                    : '尚未导入'
                }}</b></span
              >
              <span
                >原件 <b>{{ selected.source_count }} 份</b></span
              >
              <span
                >总页数 <b>{{ selected.total_pages }} 页</b></span
              >
            </div>
          </section>
          <BookOriginal
            v-if="selected.sources.length"
            :key="selected.source_revision"
            :book="selected.textbook.textbook_id"
            :session="session"
          />
          <ElEmpty v-else description="尚未导入教材原件"
            ><ElButton type="primary" @click="open(true)">导入教材</ElButton></ElEmpty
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
      :show-close="false"
      :close-on-click-modal="false"
      width="min(560px, 94vw)"
    >
      <form class="material-form" @submit.prevent="removeImport">
        <p>
          确认删除《{{
            deletingBook?.textbook.metadata.title
          }}》？将同时移除其全部原件，课程保留，可重新绑定教材。
        </p>
        <p v-if="deleteError" role="alert">{{ deleteError }}</p>
        <footer class="editor-footer">
          <ElButton :disabled="deleting" @click="deleteDialog = false"> 取消</ElButton
          ><ElButton type="primary" native-type="submit" :disabled="deleting">确认删除</ElButton>
        </footer>
      </form>
    </ElDialog>
    <ElDialog
      v-model="dialog"
      class="admin-form-dialog"
      :title="appending ? '导入原件' : '创建教材'"
      :show-close="false"
      :close-on-click-modal="false"
      :close-on-press-escape="false"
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
            {{ file.name }}
            <ElButton :disabled="busy || !!pending || index === 0" @click="moveFile(index, -1)">
              上移
            </ElButton>
            <ElButton
              :disabled="busy || !!pending || index === files.length - 1"
              @click="moveFile(index, 1)"
            >
              下移
            </ElButton>
          </li>
        </ol>
        <p v-if="progress" role="status">{{ progress }}</p>
        <p v-if="error" role="alert">{{ error }}</p>
        <div class="material-actions">
          <ElButton :disabled="busy || Boolean(pending)" @click="dialog = false"> 取消 </ElButton>
          <ElButton
            type="primary"
            native-type="submit"
            :disabled="busy || (!pending && !domainNames.has(domain))"
          >
            {{ pending ? '继续本次登记' : appending ? '导入原件' : '创建教材' }}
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
