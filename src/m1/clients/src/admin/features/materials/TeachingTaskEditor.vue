<script setup lang="ts">
// 编辑教材提取版的知识和教学任务，草稿保存在编辑副本中。
import { computed, nextTick, ref, toRaw, watch } from 'vue';
import {
  ElButton,
  ElCheckbox,
  ElRadio,
  ElRadioGroup,
  ElCollapse,
  ElCollapseItem,
  ElDialog,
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
  formatEvidence,
  forEditing,
  commandModel,
  withoutTask,
  type Model,
  type Selection,
  type Task,
  type TaskSources as SourceSelection,
} from './modelEditing';
import LegacyTeachingView from './LegacyTeachingView.vue';
import OriginalPage from '../../../shared/book/OriginalPage.vue';
import { bookOutline, sourceClip } from './bookOutline';
import TaskSources from './TaskSources.vue';
import TeachingReviewPanel from './TeachingReviewPanel.vue';
import KnowledgeList from './KnowledgeList.vue';
import KnowledgeEvidence from './KnowledgeEvidence.vue';

const props = defineProps<{
  edition: Edition;
  tree: Edition;
  session: BookSession;
  chapter?: string;
  saveReview?: (extra: Partial<BookTypes['EditionCommand']>) => Promise<void>;
  busyReview?: boolean;
  save?: (value: BookTypes['CapabilityModel']) => Promise<void>;
}>();
const emit = defineEmits<{ source: [string] }>();
type Review = BookTypes['TeachingReview'];
const pending = (r: Review) => !r.resolution && r.kind !== 'note';
const onlyPending = ref(false),
  globalOpen = ref(false),
  activeReview = ref('');
const reviews = computed(() => props.edition.reviews ?? []);
const reviewsByTask = computed(() => {
  const result = new Map<string, Review[]>();
  for (const review of reviews.value)
    for (const key of new Set(review.task_keys)) {
      const list = result.get(key) ?? [];
      list.push(review);
      result.set(key, list);
    }
  return result;
});
const globalReviews = computed(() => {
  const keys = new Set(model.value?.tasks.map((t) => t.key));
  return reviews.value.filter((r) => !r.task_keys?.some((k) => keys.has(k)));
});
const globalPending = computed(() => globalReviews.value.filter(pending));
const forTask = (key?: string) => (key ? (reviewsByTask.value.get(key) ?? []) : []);
const pendingFor = (key?: string) => forTask(key).filter(pending);
const currentReviews = computed(() => forTask(task.value?.key));
const taskView = ref<'definition' | 'evidence'>('definition');
const taskReport = computed(() =>
  props.edition.task_admission?.decisions.find((d) => d.task.key === task.value?.key),
);
const taskChanged = computed(() => {
  const original = taskReport.value?.task,
    current = task.value;
  if (!original || !current) return false;
  return (Object.keys(original) as (keyof typeof original)[]).some(
    (field) => JSON.stringify(original[field]) !== JSON.stringify(current[field]),
  );
});
const sourceIssue = (r: Review) =>
  r.kind === 'item' ||
  ['核对任务的教材依据', '复用出处缺失', '复用出处缺少对应任务'].includes(r.title);
const reviewProps = computed(() => ({
  edition: props.edition,
  tree: props.tree,
  sourceName,
  formatReason,
  busy: !!props.busyReview,
  save: props.saveReview,
}));
const preview = ref(false),
  previewId = ref(''),
  previewPage = ref('');
