<script setup lang="ts">
// 组织空间所采用的教材原页、章节任务和目标进度，支持按任务回到原页。
import { computed, nextTick, ref, watch } from 'vue';
import { Expand, Shrink, PanelLeftClose } from '@lucide/vue';
import RoomCards from '../features/book/RoomCards.vue';
import type { Reference, Quote } from '../features/book/studyReference';
import { goalProgress } from '../features/book/goalProgress';
import { ApiError, get } from '../../shared/api/http';
import {
  outline,
  type BookSession,
  type BookTypes,
  type MapTask,
} from '../../shared/book/editions';
import { Button } from './ui/button';
import BookDirectory from '../features/book/BookDirectory.vue';
import StudyPage from './StudyPage.vue';
import OriginalPage from '../../shared/book/OriginalPage.vue';
const highlight = ref<number[]>();
const cards = ref<InstanceType<typeof RoomCards>>();
const chapter = ref('');
const material = ref('教材');
const tab = ref('原始教材');
const page = ref('');
const retry = ref(0);
function citedPage(id: string) {
  const node = book.value?.tree.nodes.find((n) => n.node_id === id);
  const clip = node?.content?.source_clip;
  if (
    clip &&
    typeof clip === 'object' &&
    !Array.isArray(clip) &&
    'page_id' in clip &&
    typeof clip.page_id === 'string'
  )
    return clip.page_id;
  return node?.covered_page_ids[0] ?? '';
}
const props = defineProps<{
  space: string;
  session: BookSession;
  adoption: BookTypes['AdoptionView'];
  goalRefresh: number;
  allowReference: boolean;
  expanded: boolean;
}>();
const emit = defineEmits<{
  evaluation: [value: BookTypes['GoalEvaluation'] | undefined];
  retest: [suggestion: BookTypes['SpaceGoalView']['retest']];
  reference: [value: Quote];
  expand: [];
  hide: [];
}>();
const book = ref<BookTypes['StudentBook']>(),
  legacy = ref(false),
  error = ref('');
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
watch(currentResult, (value) => emit('evaluation', value));
const evaluationNotice = computed(() => {
  if (goalError.value) return '达标情况暂时无法更新。';
  if (!goal.value) return '正在读取评价记录…';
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
    material.value = '教材';
    chapter.value = '';
    highlight.value = undefined;
    tab.value = '原始教材';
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
          /* 无法恢复页码时优先定位到采用范围内的第一页。 */
        }
        const adopted = new Set(
          props.adoption.snapshot.chapters.flatMap((c) => c.page_refs.map((r) => r.id)),
        );
        page.value =
          data.tree.pages.find((p) => p.page_id === saved)?.page_id ??
          data.tree.pages.find((p) => adopted.has(p.page_id))?.page_id ??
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
const abilities = computed(() =>
  goalProgress(props.adoption.snapshot.items, currentResult.value, allTasks.value),
);
function directory() {
  material.value = '教材';
  tab.value = '章节目录';
}
function scope(id: string) {
  chapter.value = id;
  material.value = '能力项';
}
function original(id: string) {
  material.value = '教材';
  tab.value = '原始教材';
  highlight.value = undefined;
  if (id) page.value = id;
}
async function revisit(value: Reference) {
  if (value.kind === 'material') {
    const id = citedPage(value.source.id);
    if (!id) return false;
    original(id);
    return true;
  }
  if (value.kind === 'page') {
    if (value.tree_id !== book.value?.tree.edition_id || !pageLabel(value.page_id)) return false;
    original(value.page_id);
    highlight.value = value.box ?? undefined;
    return true;
  }
  material.value = value.kind === 'ability' ? '能力项' : '错题本';
  await nextTick();
  return cards.value?.locate(value) ?? false;
}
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
defineExpose({
  citationLabel: (id: string) => pageLabel(citedPage(id)),
  locate: (id: string) => {
    const target = citedPage(id);
    if (!target) return false;
    original(target);
    const clip = book.value?.tree.nodes.find((n) => n.node_id === id)?.content?.source_clip;
    if (
      clip &&
      typeof clip === 'object' &&
      !Array.isArray(clip) &&
      'box' in clip &&
      Array.isArray(clip.box)
    )
      highlight.value = clip.box.map(Number);
    return true;
  },
  openPrinted: (number: string) => {
    const found = book.value?.tree.pages.filter((p) => p.printed === number);
    if (found?.length !== 1) return false;
    original(found[0]!.page_id);
    return true;
  },
  book,
  bookTasks,
  goal,
  rows,
  error,
  evaluationNotice,
  previousWeek: computed(() =>
    currentResult.value && !goalError.value ? goal.value?.previous_week : undefined,
  ),
  retryEvaluation: () => {
    goalRetry.value++;
  },
  retry: () => {
    retry.value++;
  },
  label: (task: MapTask) => pageLabel(pageForTask(task)),
  read: (task?: MapTask) => {
    if (task) original(pageForTask(task));
    else original('');
  },
  revisit,
  pageLabel,
  clearHighlight: () => {
    highlight.value = undefined;
  },
});
</script>
<template>
  <slot v-if="legacy" />
  <p v-else-if="error" role="alert">
    {{ error }} <Button variant="outline" size="sm" @click="retry++">重试</Button>
  </p>
  <p v-else-if="!book" role="status">正在读取教材…</p>
  <div v-else ref="reader" class="book-reader">
    <nav aria-label="学习材料">
      <Button
        v-for="name in ['教材', '能力项', '错题本']"
        :key="name"
        variant="ghost"
        :aria-pressed="material === name"
        @click="material = name"
        >{{ name }}</Button
      >
      <Button
        variant="ghost"
        class="far"
        :aria-label="expanded ? '还原双面板' : '最大化阅读'"
        @click="emit('expand')"
        ><Shrink v-if="expanded" /><Expand v-else
      /></Button>
      <Button variant="ghost" aria-label="收起材料" @click="emit('hide')"
        ><PanelLeftClose
      /></Button>
    </nav>
    <KeepAlive
      ><RoomCards
        v-if="material !== '教材'"
        ref="cards"
        :key="material"
        v-model:chapter="chapter"
        :mistakes="material === '错题本'"
        :session="session"
        :space="space"
        :book="book"
        :rows="abilities"
        :notice="goalError ? evaluationNotice : ''"
        :sections="sections"
        :disabled="!allowReference"
        @retry="goalRetry++"
        @reference="emit('reference', $event)"
        @original="original"
        @directory="directory"
    /></KeepAlive>
    <section v-show="material === '教材' && tab === '原始教材'" class="page-view">
      <OriginalPage
        v-model="page"
        :pages="book.tree.pages"
        :url="'/api/m1/learning-spaces/' + space + '/book/pages'"
        :session="session"
        ><template #page="{ image }"
          ><StudyPage
            v-if="book"
            v-model="page"
            v-model:highlight="highlight"
            :image="image"
            :tree="book.tree"
            :chapters="adoption.snapshot.chapters"
            :allow-reference="allowReference"
            @directory="directory"
            @reference="emit('reference', $event)" /></template
      ></OriginalPage>
    </section>
    <KeepAlive>
      <BookDirectory
        v-if="material === '教材' && tab === '章节目录'"
        :key="book.tree.edition_id"
        :title="adoption.snapshot.textbook_title"
        :sections="sections"
        :pages="book.tree.pages"
        :entries="abilities"
        :current="page"
        :session="session"
        :space="space"
        :rows="rows"
        @original="original"
        @tasks="scope"
      />
    </KeepAlive>
  </div>
</template>
<style scoped>
.book-reader,
.page-view,
.page-view :deep(.original-view) {
  height: 100%;
  min-height: 0;
  display: flex;
  flex-direction: column;
}

.book-reader {
  container: textbook/inline-size;
  overflow-wrap: anywhere;
  color: #182c49;
  font: var(--study-font-body);
}
nav {
  display: flex;
  align-items: center;
  gap: 14px;
  padding: 0 16px;
  border-bottom: 1px solid #dae5fa;
}
nav button {
  border-radius: 0;
  min-height: 59px;
  min-width: 44px;
  padding: 0 4px;
  font-size: 16px;
  position: relative;
}
nav button[aria-pressed='true'] {
  color: #315ed8;
  font-weight: 700;
}
nav button[aria-pressed='true']:after {
  content: '';
  height: 3px;
  position: absolute;
  inset: auto 0 -1px;
  background: #315ed8;
  border-radius: 4px;
}
nav .far {
  margin-left: auto;
}
nav button:not([aria-pressed]) {
  color: #536984;
}
@container textbook (max-width:470px) {
  nav {
    padding-inline: 8px;
    gap: 6px;
  }
  nav button {
    min-height: 53px;
  }
}
@media (max-width: 870px) and (orientation: portrait) {
  .book-reader:has(.resources) {
    display: grid;
    grid-template-columns: 1fr 1fr;
    grid-template-rows: auto minmax(0, 1fr);
  }
  .book-reader:has(.resources) :deep(.resources) {
    grid-column: 1/-1;
  }
  nav {
    gap: 6px;
    padding-inline: 10px;
  }
  nav button {
    min-height: 53px;
  }
}
</style>
