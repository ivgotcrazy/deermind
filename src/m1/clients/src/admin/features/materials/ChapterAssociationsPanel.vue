<script setup lang="ts">
// 维护章节引用的任务及方法版本，按当前章节查询关联结果。
import PagedTable from '../PagedTable.vue';
import {
  ElButton,
  ElCheckbox,
  ElCheckboxGroup,
  ElDialog,
  ElOption,
  ElSelect,
  ElTableColumn,
} from 'element-plus';
import { computed, onBeforeUnmount, onMounted, ref, watch } from 'vue';
import type { components } from '../../../../../contracts/generated/http/schema';
import { get, post } from '../../../shared/api/http';
import type { DomainSession } from '../domain/api';
import type { MaterialDetail } from './api';

type Schema = components['schemas'];
type Chapter = { chapter_id: string; title: string };
const { material, session } = defineProps<{ material: MaterialDetail; session: DomainSession }>();
const lifecycle = new AbortController();
const book = material.textbook.textbook_id;
const domain = material.textbook.domain_id;
const opts = { session, signal: lifecycle.signal };
const endpoint = '/api/m1/textbooks/{textbook_id}/chapters/{chapter_id}/associations';
const selectedChapter = ref('');
const selectedTask = ref('');
const selectedMethods = ref<string[]>([]);
const sections = ref<Chapter[]>([]);
const tasks = ref<Schema['MemberRow'][]>([]);
const methods = ref<Schema['SolutionRef'][]>([]);
const methodNames = ref<Record<string, string>>({});
const associations = ref<Schema['ChapterAssociationView'][]>([]);
const editing = ref<Schema['ChapterAssociationView']>();
const dialog = ref(false);
const error = ref('');
const busy = ref(false);
let reading = 0;
const params = computed(() => ({ textbook_id: book, chapter_id: selectedChapter.value }));
const taskRef = computed(
  () =>
    editing.value?.task_ref ??
    tasks.value.find((task) => task.object_ref.object_id === selectedTask.value)?.object_ref,
);
const solutionKey = (method: Schema['SolutionRef']) => method.object_id + ':' + method.version;

function displayError(cause: unknown) {
  if (!lifecycle.signal.aborted)
    error.value = cause instanceof Error ? cause.message : '暂时无法读取章节关联。';
}

async function readAssociations() {
  const version = ++reading;
  associations.value = [];
  if (!selectedChapter.value) return;
  try {
    const found: Schema['ChapterAssociationView'][] = [];
    let cursor: string | undefined;
    do {
      const rows = await get(endpoint, {
        ...opts,
        params: params.value,
        query: { limit: 100, cursor },
      });
      if (version !== reading) return;
      found.push(...rows.items);
      cursor = rows.next_cursor ?? undefined;
    } while (cursor);
    associations.value = found;
  } catch (cause) {
    if (version === reading) displayError(cause);
  }
}

async function load() {
  try {
    const [contents, definitions] = await Promise.all([
      get('/api/m1/material-imports/{import_id}/contents', {
        ...opts,
        params: { import_id: material.textbook.import_id },
        query: { catalog_only: true },
      }),
      get('/api/m1/domains/{domain_id}/objects', {
        ...opts,
        params: { domain_id: domain },
        query: { kinds: ['task', 'solution'], limit: 100 },
      }),
    ]);
    sections.value = contents.chapters as unknown as Chapter[];
    selectedChapter.value = sections.value[0]?.chapter_id ?? '';
    tasks.value = definitions.items.filter((item) => item.object_ref.kind === 'task');
    methodNames.value = Object.fromEntries(
      definitions.items.flatMap((item) =>
        item.object_ref.kind === 'solution' ? [[solutionKey(item.object_ref), item.name]] : [],
      ),
    );
  } catch (cause) {
    displayError(cause);
  }
}

async function refreshMethods() {
  const item = taskRef.value;
  methods.value = [];
  if (!item || item.kind !== 'task') return;
  try {
    const detail = await get('/api/m1/domains/{domain_id}/objects/{object_id}', {
      ...opts,
      params: { domain_id: domain, object_id: item.object_id },
      query: { version: item.version },
    });
    const content = detail.object.content;
    if (taskRef.value?.object_id === item.object_id && 'method_refs' in content)
      methods.value = content.method_refs ?? [];
  } catch (cause) {
    displayError(cause);
  }
}

function open(current?: Schema['ChapterAssociationView']) {
  error.value = '';
  editing.value = current;
  selectedTask.value = current?.task_ref.object_id ?? '';
  selectedMethods.value = current?.method_refs.map(solutionKey) ?? [];
  void refreshMethods();
  dialog.value = true;
}

