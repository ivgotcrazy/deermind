<script setup lang="ts">
// 每次增删只改本问，选项字母由顺序决定，移动选项不改已标记的正确答案。
import { ElButton, ElInput, ElOption, ElSelect, ElRadioGroup, ElRadio } from 'element-plus';
import { responseKinds, type Response } from '../../../shared/questionResponses';
defineProps<{ answersOnly?: boolean; section?: 'question' | 'answers' }>();
type Answers = Record<string, string | string[] | boolean>;
const items = defineModel<Response[]>('items', { default: () => [] });
const answers = defineModel<Answers>('answers', { default: () => ({}) });
const question = defineModel<string>('question', { required: true });
const marker = (key: string) => '{{' + key + '}}';
function nextKey(prefix: string, rows: { key: string }[]) {
  let n = 1;
  while (rows.some((r) => r.key === prefix + n)) n++;
  return prefix + n;
}
function add() {
  items.value = [...items.value, { kind: 'free', key: nextKey('r', items.value), options: [] }];
}
function setAnswer(key: string, value: Answers[string] | undefined) {
  const next = { ...answers.value };
  if (value === undefined || value === '' || (Array.isArray(value) && !value.length))
    delete next[key];
  else next[key] = value;
  answers.value = next;
}
function change(row: Response, kind?: Response['kind']) {
  if (row.kind === kind) return;
  if (row.kind === 'blank') question.value = question.value.replaceAll(marker(row.key), '');
  if (kind === 'blank') question.value += marker(row.key);
  setAnswer(row.key, undefined);
  if (!kind) {
    items.value = items.value.filter((r) => r.key !== row.key);
    return;
  }
  const options =
    kind === 'single' || kind === 'multiple'
      ? row.options?.length
        ? row.options
        : [
            { key: 'o1', text: '' },
            { key: 'o2', text: '' },
          ]
      : [];
  items.value = items.value.map((r) => (r.key === row.key ? { ...row, kind, options } : r));
}
function removeOption(row: Response, key: string) {
  const prev = answers.value[row.key];
  if (Array.isArray(prev))
    setAnswer(
      row.key,
      prev.filter((k) => k !== key),
    );
  else if (prev === key) setAnswer(row.key, undefined);
  items.value = items.value.map((r) =>
    r.key === row.key ? { ...row, options: row.options?.filter((o) => o.key !== key) } : r,
  );
}
function move(row: Response, index: number) {
  const options = [...(row.options ?? [])];
  const removed = options.splice(index, 1);
  options.splice(index - 1, 0, ...removed);
  items.value = items.value.map((r) => (r.key === row.key ? { ...r, options } : r));
}
</script>
<template>
  <section class="response-editor">
    <section v-for="(row, i) in items" :key="row.key" :data-item-index="i" tabindex="-1">
      <div v-if="section !== 'answers'" class="line">
        <b>作答项 {{ i + 1 }}</b>
        <ElSelect
          :model-value="row.kind"
          :disabled="answersOnly"
          :aria-label="'作答项 ' + (i + 1) + ' 方式'"
          @update:model-value="change(row, $event)"
        >
          <ElOption
            v-for="(name, key) in responseKinds"
            :key="key"
            :value="key"
            :label="key === 'free' ? '解答' : name"
          />
        </ElSelect>
        <ElInput
          v-model="row.label"
          :readonly="answersOnly"
          :aria-label="'作答项 ' + (i + 1) + ' 名称'"
          placeholder="作答项名称（选填）"
          maxlength="80"
        />
        <ElButton v-if="!answersOnly && items.length > 1" link type="danger" @click="change(row)"
          >移除作答项</ElButton
        >
      </div>
      <b v-else>作答项 {{ i + 1 }} · {{ row.label || responseKinds[row.kind] }}</b>
      <p v-if="section !== 'answers' && !answersOnly && row.kind === 'blank'">
        已插入空位 <code>{{ marker(row.key) }}</code>，请在本问设问中把它移到填答位置。
      </p>
      <div v-else-if="section !== 'question' && row.kind === 'boolean'" class="line">
        <span>正确答案</span>
        <ElRadioGroup
          :model-value="
            answers[row.key] === true ? true : answers[row.key] === false ? false : undefined
          "
          @update:model-value="setAnswer(row.key, $event === true)"
          ><ElRadio :value="true">正确</ElRadio><ElRadio :value="false">错误</ElRadio></ElRadioGroup
        >
      </div>
      <template v-else-if="row.kind === 'single' || row.kind === 'multiple'">
        <template v-if="section !== 'answers'"
          ><div v-for="(o, j) in row.options" :key="o.key" class="line" :data-option-index="j">
            <span>{{ String.fromCharCode(65 + j) }}</span><ElInput
              v-model="o.text"
              :readonly="answersOnly"
              :aria-label="'选项 ' + String.fromCharCode(65 + j)"
              placeholder="填写选项内容"
            />
            <ElButton v-if="!answersOnly" link :disabled="!j" @click="move(row, j)">上移</ElButton>
            <ElButton
              v-if="!answersOnly"
              link
              type="danger"
              :disabled="(row.options?.length ?? 0) <= 2"
              @click="removeOption(row, o.key)"
              >移除</ElButton
            >
          </div>
          <div class="line">
            <ElButton
              v-if="!answersOnly"
              type="primary"
              link
              @click="row.options?.push({ key: nextKey('o', row.options), text: '' })"
              >添加选项</ElButton
            >
          </div></template
        >
        <div v-if="section !== 'question'" class="line">
          <span>正确答案</span
          ><ElSelect
            :key="row.kind"
            :model-value="answers[row.key]"
            :multiple="row.kind === 'multiple'"
            placeholder="设置正确答案"
            aria-label="正确答案"
            clearable
            @update:model-value="setAnswer(row.key, $event)"
          >
            <ElOption
              v-for="(o, j) in row.options"
              :key="o.key"
              :label="String.fromCharCode(65 + j) + '. ' + o.text"
              :value="o.key"
            />
          </ElSelect>
        </div>
      </template>
    </section>
    <div v-if="section !== 'answers'" class="actions">
      <ElButton v-if="!answersOnly" link type="primary" @click="add">＋ 增加作答项</ElButton
      ><slot />
    </div>
  </section>
</template>
<style scoped>
.actions {
  display: flex;
  align-items: center;
  gap: 12px;
  margin-block: 12px;
}
.actions > .el-button {
  margin-right: auto;
  min-height: 36px;
}
.response-editor > section {
  background: #f5f8ff;
  border: 0;
  padding: 12px 14px;
  margin-block: 12px;
  border-radius: 9px;
  display: grid;
  gap: 10px;
}
.line {
  display: flex;
  align-items: center;
  gap: 10px;
}
.line .el-input,
.line .el-select {
  flex: 1;
  min-width: 0;
}
.line b {
  white-space: nowrap;
  font-weight: 400;
}
.line b + .el-select {
  flex: 0 1 130px;
}
.line .el-button {
  margin: 0;
}
p {
  margin: 0;
  font-size: 13px;
  line-height: 1.6;
}
code {
  color: #315ed8;
}
</style>
