<script setup lang="ts">
// 题面独立于判定依据。小问标识及原图引用在修订时保持稳定。
import ResponseEditor from './ResponseEditor.vue';
import { classify, questionTypes } from '../../../shared/questionResponses';
import BankSourceClips from './BankSourceClips.vue';
import { hasQuestionClip, imageStatus } from './modelEditing';
import { ref, toRaw, computed, watch, nextTick } from 'vue';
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
  answersOnly: boolean;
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
  units: (initial.units ?? []).map((u) => ({
    ...u,
    responses: u.responses ?? [],
    answer_key: u.answer_key ?? {},
    solutions: u.solutions ?? [],
  })),
  missing_materials: initial.missing_materials ?? [],
});
const type = computed(() => classify(form.value.units));
const editor = ref<HTMLElement>();
const tabs = ['题面与作答', '答案与解法', '配图与材料'] as const;
const tab = ref(0);
function selectTab(index: number) {
  tab.value = index;
  editor.value?.parentElement?.scrollTo(0, 0);
}
async function locateIssue(message: string) {
  selectTab(
    /解题过程|答案|判定依据|solutions|answer/.test(message)
      ? 1
      : /配图|材料|底图/.test(message)
        ? 2
        : 0,
  );
  await nextTick();
  const unit = message.match(/units\[?(?:\.)?(\d+)/)?.[1];
  const n = unit === undefined ? Number(message.match(/第\s*(\d+)\s*问/)?.[1]) - 1 : Number(unit);
  if (!Number.isInteger(n)) {
    const section = editor.value;
    const field = section?.querySelector<HTMLElement>(
      tab.value === 2 ? 'input,textarea' : form.value.title.trim() ? '.unit textarea' : 'input',
    );
    field?.focus();
    return;
  }
  const row = editor.value?.querySelector<HTMLElement>('[data-unit-index="' + n + '"]');
  const item = message.match(/responses\[?(?:\.)?(\d+)/)?.[1];
  const j = item === undefined ? Number(message.match(/作答项\s*(\d+)/)?.[1]) - 1 : Number(item);
  const area = row?.querySelector<HTMLElement>('[data-item-index="' + j + '"]') ?? row;
  const option = message.match(/options\[?(?:\.)?(\d+)/)?.[1];
  const k =
    option === undefined
      ? (message.match(/选项\s*([A-Z])/)?.[1]?.charCodeAt(0) ?? 0) - 65
      : Number(option);
  const field = area?.querySelector<HTMLElement>('[data-option-index="' + k + '"] input') ?? area;
  field?.scrollIntoView({ block: 'center' });
  field?.focus({ preventScroll: true });
}
watch(
  () => props.error,
  (message) => {
    if (message) void locateIssue(message);
  },
);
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
  clip.value =
    pic && 'page_id' in pic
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
    question_type: type.value,
    missing_materials: form.value.missing_materials.map((g) => g.trim()).filter(Boolean),
    units: form.value.units.map((u) => ({ ...u, answer_basis: u.answer_basis?.trim() || null })),
  };
}
const baseline = JSON.stringify(normalized());
const changed = computed(() => JSON.stringify(normalized()) !== baseline);
const multiple = computed(() => form.value.units.length > 1);
const problem = computed(() => {
  const { title, statement, units } = form.value;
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
    !props.answersOnly &&
    form.value.structured &&
    units.some((u) => u.prompt.trim() && statement.includes(u.prompt.trim()))
  )
    return '请从公共题干中移除重复的设问。';
  const keys = new Set(units.map((u) => u.key));
  if (!units.length || keys.size !== units.length || units.some((u) => !u.key.trim()))
    return '小问标识冲突，请重新打开题目。';
  const blank = units.findIndex((u) => !u.prompt.trim());
  if (blank >= 0) return '请填写第 ' + (blank + 1) + ' 问，把各问共用的条件留在题干。';
  for (const [i, unit] of units.entries()) {
    const label = '第 ' + (i + 1) + ' 问';
    if (!unit.responses.length) return label + '尚未设置作答项。';
    if (unit.draw && !unit.responses.some((r) => r.kind === 'free'))
      return label + '画图需要自由作答项。';
    const slots = Array.from(unit.prompt.matchAll(/\{\{([\w-]+)\}\}/g), (m) => m[1]).sort();
    if (
      slots.join(',') !==
      unit.responses
        .filter((r) => r.kind === 'blank')
        .map((r) => r.key)
        .sort()
        .join(',')
    )
      return label + '的空位和填空项没有逐一对应。';
    for (const [j, item] of unit.responses.entries()) {
      const option = item.options?.findIndex((o) => !o.text.trim()) ?? -1;
      if (option >= 0)
        return (
          label +
          '作答项 ' +
          (j + 1) +
          ' 的选项 ' +
          String.fromCharCode(65 + option) +
          ' 缺少内容。'
        );
    }
    if (unit.solutions.some((s) => !s.content.trim()))
      return label + '请填写解题过程或移除空解法。';
  }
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
  const { source } = form.value;
  if (form.value.pictures.some((p) => p.unit_key === key)) return '请先调整引用本问的配图。';
  if (source.kind === 'textbook' && source.clips?.some((c) => c.unit_key === key))
    return '已绑定教材原图，请保留本问。';
  return '';
}
async function removeUnit(i: number) {
  const u = form.value.units[i];
  if (!u || referenced(u.key)) return;
  if (u.prompt || u.answer_basis || u.solutions.length || u.responses.length) {
    try {
      await ElMessageBox.confirm(
        '本问及作答项、答案和参考解法将一起移除。',
        '移除第 ' + (i + 1) + ' 问？',
        {
          confirmButtonText: '移除',
          cancelButtonText: '取消',
        },
      );
    } catch {
      return;
    }
  }
  form.value.units.splice(i, 1);
}
const origin = { teacher: '教师编写', textbook: '教材原解', system: '系统补充' };
function addUnit() {
  form.value.units.push({
    key: crypto.randomUUID(),
    draw: false,
    prompt: '',
    answer_basis: null,
    responses: [{ key: 'r1', kind: 'free', options: [] }],
    answer_key: {},
    solutions: [],
  });
}
const attempted = ref(false);
const issue = computed(() => props.error || (attempted.value ? problem.value : ''));
function save() {
  if (props.busy) return;
  attempted.value = true;
  if (problem.value) {
    void locateIssue(problem.value);
    return;
  }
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
    width="min(1000px,calc(100vw - 48px))"
    modal-class="bank-item-shade"
    :close-on-click-modal="false"
    :before-close="close"
    @opened="editor?.querySelector('input')?.focus()"
  >
    <div class="editor-nav" role="group" aria-label="题目编辑分区">
      <ElButton
        v-for="(label, i) in tabs"
        :key="label"
        link
        native-type="button"
        :aria-pressed="tab === i"
        @click="selectTab(i)"
      >
        {{ label
        }}{{
          i === 2 &&
          (form.missing_materials.length ||
            form.units.some((u) => imageStatus(form, u.key) === 'required'))
            ? ' · 待补'
            : ''
        }}
      </ElButton>
      <span
        >题型自动判定 <strong>{{ type ? questionTypes[type] : '待补充作答项' }}</strong></span
      >
    </div>
    <div ref="editor" class="editor-grid">
      <ElForm require-asterisk-position="right" label-position="top" :disabled="busy">
        <p v-if="answersOnly">
          题面已锁定。仅可补充逐问答案、解法和判定依据。题面有误时，请停用后另建题目。
        </p>
        <template v-if="tab === 0">
          <ElButton
            v-if="book && form.source.kind === 'textbook' && !form.source.clips?.length"
            link
            type="primary"
            @click="emit('page', '')"
            >查看教材原页</ElButton
          >
          <ElFormItem required label="题目名称"
            ><ElInput
              v-model="form.title"
              :readonly="answersOnly"
              placeholder="例如，根据身高关系求父母身高"
          /></ElFormItem>

          <ElFormItem label="公共题干（选填）"
            ><ElInput
              v-model="form.statement"
              :readonly="answersOnly"
              type="textarea"
              :autosize="{ minRows: 2, maxRows: 9 }"
              placeholder="只填写共用的背景和条件，设问放在各小问中"
          /></ElFormItem>
        </template>
        <template v-if="tab !== 2">
          <section
            v-for="(unit, i) in form.units"
            :key="unit.key"
            class="unit"
            :data-unit-index="i"
            tabindex="-1"
          >
            <header>
              <strong>第 {{ i + 1 }} 问</strong
              ><ElButton
                v-if="!answersOnly && multiple && tab === 0"
                link
                type="danger"
                :disabled="!!referenced(unit.key)"
                @click="removeUnit(i)"
                >移除本问</ElButton
              >
            </header>
            <p v-if="tab === 0 && !answersOnly && multiple && referenced(unit.key)">
              {{ referenced(unit.key) }}
            </p>
            <ElFormItem
              v-if="
                tab === 0 &&
                (form.structured || multiple || initial.units?.[0]?.prompt || unit.prompt)
              "
              :label="multiple ? '第 ' + (i + 1) + ' 问题目' : '设问与作答要求'"
              required
            >
              <ElInput
                v-model="unit.prompt"
                :readonly="answersOnly"
                type="textarea"
                placeholder="填写本问要学生完成的任务"
              />
            </ElFormItem>
            <p v-if="tab === 1">{{ unit.prompt }}</p>
            <template v-if="form.structured">
              <ResponseEditor
                v-model:items="unit.responses"
                v-model:answers="unit.answer_key"
                v-model:question="unit.prompt"
                :answers-only="answersOnly"
                :section="tab === 1 ? 'answers' : 'question'"
              >
                <ElCheckbox v-if="tab === 0" v-model="unit.draw" :disabled="answersOnly"
                  >需要画图作答</ElCheckbox
                >
                <ElCheckbox
                  v-if="tab === 0 && form.source.kind === 'textbook'"
                  v-model="unit.requires_source_image!"
                  :disabled="answersOnly"
                  >依赖必要配图</ElCheckbox
                >
              </ResponseEditor>
              <ElFormItem
                v-if="tab === 1"
                :label="
                  unit.responses.some((r) => ['free', 'blank'].includes(r.kind))
                    ? '参考答案'
                    : '补充说明（选填）'
                "
                ><ElInput
                  :model-value="unit.answer ?? ''"
                  type="textarea"
                  @update:model-value="
                    unit.answer = $event || null;
                    unit.answer_origin = 'teacher';
                  "
              /></ElFormItem>
            </template>
            <ElFormItem v-if="tab === 1" :label="form.structured ? '判定依据' : '答案或判定依据'"
              ><ElInput
                :model-value="unit.answer_basis ?? ''"
                type="textarea"
                placeholder="仅教师可见。写明正确答案或判分要点，用于评价。"
                @update:model-value="unit.answer_basis = $event || null"
            /></ElFormItem>
            <ElFormItem
              v-if="tab === 0 && !form.structured && hasQuestionClip(form, unit.key)"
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
            <template v-if="tab === 1">
              <fieldset v-for="(solution, j) in unit.solutions" :key="j">
                <legend>本问解法 {{ j + 1 }}</legend>
                <ElFormItem label="来源"
                  ><ElSelect v-model="solution.origin">
                    <ElOption
                      v-for="(label, key) in origin"
                      :key="key"
                      :label="label"
                      :value="key"
                    /> </ElSelect
                ></ElFormItem>
                <ElFormItem label="解题过程"
                  ><ElInput v-model="solution.content" type="textarea"
                /></ElFormItem>
                <ElButton link type="danger" @click="unit.solutions.splice(j, 1)"
                  >移除解法</ElButton
                >
              </fieldset>
              <ElButton
                @click="unit.solutions.push({ content: '', origin: 'teacher', kc_refs: [] })"
                >添加本问解法</ElButton
              >
            </template>
          </section>
          <ElButton v-if="tab === 0 && !answersOnly" aria-label="添加小问" @click="addUnit"
            >＋ 添加小问</ElButton
          > </template
        ><template v-else>
          <section v-for="(_, i) in form.missing_materials" :key="i">
            <ElFormItem label="待补材料"
              ><ElInput v-model="form.missing_materials[i]" type="textarea"
            /></ElFormItem>
            <ElButton link @click="form.missing_materials.splice(i, 1)">已补齐，移除此项</ElButton>
          </section>
          <ElButton v-if="!answersOnly" @click="form.missing_materials.push('')"
            >登记缺失材料</ElButton
          >
          <ElFormItem label="备注（选填）"
            ><ElInput
              v-model="note"
              type="textarea"
              maxlength="500"
              show-word-limit
              placeholder="仅管理员可见" /></ElFormItem
        ></template>
      </ElForm>
      <aside v-if="tab === 2 && book && form.source.kind === 'textbook'">
        <template v-if="form.structured && edition">
          <h3>学生配图</h3>
          <div v-for="(pic, n) in form.pictures" :key="n">
            <img
              :src="'data:image/jpeg;base64,' + pic.jpeg"
              alt="当前题图"
              style="max-width: 100%; max-height: 150px; display: block"
            /><span>{{ pic.description }}</span>
            <ElButton
              v-if="!answersOnly"
              link
              type="primary"
              :disabled="adjusting !== undefined"
              @click="adjust(n)"
              >调整配图</ElButton
            >
            <ElButton
              v-if="!answersOnly"
              link
              type="danger"
              :disabled="adjusting !== undefined"
              @click="form.pictures.splice(n, 1)"
              >移除</ElButton
            >
          </div>
          <ElButton
            v-if="!answersOnly && adjusting === undefined"
            @click="adjust(form.pictures.length)"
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
          :book="book"
          :session="session"
          @page="emit('page', $event)"
        />
      </aside>
    </div>
    <template #footer
      ><div class="foot">
        <p v-if="issue" role="alert">{{ issue }}</p>
        <p v-else>{{ revising ? '保存修订后需要重新核验。' : '保存后需通过核验才能供选。' }}</p>
        <ElButton v-if="issue" link @click="locateIssue(issue)">定位问题</ElButton>
        <ElButton :disabled="busy" @click="close">取消</ElButton>
        <ElButton type="primary" :loading="busy" @click="save">{{
          revising ? '保存修订' : '保存题目'
        }}</ElButton>
      </div></template
    >
  </ElDialog>
</template>
<style scoped>
:global(.bank-item-shade) {
  background-color: rgba(27, 46, 74, 0.34);
}
:global(.el-dialog.bank-review-dialog.item-editor) {
  border-radius: 10px;
  --el-component-size: 36px;
  --el-dialog-padding-primary: 20px;
  height: calc(100dvh - 48px);
  max-height: 900px;
}
:global(.item-editor .el-dialog__body) {
  flex: 1;
}
:global(.item-editor .el-dialog__title) {
  font-weight: 600;
}
:global(.item-editor .el-dialog__footer) {
  padding: 14px 20px;
}
.editor-grid:not(:has(aside)) {
  max-width: 712px;
  margin-inline: auto;
}
.editor-grid :deep(.el-form-item__label) {
  color: var(--el-text-color-primary);
  font-weight: 600;
}
.editor-grid :deep(.el-textarea__inner) {
  padding-block: 8px;
}
.editor-grid :deep(.el-input__wrapper:focus-within) {
  outline: 2px solid var(--el-color-primary);
  outline-offset: 2px;
}
@media (max-width: 1100px) {
  .editor-grid:not(:has(aside)) {
    max-width: none;
  }
  :global(.el-dialog.bank-review-dialog.item-editor) {
    --el-component-size: 40px;
  }
}
.editor-nav {
  position: sticky;
  top: 0;
  z-index: 4;
  background: white;
  display: flex;
  align-items: center;
  gap: 16px;
  border-bottom: 1px solid var(--el-border-color-light);
  margin-bottom: 16px;
}
.editor-nav button {
  margin: 0;
  border-radius: 0;
  background: none;
  border: 0;
  border-bottom: 2px solid transparent;
  padding: 0;
  min-height: 44px;
  color: inherit;
  font: inherit;
  cursor: pointer;
}
.editor-nav button[aria-pressed='true'] {
  border-color: currentColor;
  color: var(--el-color-primary);
  font-weight: 600;
}
.editor-nav > span {
  margin-left: auto;
  font-size: 13px;
}
.unit {
  border-top: 1px solid var(--el-border-color-light);
  padding-top: 16px;
  scroll-margin-top: 52px;
}
.unit header {
  font-size: 16px;
  margin-bottom: 10px;
}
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
