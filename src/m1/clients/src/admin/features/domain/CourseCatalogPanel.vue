<script setup lang="ts">
// 按领域维护课程目录，打开课程时将名称传给外层导航。
import { Plus, Search } from '@lucide/vue';
import { useMediaQuery, useElementSize } from '@vueuse/core';
import { catalogTime, showNote, allowDiscard } from './catalogDisplay';
import PagedTable from '../PagedTable.vue';
import RecordId from '../RecordId.vue';
import { computed, ref, onMounted } from 'vue';
import { ElButton, ElDialog, ElInput, ElMessageBox, ElTableColumn } from 'element-plus';
import { ApiError, get, post } from '../../../shared/api/http';
import type { components } from '../../../../../contracts/generated/http/schema';
import type { DomainSession } from './api';
import TextbookWorkspace from '../materials/TextbookWorkspace.vue';
type Course = components['schemas']['CourseRow'];
const props = defineProps<{ session: DomainSession; domain: string; domainName: string }>();
const toolbar = ref<HTMLElement>();
const { width } = useElementSize(toolbar);
const portrait = useMediaQuery('(max-width:959px)');
const page = ref(1);
const readError = ref('');
const rows = ref<Course[]>([]),
  current = ref<Course>(),
  search = ref(''),
  remark = ref(''),
  editing = ref<Course>(),
  name = ref(''),
  dialog = ref(false),
  busy = ref(false),
  loading = ref(true),
  error = ref('');
