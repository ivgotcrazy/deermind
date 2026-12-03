<script setup lang="ts">
// 编辑教材提取版的知识和教学任务，草稿保存在编辑副本中。
import { computed, ref, toRaw, watch } from 'vue';
import {
  ElButton,
  ElTabs,
  ElTabPane,
  ElInput,
  ElSelect,
  ElOption,
  ElDrawer,
  ElMessageBox,
  ElEmpty,
  ElTag,
} from 'element-plus';
import {
  outline,
  type Edition,
  type BookTypes,
  type BookSession,
} from '../../../shared/book/editions';
import {
  dependents,
  newTask,
  forEditing,
  commandModel,
  withoutTask,
  type Model,
  type Selection,
  type Task,
} from './modelEditing';
import TaskQuestions from './TaskQuestions.vue';
import LegacyTeachingView from './LegacyTeachingView.vue';
import KnowledgeList from './KnowledgeList.vue';

const props = defineProps<{
  edition: Edition;
  tree: Edition;
  courseId: string;
  session: BookSession;
  chapter?: string;
  listHidden?: boolean;
  showReviews?: boolean;
  save?: (value: BookTypes['CapabilityModel']) => Promise<void>;
}>();
const emit = defineEmits<{ source: [string]; review: [string] }>();
function reviewFor(taskKey?: string) {
  return props.edition.reviews?.find(
    (r) => !r.resolution && r.kind !== 'note' && taskKey && r.task_keys?.includes(taskKey),
  );
}
function knowledgeReview(key: string) {
  return reviewFor(model.value?.tasks.find((t) => t.knowledge_key === key)?.key);
}
function openReview(review: ReturnType<typeof reviewFor>) {
  if (review) emit('review', review.key);
}
const model = computed(() => {
  const value = props.edition.teaching;
  return value && !Array.isArray(value) ? forEditing(toRaw(value)) : undefined;
});
const editable = computed(() => props.edition.status === 'draft' && Boolean(props.save));
const tab = ref<Selection['kind']>('knowledge'),
  filter = ref(''),
  taskType = ref(''),
  text = ref('');
const open = ref(false),
  editing = ref(false),
  busy = ref(false),
  error = ref(''),
  fresh = ref(false);
const selected = ref<Selection>(),
  trail = ref<Selection[]>([]),
  draft = ref<Model>();
