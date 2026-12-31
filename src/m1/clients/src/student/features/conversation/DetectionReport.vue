<script setup lang="ts">
// 将整单完成通知分题展示。只使用服务端提供的作答结论，缺失时保留原反馈。
import type { components } from '../../../../../contracts/generated/http/schema';
import { computed } from 'vue';
import { CollapsibleRoot, CollapsibleTrigger, CollapsibleContent } from 'reka-ui';
import { ClipboardCheck, ArrowRight, ChevronDown } from '@lucide/vue';
import QuestionText from '../../../shared/QuestionText.vue';
import { Button } from '../../components/ui/button';
import { studyTitle } from './activityLabels';

const props = defineProps<{
  results: components['schemas']['DetectionResult'][];
  questions: components['schemas']['StudentQuestionPart'][];
  readonly: boolean;
  busy: boolean;
}>();
defineEmits<{ explain: [text: string]; mistake: [id: string] }>();
const cards = computed(() => {
  const byUse = new Map(props.questions.map((q) => [q.task_use_ref.id, q]));
  const matched = new Map<number, (typeof props.questions)[number]>();
  for (const result of props.results) {
    const q = result.task_use_id && byUse.get(result.task_use_id);
    if (q) matched.set(result.ordinal, q);
  }
  return matched;
});
const labels = {
  correct: '正确',
  incorrect: '有误',
  partial: '部分正确，整题未通过',
  uncertain: '待确认',
  failed: '判题未完成',
  invalid: '题目有误',
  insufficient: '证据不足，未评价',
  pending: '等待反馈',
  skipped: '已跳过',
  unmeasured: '系统未测',
  unknown: '待确认',
  unanswered: '未作答',
};
const rows = computed(() =>
  props.results.map((result) => {
    const n = result.ordinal;
    const q = cards.value.get(n);
    const units = result.unit_results;
    const summary = units
      .map((unit, index) => {
        const pos = q?.card?.questions.findIndex((part) => part.key === unit.unit_key) ?? -1;
        const label =
          unit.status === 'correct' && unit.missing_keys.length
            ? '已答部分正确，尚有漏答'
            : labels[unit.status];
        return (
          '第 ' +
          ((pos < 0 ? index : pos) + 1) +
          ' 问 · ' +
          label +
          (unit.reason && unit.reason.replace(/。$/, '') !== label ? '。' + unit.reason : '')
        );
      })
      .join('\n');
    const text =
      summary ||
      result.feedback ||
      (result.status === 'skipped'
        ? '已跳过，未评价。'
        : result.status === 'unmeasured'
          ? '题目无法出示，系统未测。'
          : '作答已保存，正在等待反馈。');
    const wrongAndBlank =
      result.status === 'partial' &&
      units.some((u) => u.status === 'incorrect') &&
      units.some((u) => u.status === 'unanswered') &&
      units.every((u) => u.status === 'incorrect' || u.status === 'unanswered');
    return {
      n,
      text,
      status: result.status,
      label: wrongAndBlank ? '有误，含未答' : labels[result.status],
      entry: result.entry_id,
      collection: result.collection,
    };
  }),
);
function explain(row: { n: number; text: string }) {
  const question = cards.value.get(row.n);
  const card = question?.card;
  const topic = card
    ? [card.stem, ...card.questions.map((q) => q.prompt)].join('\n')
    : question?.title;
  return ['请讲讲刚才检测的第 ' + row.n + ' 题。', topic, '老师的反馈：' + row.text]
    .filter(Boolean)
    .join('\n');
}
const focus = computed(
  () =>
    rows.value.find((r) => ['partial', 'incorrect'].includes(r.status)) ??
    rows.value.find((r) => ['correct', 'insufficient', 'uncertain', 'unknown'].includes(r.status)),
);
const submitted = computed(
  () => rows.value.filter((r) => !['skipped', 'unmeasured'].includes(r.status)).length,
);
const notice = computed(() => {
  if (!submitted.value) return '本次没有提交作答，未进行能力评价。';
  if (rows.value.some((r) => r.status === 'pending')) return '作答已保存，老师正在查看。';
  if (rows.value.some((r) => r.status === 'failed'))
    return '未完成判题的题目保留原答，不计入能力评价。';
  if (
    rows.value.every((r) => ['skipped', 'unmeasured', 'invalid', 'insufficient'].includes(r.status))
  )
    return '本次没有足够的有效证据，掌握情况未更新。';
  return '本次作答的反馈已保存，能力评价请查看掌握情况。';
});
</script>
<template>
  <section class="report">
    <header>
      <ClipboardCheck />检测讲评<small>共 {{ rows.length }} 题 · 已提交 {{ submitted }} 题</small>
    </header>
    <h3>本次作答情况</h3>
    <CollapsibleRoot
      v-for="row in rows"
      :key="row.n"
      class="result"
      :default-open="row.n === focus?.n"
    >
      <CollapsibleTrigger as-child
        ><Button class="result-line" variant="ghost">
          第 {{ row.n }} 题
          <span v-if="cards.has(row.n)" class="topic">{{
            studyTitle(cards.get(row.n)?.title || row.label)
          }}</span>
          <b :data-result="row.status">{{ row.label }}</b> <ChevronDown /></Button
      ></CollapsibleTrigger>
      <CollapsibleContent>
        <QuestionText :text="row.text" />
        <Button
          v-if="row.entry"
          class="collection-link"
          variant="link"
          @click="$emit('mistake', row.entry)"
        >
          {{ row.collection === 'added' ? '已收进错题本' : '已在错题本中' }}<ArrowRight />
        </Button>
        <p v-else-if="row.collection === 'unconfirmed'">暂时无法确认这道题是否还在错题本中。</p>
      </CollapsibleContent>
    </CollapsibleRoot>
    <p>{{ notice }}</p>
    <Button
      v-if="!readonly && focus"
      variant="ghost"
      :disabled="busy"
      @click="$emit('explain', explain(focus))"
      >讲讲第 {{ focus.n }} 题 <ArrowRight
    /></Button>
  </section>
</template>
<style scoped>
.report {
  padding: 18px 22px;
  border: 1px solid #d6e2f7;
  border-radius: 18px;
  background: #fff;
  color: #172e52;
}
header {
  display: flex;
  align-items: center;
  gap: 8px;
  color: #315ed8;
  font-weight: 600;
}
small {
  margin-left: auto;
  color: #5f7192;
  font-weight: 400;
}
h3 {
  margin: 14px 0;
  font-size: 20px;
}
.result {
  border-top: 1px solid #e1eaf8;
}
button.result-line {
  width: 100%;
  height: auto;
  min-height: 50px;
  white-space: nowrap;
  background: white;
  color: #1c3458;
  font-size: 16px;
  cursor: pointer;
  padding: 12px 0;
}
.topic {
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
  color: #465a7b;
  font-weight: 400;
}
b {
  margin-left: auto;
  font-weight: 500;
  color: #51678d;
}
b[data-result='correct'] {
  color: #087663;
}
b:is([data-result='incorrect'], [data-result='partial']) {
  color: #b65709;
}
.collection-link {
  display: flex;
  margin-top: 10px;
  min-height: 44px;
}
.report p {
  padding: 14px;
  border-radius: 12px;
  background: #f1f6ff;
  margin: 12px 0;
  color: #4a6086;
  font-size: 15px;
}
button {
  color: #315ed8;
  background: #eef4ff;
}
</style>
