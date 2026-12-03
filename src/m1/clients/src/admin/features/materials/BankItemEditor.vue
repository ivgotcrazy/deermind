<script setup lang="ts">
import { ref, toRaw, computed } from 'vue';
import { ElButton, ElDialog, ElForm, ElFormItem, ElInput, ElOption, ElSelect } from 'element-plus';
import type { BookTypes } from '../../../shared/book/editions';

type Content = BookTypes['BankItemView']['content'];
type KC = BookTypes['KnowledgeRef'];
const props = defineProps<{
  content: Content;
  knowledge: { ref: KC; name: string }[];
  busy: boolean;
  error: string;
  locked: boolean;
  title: string;
}>();
const emit = defineEmits<{ close: []; save: [Content, string] }>();
const initial = structuredClone(toRaw(props.content));
const form = ref({
  ...initial,
  units: initial.units ?? [],
  solutions: initial.solutions ?? [],
  missing_materials: initial.missing_materials ?? [],
});
const note = ref('');
const gaps = computed({
  get: () => form.value.missing_materials.join('\n'),
  set: (value: string) => {
    form.value.missing_materials = value
      .split('\n')
      .map((g) => g.trim())
      .filter(Boolean);
  },
});
const valid = computed(
  () =>
    !!form.value.title.trim() &&
    !!form.value.statement.trim() &&
    form.value.units.length > 0 &&
    form.value.units.every(
      (u) => u.key?.trim() && (form.value.units.length === 1 || u.prompt?.trim()),
    ) &&
    form.value.solutions.every((s) => s.content.trim()) &&
    !!note.value.trim(),
);
const origin = { teacher: '教师编写', textbook: '教材原解', system: '系统补充' };
const kcKey = (kc: KC) => kc.object_id + '/' + kc.version;
function addUnit() {
  form.value.units.push({ key: crypto.randomUUID(), prompt: '', answer_basis: null });
}
function save() {
  emit(
    'save',
    {
      ...form.value,
      units: form.value.units.map((u) => ({ ...u, answer_basis: u.answer_basis?.trim() || null })),
    },
    note.value.trim(),
  );
}
</script>
<template>
  <ElDialog :model-value="true" :title="title" width="min(760px,94vw)" @close="emit('close')">
    <ElForm label-position="top" :disabled="busy">
      <ElFormItem label="题目名称"><ElInput v-model="form.title" :readonly="locked" /></ElFormItem>
      <ElFormItem label="学生可见题干与素材"
        ><ElInput v-model="form.statement" type="textarea" :rows="3" :readonly="locked"
      /></ElFormItem>
      <fieldset v-for="(unit, i) in form.units" :key="i">
        <legend>作答单元 {{ i + 1 }}</legend>
        <ElFormItem label="单元标识"><ElInput v-model="unit.key" :readonly="locked" /></ElFormItem>
        <ElFormItem label="追加设问"
          ><ElInput
            v-model="unit.prompt"
            type="textarea"
            :readonly="locked"
            placeholder="整题可直接使用题干中的提问"
        /></ElFormItem>
        <ElFormItem label="答案或判定依据"
          ><ElInput
            :model-value="unit.answer_basis ?? ''"
            type="textarea"
            :readonly="locked"
            @update:model-value="unit.answer_basis = $event"
        /></ElFormItem>
        <ElButton v-if="!locked && form.units.length > 1" @click="form.units.splice(i, 1)"
          >移除本问</ElButton
        >
      </fieldset>
      <ElButton v-if="!locked" @click="addUnit">添加设问</ElButton>
      <fieldset v-for="(solution, i) in form.solutions" :key="i">
        <legend>题内解法 {{ i + 1 }}</legend>
        <ElFormItem label="来源"
          ><ElSelect v-model="solution.origin" :disabled="locked"
            ><ElOption
              v-for="(label, key) in origin"
              :key="key"
              :value="key"
              :label="label" /></ElSelect
        ></ElFormItem>
        <ElFormItem label="解题过程"
          ><ElInput v-model="solution.content" type="textarea" :readonly="locked"
        /></ElFormItem>
        <ElFormItem label="适用设问"
          ><ElSelect v-model="solution.unit_keys" multiple :disabled="locked" placeholder="整题"
            ><ElOption
              v-for="unit in form.units"
              :key="unit.key"
              :value="unit.key ?? 'whole'"
              :label="unit.prompt || '整题'" /></ElSelect
        ></ElFormItem>
        <ElFormItem label="使用的知识"
          ><ElSelect
            :model-value="(solution.kc_refs ?? []).map(kcKey)"
            multiple
            filterable
            :disabled="locked"
            @update:model-value="
              (keys: string[]) =>
                (solution.kc_refs = knowledge
                  .filter((k) => keys.includes(kcKey(k.ref)))
                  .map((k) => k.ref))
            "
            ><ElOption
              v-for="k in knowledge"
              :key="kcKey(k.ref)"
              :value="kcKey(k.ref)"
              :label="k.name" /></ElSelect
        ></ElFormItem>
        <ElButton v-if="!locked" @click="form.solutions.splice(i, 1)">移除解法</ElButton>
      </fieldset>
      <ElButton
        v-if="!locked"
        @click="form.solutions.push({ content: '', origin: 'teacher', kc_refs: [], unit_keys: [] })"
        >添加题内解法</ElButton
      >
      <ElFormItem label="尚缺材料（每行一项）"
        ><ElInput
          v-model="gaps"
          type="textarea"
          :readonly="locked"
          placeholder="请将需要补全的图表、题干或原页记在这里"
      /></ElFormItem>
      <ElFormItem label="此次修改或收录的理由"><ElInput v-model="note" /></ElFormItem>
    </ElForm>
    <p v-if="error" role="alert">{{ error }}</p>
    <template #footer
      ><ElButton @click="emit('close')">取消</ElButton
      ><ElButton type="primary" :loading="busy" :disabled="!valid" @click="save"
        >保存待核对版</ElButton
      ></template
    >
  </ElDialog>
</template>
<style scoped>
fieldset {
  border: 1px solid var(--el-border-color-light);
  margin: 18px 0 8px;
  border-radius: 5px;
  padding: 12px;
}
legend {
  font-weight: 600;
}
.el-form-item {
  margin: 12px 0;
}
[role='alert'] {
  color: var(--el-color-danger);
}
</style>
