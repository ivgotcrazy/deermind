<script setup lang="ts">
// 题面独立于判定依据。小问标识及原图引用在修订时保持稳定。
import BankSourceClips from './BankSourceClips.vue';
import { hasQuestionClip, imageStatus } from './modelEditing';
import { ref, toRaw, computed } from 'vue';
import BookClipEditor from './BookClipEditor.vue';
import type { PageClip } from './bookOutline';
import type { Edition } from '../../../shared/book/editions';
import { post } from '../../../shared/api/http';

import {
  ElButton,
  ElCheckbox,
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
  courseId: string;
  edition?: Edition;
}>();
const emit = defineEmits<{ close: []; page: [string]; save: [Content, string] }>();
const initial = structuredClone(toRaw(props.content));
const form = ref({
  ...initial,
  pictures: initial.pictures ?? [],
  units: initial.units ?? [],
  solutions: initial.solutions ?? [],
  missing_materials: initial.missing_materials ?? [],
});
const note = ref('');
const clip = ref<PageClip>();
const adjusting = ref<number>();
const cropError = ref('');
const cropping = ref(false);
const picUsage = ref<'required' | 'optional' | 'canvas'>('required');
const owner = ref('');
const caption = ref('');
function adjust(i: number) {
  const pic = form.value.pictures[i];
  clip.value = pic
    ? { page_id: pic.page_id, box: [pic.box[0]!, pic.box[1]!, pic.box[2]!, pic.box[3]!] }
    : undefined;
  picUsage.value = pic?.usage ?? 'required';
  owner.value = pic?.unit_key ?? '';
  caption.value = pic?.description ?? '';
  adjusting.value = i;
  cropError.value = '';
}
async function applyCrop() {
  const at = adjusting.value,
    region = clip.value;
  if (at === undefined || !region || cropping.value || initial.source.kind !== 'textbook') return;
  cropping.value = true;
  cropError.value = '';
  try {
    const jpeg = await post(
      '/api/m1/courses/{course_id}/items/crop',
      { tree_id: initial.source.tree_id, page_id: region.page_id, box: region.box },
      { session: props.session, params: { course_id: props.courseId } },
    );
    form.value.pictures.splice(at, 1, {
      ...region,
      jpeg,
      unit_key: owner.value || null,
      description: caption.value.trim() || '教材配图',
      usage: picUsage.value,
    });
    if (picUsage.value === 'canvas') {
      const target = form.value.units.find((u) => u.key === owner.value);
      if (target) target.draw = true;
    }
    adjusting.value = undefined;
  } catch {
    cropError.value = '请检查选区及原页后重试。';
  } finally {
    cropping.value = false;
  }
}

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
  if (!title.trim() || (!statement.trim() && units.some((u) => !u.prompt.trim())))
    return '请填写题目名称和完整设问。';
  if (adjusting.value !== undefined) return '请先确认或取消配图调整。';
  if (
    form.value.pictures.some(
      (p) => p.usage === 'canvas' && !units.some((u) => u.key === p.unit_key && u.draw),
    )
  )
    return '作答底图须绑定到需画图的小问。';
  if (
    form.value.structured &&
    units.some((u) => u.prompt.trim() && statement.includes(u.prompt.trim()))
  )
    return '请从公共题干中移除重复的设问。';
  const keys = new Set(units.map((u) => u.key));
  if (!units.length || keys.size !== units.length || units.some((u) => !u.key.trim()))
    return '小问标识冲突，请重新打开题目。';
  const blank = units.findIndex((u) => !u.prompt.trim());
  if (blank >= 0) return '请填写第 ' + (blank + 1) + ' 问，把各问共用的条件留在题干。';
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
  if (
    form.value.units.some((u) => u.depends_on?.includes(key)) ||
    form.value.pictures.some((p) => p.unit_key === key)
  )
    return '请先调整引用本问的前问关系或配图。';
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
  form.value.units.push({ key: crypto.randomUUID(), draw: false, prompt: '', answer_basis: null });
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
        <ElFormItem label="公共题干（选填）"
          ><ElInput v-model="form.statement" type="textarea" :autosize="{ minRows: 3, maxRows: 9 }"
        /></ElFormItem>
        <p>只填写背景和共用条件。设问请填在下方，单问也需单独填写。</p>
        <section v-for="(unit, i) in form.units" :key="unit.key" class="unit">
          <header v-if="multiple">
            <strong>第 {{ i + 1 }} 问</strong
            ><ElButton link type="danger" :disabled="!!referenced(unit.key)" @click="removeUnit(i)"
              >移除本问</ElButton
            >
          </header>
          <p v-if="multiple && referenced(unit.key)">{{ referenced(unit.key) }}</p>
          <ElFormItem
            v-if="form.structured || multiple || initial.units?.[0]?.prompt || unit.prompt"
            :label="multiple ? '第 ' + (i + 1) + ' 问题目' : '设问与作答要求'"
            required
          >
            <ElInput
              v-model="unit.prompt"
              type="textarea"
              placeholder="仅填写这一问，不重复共用条件"
            />
          </ElFormItem>
          <template v-if="form.structured">
            <ElFormItem v-if="i > 0" label="作答需要先完成哪些问题"
              ><ElSelect v-model="unit.depends_on" multiple clearable placeholder="可独立作答"
                ><ElOption
                  v-for="(prev, n) in form.units.slice(0, i)"
                  :key="prev.key"
                  :label="'第 ' + (n + 1) + ' 问'"
                  :value="prev.key" /></ElSelect
            ></ElFormItem>
            <ElCheckbox v-model="unit.draw">需要画图作答</ElCheckbox>
            <ElCheckbox v-if="form.source.kind === 'textbook'" v-model="unit.requires_source_image!"
              >依赖必要配图</ElCheckbox
            >
            <ElFormItem label="参考答案"
              ><ElInput
                :model-value="unit.answer ?? ''"
                type="textarea"
                @update:model-value="
                  unit.answer = $event || null;
                  unit.answer_origin = 'teacher';
                "
            /></ElFormItem>
          </template>
          <ElFormItem :label="form.structured ? '判定依据' : '答案或判定依据'"
            ><ElInput
              :model-value="unit.answer_basis ?? ''"
              type="textarea"
              placeholder="仅教师可见。写明正确答案或判分要点，用于评价。"
              @update:model-value="unit.answer_basis = $event || null"
          /></ElFormItem>
          <ElFormItem
            v-if="!form.structured && hasQuestionClip(form, unit.key)"
            label="教材原图用途"
          >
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
            本问尚缺必要配图，请核对题面和配图。
          </p>
        </section>
        <ElButton @click="addUnit">{{ multiple ? '添加小问' : '拆成多个小问' }}</ElButton>
        <h3>解题过程与材料</h3>
        <p>解法用于讲解，核验前请逐问检查答案与判据。</p>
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
      <aside v-if="book && form.source.kind === 'textbook'">
        <template v-if="form.structured && edition">
          <h3>学生配图</h3>
          <div v-for="(pic, n) in form.pictures" :key="n">
            <img
              :src="'data:image/jpeg;base64,' + pic.jpeg"
              alt="当前题图"
              style="max-width: 100%; max-height: 150px; display: block"
            /><span>{{ pic.description }}</span>
            <ElButton link type="primary" :disabled="adjusting !== undefined" @click="adjust(n)"
              >调整配图</ElButton
            >
            <ElButton
              link
              type="danger"
              :disabled="adjusting !== undefined"
              @click="form.pictures.splice(n, 1)"
              >移除</ElButton
            >
          </div>
          <ElButton v-if="adjusting === undefined" @click="adjust(form.pictures.length)"
            >添加配图</ElButton
          >
          <template v-if="adjusting !== undefined">
            <BookClipEditor
              v-model="clip"
              adjust
              :edition="edition"
              :session="session"
              :pages="form.source.page_ids"
            />
            <ElSelect v-model="picUsage" aria-label="图片用途"
              ><ElOption value="required" label="必要素材" /><ElOption
                value="optional"
                label="辅助素材" /><ElOption value="canvas" label="作答底图"
            /></ElSelect>
            <ElSelect v-model="owner" aria-label="配图归属"
              ><ElOption value="" label="公共题干" /><ElOption
                v-for="(u, n) in form.units"
                :key="u.key"
                :value="u.key"
                :label="'第 ' + (n + 1) + ' 问'"
            /></ElSelect>
            <ElInput v-model="caption" placeholder="配图说明，仅管理员可见" />
            <ElButton :disabled="cropping" @click="adjusting = undefined">取消调整</ElButton>
            <ElButton
              type="primary"
              :loading="cropping"
              :disabled="!clip || (picUsage === 'canvas' && !owner)"
              @click="applyCrop"
              >确认配图</ElButton
            >
          </template>
          <p v-if="cropError">{{ cropError }}</p>
        </template>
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
            (revising
              ? '保存后暂停供题，重新核验通过后可再次选用。'
              : '保存后可核对题面、材料与判定依据。')
          }}
        </p>
        <ElButton :disabled="busy" @click="close">取消</ElButton>
        <ElButton type="primary" :loading="busy" :disabled="!!problem" @click="save">{{
          revising ? '保存修订' : '保存题目'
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
