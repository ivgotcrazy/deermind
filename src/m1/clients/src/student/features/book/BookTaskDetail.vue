<script setup lang="ts">
// 在教材任务中对照方法、前置任务和目标评价，并提供学习入口。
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
  const teaching = props.book.extraction.teaching;
  return teaching && !Array.isArray(teaching) && props.task.task_ref.version === 1
    ? teaching.tasks.find((t) => t.key === props.book.model_keys?.[props.task.task_ref.object_id])
    : undefined;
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
    return [{ item, aspects, decision }];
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
    <p v-if="model?.expected_output"><strong>任务目标</strong> {{ model.expected_output }}</p>
    <p v-if="model?.completion_conditions">
      <strong>必备要求</strong> {{ model.completion_conditions }}
    </p>
    <section v-if="task.method_refs.length || dependencies.length">
      <h4 v-if="task.method_refs.length">完成方法</h4>
      <div v-if="task.method_refs.length > 1" class="method-picks">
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
      <h5 v-if="task.method_refs.length === 1">
        {{
          task.method_names[task.method_refs.findIndex((r) => method && sameVersion(method, r))] ||
          '暂无方法'
        }}
      </h5>
      <p v-if="definition?.steps">{{ definition.steps }}</p>
      <p v-if="definition?.rationale"><strong>思路</strong> {{ definition.rationale }}</p>
      <p v-if="definition?.applicability">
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
      <div v-for="{ item, aspects, decision } in requirements" :key="item.item_id">
        <p v-if="item.title !== task.name">{{ item.title }}</p>
        <small
          >{{ adoption.snapshot.target_title
          }}{{ item.method_mode ? ' · ' + modes[item.method_mode] : '' }}</small
        >
        <span v-if="decision" class="method-status"> {{ attainment(decision) }}</span>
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
              <small v-for="(v, k) in a.condition_values" :key="k" class="condition"
                >{{ k }} · {{ v }}</small
              >
            </div>
            <span
              class="state"
              :data-state="outcome?.readiness === 'unprepared' ? 'unprepared' : outcome?.attainment"
              >{{ attainment(outcome) }}</span
            >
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
.condition {
  display: block;
}
@container (max-width: 16rem) {
  .aspect-row {
    grid-template-columns: 1fr auto;
  }
  .aspect-row > button {
    grid-column: 1 / -1;
    justify-self: start;
  }
}
</style>
