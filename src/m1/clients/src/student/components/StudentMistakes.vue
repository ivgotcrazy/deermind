<script setup lang="ts">
// 只读原题与当前空间的收录关系。原答和逐问判定留在独立的检测历史里。
import { computed, inject, nextTick, onBeforeUnmount, ref, watch } from 'vue';
import {
  Camera,
  ClipboardCheck,
  Clock3,
  ChevronRight,
  NotebookPen,
  RefreshCw,
  ChevronLeft,
} from '@lucide/vue';
import type { components, paths } from '../../../../contracts/generated/http/schema';
import { ApiError, get, post } from '../../shared/api/http';
import type { BookSession } from '../../shared/book/editions';
import DeliveredQuestion from '../../shared/DeliveredQuestion.vue';
import QuestionText from '../../shared/QuestionText.vue';
import { questionTypes } from '../../shared/questionResponses';
import { Button } from './ui/button';
import Input from './ui/Input.vue';
import Textarea from './ui/Textarea.vue';
import ReadingSelect from './ui/ReadingSelect.vue';
import { Dialog, DialogContent, DialogTitle, DialogDescription } from './ui/dialog';
import art from '../assets/study.svg';
import MistakeUpload from '../features/mistakes/MistakeUpload.vue';
import MistakeStudy from '../features/mistakes/MistakeStudy.vue';
import NotebookReviews from '../features/mistakes/NotebookReviews.vue';

const props = defineProps<{
  scope: string;
  session: BookSession;
  visible: boolean;
  course: string;
}>();
const emit = defineEmits<{
  busy: [];
  study: [text: string, mistake: components['schemas']['MistakeAction']];
  review: [item: components['schemas']['ActivityView'], anchor: string];
}>();
const endpoint = '/api/m1/learning-spaces/{scope_id}/mistakes';
const entryPath = '/api/m1/learning-spaces/{scope_id}/mistakes/entries/{entry_id}';
type Page = paths[typeof endpoint]['get']['responses'][200]['content']['application/json'];
type Detail = paths[typeof entryPath]['get']['responses'][200]['content']['application/json'];
const options = {
  session: props.session,
  headers: inject<Record<string, string>>('study-page'),
  params: { scope_id: props.scope },
};
const date = new Intl.DateTimeFormat('zh-CN', { month: 'long', day: 'numeric' });
const time = new Intl.DateTimeFormat('zh-CN', {
  month: 'long',
  day: 'numeric',
  hour: '2-digit',
  minute: '2-digit',
});
const filters = [
  { value: 'all', label: '全部题型' },
  ...Object.entries(questionTypes).map(([value, label]) => ({ value, label })),
];
const sources = { all: '全部', detection: '正式检测', upload: '自己记录' };
function sourceLabel(types: Detail['sources']) {
  return types.length === 2
    ? '正式检测 · 自己记录'
    : types.includes('detection')
      ? '正式检测'
      : '自己记录';
}
const source = ref<keyof typeof sources>('all');
const uploading = ref(false);
const batchIndex = ref(0);
const progressVersion = ref(0);
let reveal = '';
const kind = ref('all');
const keyword = ref('');
const filtered = computed(
  () => kind.value !== 'all' || !!keyword.value.trim() || source.value !== 'all',
);
const items = ref<Page['items']>([]);
const counts = ref<Page['counts']>();
const cursor = ref<string>();
const showDetail = ref(false);
const selected = ref('');
const detail = ref<Detail>();
const pane = ref<HTMLElement>();
const list = ref<HTMLElement>();
const reading = ref(false);
const loading = ref(false);
const listError = ref('');
const detailError = ref('');
const notice = ref('');
const removing = ref(false);
const saving = ref(false);
const removalError = ref('');
let pending: { entry: string; revision: string; request_id: string } | undefined;
let listing: AbortController | undefined;
let viewing: AbortController | undefined;
const lifetime = new AbortController();

function blocked(error: unknown) {
  if (error instanceof ApiError && error.status === 409 && error.code === 'interaction_busy') {
    emit('busy');
    return true;
  }
  return false;
}

function reset() {
  kind.value = 'all';
  source.value = 'all';
  keyword.value = '';
}

