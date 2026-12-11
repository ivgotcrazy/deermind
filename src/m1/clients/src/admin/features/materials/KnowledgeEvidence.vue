<script setup lang="ts">
// 读取该次提炼冻结的标准，两轮应答均可定位回同版教材。
import { computed, ref } from 'vue';
import { ElButton, ElRadioButton, ElRadioGroup, ElTabPane, ElTabs, ElTag } from 'element-plus';
import type { BookTypes } from '../../../shared/book/editions';
const props = defineProps<{
  audit: BookTypes['KnowledgeAdmission'] | BookTypes['TaskAdmission'];
  record: BookTypes['KnowledgeDecision'] | BookTypes['TaskDecision'];
  sourceName: (id: string) => string;
  formatReason: (text: string) => string;
}>();
defineEmits<{ source: [id: string] }>();
const knowledge = computed(() => ('knowledge' in props.record ? props.record : undefined));
const task = computed(() => ('task' in props.record ? props.record : undefined));
const expanded = ref(false);
const concerns = computed(() =>
  props.audit.criteria.flatMap((criterion) => {
    const first = props.record.extraction.find((item) => item.code === criterion.code);
    const second = props.record.review.find((item) => item.code === criterion.code);
    if (
      first &&
      second &&
      first.verdict === second.verdict &&
      ['pass', 'na'].includes(second.verdict)
    )
      return [];
    return [{ criterion, first, second }];
  }),
);
const firstIssue = props.audit.criteria.find((c) => task.value?.disputed_codes.includes(c.code));
const group = ref<string>(
  firstIssue?.group ??
    (knowledge.value?.outcome === 'exclude' ? '范围' : (props.audit.criteria[0]?.group ?? '')),
);
const round = ref<'review' | 'extraction'>('review');
const answers = computed(() => new Map(props.record[round.value].map((v) => [v.code, v])));
const roundSummary = computed(() =>
  round.value === 'extraction' ? knowledge.value?.first_summary : knowledge.value?.review_summary,
);
const groups = computed(() => [...new Set(props.audit.criteria.map((r) => r.group))]);
const decisions = { include: '已入选', exclude: '已排除', pending: '待核对', merge: '已合并' };
const verdicts = { pass: '符合', fail: '不符合', na: '不适用', uncertain: '待核对' };
const target = computed(() =>
  props.audit.decisions.find(
    (r) => 'knowledge' in r && r.knowledge.key === knowledge.value?.merge_key,
  ),
);
</script>
<template>
  <section class="kc-proof" :aria-label="task ? '任务提炼依据' : '知识入选依据'">
    <header>
      <h3>{{ task ? '任务判断标准' : '入选依据' }}</h3>
      <ElTag v-if="task" :type="task.disputed_codes.length ? 'warning' : 'success'" size="small">{{
        task.disputed_codes.length
          ? '提炼时有 ' + task.disputed_codes.length + ' 条疑点'
          : '两轮判断一致通过'
      }}</ElTag>
      <ElTag
        v-if="knowledge"
        :type="
          knowledge.outcome === 'include'
            ? 'success'
            : knowledge.outcome === 'pending'
              ? 'warning'
              : 'info'
        "
        size="small"
        >{{ decisions[knowledge.outcome] }}</ElTag
      >
    </header>
    <p v-if="knowledge" class="reason">{{ formatReason(knowledge.reason) }}</p>
    <p v-if="target && 'knowledge' in target">并入《{{ target.knowledge.name }}》</p>
    <dl v-if="concerns.length" class="concerns">
      <template v-for="{ criterion, first, second } in concerns" :key="criterion.code">
        <dt>{{ criterion.code }} · {{ criterion.title }}</dt>
        <dd
          v-for="[label, item] in [
            ['首轮', first],
            ['复核', second],
          ] as const"
          :key="label"
        >
          <b>{{ label }}</b> · {{ verdicts[item?.verdict ?? 'uncertain'] }} ·
          {{ formatReason(item?.reason || '缺少依据') }}
          <ElButton
            v-for="id in item?.node_ids"
            :key="id"
            link
            type="primary"
            @click="$emit('source', id)"
            >{{ sourceName(id) }}</ElButton
          >
        </dd>
      </template>
    </dl>
    <ElButton link type="primary" :aria-expanded="expanded" @click="expanded = !expanded">
      {{ expanded ? '收起' : '查看' }}全部 {{ audit.criteria.length }} 条判据
    </ElButton>
    <template v-if="expanded">
      <div class="rounds">
        <span>判定标准 v{{ audit.version }} · {{ audit.criteria.length }} 条</span>
        <ElRadioGroup v-model="round" size="small" aria-label="判断轮次">
          <ElRadioButton value="extraction">首轮提炼</ElRadioButton>
          <ElRadioButton value="review">独立复核</ElRadioButton>
        </ElRadioGroup>
      </div>
      <p
        v-if="knowledge && roundSummary && !roundSummary.endsWith(knowledge.reason)"
        class="round-summary"
      >
        {{ formatReason(roundSummary) }}
      </p>
      <ElTabs v-model="group">
        <ElTabPane
          v-for="g in groups"
          :key="g"
          :label="g + ' · ' + audit.criteria.filter((c) => c.group === g).length"
          :name="g"
        >
          <article
            v-for="c in audit.criteria.filter((c) => c.group === g)"
            :key="c.code"
            class="criterion"
          >
            <header>
              <h4>
                {{ c.code }} · {{ c.title }}
                <small v-if="task?.disputed_codes.includes(c.code)" class="difference"
                  >提炼疑点</small
                >
              </h4>
              <span class="verdict" :data-result="answers.get(c.code)?.verdict">{{
                verdicts[answers.get(c.code)?.verdict ?? 'uncertain']
              }}</span>
            </header>
            <p class="question">{{ c.question }}</p>
            <p>{{ formatReason(answers.get(c.code)?.reason || '这一条缺少应答。') }}</p>
            <div v-if="answers.get(c.code)?.node_ids.length" class="sources">
              <ElButton
                v-for="id in answers.get(c.code)?.node_ids"
                :key="id"
                link
                type="primary"
                :title="sourceName(id)"
                @click="$emit('source', id)"
                >{{ sourceName(id) }}</ElButton
              >
            </div>
          </article>
        </ElTabPane>
      </ElTabs>
    </template>
  </section>
