<script setup lang="ts">
import { abilityQuote, type Quote } from '../features/book/studyReference';
import { computed, nextTick, ref, watch } from 'vue';
import { BookOpen, ChevronDown, ChevronRight, Clock3 } from '@lucide/vue';
import type { BookSession, BookTypes, MapTask } from '../../shared/book/editions';
import { Button } from './ui/button';
import { Dialog, DialogContent, DialogTitle, DialogDescription } from './ui/dialog';
import AspectEvidence from '../features/book/AspectEvidence.vue';
import { aspectNames } from '../features/book/taskProgress';
import {
  progressChange,
  axes,
  labels,
  counts,
  goalProgress,
  type Ability,
} from '../features/book/goalProgress';

import StudentRecords from './StudentRecords.vue';
import GrowthBadges from './GrowthBadges.vue';
const props = defineProps<{
  initial?: number;
  refresh: number;
  activityId?: string;
  recordRequest?: { day: string; teaching: boolean };
  visible: boolean;
  adoption: BookTypes['AdoptionView'];
  evaluation?: BookTypes['GoalEvaluation'];
  previous?: BookTypes['ItemDecision'][] | null;
  session: BookSession;
  space: string;
  book: BookTypes['StudentBook'];
  chapters: { node: BookTypes['ContentNode']; title: string }[];
  label: (task: MapTask) => string;
  notice: string;
  busy: boolean;
}>();
const emit = defineEmits<{
  read: [task: MapTask];
  prepare: [value: Quote];
  review: [path: BookTypes['ActivityView'][]];
  home: [];
  select: [item: BookTypes['ActivityView'], resume: boolean];
  retry: [];
}>();
const entries = computed(() =>
  goalProgress(props.adoption.snapshot.items, props.evaluation, props.book.extraction.entries),
);
const known = computed(() => entries.value.filter((row) => row.known));
const due = computed(() => known.value.filter((row) => row.due));
const summary = computed(() => counts(known.value));
const comparison = computed(() =>
  progressChange(props.adoption.snapshot.items, props.previous)?.map((was, i) => {
    const delta = summary.value[i]! - was;
    return delta > 0 ? '+' + delta : delta < 0 ? '−' + Math.abs(delta) : '持平';
  }),
);
const sections = computed(() => {
  const groups = props.chapters
    .map(({ node, title }) => ({
      id: node.node_id,
      title,
      items: entries.value.filter((e) => e.chapters.includes(node.node_id)),
    }))
    .filter((s) => s.items.length);
  const unassigned = entries.value.filter((e) => !groups.some((g) => g.items.includes(e)));
  if (unassigned.length) groups.push({ id: 'other', title: '其他', items: unassigned });
  return groups;
});
const records = ref(!!props.recordRequest);
const visited = ref(records.value);
const rewards = ref(props.initial === 6);
const goal = ref(props.initial === 4 || props.initial === 5),
  onlyNew = ref(props.initial === 4),
  grouping = ref(0),
  selected = ref(''),
  col = ref(props.initial && props.initial < 4 ? props.initial : 0);
