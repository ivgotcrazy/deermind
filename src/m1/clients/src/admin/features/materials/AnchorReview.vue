<script setup lang="ts">
// 同一张基准题同时核对任务、学生实收内容与评分依据，自动意见保留原文。
import { computed } from 'vue';
import { ElButton, ElInput } from 'element-plus';
import { classify, answerLabel } from '../../../shared/questionResponses';
import DeliveredQuestion from '../../../shared/DeliveredQuestion.vue';
import { CircleAlert, ClipboardCheck, BookOpen } from '@lucide/vue';
import type { BookTypes } from '../../../shared/book/editions';
import BankText from './BankText.vue';
import AdminDisclosure from '../../components/AdminDisclosure.vue';

const props = defineProps<{
  row: BookTypes['Anchor'];
  reference?: BookTypes['Card'] | null;
  requirements: { id: string; text: string }[];
  description: string;
}>();
const preview = computed(() => ({
  question_type: classify(props.row.card?.parts ?? [])!,
  stem: props.row.card?.stem ?? '',
  pictures: [],
  questions: (props.row.card?.parts ?? []).map((p, i) => ({
    key: String(i + 1),
    prompt: p.prompt,
    responses: p.responses,
    draw: p.draw ?? false,
    pictures: [],
  })),
}));
const names: Record<string, string> = {
  Q1: '答案与解法',
  Q2: '材料完整性',
  Q3: '题意是否清楚',
  Q4: '能否独立作答',
  Q5: '学段适宜性',
  Q6: '评分依据',
  B1: '考查目标',
  B2: '能力要求覆盖',
  B3: '可能超出任务要求',
  B4: '是否提前提示',
  B5: '错误做法能否过关',
  S1: '作答位置',
  S2: '必要情形',
  S3: '常规情形',
  S4: '小问是否多余',
};
const findings = computed(() => props.row.audit?.findings ?? []);
const issues = computed(() => {
  const list = new Map<string, string>();
  function add(text: string | undefined, label: string) {
    const key = text?.trim();
    if (key && !list.has(key)) list.set(key, label);
  }
  for (const f of findings.value) {
    if (f.verdict !== 'pass') add(f.evidence, names[f.code] ?? f.code);
  }
  add(props.row.blind?.issue, '独立试答');
  add(props.row.audit?.issue, '整题复核');
  if (props.row.status !== 'review') add(props.row.reason, '复核意见');
  return Array.from(list, ([text, title]) => ({ text, title }));
});
</script>
<template>
  <div class="review-layout">
    <section class="task">
      <h4><BookOpen :size="17" />考查目标</h4>
      <BankText :text="description" />
      <h4>能力要求</h4>
      <div v-for="(r, index) in requirements" :key="r.id" class="requirement">
        <span>{{ index + 1 }}</span><BankText :text="r.text" />
      </div>
      <AdminDisclosure v-if="reference" title="对照独立题">
        <BankText :text="reference.stem" />
        <BankText v-for="(p, i) in reference.parts" :key="i" :text="p.prompt" />
      </AdminDisclosure>
      <AdminDisclosure v-if="row.initial" title="类型判断">
        <BankText :text="row.initial.reason" />
        <template v-if="row.counter"
          ><b>反向复核</b><BankText :text="row.counter.reason"
        /></template>
      </AdminDisclosure>
      <template v-if="row.audit?.change">
        <h4>迁移对照</h4>
        <b>题面原文</b><BankText :text="row.audit.change.quote" /> <b>对照方法</b
        ><BankText :text="row.audit.change.test" /> <b>对照结果</b
        ><BankText :text="row.audit.change.consequence" />
      </template>
    </section>
    <section class="card">
      <h4>学生题面 · {{ row.card?.parts.length }} 问</h4>
      <DeliveredQuestion :card="preview" :button="ElButton" :field="ElInput" preview />
      <h4>答案与评分</h4>
      <section v-for="(p, i) in row.card?.parts" :key="i" class="part">
        <div class="answer">
          <b>第 {{ i + 1 }} 问 · 参考答案</b
          ><span
            v-for="r in p.responses.filter((r) =>
              ['single', 'multiple', 'boolean'].includes(r.kind),
            )"
            :key="r.key"
            >{{ answerLabel(r, p.answer_key[r.key]) }}</span
          ><BankText :text="p.answer" /> <b>评分依据</b><BankText :text="p.basis" />
        </div>
        <AdminDisclosure title="查看解法与独立试答">
          <b>参考解法</b><BankText :text="p.solution" /> <b>独立试答</b
          ><BankText :text="row.blind?.answers[i] || '暂无'" />
        </AdminDisclosure>
      </section>
    </section>
    <section class="checks">
      <h4><ClipboardCheck :size="17" />复核意见</h4>
      <p v-if="row.status === 'review'" class="blocker">
        {{ row.reason || '复核尚未完成，暂不能确认。' }}
      </p>
      <p v-if="row.status === 'accepted' && row.reviewer" class="confirmed">
        管理员已确认{{ row.approval_note ? ' · ' + row.approval_note : '' }}
      </p>
      <template v-if="issues.length">
        <div v-for="issue in issues" :key="issue.text" class="issue">
          <strong><CircleAlert :size="15" />{{ issue.title }}</strong>
          <BankText :text="issue.text" />
        </div>
      </template>
      <p v-else-if="row.audit && row.status === 'confirmation'" class="hint">
        AI 未提示疑点。请核对设问是否完整、题面是否提前给出关键步骤、评分是否增加了要求。
      </p>
      <AdminDisclosure v-if="row.audit" :title="'全部检查记录 · ' + findings.length">
        <div v-for="f in findings" :key="f.code" class="finding">
          <b
            >{{ names[f.code] ?? f.code }} ·
            {{ f.verdict === 'pass' ? '通过' : f.verdict === 'fail' ? '不通过' : '不确定' }}</b
          >
          <BankText :text="f.evidence" />
        </div>
      </AdminDisclosure>
    </section>
  </div>
