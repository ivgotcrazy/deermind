<script setup lang="ts">
// 编辑教材提取版的知识和教学任务，草稿保存在编辑副本中。
import { useEventListener, useMediaQuery } from '@vueuse/core';
import { allowDiscard } from '../domain/catalogDisplay';
import { ListChecks, Layers } from '@lucide/vue';
import { computed, nextTick, ref, toRaw, watch } from 'vue';
import {
  ElButton,
  ElCheckbox,
  ElRadio,
  ElRadioGroup,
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
  knowledgeTasks,
  withoutKnowledge,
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
import AnchorPanel from './AnchorPanel.vue';
import TaskRelations from './TaskRelations.vue';
import TeachingIntentEvidence from './TeachingIntentEvidence.vue';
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
const pendingLocation = new URLSearchParams(location.search);
const onlyPending = ref(
    pendingLocation.get('pending') === 'extraction' &&
      pendingLocation.get('extraction') === props.edition.edition_id,
  ),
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
const taskView = ref<'definition' | 'evidence' | 'sources' | 'anchors'>('definition');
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
    ?.scrollIntoView({ block: 'start' });
}
async function reveal(key: string) {
  activeReview.value = key;
  if (!knowledge.value && key)
    taskView.value = currentReviews.value.some((r) => r.key === key && sourceIssue(r))
      ? 'sources'
      : currentReviews.value.some((r) => r.key === key && r.task_criteria?.length)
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
const tab = ref<Selection['kind']>(onlyPending.value ? 'tasks' : 'knowledge'),
  filter = ref(''),
  taskType = ref(''),
  text = ref('');
const open = ref(false),
  editing = ref(false),
  busy = ref(false),
  error = ref(''),
  fresh = ref(false);
const selected = ref<Selection>(),
  trail = ref<
    {
      item: Selection;
      filters: { text: string; chapter: string; type: string; pending: boolean };
      scroll: number;
      view: 'definition' | 'evidence' | 'sources' | 'anchors';
      review: string;
      focus: number;
    }[]
  >([]),
  draft = ref<Model>();
const data = computed(() => (editing.value ? draft.value : model.value));
const knowledge = computed(() =>
  data.value?.knowledge.find(
    (k) => k.key === selected.value?.key && selected.value.kind === 'knowledge',
  ),
);
const supplementing = ref(false);
const createdTask = ref('');
const detail = ref<HTMLElement>();
const relationships = ref<InstanceType<typeof TaskRelations>>();
const task = computed(() =>
  data.value?.tasks.find(
    (t) => t.key === (selected.value?.kind === 'tasks' ? selected.value.key : createdTask.value),
  ),
);
const knowledgeGroups = computed(() => {
  if (!knowledge.value || !data.value) return [];
  const { direct, related } = knowledgeTasks(data.value, knowledge.value.key);
  return [
    {
      title: '直接考查',
      items: direct,
      hint: '选入学习目标后，理解任务的评价结果反映本知识的掌握情况。',
    },
    { title: '教学中运用', items: related, hint: '这些任务的成绩不计入本知识。' },
  ];
});
type IntentOwner = BookTypes['ModelKnowledge'] | Task;
function selectIntents(owner: IntentOwner, keys: string[]) {
  owner.intent_refs = (data.value?.intents ?? [])
    .filter((i) => keys.includes(i.section_id + '/' + i.id))
    .map(({ section_id, id }) => ({ section_id, id }));
}
const intentOptions = computed(() =>
  (data.value?.intents ?? []).map((i) => ({
    value: i.section_id + '/' + i.id,
    label:
      (chapters.value.find((c) => c.node.node_id === i.section_id)?.title ?? '') +
      ' · ' +
      i.description,
  })),
);
function intentKeys(owner: IntentOwner) {
  return (owner.intent_refs ?? []).map((r) => r.section_id + '/' + r.id);
}
function evidenceFor(owner: IntentOwner) {
  const keys = new Set(intentKeys(owner));
  return (data.value?.intents ?? []).filter((i) => keys.has(i.section_id + '/' + i.id));
}
function assessmentForm(profile?: Task['assessment_requirements']) {
  const u = profile?.understanding;
  const rows = typeof u === 'object' && u ? u.requirements.map((row) => ({ ...row })) : [];
  const next = Math.max(0, ...rows.map((r) => Number(r.id.split('.')[1]))) + 1;
  return {
    understanding: {
      enabled: !!u,
      goal: u?.goal ?? '',
      rows: rows.length ? rows : [{ id: 'understanding.1', text: '' }],
      next: Math.max(next, 2),
    },
    transfer: profile?.transfer_constraint ?? '',
  };
}
function addUnderstanding() {
  const field = assessing.value.understanding;
  field.rows.push({ id: 'understanding.' + field.next++, text: '' });
}
const assessing = ref(assessmentForm());
const currentAssessment = computed(() => assessmentForm(task.value?.assessment_requirements));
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
const relationSources = computed(() =>
  nodes.value
    .filter(
      ({ node }) =>
        node.content &&
        Object.keys(node.content).length &&
        !['book', 'chapter', 'unit', 'section', 'heading', 'group'].includes(node.node_kind),
    )
    .map(({ node }) => ({ id: node.node_id, label: sourceName(node.node_id) })),
);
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
const label = (t: Task) =>
  t.task_type === 'knowledge_understanding' ? '知识理解任务' : '知识运用任务';
watch(
  () => props.chapter,
  (v) => {
    // 查看出处只联动原页，返回任务列表时保留原来的章节筛选。
    if (!preview.value) filter.value = v ?? '';
  },
  { immediate: true },
);
function remember() {
  const el = detail.value;
  if (selected.value && el)
    trail.value.push({
      item: selected.value,
      filters: {
        text: text.value,
        chapter: filter.value,
        type: taskType.value,
        pending: onlyPending.value,
      },
      scroll: el.parentElement?.scrollTop ?? 0,
      view: taskView.value,
      review: activeReview.value,
      focus: Array.from(el.querySelectorAll('button')).findIndex(
        (b) => b === document.activeElement,
      ),
    });
}
const singlePane = useMediaQuery('(max-width:959px)');
const viewDetail = ref(false);
const listElement = ref<HTMLElement>();
function returnToList() {
  viewDetail.value = false;
  void nextTick(() => {
    const row = listElement.value?.querySelector<HTMLElement>('li:is(.active,.chosen) button');
    row?.focus({ preventScroll: true });
    row?.scrollIntoView({ block: 'nearest' });
  });
}
function show(item: Selection, nested = false, automatic = false) {
  if (editing.value || busy.value) return;
  if (!automatic) viewDetail.value = true;
  if (nested) {
    remember();
    tab.value = item.kind;
    text.value = '';
    filter.value = '';
    taskType.value = '';
    onlyPending.value = false;
  } else trail.value = [];
  taskView.value = 'definition';
  activeReview.value = '';
  createdTask.value = '';
  selected.value = item;
  editing.value = false;
  error.value = '';
  open.value = true;
  if (nested || detail.value)
    void nextTick(() => {
      // 搜索结果变化时保留输入焦点，关联跳转时才将焦点移入详情。
      if (nested || document.activeElement?.closest('.model-list li')) detail.value?.focus();
      detail.value?.parentElement?.scrollTo(0, 0);
    });
}
let savedInputs = '';
function currentInputs() {
  return JSON.stringify([draft.value, assessing.value]);
}
useEventListener(window, 'beforeunload', (event) => {
  if (editing.value && savedInputs !== currentInputs()) event.preventDefault();
});
function begin() {
  if (!model.value) return;
  createdTask.value = '';
  viewDetail.value = true;
  draft.value = structuredClone(toRaw(model.value));
  fresh.value = false;
  supplementing.value = false;
  editing.value = true;
  void nextTick(() => {
    detail.value?.parentElement?.scrollTo(0, 0);
    detail.value?.querySelector('input')?.focus({ preventScroll: true });
  });
  assessing.value = assessmentForm(task.value?.assessment_requirements);
  savedInputs = currentInputs();
  error.value = '';
}
function create(kind: 'knowledge' | 'composite', sources?: SourceSelection) {
  begin();
  if (!draft.value) return;
  const chapter = filter.value || chapters.value[0]?.node.node_id || '';
  if (kind === 'knowledge') {
    const k = {
      chapter_id: chapter,
      source_nodes: [],
      reuse_nodes: [],
      intent_refs: [],
      key: crypto.randomUUID(),
      name: '',
      meaning: '',
      applicability: '',
    };
    draft.value.knowledge.push(k);
    const first = newTask(chapter, k);
    draft.value.tasks.push(first);
    createdTask.value = first.key;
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
  }
  addRequirement();
  fresh.value = true;
  assessing.value = assessmentForm();
  open.value = true;
  savedInputs = currentInputs();
  trail.value = [];
}
function appendTask() {
  if (!knowledge.value || !model.value) return;
  remember();
  begin();
  if (!draft.value) return;
  const added = newTask(
    knowledge.value.chapter_id || filter.value || chapters.value[0]?.node.node_id || '',
    knowledge.value,
  );
  added.intent_refs = [...(knowledge.value.intent_refs ?? [])];
  added.source_nodes = [...(knowledge.value.source_nodes ?? [])];
  added.reuse_nodes = [...(knowledge.value.reuse_nodes ?? [])];
  draft.value.tasks.push(added);
  selected.value = { kind: 'tasks', key: added.key };
  fresh.value = true;
  addRequirement();
  assessing.value = assessmentForm();
  savedInputs = currentInputs();
}
function back() {
  const previous = trail.value.pop();
  if (previous) {
    tab.value = previous.item.kind;
    text.value = previous.filters.text;
    filter.value = previous.filters.chapter;
    taskType.value = previous.filters.type;
    onlyPending.value = previous.filters.pending;
    selected.value = previous.item;
    taskView.value = previous.view;
    activeReview.value = previous.review;
    editing.value = false;
    error.value = '';
    void nextTick(() => {
      const el = detail.value;
      if (!el?.parentElement) return;
      (el.querySelectorAll('button')[previous.focus] ?? el).focus({ preventScroll: true });
      el.parentElement.scrollTop = previous.scroll;
    });
  } else open.value = false;
}
async function persist() {
  if (!draft.value || !props.save || busy.value || !editable.value) return;
  if (
    knowledge.value &&
    (!knowledge.value.name.trim() ||
      !knowledge.value.meaning.trim() ||
      !knowledge.value.applicability.trim())
  ) {
    error.value = '请填写知识名称、含义和适用条件。';
    return;
  }
  error.value = '';
  if (task.value) {
    if (!task.value.name.trim() || !task.value.chapter_id) {
      error.value = '请填写任务名称并选择章节。';
      return;
    }
    if (relationships.value && !relationships.value.validate()) return;
    if (task.value.capability_requirements.some((r) => !r.text.trim())) {
      error.value = '请填写每一项能力要求，或移除空白条目。';
      return;
    }
    if (
      fresh.value &&
      (!task.value.description.trim() ||
        !task.value.capability_requirements.length ||
        !task.value.source_nodes.length)
    ) {
      error.value = '请补全知识与任务定义，至少保留一项能力要求和一处任务来源。';
      return;
    }
    const { understanding, transfer } = assessing.value;
    const rows = understanding.rows.map((r) => ({ ...r, text: r.text.trim() }));
    if (
      task.value.task_type === 'knowledge_application' &&
      understanding.enabled &&
      (!understanding.goal.trim() ||
        !rows.length ||
        rows.some((r) => !r.text) ||
        new Set(rows.map((r) => r.text)).size !== rows.length)
    ) {
      error.value = '请填写理解目标和至少一条理解要求，要求不能留空或重复。';
      return;
    }
    task.value.assessment_requirements = {
      understanding:
        task.value.task_type === 'knowledge_application' && understanding.enabled
          ? { goal: understanding.goal.trim(), requirements: rows }
          : null,
      transfer_constraint: transfer.trim() || null,
    };
  }
  busy.value = true;
  error.value = '';
  try {
    await props.save(commandModel(draft.value));
    editing.value = false;
    createdTask.value = '';
    if (fresh.value) back();
  } catch (e) {
    error.value = (e as Error).message;
  } finally {
    busy.value = false;
  }
}
// 单项和整组移除分别预检。确认期间不允许切换对象或重复提交。
async function removeSelected() {
  if (!model.value || !props.save || busy.value || !editable.value) return;
  const current = model.value;
  busy.value = true;
  error.value = '';
  try {
    let command: BookTypes['CapabilityModel'];
    let message: string;
    if (knowledge.value) {
      const k = knowledge.value;
      const { direct } = knowledgeTasks(current, k.key);
      command = withoutKnowledge(current, k.key);
      message =
        '将移除知识「' +
        k.name +
        '」及以下 ' +
        direct.length +
        ' 项直接考查任务：' +
        direct.map((t) => '「' + t.name + '」').join('、') +
        '。不会移除其他任务。';
    } else if (task.value) {
      const t = task.value;
      command = withoutTask(current, t);
      message = '仅移除任务「' + t.name + '」。';
      if (t.knowledge_key)
        message +=
          '原知识仍有 ' +
          (knowledgeTasks(current, t.knowledge_key).direct.length - 1) +
          ' 项直接考查任务。';
    } else return;
    try {
      await ElMessageBox.confirm(message, '确认删除', {
        confirmButtonText: '删除',
        cancelButtonText: '取消',
        type: 'warning',
      });
    } catch {
      return;
    }
    if (model.value !== current) throw Error('当前版本已更新，请重新核对删除范围。');
    await props.save(command);
    open.value = false;
  } catch (e) {
    error.value = (e as Error).message;
  } finally {
    busy.value = false;
  }
}
function addRequirement() {
  const rows = task.value?.capability_requirements;
  if (!rows) return;
  const retired = data.value?.retired_requirements?.[task.value!.key] ?? [];
  const last = Math.max(
    0,
    ...[...rows, ...retired.map((id) => ({ id }))].map((r) =>
      /^R\d+$/.test(r.id) ? Number(r.id.slice(1)) : 0,
    ),
  );
  rows.push({ id: 'R' + (last + 1), text: '', source_nodes: [] });
}
async function cancel() {
  if (busy.value || (savedInputs !== currentInputs() && !(await allowDiscard()))) return;
  if (fresh.value) back();
  createdTask.value = '';
  editing.value = false;
  error.value = '';
}
watch(
  () => model.value,
  () => {
    if (open.value && !editing.value && !task.value && !knowledge.value) open.value = false;
  },
);
watch(error, async (message) => {
  if (message) {
    await nextTick();
    detail.value?.querySelector<HTMLElement>('.problem')?.focus();
  }
});
// 列表只决定直接浏览的范围。从关联跳转时，原列表和滚动位置由返回记录保留。
const choices = computed(() =>
  tab.value === 'knowledge' ? filteredKnowledge.value : filteredTasks.value,
);
const currentIndex = computed(() =>
  selected.value?.kind === tab.value
    ? choices.value.findIndex((v) => v.key === selected.value?.key)
    : -1,
);
const sources = computed(() =>
  Array.from(
    new Set([
      ...(knowledge.value?.source_nodes ?? []),
      ...(knowledge.value?.reuse_nodes ?? []),
      ...[...(admission.value?.extraction ?? []), ...(admission.value?.review ?? [])].flatMap(
        (item) => item.node_ids,
      ),
    ]),
  ),
);
function step(index: number) {
  const item = choices.value[index];
  if (item) {
    show({ kind: tab.value, key: item.key });
    void nextTick(() => {
      detail.value
        ?.closest('.teaching-model')
        ?.querySelector('.model-list li:is(.active, .chosen)')
        ?.scrollIntoView({ block: 'nearest' });
    });
  }
}
function switchTab(value: string | number) {
  if (value !== 'tasks' && value !== 'knowledge') return;
  trail.value = [];
  text.value = '';
  taskType.value = '';
  onlyPending.value = false;
  tab.value = value;
}
watch(
  [choices, open, editing, busy],
  () => {
    if (editing.value || busy.value) return;
    if (!open.value || currentIndex.value < 0) {
      const first = choices.value[0];
      if (first) show({ kind: tab.value, key: first.key }, false, true);
      else {
        open.value = false;
        selected.value = undefined;
      }
    }
  },
  { immediate: true },
);
defineExpose({ firstReview, editing });
</script>
<template>
  <LegacyTeachingView v-if="!model" :edition="edition" />
  <div v-else class="teaching-model">
    <div
      v-show="!singlePane || !viewDetail || !open"
      ref="listElement"
      class="model-list"
      :inert="editing || busy"
    >
      <ElTabs :model-value="tab" aria-label="模型内容" @update:model-value="switchTab"
        ><ElTabPane name="knowledge"
          ><template #label
            >知识 <span class="count">{{ model.knowledge.length }}</span></template
          ></ElTabPane
        ><ElTabPane name="tasks"
          ><template #label
            >任务 <span class="count">{{ model.tasks.length }}</span></template
          ></ElTabPane
        ></ElTabs
      >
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
          ><ElOption label="知识理解任务" value="knowledge_understanding" /><ElOption
            label="知识运用任务"
            value="knowledge_application"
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
          ><ElButton @click="create('knowledge')">新增知识与理解任务</ElButton
          ><ElButton type="primary" plain @click="create('composite')"
            >新增知识运用任务</ElButton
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
          :active="selected?.kind === 'knowledge' ? selected.key : undefined"
          @select="(key) => show({ kind: 'knowledge', key })"
        >
          <template #action="{ item }">
            <small class="knowledge-count"
              >直接考查 {{ knowledgeTasks(model, item.key).direct.length }}
              <span v-if="reviews.some((r) => r.candidate_key === item.key && pending(r))">
                · 待核对
                {{ reviews.filter((r) => r.candidate_key === item.key && pending(r)).length }}</span
              >
            </small>
          </template>
        </KnowledgeList>
        <ElEmpty v-else description="当前范围暂无知识" :image-size="48" /> </template
      ><template v-else>
        <ul v-if="filteredTasks.length">
          <li
            v-for="(t, index) in filteredTasks"
            :key="t.key"
            :class="{ chosen: selected?.kind === 'tasks' && selected.key === t.key }"
            :data-task-key="t.key"
            class="task-row"
          >
            <span class="order">{{ String(index + 1).padStart(2, '0') }}</span>
            <ElButton link type="primary" @click="show({ kind: 'tasks', key: t.key })">{{
              t.name
            }}</ElButton>
            <small
              >{{ label(t) }} · {{ chapterOf(t.chapter_id) }}
              <template v-if="t.related_knowledge.length">
                · 教学中运用 {{ t.related_knowledge.length }} 项知识</template
              ><template v-if="t.prerequisites.length">
                · 前置任务 {{ t.prerequisites.length }}</template
              >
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
    <div v-if="open" v-show="!singlePane || viewDetail" class="model-panel">
      <div class="model-scroll">
        <section v-if="data && (task || knowledge)" ref="detail" class="detail" tabindex="-1">
          <div class="detail-heading">
            <ElButton v-if="singlePane && !editing" link type="primary" @click="returnToList"
              >‹ 返回列表</ElButton
            >
            <ElButton v-if="trail.length && !editing" link type="primary" @click="back"
              >‹ 返回上一项</ElButton
            >
            <ElTag size="small" effect="light">{{
              knowledge ? '知识点' : task ? label(task) : ''
            }}</ElTag>
            <span v-if="task">{{ chapterOf(task.chapter_id) }}</span>
            <div v-if="!editing && currentIndex >= 0">
              <ElButton
                text
                aria-label="上一项"
                :disabled="currentIndex === 0"
                @click="step(currentIndex - 1)"
                >‹</ElButton
              >
              <ElButton
                text
                aria-label="下一项"
                :disabled="currentIndex + 1 === choices.length"
                @click="step(currentIndex + 1)"
                >›</ElButton
              >
            </div>
          </div>
          <h2>{{ knowledge ? knowledge.name || '新增知识' : task?.name || '新增任务' }}</h2>
          <p v-if="editing && supplementing">
            已带入核对项的教材出处。保存草稿后，核对项仍待处理。
          </p>
          <p v-if="error" role="alert" tabindex="-1" class="problem">{{ error }}</p>
          <template v-if="knowledge">
            <template v-if="editing"
              ><label>知识名称<ElInput v-model="knowledge.name" /></label
              ><label>含义<ElInput v-model="knowledge.meaning" type="textarea" /></label>
              <template v-if="intentOptions.length"
                ><label v-if="intentOptions.length"
                  >教学意图<ElSelect
                    multiple
                    filterable
                    collapse-tags
                    :model-value="intentKeys(knowledge)"
                    @update:model-value="selectIntents(knowledge!, $event)"
                    ><ElOption
                      v-for="o in intentOptions"
                      :key="o.value"
                      v-bind="o" /></ElSelect></label
                ><label
                  >所属章节<ElSelect
                    v-model="knowledge.chapter_id"
                    @change="knowledge.source_nodes = []"
                    ><ElOption
                      v-for="c in chapters"
                      :key="c.node.node_id"
                      :value="c.node.node_id"
                      :label="c.title" /></ElSelect
                ></label>
                <label
                  >知识来源<ElSelect
                    v-model="knowledge.source_nodes"
                    aria-label="知识来源"
                    multiple
                    filterable
                    collapse-tags
                    ><ElOption
                      v-for="n in nodes.filter((n) =>
                        within(n.node.node_id, knowledge!.chapter_id ?? ''),
                      )"
                      :key="n.node.node_id"
                      :value="n.node.node_id"
                      :label="n.title" /></ElSelect
                ></label>
                <label
                  >复用出处<ElSelect
                    v-model="knowledge.reuse_nodes"
                    multiple
                    filterable
                    collapse-tags
                  >
                    <ElOption
                      v-for="n in nodes.filter(
                        (n) =>
                          !knowledge!.source_nodes?.includes(n.node.node_id) &&
                          !['book', 'unit', 'chapter', 'section', 'heading', 'group'].includes(
                            n.node.node_kind,
                          ),
                      )"
                      :key="n.node.node_id"
                      :value="n.node.node_id"
                      :label="n.title"
                    /> </ElSelect
                ></label> </template
              ><label>适用条件<ElInput v-model="knowledge.applicability" type="textarea" /></label>
              <h3 v-if="fresh">配套知识理解任务</h3>
            </template>
            <ElTabs v-else v-model="taskView" aria-label="知识详情内容">
              <ElTabPane name="definition" label="知识详情">
                <dl>
                  <dt>知识含义</dt>
                  <dd>{{ knowledge.meaning }}</dd>
                  <dt>适用条件</dt>
                  <dd>{{ knowledge.applicability }}</dd>
                </dl>
                <section
                  v-for="group in knowledgeGroups"
                  :key="group.title"
                  class="knowledge-tasks"
                >
                  <div class="review-tools">
                    <h3>{{ group.title }} · {{ group.items.length }}</h3>
                    <ElButton
                      v-if="editable && group.title === '直接考查' && !group.items.length"
                      type="primary"
                      plain
                      :disabled="busy"
                      @click="appendTask"
                      >添加知识理解任务</ElButton
                    >
                  </div>
                  <p>{{ group.hint }}</p>
                  <p v-if="!group.items.length">
                    {{
                      group.title === '直接考查' ? '请添加直接考查任务后再发布。' : '暂无关联任务'
                    }}
                  </p>
                  <div v-for="item in group.items" :key="item.key" class="task-row">
                    <component
                      :is="group.title === '直接考查' ? ListChecks : Layers"
                      :size="17"
                      class="relation-icon"
                    />
                    <ElButton link @click="show({ kind: 'tasks', key: item.key }, true)">{{
                      item.name
                    }}</ElButton>
                    <small>{{ item.description }}</small>
                    <ElButton
                      v-if="pendingFor(item.key).length"
                      link
                      type="warning"
                      @click="
                        show({ kind: 'tasks', key: item.key }, true);
                        reveal(firstTaskIssue(item.key)!.key);
                      "
                      >待核对 {{ pendingFor(item.key).length }}</ElButton
                    >
                  </div>
                </section>
                <TeachingReviewPanel
                  v-for="r in reviews.filter((r) => r.candidate_key === knowledge?.key)"
                  :key="r.key"
                  v-bind="reviewProps"
                  :review="r"
                  :expanded="activeReview === r.key"
                  @toggle="toggleReview(r)"
                  @source="viewSource"
                  @edit="show($event, true)"
                />
              </ElTabPane>
              <ElTabPane
                name="evidence"
                :label="audit ? '提炼依据 · ' + audit.criteria.length : '提炼依据'"
                lazy
              >
                <TeachingIntentEvidence
                  v-if="knowledge.intent_refs?.length"
                  :intents="evidenceFor(knowledge)"
                  :source-name="sourceName"
                  :format-reason="formatReason"
                  @source="viewSource"
                />
                <template v-else-if="admission && audit">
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
                </p></ElTabPane
              >
              <ElTabPane name="sources" label="教材出处" lazy>
                <p v-if="!sources.length">此知识没有自动提炼出处。可查看直接考查任务的教材出处。</p>
                <ElButton
                  v-for="id in sources"
                  :key="id"
                  class="source-link"
                  link
                  @click="viewSource(id)"
                  >{{ sourceName(id) }} ↗</ElButton
                >
              </ElTabPane>
            </ElTabs>
          </template>
          <template v-if="task">
            <ElTag v-if="editing && knowledge">{{ label(task) }}</ElTag>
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
                >任务来源<ElSelect
                  v-model="task.source_nodes"
                  aria-label="任务来源"
                  multiple
                  filterable
                  collapse-tags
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
              <label v-if="intentOptions.length"
                >教学意图<ElSelect
                  multiple
                  filterable
                  collapse-tags
                  :model-value="intentKeys(task)"
                  @update:model-value="selectIntents(task!, $event)"
                  ><ElOption
                    v-for="o in intentOptions"
                    :key="o.value"
                    v-bind="o" /></ElSelect></label
              ><label>任务描述<ElInput v-model="task.description" type="textarea" /></label>
              <h3>能力要求</h3>
              <div
                v-for="(r, i) in task.capability_requirements"
                :key="r.id"
                class="requirement-row"
              >
                <label>要求 {{ i + 1 }}<ElInput v-model="r.text" type="textarea" /></label>
                <ElSelect
                  v-if="intentOptions.length"
                  v-model="r.source_nodes"
                  multiple
                  collapse-tags
                  filterable
                  :aria-label="r.id + ' 教材依据'"
                  placeholder="教材依据"
                  ><ElOption
                    v-for="id in [...task.source_nodes, ...task.reuse_nodes]"
                    :key="id"
                    :label="sourceName(id)"
                    :value="id"
                /></ElSelect>
                <ElButton link type="danger" @click="task.capability_requirements.splice(i, 1)"
                  >移除要求</ElButton
                >
              </div>
              <ElButton @click="addRequirement">添加能力要求</ElButton>
              <h3>评估要求</h3>
              <p>独立评估本任务的全部能力要求。知识理解任务不另设理解专项。</p>
              <fieldset v-if="task.task_type === 'knowledge_application'" class="assessment-choice">
                <legend>理解</legend>
                <ElRadioGroup v-model="assessing.understanding.enabled" aria-label="理解评估方式">
                  <ElRadio :value="true">单独评估</ElRadio
                  ><ElRadio :value="false">不单独评估</ElRadio>
                </ElRadioGroup>
                <template v-if="assessing.understanding.enabled">
                  <label
                    >理解目标<ElInput
                      v-model="assessing.understanding.goal"
                      placeholder="需要解释本任务中的什么原理或机制？"
                  /></label>
                  <strong>理解要求</strong><small>每条都必须满足，整体判定一次。</small>
                  <div
                    v-for="(row, i) in assessing.understanding.rows"
                    :key="row.id"
                    class="understanding-row"
                  >
                    <ElInput
                      v-model="row.text"
                      type="textarea"
                      :aria-label="'理解要求 ' + (i + 1)"
                      :placeholder="'要求 ' + (i + 1) + '，学生要说明什么？'"
                    />
                    <ElButton
                      link
                      type="danger"
                      :disabled="assessing.understanding.rows.length === 1"
                      @click="assessing.understanding.rows.splice(i, 1)"
                      >删除</ElButton
                    >
                  </div>
                  <ElButton link type="primary" @click="addUnderstanding">＋ 添加理解要求</ElButton>
                </template>
              </fieldset>
              <fieldset class="assessment-choice">
                <legend>迁移</legend>
                <small>留空采用通用规则。迁移是否启用由发布前的基准题核验决定。</small>
                <label
                  >补充约束（选填）<ElInput
                    v-model="assessing.transfer"
                    type="textarea"
                    maxlength="4096"
                    placeholder="只填写本任务特有的限制，保持能力目标和全部能力要求不变"
                /></label>
              </fieldset>
              <p>保持按已启用的方面安排延时复测。</p>
              <label v-if="task.knowledge_key"
                >证据不足示例<ElInput v-model="task.insufficient_example" /></label
            ></template>
            <template v-else>
              <div v-if="pendingFor(task.key).length" class="task-meta">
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
                  </section>
                  <section class="criteria-block">
                    <h3>能力要求</h3>
                    <ol v-if="task.capability_requirements.length" aria-label="能力要求">
                      <li v-for="r in task.capability_requirements" :key="r.id">
                        {{ r.text }}
                        <div v-if="r.source_nodes?.length" class="requirement-links">
                          <ElButton
                            v-for="(node, i) in r.source_nodes"
                            :key="node"
                            link
                            type="primary"
                            :title="sourceName(node)"
                            :aria-label="r.id + ' 教材依据 ' + (i + 1) + ' ' + sourceName(node)"
                            @click="viewSource(node)"
                            >依据 {{ i + 1 }}</ElButton
                          >
                        </div>
                      </li>
                    </ol>
                    <p v-else>尚未填写能力要求。</p>
                    <p v-if="task.insufficient_example" class="counterexample">
                      <strong>证据不足示例</strong>{{ task.insufficient_example }}
                    </p>
                  </section>
                  <section class="assessment-block">
                    <h3>评估要求</h3>
                    <dl>
                      <dt>独立</dt>
                      <dd>独立完成本任务的全部要求。</dd>
                      <dt>理解</dt>
                      <dd v-if="currentAssessment.understanding.enabled">
                        {{ currentAssessment.understanding.goal }}
                        <ol>
                          <li
                            v-for="r in currentAssessment.understanding.rows.filter((r) => r.text)"
                            :key="r.id"
                          >
                            {{ r.text }}
                          </li>
                        </ol>
                      </dd>
                      <dd v-else>不单独评估</dd>
                      <dt>迁移</dt>
                      <dd>
                        {{
                          !task.assessment_requirements
                            ? '尚未设置'
                            : currentAssessment.transfer ||
                              '沿用通用规则，迁移是否启用由基准题核验决定。'
                        }}
                      </dd>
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
                </ElTabPane>
                <ElTabPane name="anchors" label="基准题" lazy>
                  <AnchorPanel
                    v-if="taskView === 'anchors'"
                    :key="task.key + edition.revision"
                    :edition="edition"
                    :session="session"
                    :task-key="task.key"
                  />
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
                  <TeachingIntentEvidence
                    v-if="task.intent_refs?.length"
                    :intents="evidenceFor(task)"
                    :source-name="sourceName"
                    :format-reason="formatReason"
                    @source="viewSource"
                  />
                  <section v-else class="task-evidence">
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
                <ElTabPane name="sources" label="教材出处" lazy>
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
          <TaskRelations
            v-if="task && (editing || taskView === 'definition')"
            ref="relationships"
            :model-value="task"
            :model="data"
            :original="model.tasks.find((item) => item.key === task?.key)"
            :editing="editing"
            :fixed-core="!!knowledge"
            :sources="relationSources"
            :review-titles="currentReviews.map((r) => r.title)"
            @open="show($event, true)"
            @source="viewSource"
          />
        </section>
      </div>
      <template v-if="editable"
        ><div class="footer">
          <template v-if="editing"
            ><ElButton :disabled="busy" @click="cancel">取消</ElButton
            ><ElButton type="primary" :loading="busy" @click="persist">保存草稿</ElButton></template
          >
          <template v-else
            ><ElButton type="danger" plain :disabled="busy" @click="removeSelected">{{
              knowledge ? '移除整组' : '删除'
            }}</ElButton
            ><ElButton type="primary" :disabled="busy" @click="begin">编辑</ElButton></template
          >
        </div></template
      >
    </div>
    <ElEmpty v-else-if="!singlePane" class="model-panel" description="请选择知识或任务" />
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
.requirement-links {
  display: flex;
  flex-wrap: wrap;
  gap: 4px 12px;
  margin: 4px 0;
}
.requirement-links .el-button {
  margin: 0;
  font-size: 13px;
}

