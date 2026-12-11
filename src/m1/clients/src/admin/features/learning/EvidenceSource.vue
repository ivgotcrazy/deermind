<script setup lang="ts">
// 按来源记录的结构展示作答、求助及教学事件的原始字段。
import AdminDisclosure from '../../components/AdminDisclosure.vue';
import { computed } from 'vue';
import RichContentView from '../../../shared/content/RichContent.vue';
import type { RichContent } from '../../../shared/content/types';
import type { components } from '../../../../../contracts/generated/http/schema';

type Schema = components['schemas'];
const props = defineProps<{
  excerpt: Schema['SourceExcerpt'];
  paths: Schema['EventPartRef'][];
  question?: Schema['SourceExcerpt'];
  issuedPrompt?: string;
  occurredAt?: string | null;
}>();
const clockTime = new Intl.DateTimeFormat('zh-CN', {
  timeZone: 'Asia/Shanghai',
  hour: '2-digit',
  minute: '2-digit',
  hourCycle: 'h23',
});

function object(value: unknown): Record<string, unknown> {
  return value && typeof value === 'object' && !Array.isArray(value)
    ? (value as Record<string, unknown>)
    : {};
}
function statement(value: unknown) {
  const item = object(value);
  if (
    Array.isArray(item.blocks) &&
    Array.isArray(item.data_tables) &&
    Array.isArray(item.source_refs)
  ) {
    return value as RichContent;
  }
}
const question = computed(() => {
  for (const value of [...(props.question?.content ?? []), ...props.excerpt.content]) {
    const item = statement(object(value).statement) ?? statement(value);
    if (item) return item;
  }
  return undefined;
});
const help = computed(() => {
  for (const entry of props.excerpt.content) {
    const item = object(entry);
    if ('external_help' in item || 'help_event_ids' in item) return item;
  }
  return undefined;
});
const text = computed(() =>
  props.excerpt.content.flatMap((value) => {
    const item = object(value);
    const content =
      typeof value === 'string'
        ? value
        : (item.text ?? object(item.answer).text ?? item.quote ?? item.reason);
    return typeof content === 'string' && content.trim() ? [content] : [];
  }),
);
const isAnswer = computed(() => props.paths.some((ref) => ref.path === '/answer'));

// 检测轮和教学动作的依据是结构化事件字段，须保留原字段的上下文。
function fields(value: unknown, path: string): { label: string; value: string }[] {
  if (value === null || value === undefined) return [{ label: path, value: '未记录' }];
  if (typeof value !== 'object') return [{ label: path, value: String(value) }];
  return Object.entries(value).flatMap(([key, part]) =>
    fields(part, path ? path + ' / ' + key : key),
  );
}
const recordFields = computed(() =>
  props.excerpt.content.flatMap((part, i) =>
    fields(part, props.excerpt.content.length > 1 ? '记录 ' + (i + 1) : ''),
  ),
);
</script>
<template>
  <section class="origin-card" aria-label="来源事实">
    <strong
      ><template v-if="occurredAt"
        ><time :datetime="occurredAt">{{ clockTime.format(new Date(occurredAt)) }}</time>
        · </template
      >{{ isAnswer ? '学生提交作答' : question ? '原始题面' : '来源事实' }}</strong
    >
    <template v-if="question || (isAnswer && issuedPrompt)">
      <h5 v-if="isAnswer">当次题面</h5>
      <RichContentView v-if="question" :content="question" :show-source-pages="false" />
      <p v-else class="issued-prompt">{{ issuedPrompt }}</p>
    </template>
    <p v-else-if="isAnswer" class="origin-note">这条证据未提供可核对的原始题面。</p>
    <div v-if="text.length" class="excerpt-text">
      <h5 v-if="isAnswer">学生作答</h5>
      <div class="origin-text">
        <p v-for="(line, i) in text" :key="i">{{ line }}</p>
      </div>
    </div>
    <p v-if="help" class="origin-note">
      <template v-if="Array.isArray(help.help_event_ids)">{{
        help.help_event_ids.length ? '本轮有系统帮助记录。' : '本轮没有记录到系统帮助。'
      }}</template>
      {{ help.external_help === 'unknown' ? '场外帮助未知。' : '' }}
    </p>
    <AdminDisclosure v-if="!text.length && !question && !help" default-open title="来源记录字段">
      <dl>
        <template v-for="field in recordFields" :key="field.label"
          ><dt>{{ field.label }}</dt>
          <dd>{{ field.value }}</dd></template
        >
      </dl>
    </AdminDisclosure>
  </section>
</template>
<style scoped>
.origin-card {
  background: white;
  border: 1px solid var(--el-border-color);
  border-radius: 4px;
  padding: 15px;
  margin-top: 22px;
  line-height: 1.65;
  font-size: 14px;
}
dt {
  font-weight: 600;
  margin-top: 8px;
}
dd {
  margin: 0;
  overflow-wrap: anywhere;
}
.origin-card > strong,
.origin-note {
  font-size: 13px;
  color: var(--el-text-color-secondary);
}
.origin-card :deep(.rich-content) {
  margin: 12px 0 0;
}
.origin-card h5 {
  margin: 12px 0 4px;
  color: var(--el-text-color-secondary);
  font-size: 13px;
}
.issued-prompt {
  margin: 0;
  white-space: pre-wrap;
}
.excerpt-text {
  margin-top: 16px;
  border-top: 1px solid var(--el-border-color);
  padding-top: 8px;
}
.origin-text {
  font-size: 16px;
  font-weight: 600;
  white-space: pre-wrap;
  overflow-wrap: anywhere;
}
.origin-text p {
  margin: 0;
}
.origin-note {
  margin: 32px 0 12px;
}
</style>
