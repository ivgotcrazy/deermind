<script setup lang="ts">
// 按原件顺序翻页。印刷页码与导入序号可能不同，跳页和缩略图始终使用导入序号。
import { ElButton, ElInput, ElSelect, ElOption } from 'element-plus';
import { computed, nextTick, onMounted, onBeforeUnmount, ref, watch } from 'vue';
import { useElementSize, useEventListener, useFullscreen, useWindowSize } from '@vueuse/core';
import { ChevronLeft, ChevronRight, Minus, Plus, Maximize, Minimize, PanelLeft } from '@lucide/vue';
import { get } from '../../../shared/api/http';
import type { BookSession, BookTypes } from '../../../shared/book/editions';
import { useBookPageImages } from './bookPageImages';
import PageThumbnail from './PageThumbnail.vue';
const props = defineProps<{ book: string; session: BookSession }>();
const current = defineModel<number>('page', { default: 1 });
const pages = ref<BookTypes['BookPage'][]>([]),
  error = ref('');
const stop = new AbortController();
const root = ref<HTMLElement>(),
  canvas = ref<HTMLElement>(),
  rail = ref<HTMLElement>();
const { width: windowWidth } = useWindowSize();
const expanded = ref(windowWidth.value >= 760);
watch(
  () => windowWidth.value >= 760,
  (wide) => (expanded.value = wide),
);
const { isFullscreen, toggle, isSupported } = useFullscreen(root);
const { width, height } = useElementSize(canvas);
const selected = computed(() => pages.value[current.value - 1]);
const ids = computed(() => (selected.value ? [selected.value.page_id] : []));
const { images, errors, retry } = useBookPageImages(
  ids,
  () => props.book,
  () => props.session,
);
const size = ref({ w: 0, h: 0 }),
  mode = ref<'page' | 'width' | 'manual'>('page'),
  zoom = ref(1);