async function select(entry: string) {
  viewing?.abort();
  selected.value = entry;
  detail.value = undefined;
  detailError.value = '';
  reading.value = !!entry;
  if (!entry) return;
  const request = new AbortController();
  viewing = request;
  try {
    const result = await get(entryPath, {
      ...options,
      signal: request.signal,
      params: { ...options.params, entry_id: entry },
    });
    if (request.signal.aborted) return;
    detail.value = result;
    await nextTick();
    pane.value?.scrollTo(0, 0);
  } catch (error) {
    if (request.signal.aborted || blocked(error)) return;
    detailError.value =
      error instanceof ApiError && error.status === 404
        ? '这道题已不在错题本里，请刷新列表。'
        : '暂时无法查看这道题，请刷新列表。';
  } finally {
    if (!request.signal.aborted) reading.value = false;
  }
}

// 沿用服务端游标。返回时只重取此前看过的范围，避免用过期详情移出新来源。
async function load(more = false) {
  listing?.abort();
  const request = new AbortController();
  listing = request;
  const previousTop = list.value?.scrollTop ?? 0;
  const previousLength = items.value.length;
  loading.value = true;
  listError.value = '';
  try {
    let next = more ? cursor.value : undefined;
    let page: Page;
    const entries = more ? [...items.value] : [];
    do {
      page = await get(endpoint, {
        ...options,
        signal: request.signal,
        query: {
          source: source.value === 'all' ? undefined : source.value,
          question_type:
            kind.value === 'all' ? undefined : (kind.value as keyof typeof questionTypes),
          q: keyword.value.trim() || undefined,
          limit: 10,
          cursor: next,
        },
      });
      if (request.signal.aborted) return;
      entries.push(...page.items);
      next = page.next_cursor ?? undefined;
    } while (
      !more &&
      next &&
      page.items.length &&
      (reveal ? !entries.some((e) => e.entry_id === reveal) : entries.length < previousLength)
    );
    cursor.value = next;
    counts.value = page.counts;
    items.value = entries;
    if (!more) {
      const target = reveal;
      reveal = '';
      const id =
        entries.find((e) => e.entry_id === (target || selected.value))?.entry_id ??
        (!target && !selected.value ? entries[0]?.entry_id : '') ??
        '';
      if (target && id !== target) notice.value = '这道题已不在错题本里。';
      if (!id) showDetail.value = false;
      void select(id);
      await nextTick();
      if (target && id === target)
        list.value?.querySelector('[aria-pressed=true]')?.scrollIntoView({ block: 'nearest' });
      else if (list.value) list.value.scrollTop = previousTop;
    }
  } catch (error) {
    if (request.signal.aborted || blocked(error)) return;
    listError.value = '暂时无法读取错题，请重试。';
  } finally {
    if (!request.signal.aborted) loading.value = false;
  }
}

function viewEntry(entry: string) {
  showDetail.value = true;
  reveal = entry;
  if (filtered.value) reset();
  else void load();
}
defineExpose({ viewEntry });
function added() {
  progressVersion.value++;
  void load();
}

watch(
  [() => props.visible, source, kind, keyword],
  ([visible], previous, cleanup) => {
    listing?.abort();
    viewing?.abort();
    removing.value = false;
    detail.value = undefined;
    notice.value = '';
    if (!visible) {
      uploading.value = false;
      reveal = '';
      return;
    }
    if (previous?.[0]) {
      items.value = [];
      counts.value = undefined;
      cursor.value = undefined;
      if (!reveal) showDetail.value = false;
      selected.value = '';
    }
    loading.value = true;
    const timer = setTimeout(
      () => load(),
      keyword.value && keyword.value !== previous?.[3] ? 250 : 0,
    );
    cleanup(() => clearTimeout(timer));
  },
  { immediate: true },
);
onBeforeUnmount(() => {
  listing?.abort();
  viewing?.abort();
  lifetime.abort();
});

async function review(id: string, anchor: string) {
  viewing?.abort();
  const request = new AbortController();
  viewing = request;
  notice.value = '';
  try {
    const path = await get('/api/m1/learning-spaces/{scope_id}/conversation', {
      ...options,
      signal: request.signal,
      query: { view: 'activity_path', activity_ref: id },
    });
    if (request.signal.aborted) return;
    const activity = 'items' in path && !('last_seq' in path) ? path.items.at(-1) : undefined;
    if (activity?.activity_ref.activity_id === id && activity.type === 'detection') {
      emit('review', activity, anchor);
      return;
    }
  } catch (error) {
    if (request.signal.aborted || blocked(error)) return;
  }
  notice.value = '暂时无法打开这次检测，可以稍后再试。';
}

