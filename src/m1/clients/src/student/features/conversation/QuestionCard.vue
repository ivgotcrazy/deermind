<script setup lang="ts">
// 显示结构化题目与作答草稿，提交事件交由学习工作区处理。
import type { components } from '../../../../../contracts/generated/http/schema';
import DeliveredQuestion from '../../../shared/DeliveredQuestion.vue';
import RichContent from '../../../shared/content/RichContent.vue';
import ReadingDisclosure from '../../components/ui/ReadingDisclosure.vue';
import Textarea from '../../components/ui/Textarea.vue';
import { Button } from '../../components/ui/button';
import { activityClock } from './activityLabels';

defineProps<{
  question: components['schemas']['StudentQuestionPart'];
  canAnswer: boolean;
  busy: boolean;
}>();

const answer = defineModel<string>('answer');
const emit = defineEmits<{ submit: [] }>();
</script>

<template>
  <section class="question-card" :aria-label="question.title">
    <h4>{{ question.title }}</h4>
    <DeliveredQuestion
      v-if="question.card && (canAnswer || !question.submitted_answers?.length)"
      v-model:answer="answer"
      :readonly="!canAnswer"
      :card="question.card"
      :button="Button"
      :field="Textarea"
      :busy="busy"
      @submit="emit('submit')"
    />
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
          :submitted="entry.text"
          :response-only="canAnswer || index > 0"
        />
        <p v-else>{{ entry.text }}</p>
      </div>
    </section>
    <ReadingDisclosure v-if="question.worked_solution" title="查看解法">
      <RichContent :content="question.worked_solution" />
    </ReadingDisclosure>
    <form v-if="canAnswer && !question.card" @submit.prevent="emit('submit')">
      <label :for="`answer-${question.task_use_ref.id}`">你的作答</label>
      <Textarea
        :id="`answer-${question.task_use_ref.id}`"
        v-model="answer"
        rows="3"
        maxlength="4096"
      />
      <Button type="submit" size="sm" :disabled="busy || !answer?.trim()">提交作答</Button>
    </form>
  </section>
</template>

<style scoped>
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
