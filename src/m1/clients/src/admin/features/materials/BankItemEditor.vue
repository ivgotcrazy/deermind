<script setup lang="ts">
// 题面独立于判定依据。小问标识及原图引用在修订时保持稳定。
import BankSourceClips from './BankSourceClips.vue';
import { hasQuestionClip, imageStatus } from './modelEditing';
import { ref, toRaw, computed } from 'vue';
import {
  ElButton,
  ElMessageBox,
  ElDialog,
  ElForm,
  ElFormItem,
  ElInput,
  ElOption,
  ElRadio,
  ElRadioGroup,
  ElSelect,
} from 'element-plus';
import type { BookSession, BookTypes } from '../../../shared/book/editions';

type Content = BookTypes['BankItemView']['content'];
const props = defineProps<{
  content: Content;
  busy: boolean;
  error: string;
  revising: boolean;
  book?: string | null;
  session: BookSession;
  title: string;
}>();
const emit = defineEmits<{ close: []; page: [string]; save: [Content, string] }>();
const initial = structuredClone(toRaw(props.content));
const form = ref({
  ...initial,
  units: initial.units ?? [],
  solutions: initial.solutions ?? [],
  missing_materials: initial.missing_materials ?? [],
});
const note = ref('');
// 保存前后的比较都采用实际提交格式，忽略空材料行和答案外侧空白。
function normalized() {
  return {
    ...form.value,
    missing_materials: form.value.missing_materials.map((g) => g.trim()).filter(Boolean),
    units: form.value.units.map((u) => ({ ...u, answer_basis: u.answer_basis?.trim() || null })),
  };
}
const baseline = JSON.stringify(normalized());
const changed = computed(() => JSON.stringify(normalized()) !== baseline);
const multiple = computed(() => form.value.units.length > 1);
const problem = computed(() => {
  const { title, statement, units, solutions } = form.value;
  if (!title.trim() || !statement.trim()) return '请填写题目名称和题干。';
  const keys = new Set(units.map((u) => u.key));
  if (!units.length || keys.size !== units.length || units.some((u) => !u.key.trim()))
    return '小问标识冲突，请重新打开题目。';
  const blank = units.findIndex((u) => !u.prompt.trim());
  if (multiple.value && blank >= 0)
    return '请填写第 ' + (blank + 1) + ' 问，把各问共用的条件留在题干。';
  if (solutions.some((s) => !s.content.trim())) return '请填写解题过程或移除空解法。';
  if (solutions.some((s) => s.unit_keys?.some((k) => !keys.has(k))))
    return '请重新指定解法适用的小问。';
  if (form.value.missing_materials.some((g) => !g.trim())) return '请说明缺失的材料或移除空白项。';
  if (props.revising && !changed.value) return '题目内容尚未变化。';
  return '';
});
async function close() {
  if (props.busy) return;
  if (changed.value || note.value.trim()) {
    try {
      await ElMessageBox.confirm('尚未保存的内容将丢失。', '放弃本次修改？', {
        confirmButtonText: '放弃修改',
        cancelButtonText: '继续编辑',
      });
    } catch {
      return;
    }
  }
  emit('close');
}
function referenced(key: string) {
  const { source, solutions } = form.value;
  if (source.kind === 'textbook' && source.clips?.some((c) => c.unit_key === key))
    return '已绑定教材原图，请保留本问。';
  if (solutions.some((s) => s.unit_keys?.includes(key))) return '请先调整下方解法的适用小问。';
  return '';
}
async function removeUnit(i: number) {
  const u = form.value.units[i];
  if (!u || referenced(u.key)) return;
  if (u.prompt || u.answer_basis) {
    try {
      await ElMessageBox.confirm('本问及判定依据将一起移除。', '移除第 ' + (i + 1) + ' 问？', {
        confirmButtonText: '移除',
        cancelButtonText: '取消',
      });
    } catch {
      return;
    }
  }
  form.value.units.splice(i, 1);
}
const origin = { teacher: '教师编写', textbook: '教材原解', system: '系统补充' };
function addUnit() {
  form.value.units.push({ key: crypto.randomUUID(), prompt: '', answer_basis: null });
}
function save() {
  if (problem.value || props.busy) return;
  emit(
    'save',
    normalized(),
    note.value.trim() || (props.revising ? '修订题目内容' : '收录课程题目'),
  );
}
</script>
<template>
  <ElDialog
    :model-value="true"
    append-to-body
    :title="title"
    class="bank-review-dialog item-editor"
    align-center
    :width="
      book && form.source.kind === 'textbook' && form.source.clips?.length
        ? 'min(1040px,96vw)'
        : 'min(680px,96vw)'
    "
    :close-on-click-modal="false"
    :before-close="close"
  >
    <div class="editor-grid">
      <ElForm label-position="top" :disabled="busy">
        <ElButton
          v-if="book && form.source.kind === 'textbook' && !form.source.clips?.length"
          link
          type="primary"
          @click="emit('page', '')"
          >查看教材原页</ElButton
        >
        <ElFormItem required label="题目名称"
          ><ElInput v-model="form.title" placeholder="便于检索的简短名称"
        /></ElFormItem>
        <ElFormItem required :label="multiple ? '共用题干' : '题干（学生可见）'"
          ><ElInput v-model="form.statement" type="textarea" :autosize="{ minRows: 3, maxRows: 9 }"
        /></ElFormItem>
        <p v-if="multiple">每次供题只展示共用题干和所选小问。请将各问的提问分别填在下方。</p>
        <section v-for="(unit, i) in form.units" :key="unit.key" class="unit">
          <header v-if="multiple">
            <strong>第 {{ i + 1 }} 问</strong
            ><ElButton link type="danger" :disabled="!!referenced(unit.key)" @click="removeUnit(i)"
              >移除本问</ElButton
            >
          </header>
          <p v-if="multiple && referenced(unit.key)">{{ referenced(unit.key) }}</p>
          <ElFormItem
            v-if="multiple || initial.units?.[0]?.prompt || unit.prompt"
            :label="multiple ? '第 ' + (i + 1) + ' 问题目' : '补充提问'"
            :required="multiple"
          >
            <ElInput
              v-model="unit.prompt"
              type="textarea"
              placeholder="仅填写这一问，不重复共用条件"
            />
          </ElFormItem>
          <ElFormItem label="答案或判定依据"
            ><ElInput
              :model-value="unit.answer_basis ?? ''"
              type="textarea"
              placeholder="仅教师可见。写明正确答案或判分要点，用于评价。"
              @update:model-value="unit.answer_basis = $event || null"
          /></ElFormItem>
          <ElFormItem v-if="hasQuestionClip(form, unit.key)" label="教材原图用途">
            <ElRadioGroup
              :model-value="unit.requires_source_image ?? undefined"
              :aria-label="multiple ? '第 ' + (i + 1) + ' 问原图用途' : '原图用途'"
              @update:model-value="unit.requires_source_image = $event === true"
            >
              <ElRadio :value="false">仅供对照原文</ElRadio>
              <ElRadio :value="true">作答需要原图</ElRadio>
            </ElRadioGroup>
          </ElFormItem>
          <p v-if="imageStatus(form, unit.key) === 'required'" class="warning">
            本问作答需要图表，暂不能供选。若补齐了文字条件，请同时核对题面中的读图要求。
          </p>
        </section>
        <ElButton @click="addUnit">{{ multiple ? '添加小问' : '拆成多个小问' }}</ElButton>
        <h3>解题过程与材料</h3>
        <p>解法用于讲解，可选填。判分依据请填在对应题目下。</p>
        <fieldset v-for="(solution, i) in form.solutions" :key="i">
          <legend>题内解法 {{ i + 1 }}</legend>
          <ElFormItem label="来源"
            ><ElSelect v-model="solution.origin"
              ><ElOption
                v-for="(label, key) in origin"
                :key="key"
                :value="key"
                :label="label" /></ElSelect
          ></ElFormItem>
          <ElFormItem label="解题过程"
            ><ElInput v-model="solution.content" type="textarea"
          /></ElFormItem>
          <ElFormItem v-if="multiple" label="适用小问"
            ><ElSelect v-model="solution.unit_keys" multiple placeholder="整题"
              ><ElOption
                v-for="unit in form.units"
                :key="unit.key"
                :value="unit.key ?? 'whole'"
                :label="unit.prompt || '未填写的小问'" /></ElSelect
          ></ElFormItem>
          <ElButton @click="form.solutions.splice(i, 1)">移除解法</ElButton>
        </fieldset>
        <ElButton
          @click="
            form.solutions.push({ content: '', origin: 'teacher', kc_refs: [], unit_keys: [] })
          "
          >添加题内解法</ElButton
        >
        <section v-for="(_, i) in form.missing_materials" :key="i">
          <ElFormItem label="待补材料"
            ><ElInput v-model="form.missing_materials[i]" type="textarea"
          /></ElFormItem>
          <ElButton link @click="form.missing_materials.splice(i, 1)">已补齐，移除此项</ElButton>
        </section>
        <ElButton @click="form.missing_materials.push('')">登记缺失材料</ElButton>
        <ElFormItem label="备注（选填）"><ElInput v-model="note" /></ElFormItem>
      </ElForm>
      <aside v-if="book && form.source.kind === 'textbook' && form.source.clips?.length">
        <strong>教材原文对照</strong>
        <BankSourceClips
          :source="form.source"
          :units="form.units"
          :solutions="form.solutions"
          :book="book"
          :session="session"
          @page="emit('page', $event)"
        />
      </aside>
    </div>
    <template #footer
      ><div class="foot">
        <p v-if="error" role="alert">{{ error }}</p>
        <p v-else>
          {{
            problem ||
            (revising ? '保存为新版本，原供选版继续生效。' : '保存后可核对题面、材料与判定依据。')
          }}
        </p>
        <ElButton :disabled="busy" @click="close">取消</ElButton>
        <ElButton type="primary" :loading="busy" :disabled="!!problem" @click="save">{{
          revising ? '保存新版本' : '保存待核验题目'
        }}</ElButton>
      </div></template
    >
  </ElDialog>
</template>
<style scoped>
.editor-grid:has(aside) {
  display: grid;
  grid-template-columns: minmax(0, 3fr) minmax(0, 2fr);
  gap: 24px;
}
aside {
  position: sticky;
  top: 0;
  align-self: start;
  max-height: 64vh;
  overflow: auto;
  background: var(--el-fill-color-lighter);
  padding: 14px;
}
@media (max-width: 760px) {
  .editor-grid:has(aside) {
    display: block;
  }
  aside {
    position: static;
    margin-top: 16px;
  }
}
.foot,
header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 8px;
}
.foot p {
  margin-right: auto;
  text-align: left;
}
.foot .el-button {
  margin: 0;
}
p {
  margin: 5px 0;
  color: var(--el-text-color-regular);
  line-height: 1.6;
  font-size: 13px;
}
h3 {
  font-size: 15px;
  border-top: 1px solid var(--el-border-color-lighter);
  margin: 20px 0 6px;
  padding-top: 16px;
}
.warning {
  color: var(--el-color-warning-dark-2);
}
.unit + .unit {
  margin-top: 16px;
  border-top: 1px solid var(--el-border-color-lighter);
  padding-top: 12px;
}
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
