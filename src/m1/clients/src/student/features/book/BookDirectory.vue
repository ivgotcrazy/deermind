<script setup lang="ts">
// 按章节层级呈现教材目录、原页入口和去重后的任务数。
import { computed, ref } from 'vue';
import { ArrowUpRight, BookOpen, ChevronRight } from '@lucide/vue';
import type { BookTypes, MapTask, Node } from '../../../shared/book/editions';
import { Button } from '../../components/ui/button';
import { states, type State } from './taskProgress';

const props = defineProps<{
  title: string;
  sections: { node: Node; title: string; ancestors: string[]; hasChildren: boolean }[];
  pages: BookTypes['BookPage'][];
  entries: MapTask[];
  stateOf: (task: MapTask) => State;
  notice: string;
}>();
const emit = defineEmits<{ original: [id: string]; tasks: [id: string] }>();
const roots = props.sections.filter((s) => !s.ancestors.length);
const expanded = ref(new Set(roots.length === 1 ? [roots[0]!.node.node_id] : []));
const located = ref('');
const visible = computed(() =>
  props.sections.filter((s) => s.ancestors.every((id) => expanded.value.has(id))),
);
const pagesById = computed(
  () =>
    new Map(
      props.pages.map((p, index) => [
        p.page_id,
        {
          id: p.page_id,
          label: p.printed ? '第 ' + p.printed + ' 页' : '原件第 ' + (index + 1) + ' 页',
          index,
        },
      ]),
    ),
);
const sectionsById = computed(() => new Map(props.sections.map((s) => [s.node.node_id, s])));
const childCounts = computed(() => {
  const counts = new Map<string, number>();
  for (const s of props.sections) {
    const parent = s.ancestors.at(-1);
    if (parent) counts.set(parent, (counts.get(parent) ?? 0) + 1);
  }
  return counts;
});
const summary = computed(() => {
  // 一个任务版本可以关联多节。先按任务身份归集，再计算每个上级章节的数量。
  const buckets = new Map<string, Map<string, State>>();
  const direct = new Set<string>();
  for (const task of props.entries) {
    const section = sectionsById.value.get(task.chapter_id);
    if (!section) continue;
    direct.add(task.chapter_id);
    const key = task.task_ref.object_id + ':' + task.task_ref.version;
    const state = props.stateOf(task);
    for (const id of [...section.ancestors, section.node.node_id]) {
      const bucket = buckets.get(id) ?? new Map<string, State>();
      bucket.set(key, state);
      buckets.set(id, bucket);
    }
  }
  return new Map(
    [...buckets].map(([id, bucket]) => {
      const required = [...bucket.values()].filter((s) => s !== 'optional');
      const met = required.filter((s) => s === 'met').length;
      const needsWork = required.filter((s) => s === 'strengthen').length;
      let progress = '';
      if (met) progress = met + ' 项已达标';
      else if (needsWork) progress = needsWork + ' 项待加强';
      else if (required.includes('observed')) progress = states.observed;
      else if (required.length && required.every((s) => s === 'unprepared'))
        progress = states.unprepared;
      else if (required.length) progress = states.unknown;
      return [
        id,
        {
          label: required.length
            ? '目标任务 ' + required.length + ' 项'
            : '可选学习 · ' + bucket.size + ' 项任务',
          progress,
          complete: required.length > 0 && met === required.length,
          direct: direct.has(id),
        },
      ];
    }),
  );
});
const lines = computed(() =>
  visible.value.map((s) => {
    const source = s.node.covered_page_ids
      .map((id) => pagesById.value.get(id))
      .filter((p) => p !== undefined)
      .sort((a, b) => a.index - b.index)[0];
    return { ...s, id: s.node.node_id, source, summary: summary.value.get(s.node.node_id) };
  }),
);
function toggle(id: string) {
  if (expanded.value.has(id)) expanded.value.delete(id);
  else expanded.value.add(id);
}
function read(id: string, page: string) {
  located.value = id;
  emit('original', page);
}
function tasks(id: string) {
  located.value = id;
  emit('tasks', id);
}
</script>