const original = ref<components['schemas']['SaveCourse']>();
const visible = computed(() =>
  rows.value.filter((row) =>
    (row.name + ' ' + row.course_id).toLowerCase().includes(search.value.trim().toLowerCase()),
  ),
);
async function closeEditor() {
  if (busy.value) return;
  if (original.value) {
    if (await allowDiscard(true)) dialog.value = false;
    return;
  }
  const dirty =
    name.value !== (editing.value?.name ?? '') || remark.value !== (editing.value?.remark ?? '');
  if (!dirty || (await allowDiscard())) dialog.value = false;
}
function open(row?: Course) {
  if (original.value) {
    dialog.value = true;
    return;
  }
  editing.value = row;
  name.value = row?.name ?? '';
  remark.value = row?.remark ?? '';
  error.value = '';
  dialog.value = true;
}
const emit = defineEmits<{ open: [string] }>();
function selectCourse(course?: Course) {
  current.value = course;
  emit('open', course?.name ?? '');
}
defineExpose({ selectCourse });
async function load() {
  loading.value = true;
  readError.value = '';
  try {
    rows.value = await get('/api/m1/course-catalog', {
      session: props.session,
      query: { domain: props.domain },
    });
    if (current.value)
      current.value = rows.value.find((row) => row.course_id === current.value?.course_id);
  } catch (e) {
    readError.value = (e as Error).message;
  } finally {
    loading.value = false;
  }
}
onMounted(load);
// 保存接口没有独立收据。回包不明时只重读同一课程，原稿保持只读。
async function reconcile() {
  const command = original.value;
  if (!command || busy.value) return;
  busy.value = true;
  try {
    await load();
    if (readError.value) {
      error.value = '暂时查不到结果，请稍后重新核对。';
      return;
    }
    const saved = rows.value.find((item) => item.course_id === command.course_id);
    const matches = command.deleted
      ? !saved
      : saved?.name === command.name && saved.remark === command.remark;
    if (!matches) {
      error.value = '暂时没有查到匹配结果，请稍后重新核对。';
      return;
    }
    original.value = undefined;
    error.value = '';
    dialog.value = false;
  } finally {
    busy.value = false;
  }
}
async function save(row?: Course) {
  if (busy.value || original.value || (!row && !name.value.trim())) return;
  if (row) {
    try {
      await ElMessageBox.confirm(
        row.name +
          ' · 课程 ID ' +
          row.course_id +
          '。删除后，课程将从所属领域的课程列表移除。其他课程不受影响，当前页面无法撤销。',
        '删除课程',
        {
          type: 'warning',
          confirmButtonText: '删除课程',
          cancelButtonText: '取消',
        },
      );
    } catch {
      return;
    }
  }
  busy.value = true;
  error.value = '';
  const command = {
    domain_id: props.domain,
    course_id: row?.course_id ?? editing.value?.course_id ?? crypto.randomUUID(),
    remark: row?.remark ?? remark.value.trim(),
    name: row?.name ?? name.value.trim(),
    deleted: !!row,
    request_id: crypto.randomUUID(),
  };
  try {
    await post('/api/m1/course-catalog', command, { session: props.session });
    dialog.value = false;
    await load();
  } catch (e) {
    if (e instanceof ApiError && e.status < 500 && e.status !== 408) error.value = e.message;
    else {
      original.value = command;
      error.value = '没有收到保存结果，请先核对本次操作。';
    }
  } finally {
    busy.value = false;
  }
}
</script>
<template>
  <section class="course-pane" :class="{ opened: !!current }">
    <p v-if="error && !dialog" role="alert">
      {{ error }}
      <ElButton v-if="original" :disabled="busy" @click="reconcile">查询保存结果</ElButton>
    </p>
    <section v-if="!current" class="catalog-paper">
      <h3>课程</h3>
      <div ref="toolbar" class="admin-list-toolbar">
        <label for="course-search">课程名称或 ID</label>
        <ElInput
          id="course-search"
          v-model="search"
          :prefix-icon="Search"
          clearable
          placeholder="搜索课程名称或 ID"
        />
        <ElButton link type="primary" @click="search = ''">重置</ElButton>
        <ElButton type="primary" :disabled="!!original" @click="open()"
          ><Plus :size="16" />创建课程</ElButton
        >
      </div>
      <p v-if="loading" role="status">正在读取课程…</p>
      <p v-else-if="readError" role="alert">
        {{ readError }}<ElButton @click="load">重新读取</ElButton>
      </p>
      <PagedTable
        v-else
        v-model:page="page"
        aria-label="课程列表"
        class="admin-list-table"
        :filter-key="search"
        :data="visible"
        row-key="course_id"
        empty-text="没有匹配的课程"
      >
        <template #empty>
          <span v-if="!rows.length">还没有课程，可从右上角创建课程。</span>
          <template v-else
            >没有匹配的课程
            <ElButton link type="primary" @click="search = ''">清除搜索条件</ElButton></template
          >
        </template>
        <ElTableColumn label="课程 ID" width="126">
          <template #header>课程 ID<small v-if="portrait">创建时间</small></template>
          <template #default="{ row }"
            ><RecordId :id="row.course_id" /><small v-if="portrait">{{
              catalogTime(row.created_at)
            }}</small></template
          >
        </ElTableColumn>
        <ElTableColumn label="课程名称" min-width="126"
          ><template #default="{ row }"
            ><ElButton link type="primary" @click="selectCourse(row as Course)">{{
              row.name
            }}</ElButton></template
          ></ElTableColumn
        >
        <ElTableColumn v-if="!portrait" label="创建时间" width="166"
          ><template #default="{ row }">{{ catalogTime(row.created_at) }}</template></ElTableColumn
        >
        <ElTableColumn label="绑定教材" :width="Math.max(126, Math.round(width * 0.21))"
          ><template #default="{ row }">{{
            row.textbook_title ?? '未绑定'
          }}</template></ElTableColumn
        >
        <ElTableColumn label="备注" :width="Math.max(110, Math.round(width * 0.17))"
          ><template #default="{ row }"
            ><div class="memo">{{ row.remark || '—' }}</div>
            <ElButton
              v-if="row.remark?.length > 14"
              link
              type="primary"
              @click="showNote(row.remark)"
              >查看完整备注</ElButton
            ></template
          ></ElTableColumn
        >
        <ElTableColumn label="操作" width="130" align="right"
          ><template #default="{ row }"
            ><ElButton
              link
              type="primary"
              :disabled="busy || !!original"
              @click="open(row as Course)"
              >编辑</ElButton
            ><ElButton
              link
              type="danger"
              :disabled="!!row.textbook_id || busy || !!original"
              @click="save(row as Course)"
              >删除</ElButton
            ><small v-if="row.textbook_id">已绑定，不可删除</small></template
          ></ElTableColumn
        ></PagedTable
      >
    </section>
    <template v-else>
      <TextbookWorkspace
        :key="current.course_id"
        :session="session"
        :course="current"
        @changed="load"
      />
    </template>
    <ElDialog
      v-model="dialog"
      :close-on-click-modal="false"
      :before-close="closeEditor"
      class="admin-form-dialog"
      :title="editing ? '编辑课程' : '创建课程'"
      width="min(440px,94vw)"
      append-to-body
      ><form @submit.prevent="save()">
        <p>
          所属领域&emsp;<strong>{{ domainName }}</strong>
        </p>
        <label
          >课程名称<ElInput
            v-model="name"
            :disabled="busy || !!original"
            maxlength="120"
            placeholder="例如：六年级数学上册（北师大版）"
        /></label>
        <label
          >备注<ElInput
            v-model="remark"
            :disabled="busy || !!original"
            type="textarea"
            :rows="3"
            maxlength="500"
            show-word-limit
            placeholder="选填"
        /></label>
        <p v-if="error" role="alert">{{ error }}</p>
      </form>
      <template #footer
        ><ElButton :disabled="busy" @click="closeEditor">取消</ElButton
        ><ElButton v-if="original" type="primary" :disabled="busy" @click="reconcile"
          >查询保存结果</ElButton
        ><ElButton v-else type="primary" :disabled="!name.trim() || busy" @click="save()">{{
          editing ? '保存修改' : '创建课程'
        }}</ElButton></template
      ></ElDialog
    >
  </section>
</template>
<style scoped>
.course-pane:not(.opened) {
  margin-top: 16px;
}
.catalog-paper h3 {
  margin: 0 0 16px;
  font-size: 16px;
  line-height: 24px;
}
</style>
