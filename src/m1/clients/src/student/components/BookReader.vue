<script setup lang="ts">
// 组织空间所采用的教材原页、章节任务和目标进度，支持按任务回到原页。
import { computed, nextTick, ref, watch } from 'vue';
import { Check, ChevronRight } from '@lucide/vue';
import { ApiError, get } from '../../shared/api/http';
import {
  outline,
  type BookSession,
  type BookTypes,
  type MapTask,
} from '../../shared/book/editions';
import { Button } from './ui/button';
import ReadingSelect from './ui/ReadingSelect.vue';
import { CheckboxRoot, CheckboxIndicator } from 'reka-ui';
import BookTaskDetail from '../features/book/BookTaskDetail.vue';
import BookDirectory from '../features/book/BookDirectory.vue';
import { states, taskProgress, type State } from '../features/book/taskProgress';

import OriginalPage from '../../shared/book/OriginalPage.vue';
import KnowledgeOverview from '../../shared/book/KnowledgeOverview.vue';
const byKnowledge = ref(false);
const props = defineProps<{
  space: string;
  session: BookSession;
  adoption: BookTypes['AdoptionView'];
  goalRefresh: number;
}>();
const emit = defineEmits<{
  retest: [suggestion: BookTypes['SpaceGoalView']['retest']];
  review: [path: BookTypes['ActivityView'][]];
  ask: [task: string, method: string];
}>();
const originalFrom = ref('');
const book = ref<BookTypes['StudentBook']>(),
  legacy = ref(false),
  error = ref(''),
  tab = ref('任务列表');
const filter = ref(''),
  page = ref(''),
  stack = ref<{ task: MapTask; method: string }[]>([]);
const retry = ref(0),
  goalOnly = ref(true),
  status = ref('all');
const tasksFromDirectory = ref(false);
let directoryOffset = 0;
let directoryControl: HTMLElement | null = null;
const goal = ref<BookTypes['SpaceGoalView']>(),
  goalError = ref(''),
  goalRetry = ref(0);