async function remove() {
  if (!detail.value || saving.value) return;
  const { entry_id, revision } = detail.value;
  if (!pending || pending.entry !== entry_id || pending.revision !== revision) {
    pending = { entry: entry_id, revision, request_id: crypto.randomUUID() };
  }
  saving.value = true;
  removalError.value = '';
  try {
    await post(
      '/api/m1/learning-spaces/{scope_id}/mistakes/entries/{entry_id}/remove',
      { request_id: pending.request_id, revision },
      { ...options, params: { ...options.params, entry_id }, signal: lifetime.signal },
    );
    notice.value = '这道题已移出错题本，学习记录和检测结果仍会保留。';
    items.value = items.value.filter((row) => row.entry_id !== entry_id);
    showDetail.value = false;
  } catch (error) {
    if (lifetime.signal.aborted || blocked(error)) return;
    if (!(error instanceof ApiError) || ![404, 409].includes(error.status)) {
      removalError.value = '暂时无法确认是否移出，请再试一次。';
      return;
    }
    notice.value = '错题记录已变化，已刷新列表，请重新核对。';
  } finally {
    saving.value = false;
  }
  pending = undefined;
  removing.value = false;
  detail.value = undefined;
  await load();
}
</script>
<template>
  <section v-show="visible" class="notebook" aria-label="错题本">
    <div class="intro">
      <h1>我的错题本</h1>
      <NotebookReviews
        v-if="visible"
        :key="progressVersion"
        :session="session"
        :scope="scope"
        @view="viewEntry"
        @busy="emit('busy')"
        @refresh="load()"
      />
      <Button class="add" @click="uploading = true"><Camera />添加错题</Button>
    </div>
    <p v-if="notice" class="notice" role="status">
      {{ notice }} <Button variant="link" @click="notice = ''">知道了</Button>
    </p>
    <div class="split" :class="{ empty: !items.length, chosen: showDetail && items.length }">
      <section class="panel queue">
        <template v-if="items.length || filtered || listError">
          <div class="toolbar">
            <Input
              v-model="keyword"
              type="search"
              aria-label="搜索题目"
              placeholder="搜索题目"
              maxlength="100"
            />
            <ReadingSelect
              v-model="kind"
              class="type-filter"
              aria-label="按题型筛选"
              :options="filters"
            />
          </div>
          <div class="tabs" role="group" aria-label="按来源筛选">
            <Button
              v-for="(label, key) in sources"
              :key="key"
              variant="ghost"
              :aria-pressed="source === key"
              @click="source = key"
            >
              {{ label }} <b v-if="counts">{{ counts[key] }}</b>
            </Button>
          </div>
        </template>
        <p v-if="listError" class="notice" role="alert">
          {{ listError }}
          <Button variant="link" @click="load(!!items.length && !!cursor)">重试</Button>
        </p>
        <div
          v-if="items.length"
          ref="list"
          class="items"
          role="group"
          aria-label="错题列表"
          :aria-busy="loading"
        >
          <Button
            v-for="entry in items"
            :key="entry.entry_id"
            class="item"
            variant="ghost"
            :aria-pressed="selected === entry.entry_id"
            @click="
              showDetail = true;
              select(entry.entry_id);
            "
          >
            <span class="meta"
              ><span
                ><component
                  :is="entry.sources.includes('detection') ? ClipboardCheck : NotebookPen"
                />{{ sourceLabel(entry.sources) }}</span
              ><small>{{ questionTypes[entry.question_type] }}</small></span
            >
            <b>{{ entry.title }}</b>
            <span class="excerpt"><QuestionText :text="entry.excerpt" /></span>
            <small v-if="entry.retired">已停用</small>
          </Button>
          <div class="more">
            <span
              >已显示 {{ items.length }} 道<span v-if="counts"
                >，共 {{ counts[source] }} 道</span
              ></span
            >
            <Button v-if="cursor" variant="link" :disabled="loading" @click="load(true)">{{
              loading ? '正在读取…' : '再看 10 道'
            }}</Button>
            <Button v-if="items.length > 10" variant="link" @click="list?.scrollTo(0, 0)"
              >回到顶部</Button
            >
          </div>
        </div>
        <p v-else-if="loading" class="empty-state" role="status">正在读取错题…</p>
        <div v-else-if="!listError" class="empty-state">
          <svg aria-hidden="true"><use :href="art + '#deer'" /></svg>
          <h2>{{ filtered ? '没有找到符合条件的题' : '还没有收录错题' }}</h2>
          <p>
            {{
              filtered
                ? '试试其他关键词，或看看全部错题。'
                : '正式检测中答错的题会收在这里。你也可以拍照添加。'
            }}
          </p>
          <Button v-if="filtered" variant="outline" @click="reset"><RefreshCw />清除筛选</Button>
        </div>
      </section>
      <article
        v-if="items.length"
        ref="pane"
        class="panel detail"
        aria-label="错题详情"
        :aria-busy="reading"
      >
        <div class="tools">
          <Button class="back" variant="ghost" @click="showDetail = false"
            ><ChevronLeft />错题列表</Button
          >
          <template v-if="detail">
            <strong>{{ questionTypes[detail.question_type] }}</strong>
            <span>{{ sourceLabel(detail.sources) }}</span>
            <time :datetime="detail.collected_at"
              >{{ date.format(new Date(detail.collected_at)) }}收录</time
            >
            <Button
              variant="ghost"
              class="remove"
              aria-label="移出错题本"
              @click="
                removalError = '';
                removing = true;
              "
              >移出</Button
            >
          </template>
        </div>
        <p v-if="detailError" role="alert">
          {{ detailError }} <Button variant="link" @click="load()">刷新列表</Button>
        </p>
        <p v-else-if="reading" role="status">正在读取题目…</p>
        <template v-else-if="detail">
          <section :key="detail.entry_id" class="paper-body" tabindex="0" aria-label="错题原题">
            <p v-if="detail.retired" role="status">这道题已停用，可以回看或移出。</p>
            <h2>{{ detail.title }}</h2>
            <DeliveredQuestion
              :key="detail.entry_id"
              readonly
              original
              :card="detail.card"
              :button="Button"
              :field="Textarea"
              :input="Input"
            />

            <div class="records">
              <template
                v-for="origin in detail.origins"
                :key="origin.message_id ?? origin.collected_at"
              >
                <Button
                  v-if="origin.activity_id && origin.message_id"
                  variant="link"
                  @click="review(origin.activity_id, origin.message_id)"
                >
                  <Clock3 />查看原检测记录<ChevronRight /><span v-if="detail.origins.length > 1">{{
                    time.format(new Date(origin.collected_at))
                  }}</span>
                </Button>
              </template>
            </div>
          </section>
          <MistakeStudy
            v-if="visible && !detail.retired"
            :key="detail.entry_id + detail.revision"
            :entry="detail"
            :scope="scope"
            :session="session"
            @start="(text, action) => emit('study', text, action)"
            @busy="emit('busy')"
            @stale="
              notice = '错题记录已变化，请重新核对。';
              load();
            "
          />
        </template>
        <div v-else class="empty-state">
          <h2>从左侧选择一道题</h2>
          <p>选好后就能查看原题、听讲解或重做。</p>
        </div>
      </article>
    </div>
    <MistakeUpload
      v-if="uploading"
      :key="batchIndex"
      :scope="scope"
      :session="session"
      :course="course"
      @close="uploading = false"
      @retake="batchIndex++"
      @refresh="added"
      @busy="emit('busy')"
    />
    <Dialog v-model:open="removing">
      <DialogContent
        class="rounded-2xl sm:max-w-md"
        :show-close-button="false"
        @escape-key-down="saving && $event.preventDefault()"
        @pointer-down-outside="saving && $event.preventDefault()"
      >
        <DialogTitle>移出这道题？</DialogTitle>
        <DialogDescription
          ><span v-if="detail && detail.sources.length > 1">这道题有两个来源，会一起移出。</span
          >移出后，小鹿老师不会再根据这条错题推荐练习。学习记录和检测结果会保留。</DialogDescription
        >
        <p v-if="removalError" role="alert">{{ removalError }}</p>
        <div class="flex justify-end gap-3">
          <Button variant="outline" :disabled="saving" @click="removing = false">取消</Button>
          <Button variant="destructive" :disabled="saving" @click="remove">{{
            saving ? '正在移出…' : '确认移出'
          }}</Button>
        </div>
      </DialogContent>
    </Dialog>
  </section>
</template>
<style scoped src="./studentMistakes.css"></style>
