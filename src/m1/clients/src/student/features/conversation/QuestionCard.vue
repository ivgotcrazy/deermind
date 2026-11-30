<script setup lang="ts">
// 显示结构化题目与作答草稿，提交事件交由学习工作区处理。
import type { components } from '../../../../../contracts/generated/http/schema';
import RichContent from '../../../shared/content/RichContent.vue';
import ReadingDisclosure from '../../components/ui/ReadingDisclosure.vue';
import Textarea from '../../components/ui/Textarea.vue';
import { Button } from '../../components/ui/button';

defineProps<{
  question: components['schemas']['QuestionPart'];
  canAnswer: boolean;
  busy: boolean;
}>();

const answer = defineModel<string>('answer');
const emit = defineEmits<{ submit: [] }>();
</script>

<template>
  <section class="question-card" :aria-label="question.title">
    <h4>{{ question.title }}</h4>
    <RichContent :content="question.statement" />
    <ReadingDisclosure v-if="question.worked_solution" title="查看解法">
      <RichContent :content="question.worked_solution" />
    </ReadingDisclosure>
    <form v-if="canAnswer" @submit.prevent="emit('submit')">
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
:focus-visible {
  outline: 2px solid var(--color-accent);
  outline-offset: 2px;
}
</style>
