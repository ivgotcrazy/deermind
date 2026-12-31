<script setup lang="ts">
// 工作台按同版任务身份编辑三种独立关系，保留改绑后有冲突的输入供人工处置。
import { computed, ref } from 'vue';
import {
  ElButton,
  ElCollapse,
  ElCollapseItem,
  ElInput,
  ElOption,
  ElRadio,
  ElRadioGroup,
  ElSelect,
} from 'element-plus';
import {
  blockedPrerequisites,
  dependents,
  knowledgeTasks,
  type Model,
  type Selection,
  type Task,
} from './modelEditing';

const props = defineProps<{
  model: Model;
  original?: Task;
  editing: boolean;
  fixedCore: boolean;
  sources: { id: string; label: string }[];
  reviewTitles: string[];
}>();
const task = defineModel<Task>({ required: true });
const emit = defineEmits<{ open: [Selection]; source: [string] }>();
const panel = ref<HTMLElement>();
const direct = computed(() =>
  props.model.knowledge.find((k) => k.key === task.value.knowledge_key),
);
const oldCore = computed(() =>
  props.model.knowledge.find((k) => k.key === props.original?.knowledge_key),
);
const changed = computed(
  () =>
    props.original &&
    (task.value.knowledge_key !== props.original.knowledge_key ||
      task.value.task_type !== props.original.task_type),
);
const owners = computed(() => dependents(props.model, task.value));
const blocked = computed(() => blockedPrerequisites(props.model, task.value));
const sourcesById = computed(() => new Map(props.sources.map((n) => [n.id, n.label])));
const coreIssue = computed(() => {
  const t = task.value;
  const issues: string[] = [];
  if (t.task_type === 'knowledge_understanding' && !direct.value)
    issues.push('请选择本版直接考查的核心知识。');
  if (t.task_type === 'knowledge_application') {
    if (t.knowledge_key) issues.push('知识运用任务没有核心知识，请明确移除直接考查关系。');
  }
  if (
    direct.value &&
    knowledgeTasks(props.model, direct.value.key).direct.some((row) => row.key !== t.key)
  )
    issues.push('该知识已有理解任务，请在知识详情中编辑对应任务。');
  if (oldCore.value && !knowledgeTasks(props.model, oldCore.value.key).direct.length)
    issues.push('请保留「' + oldCore.value.name + '」的理解任务，或从知识详情一并移除。');
  return issues.join(' ');
});

const groups = computed(() => {
  const t = task.value;
  const related = t.related_knowledge.map((r) => ({ key: r.knowledge_key, link: r }));
  const prerequisites = t.prerequisites.map((r) => ({ key: r.task_key, link: r }));
  return [
    {
      name: '关联知识',
      kind: 'knowledge',
      items: related,
      options: props.model.knowledge.map((k) => ({
        key: k.key,
        name: k.name,
        issue: k.key === t.knowledge_key ? '已直接考查，不能重复关联' : '',
      })),
    },
    {
      name: '前置任务',
      kind: 'tasks',
      items: prerequisites,
      options: props.model.tasks.map((item) => ({
        key: item.key,
        name: item.name,
        issue: blocked.value.get(item.key) ?? '',
      })),
    },
  ] as const;
});
type Group = (typeof groups.value)[number];

function update(group: Group, keys: string[]) {
  const t = task.value;
  if (group.kind === 'knowledge')
    t.related_knowledge = keys.map(
      (knowledge_key) =>
        t.related_knowledge.find((r) => r.knowledge_key === knowledge_key) ?? {
          knowledge_key,
          reason: '',
          source_nodes: [],
        },
    );
  else
    t.prerequisites = keys.map(
      (task_key) =>
        t.prerequisites.find((r) => r.task_key === task_key) ?? {
          task_key,
          reason: '',
          source_nodes: [],
        },
    );
}

function issue(group: Group, item: Group['items'][number]) {
  const target = group.options.find((o) => o.key === item.key);
  if (!target) return '本版未找到该引用，请移除后重新选择。';
  if (target.issue) return target.issue;
  if (group.items.filter((r) => r.key === item.key).length > 1) return '引用重复，请保留一项。';
  if (!item.link.reason.trim()) return '请填写教学理由。';
  // 旧版没有出处的前置只允许原样保留，改动目标或理由后必须补齐。
  if (!item.link.source_nodes?.length) {
    const legacy =
      group.kind === 'tasks' &&
      props.original?.prerequisites.some(
        (p) => p.task_key === item.key && p.reason === item.link.reason && !p.source_nodes?.length,
      );
    return legacy ? '' : '请至少选择一处教材依据。';
  }
  if (item.link.source_nodes.some((id) => !sourcesById.value.has(id)))
    return '教材依据已失效，请重新选择。';
  return '';
}

function validate() {
  const invalid =
    !!coreIssue.value ||
    groups.value.some((group) => group.items.some((item) => issue(group, item)));
  if (invalid) panel.value?.querySelector<HTMLElement>('[role=alert]')?.focus();
  return !invalid;
}
defineExpose({ validate });
</script>