const data = computed(() => (editing.value ? draft.value : model.value));
const knowledge = computed(() =>
  data.value?.knowledge.find(
    (k) => k.key === selected.value?.key && selected.value.kind === 'knowledge',
  ),
);
const task = computed(() =>
  data.value?.tasks.find((t) =>
    selected.value?.kind === 'tasks'
      ? t.key === selected.value.key
      : t.knowledge_key === knowledge.value?.key,
  ),
);
const nodes = computed(() => outline(props.tree.nodes));
const chapters = computed(() =>
  nodes.value.filter((n) => ['chapter', 'unit', 'section'].includes(n.node.node_kind)),
);
const chapterOf = (id: string) => chapters.value.find((n) => n.node.node_id === id)?.title ?? '';
const nodeLabel = (id: string) => nodes.value.find((n) => n.node.node_id === id)?.title ?? id;
const byNode = computed(() => new Map(props.tree.nodes.map((node) => [node.node_id, node])));
const within = (id: string, parent: string) => {
  let node = byNode.value.get(id);
  while (node) {
    if (node.node_id === parent) return true;
    const next: string | null = node.parent_id;
    node = next ? byNode.value.get(next) : undefined;
  }
  return !parent;
};
const filteredTasks = computed(
  () =>
    model.value?.tasks.filter(
      (t) =>
        (!filter.value ||
          within(t.chapter_id, filter.value) ||
          t.reuse_nodes.some((id) => within(id, filter.value))) &&
        (!taskType.value || t.task_type === taskType.value) &&
        t.name.includes(text.value.trim()),
    ) ?? [],
);
const filteredKnowledge = computed(
  () =>
    model.value?.knowledge.filter(
      (k) =>
        k.name.includes(text.value.trim()) &&
        (!filter.value ||
          model.value?.tasks.some(
            (t) =>
              t.knowledge_key === k.key &&
              (within(t.chapter_id, filter.value) ||
                t.reuse_nodes.some((id) => within(id, filter.value))),
          )),
    ) ?? [],
);
const lookup = (key: string) => data.value?.tasks.find((t) => t.key === key);
const label = (t: Task) => (t.task_type === 'knowledge' ? '知识任务' : '应用任务');
watch(
  () => props.chapter,
  (v) => {
    filter.value = v ?? '';
  },
  { immediate: true },
);
function show(item: Selection, nested = false) {
  if (nested && selected.value) trail.value.push(selected.value);
  else trail.value = [];
  selected.value = item;
  editing.value = false;
  error.value = '';
  open.value = true;
}
function begin() {
  if (!model.value) return;
  draft.value = structuredClone(toRaw(model.value));
  fresh.value = false;
  editing.value = true;
  error.value = '';
}
function create(kind: 'knowledge' | 'composite') {
  begin();
  if (!draft.value) return;
  const chapter = filter.value || chapters.value[0]?.node.node_id || '';
  if (kind === 'knowledge') {
    const k = { key: crypto.randomUUID(), name: '', meaning: '', applicability: '' };
    draft.value.knowledge.push(k);
    draft.value.tasks.push(newTask(chapter, k));
    selected.value = { kind: 'knowledge', key: k.key };
  } else {
    const t = newTask(chapter);
    draft.value.tasks.push(t);
    selected.value = { kind: 'tasks', key: t.key };
  }
  fresh.value = true;
  open.value = true;
  trail.value = [];
}
// 交换两项任务的知识关联，确保原先配对的知识仍有对应任务。
function pairWith(key: string) {
  const a = task.value,
    b = lookup(key);
  if (!a || !b || b.task_type !== 'knowledge' || a.key === b.key) return;
  const previous = b.knowledge_key;
  b.knowledge_key = a.knowledge_key;
  a.knowledge_key = previous;
}
function back() {
  const previous = trail.value.pop();
  if (previous) {
    selected.value = previous;
    editing.value = false;
    error.value = '';
  }
}
async function persist() {
  if (!draft.value || !props.save || busy.value) return;
  if (knowledge.value && fresh.value && task.value?.name === '掌握')
    task.value.name = '掌握' + knowledge.value.name.trim();
  if (
    !task.value?.name.trim() ||
    !task.value.chapter_id ||
    (knowledge.value && !knowledge.value.name.trim())
  ) {
    error.value = '请填写名称并选择章节。';
    return;
  }
  if (task.value.prerequisites.some((d) => !d.task_key || !d.reason.trim())) {
    error.value = '请为每项必备先修选择任务并说明原因。';
    return;
  }
  busy.value = true;
  error.value = '';
  try {
    await props.save(commandModel(draft.value));
    editing.value = false;
    open.value = false;
  } catch (e) {
    error.value = (e as Error).message;
  } finally {
    busy.value = false;
  }
}
// 仍有后续任务依赖本项时，显示需要先调整的引用。
async function removeSelected() {
  if (!model.value || !task.value || !props.save) return;
  const current = task.value;
  const refs = dependents(model.value, current);
  if (refs.length) {
    error.value = '请先调整引用本任务的先修关系：' + refs.map((r) => r.name).join('、');
    return;
  }
  try {
    await ElMessageBox.confirm(
      current.knowledge_key ? '将同时删除知识及其唯一知识任务。' : '将删除任务及其配题关系。',
      '确认删除',
      { confirmButtonText: '删除', cancelButtonText: '取消', type: 'warning' },
    );
  } catch {
    return;
  }
  busy.value = true;
  error.value = '';
  try {
    await props.save(withoutTask(model.value, current));
    open.value = false;
  } catch (e) {
    error.value = (e as Error).message;
  } finally {
    busy.value = false;
  }
}
function cancel() {
  if (fresh.value) open.value = false;
  editing.value = false;
  error.value = '';
}
defineExpose({ show });
</script>
<template>
  <LegacyTeachingView v-if="!model" :edition="edition" />
  <div v-else class="teaching-model">
    <div v-if="!listHidden">
      <ElTabs v-model="tab" aria-label="模型内容"
        ><ElTabPane label="知识" name="knowledge" /><ElTabPane label="任务" name="tasks"
      /></ElTabs>
      <div class="filters">
        <ElInput
          v-model="text"
          clearable
          :placeholder="tab === 'knowledge' ? '搜索知识' : '搜索任务'"
          aria-label="搜索模型内容"
        />
        <ElSelect v-model="filter" clearable filterable placeholder="全部章节" aria-label="筛选章节"
          ><ElOption
            v-for="c in chapters"
            :key="c.node.node_id"
            :value="c.node.node_id"
            :label="c.title"
        /></ElSelect>
        <ElSelect
          v-if="tab === 'tasks'"
          v-model="taskType"
          clearable
          placeholder="全部任务类型"
          aria-label="筛选任务类型"
          ><ElOption label="知识任务" value="knowledge" /><ElOption
            label="应用任务"
            value="composite"
        /></ElSelect>
      </div>
      <div v-if="editable" class="actions">
        <ElButton v-if="tab === 'knowledge'" type="primary" plain @click="create('knowledge')"
          >新增知识</ElButton
        >
        <template v-else
          ><ElButton @click="create('knowledge')">新增知识任务</ElButton
          ><ElButton type="primary" plain @click="create('composite')"
            >新增应用任务</ElButton
          ></template
        >
      </div>
      <template v-if="tab === 'knowledge'">
        <KnowledgeList
          v-if="filteredKnowledge.length"
          :items="filteredKnowledge"
          @select="(key) => show({ kind: 'knowledge', key })"
        >
          <template v-if="showReviews" #action="{ item }">
            <ElButton
              v-if="knowledgeReview(item.key)"
              link
              type="warning"
              @click="openReview(knowledgeReview(item.key))"
              >待核对</ElButton
            >
          </template>
        </KnowledgeList>
        <ElEmpty v-else description="当前范围暂无知识" :image-size="48" /> </template
      ><template v-else>
        <ul v-if="filteredTasks.length">
          <li v-for="t in filteredTasks" :key="t.key">
            <ElButton link type="primary" @click="show({ kind: 'tasks', key: t.key })">{{
              t.name
            }}</ElButton>
            <small
              >{{ label(t) }} · {{ chapterOf(t.chapter_id) }} ·
              {{ t.prerequisites.length }} 项必备先修</small
            >
            <ElButton
              v-if="showReviews && reviewFor(t.key)"
              link
              type="warning"
              @click="openReview(reviewFor(t.key))"
              >待核对</ElButton
            >
          </li>
        </ul>
        <ElEmpty v-else description="当前范围暂无任务" :image-size="48"
      /></template>
    </div>
    <ElDrawer
      v-model="open"
      :close-on-click-modal="!editing"
      :close-on-press-escape="!editing"
      :show-close="!editing && !busy"
      :title="knowledge ? knowledge.name || '新增知识' : task?.name || '新增任务'"
      size="min(620px, 96vw)"
      destroy-on-close
    >
      <section v-if="data && task" class="detail">
        <ElButton v-if="trail.length && !editing" link @click="back">返回上一项</ElButton>
        <p v-if="error" role="alert" class="problem">{{ error }}</p>
        <template v-if="knowledge">
          <template v-if="editing"
            ><label>知识名称<ElInput v-model="knowledge.name" /></label
            ><label>含义<ElInput v-model="knowledge.meaning" type="textarea" /></label>
            <label>适用条件<ElInput v-model="knowledge.applicability" type="textarea" /></label>
            <template v-if="fresh"
              ><label>对应的知识任务名称<ElInput v-model="task.name" /></label
              ><label
                >所属章节<ElSelect v-model="task.chapter_id"
                  ><ElOption
                    v-for="c in chapters"
                    :key="c.node.node_id"
                    :value="c.node.node_id"
                    :label="c.title" /></ElSelect></label
            ></template>
            <template v-else
              ><label
                >对应的知识任务<ElSelect :model-value="task.key" @change="pairWith"
                  ><ElOption
                    v-for="t in data.tasks.filter((t) => t.task_type === 'knowledge')"
                    :key="t.key"
                    :label="t.name"
                    :value="t.key" /></ElSelect
              ></label>
              <p>
                选择另一知识任务时，两项知识交换对应任务。请核对各自的能力要求和配题。
              </p></template
            >
          </template>
          <template v-else
            ><dl>
              <dt>含义</dt>
              <dd>{{ knowledge.meaning }}</dd>
              <dt>适用条件</dt>
              <dd>{{ knowledge.applicability }}</dd>
              <dt>对应的知识任务</dt>
              <dd>
                <ElButton
                  link
                  type="primary"
                  @click="show({ kind: 'tasks', key: task.key }, true)"
                  >{{ task.name }}</ElButton
                >
              </dd>
            </dl></template
          >
        </template>
        <template v-else>
          <ElTag>{{ label(task) }}</ElTag>
          <template v-if="editing"
            ><label>任务名称<ElInput v-model="task.name" /></label>
            <label
              >所属章节<ElSelect v-model="task.chapter_id" @change="task.source_nodes = []"
                ><ElOption
                  v-for="c in chapters"
                  :key="c.node.node_id"
                  :value="c.node.node_id"
                  :label="c.title" /></ElSelect
            ></label>
            <label
              >原文来源<ElSelect v-model="task.source_nodes" multiple filterable collapse-tags
                ><ElOption
                  v-for="n in nodes.filter((n) => within(n.node.node_id, task!.chapter_id))"
                  :key="n.node.node_id"
                  :value="n.node.node_id"
                  :label="n.title" /></ElSelect
            ></label>
            <label
              >复用出处<ElSelect v-model="task.reuse_nodes" multiple filterable collapse-tags>
                <ElOption
                  v-for="n in nodes.filter(
                    (n) =>
                      !task!.source_nodes.includes(n.node.node_id) &&
                      !['book', 'unit', 'chapter', 'section', 'heading', 'group'].includes(
                        n.node.node_kind,
                      ),
                  )"
                  :key="n.node.node_id"
                  :value="n.node.node_id"
                  :label="n.title"
                /> </ElSelect
            ></label>
            <label>能力目标<ElInput v-model="task.description" type="textarea" /></label>
            <label>预期作品<ElInput v-model="task.expected_output" type="textarea" /></label>
            <label>合格要求<ElInput v-model="task.completion_conditions" type="textarea" /></label>
            <label v-if="task.knowledge_key"
              >证据不足示例<ElInput v-model="task.insufficient_example" /></label
          ></template>
          <template v-else
            ><dl>
              <dt v-if="task.knowledge_key">对应知识</dt>
              <dd v-if="task.knowledge_key">
                <ElButton
                  link
                  type="primary"
                  @click="show({ kind: 'knowledge', key: task.knowledge_key }, true)"
                  >{{ data.knowledge.find((k) => k.key === task!.knowledge_key)?.name }}</ElButton
                >
              </dd>
              <dt>所属章节</dt>
              <dd>{{ chapterOf(task.chapter_id) }}</dd>
              <dt>能力目标</dt>
              <dd>{{ task.description }}</dd>
              <dt>预期作品</dt>
              <dd>{{ task.expected_output }}</dd>
              <dt>合格要求</dt>
              <dd>{{ task.completion_conditions }}</dd>
              <template v-if="task.knowledge_key"
                ><dt>证据不足示例</dt>
                <dd>{{ task.insufficient_example }}</dd></template
              >
              <dt>主教学来源与复用出处</dt>
              <dd v-for="id in [...task.source_nodes, ...task.reuse_nodes]" :key="id">
                <span v-if="task.reuse_nodes.includes(id)">复用 · </span>
                <ElButton
                  v-if="save"
                  link
                  type="primary"
                  @click="
                    open = false;
                    emit('source', id);
                  "
                  >{{ nodeLabel(id) }}</ElButton><a
                  v-else
                  :href="`/admin/?textbook=${edition.textbook_id}&tree=${tree.edition_id}&extraction=${edition.edition_id}&node=${id}#textbooks`"
                  >{{ nodeLabel(id) }}</a
                >
              </dd>
            </dl></template
          >
          <section v-if="!editing && task.methods.length">
            <h3>原版任务方法</h3>
            <article v-for="method in task.methods" :key="method.key">
              <strong>{{ method.name }}</strong>
              <p>{{ method.steps }}</p>
              <p>{{ method.rationale }}</p>
              <p>{{ method.applicability }}</p>
              <p v-for="dep in method.dependencies" :key="dep.task_key">
                前置任务 · {{ lookup(dep.task_key)?.name }} · {{ dep.reason }}
              </p>
            </article>
          </section>
          <TaskQuestions
            v-if="!task.methods.length"
            :course-id="courseId"
            :session="session"
            :task="task"
            :links="data.item_links"
            :published="edition.status === 'published'"
            :task-ref="edition.entries.find((entry) => entry.task_key === task?.key)?.task_ref"
            :editing="editing"
            @update="
              (links) => {
                if (draft) draft.item_links = links;
              }
            "
          />
        </template>
        <h3>必备先修</h3>
        <template v-for="(dep, i) in task.prerequisites" :key="i">
          <template v-if="editing && !knowledge">
            <label
              >前置任务<ElSelect v-model="dep.task_key" filterable>
                <ElOption
                  v-for="other in data.tasks.filter(
                    (t) =>
                      t.key !== task!.key &&
                      (task!.task_type === 'composite' || t.task_type === 'knowledge') &&
                      (t.key === dep.task_key ||
                        !task!.prerequisites.some((p) => p.task_key === t.key)),
                  )"
                  :key="other.key"
                  :value="other.key"
                  :label="other.name"
                /> </ElSelect
            ></label>
            <label>先修原因<ElInput v-model="dep.reason" /></label>
            <ElButton link type="danger" @click="task.prerequisites.splice(i, 1)"
              >移除先修</ElButton
            >
          </template>
          <p v-else>
            <ElButton link @click="show({ kind: 'tasks', key: dep.task_key }, true)">
              {{ lookup(dep.task_key)?.name }}</ElButton
            >
            · {{ dep.reason }}
          </p>
        </template>
        <ElButton
          v-if="editing && !knowledge"
          @click="task.prerequisites.push({ task_key: '', reason: '' })"
          >添加先修</ElButton
        >
        <p v-if="!task.prerequisites.length">无必备先修</p>
        <template v-if="!editing">
          <h3>后续依赖任务</h3>
          <p v-if="!dependents(data, task).length">无</p>
          <ElButton
            v-for="owner in dependents(data, task)"
            :key="owner.key"
            link
            @click="show({ kind: 'tasks', key: owner.key }, true)"
            >{{ owner.name }}</ElButton
          >
        </template>
      </section>
      <template v-if="editable" #footer
        ><div class="footer">
          <template v-if="editing"
            ><ElButton :disabled="busy" @click="cancel">取消</ElButton
            ><ElButton type="primary" :loading="busy" @click="persist">保存草稿</ElButton></template
          >
          <template v-else
            ><ElButton type="danger" plain :disabled="busy" @click="removeSelected">删除</ElButton
            ><ElButton type="primary" @click="begin">编辑</ElButton></template
          >
        </div></template
      >
    </ElDrawer>
  </div>
</template>
<style scoped>
.filters,
.actions,
.footer {
  display: flex;
  gap: 8px;
  flex-wrap: wrap;
  margin: 8px 0;
}
.filters > * {
  flex: 1 1 128px;
}
.footer {
  justify-content: flex-end;
}
.teaching-model ul {
  list-style: none;
  margin: 0;
  padding: 0;
}
.teaching-model li {
  padding: 12px 0;
  border-bottom: 1px solid var(--el-border-color-lighter);
}
.teaching-model small {
  display: block;
  color: var(--el-text-color-secondary);
  margin-top: 3px;
}
.detail label {
  display: grid;
  gap: 5px;
  margin-bottom: 14px;
}
.detail dt,
.detail p {
  color: var(--el-text-color-secondary);
}
.detail dd {
  margin: 3px 0 12px;
  white-space: pre-wrap;
}
.detail dd :deep(.el-button),
.teaching-model li :deep(.el-button) {
  max-width: 100%;
  height: auto;
  text-align: left;
  white-space: normal;
  overflow-wrap: anywhere;
}
.detail h3 {
  font-size: 16px;
  margin: 18px 0 6px;
}
.detail .problem {
  color: var(--el-color-danger);
}
</style>
