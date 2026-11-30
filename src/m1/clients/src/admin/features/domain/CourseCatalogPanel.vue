<script setup lang="ts">
// 按领域维护课程目录，打开课程时将名称传给外层导航。
import { ref, onMounted } from 'vue';
import {
  ElButton,
  ElDialog,
  ElInput,
  ElEmpty,
  ElMessageBox,
  ElTable,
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
  name = ref(''),
  dialog = ref(false),
  busy = ref(false),
  loading = ref(true),
  error = ref('');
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
        course_id: row?.course_id ?? crypto.randomUUID(),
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
    <p v-if="error" role="alert">{{ error }}</p>
    <template v-if="!current">
      <header>
        <div>
          <h2>课程</h2>
          <small>同一领域下，不同教材版本可分别开设课程。</small>
        </div>
        <ElButton
          type="primary"
          @click="
            name = '';
            dialog = true;
          "
          >创建课程</ElButton
        >
      </header>
      <p v-if="loading" role="status">正在读取课程…</p>
      <ElTable v-else-if="rows.length" class="admin-list-table" :data="rows" row-key="course_id">
        <ElTableColumn label="课程名称" min-width="126"
          ><template #default="{ row }"
            ><ElButton link type="primary" @click="selectCourse(row as Course)">{{
              row.name
            }}</ElButton></template
          ></ElTableColumn
        >
        <ElTableColumn label="绑定教材" min-width="126"
          ><template #default="{ row }">{{
            row.textbook_title ?? '待绑定'
          }}</template></ElTableColumn
        >
        <ElTableColumn label="操作" width="104"
          ><template #default="{ row }"
            ><ElButton link :disabled="!!row.textbook_id || busy" @click="save(row as Course)"
              >删除</ElButton
            ></template
          ></ElTableColumn
        ></ElTable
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
    <ElDialog v-model="dialog" title="创建课程" width="min(440px,94vw)" append-to-body
      ><form @submit.prevent="save()">
        <label
          >课程名称<ElInput
            v-model="name"
            maxlength="120"
            placeholder="例如：六年级数学上册（北师大版）"
        /></label>
        <p v-if="error" role="alert">{{ error }}</p>
      </form>
      <template #footer
        ><ElButton @click="dialog = false">取消</ElButton
        ><ElButton type="primary" :disabled="!name.trim() || busy" @click="save()"
          >创建</ElButton
        ></template
      ></ElDialog
    >
  </section>
</template>
<style scoped>
.course-pane {
  background: white;
  border: 1px solid var(--el-border-color-light);
  border-radius: 8px;
  padding: 24px;
  margin-block: 20px;
}
.course-pane.opened {
  background: transparent;
  border: 0;
  padding: 0;
  margin: 0;
}
.opened h1 {
  margin: 6px 0 4px;
}
.course-pane header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 16px;
  margin-bottom: 20px;
}
.course-pane h2 {
  margin: 6px 0;
  font-size: 20px;
}
.course-pane small {
  color: var(--el-text-color-secondary);
}
</style>
