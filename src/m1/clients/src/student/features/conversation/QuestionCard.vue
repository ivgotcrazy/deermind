<script setup lang="ts">
// 显示结构化题目与作答草稿，提交事件交由学习工作区处理。
import { SquarePen } from '@lucide/vue';
import { questionTypes, responseKinds } from '../../../shared/questionResponses';
import Input from '../../components/ui/Input.vue';
import MathKeys from './MathKeys.vue';
import AnswerPhotos from './AnswerPhotos.vue';
import { computed, ref } from 'vue';
import type { components } from '../../../../../contracts/generated/http/schema';
import DeliveredQuestion from '../../../shared/DeliveredQuestion.vue';
import RichContent from '../../../shared/content/RichContent.vue';
import ReadingDisclosure from '../../components/ui/ReadingDisclosure.vue';
import Textarea from '../../components/ui/Textarea.vue';
import { Dialog, DialogContent, DialogTitle, DialogDescription } from '../../components/ui/dialog';
import { Button } from '../../components/ui/button';
import { activityClock, studyTitle } from './activityLabels';

const props = defineProps<{
  question: components['schemas']['StudentQuestionPart'];
  canAnswer: boolean;
  scope: string;
  session: Pick<components['schemas']['SessionView'], 'session_id' | 'csrf_token'>;
  round?: components['schemas']['Ref'] | null;
  busy: boolean;
  ordinal?: number;
  final?: boolean;
  canRetry?: boolean;
  receiptPending?: boolean;
}>();

const root = ref<HTMLElement>();
const focused = new Map<number, HTMLInputElement | HTMLTextAreaElement>();
function remember(event: FocusEvent) {
  const target = event.target;
  if (!(target instanceof HTMLInputElement || target instanceof HTMLTextAreaElement)) return;
  const area = target.closest('.segment');
  const index = Array.from(root.value?.querySelectorAll('.segment') ?? []).findIndex(
    (node) => node === area,
  );
  if (index >= 0) focused.set(index, target);
}
function answerField(index: number) {
  const previous = focused.get(index);
  return previous?.isConnected
    ? previous
    : (root.value
        ?.querySelectorAll('.segment')
        [index]?.querySelector<HTMLInputElement | HTMLTextAreaElement>('textarea,input') ??
        undefined);
}
const uploading = ref(false);
const answer = defineModel<components['schemas']['AnswerPart'][]>('answer');
const editable = computed(() => props.canAnswer && !props.question.submitted_answers?.length);
const plain = computed({
  get: () => {
    const value = answer.value?.[0]?.responses[0]?.value;
    const b = Array.isArray(value) ? value[0] : undefined;
    return typeof b !== 'string' && b?.type === 'text' ? b.value : '';
  },
  set: (value: string) => {
    answer.value = [
      {
        unit_key: 'whole',
        responses: [{ key: 'r1', value: [{ type: 'text', value }] }],
        image_ids: [],
        image_targets: {},
      },
    ];
  },
});
const typeLabel = computed(() => {
  const c = props.question.card;
  if (!c) return '';
  const r = c.questions[0]?.responses;
  return (
    questionTypes[c.question_type] +
    (c.question_type === 'choice' && c.questions.length === 1 && r?.length === 1
      ? ' · ' + responseKinds[r[0]!.kind]
      : '')
  );
});
const emit = defineEmits<{ submit: [] }>();
</script>

