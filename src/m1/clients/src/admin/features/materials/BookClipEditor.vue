<script setup lang="ts">
// 选区用原页千分坐标保存。拖动仅预览，释放指针后再更新编辑中的节点。
import { computed, ref, watch } from 'vue';
import { ElButton, ElSelect, ElOption } from 'element-plus';
import type { BookSession, Edition } from '../../../shared/book/editions';
import { useBookPageImages } from './bookPageImages';
import ClipLegend from './ClipLegend.vue';
import ClipReference from './ClipReference.vue';
import type { PageClip } from './bookOutline';

const props = defineProps<{
  edition: Edition;
  session: BookSession;
  pages: string[];
  reference?: PageClip;
}>();
const clip = defineModel<PageClip>();
type Box = PageClip['box'];
type Point = [number, number];
const handles = {
  nw: '左上角',
  n: '上边',
  ne: '右上角',
  e: '右边',
  se: '右下角',
  s: '下边',
  sw: '左下角',
  w: '左边',
} as const;
type Mode = keyof typeof handles | 'move' | 'draw';
const active = defineModel<boolean>('adjust', { default: false });
const redraw = ref(false),
  page = ref(''),
  sheet = ref<HTMLDivElement>();
const pointer = ref<{ id: number; mode: Mode; from: Point; box: Box }>();
const preview = ref<Box>(),
  keyboardStart = ref<Point>(),
  cursor = ref<Point>([500, 500]);
const choices = computed(() => props.edition.pages.filter((p) => props.pages.includes(p.page_id)));
const referenceBox = computed(() =>
  props.reference?.page_id === page.value ? props.reference.box : undefined,
);
const saved = computed(() => (clip.value?.page_id === page.value ? clip.value.box : undefined));
const drawing = computed(() => redraw.value || !saved.value);
const box = computed(() => preview.value ?? saved.value);
const ids = computed(() => (active.value && page.value ? [page.value] : []));
const { images, errors } = useBookPageImages(
  ids,
  () => props.edition.textbook_id,
  () => props.session,
);

