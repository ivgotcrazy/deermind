<script setup lang="ts">
// 通过当前会话按页读取教材原图，切换页码或身份时释放旧图像。
import { useClientControls } from '../ui/clientControls';
const { Action, Choice } = useClientControls();
import { ChevronLeft, ChevronRight } from '@lucide/vue';
import { computed, ref, watch } from 'vue';
import type { BookSession, BookTypes } from './editions';
const props = defineProps<{
  pages: BookTypes['ReadingPage'][];
  url: string;
  session: BookSession;
  highlight?: [number, number, number, number];
}>();
const pageId = defineModel<string>({ required: true });
const image = ref(''),
  error = ref('');
const retry = ref(0);
watch(
  [pageId, () => props.url, () => props.session.session_id, retry],
  async (_, __, cleanup) => {
    const controller = new AbortController();
    let objectUrl = '';
    // 取消进行中的读取，并释放上一次创建的原图 URL，避免连续翻页时一直持有图像。
    cleanup(() => {
      controller.abort();
      if (objectUrl) URL.revokeObjectURL(objectUrl);
    });
    image.value = '';
    error.value = '';
    if (!pageId.value) return;
    try {
      const response = await fetch(props.url + '/' + encodeURIComponent(pageId.value), {
        credentials: 'same-origin',
        headers: { 'X-Expected-Session': props.session.session_id },
        signal: controller.signal,
      });
      if (!response.ok) throw new Error('原页暂不可用。');
      const blob = await response.blob();
      if (controller.signal.aborted) return;
      objectUrl = URL.createObjectURL(blob);
      image.value = objectUrl;
    } catch {
      if (!controller.signal.aborted) error.value = '原页暂不可用。';
    }
  },
  { immediate: true },
);
const options = computed(() =>
  props.pages.map((page, index) => ({
    value: page.page_id,
    label: (page.printed ? '书页 ' + page.printed : '原页 ' + (index + 1)) + ' · ' + page.name,
  })),
);
// 对照时只滚动原页窗格，给顶部吸附的翻页栏和图例留出空间。
const pane = ref<HTMLElement>();
function reveal() {
  const el = pane.value;
  if (!el) return;
  const marks = Array.from(el.querySelectorAll('.source-mark, .reference-mark'), (mark) =>
    mark.getBoundingClientRect(),
  );
  if (!marks.length) return;
  const bounds = el.getBoundingClientRect();
  const top = el.querySelector('.paging')!.getBoundingClientRect().bottom;
  const left = Math.min(...marks.map((m) => m.left));
  const y = Math.min(...marks.map((m) => m.top));
  const width = Math.max(...marks.map((m) => m.right)) - left;
  const height = Math.max(...marks.map((m) => m.bottom)) - y;
  el.scrollTop += y - top - Math.max(8, (bounds.bottom - top - height) / 2);
  el.scrollLeft += left - bounds.left - Math.max(8, (el.clientWidth - width) / 2);
}
defineExpose({ reveal });
function move(by: number) {
  const next = props.pages[props.pages.findIndex((p) => p.page_id === pageId.value) + by];
  if (next) pageId.value = next.page_id;
}
</script>
<template>
  <section ref="pane" class="original-view">
    <slot v-if="$slots.page && image" name="page" :image="image" />
    <div v-if="!$slots.page" class="paging">
      <Action
        class="page-step"
        aria-label="上一页"
        :disabled="!pages.length || pages[0]?.page_id === pageId"
        @click="move(-1)"
      >
        <ChevronLeft :size="16" aria-hidden="true" />
      </Action>
      <Choice
        v-model="pageId"
        class="page-choice"
        aria-label="教材原页"
        placeholder="尚无原页"
        :disabled="!pages.length"
        :options="options"
      />
      <Action
        class="page-step"
        aria-label="下一页"
        :disabled="!pages.length || pages.at(-1)?.page_id === pageId"
        @click="move(1)"
      >
        <ChevronRight :size="16" aria-hidden="true" />
      </Action>
      <slot name="legend" />
    </div>
    <a v-if="image && !$slots.page" :href="image" target="_blank" rel="noopener" title="打开原图"
      ><img :src="image" alt="所选教材原页" @load="reveal" />
      <slot name="reference" />
      <span
        v-if="highlight"
        aria-label="所选节点的原图位置"
        class="source-mark"
        :style="{
          left: highlight[0] / 10 + '%',
          top: highlight[1] / 10 + '%',
          width: (highlight[2] - highlight[0]) / 10 + '%',
          height: (highlight[3] - highlight[1]) / 10 + '%',
        }"
      ></span>
    </a>
    <p v-else-if="!image" role="status" class="page-status">
      {{ error || (pages.length ? '正在读取原页…' : '尚无原页') }}
      <Action v-if="error" type="button" @click="retry++">重新读取</Action>
    </p>
  </section>
</template>
<style scoped>
.page-status {
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 12px;
  margin: 24px 12px;
}
.page-status :deep(button) {
  min-height: 44px;
}
.paging {
  display: grid;
  grid-template-columns: auto minmax(0, 1fr) auto;
  align-items: center;
  gap: 0.4rem;
  margin-bottom: 0.8rem;
}
.page-choice {
  min-width: 0;
  max-width: 100%;
}
.paging > :deep([role='combobox']) {
  min-width: 0;
  width: 100%;
}
.original-view img {
  display: block;
  width: 100%;
  height: auto;
}
.original-view {
  min-width: 0;
}
.original-view a {
  display: block;
  padding: 0;
  position: relative;
}
.source-mark {
  position: absolute;
  outline: 2px solid #a26413;
  background: #edaa2612;
  pointer-events: none;
}
</style>
