<script setup lang="ts">
// 千分坐标以校正朝向后的可见图片为准。不要把页面偏移或留白算进选区。
import { computed, ref } from 'vue';
import { Button } from '../../components/ui/button';

const props = defineProps<{ src: string; selecting: boolean; busy: boolean; initial?: number[] }>();
const emit = defineEmits<{ crop: [box: number[]]; cancel: [] }>();
const panel = ref<HTMLElement>();
const start = ref<[number, number]>();
const box = ref<number[]>(props.initial ?? []);
function coordinate(value: number) {
  return Math.min(1000, Math.max(0, Math.round(value)));
}
function point(e: PointerEvent): [number, number] {
  const rect = panel.value!.getBoundingClientRect();
  return [
    coordinate(((e.clientX - rect.left) * 1000) / rect.width),
    coordinate(((e.clientY - rect.top) * 1000) / rect.height),
  ];
}
function begin(e: PointerEvent) {
  if (!props.selecting || props.busy || !e.isPrimary || e.button !== 0) return;
  panel.value?.focus({ preventScroll: true });
  panel.value?.setPointerCapture(e.pointerId);
  start.value = point(e);
  box.value = [];
}
function move(e: PointerEvent) {
  if (!start.value || !panel.value?.hasPointerCapture(e.pointerId)) return;
  const [x, y] = start.value,
    [r, b] = point(e);
  box.value = [Math.min(x, r), Math.min(y, b), Math.max(x, r), Math.max(y, b)];
}
function adjust(e: KeyboardEvent) {
  if (!props.selecting || props.busy) return;
  const x = e.key === 'ArrowLeft' ? -10 : e.key === 'ArrowRight' ? 10 : 0;
  const y = e.key === 'ArrowUp' ? -10 : e.key === 'ArrowDown' ? 10 : 0;
  if (!x && !y) return;
  e.preventDefault();
  const [l = 250, t = 250, r = 750, b = 750] = box.value;
  box.value = e.shiftKey
    ? [l, t, Math.max(l + 1, coordinate(r + x)), Math.max(t + 1, coordinate(b + y))]
    : [coordinate(l + x), coordinate(t + y), coordinate(r + x), coordinate(b + y)];
}
const selection = computed(() => {
  const [l = 0, t = 0, r = 0, b = 0] = box.value;
  if (r > l && b > t)
    return {
      left: l / 10 + '%',
      top: t / 10 + '%',
      width: (r - l) / 10 + '%',
      height: (b - t) / 10 + '%',
    };
  return undefined;
});
</script>
<template>
  <div
    ref="panel"
    class="picture"
    :class="{ selecting }"
    :tabindex="selecting ? 0 : undefined"
    @pointerdown="begin"
    @pointermove="move"
    @pointerup="move"
    @lostpointercapture="start = undefined"
    @keydown="adjust"
  >
    <img :src="src" alt="待核对的照片" draggable="false" />
    <span v-if="selecting && selection" :style="selection"></span>
  </div>
  <div v-if="selecting" class="actions">
    <p>拖动框选一道完整的题。也可以用方向键移动，按住 Shift 调整大小。</p>
    <Button variant="outline" :disabled="busy" @click="emit('cancel')">取消框选</Button>
    <Button :disabled="busy || !selection || !!start" @click="emit('crop', box)">重新识别</Button>
  </div>
</template>
<style scoped>
.picture {
  position: relative;
  overflow: hidden;
  border-radius: 8px;
  box-shadow: 0 2px 10px #22416a18;
  background: white;
}
.picture img {
  display: block;
  width: 100%;
  image-orientation: from-image;
}
.selecting {
  cursor: crosshair;
  touch-action: none;
  user-select: none;
}
.selecting span {
  position: absolute;
  pointer-events: none;
  border: 2px solid #2862e4;
  background: #285ce916;
  box-shadow: 0 0 0 9999px #11294c50;
}
.actions {
  position: sticky;
  bottom: 0;
  background: #f2f6ff;
  display: flex;
  flex-wrap: wrap;
  justify-content: flex-end;
  padding: 12px 0 8px;
  gap: 8px;
}
.actions p {
  width: 100%;
  font-size: 14px;
  color: #526987;
}
</style>