<template>
  <section
    ref="root"
    class="question-card"
    :aria-label="studyTitle(question.title)"
    @focusin="remember"
  >
    <div v-if="question.purpose === 'practice'" class="practice-label">
      <SquarePen :size="16" />随堂练习 · 不计入掌握情况<span>{{ typeLabel }}</span>
    </div>
    <h4 v-if="!ordinal && (!question.card || question.purpose !== 'practice')">
      {{ studyTitle(question.title) }}
    </h4>
    <DeliveredQuestion
      v-if="question.card && !question.submitted_answers?.length"
      v-model:answer="answer"
      :final="final"
      :quiz-title="ordinal ? studyTitle(question.title) : undefined"
      :quiz-label="ordinal ? typeLabel : undefined"
      :readonly="!canAnswer || receiptPending"
      :card="question.card"
      :button="Button"
      :field="Textarea"
      :input="Input"
      :busy="busy || uploading"
      @submit="emit('submit')"
    >
      <template #actions><slot name="actions" /></template>
      <template #confirm="{ missing, back, proceed }">
        <Dialog
          open
          @update:open="
            (open) => {
              if (!open) back();
            }
          "
        >
          <DialogContent
            class="rounded-2xl sm:max-w-md"
            :show-close-button="false"
            @close-auto-focus.prevent
          >
            <DialogTitle>还有 {{ missing.length }} 处没答完</DialogTitle>
            <DialogDescription class="max-h-[45dvh] overflow-auto whitespace-pre-line"
              >{{ missing.join('\n') }}。确定要提交吗？</DialogDescription
            >
            <div class="flex flex-wrap justify-end gap-3">
              <Button type="button" @click="back">返回补答</Button>
              <Button type="button" variant="outline" :disabled="busy || uploading" @click="proceed"
                >仍然提交</Button
              >
            </div>
          </DialogContent>
        </Dialog>
      </template>
      <template #photos="{ unit, selected, others, change, index, items, range, targets }"
        ><div
          v-if="
            (canAnswer || selected.length) &&
            items.some((r) => r.kind === 'free' || r.kind === 'blank')
          "
          class="answer-tools"
        >
          <MathKeys
            v-if="
              canAnswer &&
              !receiptPending &&
              items.some((r) => r.kind === 'free' || r.kind === 'blank')
            "
            :field="() => answerField(index)"
            :disabled="busy || uploading"
          />
          <AnswerPhotos
            v-if="items.some((r) => r.kind === 'free')"
            :scope="scope"
            :session="session"
            :use="question.task_use_ref"
            :round="round"
            :unit="unit"
            :selected="selected"
            :others="others"
            :disabled="!canAnswer || busy || uploading || !!receiptPending"
            :readonly="!canAnswer || !!receiptPending"
            :items="items"
            :targets="targets"
            @range="range"
            @change="change"
            @pending="uploading = $event"
          />
        </div>
      </template>
    </DeliveredQuestion>
    <RichContent v-else-if="!question.card" :content="question.statement" />
    <section
      v-if="question.submitted_answers?.length"
      class="submitted-answers"
      aria-label="我的作答"
    >
      <h5>我的作答</h5>
      <div v-for="(entry, index) in question.submitted_answers" :key="index">
        <time :datetime="entry.submitted_at">
          <template v-if="question.submitted_answers.length > 1">第 {{ index + 1 }} 次 · </template>
          {{ activityClock.format(new Date(entry.submitted_at)) }}
        </time>
        <DeliveredQuestion
          v-if="question.card"
          readonly
          :card="question.card"
          :button="Button"
          :field="Textarea"
          :input="Input"
          :submitted="entry.parts"
          :results="entry.unit_results"
          :response-only="index > 0"
        >
          <template #photos="{ unit, selected, items, targets }">
            <AnswerPhotos
              v-if="selected.length"
              :scope="scope"
              :session="session"
              :use="question.task_use_ref"
              :unit="unit"
              :selected="selected"
              :items="items"
              :targets="targets"
              :others="[]"
              disabled
              readonly
            />
          </template>
        </DeliveredQuestion>
        <p v-else>{{ entry.text }}</p>
        <p v-if="entry.grading_state === 'failed'" role="status" class="pending">
          作答已保存，系统未能完成判题。本题不计入评价。
        </p>
        <p v-else-if="entry.grading_state === 'invalid'" role="status" class="pending">
          题目有误，原作答已保存。本题不计入评价。
        </p>
        <p
          v-else-if="
            question.purpose === 'detection' &&
            question.card &&
            (entry.grading_state
              ? entry.grading_state === 'pending'
              : (entry.unit_results?.length ?? 0) < question.card.questions.length)
          "
          role="status"
          class="pending"
        >
          作答已保存，正在等待反馈。
        </p>
      </div>
    </section>
    <ReadingDisclosure v-if="question.worked_solution" title="查看解法">
      <RichContent :content="question.worked_solution" />
    </ReadingDisclosure>
    <div v-if="$slots.unavailable" role="alert" class="receipt"><slot name="unavailable" /></div>
    <div v-else-if="editable && receiptPending" role="alert" class="receipt">
      <span>{{
        busy
          ? '请稍候，正在核对本题…'
          : canRetry
            ? '暂未查到回执，重新提交时会再核对一次。'
            : '还不确定有没有交上，已保留原作答。'
      }}</span>
      <Button type="button" :disabled="busy" @click="emit('submit')">{{
        canRetry ? '重新提交原答' : '核对提交结果'
      }}</Button>
    </div>
    <form v-else-if="editable && !question.card" @submit.prevent="emit('submit')">
      <label :for="`answer-${question.task_use_ref.id}`">你的作答</label>
      <Textarea
        :id="`answer-${question.task_use_ref.id}`"
        v-model="plain"
        rows="3"
        maxlength="4096"
      />
      <Button type="submit" size="sm" :disabled="busy || !plain.trim()">提交作答</Button>
    </form>
  </section>
</template>

<style scoped>
.receipt {
  display: flex;
  gap: 12px;
  align-items: center;
  justify-content: space-between;
  flex-wrap: wrap;
  padding: 12px 0;
}
.answer-tools {
  display: flex;
  align-items: center;
  gap: 8px;
  flex-wrap: wrap;
  color: #415c84;
}
.practice-label span {
  margin-left: auto;
  color: #315ed8;
}
.practice-label {
  display: flex;
  align-items: center;
  gap: 7px;
  font-size: 13px;
  color: #476799;
}

.submitted-answers {
  display: grid;
  gap: 0.75rem;
  margin-block-start: 1rem;
  border-inline-start: 2px solid var(--primary);
  padding-inline-start: 0.875rem;
}
.submitted-answers h5,
.submitted-answers p {
  margin: 0;
}
.pending {
  color: #56709b;
  font-size: 14px;
}
.submitted-answers h5 {
  font: var(--study-font-ui);
  font-weight: 600;
}
.submitted-answers time {
  color: var(--muted-foreground);
  font: var(--study-font-meta);
}
.submitted-answers p {
  white-space: pre-wrap;
  overflow-wrap: anywhere;
}
:focus-visible {
  outline: 2px solid var(--color-accent);
  outline-offset: 2px;
}
</style>