watch(
  () => props.pages,
  (ids) => {
    if (clip.value && !ids.includes(clip.value.page_id)) clip.value = undefined;
    if (!ids.includes(page.value)) page.value = clip.value?.page_id ?? ids[0] ?? '';
  },
  { immediate: true, deep: true },
);
watch([page, active], cancel);
function cancel() {
  pointer.value = undefined;
  preview.value = undefined;
  keyboardStart.value = undefined;
  redraw.value = false;
}
function toggleRedraw() {
  const next = !redraw.value;
  cancel();
  redraw.value = next;
}
function bound(n: number, min = 0, max = 1000) {
  return Math.max(min, Math.min(max, n));
}
function translate(initial: Box, mode: Mode, dx: number, dy: number): Box {
  const [l, t, r, b] = initial;
  if (mode === 'move') {
    const x = bound(dx, -l, 1000 - r),
      y = bound(dy, -t, 1000 - b);
    return [l + x, t + y, r + x, b + y];
  }
  if (mode === 'draw')
    return [Math.min(l, l + dx), Math.min(t, t + dy), Math.max(l, l + dx), Math.max(t, t + dy)];
  return [
    mode.includes('w') ? bound(l + dx, 0, r - 1) : l,
    mode.includes('n') ? bound(t + dy, 0, b - 1) : t,
    mode.includes('e') ? bound(r + dx, l + 1) : r,
    mode.includes('s') ? bound(b + dy, t + 1) : b,
  ];
}
function point(e: PointerEvent): Point {
  const r = sheet.value!.getBoundingClientRect();
  return [
    bound(Math.round(((e.clientX - r.left) / r.width) * 1000)),
    bound(Math.round(((e.clientY - r.top) / r.height) * 1000)),
  ];
}
function begin(e: PointerEvent) {
  if (e.button !== 0 || pointer.value) return;
  const target = (e.target as HTMLElement).closest<HTMLElement>('[data-mode]');
  const mode = drawing.value ? 'draw' : (target?.dataset.mode as Mode | undefined);
  if (!mode) return;
  const from = point(e);
  const initial: Box = mode === 'draw' ? [...from, ...from] : saved.value!;
  keyboardStart.value = undefined;
  pointer.value = { id: e.pointerId, mode, from, box: initial };
  preview.value = initial;
  sheet.value!.setPointerCapture(e.pointerId);
  e.preventDefault();
}
function move(e: PointerEvent) {
  const drag = pointer.value;
  if (!drag || drag.id !== e.pointerId) return;
  const [x, y] = point(e);
  preview.value = translate(drag.box, drag.mode, x - drag.from[0], y - drag.from[1]);
}
function accept(b: Box) {
  if (b[2] > b[0] && b[3] > b[1]) clip.value = { page_id: page.value, box: b };
  cancel();
}
function finish(e: PointerEvent) {
  if (pointer.value?.id !== e.pointerId) return;
  move(e);
  accept(preview.value!);
}
function keyboard(e: KeyboardEvent) {
  if (e.key === 'Escape' && (pointer.value || redraw.value || keyboardStart.value)) {
    e.preventDefault();
    e.stopPropagation();
    cancel();
    return;
  }
  const step = e.shiftKey ? 1 : 10;
  const offsets: Record<string, Point> = {
    ArrowLeft: [-step, 0],
    ArrowRight: [step, 0],
    ArrowUp: [0, -step],
    ArrowDown: [0, step],
  };
  const delta = offsets[e.key];
  if (delta) {
    e.preventDefault();
    if (!drawing.value && saved.value) {
      const mode = ((e.target as HTMLElement).dataset.mode as Mode) || 'move';
      accept(translate(saved.value, mode, ...delta));
    } else {
      cursor.value = [bound(cursor.value[0] + delta[0]), bound(cursor.value[1] + delta[1])];
      const a = keyboardStart.value;
      if (a)
        preview.value = translate(
          [...a, ...a],
          'draw',
          cursor.value[0] - a[0],
          cursor.value[1] - a[1],
        );
    }
  } else if (drawing.value && ['Enter', ' '].includes(e.key)) {
    e.preventDefault();
    if (keyboardStart.value && preview.value) accept(preview.value);
    else keyboardStart.value = [...cursor.value];
  }
}
</script>
<template>
  <div class="clip-editor">
    <div class="clip-tools">
      <ElButton :disabled="!pages.length" @click="active = !active">{{
        active ? '收起原页' : clip ? '调整原图选区' : '标记原图选区'
      }}</ElButton>
      <ElButton v-if="active && saved" link type="primary" @click="toggleRedraw">{{
        redraw ? '取消重画' : '重新框选'
      }}</ElButton>
      <ElButton
        v-if="clip"
        link
        @click="
          cancel();
          clip = undefined;
        "
        >清除选区</ElButton
      >
    </div>
    <template v-if="active">
      <ElSelect v-if="choices.length > 1" v-model="page" aria-label="框选原页"
        ><ElOption
          v-for="p in choices"
          :key="p.page_id"
          :value="p.page_id"
          :label="p.printed ? '第 ' + p.printed + ' 页' : p.name"
      /></ElSelect>
      <ClipLegend v-if="referenceBox" :has-clip="!!box" editing />
      <p role="status">
        {{
          drawing
            ? '拖动绘制新选区。键盘可用方向键定位，回车确定两个对角。'
            : '拖动边或角调整范围，拖动框内移动。键盘可用方向键微调。'
        }}
      </p>
      <div
        v-if="images[page]"
        ref="sheet"
        class="sheet"
        :class="{ drawing }"
        role="group"
        tabindex="0"
        aria-label="原图选区编辑器"
        @pointerdown="begin"
        @pointermove="move"
        @pointerup="finish"
        @pointercancel="cancel"
        @lostpointercapture="pointer && cancel()"
        @keydown="keyboard"
      >
        <img :src="images[page]" alt="框选用教材原页" draggable="false" />
        <ClipReference v-if="referenceBox" :box="referenceBox" />
        <div
          v-if="box"
          class="box"
          data-mode="move"
          :style="{
            left: box[0] / 10 + '%',
            top: box[1] / 10 + '%',
            width: (box[2] - box[0]) / 10 + '%',
            height: (box[3] - box[1]) / 10 + '%',
          }"
        >
          <template v-if="!drawing">
            <ElButton
              v-for="(label, mode) in handles"
              :key="mode"
              class="handle"
              :data-mode="mode"
              :aria-label="'调整' + label"
              :style="{
                left: mode.includes('w') ? '0' : mode.includes('e') ? '100%' : '50%',
                top: mode.includes('n') ? '0' : mode.includes('s') ? '100%' : '50%',
                cursor: mode + '-resize',
              }"
            />
          </template>
        </div>
        <span
          v-if="drawing"
          class="cursor-point"
          :style="{ left: cursor[0] / 10 + '%', top: cursor[1] / 10 + '%' }"
        ></span>
      </div>
      <p v-else>{{ errors[page] ? '原图暂时无法读取。' : '正在读取原页…' }}</p>
    </template>
  </div>
</template>
<style scoped>
.clip-editor {
  width: 100%;
}
.clip-tools {
  display: flex;
  align-items: center;
  flex-wrap: wrap;
  gap: 8px;
}
.clip-tools .el-button {
  margin: 0;
}
.clip-editor p {
  margin: 8px 0;
  color: var(--el-text-color-secondary);
  font-size: 13px;
  line-height: 1.5;
}
.sheet {
  position: relative;
  touch-action: none;
  user-select: none;
}
.sheet img {
  display: block;
  width: 100%;
}
.box {
  position: absolute;
  outline: 2px solid var(--el-color-primary);
  background: color-mix(in srgb, var(--el-color-primary) 10%, transparent);
  cursor: move;
}
.drawing,
.drawing .box {
  cursor: crosshair;
}
.box .handle {
  position: absolute;
  transform: translate(-50%, -50%);
  width: var(--admin-hit, 32px);
  height: var(--admin-hit, 32px);
  background: transparent;
  border: 0;
  margin: 0;
  padding: 0;
  display: grid;
  place-items: center;
}
.handle::after,
.cursor-point {
  content: '';
  width: 8px;
  height: 8px;
  box-sizing: border-box;
  background: white;
  border: 2px solid var(--el-color-primary);
  border-radius: 2px;
}
.handle[data-mode='n'],
.handle[data-mode='s'] {
  width: max(12px, calc(100% - var(--admin-hit, 32px)));
}
.handle[data-mode='e'],
.handle[data-mode='w'] {
  height: max(12px, calc(100% - var(--admin-hit, 32px)));
}
.handle:focus-visible {
  outline: 2px solid var(--el-color-primary);
}
.cursor-point {
  display: none;
  position: absolute;
  pointer-events: none;
  transform: translate(-50%, -50%);
}
.sheet:focus-visible .cursor-point {
  display: block;
}
</style>