<template>
  <section class="directory" aria-label="章节目录">
    <header class="book-heading">
      <BookOpen class="book-icon" :size="22" aria-hidden="true" />
      <h3>{{ title }}</h3>
    </header>
    <p v-if="notice" class="notice" role="status">{{ notice }}</p>
    <p v-if="!lines.length">暂无章节目录。</p>
    <ul v-else class="contents">
      <li
        v-for="s in lines"
        :key="s.id"
        :data-section="s.id"
        :class="{ nested: s.ancestors.length, located: located === s.id }"
        :style="{ '--depth': Math.min(4, s.ancestors.length) }"
      >
        <div class="entry">
          <div v-if="s.hasChildren" class="chapter-line">
            <Button
              variant="ghost"
              class="name branch"
              :aria-label="(expanded.has(s.id) ? '收起 ' : '展开 ') + s.title"
              :aria-expanded="expanded.has(s.id)"
              @click="toggle(s.id)"
            >
              <ChevronRight class="chevron" :size="15" aria-hidden="true" /><span>{{
                s.title
              }}</span>
            </Button>
            <Button
              v-if="s.source"
              variant="ghost"
              class="page-link"
              :aria-label="s.title + '，' + s.source.label"
              @click="read(s.id, s.source.id)"
            >
              {{ s.source.label }}<ArrowUpRight aria-hidden="true" :size="13" />
            </Button>
          </div>
          <Button
            v-else-if="s.source"
            variant="ghost"
            class="leaf"
            :aria-label="s.title + '，' + s.source.label"
            @click="read(s.id, s.source.id)"
          >
            <span class="leaf-title">{{ s.title }}</span>
            <span class="page-label"
              >{{ s.source.label }}<ArrowUpRight aria-hidden="true" :size="13"
            /></span>
          </Button>
          <strong v-else class="leaf-title">{{ s.title }}</strong>
          <div
            v-if="
              s.summary && (!expanded.has(s.id) || s.summary.direct || childCounts.get(s.id) !== 1)
            "
            class="metadata"
            :class="{ 'under-branch': s.hasChildren }"
          >
            <Button
              variant="ghost"
              class="tasks-link"
              :aria-label="s.title + '，' + s.summary.label"
              @click="tasks(s.id)"
            >
              {{ s.summary.label }}<ChevronRight aria-hidden="true" :size="12" />
            </Button>
            <span
              v-if="s.summary.progress"
              class="attainment"
              :class="{ complete: s.summary.complete }"
              >{{ s.summary.progress }}</span
            >
          </div>
        </div>
      </li>
    </ul>
  </section>
</template>

<style scoped>
.directory {
  color: var(--foreground);
}
.book-heading {
  display: flex;
  align-items: center;
  gap: 0.75rem;
  padding: 0.5rem 0 1rem;
  border-bottom: 1px solid var(--border);
}
.book-icon {
  flex: none;
  box-sizing: content-box;
  padding: 0.55rem;
  background: var(--study-note);
  color: var(--study-selected-ink);
  border-radius: 0.45rem;
}
.book-heading h3 {
  margin: 0;
  font: var(--study-font-title);
}
.notice {
  margin: 0.6rem 0 0;
  font: var(--study-font-meta);
  color: var(--study-warning);
}
.contents {
  padding: 0;
  margin: 0;
  list-style: none;
}
.contents li {
  min-width: 0;
}
.contents li:not(.nested) {
  margin-top: 0.75rem;
  padding-block: 0.25rem;
}
.contents li:not(.nested) ~ li:not(.nested) {
  border-top: 1px solid var(--border);
  padding-top: 0.85rem;
}
.nested {
  margin-inline-start: calc(0.8rem + (var(--depth) - 1) * 0.85rem);
  padding-inline-start: 1.5rem;
  border-inline-start: 1px solid var(--study-rail-line);
}
.entry {
  padding: 0.25rem 0.35rem;
  border-radius: 0.35rem;
}
.located > .entry {
  background: var(--study-note);
}
.chapter-line,
.directory .leaf {
  display: grid;
  grid-template-columns: minmax(0, 1fr) auto;
  align-items: center;
  gap: 0.4rem;
}
.directory .name,
.directory .leaf,
.directory .page-link,
.directory .tasks-link {
  min-width: 0;
  height: auto;
  padding: 0.2rem 0;
  border-radius: 0.25rem;
  text-align: start;
  white-space: normal;
}
.directory .name,
.directory .leaf,
.leaf-title {
  justify-content: start;
  font: var(--study-font-section);
}
.directory .name {
  gap: 0.4rem;
}
.chevron {
  flex: none;
  color: var(--muted-foreground);
}
[aria-expanded='true'] > .chevron {
  transform: rotate(90deg);
}
.directory .leaf {
  width: 100%;
  justify-content: stretch;
}
.nested .leaf-title {
  font: 500 0.96rem/1.5 var(--study-font-family);
}
.directory .page-link,
.directory .page-label,
.directory .tasks-link {
  display: inline-flex;
  align-items: center;
  gap: 0.2rem;
  color: var(--study-selected-ink);
  font: var(--study-font-meta);
}
.directory .page-link,
.directory .page-label {
  white-space: nowrap;
  justify-self: end;
}
.metadata {
  display: flex;
  align-items: center;
  flex-wrap: wrap;
  gap: 0.15rem 0.65rem;
  margin-block: 0.15rem 0.3rem;
}
.under-branch {
  margin-inline-start: 1.4rem;
}
.attainment {
  font: var(--study-font-meta);
  color: var(--muted-foreground);
}
.complete {
  color: var(--primary);
}
@container textbook (max-width: 22rem) {
  .chapter-line,
  .directory .leaf {
    grid-template-columns: minmax(0, 1fr);
    gap: 0;
  }
  .directory .page-label,
  .directory .page-link {
    justify-self: start;
  }
  .chapter-line .page-link {
    margin-inline-start: 1.4rem;
  }
}
</style>
