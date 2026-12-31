<script setup lang="ts">
import { computed, inject, nextTick, ref, watch } from 'vue';
import {
  BookOpen,
  BookmarkCheck,
  CircleCheckBig,
  ChevronRight,
  ClipboardCheck,
  MessagesSquare,
  PencilLine,
  RotateCcw,
  ZoomIn,
} from '@lucide/vue';
import { Button } from '../../components/ui/button';
import ReadingSelect from '../../components/ui/ReadingSelect.vue';
import Input from '../../components/ui/Input.vue';
import Textarea from '../../components/ui/Textarea.vue';
import { Dialog, DialogContent, DialogTitle } from '../../components/ui/dialog';
import type { BookSession, BookTypes, Node } from '../../../shared/book/editions';
import { get } from '../../../shared/api/http';
import QuestionText from '../../../shared/QuestionText.vue';
import DeliveredQuestion from '../../../shared/DeliveredQuestion.vue';
import { questionTypes } from '../../../shared/questionResponses';
import { aspectNames } from './taskProgress';
import { labels, type Ability } from './goalProgress';
import { abilityQuote, type Axis, type Quote, type Intent, type Reference } from './studyReference';

function briefRequirement(description: string) {
  // 卡片只显示首条完整要求，省略提炼时标在例子前的教材节点编号。
  const first = description.match(/^[^。]+。?/u)?.[0] ?? description;
  return first.replace(/(如|、|，)\s*n\d+\s*的/gu, '$1').replace(/在\s*n\d+\s*中/gu, '在教材中');
}

const props = defineProps<{
  mistakes: boolean;
  space: string;
  session: BookSession;
  book: BookTypes['StudentBook'];
  rows: Ability[];
  sections: { node: Node; title: string; ancestors: string[] }[];
  disabled: boolean;
  notice: string;
}>();
const emit = defineEmits<{
  reference: [value: Quote];
  original: [id: string];
  directory: [];
  retry: [];
}>();
const chapter = defineModel<string>('chapter', { required: true });
const axis = ref<Axis>(),
  selected = ref(''),
  limit = ref(10),
  status = ref('all');
const stateOptions = [
  { label: '全部状态', value: 'all' },
  ...[1, 2, 3, 4].map((k) => ({ label: labels[k]!, value: String(k) })),
];
const selectedChapter = computed({
  get: () => chapter.value || 'all',
  set: (value: string) => {
    chapter.value = value === 'all' ? '' : value;
  },
});
const chapterOptions = computed(() => [
  { label: '全部章节', value: 'all' },
  ...props.sections.map(({ node, title }) => ({ label: title, value: node.node_id })),
]);
const byId = computed(() => new Map(props.sections.map((s) => [s.node.node_id, s])));
const abilities = computed(() =>
  props.rows.filter(
    (row) =>
      (status.value === 'all' || String(row.state) === status.value) &&
      (!chapter.value ||
        row.chapters.some(
          (id) => id === chapter.value || byId.value.get(id)?.ancestors.includes(chapter.value),
        )),
  ),
);
const scroller = ref<HTMLElement>();
watch(
  [chapter, status],
  () => {
    limit.value = 10;
    selected.value = '';
    axis.value = undefined;
    scroller.value?.scrollTo(0, 0);
  },
  { flush: 'sync' },
);
function toggle(row: Ability, code?: Axis) {
  axis.value = selected.value === row.id && axis.value === code ? undefined : code;
  selected.value = axis.value ? row.id : '';
}
function active(row: Ability) {
  return selected.value === row.id ? axis.value : undefined;
}
function offer(row: Ability, intent?: Intent) {
  emit('reference', abilityQuote(row, active(row), intent));
}
const kind = ref('all'),
  keyword = ref(''),
  cursor = ref<string>();
const kindOptions = [
  { label: '全部题型', value: 'all' },
  ...Object.entries(questionTypes).map(([value, label]) => ({ value, label })),
];
const list = ref<BookTypes['MistakeSummary'][]>([]),
  detail = ref<BookTypes['MistakeDetail']>();
const loading = ref(false),
  problem = ref(''),
  open = ref(false),
  detailError = ref('');