</template>
<style scoped>
.kc-proof {
  margin-block: 20px 8px;
}
header,
.rounds,
.sources {
  display: flex;
  align-items: center;
  gap: 8px;
  flex-wrap: wrap;
}
.kc-proof h3,
.kc-proof h4 {
  margin: 0;
  color: var(--el-text-color-primary);
}
.kc-proof h3 {
  font-size: 16px;
}
.kc-proof h4 {
  font-size: 14px;
}
.kc-proof p {
  margin: 6px 0;
  line-height: 1.65;
  color: var(--el-text-color-regular);
  overflow-wrap: anywhere;
}
.kc-proof .reason {
  margin: 10px 0 16px;
}
.kc-proof .round-summary {
  padding: 8px 12px;
  background: var(--el-fill-color-light);
  border-radius: 4px;
  font-size: 13px;
}
.rounds {
  justify-content: space-between;
  font-size: 12px;
  color: var(--el-text-color-secondary);
}
.criterion {
  padding: 14px 0;
  border-bottom: 1px solid var(--el-border-color-lighter);
}
.concerns dt {
  font-weight: 600;
  margin-top: 12px;
}
.concerns dd {
  margin: 4px 0 4px 12px;
  line-height: 1.6;
}
.criterion:first-child {
  padding-top: 2px;
}
.difference {
  color: var(--el-color-warning-dark-2);
  font-size: 12px;
  font-weight: 500;
}
.criterion header {
  justify-content: space-between;
}
.kc-proof .question {
  color: var(--el-text-color-secondary);
  font-size: 13px;
}
.verdict {
  font-size: 12px;
  color: var(--el-text-color-secondary);
}
.verdict[data-result='pass'] {
  color: var(--el-color-success-dark-2);
}
.verdict[data-result='fail'],
.verdict[data-result='uncertain'] {
  color: var(--el-color-warning-dark-2);
}
.sources {
  gap: 2px 12px;
}
.sources :deep(.el-button) {
  margin: 0;
  max-width: 100%;
  height: auto;
  white-space: normal;
  text-align: left;
  font-size: 12px;
}
</style>
