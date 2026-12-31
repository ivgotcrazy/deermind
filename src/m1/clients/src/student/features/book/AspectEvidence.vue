<script setup lang="ts">
// 从评价方面读取证据原文，存在活动路径时可回到对应学习记录。
import { nextTick, ref, watch } from 'vue';
import { get } from '../../../shared/api/http';
import type { BookSession, BookTypes } from '../../../shared/book/editions';
import { Button } from '../../components/ui/button';

const props = defineProps<{
  space: string;
  session: BookSession;
  decision: BookTypes['AspectDecision'];
}>();
defineEmits<{ review: [path: BookTypes['ActivityView'][]] }>();
type Row = { detail: BookTypes['EvidenceView']; path: BookTypes['ActivityView'][] };
const open = ref(false),
  limit = ref(3),
  error = ref(''),
  busy = ref(false),
  rows = ref<Row[]>([]);
const retry = ref(0);
const note = ref<HTMLElement>();
const date = new Intl.DateTimeFormat('zh-CN', {
  timeZone: 'Asia/Shanghai',
  month: 'long',
  day: 'numeric',
});
watch(
  [
    open,
    limit,
    () => props.space,
    () => props.decision.aspect_code,
    () => props.decision.evidence_refs.map((r) => r.id).join(','),
    retry,
  ],
  async (_, __, cleanup) => {
    if (!open.value) return;
    const controller = new AbortController();
    cleanup(() => controller.abort());
    const options = {
      session: props.session,
      params: { scope_id: props.space },
      signal: controller.signal,
    };
    busy.value = true;
    error.value = '';
    rows.value = [];
    try {
      const paths = new Map<string, Promise<BookTypes['ActivityView'][]>>();
      async function pathFor(id: string) {
        try {
          const result = await get('/api/m1/learning-spaces/{scope_id}/conversation', {
            ...options,
            query: { view: 'activity_path', activity_ref: id },
          });
          if (
            'items' in result &&
            !('last_seq' in result) &&
            result.items.at(-1)?.activity_ref.activity_id === id
          )
            return result.items;
        } catch {
          /* 活动暂不可读时，仍显示真实的评价原文。 */
        }
        return [];
      }
      const found = await Promise.all(
        props.decision.evidence_refs.slice(0, limit.value).map(async (ref) => {
          const result = await get('/api/m1/evaluation/spaces/{scope_id}/basis', {
            ...options,
            query: { view: 'evidence', evidence_id: ref.id },
          });
          const detail = result.evidence;
          // 同一空间内也可能查到其他方面的证据，先核对引用与评价方面再展示原文。
          if (
            !detail ||
            detail.evidence_id !== ref.id ||
            detail.aspect_code !== props.decision.aspect_code
          )
            throw new Error('未取得本项的评价依据。');
          const activity = detail.activity_ref;
          let path: BookTypes['ActivityView'][] = [];
          if (activity?.owner === 'interaction' && activity.type === 'activity') {
            if (!paths.has(activity.id)) paths.set(activity.id, pathFor(activity.id));
            path = await paths.get(activity.id)!;
          }
          return { detail, path };
        }),
      );
      if (controller.signal.aborted) return;
      rows.value = found;
      await nextTick();
      // 长依据在教材栏内展开，保留中央对话的阅读位置。
      const panel = note.value?.closest('.reader-content');
      if (panel?.clientHeight && note.value) {
        const bounds = panel.getBoundingClientRect();
        const box = note.value.getBoundingClientRect();
        const header = panel.querySelector('nav')?.clientHeight ?? 0;
        const offset = Math.min(
          box.bottom - bounds.bottom + 12,
          box.top - bounds.top - header - 44,
        );
        if (offset > 0) panel.scrollTop += offset;
      }
    } catch (e) {
      if (!controller.signal.aborted) error.value = (e as Error).message;
    } finally {
      if (!controller.signal.aborted) busy.value = false;
    }
  },
  { immediate: true },
);
</script>
<template>
  <Button class="book-link" variant="ghost" size="sm" :aria-expanded="open" @click="open = !open"
    >{{ open ? '收起依据' : '查看依据' }}（{{ decision.evidence_refs.length }}）</Button
  >
  <div v-if="open" ref="note" class="evidence">
    <p v-if="busy" role="status">正在读取依据…</p>
    <p v-else-if="error" role="alert">
      {{ error }} <Button variant="link" @click="retry++">重试</Button>
    </p>
    <article v-for="row in rows" :key="row.detail.evidence_id">
      <small>{{
        [
          row.detail.occurred_at && date.format(new Date(row.detail.occurred_at)),
          row.path.at(-1)?.name,
        ]
          .filter(Boolean)
          .join(' · ')
      }}</small>
      <strong
        v-if="row.detail.verdict === 'positive' || row.detail.verdict === 'negative'"
        class="observation"
      >
        {{ row.detail.verdict === 'positive' ? '本次作答符合要求' : '本次作答还需加强' }}
      </strong>
      <p>{{ row.detail.reason }}</p>
      <blockquote v-for="(span, i) in row.detail.source_spans" :key="i">
        {{ span.quote }}
      </blockquote>
      <Button
        v-if="row.path.length"
        class="book-link"
        variant="ghost"
        size="sm"
        @click="$emit('review', row.path)"
        >回看活动</Button
      >
      <small v-else>暂无可回看的来源活动</small>
    </article>
    <Button
      v-if="!busy && !error && limit < decision.evidence_refs.length"
      variant="outline"
      size="sm"
      @click="limit += 3"
      >更多依据</Button
    >
  </div>
</template>
<style scoped>
.evidence {
  grid-column: 1 / -1;
  min-width: 0;
  padding: 0.85rem 1rem;
  border-radius: 0.5rem;
  background: var(--study-note);
  font: var(--study-font-ui);
  line-height: 1.7;
  overflow-wrap: anywhere;
}
article + article {
  border-top: 1px solid var(--border);
  margin-top: 0.75rem;
  padding-top: 0.65rem;
}
.evidence p {
  margin: 0.35rem 0;
}
.observation {
  display: block;
  margin-top: 0.2rem;
}
blockquote {
  margin: 0.65rem 0;
  padding-inline-start: 0.75rem;
  border-left: 2px solid var(--study-quote-line);
  white-space: pre-wrap;
}
</style>
