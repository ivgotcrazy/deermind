<script setup lang="ts">
// 学生端与核验预览共用可见题卡。答案按本次出示顺序保存，笔迹坐标随底图缩放。
import { type Component, computed, ref, watch } from 'vue';
import type { components } from '../../../contracts/generated/http/schema';
import BankText from './QuestionText.vue';
type Card = components['schemas']['QuestionCard'];
type Picture = components['schemas']['CardPicture'];
const props = defineProps<{
  card: Card;
  button: Component;
  field: Component;
  busy?: boolean;
  readonly?: boolean;
  submitted?: string;
  responseOnly?: boolean;
  preview?: boolean;
}>();
const emit = defineEmits<{ submit: [] }>();
const answer = defineModel<string>('answer', { default: '' });
const failed = ref(false);
const zoom = ref('');
const texts = ref<string[]>([]);
const lines = ref<string[][]>([]);
const drawing = ref(-1);
const notice = ref('');
const pictures = (pics: Picture[] | undefined) => pics?.filter((p) => p.usage !== 'canvas') ?? [];
const base = (n: number) =>
  props.card.questions[n]?.pictures?.find((p) => p.usage === 'canvas')?.jpeg;
const src = (pic: string) => 'data:image/jpeg;base64,' + pic;
function lost(pic: Picture) {
  if (pic.usage !== 'optional') failed.value = true;
}
function reset() {
  failed.value = false;
  notice.value = '';
  zoom.value = '';
  texts.value = props.card.questions.map(() => '');
  lines.value = props.card.questions.map(() => []);
  const saved = props.submitted ?? answer.value;
  if (!saved) return;
  const pieces = saved.split('\n【作图】');
  for (const [i] of props.card.questions.entries()) {
    const body = pieces[0] ?? '';
    texts.value[i] =
      props.card.questions.length === 1
        ? body
        : (body
            .split('【第' + (i + 1) + '问】')[1]
            ?.split('【第')[0]
            ?.trim() ?? '');
  }
  for (const entry of pieces.slice(1)) {
    const [num, ...rest] = entry.split(':');
    if (num && lines.value[Number(num) - 1])
      lines.value[Number(num) - 1] = rest
        .join(':')
        .split(';')
        .filter((s) => /^[0-9, ]+$/.test(s));
  }
}
watch(() => [props.card, props.submitted], reset, { immediate: true });
function update() {
  notice.value = '';
  let body = texts.value
    .map((s, n) => (texts.value.length > 1 ? '【第' + (n + 1) + '问】' : '') + s.trim())
    .join('\n');
  lines.value.forEach((strokes, n) => {
    if (strokes.length) body += '\n【作图】' + (n + 1) + ':' + strokes.join(';');
  });
  answer.value = body;
}
function pen(e: PointerEvent, n: number, start = false) {
  if (props.readonly || failed.value || props.busy || !e.isPrimary) return;
  const el = e.currentTarget as SVGSVGElement;
  if (start) {
    el.setPointerCapture(e.pointerId);
    drawing.value = n;
    lines.value[n]!.push('');
  }
  if (drawing.value !== n || !el.hasPointerCapture(e.pointerId)) return;
  const r = el.getBoundingClientRect();
  const strokes = lines.value[n]!;
  const last = strokes.at(-1) ?? '';
  const x = Math.min(999, Math.max(0, Math.round(((e.clientX - r.left) / r.width) * 999)));
  const y = Math.min(999, Math.max(0, Math.round(((e.clientY - r.top) / r.height) * 999)));
  const [a, b] = (last.split(' ').at(-1) ?? '').split(',').map(Number);
  if (last && Math.hypot(x - a!, y - b!) < 12) return;
  strokes[strokes.length - 1] = last + (last ? ' ' : '') + x + ',' + y;
  update();
}
function submit() {
  if (failed.value || props.busy) return;
  const n = props.card.questions.findIndex(
    (q, k) => !texts.value[k]?.trim() || (q.draw && !lines.value[k]?.some((s) => s.includes(' '))),
  );
  if (n !== -1) {
    notice.value =
      '请完成第 ' + (n + 1) + ' 问的' + (props.card.questions[n]?.draw ? '画图和文字作答' : '作答');
    return;
  }
  update();
  if (answer.value.length > 4096) {
    notice.value = '作答较长，请精简文字或笔迹。';
    return;
  }
  if (props.preview) {
    notice.value = '模拟提交完成，不保存或判分。';
    return;
  }
  emit('submit');
}
const editable = computed(() => !props.readonly && !failed.value);
</script>
<template>
  <section class="delivery">
    <div v-if="failed" class="failure" role="alert">
      必要配图加载失败，暂不能作答。<component
        :is="button"
        :type="preview ? undefined : 'button'"
        @click="failed = false"
        >重新加载</component
      >
    </div>
    <template v-else>
      <div v-if="!responseOnly && (card.stem || card.pictures?.length)" class="common">
        <BankText :text="card.stem" />
        <component
          :is="button"
          v-for="(pic, k) in pictures(card.pictures)"
          :key="k"
          :type="preview ? undefined : 'button'"
          class="picture"
          aria-label="放大配图"
          @click="zoom = pic.jpeg"
        >
          <img
            :src="src(pic.jpeg)"
            alt="题目配图"
            @error="
              lost(pic);
              ($event.target as HTMLImageElement).hidden = true;
            "
          />
        </component>
      </div>
      <section v-for="(q, n) in card.questions" :key="q.key" class="segment">
        <BankText
          v-if="!responseOnly && q.prompt"
          :text="(card.questions.length > 1 ? '（' + (n + 1) + '）' : '') + q.prompt"
        />
        <component
          :is="button"
          v-for="(pic, k) in responseOnly ? [] : pictures(q.pictures)"
          :key="k"
          :type="preview ? undefined : 'button'"
          class="picture"
          aria-label="放大本问配图"
          @click="zoom = pic.jpeg"
        >
          <img
            :src="src(pic.jpeg)"
            alt="小问配图"
            @error="
              lost(pic);
              ($event.target as HTMLImageElement).hidden = true;
            "
          />
        </component>
        <template v-if="q.draw && (editable || lines[n]?.length || base(n))"
          ><div v-if="editable" class="controls">
            <span>在下方画图</span
            ><component
              :is="button"
              :type="preview ? undefined : 'button'"
              @click="
                lines[n]?.pop();
                update();
              "
            >
              撤销</component
            ><component
              :is="button"
              :type="preview ? undefined : 'button'"
              @click="
                lines[n] = [];
                update();
              "
            >
              清除笔迹
            </component>
          </div>
          <div class="paper" :class="{ blank: !base(n) }">
            <img v-if="base(n)" :src="src(base(n)!)" alt="作答底图" @error="failed = true" />
            <svg
              viewBox="0 0 999 999"
              preserveAspectRatio="none"
              :class="{ ink: editable }"
              @pointerdown="pen($event, n, true)"
              @pointermove="pen($event, n)"
              @lostpointercapture="drawing = -1"
            >
              <polyline
                v-for="(points, j) in lines[n]"
                :key="j"
                :points="points"
                fill="none"
                stroke="#087360"
                stroke-linecap="round"
                stroke-width="3"
                vector-effect="non-scaling-stroke"
              />
            </svg></div
        ></template>
        <component
          :is="field"
          v-if="editable"
          v-model="texts[n]"
          :type="preview ? 'textarea' : undefined"
          rows="2"
          :aria-label="'第 ' + (n + 1) + ' 问作答'"
          :placeholder="q.draw ? '写出算式和结果' : '写下你的回答'"
          :disabled="busy"
          @update:model-value="update"
        />
        <p v-else-if="submitted" class="feedback">
          <span v-if="responseOnly && card.questions.length > 1">第 {{ n + 1 }} 问 · </span
          >{{ texts[n] }}
        </p>
      </section>
      <div v-if="editable" class="controls">
        <span role="status">{{ notice || (preview ? '仅供预览，不计入评价' : '') }}</span><component
          :is="button"
          class="send"
          :disabled="busy"
          :type="preview ? undefined : 'button'"
          @click="submit"
        >
          {{ preview ? '模拟提交' : '提交作答' }}
        </component>
      </div>
    </template>
    <div
      v-if="zoom"
      class="zoom"
      role="dialog"
      aria-label="放大配图"
      @click="zoom = ''"
      @keydown.esc="zoom = ''"
    >
      <component :is="button" :type="preview ? undefined : 'button'" @click="zoom = ''"
        >关闭</component
      ><img :src="src(zoom)" alt="放大配图" />
    </div>
  </section>