const previewNode = computed(() => byNode.value.get(previewId.value));
const previewClip = computed(() => previewNode.value && sourceClip(previewNode.value));
function viewSource(id: string) {
  const n = byNode.value.get(id);
  if (!n) return;
  previewId.value = id;
  previewPage.value = sourceClip(n)?.page_id ?? n.covered_page_ids[0] ?? '';
  preview.value = true;
  if (props.save) emit('source', id);
}
function scrollToReview(key: string) {
  if (!key) return;
  document
    .querySelector<HTMLElement>('[data-review-key="' + CSS.escape(key) + '"] .summary')
    ?.scrollIntoView({ block: 'nearest' });
}
async function reveal(key: string) {
  activeReview.value = key;
  if (!knowledge.value && key)
    taskView.value = currentReviews.value.some((r) => r.key === key && r.task_criteria?.length)
      ? 'evidence'
      : 'definition';
  await nextTick();
  scrollToReview(key);
}
function firstTaskIssue(key: string) {
  const todo = pendingFor(key);
  return todo.find((r) => r.task_criteria?.length) ?? todo[0];
}
function openTaskReview(key: string) {
  show({ kind: 'tasks', key });
  const review = firstTaskIssue(key);
  if (review) void reveal(review.key);
}
function firstReview() {
  const review =
    reviews.value.find((r) => pending(r) && r.kind === 'model') ?? reviews.value.find(pending);
  if (!review) return;
  tab.value = 'tasks';
  filter.value = '';
  text.value = '';
  taskType.value = '';
  onlyPending.value = true;
  const owner = model.value?.tasks.find((t) => review.task_keys?.includes(t.key));
  if (owner) show({ kind: 'tasks', key: owner.key });
  else globalOpen.value = true;
  void reveal(review.key);
}
function toggleReview(r: Review) {
  void reveal(activeReview.value === r.key ? '' : r.key);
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
const supplementing = ref(false);
const showTaskFields = computed(() => !knowledge.value || (editing.value && supplementing.value));
const task = computed(() =>
  data.value?.tasks.find((t) =>
    selected.value?.kind === 'tasks'
      ? t.key === selected.value.key
      : t.knowledge_key === knowledge.value?.key,
  ),
);
const outputNote = computed(() => {
  const current = task.value,
    output = current?.expected_output.trim();
  if (
    !current ||
    !output ||
    current.description.includes(output) ||
    current.requirements.some((r) => r.text.includes(output)) ||
    output === current.completion_conditions.trim()
  )
    return '';
  return output;
});
const descriptionField = computed({
  get: () =>
    [task.value?.description, outputNote.value && '作答应包含 · ' + outputNote.value]
      .filter(Boolean)
      .join('\n'),
  set(value: string) {
    if (!task.value) return;
    task.value.description = value;
    task.value.expected_output = '';
  },
});
const optionalAspects = [
  { key: 'understanding', name: '理解', prompt: '学生需要解释什么原理或机制？' },
  { key: 'transfer', name: '迁移', prompt: '换成什么条件，学生仍须完成本任务的全部要求？' },
] as const;
function assessmentForm(profile?: Task['assessment_requirements']) {
  function field(key: 'understanding' | 'transfer') {
    return { enabled: profile ? Boolean(profile[key]) : undefined, text: profile?.[key] ?? '' };
  }
  return { understanding: field('understanding'), transfer: field('transfer') };
}
const assessing = ref(assessmentForm());
const nodes = computed(() => outline(props.tree.nodes));
const chapters = computed(() =>
  nodes.value.filter((n) => ['chapter', 'unit', 'section'].includes(n.node.node_kind)),
);
const chapterOf = (id: string) => chapters.value.find((n) => n.node.node_id === id)?.title ?? '';
const names = computed(() => bookOutline(props.tree.nodes).byId);
const byNode = computed(() => new Map(props.tree.nodes.map((node) => [node.node_id, node])));
const audit = computed(() => props.edition.knowledge_admission);
const admission = computed(() =>
  audit.value?.decisions.find((d) => d.knowledge.key === knowledge.value?.key),
);
const changedSinceExtraction = computed(() => {
  const original = admission.value?.knowledge,
    current = knowledge.value;
  return (
    original &&
    current &&
    (original.name !== current.name ||
      original.meaning !== current.meaning ||
      original.applicability !== current.applicability)
  );
});
const otherCandidates = computed(
  () => audit.value?.decisions.filter((d) => d.outcome !== 'include') ?? [],
);
const candidatesOpen = ref(false);
const candidateKey = ref('');
const candidateDetail = computed(() =>
  otherCandidates.value.find((d) => d.knowledge.key === candidateKey.value),
);
const candidateReviews = computed(
  () => new Map(reviews.value.filter((r) => r.candidate_key).map((r) => [r.candidate_key, r])),
);
const candidateReview = computed(() => candidateReviews.value.get(candidateKey.value));
function sourceName(id: string) {
  const node = byNode.value.get(id);
  const page = props.tree.pages.find(
    (p) => p.page_id === (node && (sourceClip(node)?.page_id ?? node.covered_page_ids[0])),
  );
  return [
    page?.printed ? '第 ' + page.printed + ' 页' : (page?.name ?? '教材原文'),
    names.value.get(id)?.label,
  ]
    .filter(Boolean)
    .join(' · ');
}
// 模型使用教材节点短号和同版知识键。保留原始判断，界面用教师能辨认的名称。
const proofLabels = computed(() => {
  const labels = new Map(props.tree.nodes.map((n, i) => ['n' + (i + 1), sourceName(n.node_id)]));
  for (const d of audit.value?.decisions ?? []) labels.set(d.knowledge.key, d.knowledge.name);
  for (const d of props.edition.task_admission?.decisions ?? [])
    labels.set(d.task.key, d.task.name);
  return labels;
});
function formatReason(text: string) {
  return formatEvidence(text, proofLabels.value);
}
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
        (!onlyPending.value || pendingFor(t.key).length > 0) &&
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
    // 抽屉内查看出处只联动原页；返回任务列表时保留原来的章节筛选。
    if (!preview.value) filter.value = v ?? '';
  },
  { immediate: true },
);
function show(item: Selection, nested = false) {
  taskView.value = 'definition';
  activeReview.value = '';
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
  supplementing.value = false;
  editing.value = true;
  assessing.value = assessmentForm(task.value?.assessment_requirements);
  error.value = '';
}
function create(kind: 'knowledge' | 'composite', sources?: SourceSelection) {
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
  if (sources && task.value) {
    // 补建只在本地创建草稿，来源保持可编辑，取消不会影响再次打开的核对项。
    supplementing.value = true;
    task.value.chapter_id = sources.chapter_id;
    task.value.source_nodes = [...sources.source_nodes];
    task.value.reuse_nodes = [...sources.reuse_nodes];
    task.value.requirements.push({ id: crypto.randomUUID(), text: '' });
    if (knowledge.value) task.value.name = '';
  }
  fresh.value = true;
  assessing.value = assessmentForm();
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
    taskView.value = 'definition';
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
  if (task.value.requirements.some((r) => !r.text.trim())) {
    error.value = '请填写每一项完成要求，或移除空白条目。';
    return;
  }
  if (
    supplementing.value &&
    (!task.value.description.trim() ||
      !task.value.requirements.length ||
      !task.value.source_nodes.length ||
      (knowledge.value &&
        (!knowledge.value.meaning.trim() || !knowledge.value.applicability.trim())))
  ) {
    error.value = '请补全知识与任务定义，至少保留一项完成要求和一处任务来源。';
    return;
  }
  // 修改旧任务的其他字段时保留“未声明”，确认任一方面后才写入成对的明确决定。
  if (
    showTaskFields.value &&
    (fresh.value || optionalAspects.some(({ key }) => assessing.value[key].enabled !== undefined))
  ) {
    for (const { key, name } of optionalAspects) {
      const field = assessing.value[key];
      if (field.enabled === undefined) {
        error.value = '请选择是否单独评估' + name + '。';
        return;
      }
      if (field.enabled && !field.text.trim()) {
        error.value = '请填写' + name + '的具体评估要求。';
        return;
      }
    }
    const { understanding, transfer } = assessing.value;
    task.value.assessment_requirements = {
      understanding: understanding.enabled ? understanding.text.trim() : null,
      transfer: transfer.enabled ? transfer.text.trim() : null,
    };
  }
  busy.value = true;
  error.value = '';
  try {
    await props.save(commandModel(draft.value));
    editing.value = false;
    open.value = !fresh.value;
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
      current.knowledge_key ? '将同时删除知识及其唯一知识任务。' : '将删除本任务。',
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
function addRequirement() {
  task.value?.requirements.push({ id: crypto.randomUUID(), text: '' });
}
function cancel() {
  if (fresh.value) open.value = false;
  editing.value = false;
  error.value = '';
}
watch(
  () => model.value,
  () => {
    if (open.value && !editing.value && !task.value) open.value = false;
  },
);
defineExpose({ firstReview });
</script>
<template>
  <LegacyTeachingView v-if="!model" :edition="edition" />
  <div v-else class="teaching-model">
    <div>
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
      <div v-if="globalReviews.length || (tab === 'tasks' && reviews.length)" class="review-tools">
        <ElCheckbox v-if="tab === 'tasks'" v-model="onlyPending">只看待核对</ElCheckbox>
        <ElButton
          v-if="globalReviews.length"
          link
          type="primary"
          :aria-expanded="globalOpen"
          @click="globalOpen = !globalOpen"
        >
          {{
            globalPending.length
              ? '模型整体待核对 · ' + globalPending.length
              : '模型整体记录 · ' + globalReviews.length
          }}
        </ElButton>
      </div>
      <section v-if="globalOpen && globalReviews.length" aria-label="模型整体事项">
        <TeachingReviewPanel
          v-for="r in globalReviews"
          :key="r.key"
          v-bind="reviewProps"
          :review="r"
          :expanded="activeReview === r.key"
          @toggle="toggleReview(r)"
          @source="viewSource"
          @edit="show($event)"
          @supplement="create"
        />
      </section>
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
        <ElButton
          v-if="otherCandidates.length"
          link
          type="primary"
          @click="
            candidateKey = '';
            candidatesOpen = true;
          "
          >查看未入选候选（{{ otherCandidates.length }}）</ElButton
        >
        <KnowledgeList
          v-if="filteredKnowledge.length"
          :items="filteredKnowledge"
          @select="(key) => show({ kind: 'knowledge', key })"
        />
        <ElEmpty v-else description="当前范围暂无知识" :image-size="48" /> </template
      ><template v-else>
        <ul v-if="filteredTasks.length">
          <li v-for="t in filteredTasks" :key="t.key" :data-task-key="t.key" class="task-row">
            <ElButton link type="primary" @click="show({ kind: 'tasks', key: t.key })">{{
              t.name
            }}</ElButton>
            <small
              >{{ label(t) }} · {{ chapterOf(t.chapter_id) }} ·
              {{ t.prerequisites.length }} 项必备先修
              <span v-if="editable && !t.assessment_requirements"> · 评估要求待确认</span></small
            >
            <ElButton
              v-if="pendingFor(t.key).length"
              link
              type="warning"
              @click="openTaskReview(t.key)"
              >待核对 {{ pendingFor(t.key).length }}</ElButton
            >
          </li>
        </ul>
        <ElEmpty v-else description="当前范围暂无任务" :image-size="48"
      /></template>
    </div>
    <ElDrawer
      v-model="open"
      class="task-drawer"
      :close-on-click-modal="!editing"
      :close-on-press-escape="!editing"
      :show-close="!editing && !busy"
      :title="knowledge ? knowledge.name || '新增知识' : task?.name || '新增任务'"
      size="min(620px, 96vw)"
      destroy-on-close
      @opened="scrollToReview(activeReview)"
    >
      <section v-if="data && task" class="detail">
        <ElButton v-if="trail.length && !editing" link @click="back">返回上一项</ElButton>
        <p v-if="editing && supplementing">已带入核对项的教材出处。保存草稿后，核对项仍待处理。</p>
        <p v-if="error" role="alert" class="problem">{{ error }}</p>
        <template v-if="knowledge">
          <template v-if="editing"
            ><label>知识名称<ElInput v-model="knowledge.name" /></label
            ><label>含义<ElInput v-model="knowledge.meaning" type="textarea" /></label>
            <label>适用条件<ElInput v-model="knowledge.applicability" type="textarea" /></label>
            <template v-if="fresh && !supplementing"
              ><label>对应的知识任务名称<ElInput v-model="task.name" /></label
              ><label
                >所属章节<ElSelect v-model="task.chapter_id"
                  ><ElOption
                    v-for="c in chapters"
                    :key="c.node.node_id"
                    :value="c.node.node_id"
                    :label="c.title" /></ElSelect></label
            ></template>
            <template v-else-if="!fresh"
              ><label
                >对应的知识任务<ElSelect :model-value="task.key" @change="pairWith"
                  ><ElOption
                    v-for="t in data.tasks.filter((t) => t.task_type === 'knowledge')"
                    :key="t.key"
                    :label="t.name"
                    :value="t.key" /></ElSelect
              ></label>
              <p>
                选择另一知识任务时，两项知识交换对应任务。请核对各自的完成要求和评估要求。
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
            </dl>
            <template v-if="admission && audit">
              <p v-if="changedSinceExtraction">
                此知识已经手工修改，以下记录对应生成时的表述「{{ admission.knowledge.name }}」。
              </p>
              <KnowledgeEvidence
                :key="admission.knowledge.key"
                :audit="audit"
                :record="admission"
                :source-name="sourceName"
                :format-reason="formatReason"
                @source="viewSource"
              />
            </template>
            <p v-else>
              {{ audit ? '此知识没有自动提炼记录。' : '这版模型未记录逐条入选依据。' }}
            </p></template
          >
        </template>
        <template v-if="showTaskFields">
          <ElTag v-if="editing">{{ label(task) }}</ElTag>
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
              >任务来源<ElSelect v-model="task.source_nodes" multiple filterable collapse-tags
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
            <label>任务描述<ElInput v-model="descriptionField" type="textarea" /></label>
            <h3>完成要求</h3>
            <div v-for="(r, i) in task.requirements" :key="r.id" class="requirement-row">
              <label>要求 {{ i + 1 }}<ElInput v-model="r.text" type="textarea" /></label>
              <ElButton link type="danger" @click="task.requirements.splice(i, 1)"
                >移除要求</ElButton
              >
            </div>
            <ElButton @click="addRequirement">添加完成要求</ElButton>
            <h3>评估要求</h3>
            <p>独立评估本任务的全部完成要求。</p>
            <fieldset v-for="aspect in optionalAspects" :key="aspect.key" class="assessment-choice">
              <legend>{{ aspect.name }}</legend>
              <ElRadioGroup
                v-model="assessing[aspect.key].enabled"
                :aria-label="aspect.name + '评估方式'"
              >
                <ElRadio :value="true">单独评估</ElRadio>
                <ElRadio :value="false">不单独评估</ElRadio>
              </ElRadioGroup>
              <ElInput
                v-if="assessing[aspect.key].enabled"
                v-model="assessing[aspect.key].text"
                type="textarea"
                :aria-label="aspect.name + '的具体要求'"
                :placeholder="aspect.prompt"
              />
              <small v-if="assessing[aspect.key].enabled === undefined">尚未确认</small>
            </fieldset>
            <label v-if="task.knowledge_key"
              >证据不足示例<ElInput v-model="task.insufficient_example" /></label
          ></template>
          <template v-else>
            <div class="task-meta">
              <ElTag size="small" effect="plain">{{ label(task) }}</ElTag>
              <span>{{ chapterOf(task.chapter_id) }}</span>
              <ElButton
                v-if="task.knowledge_key"
                link
                type="primary"
                @click="show({ kind: 'knowledge', key: task.knowledge_key }, true)"
                >{{ data.knowledge.find((k) => k.key === task!.knowledge_key)?.name }}</ElButton
              >
              <ElButton
                v-if="pendingFor(task.key).length"
                link
                type="warning"
                @click="reveal(firstTaskIssue(task.key)!.key)"
                >待核对 {{ pendingFor(task.key).length }}</ElButton
              >
            </div>
            <ElTabs v-model="taskView" aria-label="任务详情内容">
              <ElTabPane label="任务定义" name="definition">
                <section class="goal-block">
                  <h3>任务描述</h3>
                  <p>{{ task.description }}</p>
                  <p v-if="outputNote" class="output-note">作答应包含 · {{ outputNote }}</p>
                </section>
                <section class="criteria-block">
                  <h3>完成要求</h3>
                  <ol v-if="task.requirements.length" aria-label="完成要求">
                    <li v-for="r in task.requirements" :key="r.id">{{ r.text }}</li>
                  </ol>
                  <p v-else>尚未填写完成要求。</p>
                  <p v-if="task.insufficient_example" class="counterexample">
                    <strong>证据不足示例</strong>{{ task.insufficient_example }}
                  </p>
                </section>
                <section class="assessment-block">
                  <h3>评估要求</h3>
                  <dl>
                    <dt>独立</dt>
                    <dd>独立完成本任务的全部要求。</dd>
                    <template v-for="aspect in optionalAspects" :key="aspect.key">
                      <dt>{{ aspect.name }}</dt>
                      <dd>
                        {{
                          task.assessment_requirements?.[aspect.key] ||
                          (task.assessment_requirements ? '不单独评估' : '此版本未定义')
                        }}
                      </dd>
                    </template>
                    <dt>保持</dt>
                    <dd>按已启用的方面安排延时复测。</dd>
                  </dl>
                </section>
                <TeachingReviewPanel
                  v-for="r in currentReviews.filter(
                    (r) => !sourceIssue(r) && !r.task_criteria?.length,
                  )"
                  :key="r.key"
                  v-bind="reviewProps"
                  :review="r"
                  :expanded="activeReview === r.key"
                  :owner-key="task.key"
                  @toggle="toggleReview(r)"
                  @source="viewSource"
                  @correct="begin"
                  @edit="show($event, true)"
                />
                <section class="source-block">
                  <h3>
                    任务来源
                    <small>{{ new Set([...task.source_nodes, ...task.reuse_nodes]).size }}</small>
                  </h3>
                  <TaskSources :key="task.key" :tree="tree" :task="task" @source="viewSource" />
                  <TeachingReviewPanel
                    v-for="r in currentReviews.filter(sourceIssue)"
                    :key="r.key"
                    v-bind="reviewProps"
                    :review="r"
                    :expanded="activeReview === r.key"
                    :owner-key="task.key"
                    @toggle="toggleReview(r)"
                    @source="viewSource"
                    @correct="begin"
                    @edit="show($event, true)"
                  />
                </section>
              </ElTabPane>
              <ElTabPane
                :label="
                  edition.task_admission
                    ? '提炼依据 · ' + edition.task_admission.criteria.length
                    : '提炼依据'
                "
                name="evidence"
                lazy
              >
                <section class="task-evidence">
                  <p v-if="taskChanged">
                    任务定义已编辑。以下记录对应提炼时的任务「{{ taskReport?.task.name }}」。
                  </p>
                  <KnowledgeEvidence
                    v-if="taskReport && edition.task_admission"
                    :key="task.key"
                    :audit="edition.task_admission"
                    :record="taskReport"
                    :source-name="sourceName"
                    :format-reason="formatReason"
                    @source="viewSource"
                  />
                  <ElEmpty
                    v-else
                    :description="
                      edition.task_admission
                        ? '此任务没有自动提炼记录'
                        : '此版本未记录逐条任务提炼依据'
                    "
                    :image-size="46"
                  />
                  <TeachingReviewPanel
                    v-for="r in currentReviews.filter((r) => r.task_criteria?.length)"
                    :key="r.key"
                    v-bind="reviewProps"
                    :review="r"
                    :expanded="activeReview === r.key"
                    :owner-key="task.key"
                    @toggle="toggleReview(r)"
                    @source="viewSource"
                    @correct="begin"
                    @edit="show($event, true)"
                  />
                </section>
              </ElTabPane>
            </ElTabs>
          </template>
          <section v-if="!editing && taskView === 'definition' && task.methods.length">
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
        </template>
        <template v-if="editing">
          <h3>前置依赖</h3>
          <template v-for="(dep, i) in task.prerequisites" :key="i">
            <template v-if="showTaskFields">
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
            v-if="showTaskFields"
            @click="task.prerequisites.push({ task_key: '', reason: '' })"
            >添加先修</ElButton
          >
          <p v-if="!task.prerequisites.length">无必备先修</p>
        </template>
        <ElCollapse
          v-else-if="knowledge || taskView === 'definition'"
          :key="task.key"
          class="relations"
        >
          <ElCollapseItem :title="'前置依赖 · ' + task.prerequisites.length" name="prerequisites">
            <p v-if="!task.prerequisites.length">无必备先修</p>
            <p v-for="dep in task.prerequisites" :key="dep.task_key">
              <ElButton
                link
                type="primary"
                @click="show({ kind: 'tasks', key: dep.task_key }, true)"
                >{{ lookup(dep.task_key)?.name }}</ElButton
              >
              · {{ dep.reason }}
            </p>
          </ElCollapseItem>
          <ElCollapseItem :title="'后续依赖 · ' + dependents(data, task).length" name="dependents">
            <p v-if="!dependents(data, task).length">无后续依赖任务</p>
            <p v-for="owner in dependents(data, task)" :key="owner.key">
              <ElButton
                link
                type="primary"
                @click="show({ kind: 'tasks', key: owner.key }, true)"
                >{{ owner.name }}</ElButton
              >
              · {{ owner.prerequisites.find((dep) => dep.task_key === task?.key)?.reason }}
            </p>
          </ElCollapseItem>
        </ElCollapse>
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
    <ElDrawer
      v-model="candidatesOpen"
      :title="candidateDetail?.knowledge.name ?? '未入选候选'"
      size="min(620px, 96vw)"
      destroy-on-close
    >
      <template v-if="candidateDetail && audit">
        <ElButton link @click="candidateKey = ''">‹ 返回候选列表</ElButton>
        <TeachingReviewPanel
          v-if="candidateReview"
          v-bind="reviewProps"
          :review="candidateReview"
          :expanded="activeReview === candidateReview.key"
          @toggle="toggleReview(candidateReview)"
          @source="viewSource"
        />
        <KnowledgeEvidence
          :key="candidateKey"
          :audit="audit"
          :record="candidateDetail"
          :source-name="sourceName"
          :format-reason="formatReason"
          @source="viewSource"
        />
      </template>
      <ul v-else class="candidate-list">
        <li v-for="d in otherCandidates" :key="d.knowledge.key">
          <ElButton link type="primary" @click="candidateKey = d.knowledge.key">{{
            d.knowledge.name
          }}</ElButton>
          <ElTag size="small" :type="d.outcome === 'pending' ? 'warning' : 'info'">{{
            d.outcome === 'pending'
              ? candidateReviews.get(d.knowledge.key)?.resolution
                ? '已核对'
                : '待核对'
              : d.outcome === 'merge'
                ? '已合并'
                : '已排除'
          }}</ElTag>
        </li>
      </ul>
    </ElDrawer>
    <ElDialog
      v-model="preview"
      title="对照教材原页"
      append-to-body
      destroy-on-close
      width="min(650px,96vw)"
    >
      <template v-if="previewNode"
        ><h3>{{ names.get(previewId)?.label }}</h3>
        <p v-if="previewNode.content?.text">{{ previewNode.content.text }}</p>
        <OriginalPage
          v-model="previewPage"
          :pages="tree.pages.filter((p) => previewNode?.covered_page_ids.includes(p.page_id))"
          :session="session"
          :url="'/api/m1/textbooks/' + edition.textbook_id + '/editions/pages'"
          :highlight="previewClip?.page_id === previewPage ? previewClip.box : undefined"
        />
      </template>
    </ElDialog>
  </div>
</template>
<style scoped>
:global(.task-drawer .el-drawer__header) {
  margin: 0;
  padding: 18px 20px;
  border-bottom: 1px solid var(--el-border-color-lighter);
}
:global(.task-drawer .el-drawer__title) {
  font-size: 18px;
  line-height: 1.45;
  font-weight: 650;
  color: var(--el-text-color-primary);
}
:global(.task-drawer .el-drawer__body) {
  padding-top: 14px;
}
:global(.task-drawer .el-drawer__footer) {
  border-top: 1px solid var(--el-border-color-lighter);
  padding: 8px 20px;
}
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
.detail label:not(.el-radio) {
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
.task-row {
  display: grid;
  grid-template-columns: minmax(0, 1fr) auto;
  align-items: center;
  gap: 2px 8px;
}
.task-row > button:first-child {
  justify-self: start;
  font-weight: 550;
}
.task-row small {
  grid-row: 2;
  grid-column: 1;
}
.task-row > button:last-child:not(:first-child) {
  grid-column: 2;
  grid-row: 1 / span 2;
}
.review-tools,
.task-meta {
  display: flex;
  align-items: center;
  justify-content: space-between;
  flex-wrap: wrap;
  gap: 6px 12px;
}
.task-meta {
  justify-content: flex-start;
  color: var(--el-text-color-secondary);
  font-size: 13px;
}
.detail .goal-block h3 {
  margin-top: 20px;
}
.detail .goal-block p {
  font-size: 16px;
  line-height: 1.65;
  color: var(--el-text-color-primary);
  margin: 5px 0 18px;
}
.detail .goal-block .output-note {
  font-size: 14px;
  color: var(--el-text-color-secondary);
}
.criteria-block {
  padding: 14px 18px;
  background: var(--el-fill-color-light);
  border-radius: 6px;
}
.detail .criteria-block h3 {
  margin: 0 0 10px;
}
.criteria-block ol {
  margin: 0;
  padding-left: 1.6em;
  color: var(--el-text-color-primary);
  line-height: 1.65;
}
.criteria-block li {
  padding: 4px 0;
  border: 0;
}
.requirement-row {
  display: flex;
  align-items: center;
  gap: 10px;
}
.requirement-row label {
  flex: 1;
}
.detail .counterexample {
  margin: 10px 0 0;
  padding-top: 8px;
  border-top: 1px solid var(--el-border-color);
  font-size: 13px;
  line-height: 1.6;
}
.counterexample strong {
  margin-right: 10px;
}
.source-block {
  margin: 18px 0;
}
.candidate-list {
  list-style: none;
  margin: 0;
  padding: 0;
}
.candidate-list li {
  display: flex;
  justify-content: space-between;
  gap: 12px;
  align-items: center;
  padding: 12px 0;
  border-bottom: 1px solid var(--el-border-color-lighter);
}
.candidate-list :deep(button) {
  height: auto;
  text-align: left;
  white-space: normal;
}
.source-block h3 {
  display: flex;
  gap: 8px;
  align-items: baseline;
}
.source-block h3 small {
  font-weight: normal;
  color: var(--el-text-color-secondary);
}
.footer {
  justify-content: space-between;
}
.footer:has(.el-button:not(.el-button--danger):first-child) {
  justify-content: flex-end;
}
.assessment-choice {
  margin: 0 0 12px;
  padding: 4px 12px 10px;
  border: 1px solid var(--el-border-color-lighter);
  border-radius: 4px;
}
.assessment-choice legend {
  padding: 0 4px;
  font-weight: 600;
}
.assessment-choice small {
  display: block;
  color: var(--el-text-color-secondary);
}
.assessment-block dl {
  display: grid;
  grid-template-columns: 3em minmax(0, 1fr);
  gap: 8px 12px;
  line-height: 1.6;
}
.assessment-block dt {
  color: var(--el-text-color-secondary);
}
.assessment-block dd {
  margin: 0;
  overflow-wrap: anywhere;
}
</style>
