<script setup lang="ts">
// 按领域维护课程目录，打开课程时将名称传给外层导航。
import PagedTable from '../PagedTable.vue';
import RecordId from '../RecordId.vue';
import { computed, ref, onMounted } from 'vue';
import {
  ElButton,
  ElDialog,
  ElInput,
  ElEmpty,
  ElTabs,
  ElTabPane,
  ElMessageBox,
  ElTableColumn,
} from 'element-plus';
import { get, post } from '../../../shared/api/http';
import type { components } from '../../../../../contracts/generated/http/schema';
import type { DomainSession } from './api';
import TextbookWorkspace from '../materials/TextbookWorkspace.vue';
type Course = components['schemas']['CourseRow'];
const props = defineProps<{ session: DomainSession; domain: string }>();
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
const visible = computed(() =>
  rows.value.filter((row) =>
    (row.name + ' ' + row.course_id).toLowerCase().includes(search.value.trim().toLowerCase()),
  ),
);
function open(row?: Course) {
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
  try {
    rows.value = await get('/api/m1/course-catalog', {
      session: props.session,
      query: { domain: props.domain },
    });
    if (current.value)
      current.value = rows.value.find((row) => row.course_id === current.value?.course_id);
  } catch (e) {
    error.value = (e as Error).message;
  } finally {
    loading.value = false;
  }
}
onMounted(load);
async function save(row?: Course) {
  if (busy.value || (!row && !name.value.trim())) return;
  if (row) {
    try {
      await ElMessageBox.confirm('删除课程「' + row.name + '」？', '删除空课程', {
        type: 'warning',
        confirmButtonText: '删除',
        cancelButtonText: '取消',
      });
    } catch {
      return;
    }
  }
  busy.value = true;
  error.value = '';
  try {
    await post(
      '/api/m1/course-catalog',
      {
        domain_id: props.domain,
        course_id: row?.course_id ?? editing.value?.course_id ?? crypto.randomUUID(),
        remark: row?.remark ?? remark.value.trim(),
        name: row?.name ?? name.value.trim(),
        deleted: !!row,
        request_id: crypto.randomUUID(),
      },
      { session: props.session },
    );
    dialog.value = false;
    await load();
  } catch (e) {
    error.value = (e as Error).message;
  } finally {
    busy.value = false;
  }
}
</script>
<template>
  <section class="course-pane" :class="{ opened: !!current }">
    <p v-if="error && !dialog" role="alert">{{ error }}</p>
    <template v-if="!current">
      <ElTabs model-value="courses"><ElTabPane name="courses" label="课程" /></ElTabs>
      <div class="admin-list-toolbar">
        <label for="course-search">查找课程</label>
        <ElInput id="course-search" v-model="search" clearable placeholder="搜索课程名称或 ID" />
        <ElButton type="primary" @click="open()">创建课程</ElButton>
      </div>
      <p v-if="loading" role="status">正在读取课程…</p>
      <PagedTable
        v-else-if="rows.length"
        class="admin-list-table"
        :filter-key="search"
        :data="visible"
        row-key="course_id"
        empty-text="没有匹配的课程"
      >
        <ElTableColumn label="课程 ID" width="140"
          ><template #default="{ row }"><RecordId :id="row.course_id" /></template
        ></ElTableColumn>
        <ElTableColumn label="课程名称" min-width="126"
          ><template #default="{ row }"
            ><ElButton link type="primary" @click="selectCourse(row as Course)">{{
              row.name
            }}</ElButton></template
          ></ElTableColumn
        >
        <ElTableColumn label="创建时间" width="186"
          ><template #default="{ row }">{{
            new Date(row.created_at).toLocaleString('zh-CN', { hour12: false })
          }}</template></ElTableColumn
        >
        <ElTableColumn label="绑定教材" min-width="126"
          ><template #default="{ row }">{{
            row.textbook_title ?? '待绑定'
          }}</template></ElTableColumn
        >
        <ElTableColumn label="备注" min-width="120" show-overflow-tooltip
          ><template #default="{ row }">{{ row.remark || '—' }}</template></ElTableColumn
        >
        <ElTableColumn label="操作" width="130" fixed="right"
          ><template #default="{ row }"
            ><ElButton link type="primary" :disabled="busy" @click="open(row as Course)"
              >编辑</ElButton
            ><ElButton
              link
              type="danger"
              :disabled="!!row.textbook_id || busy"
              @click="save(row as Course)"
              >删除</ElButton
            ></template
          ></ElTableColumn
        ></PagedTable
      >
      <ElEmpty v-else description="还没有课程，创建后即可绑定教材。" :image-size="68" />
    </template>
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
      class="admin-form-dialog"
      :title="editing ? '编辑课程' : '创建课程'"
      width="min(440px,94vw)"
      append-to-body
      ><form @submit.prevent="save()">
        <label
          >课程名称<ElInput
            v-model="name"
            maxlength="120"
            placeholder="例如：六年级数学上册（北师大版）"
        /></label>
        <label
          >备注<ElInput
            v-model="remark"
            type="textarea"
            :rows="3"
            maxlength="500"
            show-word-limit
            placeholder="选填"
        /></label>
        <p v-if="error" role="alert">{{ error }}</p>
      </form>
      <template #footer
        ><ElButton @click="dialog = false">取消</ElButton
        ><ElButton type="primary" :disabled="!name.trim() || busy" @click="save()">{{
          editing ? '保存' : '创建'
        }}</ElButton></template
      ></ElDialog
    >
  </section>
</template>
<style scoped>
.course-pane:not(.opened) {
  margin-top: 14px;
}
.course-pane :deep(.el-tabs__header) {
  margin-bottom: 0;
}
</style>