// 写入绑定看到的关联修订。响应丢失时由同一教材的原请求收据确认是否保存。
async function save(remove?: Schema['ChapterAssociationView']) {
  const current = remove ?? editing.value;
  const task = remove?.task_ref ?? taskRef.value;
  if (!task || task.kind !== 'task' || busy.value) return;
  busy.value = true;
  error.value = '';
  const requestId = crypto.randomUUID();
  const command: Schema['ChapterAssociationCommand'] = {
    request_id: requestId,
    action: remove ? 'remove' : editing.value ? 'update' : 'add',
    task_ref: task,
    association_id: current?.association_ref.id,
    expected_revision: current?.association_ref.revision,
    method_refs: remove
      ? []
      : methods.value.filter((method) => selectedMethods.value.includes(solutionKey(method))),
  };
  try {
    try {
      await post(endpoint, command, { ...opts, params: params.value });
    } catch (cause) {
      const receipt = await get('/api/m1/requests/receipt', {
        ...opts,
        query: {
          action: 'product.save_chapter_association',
          resource_kind: 'textbook',
          resource_id: book,
          request_id: requestId,
        },
      });
      if (receipt.receipt_state !== 'completed') throw cause;
    }
    dialog.value = false;
    await readAssociations();
  } catch (cause) {
    displayError(cause);
  } finally {
    busy.value = false;
  }
}

function taskName(task: Schema['TaskRef']) {
  return (
    tasks.value.find((item) => item.object_ref.object_id === task.object_id)?.name ?? task.object_id
  );
}

watch(selectedChapter, () => void readAssociations());
onMounted(() => void load());
onBeforeUnmount(() => lifecycle.abort());
</script>

<template>
  <section class="editor-panel" aria-label="章节关联">
    <p v-if="!sections.length">采用教材解析结果后，可以为章节添加关联。</p>
    <template v-else>
      <div class="association-heading">
        <label
          >章节
          <ElSelect v-model="selectedChapter">
            <ElOption
              v-for="chapter in sections"
              :key="chapter.chapter_id"
              :value="chapter.chapter_id"
              :label="chapter.title"
            /> </ElSelect
        ></label>
        <ElButton type="primary" :disabled="busy" @click="open()">添加关联</ElButton>
      </div>
      <PagedTable
        v-if="associations.length"
        class="admin-list-table"
        :filter-key="selectedChapter"
        :data="associations"
        row-key="association_ref.id"
      >
        <ElTableColumn label="任务" min-width="126"
          ><template #default="{ row }">{{ taskName(row.task_ref) }}</template></ElTableColumn
        >
        <ElTableColumn label="本章采用的方法" min-width="126"
          ><template #default="{ row }">{{
            (row as Schema['ChapterAssociationView']).method_refs
              .map((method) => methodNames[solutionKey(method)] ?? method.object_id)
              .join('、')
          }}</template></ElTableColumn
        >
        <ElTableColumn label="操作" min-width="168"
          ><template #default="{ row }"
            ><div class="admin-row-actions">
              <ElButton
                link
                type="primary"
                :disabled="busy"
                @click="open(row as Schema['ChapterAssociationView'])"
              >
                编辑
              </ElButton>
              <ElButton
                link
                type="danger"
                :disabled="busy"
                @click="save(row as Schema['ChapterAssociationView'])"
              >
                取消关联
              </ElButton>
            </div></template
          ></ElTableColumn
        ></PagedTable
      >
      <p v-else>本章还没有关联任务。</p>
    </template>
    <p v-if="error && !dialog" role="alert">{{ error }}</p>
    <ElDialog
      v-model="dialog"
      class="admin-form-dialog"
      :title="editing ? '编辑关联' : '添加关联'"
      :show-close="false"
      :close-on-click-modal="false"
      width="min(560px, 94vw)"
    >
      <form @submit.prevent="save()">
        <label v-if="!editing"
          >任务
          <ElSelect
            v-model="selectedTask"
            aria-label="任务"
            required
            @change="
              selectedMethods = [];
              refreshMethods();
            "
          >
            <ElOption value="" label="请选择任务" />
            <ElOption
              v-for="task in tasks"
              :key="task.object_ref.object_id"
              :value="task.object_ref.object_id"
              :label="task.name"
            />
          </ElSelect>
        </label>
        <fieldset :disabled="busy">
          <legend>本章采用的方法</legend>
          <p v-if="taskRef && !methods.length">此任务还没有可选方法。</p>
          <ElCheckboxGroup v-model="selectedMethods" :disabled="busy"
            ><ElCheckbox
              v-for="method in methods"
              :key="solutionKey(method)"
              :value="solutionKey(method)"
              >{{ methodNames[solutionKey(method)] ?? method.object_id }}</ElCheckbox
            ></ElCheckboxGroup
          >
        </fieldset>
        <p v-if="error" role="alert">{{ error }}</p>
        <footer class="editor-footer">
          <ElButton :disabled="busy" @click="dialog = false"> 取消</ElButton
          ><ElButton type="primary" native-type="submit" :disabled="busy || !selectedMethods.length"
            >保存</ElButton
          >
        </footer>
      </form>
    </ElDialog>
  </section>
</template>

<style scoped>
.association-heading {
  display: flex;
  flex-wrap: wrap;
  margin-bottom: 16px;
  align-items: end;
  justify-content: space-between;
  gap: 1rem;
}
.association-heading label {
  min-width: min(100%, 16rem);
}
</style>