const limits = ref<Record<string, number>>({});
const results = ref<HTMLElement>();
const goals = computed(() =>
  sections.value
    .map((s) => ({ ...s, items: s.items.filter((e) => !onlyNew.value || !e.known) }))
    .filter((s) => s.items.length),
);
const opened = ref<string[]>(goals.value.slice(0, 1).map((s) => s.id));
function showRecords() {
  visited.value = true;
  records.value = true;
  goal.value = false;
  rewards.value = false;
}
watch(
  () => props.recordRequest,
  (r) => {
    if (r) showRecords();
  },
);
watch(
  () => props.initial,
  (n) => {
    if (n === undefined) return;
    records.value = false;
    rewards.value = n === 6;
    goal.value = n === 4 || n === 5;
    onlyNew.value = n === 4;
    grouping.value = 0;
    pick('', n < 4 ? n : 0);
  },
);
let scroll = 0;
watch(
  () => props.visible,
  async (active) => {
    if (!active) {
      scroll = results.value?.scrollTop ?? 0;
      return;
    }
    await nextTick();
    if (results.value) results.value.scrollTop = scroll;
  },
);
function showGoal(value: boolean, unrated = false) {
  records.value = false;
  rewards.value = false;
  goal.value = value;
  onlyNew.value = unrated;
  opened.value = goals.value.slice(0, 1).map((s) => s.id);
  limits.value = {};
}
function pick(id = '', n = 0) {
  selected.value = id;
  col.value = n;
  limits.value.results = 20;
}
const groups = computed(() => {
  if (grouping.value === 1)
    return sections.value.map(({ id, title, items }) => ({
      id,
      title,
      items: items.filter((e) => e.known),
      values: counts(items),
    }));
  return axes.map((axis) => ({
    id: axis,
    title: aspectNames[axis]!,
    items: known.value.filter((e) => e.aspects.some((a) => a.code === axis && a.known)),
    values: counts(known.value, axis),
  }));
});
const active = computed(() => groups.value.find((g) => g.id === selected.value));
const highlight = computed(() =>
  selected.value === 'due'
    ? 5
    : active.value && grouping.value === 2
      ? groups.value.indexOf(active.value) + 2
      : active.value || col.value
        ? 1
        : -1,
);
function matrix(row: Ability) {
  return [row.state, ...axes.map((code) => row.aspects.find((a) => a.code === code)?.state ?? 5)];
}
const filtered = computed(() => {
  if (selected.value === 'due') return due.value;
  const items = active.value?.items ?? known.value;
  return col.value ? items.filter((e) => matrix(e)[highlight.value - 1] === col.value) : items;
});
const heading = computed(() =>
  selected.value === 'due'
    ? '建议复测'
    : active.value || col.value
      ? (active.value?.title ?? '整体') + ' · ' + labels[col.value]
      : '全部已评价',
);
async function append(id: string, event: MouseEvent) {
  const parent = (event.currentTarget as HTMLElement).parentElement!;
  const was = limits.value[id] ?? 20;
  limits.value[id] = was + 20;
  await nextTick();
  parent.querySelectorAll<HTMLElement>('[data-ability]')[was]?.focus({ preventScroll: true });
}
const detail = ref(''),
  axis = ref('');
