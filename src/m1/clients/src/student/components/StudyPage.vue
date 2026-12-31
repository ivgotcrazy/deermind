<script setup lang="ts">
import type { Quote } from '../features/book/studyReference';
import { computed, ref, watch } from 'vue';
import { useElementSize } from '@vueuse/core';
import { ChevronLeft, ChevronRight, List, Minus, Plus, Scan } from '@lucide/vue';
import type { BookTypes } from '../../shared/book/editions';
import { Button } from './ui/button';
import ReadingSelect from './ui/ReadingSelect.vue';
const props = defineProps<{
  image: string;
  tree: BookTypes['ReadingTree'];
  chapters: BookTypes['ChapterSnapshot'][];
  allowReference: boolean;
}>();
const emit = defineEmits<{
  directory: [];
  reference: [value: Quote];
}>();
const page = defineModel<string>({ required: true });
const index = computed(() => props.tree.pages.findIndex((p) => p.page_id === page.value));
const options = computed(() =>
  props.tree.pages.map((p, i) => ({
    value: p.page_id,
    label: '第 ' + (p.printed || i + 1) + ' 页',
  })),
);
const chapter = computed(() =>
  props.chapters.find((c) => c.page_refs.some((r) => r.id === page.value)),
);
const pane = ref<HTMLElement>();
const { width, height } = useElementSize(pane);
const ratio = ref(0.71);
const zoom = ref(100);
const size = computed(
  () => (Math.max(1, Math.min(width.value, height.value * ratio.value)) * zoom.value) / 100,
);
const drawing = ref(false);
const note = ref('');
type Point = { x: number; y: number };
const start = ref<Point>();
const end = ref<Point>();
const highlight = defineModel<number[] | undefined>('highlight');
const selected = computed(() => {
  const [x, y, r, b] = highlight.value ?? [];
  if (x == null || y == null || r == null || b == null) return;
  return { x, y, r, b };
});
type Box = { x: number; y: number; r: number; b: number };
const area = computed(() => {
  const a = start.value,
    z = end.value;
  if (!a || !z) return;
  return {
    x: Math.min(a.x, z.x),
    r: Math.max(a.x, z.x),
    y: Math.min(a.y, z.y),
    b: Math.max(a.y, z.y),
  };
});
function style(box: Box) {
  return {
    left: box.x / 10 + '%',
    top: box.y / 10 + '%',
    width: (box.r - box.x) / 10 + '%',
    height: (box.b - box.y) / 10 + '%',
  };
}
function reset() {
  start.value = end.value = undefined;
  highlight.value = undefined;
  note.value = '';
  drawing.value = false;
}
watch(
  page,
  () => {
    highlight.value = undefined;
    drawing.value = false;
    start.value = end.value = undefined;
    note.value = '';
    zoom.value = 100;
    pane.value?.scrollTo(0, 0);
  },
  { flush: 'sync' },
);
function point(e: PointerEvent) {
  const rect = (e.currentTarget as HTMLElement).getBoundingClientRect();
  const unit = (v: number) => Math.min(1000, Math.max(0, Math.round(1000 * v)));
  return {
    x: unit((e.clientX - rect.left) / rect.width),
    y: unit((e.clientY - rect.top) / rect.height),
  };
}
function begin(e: PointerEvent) {
  if (!drawing.value || !e.isPrimary || e.button !== 0) return;
  (e.currentTarget as HTMLElement).setPointerCapture(e.pointerId);
  start.value = end.value = point(e);
}
function quote(box?: Box) {
  if (!props.allowReference || !chapter.value) return;
  reset();
  const region = box ? [box.x, box.y, box.r, box.b] : undefined;
  highlight.value = region;
  emit('reference', {
    title: options.value[index.value]?.label + (box ? ' · 框选内容' : ''),
    reference: { kind: 'page', tree_id: props.tree.edition_id, page_id: page.value, box: region },
  });
}
function finish(e: PointerEvent) {
  if (!drawing.value || !start.value || !e.isPrimary) return;
  end.value = point(e);
  const box = area.value;
  if (!box || box.r - box.x < 2 || box.b - box.y < 2) {
    start.value = end.value = undefined;
    note.value = '请拖动框选一块区域。';
    return;
  }
  quote(box);
}
function turn(step: number) {
  const next = props.tree.pages[index.value + step];
  if (next) page.value = next.page_id;
}
</script>
<template>
  <div class="page-tools">
    <Button variant="ghost" @click="emit('directory')"><List />目录</Button>
    <b>{{ chapter?.title || '教材' }}</b>
    <Button
      v-if="allowReference && chapter"
      variant="ghost"
      :aria-pressed="drawing"
      @click="drawing ? reset() : (drawing = true)"
      ><Scan />{{ drawing ? '取消框选' : '框选提问' }}</Button
    >
    <Button variant="ghost" aria-label="缩小" :disabled="zoom <= 50" @click="zoom -= 25"
      ><Minus
    /></Button>
    <Button variant="ghost" aria-label="适应整页" @click="zoom = 100">{{ zoom }}%</Button>
    <Button variant="ghost" aria-label="放大" :disabled="zoom >= 250" @click="zoom += 25"
      ><Plus
    /></Button>
  </div>
  <div ref="pane" class="paper-pane">
    <div
      class="paper"
      :class="{ drawing }"
      :style="{ width: size + 'px' }"
      @pointerdown="begin"
      @pointermove="
        (e) => {
          if (start && drawing && e.isPrimary) end = point(e);
        }
      "
      @pointerup="finish"
      @pointercancel="reset"
    >
      <img
        :src="image"
        alt="所选教材原页"
        draggable="false"
        @load="
          (e) => {
            const img = e.target as HTMLImageElement;
            ratio = img.naturalWidth / img.naturalHeight;
          }
        "
      />
      <span v-if="!drawing && selected" :style="style(selected)" />
      <span v-if="area" :style="style(area)" />
    </div>
  </div>
  <div class="page-tools bottom">
    <Button variant="ghost" aria-label="上一页" :disabled="index <= 0" @click="turn(-1)"
      ><ChevronLeft
    /></Button>
    <div class="page-select">
      <ReadingSelect v-model="page" :options="options" aria-label="教材原页" />
    </div>
    <Button
      variant="ghost"
      aria-label="下一页"
      :disabled="index >= options.length - 1"
      @click="turn(1)"
      ><ChevronRight
    /></Button>
    <Button v-if="allowReference && chapter && !drawing" variant="ghost" @click="quote()"
      >引用本页</Button
    ><small role="status">{{
      note ||
      (allowReference
        ? drawing
          ? '拖动框选要提问的内容'
          : chapter
            ? ''
            : '本页不在学习范围内'
        : '暂不可引用')
    }}</small>
  </div>