</template>
<style scoped>
.review-layout {
  display: grid;
  grid-template-columns: minmax(195px, 23fr) minmax(320px, 48fr) minmax(246px, 29fr);
  height: clamp(310px, 59vh, 680px);
  border-block: 1px solid #e2e8f0;
  overflow-wrap: anywhere;
}
.review-layout > section {
  padding: 18px;
  overflow: auto;
  min-width: 0;
  scrollbar-width: thin;
}
h4,
.issue strong {
  display: flex;
  align-items: center;
  gap: 7px;
}
h4 {
  margin: 0 0 12px;
  color: #14243c;
  font-size: 15px;
}
h4:not(:first-child) {
  margin-top: 25px;
}
.task {
  background: #f6f8fc;
}
.requirement {
  display: flex;
  gap: 9px;
  margin: 13px 0;
}
.requirement > span:first-child {
  background: #e3ecff;
  color: #234fc5;
  flex: 0 0 21px;
  height: 21px;
  text-align: center;
  font-size: 12px;
  border-radius: 6px;
  font-weight: 600;
}
.card {
  border-inline: 1px solid #e2e8f0;
}
.part {
  margin: 16px 0 24px;
}
.part > strong,
b {
  display: block;
  font-size: 13px;
  margin: 0 0 4px;
}
.part > strong {
  color: #275bd5;
}
.answer {
  background: #f5f8fc;
  padding: 12px 14px;
  border-radius: 8px;
  margin-top: 12px;
}
b:not(:first-child) {
  margin-top: 12px;
}
.answer b {
  color: #4d607c;
}
.issue,
.hint,
.blocker,
.confirmed {
  padding: 12px 14px;
  border-radius: 7px;
  margin: 0 0 14px;
  font-size: 13px;
}
.hint {
  background: #f0f5ff;
}
.issue {
  background: #fff7e8;
  color: #654321;
}
.issue strong {
  color: #954a09;
  margin-bottom: 6px;
}
.blocker {
  background: #fff0ef;
  color: #ac302b;
}
.confirmed {
  background: #eaf8f2;
  color: #136c4a;
}
.finding {
  margin-bottom: 14px;
}
@media (max-width: 900px) {
  .review-layout {
    display: flex;
    flex-direction: column;
    gap: 12px;
    overflow: auto;
  }
  .checks {
    order: -1;
  }
  .review-layout > section {
    flex: none;
    overflow: visible;
  }
  .card {
    border: none;
  }
}
</style>