<template>
  <section ref="panel" class="relationships" aria-label="任务关系">
    <h3>任务关系</h3>
    <ElRadioGroup v-if="editing && !fixedCore" v-model="task.task_type" aria-label="任务类型">
      <ElRadio value="knowledge_understanding">知识理解任务</ElRadio>
      <ElRadio value="knowledge_application">知识运用任务</ElRadio>
    </ElRadioGroup>
    <div class="group">
      <strong>直接考查</strong>
      <ElSelect
        v-if="editing && !fixedCore && task.task_type === 'knowledge_understanding'"
        v-model="task.knowledge_key"
        filterable
        aria-label="核心知识"
        placeholder="选择核心知识"
      >
        <ElOption v-for="k in model.knowledge" :key="k.key" :value="k.key" :label="k.name" />
      </ElSelect>
      <ElButton
        v-else-if="!editing && direct"
        link
        type="primary"
        @click="emit('open', { kind: 'knowledge', key: direct.key })"
        >{{ direct.name }}</ElButton
      >
      <span v-else>{{ direct?.name || (fixedCore ? '本次新建的知识' : '无') }}</span>
      <ElButton
        v-if="editing && task.task_type === 'knowledge_application' && task.knowledge_key"
        type="danger"
        link
        @click="task.knowledge_key = null"
        >移除直接考查关系</ElButton
      >
      <template v-if="changed">
        <p v-if="oldCore">
          「{{ oldCore.name }}」调整后剩
          {{ knowledgeTasks(model, oldCore.key).direct.length }} 项直接考查任务。
        </p>
        <p v-if="direct && direct.key !== oldCore?.key">
          「{{ direct.name }}」调整后共
          {{ knowledgeTasks(model, direct.key).direct.length }} 项直接考查任务。
        </p>
        <p v-if="reviewTitles.length">受影响的核对项 · {{ reviewTitles.join('、') }}</p>
      </template>
      <p v-if="coreIssue" role="alert" tabindex="-1">{{ coreIssue }}</p>
    </div>
    <p>关联知识和前置任务仅供教学参考，不限制解法或学习顺序。</p>
    <section v-for="group in groups" :key="group.kind" class="group" :aria-label="group.name">
      <strong>{{ group.name }} · {{ group.items.length }}</strong>
      <ElSelect
        v-if="editing"
        :model-value="group.items.map((i) => i.key)"
        multiple
        filterable
        :aria-label="group.name"
        :placeholder="'搜索并选择' + group.name"
        @update:model-value="update(group, $event)"
      >
        <ElOption
          v-for="option in group.options"
          :key="option.key"
          :value="option.key"
          :label="option.name"
          :disabled="!!option.issue && !group.items.some((i) => i.key === option.key)"
        >
          {{ option.name }}{{ option.issue ? ' · ' + option.issue : '' }}
        </ElOption>
      </ElSelect>
      <span v-else-if="!group.items.length">无</span>
      <article v-for="item in group.items" :key="item.key">
        <template v-if="editing">
          <b>{{ group.options.find((o) => o.key === item.key)?.name || item.key }}</b>
          <ElInput
            v-model="item.link.reason"
            type="textarea"
            :aria-label="group.name + '教学理由'"
            placeholder="说明教材在这里重点要求运用的知识或预期具备的能力"
          />
          <ElSelect
            v-model="item.link.source_nodes"
            multiple
            filterable
            :aria-label="group.name + '教材依据'"
            placeholder="选择本版教材依据"
          >
            <ElOption
              v-for="source in sources"
              :key="source.id"
              :value="source.id"
              :label="source.label"
            />
          </ElSelect>
          <p v-if="issue(group, item)" role="alert" tabindex="-1">{{ issue(group, item) }}</p>
        </template>
        <template v-else>
          <ElButton
            link
            type="primary"
            :disabled="!group.options.some((o) => o.key === item.key)"
            @click="emit('open', { kind: group.kind, key: item.key })"
            >{{
              group.options.find((o) => o.key === item.key)?.name || '引用已失效 · ' + item.key
            }}</ElButton
          >
          <span>{{ item.link.reason }}</span>
          <small v-if="!item.link.source_nodes?.length">未记录教材依据</small>
        </template>
        <ElButton
          v-for="id in item.link.source_nodes"
          :key="id"
          link
          type="primary"
          :disabled="!sourcesById.has(id)"
          @click="emit('source', id)"
          >{{ sourcesById.get(id) || '依据已失效' }}</ElButton
        >
      </article>
    </section>
    <ElCollapse v-if="!editing" :key="task.key">
      <ElCollapseItem :title="'将此项作为前置的任务 · ' + owners.length">
        <span v-if="!owners.length">暂无</span>
        <article v-for="owner in owners" :key="owner.key">
          <ElButton link type="primary" @click="emit('open', { kind: 'tasks', key: owner.key })">{{
            owner.name
          }}</ElButton>
          {{ owner.prerequisites.find((r) => r.task_key === task.key)?.reason }}
        </article>
      </ElCollapseItem>
    </ElCollapse>
  </section>
</template>
<style scoped>
.relationships {
  margin: 20px 0;
  line-height: 1.6;
  overflow-wrap: anywhere;
}
h3 {
  font-size: 16px;
}
.group,
article {
  display: grid;
  grid-template-columns: minmax(0, 1fr);
  justify-items: start;
  gap: 8px;
  margin: 14px 0;
}
article {
  width: 100%;
  border-left: 2px solid var(--el-border-color-lighter);
  padding-left: 12px;
  box-sizing: border-box;
  margin: 4px 0;
}
p,
small {
  color: var(--el-text-color-secondary);
  margin: 0;
}
[role='alert'] {
  color: var(--el-color-danger);
}
.relationships :deep(.el-button) {
  max-width: 100%;
  height: auto;
  margin: 0;
  line-height: 1.6;
  white-space: normal;
  text-align: left;
}
@media (max-width: 600px) {
  .relationships :deep(.el-button) {
    min-height: 40px;
  }
}
</style>
