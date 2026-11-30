<script setup lang="ts">
// 管理各类活动的教学指引，已发布指引的修改另存为同系列的新版本。
import {
  ElMessageBox,
  ElButton,
  ElDialog,
  ElInput,
  ElTag,
  ElTable,
  ElTableColumn,
} from 'element-plus';
import { computed, ref } from 'vue';
import type { DomainSession } from '../domain/api';
import { get, post } from '../../../shared/api/http';
import type { components } from '../../../../../contracts/generated/http/schema';
import PromptText from './PromptText.vue';
import { activities, statusNames, type Activity, type Guide } from './promptPreview';

const props = defineProps<{ session: DomainSession }>();
const guides = ref<components['schemas']['GuideRow'][]>([]);
const saving = ref(false);
const failure = ref('');
async function load() {
  guides.value = await get('/api/m1/activity-guides', { session: props.session });
}
void load().catch((e) => {
  failure.value = e.message;
});
async function persist(data: Guide) {
  if (saving.value) return false;
  saving.value = true;
  failure.value = '';
  try {
    await post(
      '/api/m1/activity-guides',
      {
        ...data,
        request_id: crypto.randomUUID(),
        expected_event: guides.value.find((row) => row.id === data.id)?.source_event_id ?? null,
      },
      { session: props.session },
    );
    await load();
    return true;
  } catch (e) {
    failure.value = (e as Error).message;
    return false;
  } finally {
    saving.value = false;
  }
}
const kind = ref<Activity>('explanation');
const label = computed(() => activities.find((entry) => entry.id === kind.value)!.name);
const rows = computed(() => guides.value.filter((entry) => entry.activity === kind.value));
const opened = ref(false);
const mode = ref<'read' | 'edit'>('read');
const selected = ref<Guide>();
const formName = ref('');
const body = ref('');
const preview = ref(false);
const notice = ref('');

function show(row?: Guide, editing = false) {
  selected.value = row;
  formName.value = row?.name ?? '';
  body.value = row?.body ?? '';
  preview.value = false;
  mode.value = editing ? 'edit' : 'read';
  notice.value = '';
  opened.value = true;
}
// 原草稿可以继续编辑，编辑已发布内容则要为同系列分配新版本。
const draftVersion = computed(() => {
  const row = selected.value;
  if (!row || row.status === 'draft') return row?.version ?? 1;
  return (
    1 +
    Math.max(
      ...guides.value.filter((entry) => entry.family === row.family).map((entry) => entry.version),
    )
  );
});
const canSave = computed(() => formName.value.trim() && body.value.trim());

async function save(status: 'draft' | 'published') {
  if (!canSave.value) return;
  const source = selected.value;
  const row: Guide = {
    id: source?.status === 'draft' ? source.id : crypto.randomUUID(),
    family: source?.family ?? crypto.randomUUID(),
    activity: kind.value,
    name: formName.value.trim(),
    body: body.value.trim(),
    version: draftVersion.value,
    status,
  };
  if (!(await persist(row))) return;
  opened.value = false;
  notice.value =
    row.name +
    ' · v' +
    row.version +
    (status === 'draft' ? ' 已存为草稿。' : ' 已发布，可在目标中选择。');
}

async function confirmed(message: string, action: string) {
  try {
    await ElMessageBox.confirm(message, action, {
      confirmButtonText: action,
      cancelButtonText: '取消',
      type: 'warning',
    });
    return true;
  } catch {
    return false;
  }
}
async function close(done: () => void) {
  const dirty =
    mode.value === 'edit' &&
    (body.value !== (selected.value?.body ?? '') ||
      formName.value !== (selected.value?.name ?? ''));
  if (!dirty || (await confirmed('放弃尚未保存的修改？', '放弃修改'))) done();
}
async function remove(row: Guide) {
  if (row.status === 'retired') return;
  const draft = row.status === 'draft';
  if (
    !(await confirmed(
      draft ? '删除这份草稿？' : '停用这个版本？已有选择保留，新目标将不能再选用。',
      draft ? '删除草稿' : '停用版本',
    ))
  )
    return;
  const { id, family, activity, name, version, body } = row;
  if (
    !(await persist({
      id,
      family,
      activity,
      name,
      version,
      body,
      status: draft ? 'deleted' : 'retired',
    }))
  )
    return;
  notice.value = row.name + ' · v' + row.version + (draft ? ' 已删除。' : ' 已停用。');
}
</script>