const currentResult = computed(() => {
  const view = goal.value,
    basis = props.adoption.target_basis_ref,
    result = view?.current;
  if (
    view?.target_basis_ref.id === basis.id &&
    view.target_basis_ref.owner === basis.owner &&
    view.target_basis_ref.type === basis.type &&
    view.target_basis_ref.revision === basis.revision &&
    result?.current_state_applied &&
    result.scope_id === props.space &&
    result.target_basis_ref === basis.id
  )
    return result;
  return undefined;
});
const evaluationNotice = computed(() => {
  if (goalError.value) return '达标情况暂时无法更新。';
  if (goal.value?.evaluation_processing === 'failed')
    return currentResult.value
      ? '本次评价未完成，当前显示上次结果。'
      : '本次评价未完成，暂时无法判断是否达标。';
  if (goal.value?.evaluation_processing === 'pending')
    return '评价更新中。暂时无法确定涉及哪些任务。';
  if (goal.value?.pending) return '当前目标还没有评价结果。';
  return '';
});
watch(
  () => [props.space, props.adoption.target_basis_ref.id, props.goalRefresh, goalRetry.value],
  async ([space, basis], previous, cleanup) => {
    const c = new AbortController();
    cleanup(() => c.abort());
    if (space !== previous?.[0] || basis !== previous?.[1]) {
      goal.value = undefined;
      goalError.value = '';
    }
    try {
      const result = await get('/api/m1/learning-spaces/{space_id}/goal', {
        session: props.session,
        params: { space_id: props.space },
        signal: c.signal,
      });
      if (!c.signal.aborted) {
        if (
          result.target_basis_ref.id !== basis ||
          (result.extraction_id !== undefined &&
            result.extraction_id !== (props.adoption.snapshot.extraction_id ?? null)) ||
          (result.current &&
            (result.current.scope_id !== space || result.current.target_basis_ref !== basis))
        )
          throw new Error('目标已更新，请重新进入学习空间。');
        goal.value = result;
        goalError.value = '';
        emit('retest', result.retest);
      }
    } catch (e) {
      if (!c.signal.aborted) goalError.value = (e as Error).message;
    }
  },
  { immediate: true },
);
const reader = ref<HTMLElement>();
function toTop() {
  nextTick(() => reader.value?.closest('.reader-content')?.scrollTo({ top: 0 }));
}
function storageKey() {
  return 'deermind:reading:' + props.space + ':' + book.value?.tree.edition_id;
}
watch(page, (id) => {
  if (id && book.value) {
    try {
      localStorage.setItem(storageKey(), id);
    } catch {
      /* 禁用存储时仍可在当前页面翻页。 */
    }
  }
});
watch(
  () => [props.space, props.adoption.target_basis_ref.id, retry.value],
  async (_, __, cleanup) => {
    const c = new AbortController();
    cleanup(() => c.abort());
    book.value = undefined;
    legacy.value = false;
    error.value = '';
    page.value = '';
    tasksFromDirectory.value = false;
    directoryOffset = 0;
    directoryControl = null;
    originalFrom.value = '';
    goalOnly.value = true;
    byKnowledge.value = false;
    status.value = 'all';
    filter.value = '';
    stack.value = [];
    tab.value = '任务列表';
    try {
      const data = await get('/api/m1/learning-spaces/{space_id}/book', {
        session: props.session,
        params: { space_id: props.space },
        signal: c.signal,
      });
      if (!c.signal.aborted) {
        // 先核对采用的提取版本及其树版本，避免把新目录套到旧任务上。
        if (
          data.tree.edition_id !== data.extraction.tree_id ||
          (props.adoption.snapshot.extraction_id &&
            props.adoption.snapshot.extraction_id !== data.extraction.edition_id)
        )
          throw new Error('教材版本与当前学习目标不一致。');
        book.value = data;
        let saved: string | null = null;
        try {
          saved = localStorage.getItem(storageKey());
        } catch {
          /* 无法恢复上次页码时从当前版本的第一页读起。 */
        }
        page.value =
          data.tree.pages.find((p) => p.page_id === saved)?.page_id ??
          data.tree.pages[0]?.page_id ??
          '';
      }
    } catch (e) {
      if (!c.signal.aborted) {
        if (e instanceof ApiError && e.status === 404) legacy.value = true;
        else error.value = (e as Error).message;
      }
    }
  },
  { immediate: true },
);
const rows = computed(() => outline(book.value?.tree.nodes ?? []));
// 原教材可能用非目录节点组织章节，目录深度只计算实际显示的层级。
const sections = computed(() => {
  type ChapterRow = (typeof rows.value)[number] & { ancestors: string[]; hasChildren: boolean };
  const chapters: ChapterRow[] = [];
  const parents: ChapterRow[] = [];
  for (const row of rows.value) {
    while (parents.length && parents.at(-1)!.depth >= row.depth) parents.pop();
    if (!['unit', 'chapter', 'section'].includes(row.node.node_kind)) continue;
    const parent = parents.at(-1);
    if (parent) parent.hasChildren = true;
    const chapter = { ...row, ancestors: parents.map((p) => p.node.node_id), hasChildren: false };
    chapters.push(chapter);
    parents.push(chapter);
  }
  return chapters;
});
const allTasks = computed(() => book.value?.extraction.entries ?? []);
const parents = computed(() => new Map(rows.value.map((r) => [r.node.node_id, r.node.parent_id])));
function inside(chapter: string, ancestor: string) {
  let id: string | null = chapter;
  const lookup = parents.value;
  while (id) {
    if (id === ancestor) return true;
    id = lookup.get(id) ?? null;
  }
  return false;
}
function groupTasks(entries: MapTask[]) {
  const groups = new Map<string, MapTask>();
  for (const row of entries) {
    const key = row.task_ref.object_id + ':' + row.task_ref.version;
    const item = groups.get(key);
    if (!item) {
      groups.set(key, {
        ...row,
        method_refs: [...row.method_refs],
        method_names: [...row.method_names],
        method_knowledge: [...row.method_knowledge],
        knowledge: [...row.knowledge],
        knowledge_names: [...row.knowledge_names],
        source_nodes: [...(row.source_nodes ?? [])],
      });
      continue;
    }
    row.method_refs.forEach((ref, i) => {
      if (item.method_refs.some((m) => m.object_id === ref.object_id && m.version === ref.version))
        return;
      item.method_refs.push(ref);
      item.method_names.push(row.method_names[i]!);
      item.method_knowledge.push(row.method_knowledge[i]!);
    });
    row.knowledge.forEach((ref, i) => {
      if (item.knowledge.some((k) => k.object_id === ref.object_id && k.version === ref.version))
        return;
      item.knowledge.push(ref);
      item.knowledge_names.push(row.knowledge_names[i]!);
    });
    item.source_nodes = [...new Set([...(item.source_nodes ?? []), ...(row.source_nodes ?? [])])];
  }
  return [...groups.values()];
}
const bookTasks = computed(() => groupTasks(allTasks.value));
const tasks = computed(() =>
  filter.value
    ? groupTasks(allTasks.value.filter((t) => inside(t.chapter_id, filter.value)))
    : bookTasks.value,
);
function same(t: MapTask, r: BookTypes['TaskRef']) {
  return t.task_ref.object_id === r.object_id && t.task_ref.version === r.version;
}
const current = computed(() => stack.value.at(-1));
const related = computed(() => [...bookTasks.value, ...(book.value?.related_tasks ?? [])]);
const progress = computed(
  () =>
    new Map(
      related.value.map((t) => [
        taskKey(t),
        taskProgress(t, props.adoption.snapshot.items, currentResult.value),
      ]),
    ),
);
function taskKey(t: MapTask) {
  return t.task_ref.object_id + ':' + t.task_ref.version;
}
function state(t: MapTask) {
  return progress.value.get(taskKey(t))?.state ?? 'optional';
}
const scopeTitle = computed(
  () =>
    sections.value.find((r) => r.node.node_id === filter.value)?.title ||
    props.adoption.snapshot.textbook_title,
);
const required = computed(() => tasks.value.filter((t) => state(t) !== 'optional'));
const completed = computed(() => required.value.filter((t) => state(t) === 'met').length);
const base = computed(() => (goalOnly.value ? required.value : tasks.value));
const shown = computed(() =>
  base.value.filter((t) => status.value === 'all' || state(t) === status.value),
);
const canGroup = computed(
  () => !!goal.value?.knowledge_groups && props.adoption.snapshot.items.some((i) => i.task_ref),
);
const visibleItems = computed(
  () =>
    new Set(
      shown.value.flatMap(
        (t) => progress.value.get(taskKey(t))?.required.map((i) => i.item_id) ?? [],
      ),
    ),
);
function openItem(item: BookTypes['GoalItem']) {
  const task = shown.value.find((t) => item.task_ref && same(t, item.task_ref));
  if (task) open(task);
}
const filters: State[] = [
  'all',
  'met',
  'strengthen',
  'observed',
  'unknown',
  'untested',
  'unprepared',
  'optional',
];
watch(goalOnly, (checked) => {
  if (checked && status.value === 'optional') status.value = 'all';
});
const filterOptions = computed(() =>
  filters
    .map((value) => ({
      value,
      label: states[value],
      count:
        value === 'all'
          ? base.value.length
          : base.value.filter((task) => state(task) === value).length,
    }))
    .filter(
      ({ value, count }) =>
        (value !== 'unprepared' && value !== 'optional') || count > 0 || status.value === value,
    ),
);
const sectionsById = computed(() => new Map(sections.value.map((s) => [s.node.node_id, s])));
const selectedChapter = computed(() => sectionsById.value.get(filter.value));
const scopeLabel = computed(() =>
  selectedChapter.value?.node.node_kind === 'section' ? '本节' : '本章',
);
const groups = computed(() => {
  const groups = new Map<string, MapTask[]>();
  for (const t of shown.value) {
    const section = sectionsById.value.get(t.chapter_id);
    const id = filter.value || section?.ancestors[0] || section?.node.node_id || '';
    if (!groups.has(id)) groups.set(id, []);
    groups.get(id)!.push(t);
  }
  return [...groups].sort(
    ([a], [b]) =>
      sections.value.findIndex((r) => r.node.node_id === a) -
      sections.value.findIndex((r) => r.node.node_id === b),
  );
});
const currentSection = computed(
  () =>
    current.value &&
    sections.value
      .filter((s) =>
        allTasks.value.some(
          (t) => same(t, current.value!.task.task_ref) && t.chapter_id === s.node.node_id,
        ),
      )
      .map((r) =>
        [...r.ancestors.map((id) => sectionsById.value.get(id)?.title), r.title].join(' › '),
      )
      .join('、'),
);
function pageForTask(task: MapTask) {
  for (const id of [...(task.source_nodes ?? []), task.chapter_id]) {
    const page = rows.value.find((r) => r.node.node_id === id)?.node.covered_page_ids[0];
    if (page) return page;
  }
  return '';
}
function pageLabel(id: string) {
  const pages = book.value?.tree.pages ?? [],
    index = pages.findIndex((p) => p.page_id === id);
  return index >= 0 ? pages[index]!.printed || String(index + 1) : '';
}
function scope(id: string) {
  tasksFromDirectory.value = tab.value === '章节目录' || (tasksFromDirectory.value && !!id);
  filter.value = id;
  stack.value = [];
  showTab('任务列表');
}
let returnOffset = 0;
let returnKey = '';
function back() {
  stack.value.pop();
  if (stack.value.length) return toTop();
  nextTick(() => {
    reader.value?.closest('.reader-content')?.scrollTo({ top: returnOffset });
    reader.value
      ?.querySelector<HTMLElement>('[data-goal-item="' + returnKey + '"]')
      ?.focus({ preventScroll: true });
  });
}
function open(task: MapTask) {
  if (!stack.value.length) {
    returnOffset = reader.value?.closest('.reader-content')?.scrollTop ?? 0;
    returnKey =
      byKnowledge.value && state(task) !== 'optional'
        ? (progress.value.get(taskKey(task))?.required[0]?.item_id ?? '')
        : taskKey(task);
  }
  stack.value.push({ task, method: task.method_refs[0]?.object_id ?? '' });
  toTop();
}
function original(id: string) {
  const from = tab.value;
  if (id) page.value = id;
  showTab('原始教材');
  originalFrom.value = from;
}
function showTab(name: string, restoreFocus = false) {
  const pane = reader.value?.closest('.reader-content');
  if (tab.value === '章节目录' && name !== tab.value) {
    directoryOffset = pane?.scrollTop ?? 0;
    const focused = document.activeElement;
    directoryControl =
      focused instanceof HTMLElement && focused.closest('.directory') ? focused : null;
  }
  originalFrom.value = '';
  tab.value = name;
  nextTick(() => {
    pane?.scrollTo({ top: name === '章节目录' ? directoryOffset : 0 });
    if (name === '章节目录' && restoreFocus) directoryControl?.focus({ preventScroll: true });
  });
}
</script>
<template>
  <slot v-if="legacy" />
  <p v-else-if="error" role="alert">
    {{ error }} <Button variant="outline" size="sm" @click="retry++">重试</Button>
  </p>
  <p v-else-if="!book" role="status">正在读取教材…</p>
  <div v-else ref="reader" class="book-reader">
    <nav aria-label="教材视图">
      <Button
        v-for="name in ['任务列表', '章节目录', '原始教材']"
        :key="name"
        variant="ghost"
        size="sm"
        :aria-pressed="tab === name"
        @click="showTab(name)"
        >{{ name }}</Button
      >
    </nav>
    <template v-if="tab === '任务列表'">
      <div v-if="!current && filter" class="breadcrumbs">
        <Button
          v-if="tasksFromDirectory"
          variant="ghost"
          size="sm"
          class="book-link directory-back"
          @click="showTab('章节目录', true)"
          >‹ 返回章节目录</Button
        >
        <Button variant="ghost" size="sm" class="book-link" @click="scope('')">全书</Button>
        <template v-for="id in sectionsById.get(filter)?.ancestors" :key="id">
          /
          <Button variant="ghost" size="sm" class="book-link" @click="scope(id)">{{
            sectionsById.get(id)?.title
          }}</Button>
        </template>
        / {{ scopeTitle }}
        <Button
          v-if="selectedChapter?.node.covered_page_ids[0]"
          variant="ghost"
          size="sm"
          class="book-link chapter-source"
          @click="original(selectedChapter.node.covered_page_ids[0])"
          >看{{ scopeLabel }}原页 ↗</Button
        >
      </div>
      <section
        v-if="!current || evaluationNotice"
        :class="{ overview: !current }"
        aria-label="学习概览"
      >
        <template v-if="!current">
          <div class="goal-label">当前学习目标</div>
          <h3>{{ adoption.snapshot.target_title }}</h3>
          <p class="goal-count">
            {{ filter ? scopeLabel : '' }}目标任务 {{ required.length }} 项
            <span aria-hidden="true">·</span> 已达标 {{ completed }} 项
          </p>
          <progress
            v-if="required.length > 1"
            aria-label="目标任务达标进度"
            :value="completed"
            :max="required.length"
          />
        </template>
        <p v-if="evaluationNotice" class="reader-status" :role="goalError ? 'alert' : 'status'">
          {{ evaluationNotice }}
          <span v-if="goal?.evaluation_processing && currentResult"
            >上次结果 · {{ new Date(currentResult.created_at).toLocaleString('zh-CN') }}</span
          >
          <Button variant="ghost" size="sm" @click="goalRetry++">{{
            goalError ? '重试读取' : '刷新结果'
          }}</Button>
        </p>
      </section>
      <BookTaskDetail
        v-if="current"
        :key="taskKey(current.task)"
        v-model="current.method"
        :space="space"
        :session="session"
        :adoption="adoption"
        :task="current.task"
        :book="book"
        :current="currentResult"
        :related="related"
        :section="currentSection || '教材'"
        :page-label="pageLabel(pageForTask(current.task))"
        :goal="goal"
        @back="back"
        @open="open"
        @page="original(pageForTask(current.task))"
        @review="emit('review', $event)"
        @ask="emit('ask', current.task.name, $event)"
      />
      <template v-else>
        <div class="filters">
          <label class="check"
            ><CheckboxRoot v-model="goalOnly" class="checkbox" aria-label="只看目标要求"
              ><CheckboxIndicator><Check :size="13" /></CheckboxIndicator></CheckboxRoot
            >只看目标要求</label
          >
          <ReadingSelect
            v-model="status"
            :options="filterOptions"
            prefix="学习状态"
            aria-label="学习状态"
            class="state-select"
          />
        </div>
        <div v-if="canGroup" class="group-switch" role="group" aria-label="任务分组">
          <Button variant="ghost" :aria-pressed="!byKnowledge" @click="byKnowledge = false"
            >按章节查看</Button
          >
          <Button variant="ghost" :aria-pressed="byKnowledge" @click="byKnowledge = true"
            >按知识查看</Button
          >
        </div>
        <template v-if="byKnowledge && goal && canGroup">
          <p class="quiet">按整个目标汇总，筛选只改变下方显示的任务。</p>
          <KnowledgeOverview
            :control="Button"
            :goal="goal"
            :items="adoption.snapshot.items"
            :visible="visibleItems"
            @open="openItem"
          />
          <section v-if="shown.some((t) => state(t) === 'optional')" class="task-group">
            <strong>可选学习 · 不计入当前目标</strong>
            <Button
              v-for="t in shown.filter((t) => state(t) === 'optional')"
              :key="taskKey(t)"
              variant="ghost"
              class="task-row"
              :data-goal-item="taskKey(t)"
              @click="open(t)"
              >{{ t.name }}</Button
            >
          </section>
        </template>
        <template v-else>
          <section v-for="[id, entries] in groups" :key="id" class="task-group">
            <header class="group-heading">
              <Button
                v-if="!filter && id"
                variant="ghost"
                class="chapter-heading"
                @click="scope(id)"
              >
                {{ sectionsById.get(id)?.title }} <ChevronRight aria-hidden="true" :size="14" />
              </Button>
              <strong v-else>{{ filter ? scopeTitle : '其他任务' }}</strong>
              <small>{{ entries.length }} 项任务</small>
            </header>
            <Button
              v-for="t in entries"
              :key="taskKey(t)"
              :data-goal-item="taskKey(t)"
              variant="ghost"
              class="task-row"
              @click="open(t)"
              ><span class="task-name">{{ t.name }}</span
              ><small class="task-state" :class="{ met: state(t) === 'met' }">{{
                states[state(t)]
              }}</small
              ><ChevronRight class="row-arrow" aria-hidden="true" :size="14"
            /></Button>
          </section>
        </template>
        <p v-if="!shown.length" class="quiet">
          当前范围和筛选下没有任务。
          <Button
            v-if="tasksFromDirectory && tasks.length"
            variant="ghost"
            size="sm"
            class="book-link"
            @click="
              goalOnly = false;
              status = 'all';
            "
            >显示{{ scopeLabel }}全部任务</Button
          >
        </p>
      </template>
    </template>
    <section v-else-if="tab === '原始教材'">
      <Button
        v-if="originalFrom"
        variant="ghost"
        size="sm"
        class="book-link"
        @click="showTab(originalFrom, true)"
        >‹
        {{
          originalFrom === '任务列表' && current ? '返回任务详情' : '返回' + originalFrom
        }}</Button
      >
      <OriginalPage
        v-model="page"
        :pages="book.tree.pages"
        :url="'/api/m1/learning-spaces/' + space + '/book/pages'"
        :session="session"
      />
    </section>
    <KeepAlive>
      <BookDirectory
        v-if="tab === '章节目录'"
        :key="book.tree.edition_id"
        :title="adoption.snapshot.textbook_title"
        :sections="sections"
        :pages="book.tree.pages"
        :entries="allTasks"
        :state-of="state"
        :notice="evaluationNotice"
        @original="original"
        @tasks="scope"
      />
    </KeepAlive>
  </div>