.teaching-model {
  display: grid;
  grid-template-columns: clamp(270px, 24vw, 324px) minmax(0, 1fr);
  gap: 18px;
  height: max(540px, calc(100dvh - 164px));
}
.model-list,
.model-panel {
  min-width: 0;
  border-radius: 12px;
  border: 1px solid var(--el-border-color);
  background: white;
  overflow: auto;
}
.model-list {
  padding: 6px 16px 14px;
}
.model-list[inert] {
  opacity: 0.65;
}
.model-panel {
  display: flex;
  flex-direction: column;
  overflow: hidden;
}
.model-scroll {
  flex: 1;
  overflow: auto;
  padding: 16px 28px 22px;
}
.model-panel .detail {
  outline: 0;
}
.model-panel .detail > h2 {
  font-size: 21px;
  margin: 8px 0;
}
.detail-heading {
  display: flex;
  align-items: center;
  gap: 10px;
  font-size: 13px;
  color: var(--color-muted);
  flex-wrap: wrap;
}
.detail-heading > div {
  margin-left: auto;
}
.detail-heading .el-button.is-text {
  font-size: 22px;
  margin: 0;
}
.count {
  margin-left: 6px;
  padding: 2px 6px;
  border-radius: 5px;
  background: #eff3fb;
  font-size: 12px;
}
.model-list .task-row {
  position: relative;
  margin: 3px 0;
  padding: 12px 10px 12px 36px;
  border: 0;
  border-radius: 8px;
}
.model-list .order {
  position: absolute;
  left: 10px;
  top: 14px;
  font-size: 12px;
  color: var(--color-muted);
}
.model-list .chosen,
.model-list li:hover {
  background: var(--admin-selected);
}
.model-list .task-row button:first-of-type {
  color: var(--el-text-color-primary);
  justify-self: start;
}
.model-list .chosen button:first-of-type {
  color: var(--el-color-primary);
  font-weight: 600;
}
.model-panel .footer {
  padding: 12px 20px;
  border-top: 1px solid var(--color-line);
  margin: 0;
}
.model-panel .detail .source-link {
  display: flex;
  width: 100%;
  justify-content: start;
  text-align: left;
  white-space: normal;
  height: auto;
  padding: 14px 0;
  margin: 0;
  border-bottom: 1px solid var(--el-border-color-light);
  line-height: 1.6;
}
.model-panel .detail dt {
  font-weight: 600;
  color: var(--el-text-color-primary);
}
.model-panel .detail dd {
  margin: 6px 0 20px;
  line-height: 1.8;
}
.model-panel .detail .assessment-block dl {
  display: grid;
  grid-template-columns: auto 1fr;
  border: 1px solid var(--el-border-color-light);
  border-radius: 8px;
  overflow: hidden;
}
.model-panel .detail .assessment-block :is(dt, dd) {
  padding: 10px 14px;
  margin: 0;
  line-height: 1.6;
  border-bottom: 1px solid var(--el-border-color-light);
}
.model-panel .assessment-block dt {
  background: #f6f8fc;
}
@media (max-width: 959px) {
  .teaching-model {
    grid-template-columns: minmax(0, 1fr);
    gap: 12px;
  }
  .detail-heading {
    flex-wrap: wrap;
  }
  .model-list {
    max-height: 100%;
  }
  .model-scroll {
    padding: 12px 16px;
  }
}
.filters,
.actions,
.footer {
  display: flex;
  gap: 8px;
  flex-wrap: wrap;
  margin: 8px 0;
}
.actions .el-button {
  margin: 0;
  flex: 1;
  padding-inline: 8px;
}
.teaching-model :deep(.review .summary) {
  scroll-margin-top: 18px;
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
.knowledge-count {
  flex: none;
  margin-left: 0;
}
.teaching-model :deep(.knowledge-list li > button) {
  min-width: 0;
  height: auto;
  line-height: 1.6;
  white-space: normal;
}
.detail {
  overflow-wrap: anywhere;
  line-height: 1.6;
}
.detail:focus {
  outline: none;
}
.knowledge-tasks {
  margin: 20px 0;
}
.knowledge-tasks .review-tools h3 {
  margin: 0;
}
.knowledge-tasks .task-row {
  position: relative;
  padding: 12px 14px 12px 54px;
  border: 1px solid var(--el-border-color-light);
  border-radius: 9px;
  margin: 10px 0;
}
.relation-icon {
  position: absolute;
  left: 12px;
  top: 14px;
  color: var(--el-color-primary);
  background: var(--admin-selected);
  padding: 8px;
  box-sizing: content-box;
  border-radius: 8px;
}
.knowledge-tasks .task-row button:first-of-type {
  font-weight: 600;
  justify-self: start;
  grid-column: 1;
}
.knowledge-tasks .task-row small {
  color: var(--el-text-color-secondary);
}
.task-row :deep(.el-button) {
  max-width: 100%;
  height: auto;
  text-align: left;
  white-space: normal;
  line-height: 1.6;
  overflow-wrap: anywhere;
}
@media (max-width: 600px) {
  .detail :deep(.el-button),
  .footer :deep(.el-button) {
    min-height: 40px;
  }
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
.task-row > button:last-of-type:not(:first-of-type) {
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
.understanding-row {
  display: flex;
  gap: 12px;
  align-items: center;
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