const chosen = computed(() => entries.value.find((e) => e.id === detail.value));
const part = computed(() => chosen.value?.aspects.find((a) => a.code === axis.value));
function inspect(row: Ability) {
  detail.value = row.id;
  axis.value = '';
}
function request(action: string) {
  if (!chosen.value) return;
  const quote = abilityQuote(
    chosen.value,
    part.value?.code,
    action === '请给我讲解' ? 'explain' : part.value?.due ? 'retest' : 'detect',
  );
  detail.value = '';
  emit('prepare', quote);
}
function percent(value: string) {
  return Math.round(Number(value) * 100) + '%';
}
</script>
<template>
  <main ref="results" class="learning" tabindex="-1">
    <div class="shelf">
      <header class="line">
        <h2>学习档案</h2>
        <div class="tabs line" role="group" aria-label="学习档案内容">
          <Button
            variant="ghost"
            :aria-pressed="!goal && !rewards && !records"
            @click="showGoal(false)"
            >掌握情况</Button
          >
          <Button variant="ghost" :aria-pressed="goal" @click="showGoal(true)">学习目标</Button>
          <Button variant="ghost" :aria-pressed="records" @click="showRecords">学习记录</Button>
          <Button
            variant="ghost"
            :aria-pressed="rewards"
            @click="
              goal = false;
              records = false;
              rewards = true;
            "
            >我的成就</Button
          >
        </div>
        <Button variant="ghost" class="link far" @click="emit('home')"
          >返回首页<ChevronRight :size="17"
        /></Button>
      </header>
      <div v-if="notice && !records" role="status" class="line panel">
        {{ notice
        }}<Button variant="ghost" class="link far" @click="emit('retry')">重新检查</Button>
      </div>
      <StudentRecords
        v-if="visited"
        v-show="records"
        :scope="space"
        :session="session"
        :refresh="refresh"
        :activity-id="activityId"
        :request="recordRequest"
        :busy="busy"
        @select="(row, resume) => emit('select', row, resume)"
      />
      <GrowthBadges v-if="rewards" :space="space" :session="session" />
      <section v-else-if="goal && !records" class="panel goals">
        <div class="line">
          <h3>
            {{ adoption.snapshot.target_title }} ·
            {{ entries.length - (onlyNew ? known.length : 0) }} 项{{ onlyNew ? '未评价' : '' }}能力
          </h3>
          <Button
            variant="ghost"
            class="link far"
            :aria-pressed="onlyNew"
            @click="showGoal(true, !onlyNew)"
          >
            {{ onlyNew ? '查看全部能力' : '只看未评价' }}
          </Button>
        </div>
        <p>同一项能力可能出现在几个章节里，算总数时只计一次。</p>
        <div v-for="s in goals" :key="s.id" class="chapter">
          <Button
            variant="ghost"
            :aria-expanded="opened.includes(s.id)"
            @click="
              opened = opened.includes(s.id)
                ? opened.filter((id) => id !== s.id)
                : [...opened, s.id]
            "
          >
            <component :is="opened.includes(s.id) ? ChevronDown : ChevronRight" :size="18" />{{
              s.title
            }}<span class="far">{{ s.items.length }} 项</span>
          </Button>
          <template v-if="opened.includes(s.id)">
            <Button
              v-for="row in s.items.slice(0, limits[s.id] ?? 20)"
              :key="row.id"
              variant="ghost"
              data-ability
              @click="inspect(row)"
            >
              {{ row.item.title
              }}<span class="far state" :data-status="row.state">{{ row.label }}</span
              ><ChevronRight :size="17" />
            </Button>
            <Button
              v-if="s.items.length > (limits[s.id] ?? 20)"
              variant="ghost"
              class="link"
              @click="append(s.id, $event)"
            >
              加载更多
            </Button>
          </template>
        </div>
        <p v-if="!goals.length" role="status">这里暂时没有符合条件的能力。</p>
      </section>
      <section v-else-if="!records && !known.length" class="panel empty">
        <img src="../assets/story.svg" alt="" width="86" />
        <div>
          <h3 role="status">{{ notice || '这里还没有评价记录' }}</h3>
          <Button variant="ghost" class="link" @click="showGoal(true)">
            看看能学什么<ChevronRight :size="17" />
          </Button>
        </div>
      </section>
      <template v-else-if="!records">
        <section class="panel summary">
          <div class="line choices">
            <Button
              v-for="(name, i) in ['整体', '按章节', '按评价方面']"
              :key="name"
              variant="ghost"
              :aria-pressed="grouping === i"
              @click="
                grouping = i;
                pick();
              "
            >
              {{ name }}
            </Button>
            <small v-if="!grouping && comparison" class="far">与 7 天前相比</small>
          </div>
          <template v-if="!grouping">
            <div class="totals">
              <Button
                v-for="(n, i) in summary"
                :key="i"
                variant="ghost"
                :aria-pressed="col === i"
                @click="pick('', i)"
              >
                <span :data-status="i">{{ labels[i] }}</span><span
                  ><b>{{ n }}</b> 项 <small v-if="comparison">{{ comparison[i] }}</small></span
                >
              </Button>
            </div>
            <div class="distribution" aria-hidden="true">
              <i v-for="(n, i) in summary.slice(1)" v-show="n" :key="i" :style="{ flex: n }" />
            </div>
            <div v-if="entries.length > known.length" class="line unrated">
              另有 {{ entries.length - known.length }} 项还没在这里评过
              <Button variant="ghost" class="link" @click="showGoal(true, true)">
                看看有哪些<ChevronRight :size="17" />
              </Button>
            </div>
          </template>
          <template v-else>
            <div v-for="g in groups" :key="g.id" class="line distrow">
              <Button variant="ghost" :aria-pressed="selected === g.id && !col" @click="pick(g.id)">
                {{ g.title }} · {{ g.items.length }}
              </Button>
              <div v-if="g.items.length" class="distribution" aria-hidden="true">
                <i v-for="(n, i) in g.values.slice(1)" v-show="n" :key="i" :style="{ flex: n }" />
              </div>
              <small v-else>暂无评价</small>
              <Button
                v-for="n in [1, 2, 3]"
                :key="n"
                variant="ghost"
                :aria-pressed="selected === g.id && col === n"
                :data-status="n"
                @click="pick(g.id, n)"
              >
                {{ labels[n] }} {{ g.values[n] }}
              </Button>
            </div>
            <Button
              v-if="grouping === 2"
              variant="ghost"
              class="link"
              :aria-pressed="selected === 'due'"
              @click="pick('due')"
            >
              保持 · 建议复测 {{ due.length }} 项<ChevronRight :size="17" />
            </Button>
          </template>
        </section>
        <section class="panel listing">
          <div class="line">
            <h4 role="status">{{ heading }} · {{ filtered.length }} 项</h4>
            <Button v-if="highlight >= 0" variant="ghost" class="link far" @click="pick()"
              >清除筛选</Button
            >
          </div>
          <div v-if="filtered.length" role="table" :aria-label="heading">
            <div role="row" class="matrix title">
              <span
                v-for="(name, i) in ['能力名称', '整体', '独立', '理解', '迁移', '保持']"
                :key="name"
                role="columnheader"
                :class="{ high: highlight === i }"
                >{{ name }}</span
              >
            </div>
            <div
              v-for="row in filtered.slice(0, limits.results ?? 20)"
              :key="row.id"
              role="row"
              class="matrix"
            >
              <div role="rowheader">
                <Button variant="ghost" data-ability @click="inspect(row)">
                  {{ row.item.title }}<ChevronRight :size="16" />
                </Button>
              </div>
              <span
                v-for="(n, i) in matrix(row)"
                :key="i"
                role="cell"
                :class="{ high: highlight === i + 1 }"
                ><span class="state" :data-status="n">{{ labels[n] }}</span></span
              >
              <span role="cell" :class="{ high: highlight === 5 }">{{
                row.due ? '建议复测' : '—'
              }}</span>
            </div>
            <Button
              v-if="filtered.length > (limits.results ?? 20)"
              variant="ghost"
              class="link"
              @click="append('results', $event)"
            >
              加载更多
            </Button>
            <Button
              v-if="(limits.results ?? 20) > 20"
              variant="ghost"
              class="link"
              @click="
                results?.scrollTo(0, 0);
                results?.focus();
              "
            >
              回到顶部
            </Button>
          </div>
          <p v-else class="empty">当前条件下没有符合的能力。可以换个条件看看。</p>
        </section>
      </template>
    </div>
    <Dialog
      :open="!!chosen"
      @update:open="
        (v) => {
          if (!v) detail = '';
        }
      "
    >
      <DialogContent v-if="chosen" class="student-ability">
        <DialogTitle>{{ chosen.item.title }}</DialogTitle>
        <div class="scroll">
          <div class="line meta">
            <span class="state" :data-status="chosen.state">{{ chosen.label }}</span>
            <Button
              v-for="id in chosen.chapters"
              :key="id"
              variant="ghost"
              class="link"
              @click="
                emit(
                  'read',
                  chosen.sources.find((s) => s.chapter_id === id)!,
                );
                detail = '';
              "
            >
              <BookOpen :size="17" />{{ chapters.find((c) => c.node.node_id === id)?.title }} · 第
              {{ label(chosen.sources.find((s) => s.chapter_id === id)!) }} 页
              <ChevronRight :size="16" />
            </Button>
          </div>
          <div class="requirements">
            <h4>能力要求</h4>
            <DialogDescription>{{
              book.extraction.tasks[chosen.ref.object_id]?.description || chosen.item.title
            }}</DialogDescription>
            <p v-if="chosen.sources[0]?.knowledge_names.length">
              相关知识 · {{ chosen.sources[0].knowledge_names.join('、') }}
            </p>
          </div>
          <div class="line">
            <h4>掌握情况</h4>
            <span v-if="chosen.state < 3 && chosen.result?.current_probability != null" class="far"
              >综合掌握度 <b>{{ percent(chosen.result.current_probability) }}</b></span
            >
          </div>
          <div v-for="a in chosen.aspects" :key="a.code" class="aspect">
            <Button
              variant="ghost"
              :aria-pressed="axis === a.code"
              @click="axis = axis === a.code ? '' : a.code"
            >
              <b>{{ aspectNames[a.code] }}</b><span class="state" :data-status="a.state">{{
                labels[a.state]
              }}</span>
              <strong
                v-if="
                  a.known && a.decision?.p_obs != null && a.decision?.current_probability != null
                "
                >{{ percent(a.decision.current_probability) }}</strong
              >
              <small v-if="a.due">待复测</small>
            </Button>
            <AspectEvidence
              v-if="a.known && a.decision"
              :space="space"
              :session="session"
              :decision="a.decision"
              @review="
                emit('review', $event);
                detail = '';
              "
            />
            <small v-else>暂无作答依据</small>
          </div>
          <div class="line">
            <Clock3 :size="18" />保持 ·
            {{
              chosen.due
                ? '建议复测' +
                  chosen.aspects
                    .filter((a) => a.due)
                    .map((a) => '「' + aspectNames[a.code] + '」')
                    .join('')
                : '暂时不用复测'
            }}
          </div>
          <p>
            {{
              chosen.known
                ? '掌握概率是根据作答和间隔时间估算的。'
                : '还没有评价记录，可以先讲一讲或测一测。'
            }}
          </p>
        </div>
        <footer>
          <p>点一个评价方面可以单独检测，再点一次回到整项。</p>
          <div class="line">
            <b>{{ part ? aspectNames[part.code] : '整项能力' }}</b>
            <Button class="far" variant="outline" :disabled="busy" @click="request('请给我讲解')"
              >请老师讲解</Button
            >
            <Button :disabled="busy" @click="request(part?.due ? '我想复测' : '我想测一测')">{{
              part?.due ? '复测' : '测一测'
            }}</Button>
          </div>
        </footer>
      </DialogContent>
    </Dialog>
  </main>