const scale = computed(() => {
  if (mode.value === 'manual' || !size.value.w) return zoom.value;
  const fitWidth = (width.value - 36) / size.value.w;
  return Math.max(
    0.01,
    mode.value === 'width' ? fitWidth : Math.min(fitWidth, (height.value - 32) / size.value.h),
  );
});
const canPan = computed(
  () => size.value.w * scale.value > width.value || size.value.h * scale.value > height.value,
);
function loaded(e: Event) {
  const img = e.target as HTMLImageElement;
  size.value = { w: img.naturalWidth, h: img.naturalHeight };
}
function changeZoom(step: number) {
  zoom.value = Math.max(0.05, Math.min(5, Math.round((scale.value + step) * 100) / 100));
  mode.value = 'manual';
}
function jump(n: number) {
  if (Number.isInteger(n) && n >= 1 && n <= pages.value.length) current.value = n;
}
const pageEntry = ref(String(current.value));
watch(current, (n) => (pageEntry.value = String(n)));
function jumpInput() {
  jump(Number(pageEntry.value));
  pageEntry.value = String(current.value);
}
function setScale(value: string) {
  if (value === 'actual') {
    zoom.value = 1;
    mode.value = 'manual';
  } else if (value === 'width') mode.value = 'width';
  else resetView();
}
function resetView() {
  mode.value = 'page';
  canvas.value?.scrollTo(0, 0);
}
watch([current, expanded], async () => {
  await nextTick();
  const active = rail.value?.querySelector<HTMLElement>('[aria-current="page"]');
  if (active && rail.value) {
    const box = active.getBoundingClientRect(),
      view = rail.value.getBoundingClientRect();
    if (box.top < view.top || box.bottom > view.bottom)
      rail.value.scrollTop += box.top - view.top - 8;
  }
});
watch(current, () => {
  size.value = { w: 0, h: 0 };
  canvas.value?.scrollTo(0, 0);
});
useEventListener(window, 'keydown', (e: KeyboardEvent) => {
  if (
    e.defaultPrevented ||
    e.altKey ||
    e.metaKey ||
    e.ctrlKey ||
    Array.from(document.querySelectorAll('[aria-modal="true"]')).some(
      (dialog) => dialog.getClientRects().length > 0,
    ) ||
    document.querySelector('.reader .el-select__wrapper.is-focused') ||
    (e.target instanceof HTMLElement &&
      e.target.closest('input,textarea,select,[contenteditable=true]'))
  )
    return;
  if (e.key === 'ArrowRight' || e.key === 'ArrowLeft') {
    e.preventDefault();
    jump(current.value + (e.key === 'ArrowRight' ? 1 : -1));
  }
});
let drag = { x: 0, y: 0 };
function start(e: PointerEvent) {
  const area = canvas.value;
  if (!area || !canPan.value || e.button !== 0 || e.pointerType === 'touch') return;
  area.setPointerCapture(e.pointerId);
  drag = { x: e.clientX + area.scrollLeft, y: e.clientY + area.scrollTop };
}
function move(e: PointerEvent) {
  const area = canvas.value;
  if (area?.hasPointerCapture(e.pointerId)) area.scrollTo(drag.x - e.clientX, drag.y - e.clientY);
}
async function loadPages() {
  error.value = '';
  try {
    pages.value = await get('/api/m1/textbooks/{book}/editions/pages', {
      session: props.session,
      params: { book: props.book },
      signal: stop.signal,
    });
    if (pages.value.length && current.value > pages.value.length) current.value = 1;
    if (!pages.value.length) error.value = '尚无可预览的原页。';
  } catch (e) {
    if (!stop.signal.aborted) error.value = (e as Error).message;
  }
}
onMounted(loadPages);
onBeforeUnmount(() => stop.abort());
</script>
<template>
  <section ref="root" class="reader" aria-label="原件预览">
    <div class="controls">
      <div>
        <ElButton
          text
          title="切换缩略图"
          aria-label="切换缩略图"
          :aria-pressed="expanded"
          @click="expanded = !expanded"
        >
          <PanelLeft /></ElButton
        ><strong>原件预览</strong>
      </div>
      <div class="paging">
        <ElButton text aria-label="上一页" :disabled="current <= 1" @click="jump(current - 1)">
          <ChevronLeft />
        </ElButton>
        <ElInput
          v-model="pageEntry"
          aria-label="跳转到原页"
          inputmode="numeric"
          @blur="jumpInput"
          @keydown.enter.prevent="jumpInput"
          @focus="($event.target as HTMLInputElement).select()"
        />
        <span>/ {{ pages.length }}</span>
        <ElButton
          text
          aria-label="下一页"
          :disabled="current >= pages.length"
          @click="jump(current + 1)"
        >
          <ChevronRight />
        </ElButton>
      </div>
      <div class="zoom">
        <ElButton text aria-label="缩小" :disabled="scale <= 0.05" @click="changeZoom(-0.1)">
          <Minus />
        </ElButton>
        <ElButton text aria-label="恢复整页" title="恢复整页" class="percent" @click="resetView">
          {{ size.w ? Math.round(scale * 100) + '%' : '—' }}
        </ElButton>
        <ElButton text aria-label="放大" :disabled="scale >= 5" @click="changeZoom(0.1)"
          ><Plus
        /></ElButton>
        <ElSelect
          aria-label="缩放方式"
          :teleported="false"
          :model-value="mode === 'manual' && zoom === 1 ? 'actual' : mode"
          @change="setScale"
        >
          <ElOption value="page" label="适合整页" />
          <ElOption value="width" label="适合宽度" />
          <ElOption value="actual" label="原始大小" />
          <ElOption v-if="mode === 'manual' && zoom !== 1" value="manual" label="自定义" disabled />
        </ElSelect>
      </div>
      <ElButton
        v-if="isSupported"
        text
        class="full"
        :aria-label="isFullscreen ? '退出全屏' : '全屏阅读'"
        @click="toggle()"
      >
        <component :is="isFullscreen ? Minimize : Maximize" />
      </ElButton>
    </div>
    <div v-if="selected" class="original-caption">
      原页 {{ current }} / {{ pages.length }} · {{ selected.name }}
    </div>
    <div class="viewport">
      <aside v-if="expanded" ref="rail" aria-label="原页缩略图">
        <ElButton
          v-for="(item, i) in pages"
          :key="item.page_id"
          text
          :aria-current="current === i + 1 ? 'page' : undefined"
          :title="item.name"
          @click="jump(i + 1)"
        >
          <PageThumbnail :id="item.page_id" :book="book" :session="session" />原页 {{ i + 1 }}
        </ElButton>
      </aside>
      <div
        ref="canvas"
        class="paper-area"
        :class="{ pan: canPan }"
        @pointerdown="start"
        @pointermove="move"
      >
        <img
          v-if="selected && images[selected.page_id] && !errors[selected.page_id]"
          :key="selected.page_id"
          :src="images[selected.page_id]"
          :title="selected.name"
          alt="所选教材原页"
          :draggable="false"
          :style="{ width: size.w * scale + 'px', visibility: size.w ? 'visible' : 'hidden' }"
          @load="loaded"
          @error="errors[selected.page_id] = true"
        />
        <p v-else role="status">
          {{ error || (selected && errors[selected.page_id] ? '原页暂不可用。' : '正在读取原页…') }}
          <ElButton v-if="error" @click="loadPages">重新读取</ElButton>
          <ElButton v-else-if="selected && errors[selected.page_id]" @click="retry"
            >重新读取原页</ElButton
          >
        </p>
      </div>
    </div>
  </section>