</template>
<style scoped>
.book-reader {
  container: textbook / inline-size;
  color: var(--foreground);
  font: var(--study-font-body);
  overflow-wrap: anywhere;
  min-width: 0;
}
.book-reader nav,
.check {
  display: flex;
  align-items: center;
  gap: 0.4rem;
}
.book-reader nav {
  position: sticky;
  top: -14px;
  z-index: 1;
  padding-block: 0.15rem;
  background: var(--study-reader);
  border-bottom: 1px solid var(--border);
  margin-bottom: 0.75rem;
}
nav button {
  border-radius: 0;
  border-bottom: 2px solid transparent;
}
.group-switch button {
  min-height: 40px;
}
.group-switch [aria-pressed='true'],
nav [aria-pressed='true'] {
  color: var(--primary);
  border-color: currentColor;
}
.book-reader :deep(h3) {
  font-size: 1.12rem;
  font-weight: 650;
  margin: 0.7rem 0 0.35rem;
}
.book-reader :deep(h4) {
  font-size: 0.96rem;
  font-weight: 650;
  margin: 0.3rem 0 0.75rem;
}
.overview {
  padding: 0.9rem 1rem;
  border-radius: var(--radius);
  background: var(--study-note);
}
.goal-label,
.goal-count {
  color: var(--muted-foreground);
  font: var(--study-font-meta);
}
.goal-count {
  margin: 0;
}
.goal-count span {
  padding-inline: 0.2rem;
}
.reader-status {
  margin: 0.5rem 0 0;
  color: var(--study-warning);
  font: var(--study-font-meta);
}
.book-reader .overview h3 {
  font: var(--study-font-title);
  margin: 0.25rem 0 0.35rem;
}
.filters {
  display: flex;
  align-items: center;
  flex-wrap: wrap;
  justify-content: space-between;
  gap: 0.35rem 0.6rem;
  margin-block: 1rem;
}
.filters .check {
  flex: none;
}
.filters :deep(.state-select) {
  width: auto;
  max-width: 100%;
  min-height: 2rem;
  height: auto;
  padding: 0.3rem 0.55rem;
  gap: 0.4rem;
  border: 1px solid var(--border);
  background: var(--study-raised);
  font: var(--study-font-meta);
}
.check,
.book-reader :deep(small) {
  font: var(--study-font-meta);
}
.book-reader :deep(small),
.quiet {
  color: var(--muted-foreground);
}
progress {
  appearance: none;
  display: block;
  width: 100%;
  height: 0.3rem;
  margin-top: 0.5rem;
  border: 0;
  border-radius: 1rem;
  background: var(--border);
  color: var(--primary);
}
progress::-webkit-progress-bar {
  background: var(--border);
  border-radius: 1rem;
}
progress::-webkit-progress-value {
  background: var(--primary);
  border-radius: 1rem;
}
.check {
  width: fit-content;
  cursor: pointer;
  padding: 0.4rem 0;
}
.checkbox {
  width: 1rem;
  height: 1rem;
  border: 1px solid var(--input);
  border-radius: 0.2rem;
  display: grid;
  place-content: center;
}
.checkbox[data-state='checked'] {
  background: var(--primary);
  border-color: var(--primary);
  color: var(--primary-foreground);
}
.task-group {
  margin-top: 1.15rem;
}
.group-heading {
  display: flex;
  align-items: baseline;
  justify-content: space-between;
  gap: 0.75rem;
  padding-bottom: 0.45rem;
  border-bottom: 1px solid var(--border);
  font: var(--study-font-section);
}
.group-heading small {
  white-space: nowrap;
}
.chapter-heading,
.task-row {
  white-space: normal;
  height: auto;
  text-align: left;
}
.group-heading .chapter-heading {
  padding: 0.2rem 0;
  font: var(--study-font-section);
  justify-content: flex-start;
}
.task-row {
  display: grid;
  grid-template-columns: minmax(0, 1fr) auto 14px;
  gap: 0.5rem;
  justify-content: stretch;
  width: 100%;
  padding: 0.75rem 0.25rem;
}
.task-row + .task-row {
  border-top: 1px solid var(--border);
  border-radius: 0;
}
.task-name {
  font: 500 0.96rem/1.5 var(--study-font-family);
}
.row-arrow {
  color: var(--muted-foreground);
}
@container textbook (max-width: 22rem) {
  .task-row {
    grid-template-columns: minmax(0, 1fr) 14px;
    row-gap: 0.18rem;
  }
  .task-state {
    grid-column: 1;
  }
  .row-arrow {
    grid-column: 2;
    grid-row: 1 / 3;
  }
}
.task-row small.met,
.book-reader :deep(.book-link) {
  color: var(--study-selected-ink);
}
.book-reader :deep(.book-link) {
  padding: 0.2rem 0.1rem;
  height: auto;
  white-space: normal;
}
.breadcrumbs {
  font: var(--study-font-meta);
  margin-bottom: 0.65rem;
}
.chapter-source {
  margin-inline-start: 0.6rem;
}
.directory-back {
  display: flex;
  margin-bottom: 0.35rem;
}
</style>