const options = {
  session: props.session,
  headers: inject<Record<string, string>>('study-page'),
  params: { scope_id: props.space },
};
let request: AbortController | undefined, previewRequest: AbortController | undefined;
async function load(more = false) {
  request?.abort();
  const signal = (request = new AbortController()).signal;
  if (!more) {
    list.value = [];
    cursor.value = undefined;
  }
  loading.value = true;
  problem.value = '';
  try {
    const result = await get('/api/m1/learning-spaces/{scope_id}/mistakes', {
      ...options,
      signal,
      query: {
        limit: 10,
        cursor: more ? cursor.value : undefined,
        q: keyword.value.trim() || undefined,
        question_type:
          kind.value === 'all' ? undefined : (kind.value as keyof typeof questionTypes),
      },
    });
    if (signal.aborted) return;
    list.value.push(...result.items);
    cursor.value = result.next_cursor ?? undefined;
  } catch {
    if (!signal.aborted) problem.value = '暂时没能读取错题。';
  } finally {
    if (!signal.aborted) loading.value = false;
  }
}
watch(
  [kind, keyword, () => props.mistakes],
  (_, __, cleanup) => {
    if (!props.mistakes) return;
    const timer = setTimeout(() => void load(), keyword.value ? 250 : 0);
    cleanup(() => {
      clearTimeout(timer);
      request?.abort();
      previewRequest?.abort();
    });
  },
  { immediate: true },
);
async function showMistake(entry: Pick<BookTypes['MistakeSummary'], 'entry_id' | 'revision'>) {
  previewRequest?.abort();
  const signal = (previewRequest = new AbortController()).signal;
  open.value = true;
  detail.value = undefined;
  detailError.value = '';
  try {
    const found = await get('/api/m1/learning-spaces/{scope_id}/mistakes/entries/{entry_id}', {
      ...options,
      signal,
      params: { ...options.params, entry_id: entry.entry_id },
    });
    if (signal.aborted) return;
    if (found.revision !== entry.revision) {
      detailError.value = '这道题的版本已变化，无法查看原引用。';
      return;
    }
    detail.value = found;
  } catch {
    if (!signal.aborted) detailError.value = '暂时无法查看这道错题，请稍后再试。';
  }
}
function cite(entry: BookTypes['MistakeSummary'], intent?: Intent) {
  emit('reference', {
    title: entry.excerpt,
    reference: { kind: 'mistake', entry_id: entry.entry_id, revision: entry.revision },
    intent,
  });
}
function locate(ref: Reference) {
  if (ref.kind === 'mistake') {
    void showMistake(ref);
    return true;
  }
  if (ref.kind !== 'ability') return false;
  const row = props.rows.find(
    (r) =>
      r.item.item_id === ref.item_id &&
      r.ref.object_id === ref.task_ref.object_id &&
      r.ref.version === ref.task_ref.version,
  );
  if (!row || (ref.aspect && !row.aspects.some((a) => a.code === ref.aspect))) return false;
  if (!abilities.value.includes(row)) {
    chapter.value = '';
    status.value = 'all';
  }
  selected.value = row.id;
  axis.value = ref.aspect ?? undefined;
  limit.value = Math.max(limit.value, 10 * Math.ceil((abilities.value.indexOf(row) + 1) / 10));
  nextTick(() => scroller.value?.querySelector('.referenced')?.scrollIntoView({ block: 'start' }));
  return true;
}
defineExpose({ locate });
</script>
<template>
  <div class="filters">
    <template v-if="mistakes"
      ><Input v-model="keyword" placeholder="搜索错题" aria-label="搜索错题" /><ReadingSelect
        v-model="kind"
        :options="kindOptions"
        aria-label="题型"
    /></template>
    <template v-else
      ><ReadingSelect
        v-model="selectedChapter"
        :options="chapterOptions"
        aria-label="章节" /><ReadingSelect
        v-model="status"
        :options="stateOptions"
        aria-label="状态"
    /></template>
  </div>
  <div ref="scroller" class="resources">
    <template v-if="!mistakes">
      <div class="heading">
        <b>目标能力 · {{ abilities.length }} 项</b
        ><small v-if="abilities.some((r) => r.known)"> · 掌握概率</small
        ><Button variant="ghost" @click="emit('directory')">教材目录<ChevronRight /></Button>
      </div>
      <p v-if="notice" role="status">
        {{ notice }}<Button variant="link" @click="emit('retry')">重试</Button>
      </p>
      <p v-if="!abilities.length">
        没有符合条件的能力。<Button
          variant="link"
          @click="
            chapter = '';
            status = 'all';
          "
          >清除筛选</Button
        >
      </p>
      <article
        v-for="row in abilities.slice(0, limit)"
        :key="row.id"
        :aria-label="row.item.title"
        :class="{ referenced: selected === row.id }"
        @click="toggle(row)"
      >
        <header>
          <h4>{{ row.item.title }}</h4>
          <span :data-state="row.state"
            ><CircleCheckBig v-if="row.state === 1" />{{ row.label }}</span
          >
        </header>
        <p v-if="book.extraction.tasks[row.ref.object_id]?.description">
          {{ briefRequirement(book.extraction.tasks[row.ref.object_id]?.description || '') }}
        </p>
        <div class="sources">
          <Button
            v-for="id in row.chapters"
            :key="id"
            variant="ghost"
            @click.stop="emit('original', byId.get(id)?.node.covered_page_ids[0] ?? '')"
            ><BookOpen />{{ byId.get(id)?.title || '教材' }}</Button
          >
        </div>
        <div class="metrics" role="group" aria-label="分项表现">
          <Button
            v-for="a in row.aspects"
            :key="a.code"
            variant="ghost"
            :aria-pressed="active(row) === a.code"
            @click.stop="toggle(row, a.code)"
          >
            <span>{{ aspectNames[a.code] }} <small v-if="a.due">待复测</small></span>
            <b :data-state="a.state"
              ><CircleCheckBig v-if="a.state === 1" />{{
                a.known && a.decision?.current_probability != null && a.decision.p_obs != null
                  ? Math.round(100 * Number(a.decision.current_probability)) + '%'
                  : labels[a.state]
              }}</b
            >
          </Button>
        </div>
        <div class="actions" @click.stop>
          <Button v-if="!active(row)" variant="ghost" :disabled="disabled" @click="offer(row)"
            ><BookmarkCheck />引用</Button
          >
          <Button
            v-if="!active(row) || active(row) === 'understanding'"
            variant="ghost"
            :disabled="disabled"
            @click="offer(row, 'explain')"
            ><MessagesSquare />讲一讲</Button
          >
          <Button variant="ghost" :disabled="disabled" @click="offer(row, 'practice')"
            ><PencilLine />练一练</Button
          >
          <Button
            v-if="row.aspects.some((a) => active(row) === a.code && a.due)"
            variant="ghost"
            :disabled="disabled"
            @click="offer(row, 'retest')"
            ><RotateCcw />复测</Button
          >
          <Button v-else variant="ghost" :disabled="disabled" @click="offer(row, 'detect')"
            ><ClipboardCheck />测一测</Button
          >
        </div>
      </article>
      <Button v-if="abilities.length > limit" variant="link" @click="limit += 10"
        >查看更多能力</Button
      >
    </template>
    <template v-else>
      <article v-for="entry in list" :key="entry.entry_id">
        <header>
          <h4>{{ entry.sources.includes('detection') ? '检测错题' : '自己记录' }}</h4>
          <small>{{ questionTypes[entry.question_type] }}</small>
        </header>
        <Button variant="ghost" class="excerpt" @click="showMistake(entry)"
          ><QuestionText :text="entry.excerpt"
        /></Button>
        <div class="sources">
          <small>{{ new Date(entry.collected_at).toLocaleDateString() }}</small><Button
            variant="ghost"
            @click="showMistake(entry)"
            ><ZoomIn />看原题</Button
          >
        </div>
        <div class="actions">
          <Button variant="ghost" :disabled="disabled" @click="cite(entry)"
            ><BookmarkCheck />引用</Button
          >
          <Button variant="ghost" :disabled="disabled" @click="cite(entry, 'explain')"
            ><MessagesSquare />讲一讲</Button
          >
          <Button variant="ghost" :disabled="disabled" @click="cite(entry, 'practice')"
            ><PencilLine />练一练</Button
          >
          <Button variant="ghost" :disabled="disabled" @click="cite(entry, 'redo')"
            ><RotateCcw />重做</Button
          >
        </div>
      </article>
      <p v-if="loading" role="status">正在读取错题…</p>
      <p v-else-if="problem" role="alert">
        {{ problem }}<Button variant="link" @click="load(!!cursor)">重试</Button>
      </p>
      <Button v-else-if="cursor" variant="link" @click="load(true)">查看更多错题</Button>
      <p v-else-if="!list.length">
        没有找到错题。<Button
          v-if="keyword || kind !== 'all'"
          variant="link"
          @click="
            keyword = '';
            kind = 'all';
          "
          >清空条件</Button
        >
      </p>
      <Dialog v-model:open="open"
        ><DialogContent :aria-describedby="undefined" class="max-h-[85dvh] overflow-auto"
          ><DialogTitle>原题</DialogTitle>
          <p v-if="detailError" role="alert">{{ detailError }}</p>
          <p v-else-if="!detail">正在读取…</p>
          <DeliveredQuestion
            v-else
            readonly
            original
            :card="detail.card"
            :button="Button"
            :field="Textarea"
            :input="Input" /></DialogContent
      ></Dialog>
    </template>
  </div>
