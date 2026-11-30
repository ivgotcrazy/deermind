<script setup lang="ts">
// 编辑成员草稿中的方法、知识及前置任务关系，外层负责提交。
import { ElButton, ElCheckbox, ElInput, ElOption, ElSelect } from 'element-plus';
import { ref } from 'vue';
import type { KnowledgeRef, MemberRef, MemberRow, Prerequisite, SolutionRef, TaskRef } from './api';

const { kind, catalog, ownerId } = defineProps<{
  kind: 'task' | 'solution';
  catalog: MemberRow[];
  ownerId: string | null;
}>();
const methods = defineModel<SolutionRef[]>('methods', { required: true });
const knowledge = defineModel<KnowledgeRef[]>('knowledge', { required: true });
const prerequisites = defineModel<Prerequisite[]>('prerequisites', { required: true });
const choice = ref<MemberRef | null>(null);
const prerequisiteChoice = ref<TaskRef | null>(null);

function caption(reference: MemberRef) {
  const row = catalog.find((item) => item.object_ref.object_id === reference.object_id);
  return `${row?.name ?? reference.object_id} · v${reference.version}`;
}

function addChoice() {
  const selected = choice.value;
  if (
    selected?.kind === 'solution' &&
    !methods.value.some((ref) => ref.object_id === selected.object_id)
  ) {
    methods.value.push(selected);
  }
  if (
    selected?.kind === 'kc' &&
    !knowledge.value.some((ref) => ref.object_id === selected.object_id)
  ) {
    knowledge.value.push(selected);
  }
  choice.value = null;
}

// 取消方法关联时也要清理前置任务对它的限定，否则草稿会引用已移除的方法。
function removeMethod(index: number) {
  const [removed] = methods.value.splice(index, 1);
  for (const link of prerequisites.value) {
    link.method_refs = (link.method_refs ?? []).filter(
      (ref) => ref.object_id !== removed?.object_id,
    );
  }
}

function addPrerequisite() {
  const selected = prerequisiteChoice.value;
  if (
    selected &&
    !prerequisites.value.some((link) => link.task_ref.object_id === selected.object_id)
  ) {
    prerequisites.value.push({
      task_ref: selected,
      reason: '',
      applies_to: 'all',
      method_refs: [],
    });
  }
  prerequisiteChoice.value = null;
}

function toggleMethod(link: Prerequisite, method: SolutionRef, checked: boolean) {
  const present = link.method_refs ?? [];
  link.method_refs = checked
    ? [...present, method]
    : present.filter((ref) => ref.object_id !== method.object_id);
}
</script>

<template>
  <fieldset>
    <legend>{{ kind === 'task' ? '任务方法' : '直接知识成分' }}</legend>
    <ul v-if="(kind === 'task' ? methods : knowledge).length">
      <li
        v-for="(reference, index) in kind === 'task' ? methods : knowledge"
        :key="reference.object_id"
      >
        {{ caption(reference) }}
        <ElButton @click="kind === 'task' ? removeMethod(index) : knowledge.splice(index, 1)">
          取消关联
        </ElButton>
      </li>
    </ul>
    <label>
      {{ kind === 'task' ? '选择方法' : '选择知识成分' }}
      <ElSelect
        v-model="choice"
        value-key="object_id"
        clearable
        :value-on-clear="null"
        placeholder="请选择"
      >
        <template v-for="row in catalog" :key="row.object_ref.object_id">
          <ElOption
            v-if="row.object_ref.kind === (kind === 'task' ? 'solution' : 'kc')"
            :value="row.object_ref"
            :label="row.name + ' · v' + row.object_ref.version"
          />
        </template>
      </ElSelect>
    </label>
    <ElButton :disabled="!choice" @click="addChoice">
      {{ kind === 'task' ? '关联方法' : '关联知识成分' }}
    </ElButton>
  </fieldset>

  <fieldset v-if="kind === 'task'">
    <legend>先导任务</legend>
    <label>
      选择先导任务
      <ElSelect
        v-model="prerequisiteChoice"
        value-key="object_id"
        clearable
        :value-on-clear="null"
        placeholder="请选择"
      >
        <template v-for="row in catalog" :key="row.object_ref.object_id">
          <ElOption
            v-if="row.object_ref.kind === 'task' && row.object_ref.object_id !== ownerId"
            :value="row.object_ref"
            :label="row.name + ' · v' + row.object_ref.version"
          />
        </template>
      </ElSelect>
    </label>
    <ElButton :disabled="!prerequisiteChoice" @click="addPrerequisite">添加先导</ElButton>
    <fieldset v-for="(link, index) in prerequisites" :key="link.task_ref.object_id">
      <legend>{{ caption(link.task_ref) }}</legend>
      <label>先导理由 <ElInput v-model="link.reason" type="textarea" required :rows="2" /></label>
      <label>
        适用范围
        <ElSelect v-model="link.applies_to" @change="link.method_refs = []">
          <ElOption value="all" label="全部方法" />
          <ElOption value="specified" label="指定方法" />
        </ElSelect>
      </label>
      <template v-if="link.applies_to === 'specified'">
        <ElCheckbox
          v-for="method in methods"
          :key="method.object_id"
          class="choice"
          :model-value="link.method_refs?.some((ref) => ref.object_id === method.object_id)"
          @change="toggleMethod(link, method, Boolean($event))"
          >{{ caption(method) }}</ElCheckbox
        >
      </template>
      <ElButton @click="prerequisites.splice(index, 1)">取消先导</ElButton>
    </fieldset>
  </fieldset>
</template>

<style scoped>
fieldset {
  margin-block: 0.5rem;
  border: 1px solid var(--el-border-color);
}
label {
  display: grid;
  gap: 0.3rem;
  margin-block: 0.4rem;
}
.choice {
  display: flex;
  align-items: center;
}
ul {
  margin-block: 0.5rem;
  padding-inline-start: 1.4rem;
}
li {
  margin-block: 0.25rem;
}
</style>