</template>
<style scoped>
.page-tools {
  display: flex;
  align-items: center;
  gap: 3px;
  padding: 6px 12px;
  min-height: 54px;
  color: #455b7e;
  font-size: 15px;
}
.page-tools b {
  flex: 1;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
  color: #192e50;
  font-size: 15px;
}
.page-tools button {
  padding: 0 8px;
  border: none;
  box-shadow: none;
  min-height: 38px;
}
.page-tools [aria-pressed] {
  color: #315ed8;
  background: #eff4ff;
}
.page-tools [aria-pressed='true'] {
  color: white;
  background: #315ed8;
}
.bottom {
  min-height: 48px;
}
.page-select {
  flex: 0 0 112px;
  min-width: 0;
}
.page-select :deep([role='combobox']) {
  width: 100%;
  border: 0;
  background: white;
  box-shadow: none;
  color: #203b5d;
}
.bottom small {
  min-width: 0;
}
.bottom {
  flex: none;
}
.bottom small {
  margin-left: auto;
  text-align: right;
}
.paper-pane {
  display: flex;
  overflow: auto;
  flex: 1;
  min-height: 0;
  background: #eef3fa;
  padding: 14px;
  overscroll-behavior: contain;
}
.paper {
  flex: none;
  position: relative;
  align-self: flex-start;
  margin: auto;
  user-select: none;
  box-shadow: 0 3px 14px #153a7214;
}
.paper img {
  display: block;
  width: 100%;
  pointer-events: none;
}
.drawing {
  touch-action: none;
  cursor: crosshair;
}
.paper span {
  position: absolute;
  padding: 0;
  border: 0;
  border-radius: 4px;
}
.paper span {
  background: #315ed810;
  outline: 2px solid #527df4;
}
@container textbook (max-width:540px) {
  .page-tools {
    padding: 5px;
  }
  .page-tools button {
    padding: 0 5px;
    gap: 3px;
  }
  .page-tools b {
    font-size: 14px;
  }
  .bottom small {
    font-size: 12px;
  }
}
</style>
