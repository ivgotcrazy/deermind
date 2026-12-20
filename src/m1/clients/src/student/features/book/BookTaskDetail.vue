<script setup lang="ts">
// 展示学习空间固定版本的任务要求、评价依据与教材出处。
import { computed } from 'vue';
import type { BookSession, BookTypes, MapTask } from '../../../shared/book/editions';
import { Button } from '../../components/ui/button';
import AspectEvidence from './AspectEvidence.vue';
import {
  aspectNames,
  attainment,
  resultFor,
  sameVersion,
  states,
  taskProgress,
} from './taskProgress';
const props = defineProps<{
  task: MapTask;
  book: BookTypes['StudentBook'];
  adoption: BookTypes['AdoptionView'];
  session: BookSession;
  space: string;
  current?: BookTypes['GoalEvaluation'];
  goal?: BookTypes['SpaceGoalView'];
  section: string;
  pageLabel: string;
  related: MapTask[];
}>();
const methodId = defineModel<string>({ required: true });
defineEmits<{
  back: [];
  open: [task: MapTask];
  page: [];
  ask: [method: string];
  review: [path: BookTypes['ActivityView'][]];
}>();
const model = computed(() => {
  const { teaching, entries } = props.book.extraction;
  const entry = entries.find((entry) => sameVersion(entry.task_ref, props.task.task_ref));
  if (!teaching || Array.isArray(teaching) || !entry) return undefined;
  const key = entry.task_key || props.book.model_keys?.[entry.task_ref.object_id];
  return teaching.tasks.find((task) => task.key === key);
});
const evaluatesTask = computed(() => props.task.assessment_basis === 'task_requirements');
const knowledge = computed(() =>
  [...props.task.knowledge, ...(props.task.related_knowledge ?? [])].map((ref, index) => {
    const source = props.related.find((t) => t.knowledge.some((k) => sameVersion(k, ref)));
    const name = source?.knowledge_names[source.knowledge.findIndex((k) => sameVersion(k, ref))];
    const goal = props.goal;
    return {
      ref,
      name,
      direct: index < props.task.knowledge.length,
      excluded:
        goal?.knowledge_groups &&
        !goal.incomplete_item_ids.length &&
        !goal.knowledge_groups.some((g) => sameVersion(g.knowledge_ref, ref)),
    };
  }),
);
const answerNote = computed(() => {
  const task = model.value;
  const output = task?.expected_output?.trim();
  if (!task || !output) return '';
  const defined = [
    task.description,
    task.completion_conditions,
    ...(task.requirements || []).map((r) => r.text),
  ];
  return defined.some((text) => text?.includes(output)) ? '' : output;
});
const showMethods = computed(() => !evaluatesTask.value && props.task.method_refs.length > 0);
const understandingRows = computed(() => {
  const u = props.task.assessment_requirements?.understanding;
  return u && typeof u !== 'string' ? u.requirements : [];
});
const aspectDescriptions = computed<Record<string, string | null | undefined>>(() => {
  const u = props.task.assessment_requirements?.understanding;
  const t = props.task.assessment_requirements?.transfer;
  return {
    independent: '自己完成这项任务的全部要求。',
    understanding: u && typeof u !== 'string' ? u.goal : u,
    transfer:
      t && typeof t !== 'string'
        ? t.enabled
          ? t.constraint || '条件变化后，仍能自己完成全部要求。'
          : null
        : t,
  };
});
const method = computed(
  () =>
    props.task.method_refs.find((r) => r.object_id === methodId.value) ?? props.task.method_refs[0],
);
const definition = computed(() =>
  method.value?.version === 1
    ? model.value?.methods?.find((m) => m.key === props.book.model_keys?.[method.value!.object_id])
    : undefined,
);
const dependencies = computed(() =>
  props.task.prerequisites
    .filter(
      (p) =>
        p.applies_to === 'all' ||
        p.method_refs?.some((r) => method.value && sameVersion(r, method.value)),
    )
    .map((p) => ({ ...p, task: props.related.find((t) => sameVersion(p.task_ref, t.task_ref)) })),
);
const progress = computed(() =>
  taskProgress(props.task, props.adoption.snapshot.items, props.current),
);
const requirements = computed(() =>
  progress.value.required.flatMap((item) => {
    const need = (item.methods ?? []).find(
      (m) => method.value && sameVersion(method.value, m.method_ref),
    );
    if (!item.task_ref && !need) return [];
    const result = resultFor(item, props.current);
    const decision = item.task_ref
      ? result
      : result?.methods.find((m) => need && sameVersion(m.method_ref, need.method_ref));
    const aspects = (item.task_ref ? (item.aspects ?? []) : need!.aspects).map((a) => ({
      requirement: a,
      outcome: decision?.aspects?.find(
        (v) =>
          v.aspect_code === a.aspect_ref.aspect_code &&
          a.aspect_ref.claim_ref.claim_id === item.claim_ref.claim_id &&
          a.aspect_ref.claim_ref.revision === item.claim_ref.revision,
      ),
    }));
    return [
      {
        item,
        aspects,
        decision,
        probability:
          result?.attainment === 'unknown' ||
          props.goal?.incomplete_item_ids?.includes(item.item_id)
            ? null
            : result?.current_probability,
      },
    ];
  }),
);
const modes = {
  specified: '使用目标指定的方法',
  any_one: '任选一种指定方法达标即可',
  each: '每一种指定方法都需达标',
};
</script>
<template>
  <div class="book-detail">
    <div class="section-path">
      <Button variant="ghost" size="sm" class="book-link" @click="$emit('back')"
        >‹ 返回上一级</Button
      >
      <small>{{ section }}</small>
    </div>
    <header class="task-title">
      <h3>{{ task.name }}</h3>
      <span class="state" :data-state="progress.state">{{ states[progress.state] }}</span>
    </header>
    <p v-if="model?.description">{{ model.description }}</p>
    <template v-if="evaluatesTask">
      <p v-for="k in knowledge" :key="k.ref.object_id">
        <strong>{{ k.direct ? '直接考查' : '关联知识' }}</strong> {{ k.name || '知识名称暂缺' }}
        <small v-if="k.excluded"> · 本目标不评价这项知识</small>
      </p>
      <small v-if="dependencies.length">前置任务可按需要复习，你可以直接学习本任务。</small>
    </template>
    <section v-if="evaluatesTask && (model?.requirements?.length || model?.completion_conditions)">
      <h4>完成要求</h4>
      <ul v-if="model.requirements?.length" class="completion-list" aria-label="完成要求">
        <li v-for="r in model.requirements" :key="r.id">{{ r.text }}</li>
      </ul>
      <p v-else>{{ model.completion_conditions }}</p>
    </section>
    <p v-if="answerNote"><strong>作答提示</strong> {{ answerNote }}</p>
    <p v-if="!evaluatesTask && model?.completion_conditions">
      <strong>必备要求</strong> {{ model.completion_conditions }}
    </p>
    <section v-if="showMethods || dependencies.length">
      <h4 v-if="showMethods">完成方法</h4>
      <div v-if="showMethods && task.method_refs.length > 1" class="method-picks">
        <Button
          v-for="(r, i) in task.method_refs"
          :key="r.object_id"
          variant="outline"
          size="sm"
          :aria-pressed="method?.object_id === r.object_id"
          @click="methodId = r.object_id"
          >{{ task.method_names[i] }}</Button
        >
      </div>
      <h5 v-if="showMethods && task.method_refs.length === 1">
        {{
          task.method_names[task.method_refs.findIndex((r) => method && sameVersion(method, r))] ||
          '暂无方法'
        }}
      </h5>
      <p v-if="showMethods && definition?.steps">{{ definition.steps }}</p>
      <p v-if="showMethods && definition?.rationale">
        <strong>思路</strong> {{ definition.rationale }}
      </p>
      <p v-if="showMethods && definition?.applicability">
        <strong>适用情况</strong> {{ definition.applicability }}
      </p>
      <div v-if="dependencies.length">
        <h5>前置任务</h5>
        <div v-for="p in dependencies" :key="p.task_ref.object_id">
          <Button
            v-if="p.task"
            variant="ghost"
            size="sm"
            class="book-link"
            @click="$emit('open', p.task)"
            >{{ p.task.name }} ›</Button
          >
          <small>{{ p.reason }}</small>
        </div>
      </div>
    </section>
    <section>
      <h4>
        {{
          task.assessment_basis === 'task_requirements' ? '本任务的达标要求' : '本方法的达标要求'
        }}
      </h4>
      <p v-if="!requirements.length">
        {{ adoption.snapshot.target_title }} · 当前学习目标未选取这一项。
      </p>
      <div v-for="{ item, aspects, decision, probability } in requirements" :key="item.item_id">
        <p v-if="item.title !== task.name">{{ item.title }}</p>
        <small v-if="!evaluatesTask"
          >{{ adoption.snapshot.target_title
          }}{{ item.method_mode ? ' · ' + modes[item.method_mode] : '' }}</small
        >
        <span v-if="!evaluatesTask && decision" class="method-status">
          {{ attainment(decision) }}</span
        >
        <p v-if="probability != null">
          <strong>当前综合掌握度</strong> {{ (Number(probability) * 100).toFixed(1) }}%
          <small v-if="aspects.some((a) => a.outcome?.attainment === 'unknown')"
            >含尚未测得方面的初始估计</small
          >
        </p>
        <p v-if="item.task_conditions.description">{{ item.task_conditions.description }}</p>
        <ul class="aspect-list" aria-label="要掌握的方面与我的达标情况">
          <li
            v-for="{ requirement: a, outcome } in aspects"
            :key="a.aspect_ref.aspect_code"
            class="aspect-row"
          >
            <div>
              <strong>
                {{ aspectNames[a.aspect_ref.aspect_code] || a.aspect_ref.aspect_code }}
              </strong>
              <template v-if="!evaluatesTask">
                <small v-for="(v, k) in a.condition_values" :key="k" class="condition"
                  >{{ k }} · {{ v }}</small
                >
              </template>
            </div>
            <span
              class="state"
              :data-state="outcome?.readiness === 'unprepared' ? 'unprepared' : outcome?.attainment"
              >{{ outcome?.retest_due ? '待复测' : attainment(outcome)
              }}{{
                outcome?.current_probability != null && outcome?.attainment !== 'unknown'
                  ? ' · ' + (Number(outcome.current_probability) * 100).toFixed(1) + '%'
                  : ''
              }}</span
            >
            <div
              v-if="evaluatesTask && aspectDescriptions[a.aspect_ref.aspect_code]"
              class="aspect-description"
            >
              {{ aspectDescriptions[a.aspect_ref.aspect_code] }}
              <ol v-if="a.aspect_ref.aspect_code === 'understanding' && understandingRows.length">
                <li v-for="r in understandingRows" :key="r.id">{{ r.text }}</li>
              </ol>
            </div>
            <AspectEvidence
              v-if="outcome?.evidence_refs.length"
              :space="space"
              :session="session"
              :refs="outcome.evidence_refs"
              :aspect="a.aspect_ref.aspect_code"
              @review="$emit('review', $event)"
            />
          </li>
        </ul>
        <small
          v-if="
            evaluatesTask &&
            !aspects.some((a) => a.requirement.aspect_ref.aspect_code === 'retention')
          "
          class="condition"
          >保持通过延时复测检查，结果计入相应方面。</small
        >
      </div>
    </section>
    <section>
      <h4>教材出处</h4>
      <p>{{ section }}</p>
      <div class="method-picks">
        <Button v-if="pageLabel" variant="ghost" size="sm" class="book-link" @click="$emit('page')"
          >看教材第 {{ pageLabel }} 页 ↗</Button
        >
        <Button
          variant="ghost"
          size="sm"
          class="book-link"
          @click="
            $emit(
              'ask',
              task.method_names[
                task.method_refs.findIndex((r) => method && sameVersion(r, method))
              ] ?? '',
            )
          "
          >在对话中问这项任务</Button
        >
      </div>
    </section>
  </div>