</template>
<style scoped>
.delivery {
  display: grid;
  gap: 15px;
  color: #183d3b;
  overflow-wrap: anywhere;
  font-size: 16px;
  line-height: 1.8;
  min-width: 0;
}
.delivery button {
  border: 0;
  height: auto;
  margin-inline-start: 0;
  background: none;
  font: inherit;
  color: #2458bd;
  cursor: pointer;
  padding: 0;
}
.common,
.controls {
  display: flex;
  align-items: center;
  justify-content: space-between;
  flex-wrap: wrap;
  gap: 12px;
}
.common > *:first-child {
  flex: 1 1 210px;
}
.segment {
  display: grid;
  gap: 12px;
  min-width: 0;
}
.segment + .segment,
.common + .segment {
  border-top: 1px solid #dbe7e2;
  padding-top: 14px;
}
.picture img {
  display: block;
  max-width: min(100%, 300px);
  max-height: 190px;
  cursor: zoom-in;
}
.picture {
  max-width: 100%;
  margin: auto;
  min-width: 0;
}
.controls {
  font-size: 13px;
  color: #566c68;
}
.controls span {
  margin-right: auto;
}
.delivery .send {
  background: #20674f;
  border-radius: 7px;
  padding: 7px 15px;
  color: white;
}
.paper {
  position: relative;
  width: 100%;
  max-width: 560px;
  margin: auto;
  outline: 1px solid #cbddd6;
  border-radius: 6px;
}
.paper.blank {
  aspect-ratio: 3/1;
}
.paper img {
  width: 100%;
  display: block;
}
.paper svg {
  position: absolute;
  inset: 0;
  width: 100%;
  height: 100%;
}
.ink {
  touch-action: none;
  cursor: crosshair;
}
textarea {
  width: 100%;
  box-sizing: border-box;
  border: 1px solid #cbddd6;
  border-radius: 7px;
  padding: 10px;
  background: white;
  font: inherit;
  line-height: 1.5;
  resize: vertical;
}
.zoom {
  position: fixed;
  inset: 0;
  background: #152134b8;
  display: grid;
  place-items: center;
  z-index: 4500;
}
.zoom img {
  max-width: 95%;
  max-height: 82vh;
  width: min(800px, 95vw);
  object-fit: contain;
}
.zoom button {
  position: absolute;
  top: 10px;
  right: 20px;
  color: white;
}
.failure {
  color: #a34818;
}
.feedback {
  white-space: pre-wrap;
  background: #eef7f4;
  padding: 10px;
}
</style>