</template>
<style scoped>
.filters,
.sources,
.heading,
header,
header span,
b {
  display: flex;
  align-items: center;
  gap: 5px;
}
.filters {
  padding: 12px 16px 10px;
  border-bottom: 1px solid #dae5fa;
  display: grid;
  grid-template-columns: minmax(0, 1fr) minmax(0, 142px);
  gap: 10px;
}
.filters :deep(:is(button, input)) {
  min-height: 44px;
  font-size: 16px;
}
@media (max-width: 870px) and (orientation: portrait) {
  .filters {
    padding: 6px 12px 6px 0;
  }
}
.resources {
  min-height: 0;
  overflow: auto;
  overscroll-behavior: contain;
  padding: 0 14px 16px;
  background: #f7faff;
  overflow-anchor: none;
  flex: 1;
  color: #182c49;
  line-height: 1.6;
}
.resources button {
  color: #305cda;
  gap: 5px;
  padding-inline: 0;
  font-size: 16px;
  min-height: 44px;
}
.heading {
  max-width: 810px;
  margin-inline: auto;
  padding: 2px 4px;
  gap: 6px;
}
.heading button {
  margin-left: auto;
}
article {
  background: white;
  border: 1px solid #dae5fa;
  border-radius: 16px;
  padding: 14px 16px 0;
  scroll-margin: 10px;
  max-width: 810px;
  margin: auto;
}
article + article {
  margin-top: 12px;
}
article.referenced {
  border-color: #315ed8;
}
header {
  align-items: flex-start;
  justify-content: space-between;
}
h4 {
  margin: 0;
  font-size: 18px;
  font-weight: 700;
  line-height: 1.5;
}
header span {
  border-radius: 8px;
  padding: 2px 8px;
  font-size: 14px;
  line-height: 22px;
  white-space: nowrap;
  background: #f1f5fa;
}
[data-state='1'] {
  color: #086958;
}
header span[data-state='1'] {
  background: #e3f7ef;
}
[data-state='2'],
.metrics small {
  color: #965300;
}
header span[data-state='2'] {
  background: #fff2da;
}
.resources p,
.actions button:first-child:nth-last-child(4),
small {
  color: #536984;
}
.resources p {
  margin: 5px 0 0;
}
.sources {
  flex-wrap: wrap;
  gap: 8px;
}
.sources button {
  font-size: 14px;
}
.metrics,
.actions {
  display: grid;
  grid-auto-flow: column;
  grid-auto-columns: minmax(0, 1fr);
}
.metrics {
  background: #f3f7fe;
  border-radius: 12px;
  padding: 3px;
  gap: 2px;
}
.metrics button {
  display: flex;
  flex-direction: column;
  color: #536984;
  font-size: 14px;
  gap: 1px;
  padding: 4px 0;
  line-height: 22px;
  min-height: 58px;
}
.metrics b {
  font-size: 16px;
  line-height: 24px;
  font-weight: 600;
}
.metrics button[aria-pressed='true'] {
  box-shadow: inset 0 0 0 2px #315ed8;
  color: #315ed8;
  background: #e6efff;
}
.actions {
  margin: 5px -6px 4px;
}
.excerpt {
  width: 100%;
  text-align: left;
  white-space: normal;
  justify-content: start;
  height: auto;
  line-height: 1.6;
}
.resources svg {
  width: 16px;
  height: 16px;
}
.actions svg {
  width: 18px;
  height: 18px;
}
@container textbook (max-width:470px) {
  .resources {
    padding-inline: 10px;
  }
  article {
    padding: 12px 12px 0;
  }
  .filters {
    padding: 10px;
  }
  .heading small {
    display: none;
  }
  .actions button {
    gap: 3px;
  }
  h4 {
    font-size: 17px;
  }
}
@container textbook (max-width:400px) {
  .actions svg {
    display: none;
  }
  .metrics b {
    font-size: 15px;
  }
}
</style>