</template>
<style scoped>
.learning,
:global(.student-ability) {
  font:
    16px/1.5 'Microsoft YaHei',
    'PingFang SC',
    sans-serif;
  color: #1c2b45;
}
.learning {
  padding: 0;
  flex: 1;
  min-height: 0;
  overflow: auto;
  width: 100%;
  max-width: none;
  background: #f5f8fe;
}
.shelf {
  display: grid;
  max-width: 1120px;
  width: calc(100% - 48px);
  margin: 20px auto 32px;
  gap: 16px;
  grid-template-columns: minmax(0, 1fr);
}
.line,
.learning button,
.scroll button,
.empty {
  display: flex;
  align-items: center;
  gap: 8px;
}
.line {
  min-height: 44px;
}
.learning button,
.scroll button {
  min-height: 44px;
  height: auto;
  padding: 0;
  font: inherit;
  white-space: normal;
  flex-shrink: 1;
  justify-content: center;
  cursor: pointer;
  border-radius: 10px;
  overflow-wrap: anywhere;
}
.learning button:hover,
.scroll button:hover {
  background: #f2f7ff;
}
.learning button:focus-visible,
.scroll button:focus-visible {
  outline: 2px solid #315ed8;
  outline-offset: -2px;
}
svg {
  flex: none;
}
header.line {
  gap: 12px;
}
h2 {
  font-size: 24px;
  line-height: 34px;
  font-weight: 700;
  margin-right: 12px;
  white-space: nowrap;
}
h3,
h4 {
  margin: 0;
  font-size: 18px;
  line-height: 27px;
  font-weight: 700;
}
p,
small {
  color: #526580;
  font-size: 15px;
}
.far {
  margin-left: auto;
}
.link {
  color: #315ed8;
  white-space: nowrap;
}
.tabs {
  gap: 4px;
  background: #fff;
  padding: 4px;
  border-radius: 14px;
  border: 1px solid #dce5f1;
}
.tabs button {
  min-width: 88px;
  white-space: nowrap;
  padding: 0 18px;
}
.tabs button[aria-pressed='true'],
.choices button[aria-pressed='true'],
.summary > .link[aria-pressed='true'] {
  color: #244fc6;
  background: #eaf1ff;
  font-weight: 700;
}
.panel {
  background: white;
  border: 1px solid #dce5f1;
  border-radius: 18px;
  box-shadow: 0 3px 10px #3a587006;
  padding: 14px 22px 18px;
}
.empty {
  min-height: 230px;
  justify-content: center;
  gap: 18px;
}
.goals p {
  margin: 2px 0 16px;
}
.chapter {
  border-top: 1px solid #dce5f1;
}
.chapter button {
  width: 100%;
  justify-content: flex-start;
  min-height: 58px;
  gap: 10px;
  padding: 6px 12px;
  text-align: left;
}
.chapter [aria-expanded] {
  font-size: 18px;
  font-weight: 600;
}
.chapter [aria-expanded='true'] {
  background: #f5f8fe;
  color: #284cae;
}
.chapter [aria-expanded] span {
  font-size: 16px;
  font-weight: 400;
  color: #526580;
  white-space: nowrap;
}
.chapter button[data-ability] {
  padding-left: 40px;
  border-radius: 0;
}
.chapter button[data-ability] + button[data-ability] {
  border-top: 1px solid #e9eff7;
}
.summary {
  padding: 16px 24px 12px;
}
.choices {
  gap: 10px;
  margin-bottom: 8px;
}
.choices button {
  padding: 0 14px;
  color: #526580;
}
.totals {
  display: grid;
  grid-template-columns: repeat(4, 1fr);
  margin: 12px 0;
  gap: 10px;
}
.totals button {
  min-height: 52px;
  gap: 6px;
  white-space: nowrap;
  flex-wrap: wrap;
}
.totals b {
  font:
    700 26px/1.2 Arial,
    sans-serif;
}
.totals span:first-child {
  margin-right: 7px;
  font-weight: 600;
}
[data-status] {
  color: #526580;
}
[data-status='0'] {
  color: #284cae;
}
[data-status='1'] {
  color: #106356;
}
[data-status='2'] {
  color: #755118;
}
.distribution {
  display: flex;
  gap: 3px;
  overflow: hidden;
  border-radius: 10px;
  height: 11px;
  min-width: 50px;
}
.distribution i {
  border-radius: 4px;
  background: #37a68c;
}
.distribution i:nth-child(2) {
  background: #ecad45;
}
.distribution i:nth-child(3) {
  background: #91a7c9;
}
.unrated {
  margin: 6px 0 -2px;
  gap: 18px;
  color: #526580;
}
.distrow {
  font-size: 15px;
  border-top: 1px solid #ebf0f6;
  padding: 5px 0;
}
.distrow .distribution,
.distrow small {
  flex: 1;
  margin: 0 18px;
}
.distrow button:first-child {
  width: 176px;
  justify-content: flex-start;
  font-weight: 600;
  padding: 0 8px;
  text-align: left;
}
.distrow button:nth-last-child(-n + 3) {
  width: 116px;
  white-space: nowrap;
}
.summary :is(.distrow, .totals) button[aria-pressed='true'] {
  background: #f2f7ff;
  box-shadow: inset 0 0 0 1.5px #315ed8;
}
.listing > .line {
  margin-bottom: 8px;
}
.matrix {
  display: grid;
  grid-template-columns: minmax(0, 2.6fr) repeat(5, minmax(92px, 1fr));
  border-top: 1px solid #e6ecf5;
  font-size: 15px;
  text-align: center;
}
.matrix.title {
  position: sticky;
  top: 0;
  z-index: 1;
  background: #f2f6fc;
  color: #526580;
  border: none;
  border-radius: 8px;
  overflow: hidden;
}
.matrix > span,
.matrix > div {
  display: flex;
  align-items: center;
  justify-content: center;
  min-height: 58px;
}
.matrix.title span {
  min-height: 40px;
  font-weight: 600;
}
.matrix.title > span:first-child {
  justify-content: flex-start;
  padding: 0 10px;
}
.matrix .high {
  background: #edf4ff;
}
.matrix.title .high {
  color: #204db6;
  background: #dfeaff;
}
.matrix button {
  flex: 1;
  justify-content: space-between;
  padding: 9px 10px;
  color: #22458a;
  font-size: 16px;
  line-height: 1.55;
  text-align: left;
  scroll-margin-top: 54px;
}
.state {
  white-space: nowrap;
}
.state:before {
  content: '';
  display: inline-block;
  width: 8px;
  height: 8px;
  background: currentColor;
  border-radius: 50%;
  margin-right: 7px;
  vertical-align: 2px;
}
.state:is([data-status='4'], [data-status='5']):before {
  background: none;
  box-shadow: inset 0 0 0 1px currentColor;
}
:global(.student-ability) {
  width: min(680px, 94vw);
  max-width: none;
  top: 0;
  right: 0;
  left: auto;
  height: 100dvh;
  translate: 0 0;
  grid-template-rows: auto minmax(0, 1fr) auto;
  border-radius: 18px 0 0 18px;
  background: white;
  padding: 16px 24px;
  gap: 8px;
}
.scroll {
  min-height: 0;
  overflow: auto;
}
.meta {
  flex-wrap: wrap;
  gap: 2px 18px;
}
.requirements {
  background: #f5f8fe;
  border-radius: 12px;
  padding: 12px 16px;
  margin-bottom: 6px;
}
.requirements :deep(p:first-of-type) {
  color: #1c2b45;
  font-size: 18px;
  margin: 4px 0 6px;
}
.aspect {
  display: flex;
  align-items: center;
  flex-wrap: wrap;
  justify-content: space-between;
  gap: 8px;
  border-top: 1px solid #dce5f1;
  min-height: 58px;
  padding: 5px 0;
}
.aspect button {
  display: grid;
  grid-template-columns: 60px 130px 64px 1fr;
  justify-content: start;
  padding: 8px 12px;
  gap: 6px;
}
.aspect button[aria-pressed='true'] {
  background: #eaf1ff;
  box-shadow: inset 0 0 0 2px #315ed8;
}
.aspect button small {
  color: #755118;
  background: #fff4dc;
  padding: 1px 7px;
  border-radius: 7px;
}
.aspect b {
  color: #315ed8;
}
footer .line {
  margin-top: 6px;
  gap: 12px;
}
footer button {
  min-height: 44px;
  font-size: 16px;
}
footer button:last-child {
  background: #315ed8;
  color: white;
  min-width: 94px;
}
@media (max-width: 1099px) {
  .shelf {
    width: calc(100% - 40px);
    margin-top: 16px;
    gap: 14px;
  }
  h2 {
    margin-right: 4px;
  }
  .tabs button {
    padding-inline: 12px;
  }
}
@media (max-width: 959px) {
  .shelf {
    width: calc(100% - 32px);
  }
  .tabs button {
    padding-inline: 6px;
  }
  header.line {
    gap: 8px;
  }
  .tabs {
    gap: 0;
  }
  .panel {
    padding: 12px 14px 16px;
  }
  .totals button {
    flex-direction: column;
    flex-wrap: nowrap;
  }
  .totals span:first-child {
    margin: 0;
  }
  .matrix {
    grid-template-columns: minmax(0, 2.35fr) repeat(5, minmax(94px, 1fr));
  }
  .state:before {
    width: 7px;
    height: 7px;
    margin-right: 5px;
  }
  .distrow button:first-child {
    min-width: 158px;
  }
  .distrow button:last-child {
    min-width: 108px;
  }
}
</style>
