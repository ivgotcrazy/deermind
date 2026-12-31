<script setup lang="ts">
// 学生端与核验预览共用可见题卡。答案按本次出示顺序保存，笔迹坐标随底图缩放。
import { type Component, computed, nextTick, ref, watch } from 'vue';
import type { components } from '../../../contracts/generated/http/schema';
import QuestionPrompt from './QuestionPrompt.vue';
import BankText from './QuestionText.vue';
import ChoiceResponse from './ChoiceResponse.vue';
import BlankPrompt from './BlankPrompt.vue';
import { ArrowRight } from '@lucide/vue';
import {
  answerCapacity,
  missingResponses,
  responseLabel,
  type Part,
  type Value,
} from './questionResponses';
type Result = NonNullable<
  NonNullable<
    components['schemas']['StudentQuestionPart']['submitted_answers']
  >[number]['unit_results']
>[number];
const verdicts = { correct: '正确', incorrect: '有误', unknown: '待确认', unanswered: '未作答' };
function verdictLabel(result: Result) {
  if (!result.missing_keys?.length || result.status === 'unanswered')
    return verdicts[result.status];
  const label = result.status === 'correct' ? '已答部分正确' : verdicts[result.status];
  return label + ' · 还有 ' + result.missing_keys.length + ' 项未答';
}
type Card = components['schemas']['QuestionCard'];
type Picture = components['schemas']['CardPicture'];
const props = defineProps<{
  card: Card;
  button: Component;
  field: Component;
  input?: Component;
  quizTitle?: string;
  final?: boolean;
  quizLabel?: string;
  results?: Result[];
  busy?: boolean;
  readonly?: boolean;
  original?: boolean;
  submitted?: Part[];
  responseOnly?: boolean;
  preview?: boolean;
}>();
const emit = defineEmits<{ submit: [] }>();
const answer = defineModel<Part[]>('answer', { default: () => [] });
const failed = ref(false);
const zoom = ref('');
const parts = ref<Part[]>([]);
const lines = ref<string[][]>([]);
const drawing = ref(-1);
const notice = ref('');
const delivery = ref<HTMLElement>();
const confirming = ref(false);
const multiple = computed(() => props.card.questions.length > 1);
const missing = computed(() => missingResponses(parts.value));
const total = computed(() => parts.value.reduce((n, p) => n + p.responses.length, 0));
const count = computed(() => total.value - missing.value.length);
const capacity = computed(() => answerCapacity(props.card.questions, parts.value));
const overLimit = computed(() => capacity.value.bytes < 0 || capacity.value.characters < 0);
const missingLabels = computed(() =>
  missing.value.map((m) => {
    const i = props.card.questions.findIndex((q) => q.key === m.unit_key);
    const items = props.card.questions[i]!.responses;
    const r = items.find((r) => r.key === m.response_key)!;
    const label = items.length === 1 ? '' : responseLabel(items, r);
    return (
      (multiple.value ? '第 ' + (i + 1) + ' 问' : '本题') + (label ? '的' + label : '') + '还没作答'
    );
  }),
);
const photoIds = computed(() => [...new Set(parts.value.flatMap((p) => p.image_ids ?? []))]);
function otherPhotos(index: number) {
  const current = parts.value[index]?.image_ids ?? [];
  return photoIds.value.filter((id) => !current.includes(id));
}
const compactTools = computed(
  () =>
    !props.quizTitle &&
    !props.preview &&
    !props.readonly &&
    !multiple.value &&
    ['choice', 'judge'].includes(props.card.question_type),
);
function written(index: number) {
  return props.card.questions[index]!.responses.filter(
    (r) => r.kind === 'free' || r.kind === 'blank',
  );
}
function photoProps(index: number) {
  const q = props.card.questions[index]!;
  return {
    index,
    unit: q.key,
    items: written(index),
    targets: parts.value[index]?.image_targets ?? {},
    range: (id: string, keys: string[]) => setRange(index, id, keys),
    selected: parts.value[index]?.image_ids ?? [],
    others: otherPhotos(index),
    change: (ids: string[]) => choosePhotos(index, ids),
  };
}
function choosePhotos(index: number, ids: string[]) {
  const part = parts.value[index]!;
  part.image_ids = ids;
  const allowed = written(index).map((r) => r.key);
  if (allowed.length < part.responses.length) {
    part.image_targets ??= {};
    for (const id of ids) part.image_targets[id] ??= allowed;
  }
  part.image_targets = Object.fromEntries(
    Object.entries(part.image_targets ?? {}).filter(([id]) => ids.includes(id)),
  );
  update();
}
function setRange(index: number, id: string, keys: string[]) {
  const part = parts.value[index]!;
  const targets = part.image_targets ?? {};
  if (keys.length && keys.length < part.responses.length) targets[id] = keys;
  else if (written(index).length < part.responses.length)
    targets[id] = written(index).map((r) => r.key);
  else delete targets[id];
  part.image_targets = targets;
  update();
}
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
  confirming.value = false;
  zoom.value = '';
  lines.value = props.card.questions.map(() => []);
  const saved = props.submitted ?? answer.value;
  parts.value = props.card.questions.map((q, n) => {
    const old = saved?.find((p) => p.unit_key === q.key);
    const responses = q.responses.map((r) => {
      const value = old?.responses.find((a) => a.key === r.key)?.value ?? null;
      if (Array.isArray(value))
        for (const b of value) {
          if (typeof b !== 'string' && b.type === 'ink')
            lines.value[n]!.push(...b.strokes.map((s) => s.map((p) => p.join(',')).join(' ')));
        }
      return { key: r.key, value };
    });
    return {
      unit_key: q.key,
      responses,
      image_ids: [...(old?.image_ids ?? [])],
      image_targets: { ...old?.image_targets },
    };
  });
}
watch(() => [props.card, props.submitted], reset, { immediate: true });
function update() {
  notice.value = '';
  confirming.value = false;
  // 冻结提交快照，失败重试时不可跟着下一次输入改变。
  answer.value = parts.value.map((p) => ({
    ...p,
    responses: p.responses.map((r) => ({ ...r })),
    image_targets: { ...p.image_targets },
  }));
}
function valueAt(n: number, key: string) {
  return parts.value[n]?.responses.find((r) => r.key === key)?.value ?? null;
}
function change(n: number, key: string, value: Value) {
  const entry = parts.value[n]?.responses.find((r) => r.key === key);
  if (!entry) return;
  entry.value = typeof value === 'string' && !value.trim() ? null : value;
  update();
}
function freeText(n: number, key: string) {
  const value = valueAt(n, key);
  if (!Array.isArray(value)) return '';
  return value.map((b) => (typeof b === 'string' || b.type === 'ink' ? '' : b.value)).join('');
}
function write(n: number, key: string, text: string) {
  const q = props.card.questions[n]!;
  const blocks: (components['schemas']['AnswerText'] | components['schemas']['AnswerInk'])[] = [];
  if (text.trim()) blocks.push({ type: 'text', value: text });
  if (q.draw && key === q.responses.find((r) => r.kind === 'free')?.key) {
    const strokes = (lines.value[n] ?? [])
      .filter((l) => l.includes(' '))
      .map((l) => l.split(' ').map((pt) => pt.split(',').map(Number)));
    if (strokes.length)
      blocks.push({
        type: 'ink',
        picture_index: Math.max(0, q.pictures?.findIndex((p) => p.usage === 'canvas') ?? 0),
        strokes,
      });
  }
  change(n, key, blocks.length ? blocks : null);
}
function saveDrawing(n: number) {
  const free = props.card.questions[n]?.responses.find((r) => r.kind === 'free');
  if (free) write(n, free.key, freeText(n, free.key));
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
  saveDrawing(n);
}
async function returnToAnswer() {
  confirming.value = false;
  const first = missing.value[0];
  if (!first) return;
  await nextTick();
  const n = parts.value.findIndex((p) => p.unit_key === first.unit_key);
  const segment = delivery.value?.querySelectorAll<HTMLElement>('.segment')[n];
  const area = segment?.querySelector<HTMLElement>('[data-response="' + first.response_key + '"]');
  const field = area?.matches('input,textarea,button')
    ? area
    : area?.querySelector<HTMLElement>('input,textarea,button');
  (field ?? segment)?.scrollIntoView({ block: 'center' });
  field?.focus({ preventScroll: true });
}
function submit(confirmed = false) {
  if (failed.value || props.busy || props.readonly || overLimit.value || !count.value) return;
  if (missing.value.length && !confirmed) {
    confirming.value = true;
    return;
  }
  update();
  if (props.preview) {
    notice.value = '模拟提交完成，不保存或判分。';
    return;
  }
  emit('submit');
}
const editable = computed(() => !props.readonly && !failed.value);
</script>
<template>
  <section ref="delivery" class="delivery" :class="{ quiz: !!quizTitle }">
    <div v-if="failed" class="failure" role="alert">
      必要配图加载失败，暂不能作答。<component
        :is="button"
        :type="preview ? undefined : 'button'"
        @click="failed = false"
        >重新加载</component
      >
    </div>
    <template v-else>
      <div v-if="!responseOnly && (quizTitle || card.stem || card.pictures?.length)" class="common">
        <div v-if="quizTitle" class="situation">
          <small>{{ quizLabel }}</small>
          <h3>{{ quizTitle }}</h3>
        </div>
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
      <div class="response-pane">
        <header v-if="quizTitle">
          <strong>{{ submitted ? '本题原答' : '我的作答' }}</strong><span
            >已填写 {{ count }} / {{ total }} 项</span
          >
        </header>
        <section v-for="(q, n) in card.questions" :key="q.key" class="segment">
          <div v-if="multiple || (!responseOnly && q.prompt)" class="ask">
            <span v-if="multiple" class="ordinal" :aria-label="'第 ' + (n + 1) + ' 问'">{{
              n + 1
            }}</span>
            <BlankPrompt
              v-if="q.responses.some((r) => r.kind === 'blank')"
              :question="q"
              :part="parts[n]!"
              :input="input ?? field"
              :readonly="!!readonly"
              :original="original"
              :disabled="!!busy"
              @change="(key, value) => change(n, key, value)"
            />
            <QuestionPrompt v-else-if="!responseOnly && q.prompt" :text="q.prompt" />
          </div>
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
              <span>在下方画图。需要多种颜色时，可在纸上画好后拍照上传。</span
              ><component
                :is="button"
                :type="preview ? undefined : 'button'"
                @click="
                  lines[n]?.pop();
                  saveDrawing(n);
                "
              >
                撤销</component
              ><component
                :is="button"
                :type="preview ? undefined : 'button'"
                @click="
                  lines[n] = [];
                  saveDrawing(n);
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
          <template v-for="r in q.responses" :key="r.key">
            <div v-if="r.kind === 'free'" class="written" :data-response="r.key">
              <small v-if="r.label || q.responses.length > 1">{{
                responseLabel(q.responses, r)
              }}</small>
              <component
                :is="field"
                v-if="editable"
                :model-value="freeText(n, r.key)"
                :type="preview ? 'textarea' : undefined"
                :rows="2"
                :aria-label="'第 ' + (n + 1) + ' 问' + (r.label ? ' · ' + r.label : '作答')"
                :placeholder="
                  q.draw
                    ? '写出算式和结果'
                    : q.responses.length > 1
                      ? '写下理由或解题过程…'
                      : '写下你的想法，或拍照作答…'
                "
                :disabled="busy"
                @update:model-value="write(n, r.key, $event)"
              />
              <p v-else-if="(submitted || readonly) && freeText(n, r.key)" class="feedback">
                <BankText :text="freeText(n, r.key)" />
              </p>
            </div>
            <div v-else-if="r.kind !== 'blank'" :data-response="r.key">
              <small
                v-if="
                  r.label ||
                  (card.question_type !== 'choice' && r.kind !== 'boolean') ||
                  q.responses.length > 1 ||
                  (multiple && !quizTitle)
                "
                >{{ responseLabel(q.responses, r) }}</small
              >
              <ChoiceResponse
                :button="button"
                :preview="preview"
                :item="r"
                :value="valueAt(n, r.key)"
                :disabled="!editable || !!busy"
                @change="change(n, r.key, $event)"
              />
            </div>
          </template>
          <slot v-if="!compactTools && written(n).length" name="photos" v-bind="photoProps(n)" />
          <p
            v-if="
              submitted &&
              missing.some((m) => m.unit_key === q.key) &&
              !results?.some(
                (result) => result.unit_key === q.key && result.status === 'unanswered',
              )
            "
            class="skipped"
          >
            {{
              missing.filter((m) => m.unit_key === q.key).length === q.responses.length
                ? '未作答'
                : '未填写 · ' +
                  q.responses
                    .filter((r) =>
                      missing.some((m) => m.unit_key === q.key && m.response_key === r.key),
                    )
                    .map((r) => responseLabel(q.responses, r))
                    .join('、')
            }}
          </p>
          <div
            v-for="verdict in results?.filter((v) => v.unit_key === q.key)"
            :key="verdict.unit_key"
            class="verdict"
            :data-status="verdict.status"
          >
            <strong>{{ verdictLabel(verdict) }}</strong><BankText
              v-if="verdict.reason && verdict.status !== 'unanswered'"
              :text="verdict.reason"
            />
          </div>
        </section>
      </div>
      <div v-if="editable" class="controls submit-dock">
        <slot v-if="compactTools && written(0).length" name="photos" v-bind="photoProps(0)" />
        <span role="status" :class="{ failure: overLimit }">
          <template v-if="overLimit">已超出作答容量，请精简文字或笔迹。草稿已保留。</template>
          <template v-else-if="notice">{{ notice }}</template>
          <template v-else
            ><template v-if="preview">仅供预览，不计入评价 </template>
            <template v-if="!quizTitle && total > 1">已填写 {{ count }} / {{ total }} 项 </template>
            <template v-if="capacity.characters < 400 || capacity.bytes < 2048"
              >还可写约
              {{ Math.min(capacity.characters, Math.floor(capacity.bytes / 3)) }} 字</template
            ><template v-if="photoIds.length">还可添加 {{ 6 - photoIds.length }} 张照片</template>
          </template>
        </span>
        <slot name="actions" />
        <component
          :is="button"
          class="send"
          :disabled="busy || overLimit || !count"
          :type="preview ? undefined : 'button'"
          @click="submit()"
        >
          {{ preview ? '模拟提交' : busy ? '请稍候…' : final ? '提交并结束' : '提交作答' }}
          <ArrowRight :size="17" />
        </component>
      </div>
      <slot
        v-if="editable && confirming"
        name="confirm"
        :missing="missingLabels"
        :back="returnToAnswer"
        :proceed="() => submit(true)"
      >
        <div class="controls" role="alert">
          <span>{{ missingLabels.join('，') }}。</span>
          <component :is="button" @click="returnToAnswer">返回作答</component>
          <component :is="button" @click="submit(true)">仍然提交</component>
        </div>
      </slot>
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
  color: #172f52;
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
.ask {
  display: flex;
  align-items: baseline;
  gap: 10px;
  min-width: 0;
}
.ask > :last-child {
  min-width: 0;
}
.ordinal {
  flex: none;
  display: inline-grid;
  place-items: center;
  min-width: 26px;
  height: 26px;
  color: #234fc3;
  background: #e3ecff;
  border-radius: 8px;
  font-size: 15px;
  font-weight: 600;
}
.skipped {
  margin: 0;
  color: #586985;
  font-size: 14px;
}
.segment + .segment {
  border-top: 1px solid #dfe8fa;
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
  background: #315ed8;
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
  field-sizing: content;
  max-height: 40vh;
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
.delivery .send:disabled {
  background: #e8eef8;
  color: #7187a9;
  cursor: default;
  opacity: 1;
}
.response-pane {
  display: grid;
  align-content: start;
  gap: 16px;
  min-width: 0;
  container: question / inline-size;
}
.ask {
  font-weight: 600;
  line-height: 1.7;
  text-wrap: pretty;
}
.common {
  font-size: 17px;
  line-height: 1.95;
}
.common .picture {
  max-width: 40%;
}
.common:has(.picture:only-child) .picture,
.quiz .common .picture {
  max-width: 100%;
}
.submit-dock {
  border-top: 1px solid #dfe8fa;
  padding-top: 10px;
  color: #546b90;
}
.delivery .send {
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 8px;
  min-height: 42px;
  margin-left: auto;
  min-width: 124px;
  font-size: 15px;
  line-height: 1.5;
  font-weight: 600;
}
.verdict {
  display: grid;
  font-size: 15px;
  line-height: 1.7;
}
.verdict strong {
  color: #735b2a;
}
.verdict[data-status='correct'] strong {
  color: #137758;
}
.verdict[data-status='incorrect'] strong {
  color: #b74b2e;
}
.quiz {
  border: 1px solid #dbe6fa;
  border-radius: 22px;
  gap: 0;
  overflow: hidden;
  background: #fff;
}
.quiz .common {
  background: linear-gradient(135deg, #eff6ff, #f8faff);
  padding: 26px;
  display: grid;
  grid-template-columns: minmax(0, 1fr);
  align-content: start;
  gap: 16px;
  min-width: 0;
}
.quiz .common small {
  color: #315ed8;
  font-weight: 600;
}
.quiz .common h3 {
  margin: 0;
  font-size: 24px;
  line-height: 1.4;
  font-weight: 700;
}
.quiz .response-pane {
  padding: 26px;
}
.quiz header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  color: #456390;
  font-size: 14px;
}
.quiz header strong {
  color: #172f52;
  font-size: 21px;
}
.quiz .submit-dock {
  padding: 14px 24px;
  grid-column: 1/-1;
}
@media (min-width: 900px) {
  .quiz {
    grid-template-columns: minmax(0, 2fr) minmax(0, 3fr);
  }
  .quiz .common,
  .quiz .response-pane {
    min-height: min(53dvh, 495px);
    max-height: 62dvh;
    overflow: auto;
  }
}
@media (max-width: 899px) {
  .quiz .common,
  .quiz .response-pane {
    padding: 19px;
  }
  .quiz .common {
    gap: 9px;
  }
  .quiz .submit-dock {
    position: sticky;
    bottom: 0;
    background: #fff;
    z-index: 1;
  }
  .quiz {
    overflow: clip;
  }
}
</style>