</template>
<style scoped>
.book-detail {
  overflow-wrap: anywhere;
}
.section-path {
  display: flex;
  flex-wrap: wrap;
  align-items: baseline;
  gap: 0.2rem 0.75rem;
}
.task-title {
  display: flex;
  flex-wrap: wrap;
  align-items: baseline;
  gap: 0.25rem 0.65rem;
  margin: 0.45rem 0;
}
.book-detail .task-title h3 {
  margin: 0;
  font-size: clamp(1.2rem, 1.2vw, 1.5rem);
  line-height: 1.4;
}
.state {
  display: inline-flex;
  align-items: center;
  width: fit-content;
  padding: 0.125rem 0.5rem;
  border-radius: 1rem;
  font: var(--study-font-meta);
  color: var(--muted-foreground);
  background: var(--muted);
}
.state[data-state='strengthen'],
.state[data-state='needs_strengthening'] {
  background: var(--study-warning-surface);
  color: var(--study-warning);
}
.state[data-state='met'] {
  background: var(--study-selected);
  color: var(--study-selected-ink);
}
section {
  border-top: 1px solid var(--border);
  margin-top: 1rem;
  padding-top: 1rem;
}
p,
h5 {
  margin: 0.45rem 0;
  white-space: pre-line;
}
h5 {
  font-weight: 600;
  font-size: inherit;
}
.method-picks {
  display: flex;
  flex-wrap: wrap;
  gap: 0.35rem;
}
.completion-list {
  list-style: disc;
  padding-inline-start: 1.25rem;
  margin: 0.5rem 0 0;
}
.completion-list li + li {
  margin-top: 0.35rem;
}
.method-picks [aria-pressed='true'] {
  background: var(--primary);
  color: var(--primary-foreground);
  border-color: var(--primary);
}
.method-status {
  color: var(--muted-foreground);
  font: var(--study-font-meta);
}
.method-status {
  display: inline-block;
  margin-inline-start: 0.6rem;
}
.aspect-list {
  list-style: none;
  margin: 0.75rem 0 0;
  padding: 0;
  container-type: inline-size;
}
.aspect-row {
  display: grid;
  grid-template-columns: minmax(0, 1fr) auto auto;
  align-items: baseline;
  gap: 0.5rem 0.65rem;
  padding-block: 0.8rem;
  border-top: 1px solid var(--border);
  font: var(--study-font-ui);
}
.condition,
.aspect-description {
  display: block;
  color: var(--muted-foreground);
  line-height: 1.55;
}
.aspect-description {
  grid-column: 1 / -1;
  grid-row: 2;
}
.aspect-description ol {
  margin-block: 0.4rem 0;
  padding-inline-start: 1.4rem;
}
.aspect-row > :deep(button) {
  grid-column: 3;
  grid-row: 1;
}
@container (max-width: 16rem) {
  .aspect-row {
    grid-template-columns: 1fr auto;
  }
  .aspect-row > :deep(button) {
    grid-column: 1 / -1;
    grid-row: auto;
    justify-self: start;
  }
}
</style>