<template>
  <section class="admin-editor guides" aria-label="交互活动">
    <nav class="admin-crumb" aria-label="面包屑"><span aria-current="page">交互活动</span></nav>
    <p v-if="failure && !opened" role="alert">{{ failure }}</p>
    <nav class="editor-tabs" aria-label="活动类型">
      <ElButton
        v-for="entry in activities"
        :key="entry.id"
        :aria-pressed="kind === entry.id"
        @click="
          kind = entry.id;
          notice = '';
        "
      >
        {{ entry.name }}
      </ElButton>
    </nav>
    <section class="editor-panel">
      <header class="editor-row">
        <h2>{{ label }} Prompt</h2>
        <ElButton type="primary" @click="show(undefined, true)">新建 Prompt</ElButton>
      </header>
      <p v-if="notice" role="status">{{ notice }}</p>
      <ElTable
        v-if="rows.length"
        class="admin-list-table"
        :aria-label="label + ' Prompt 列表'"
        :data="rows"
        row-key="id"
      >
        <ElTableColumn label="Prompt 名称" min-width="126"
          ><template #default="{ row }">{{ row.name }}</template></ElTableColumn
        >
        <ElTableColumn label="版本" width="84"
          ><template #default="{ row }">v{{ row.version }}</template></ElTableColumn
        >
        <ElTableColumn label="状态" min-width="126"
          ><template #default="{ row }"
            ><ElTag
              :type="
                row.status === 'published' ? 'success' : row.status === 'draft' ? 'warning' : 'info'
              "
              >{{ statusNames[(row as Guide).status] }}</ElTag
            ></template
          ></ElTableColumn
        >
        <ElTableColumn label="操作" min-width="168"
          ><template #default="{ row }"
            ><div class="admin-row-actions">
              <ElButton link type="primary" @click="show(row as Guide)">查看</ElButton>
              <ElButton link type="primary" @click="show(row as Guide, true)">编辑</ElButton>
              <ElButton
                v-if="row.status !== 'retired'"
                link
                type="danger"
                @click="remove(row as Guide)"
              >
                {{ row.status === 'draft' ? '删除' : '停用' }}
              </ElButton>
            </div></template
          ></ElTableColumn
        ></ElTable
      >
      <p v-else class="editor-empty">还没有{{ label }} Prompt。</p>
    </section>
    <ElDialog
      v-model="opened"
      :title="mode === 'read' ? selected?.name : selected ? '编辑 Prompt' : '新建 Prompt'"
      width="min(720px, 94vw)"
      top="6vh"
      :before-close="close"
      :close-on-click-modal="false"
      destroy-on-close
    >
      <p class="guide-meta">
        {{ label }} · v{{ mode === 'read' ? selected?.version : draftVersion }}
        <template v-if="mode === 'read' && selected">
          · {{ statusNames[selected.status] }}</template
        >
        <template v-else-if="selected && selected.status !== 'draft'"> · 将保存为新版本</template>
      </p>
      <PromptText v-if="mode === 'read'" :body="body" />
      <div v-else class="guide-editor">
        <label
          >Prompt 名称<ElInput v-model="formName" maxlength="100" placeholder="输入名称"
        /></label>
        <div class="editor-row">
          <label for="activity-prompt-body">正文</label
          ><ElButton link @click="preview = !preview">{{
            preview ? '继续编辑' : '预览正文'
          }}</ElButton>
        </div>
        <PromptText v-if="preview" :body="body" />
        <ElInput
          v-else
          id="activity-prompt-body"
          v-model="body"
          type="textarea"
          :rows="12"
          placeholder="写下活动目标、方法及边界，可用 ## 标记小标题。"
        />
      </div>
      <p v-if="failure" role="alert">{{ failure }}</p>
      <template #footer>
        <ElButton @click="close(() => (opened = false))">{{
          mode === 'read' ? '关闭' : '取消'
        }}</ElButton>
        <template v-if="mode === 'edit'">
          <ElButton :disabled="!canSave || saving" @click="save('draft')">保存草稿</ElButton>
          <ElButton type="primary" :disabled="!canSave || saving" @click="save('published')"
            >发布版本</ElButton
          >
        </template>
      </template>
    </ElDialog>
  </section>
</template>

<style scoped>
.guides > .editor-tabs {
  margin: 18px 0 16px;
}
.review-note,
.guide-meta {
  color: var(--el-text-color-secondary);
  font-size: 13px;
}
.guide-meta {
  margin: 0 0 18px;
}
.guides .el-table {
  margin-top: 16px;
}
.guide-editor {
  display: grid;
  gap: 8px;
}
.guide-editor label {
  display: grid;
  gap: 6px;
}
.guide-editor .editor-row {
  margin-top: 8px;
}
:deep(.el-dialog__body) {
  max-height: 62vh;
  overflow: auto;
}
</style>