</template>
<style scoped>
.reader {
  display: flex;
  flex-direction: column;
  min-height: 0;
  border-radius: 10px;
  border: 1px solid var(--color-line);
  background: white;
  overflow: hidden;
  color: var(--el-text-color-regular);
  font-size: 13px;
}
.reader:fullscreen {
  height: 100dvh;
  border-radius: 0;
}
.controls,
.controls > div,
.controls button {
  display: flex;
  align-items: center;
}
.controls {
  padding: 10px 16px;
  display: grid;
  grid-template-columns: 1fr auto auto 1fr;
  gap: 16px;
  border-bottom: 1px solid var(--color-line);
}
.controls > div {
  gap: 6px;
}
.controls strong {
  font-size: 15px;
  color: var(--el-text-color-primary);
}
.controls .el-input {
  width: 48px;
}
.controls :deep(input) {
  text-align: center;
}
.controls .el-select {
  width: 110px;
}
.reader .el-button + .el-button {
  margin-left: 0;
}
aside button :deep(> span) {
  display: grid;
  width: 100%;
  gap: 6px;
}
aside .el-button {
  height: auto;
  display: block;
  padding: 6px;
}
.controls button {
  height: 30px;
  min-width: 30px;
  justify-content: center;
  padding: 0;
}
.controls button.percent {
  width: 48px;
  font-variant-numeric: tabular-nums;
}
button:not(:disabled):hover,
.controls button[aria-pressed='true'] {
  background: #eef4ff;
  color: var(--el-color-primary);
}
button:disabled {
  opacity: 0.38;
  cursor: default;
}
.controls svg {
  width: 17px;
  height: 17px;
}
.full {
  justify-self: end;
}
.zoom {
  padding-left: 16px;
  border-left: 1px solid var(--color-line);
}
.original-caption {
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
  padding: 6px 14px;
  color: var(--el-text-color-secondary);
  font-size: 13px;
}
.viewport {
  display: flex;
  min-height: 0;
  flex: 1;
}
aside {
  width: 146px;
  flex: none;
  overflow: auto;
  padding: 12px;
  background: #fafbfe;
  scrollbar-width: thin;
}
aside button.el-button {
  display: grid;
  gap: 6px;
  width: 100%;
  padding: 6px;
  margin-bottom: 10px;
}
aside button[aria-current='page'] {
  color: var(--el-color-primary);
  background: #edf3ff;
  font-weight: 600;
}
aside button[aria-current='page'] .tile {
  outline: 2px solid var(--el-color-primary);
}
.paper-area {
  overflow: auto;
  display: flex;
  flex: 1;
  background: #eaf0f7;
  min-width: 0;
}
.paper-area img,
.paper-area p {
  margin: auto;
  flex: none;
  max-width: none;
  user-select: none;
}
.paper-area img {
  display: block;
  height: auto;
  box-shadow: 0 2px 10px #2335502e;
}
.pan {
  cursor: grab;
}
.pan:active {
  cursor: grabbing;
}
@media (max-width: 1040px) {
  .controls {
    gap: 6px;
    padding: 8px;
  }
  .zoom {
    padding-left: 6px;
  }
  .controls strong {
    display: none;
  }
}
@media (max-width: 600px) {
  .controls {
    grid-template-columns: 1fr auto 1fr;
  }
  .zoom {
    grid-row: 2;
    grid-column: 1/-1;
    justify-content: center;
    border: 0;
  }
  aside {
    width: 96px;
    padding: 6px;
  }
}
</style>
